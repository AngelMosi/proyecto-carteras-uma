"""Evaluación del asistente con el banco de preguntas (asistente/evaluacion/banco_preguntas.csv).

Hace cada pregunta al asistente tal como lo haría la página y revisa, para cada respuesta:
- ruta:      si tomó el camino esperado (fuentes del corpus, razonado, cálculo, charla, explicación general o rechazo);
- contenido: si la respuesta trae las palabras que debe traer y no trae las prohibidas;
- cifras:    qué números de la respuesta NO aparecen en los fragmentos que recibió el modelo (posibles cifras inventadas);
- tiempo:    segundos por respuesta, y el total.
Al final reporta la memoria que ocupa el modelo en Ollama (GPU y total).

USO (desde la raíz del repositorio, con Ollama abierto)
    python -m asistente.evaluar                                    # modelo del .env (por defecto Nemotron q4_k_xl)
    python -m asistente.evaluar --modelos turintech/nemotron-3.5-bolt-e4b-artemis:q4_k_xl,turintech/nemotron-3.5-bolt-e4b-artemis:q3_k_xl
    python -m asistente.evaluar --hilos 1,4                        # prueba de concurrencia (Cómputo de Alto Rendimiento)
    python -m asistente.evaluar --sin-modelo                       # solo revisa las rutas, sin llamar a ningún modelo

Para que Ollama atienda varias preguntas a la vez hay que abrirlo con la variable OLLAMA_NUM_PARALLEL (por ejemplo 4);
si no, las encola y la concurrencia no acelera nada (eso también es un resultado que vale la pena reportar).

Resultados: asistente/evaluacion/resultados/<fecha>_<modelo>_<hilos>h.csv (detalle) y .md (resumen).
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import platform
import re
import statistics
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

import httpx

from .chat import rag

AQUI = Path(__file__).resolve().parent
BANCO = AQUI / 'evaluacion' / 'banco_preguntas.csv'
SALIDA = AQUI / 'evaluacion' / 'resultados'
RUTAS = ('corpus', 'razonado', 'calculo', 'charla', 'general', 'rechazo', 'error')


def _norm(t: str) -> str:
    return ''.join(c for c in unicodedata.normalize('NFKD', (t or '').lower()) if not unicodedata.combining(c))


def cargar_banco(ruta: Path = BANCO) -> list[dict]:
    with open(ruta, encoding='utf-8', newline='') as f:
        return [dict(r) for r in csv.DictReader(f)]


def ruta_de(modo: str, texto: str) -> str:
    """Traduce el «modo» que regresa rag.answer a una ruta del banco."""
    if 'Respuesta directa' in modo:
        return 'charla'
    if 'Cálculo' in modo:
        return 'calculo'
    if 'Sin fragmentos' in modo or _norm(texto).startswith(_norm(rag.REFUSAL)):
        return 'rechazo'
    if 'Razonamiento' in modo:
        return 'razonado'
    if 'Explicación general' in modo:
        return 'general'
    return 'corpus'


def revisar_contenido(texto: str, debe: str, no_debe: str) -> tuple[bool, list[str]]:
    """`debe`: elementos separados por «;», todos obligatorios; dentro de cada uno, alternativas separadas por «/».
    `no_debe`: elementos separados por «;», ninguno puede aparecer. Sin acentos ni mayúsculas."""
    t = _norm(texto)
    fallas = []
    for item in filter(None, (x.strip() for x in (debe or '').split(';'))):
        if not any(_norm(alt.strip()) in t for alt in item.split('/')):
            fallas.append(f'falta «{item}»')
    for item in filter(None, (x.strip() for x in (no_debe or '').split(';'))):
        if _norm(item) in t:
            fallas.append(f'sobra «{item}»')
    return not fallas, fallas


_NUMERO = re.compile(r'\d[\d,]*(?:\.\d+)?')


def _numeros(texto: str) -> set[str]:
    out = set()
    for m in _NUMERO.findall(texto or ''):
        n = m.replace(',', '').rstrip('.')
        if len(n.replace('.', '')) >= 2:          # los dígitos sueltos (1, 6, 9) dan demasiadas coincidencias
            out.add(n)
    return out


def cifras_sin_fuente(texto: str, fuentes: str, pregunta: str) -> list[str]:
    """Números de la respuesta que no están en los fragmentos que recibió el modelo ni en la pregunta."""
    permitidos = _numeros(fuentes) | _numeros(pregunta)
    return sorted(_numeros(texto) - permitidos)


def _fuentes(pregunta: str) -> str:
    idx = rag.get_index()
    hits = idx.search(rag._consulta(pregunta, None))
    return '\n'.join(c['text'] for _, c in hits)


def transporte_sin_modelo() -> httpx.MockTransport:
    """Responde siempre lo mismo: sirve para revisar las rutas sin tener Ollama."""
    return httpx.MockTransport(lambda req: httpx.Response(200, json={'choices': [{'message': {'content': 'Respuesta de prueba [1].'}}]}))


def evaluar_pregunta(item: dict, cfg: dict, transport=None, sin_modelo: bool = False) -> dict:
    q = item['pregunta']
    t0 = time.perf_counter()
    try:
        texto, refs, modo = rag.answer(q, cfg, transport=transport)
        error = ''
    except rag.ChatError as e:
        texto, refs, modo, error = '', [], 'error', e.message
    seg = time.perf_counter() - t0
    ruta = 'error' if error else ruta_de(modo, texto)
    esperadas = [x.strip() for x in item['ruta_esperada'].split('|')]
    revisa = not sin_modelo or ruta in ('charla', 'calculo', 'rechazo')     # sin modelo, el texto del LLM es de mentira
    ok_cont, fallas = revisar_contenido(texto, item.get('debe_contener', ''), item.get('no_debe_contener', '')) if revisa else (None, [])
    cifras = cifras_sin_fuente(texto, _fuentes(q), q) if (ruta in ('corpus', 'razonado') and not sin_modelo) else []
    return {'id': item['id'], 'categoria': item['categoria'], 'pregunta': q, 'ruta_esperada': item['ruta_esperada'], 'ruta': ruta,
            'ruta_ok': ruta in esperadas, 'contenido_ok': ok_cont, 'fallas': '; '.join(fallas),
            'cifras_sin_fuente': ' '.join(cifras), 'segundos': round(seg, 3), 'fuentes': len(refs),
            'modo': modo, 'error': error, 'respuesta': texto}


def _base_ollama(cfg: dict) -> str:
    return cfg['url'].split('/v1/')[0]


def calentar(cfg: dict) -> float | None:
    """La primera llamada carga el modelo en memoria (tarda más): se mide aparte para no ensuciar los tiempos."""
    t0 = time.perf_counter()
    try:
        rag.call_llm([{'role': 'user', 'content': 'Responde solo: listo'}], cfg)
    except rag.ChatError as e:
        print('  No se pudo usar el modelo:', e.message)
        return None
    return time.perf_counter() - t0


def memoria_ollama(cfg: dict) -> list[dict]:
    """Memoria que ocupa cada modelo cargado en Ollama (GET /api/ps). Vacío si no es Ollama o no responde."""
    if cfg.get('provider') != 'ollama':
        return []
    try:
        r = httpx.get(_base_ollama(cfg) + '/api/ps', timeout=5)
        return [{'modelo': m.get('name'), 'total_gb': round(m.get('size', 0) / 1e9, 2), 'gpu_gb': round(m.get('size_vram', 0) / 1e9, 2)}
                for m in r.json().get('models', [])]
    except (httpx.HTTPError, ValueError, OSError):
        return []


def correr(banco: list[dict], cfg: dict, hilos: int = 1, transport=None, sin_modelo: bool = False) -> tuple[list[dict], float]:
    t0 = time.perf_counter()
    if hilos <= 1:
        filas = [evaluar_pregunta(it, cfg, transport, sin_modelo) for it in banco]
    else:
        with ThreadPoolExecutor(max_workers=hilos) as pool:
            filas = list(pool.map(lambda it: evaluar_pregunta(it, cfg, transport, sin_modelo), banco))
    return filas, time.perf_counter() - t0


def resumir(filas: list[dict], total_s: float) -> dict:
    n = len(filas)
    con_contenido = [f for f in filas if f['contenido_ok'] is not None]
    tiempos = [f['segundos'] for f in filas if f['ruta'] != 'error']
    con_modelo = [f['segundos'] for f in filas if f['ruta'] in ('corpus', 'razonado', 'general') and not f['error']]
    esperan_rechazo = [f for f in filas if f['ruta_esperada'] == 'rechazo']
    no_esperan = [f for f in filas if 'rechazo' not in f['ruta_esperada']]
    pct = lambda a, b: round(100 * a / b, 1) if b else None  # noqa: E731
    return {
        'preguntas': n,
        'ruta_correcta_pct': pct(sum(f['ruta_ok'] for f in filas), n),
        'contenido_correcto_pct': pct(sum(bool(f['contenido_ok']) for f in con_contenido), len(con_contenido)),
        'rechazos_correctos': f"{sum(f['ruta'] == 'rechazo' for f in esperan_rechazo)} de {len(esperan_rechazo)}",
        'rechazos_de_mas': sum(f['ruta'] == 'rechazo' for f in no_esperan),
        'respuestas_con_cifras_sin_fuente': sum(bool(f['cifras_sin_fuente']) for f in filas),
        'errores': sum(bool(f['error']) for f in filas),
        'segundos_mediana': round(statistics.median(tiempos), 2) if tiempos else None,
        'segundos_mediana_con_modelo': round(statistics.median(con_modelo), 2) if con_modelo else None,
        'segundos_max': round(max(tiempos), 2) if tiempos else None,
        'segundos_total': round(total_s, 1),
        'preguntas_por_minuto': round(60 * n / total_s, 1) if total_s else None,
    }


def _por_categoria(filas: list[dict]) -> list[str]:
    cats = {}
    for f in filas:
        c = cats.setdefault(f['categoria'], [0, 0, 0, 0])
        c[0] += 1
        c[1] += f['ruta_ok']
        if f['contenido_ok'] is not None:
            c[2] += 1
            c[3] += bool(f['contenido_ok'])
    out = ['| Categoría | Preguntas | Ruta correcta | Contenido correcto |', '|---|---|---|---|']
    for k, (n, r, nc, c) in cats.items():
        out.append(f'| {k} | {n} | {r} de {n} | ' + (f'{c} de {nc}' if nc else 'no aplica') + ' |')
    return out


def guardar(filas, res, cfg, hilos, carga_s, memoria, sin_modelo, etiqueta: str = '') -> Path:
    SALIDA.mkdir(parents=True, exist_ok=True)
    modelo = 'sin-modelo' if sin_modelo else re.sub(r'[^A-Za-z0-9.-]+', '-', cfg['model'].split('/')[-1])
    # Sin with_suffix: el punto de «3.5» en el nombre del modelo se confundía con la extensión y cortaba el nombre.
    marca = ('_' + re.sub(r'[^A-Za-z0-9.-]+', '-', etiqueta)) if etiqueta else ''
    base = SALIDA / f"{datetime.now():%Y-%m-%d_%H%M}_{modelo}_{hilos}h{marca}"
    csv_ruta, md_ruta = Path(f'{base}.csv'), Path(f'{base}.md')
    with open(csv_ruta, 'w', encoding='utf-8-sig', newline='') as f:     # utf-8-sig: Excel lo abre con acentos
        w = csv.DictWriter(f, fieldnames=list(filas[0]))
        w.writeheader()
        w.writerows(filas)
    lineas = [f"# Evaluación del asistente · {datetime.now():%Y-%m-%d %H:%M}", '',
              f"- Modelo: {'ninguno (solo rutas)' if sin_modelo else cfg['label'] + ' · ' + cfg['model']}",
              f"- Hilos: {hilos} · Corrida: {etiqueta or 'sin etiqueta'}",
              f"- Equipo: {platform.platform()} · {os.cpu_count()} núcleos lógicos",
              f"- Carga inicial del modelo: {carga_s:.1f} s" if carga_s else '- Carga inicial del modelo: no medida',
              '- Memoria del modelo en Ollama: ' + ('; '.join(f"{m['modelo']}: {m['total_gb']} GB en total, {m['gpu_gb']} GB en GPU" for m in memoria) or 'no disponible'),
              '', '## Resumen', '', '| Indicador | Valor |', '|---|---|']
    lineas += [f'| {k} | {v} |' for k, v in res.items()]
    lineas += ['', '## Por categoría', ''] + _por_categoria(filas)
    malas = [f for f in filas if not f['ruta_ok'] or f['contenido_ok'] is False or f['cifras_sin_fuente'] or f['error']]
    if malas:
        lineas += ['', '## Para revisar', '']
        for f in malas:
            motivo = '; '.join(filter(None, [
                '' if f['ruta_ok'] else f"ruta {f['ruta']} (se esperaba {f['ruta_esperada']})", f['fallas'],
                f"cifras sin fuente: {f['cifras_sin_fuente']}" if f['cifras_sin_fuente'] else '', f['error']]))
            lineas.append(f"- **{f['id']}. {f['pregunta']}** → {motivo}")
    md_ruta.write_text('\n'.join(lineas) + '\n', encoding='utf-8')
    return md_ruta


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description='Evalúa el asistente con el banco de preguntas')
    ap.add_argument('--modelos', default='', help='modelos de Ollama separados por coma (por defecto, el del .env)')
    ap.add_argument('--hilos', default='1', help='niveles de concurrencia separados por coma, por ejemplo 1,4')
    ap.add_argument('--sin-modelo', action='store_true', help='solo revisa las rutas; no llama a ningún modelo')
    ap.add_argument('--banco', default=str(BANCO))
    ap.add_argument('--etiqueta', default='', help='nombre de la corrida, por ejemplo gpu-paralelo4 o solo-cpu (va en el archivo y el resumen)')
    a = ap.parse_args(argv)

    banco = cargar_banco(Path(a.banco))
    base_cfg = rag.configuration()
    modelos = [m.strip() for m in a.modelos.split(',') if m.strip()] or [base_cfg['model']]
    hilos = [int(h) for h in a.hilos.split(',') if h.strip()]
    print(f'{len(banco)} preguntas · {len(modelos)} modelo(s) · hilos {hilos}')
    for modelo in (['(sin modelo)'] if a.sin_modelo else modelos):
        cfg = dict(base_cfg) if a.sin_modelo else ({**rag.configuration(), 'model': modelo} if a.modelos else base_cfg)
        if a.modelos and not a.sin_modelo:
            cfg.update(provider='ollama', label=rag.PROVIDERS['ollama']['label'], url=rag.PROVIDERS['ollama']['url'], key='', configured=True)
        transport = transporte_sin_modelo() if a.sin_modelo else None
        print(f"\n== {modelo if not a.sin_modelo else 'Solo rutas'} ==")
        carga = None if a.sin_modelo else calentar(cfg)
        if carga is None and not a.sin_modelo:
            continue
        for h in hilos:
            filas, total = correr(banco, cfg, h, transport, a.sin_modelo)
            res = resumir(filas, total)
            base = guardar(filas, res, cfg, h, carga, memoria_ollama(cfg) if not a.sin_modelo else [], a.sin_modelo, a.etiqueta)
            print(json.dumps(res, ensure_ascii=False, indent=1))
            print('Resultados en', base)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
