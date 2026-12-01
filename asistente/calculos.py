"""Cálculos de la página "Mi crédito" (PP 801).

Usa el motor del repositorio (src/simulador.py) y la historia REAL de la UMA
(data/external/uma_salario_minimo_2016_2026.csv). No se pide ni se inventa una inflación:
los escenarios son los cambios anuales observados de la UMA entre 2017 y 2026.

Convenciones del simulador:
- Crédito en UMA: tasa REAL; su saldo y su pago en pesos suben cada año con la UMA.
- Crédito en pesos: tasa NOMINAL fija; su pago no cambia.
"""
from __future__ import annotations

import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from src import microsim as M  # noqa: E402  (reglas del crédito: una sola fuente en el repositorio)
from src import programas as P  # noqa: E402
from src import simulador as S  # noqa: E402  (motor único del repositorio)

# --- Reglas: se toman de src/ para que el asistente y los notebooks no se contradigan ---
UMA_MENSUAL_2026 = 3566.22
TOPE_UMA = M.PARAMETROS['tope_monto_veces_uma_mensual'].valor * UMA_MENSUAL_2026   # 520 UMA = 1,854,434.40
TOPE_PESOS = 1_405_090.00                    # Mi FOVISSSTE en pesos, sin subcuenta (solo lo usa el asistente)
TASA_PESOS_REESTRUCTURA = P.TASA_REESTRUCTURA_2026   # Acuerdo 16.1394.2026
DESCUENTO_NOMINA = M.PARAMETROS['descuento_sueldo'].valor   # 30 % del sueldo básico
GRUPOS_REESTRUCTURA = [                      # nota oficial FOVISSSTE, 17-nov-2026
    {'grupo': 1, 'adeudo_hasta': 250_000, 'aporte_inicial': 17_000},
    {'grupo': 2, 'adeudo_hasta': 500_000, 'aporte_inicial': 24_000},
    {'grupo': 3, 'adeudo_hasta': 1_000_000, 'aporte_inicial': 113_000},
]


@lru_cache(maxsize=1)
def historia_uma() -> pd.DataFrame:
    return pd.read_csv(RAIZ / 'data' / 'external' / 'uma_salario_minimo_2016_2026.csv')


@lru_cache(maxsize=1)
def crecimiento_sueldo_publico() -> float:
    """Crecimiento anual compuesto del sueldo del sector público 2016-2026 (índice de la microsimulación)."""
    idx = pd.read_csv(RAIZ / 'data' / 'processed' / 'microsim_indices_2016_2026.csv', index_col=0)
    s = idx['Sueldo sector público']
    return float(s.iloc[-1] ** (1 / (len(s) - 1)) - 1)


@lru_cache(maxsize=1)
def escenarios_uma() -> dict:
    """Tres escenarios con cambios anuales de la UMA realmente observados (2017-2026)."""
    g = historia_uma()['crecimiento_uma_pct'].dropna().to_numpy() / 100
    return {
        'bajo': {'nombre': 'La UMA sube lo mínimo que ha subido', 'tasa': float(g.min())},
        'medio': {'nombre': 'La UMA sube como en promedio', 'tasa': float(np.prod(1 + g) ** (1 / len(g)) - 1)},
        'alto': {'nombre': 'La UMA sube lo máximo que ha subido', 'tasa': float(g.max())},
    }


def _anual(df: pd.DataFrame, meses: int) -> list[dict]:
    """Puntos por año (año 0 = hoy) a partir de la proyección mensual del simulador."""
    salida = []
    for a in range(0, int(np.ceil(meses / 12)) + 1):
        m = min(a * 12, meses)
        if a == 0:
            salida.append({'anio': 0, 'saldo': None, 'pago': None})
            continue
        fila = df[df['mes'] == m].iloc[0]
        pago_ini_anio = df[df['mes'] == min((a - 1) * 12 + 1, meses)].iloc[0]['pago_mxn']
        salida.append({'anio': a, 'saldo': float(fila['saldo_mxn']), 'pago': float(pago_ini_anio)})
    return salida


def trayectoria(monto: float, tasa_real: float, meses: int, tasa_pesos: float, sueldo0: float,
                crec_sueldo: float) -> dict:
    """Compara, para un mismo monto, el crédito en UMA (3 escenarios) con el crédito en pesos a tasa fija."""
    esc = escenarios_uma()
    out = {'meses': meses, 'monto': monto, 'tasa_real': tasa_real, 'tasa_pesos': tasa_pesos,
           'crec_sueldo': crec_sueldo, 'uma': {}, 'pesos': None}

    def puntos(df, etiqueta, tipo, infl=None):
        pts = _anual(df, meses)
        for p in pts:
            a = p['anio']
            if a == 0:
                p['saldo'], p['pago'] = float(monto), float(df['pago_mxn'].iloc[0])
            p['tope_nomina'] = DESCUENTO_NOMINA * sueldo0 * (1 + crec_sueldo) ** max(a - 1, 0) if a else DESCUENTO_NOMINA * sueldo0
            p['pct_sueldo'] = 100 * p['pago'] / (sueldo0 * (1 + crec_sueldo) ** max(a - 1, 0)) if a else 100 * p['pago'] / sueldo0
        saldo_max = max(p['saldo'] for p in pts)
        anio_arriba = next((p['anio'] for p in pts if p['anio'] > 0 and p['saldo'] > monto * 1.0001), None)
        anio_cruza = next((p['anio'] for p in pts if p['anio'] > 0 and p['pct_sueldo'] > 100 * DESCUENTO_NOMINA + 0.05), None)
        return {'etiqueta': etiqueta, 'tipo': tipo, 'inflacion': infl, 'puntos': pts,
                'pago_inicial': float(df['pago_mxn'].iloc[0]), 'pago_final': float(df['pago_mxn'].iloc[-1]),
                'total_pagado': float(df['pago_mxn'].sum()), 'saldo_maximo': float(saldo_max),
                'anio_saldo_supera_monto': anio_arriba, 'anio_pago_supera_30': anio_cruza}

    for clave, e in esc.items():
        df = S.simular(monto, S.Alternativa('UMA', 'uma', tasa_real, meses), e['tasa'])
        out['uma'][clave] = puntos(df, e['nombre'], 'uma', e['tasa'])
    dfp = S.simular(monto, S.Alternativa('Pesos', 'pesos', tasa_pesos, meses), 0.0)
    out['pesos'] = puntos(dfp, 'Crédito en pesos a tasa fija', 'pesos')
    return out


def monto_por_capacidad(pago_max: float, tasa_anual: float, meses: int) -> float:
    """Monto que se puede pagar con una mensualidad dada (valor presente de la anualidad)."""
    tm = tasa_anual / 12
    return float(pago_max * (1 - (1 + tm) ** (-meses)) / tm) if tm > 0 else float(pago_max * meses)


def total_por_opcion(r: dict, monto_uma: float, monto_pesos: float) -> list[dict]:
    """Cuánto pagas en total en cada opción: deja ver que «te prestan más en UMA» se paga después, año con año."""
    filas = [{'opcion': 'Pesos (tasa fija)', 'clave': 'pesos', 'monto': monto_pesos, 'pago_inicial': r['pesos']['pago_inicial'],
              'pago_final': r['pesos']['pago_final'], 'total_pagado': r['pesos']['total_pagado'], 'saldo_maximo': r['pesos']['saldo_maximo']}]
    for k, nombre in (('bajo', 'UMA, si sube lo mínimo'), ('medio', 'UMA, si sube como en promedio'), ('alto', 'UMA, si sube lo máximo')):
        u = r['uma'][k]
        filas.append({'opcion': f"{nombre} ({u['inflacion'] * 100:.1f} % al año)", 'clave': k, 'monto': monto_uma,
                      'pago_inicial': u['pago_inicial'], 'pago_final': u['pago_final'], 'total_pagado': u['total_pagado'],
                      'saldo_maximo': u['saldo_maximo']})
    return filas


def por_que_uma_presta_mas(r: dict) -> str:
    """Explicación en una frase, con los números del caso, de por qué en UMA prestan más que en pesos."""
    t = {f['clave']: f for f in r['totales']}
    return (f"En UMA te prestan más porque FOVISSSTE calcula el monto con lo que puedes pagar al inicio ({_mx(r['pago_max_inicial'])}, el 30 % de tu sueldo) "
            f"y en UMA ese pago sube cada febrero: empiezas con {_mx(t['medio']['pago_inicial'])} y al final pagarías entre {_mx(t['bajo']['pago_final'])} "
            f"y {_mx(t['alto']['pago_final'])} al mes. No es una conversión: el día que firmas, {_mx(r['monto_uma'])} son {r['monto_uma'] / UMA_MENSUAL_2026:,.0f} UMA "
            f"al valor de hoy. Lo que cambia es el total: en pesos pagarías {_mx(t['pesos']['total_pagado'])}; en UMA, entre "
            f"{_mx(t['bajo']['total_pagado'])} y {_mx(t['alto']['total_pagado'])}, según cuánto suba la UMA. Te prestan más hoy porque pagarás más pesos después.")


# ---------------------------------------------------------------- Entrada 2: voy a pedir un crédito
def solicitar(sueldo: float, plazo_anios: int, tasa_real: float, tasa_pesos: float, crec_sueldo: float) -> dict:
    meses = plazo_anios * 12
    pago_max = DESCUENTO_NOMINA * sueldo
    monto_uma = min(TOPE_UMA, monto_por_capacidad(pago_max, tasa_real, meses))
    monto_pesos = min(TOPE_PESOS, monto_por_capacidad(pago_max, tasa_pesos, meses))
    r = {
        'entrada': 'solicitar', 'pago_max_inicial': pago_max,
        'monto_uma': monto_uma, 'monto_pesos': monto_pesos,
        'tope_uma': TOPE_UMA, 'tope_pesos': TOPE_PESOS,
        'limitado_por_tope_uma': monto_uma >= TOPE_UMA - 1, 'limitado_por_tope_pesos': monto_pesos >= TOPE_PESOS - 1,
        'uma': trayectoria(monto_uma, tasa_real, meses, tasa_pesos, sueldo, crec_sueldo)['uma'],
        'pesos': trayectoria(monto_pesos, tasa_real, meses, tasa_pesos, sueldo, crec_sueldo)['pesos'],
        'escenarios': escenarios_uma(), 'meses': meses, 'sueldo': sueldo, 'crec_sueldo': crec_sueldo,
        'tasa_real': tasa_real, 'tasa_pesos': tasa_pesos,
    }
    r['totales'] = total_por_opcion(r, monto_uma, monto_pesos)
    r['por_que_uma'] = por_que_uma_presta_mas(r)
    r['ingreso_nombre'] = 'sueldo'
    r['alerta_pesos'] = None
    r['resumen'] = resumen(r)
    return r


# ---------------------------------------------------------------- Entrada 1: ya tengo un crédito en UMA
def diagnostico(saldo: float, monto_original: float, obligacion: float, adeudo: float) -> dict:
    meses_venc = adeudo / obligacion if obligacion > 0 else 0.0
    if meses_venc >= 6:
        estado, regla = 'Deteriorado', 'Tienes 6 mensualidades vencidas o más.'
    elif saldo > monto_original:
        estado, regla = 'Ilusión de pago', 'Vas al corriente (o con menos de 6 mensualidades vencidas), pero tu saldo en pesos es mayor que el monto que te prestaron.'
    else:
        estado, regla = 'Sano', 'Vas al corriente y tu saldo en pesos es menor que el monto que te prestaron.'
    return {'estado': estado, 'regla': regla, 'meses_vencidos': meses_venc,
            'saldo_sobre_monto': saldo / monto_original if monto_original else None}


def elegibilidad_reestructura(situacion: str, antiguedad_anios: float, pago_por_nomina_ultimo_anio: bool,
                              meses_vencidos: float, adeudo: float) -> dict:
    """Criterios publicados del Acuerdo 16.1394.2026 (nota oficial FOVISSSTE, 11 y 17-nov-2026)."""
    criterios = [
        {'texto': 'Trabajador en activo', 'ok': situacion == 'activo'},
        {'texto': 'Al menos 5 años de antigüedad del crédito', 'ok': antiguedad_anios >= 5},
        {'texto': 'Pagos por nómina durante el último año', 'ok': bool(pago_por_nomina_ultimo_anio)},
        {'texto': 'Adeudo vencido de al menos 6 mensualidades', 'ok': meses_vencidos >= 6},
    ]
    cumple = all(c['ok'] for c in criterios)
    grupo = None
    if cumple:
        for g in GRUPOS_REESTRUCTURA:
            if adeudo <= g['adeudo_hasta']:
                grupo = g
                break
        if grupo is None:
            grupo = GRUPOS_REESTRUCTURA[-1]
    return {'cumple': cumple, 'criterios': criterios, 'grupo_orientativo': grupo,
            'nota': ('FOVISSSTE no publica cómo asigna el grupo (usa «y/o» entre adeudo y años sin pago); '
                     'el grupo mostrado es solo una orientación por el monto de adeudo. '
                     'Tampoco entran créditos de dependencias morosas, con otros beneficios del Programa de Justicia '
                     'Social, cofinanciados o con la transacción «QUITA UMA». Tu estado de cuenta en el portal confirma si calificas.')}


def tengo_credito(saldo: float, monto_original: float, tasa_real: float, meses_restantes: int, obligacion: float,
                  adeudo: float, sueldo: float, situacion: str, antiguedad_anios: float,
                  pago_por_nomina_ultimo_anio: bool, crec_sueldo: float, tasa_pesos: float) -> dict:
    diag = diagnostico(saldo, monto_original, obligacion, adeudo)
    elig = elegibilidad_reestructura(situacion, antiguedad_anios, pago_por_nomina_ultimo_anio,
                                     diag['meses_vencidos'], adeudo)
    # Una pensión no sube como el sueldo del sector público: se actualiza con la inflación (≈ la UMA), como en src/microsim.py
    pensionado = situacion == 'pensionado'
    if pensionado:
        crec_sueldo = escenarios_uma()['medio']['tasa']
    tr = trayectoria(saldo, tasa_real, meses_restantes, tasa_pesos, sueldo, crec_sueldo)
    r = {'totales': total_por_opcion(tr, saldo, saldo), 'entrada': 'tengo', 'diagnostico': diag, 'elegibilidad': elig, 'uma': tr['uma'], 'pesos': tr['pesos'],
         'escenarios': escenarios_uma(), 'meses': meses_restantes, 'monto': saldo, 'tasa_real': tasa_real,
         'tasa_pesos': tasa_pesos, 'crec_sueldo': crec_sueldo, 'sueldo': sueldo, 'situacion': situacion,
         'ingreso_nombre': 'pensión' if pensionado else 'sueldo'}
    r['alerta_pesos'] = alerta_pesos(r)
    r['resumen'] = resumen(r)
    return r


# ---------------------------------------------------------------- Textos en lenguaje sencillo
def _mx(x: float) -> str:
    return f'${x:,.0f}'


def alerta_pesos(r: dict) -> str | None:
    """Aviso cuando el pago fijo en pesos no cabe en el descuento de nómina (30 % del sueldo o la pensión)."""
    tope = DESCUENTO_NOMINA * r['sueldo']
    pago = r['pesos']['pago_inicial']
    if pago <= tope * 1.001:
        return None
    ing = r.get('ingreso_nombre', 'sueldo')
    return (f"Ojo: en pesos tu pago fijo sería de {_mx(pago)}, el {100 * pago / r['sueldo']:.0f} % de tu {ing}. Tu descuento de nómina es el 30 % "
            f"({_mx(tope)}): la diferencia, {_mx(pago - tope)} al mes, tendrías que pagarla por tu cuenta o se volvería adeudo.")


def resumen(r: dict) -> str:
    """Dos o tres frases con la respuesta, para leer antes que la gráfica y el detalle."""
    t = {f['clave']: f for f in r['totales']}
    if r['entrada'] == 'solicitar':
        return (f"Con tu sueldo, el descuento de nómina es de {_mx(r['pago_max_inicial'])} al mes. En pesos te prestan {_mx(r['monto_pesos'])} y pagas "
                f"{_mx(t['pesos']['pago_inicial'])} fijos los {r['meses'] // 12} años: {_mx(t['pesos']['total_pagado'])} en total. En UMA te prestan "
                f"{_mx(r['monto_uma'])}, pero el pago sube cada año: terminarías pagando entre {_mx(t['bajo']['pago_final'])} y "
                f"{_mx(t['alto']['pago_final'])} al mes, y entre {_mx(t['bajo']['total_pagado'])} y {_mx(t['alto']['total_pagado'])} en total.")
    d = r['diagnostico']
    return (f"Tu crédito está «{d['estado']}». Si sigues en UMA, empiezas pagando {_mx(t['medio']['pago_inicial'])} y al final pagarías entre "
            f"{_mx(t['bajo']['pago_final'])} y {_mx(t['alto']['pago_final'])} al mes. Si pasaras a pesos, pagarías {_mx(t['pesos']['pago_inicial'])} fijos "
            f"durante los {r['meses'] // 12} años que te faltan.")


def explicacion(r: dict) -> list[str]:
    """Detalle en frases cortas (debajo del resumen y la gráfica). Nunca afirma que pesos sea siempre mejor."""
    u, p = r['uma'], r['pesos']
    medio, alto, bajo = u['medio'], u['alto'], u['bajo']
    ing = r.get('ingreso_nombre', 'sueldo')
    t = []
    if r['entrada'] == 'tengo':
        d = r['diagnostico']
        t.append(f"Tu crédito hoy está en «{d['estado']}»: {d['regla']}")
        t.append(f"En pesos tu pago sería fijo: {_mx(p['pago_inicial'])} al mes durante todo el plazo. "
                 f"En UMA empiezas pagando {_mx(medio['pago_inicial'])}, pero ese pago sube cada febrero con la UMA.")
    if medio['pago_final'] > p['pago_inicial']:
        t.append(f"Si la UMA sube como en promedio desde 2017, tu último pago en UMA sería de unos {_mx(medio['pago_final'])}; "
                 f"si sube como su máximo, {_mx(alto['pago_final'])}; y con su mínimo, {_mx(bajo['pago_final'])}.")
    referencia = 'lo que pediste' if r['entrada'] == 'solicitar' else 'tu saldo de hoy'
    if alto['anio_saldo_supera_monto']:
        t.append(f"Con el escenario alto, tu saldo en UMA llegaría a ser mayor que {referencia} en el año {alto['anio_saldo_supera_monto']}: "
                 f"eso es la ilusión de pago (pagas y la deuda no baja).")
    elif medio['anio_saldo_supera_monto']:
        t.append(f"Con el escenario medio, tu saldo en UMA supera {referencia} en el año {medio['anio_saldo_supera_monto']}.")
    else:
        t.append(f"Con la UMA subiendo como ha subido, tu saldo en UMA baja desde {'el inicio' if r['entrada'] == 'solicitar' else 'hoy'} en los tres escenarios.")
    como = ('como la UMA en promedio: una pensión se actualiza con la inflación' if ing == 'pensión'
            else 'como el sueldo del sector público desde 2016')
    cruces = [(k, x['anio_pago_supera_30']) for k, x in (('con la UMA mínima', bajo), ('con la UMA promedio', medio), ('con la UMA máxima', alto))
              if x['anio_pago_supera_30']]
    if cruces:
        detalle = '; '.join(f'{k}, en el año {a}' for k, a in cruces)
        t.append(f"Si tu {ing} crece {r.get('crec_sueldo', 0) * 100:.1f} % al año ({como}), tu pago en UMA pasaría del 30 % de tu {ing}: {detalle}. "
                 "Tu descuento solo cubre el 30 %: la diferencia se vuelve adeudo.")
    else:
        t.append(f"Si tu {ing} crece {r.get('crec_sueldo', 0) * 100:.1f} % al año ({como}), tu pago en UMA se mantiene por debajo del 30 % de tu {ing} en los tres escenarios.")
    if r.get('alerta_pesos'):
        t.append(r['alerta_pesos'])
    t.append(f'Pesos no es mejor en todos los casos: te da un pago que conoces desde hoy y un saldo que ya no crece por la UMA. '
             f'En UMA, lo que terminas pagando depende de qué tanto suba la UMA frente a tu {ing}, y eso no se sabe de antemano.')
    return t


def resumen_para_chat(r: dict) -> str:
    """Texto breve del caso que se le da al asistente como contexto (sin datos personales).

    Todas las cifras van en pesos y se dice explícitamente que UMA y pesos son dos opciones distintas: con la
    redacción anterior («monto en UMA $X; en pesos $Y») el modelo lo leía como una conversión de unidades."""
    u, p = r['uma'], r['pesos']
    tp = f"{r['tasa_pesos'] * 100:.0f} %"
    tr = f"{r['tasa_real'] * 100:.0f} %"
    final = (f"al final del plazo pagaría entre {_mx(u['bajo']['pago_final'])} y {_mx(u['alto']['pago_final'])} pesos al mes, "
             f"según si la UMA sube lo mínimo o lo máximo que ha subido")
    partes = []
    if r['entrada'] == 'tengo':
        d, e = r['diagnostico'], r['elegibilidad']
        partes.append(f"La persona ya tiene un crédito en UMA. Estado: {d['estado']} ({d['meses_vencidos']:.1f} mensualidades vencidas). "
                      f"Califica a la reestructura 2026: {'sí' if e['cumple'] else 'no'}"
                      + ('' if e['cumple'] else ' (falla: ' + '; '.join(c['texto'] for c in e['criterios'] if not c['ok']) + ')') + '.')
        partes.append(f"Su saldo es de {_mx(r['monto'])} pesos y le faltan {r['meses'] // 12} años. Se comparan DOS opciones para ese mismo saldo "
                      f"(no es una conversión de unidades): si SIGUE EN UMA (tasa real {tr}), empieza pagando {_mx(u['medio']['pago_inicial'])} pesos al mes, "
                      f"el pago y el saldo suben cada febrero con la UMA y {final}. Si PASARA A PESOS (tasa fija {tp}), pagaría "
                      f"{_mx(p['pago_inicial'])} pesos fijos al mes todo el plazo.")
    else:
        partes.append(f"La persona va a pedir un crédito a {r['meses'] // 12} años; el descuento de nómina (30 % del sueldo) es de "
                      f"{_mx(r['pago_max_inicial'])} pesos al mes. Son DOS opciones distintas (no es una conversión de unidades; todas las cifras "
                      f"están en pesos): en la MODALIDAD UMA (tasa real {tr}) le prestarían hasta {_mx(r['monto_uma'])} pesos; empieza pagando "
                      f"{_mx(u['medio']['pago_inicial'])} pesos al mes, el pago y el saldo suben cada febrero con la UMA y {final}. En la MODALIDAD PESOS "
                      f"(tasa fija {tp}) le prestarían hasta {_mx(r['monto_pesos'])} pesos y pagaría {_mx(p['pago_inicial'])} pesos fijos al mes. "
                      "En UMA le prestan más porque su pago sube cada año con la UMA: con el mismo pago inicial alcanza para más, "
                      f"pero en total pagaría {_mx(r['totales'][0]['total_pagado'])} pesos en la modalidad pesos y entre "
                      f"{_mx(r['totales'][1]['total_pagado'])} y {_mx(r['totales'][3]['total_pagado'])} pesos en la modalidad UMA.")
    return ' '.join(partes)
