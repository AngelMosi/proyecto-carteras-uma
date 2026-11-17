"""Descarga paralela de la API del SNIIV (cubo FOVISSSTE) con prueba de rendimiento.

PARA QUÉ SIRVE
1. Baja el perfil de los créditos FOVISSSTE otorgados (sexo, edad, rango salarial,
   valor de vivienda, esquema) por año y entidad. Es el insumo para recalibrar la
   cartera sintética al caso FOVISSSTE-CDMX.
2. Mide el tiempo de descarga secuencial contra la descarga concurrente con hilos.
   Es la evidencia de Cómputo de Alto Rendimiento para la etapa de ingesta.

CÓMO FUNCIONA LA API (documentación: https://sniiv.sedatu.gob.mx/Reporte/Datos_abiertos)
    GET {BASE}/GetFOVISSSTE/{año_inicio,año_fin}/{estado 2 dígitos}/{municipio 3 dígitos}/{dimensiones}
- Máximo 5 dimensiones por consulta. Estado "00" y municipio "000" significan "todos".
- Si no se pide la dimensión `anio`, la respuesta viene sumada (año = 0).
- Se pide `genero` pero el campo regresa como `sexo`; `rango_edad` regresa como `grupo_edad`.
- Cada registro trae las dimensiones más `acciones` (créditos) y `monto` (pesos).

USO
    python -m src.descarga_sniiv                 # CDMX, 2013-2026, 8 hilos
    python -m src.descarga_sniiv --benchmark     # además compara 1, 2, 4, 8 y 16 hilos
    python -m src.descarga_sniiv --estados todas # las 32 entidades (más de mil consultas)

Es un servidor público: no subir de 16 hilos y no repetir la prueba sin necesidad.
La descarga es una tarea limitada por la red (entrada y salida), no por el procesador;
por eso se usan hilos y no procesos. La prueba de cómputo paralelo está en `src/hpc_cpu.py`.
"""
import argparse
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime, timezone

import pandas as pd

from .utils import PROCESSED, RAW

BASE = "https://sniiv.sedatu.gob.mx/api/CuboAPI"
DESTINO = RAW / "sniiv"
ANIOS = range(2013, 2027)
ENTIDADES = [f"{i:02d}" for i in range(1, 33)]
CDMX = "09"

# Tres cortes de 5 dimensiones. Comparten variables para poder combinarlos después
# (ajuste proporcional iterativo) y reconstruir el perfil conjunto del acreditado.
CORTES = {
    "perfil": ["anio", "genero", "rango_edad", "rango_salarial", "valor_vivienda"],
    "esquema": ["anio", "esquema", "genero", "rango_edad", "rango_salarial"],
    "producto": ["anio", "mes", "esquema", "modalidad", "linea_credito"],
}
RENOMBRAR = {"año": "anio"}


@dataclass(frozen=True)
class Consulta:
    corte: str
    anio: int
    estado: str
    municipio: str = "000"

    def url(self, base=BASE):
        dims = ",".join(CORTES[self.corte])
        return f"{base}/GetFOVISSSTE/{self.anio},{self.anio}/{self.estado}/{self.municipio}/{dims}"


def plan(estados=(CDMX,), anios=ANIOS, cortes=tuple(CORTES)):
    """Lista de consultas: una por corte, año y entidad."""
    return [Consulta(c, a, e) for c in cortes for e in estados for a in anios]


def bajar(consulta, base=BASE, intentos=4, espera=1.5, timeout=60):
    """Ejecuta una consulta con reintentos. Regresa un dict con los registros y la traza."""
    url = consulta.url(base)
    t0 = time.perf_counter()
    error = None
    for intento in range(1, intentos + 1):
        try:
            req = urllib.request.Request(urllib.parse.quote(url, safe=":/,"),
                                         headers={"User-Agent": "proyecto-carteras-uma (uso academico UNRC)",
                                                  "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                datos = json.loads(r.read().decode("utf-8-sig"))
            if not isinstance(datos, list):
                raise ValueError(f"respuesta inesperada: {str(datos)[:120]}")
            return {"consulta": consulta, "url": url, "registros": datos, "ok": True, "intentos": intento,
                    "segundos": time.perf_counter() - t0, "error": None}
        except (urllib.error.URLError, TimeoutError, ValueError, json.JSONDecodeError) as e:
            error = f"{type(e).__name__}: {e}"
            if intento < intentos:
                time.sleep(espera * intento)          # espera creciente antes de reintentar
    return {"consulta": consulta, "url": url, "registros": [], "ok": False, "intentos": intentos,
            "segundos": time.perf_counter() - t0, "error": error}


def descargar(consultas, hilos=8, base=BASE, **kw):
    """Descarga todas las consultas. `hilos=1` es la ejecución secuencial de referencia.
    Regresa (resultados en el mismo orden que las consultas, segundos totales)."""
    t0 = time.perf_counter()
    if hilos <= 1:
        resultados = [bajar(c, base, **kw) for c in consultas]
    else:
        with ThreadPoolExecutor(max_workers=hilos) as pool:
            resultados = list(pool.map(lambda c: bajar(c, base, **kw), consultas))
    return resultados, time.perf_counter() - t0


def a_tabla(resultados, corte):
    """Une los registros de un corte en una tabla, con la entidad y el año de la consulta."""
    partes = []
    for r in resultados:
        c = r["consulta"]
        if c.corte != corte or not r["registros"]:
            continue
        t = pd.DataFrame(r["registros"]).rename(columns=RENOMBRAR)
        if "anio" not in t.columns or (t["anio"] == 0).all():
            t["anio"] = c.anio                       # la API regresa 0 cuando no desagrega por año
        t.insert(0, "cve_ent", c.estado)
        partes.append(t)
    if not partes:
        return pd.DataFrame()
    return pd.concat(partes, ignore_index=True)


def revisar(tabla):
    """Controles de calidad básicos de una tabla descargada."""
    if tabla.empty:
        return {"filas": 0}
    texto = tabla.select_dtypes(include=["object", "string"])
    return {
        "filas": int(len(tabla)),
        "acciones": int(tabla["acciones"].sum()),
        "monto": float(tabla["monto"].sum()),
        "anios": [int(tabla["anio"].min()), int(tabla["anio"].max())],
        "filas_duplicadas": int(tabla.duplicated().sum()),
        "acciones_no_disponible_pct": round(100 * float(
            tabla.loc[texto.eq("No disponible").any(axis=1), "acciones"].sum() / max(tabla["acciones"].sum(), 1)), 2),
        "filas_monto_cero": int((tabla["monto"] == 0).sum()),
    }


def guardar(resultados, segundos, hilos, destino=DESTINO):
    """Escribe una tabla por corte y la bitácora de la descarga (trazabilidad)."""
    destino.mkdir(parents=True, exist_ok=True)
    calidad = {}
    for corte in CORTES:
        tabla = a_tabla(resultados, corte)
        if not tabla.empty:
            tabla.to_csv(destino / f"fovissste_{corte}.csv", index=False, encoding="utf-8")
        calidad[corte] = revisar(tabla)
    bitacora = {
        "fuente": "SNIIV, SEDATU. API CuboAPI/GetFOVISSSTE",
        "documentacion": "https://sniiv.sedatu.gob.mx/Reporte/Datos_abiertos",
        "fecha_descarga_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "hilos": hilos, "segundos": round(segundos, 2),
        "consultas": len(resultados), "consultas_con_error": sum(not r["ok"] for r in resultados),
        "reintentos": sum(r["intentos"] - 1 for r in resultados),
        "calidad": calidad,
        "detalle": [{"url": r["url"], "ok": r["ok"], "registros": len(r["registros"]),
                     "segundos": round(r["segundos"], 3), "intentos": r["intentos"], "error": r["error"]}
                    for r in resultados],
    }
    (destino / "bitacora_descarga.json").write_text(json.dumps(bitacora, ensure_ascii=False, indent=1), encoding="utf-8")
    return bitacora


def benchmark(consultas, niveles=(1, 2, 4, 8, 16), base=BASE, **kw):
    """Tiempo de descarga de las mismas consultas con distinto número de hilos.

    aceleración = tiempo con 1 hilo / tiempo con N hilos
    eficiencia  = aceleración / N   (1.0 sería un reparto perfecto)
    """
    filas, t1 = [], None
    for n in niveles:
        resultados, seg = descargar(consultas, hilos=n, base=base, **kw)
        t1 = seg if t1 is None else t1
        filas.append({"hilos": n, "consultas": len(consultas), "segundos": seg,
                      "consultas_por_segundo": len(consultas) / seg, "aceleracion": t1 / seg,
                      "eficiencia": t1 / seg / n, "errores": sum(not r["ok"] for r in resultados),
                      "registros": sum(len(r["registros"]) for r in resultados)})
    return pd.DataFrame(filas)


def main(argv=None):
    p = argparse.ArgumentParser(description="Descarga paralela del cubo FOVISSSTE del SNIIV")
    p.add_argument("--estados", default="cdmx", help="'cdmx', 'todas' o claves separadas por coma (09,15)")
    p.add_argument("--hilos", type=int, default=8)
    p.add_argument("--benchmark", action="store_true", help="comparar 1, 2, 4, 8 y 16 hilos antes de guardar")
    p.add_argument("--base", default=BASE, help="URL base (para pruebas)")
    a = p.parse_args(argv)

    estados = [CDMX] if a.estados == "cdmx" else ENTIDADES if a.estados == "todas" else a.estados.split(",")
    consultas = plan(estados)
    print(f"{len(consultas)} consultas | {len(estados)} entidad(es) | años {ANIOS[0]}-{ANIOS[-1]} | cortes: {', '.join(CORTES)}")

    if a.benchmark:
        tabla = benchmark(consultas, base=a.base)
        PROCESSED.mkdir(parents=True, exist_ok=True)
        tabla.to_csv(PROCESSED / "hpc_descarga_benchmark.csv", index=False)
        print(tabla.round(3).to_string(index=False))

    resultados, seg = descargar(consultas, hilos=a.hilos, base=a.base)
    bit = guardar(resultados, seg, a.hilos)
    print(f"Descarga con {a.hilos} hilos: {seg:.1f} s | errores: {bit['consultas_con_error']} | reintentos: {bit['reintentos']}")
    for corte, c in bit["calidad"].items():
        print(f"  {corte}: {c}")
    print(f"Archivos en {DESTINO}")
    return 1 if bit["consultas_con_error"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
