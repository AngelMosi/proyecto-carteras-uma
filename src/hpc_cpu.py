"""Prueba de cómputo paralelo: evaluación de programas sobre la cartera microsimulada.

QUÉ HACE
Cada tarea proyecta 30 años un bloque de créditos dos veces (sin programa y con
programa) con el motor de `microsim`, para un programa y un escenario de inflación.
Hay 6 programas x 3 escenarios x N bloques de tareas independientes: trabajo de
procesador puro que se reparte entre procesos.

POR QUÉ IMPORTA
- Cómputo de Alto Rendimiento: compara la ejecución secuencial con la paralela y
  reporta aceleración y eficiencia, comprobando que el resultado es idéntico.
- Producto 3: es exactamente el cálculo del notebook 07; con más créditos o más
  escenarios (por ejemplo, Monte Carlo de inflación) el costo crece en proporción.

USO
    python -m src.hpc_cpu                    # cartera de 60,000 créditos, 1 a 8 procesos
    python -m src.hpc_cpu --creditos 120000  # prueba de volumen

La aceleración máxima está limitada por el número de núcleos de la máquina.
"""
import argparse
import os
import time

import numpy as np
import pandas as pd
from joblib import Parallel, delayed

from . import microsim as M
from . import programas as P
from .utils import PROCESSED


def _tarea(sub, clave, inflacion):
    """Una unidad de trabajo: proyectar un bloque con y sin programa. Regresa sumas."""
    mask = np.ones(sub.n, dtype=bool)
    base = P.proyectar(sub, "base", mask, inflacion)
    prog = P.proyectar(sub, clave, mask, inflacion)
    return clave, inflacion, len(base), base["saldo_corte"].sum(), base["vp_cobrado"].sum(), prog["vp_cobrado"].sum()


def tareas(cartera, bloques_por_programa=8):
    el = P.elegibles(cartera)
    lista = []
    for clave, m in el.items():
        idx = np.flatnonzero(m)
        for parte in np.array_split(idx, bloques_por_programa):
            if len(parte):
                sel = np.zeros(cartera.n, dtype=bool)
                sel[parte] = True
                sub = cartera.subconjunto(sel)
                lista += [(sub, clave, pi) for pi in P.ESCENARIOS.values()]
    return lista


def ejecutar(lista, procesos=1):
    t0 = time.perf_counter()
    if procesos <= 1:
        res = [_tarea(*t) for t in lista]
    else:
        res = Parallel(n_jobs=procesos)(delayed(_tarea)(*t) for t in lista)
    seg = time.perf_counter() - t0
    tabla = (pd.DataFrame(res, columns=["programa", "inflacion", "creditos", "saldo", "vp_base", "vp_programa"])
             .groupby(["programa", "inflacion"]).sum())
    tabla["costo_pct_saldo"] = 100 * (tabla["vp_base"] - tabla["vp_programa"]) / tabla["saldo"]
    return tabla, seg


def benchmark(lista, niveles=(1, 2, 4, 8)):
    nucleos = os.cpu_count() or 1
    Parallel(n_jobs=min(max(niveles), nucleos))(delayed(abs)(i) for i in range(8))     # calentamiento
    filas, t1, ref = [], None, None
    creditos = sum(t[0].n for t in lista)
    for n in [x for x in niveles if x <= nucleos] or [1]:
        tabla, seg = ejecutar(lista, procesos=n)
        t1 = seg if t1 is None else t1
        ref = tabla if ref is None else ref
        filas.append({"procesos": n, "nucleos_disponibles": nucleos, "tareas": len(lista),
                      "proyecciones_de_credito": 2 * creditos, "segundos": seg,
                      "proyecciones_por_segundo": 2 * creditos / seg, "aceleracion": t1 / seg, "eficiencia": t1 / seg / n,
                      "mismo_resultado": bool(np.allclose(tabla["costo_pct_saldo"], ref["costo_pct_saldo"]))})
    return pd.DataFrame(filas), ref


def main(argv=None):
    p = argparse.ArgumentParser(description="Prueba de cómputo paralelo sobre la evaluación de programas")
    p.add_argument("--creditos", type=int, default=60_000)
    p.add_argument("--bloques", type=int, default=8)
    a = p.parse_args(argv)
    t0 = time.perf_counter()
    _, pob, _, cartera = M.correr_historia(n=a.creditos)
    print(f"Historia 2007-2026 de {a.creditos:,} créditos: {time.perf_counter() - t0:.1f} s | núcleos: {os.cpu_count()}")
    lista = tareas(cartera, a.bloques)
    print(f"{len(lista)} tareas | {sum(t[0].n for t in lista):,} créditos-escenario | 30 años por proyección")
    tiempos, tabla = benchmark(lista)
    PROCESSED.mkdir(parents=True, exist_ok=True)
    tiempos.to_csv(PROCESSED / "hpc_cpu_benchmark.csv", index=False)
    print(tiempos.round(3).to_string(index=False))
    print(tabla["costo_pct_saldo"].unstack().round(1).to_string())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
