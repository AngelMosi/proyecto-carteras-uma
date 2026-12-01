"""Prueba 3 de Cómputo de Alto Rendimiento: el asistente (componente cognitivo) con GPU y en paralelo.

Lee los resúmenes de `python -m asistente.evaluar --hilos 1,4 --etiqueta ...` y compara cuatro configuraciones:
solo procesador o con GPU, y 1 o 4 preguntas a la vez. Las corridas se hicieron en la laptop del equipo
(ver docs/hpc.md, prueba 3).

Uso, desde la raíz del repositorio:
    python scripts/hpc_asistente.py

Salidas: data/processed/hpc_asistente.csv y figures/hpc_asistente.png.
"""
import re
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from src.utils import AZUL, NARANJA, PROCESSED, TINTA2, aplicar_estilo, guardar  # noqa: E402

RESULTADOS = RAIZ / "asistente" / "evaluacion" / "resultados"

# Corridas válidas (dato medido). Las de 01:39 y 01:41 («gpu-sin-control») no cuentan como prueba de procesador:
# CUDA_VISIBLE_DEVICES=-1 no apagó la GPU en Windows y el modelo corrió completo en ella.
CORRIDAS = [
    ("Solo procesador", 1, "2026-12-01_0203_nemotron-cpu_1h_solo-cpu.md"),
    ("Solo procesador", 4, "2026-12-01_0208_nemotron-cpu_4h_solo-cpu.md"),
    ("Con GPU", 1, "2026-12-01_0128_nemotron-3.5-bolt-e4b-artemis-q4-k-xl_1h_gpu.md"),
    ("Con GPU", 4, "2026-12-01_0129_nemotron-3.5-bolt-e4b-artemis-q4-k-xl_4h_gpu.md"),
]


def leer(nombre):
    """Toma la tabla de resumen y la línea de memoria del .md que deja asistente.evaluar."""
    texto = (RESULTADOS / nombre).read_text(encoding="utf-8")
    valores = dict(re.findall(r"^\| (\w+) \| ([^|]+) \|$", texto, flags=re.M))
    mem = re.search(r"([\d.]+) GB en total, ([\d.]+) GB en GPU", texto)
    return {
        "preguntas": int(valores["preguntas"]),
        "ruta_correcta_pct": float(valores["ruta_correcta_pct"]),
        "contenido_correcto_pct": float(valores["contenido_correcto_pct"]),
        "cifras_sin_fuente": int(valores["respuestas_con_cifras_sin_fuente"]),
        "errores": int(valores["errores"]),
        "segundos_total": float(valores["segundos_total"]),
        "preguntas_por_minuto": float(valores["preguntas_por_minuto"]),
        "mediana_s_con_modelo": float(valores["segundos_mediana_con_modelo"]),
        "memoria_total_gb": float(mem.group(1)),
        "memoria_gpu_gb": float(mem.group(2)),
        "archivo": nombre,
    }


def tabla():
    filas = [{"configuracion": c, "preguntas_a_la_vez": h, **leer(a)} for c, h, a in CORRIDAS]
    df = pd.DataFrame(filas)
    base = df.loc[0, "segundos_total"]  # solo procesador, una pregunta a la vez
    df["aceleracion_vs_cpu_1"] = (base / df["segundos_total"]).round(2)
    # Aceleración y eficiencia del paralelismo dentro de cada dispositivo
    sec = df[df["preguntas_a_la_vez"] == 1].set_index("configuracion")["segundos_total"]
    df["aceleracion_paralelo"] = (df["configuracion"].map(sec) / df["segundos_total"]).round(2)
    df["eficiencia_paralelo"] = (df["aceleracion_paralelo"] / df["preguntas_a_la_vez"]).round(2)
    return df


def figura(df):
    aplicar_estilo()
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4.4))
    x = [0, 1]
    for i, (conf, color) in enumerate([("Solo procesador", NARANJA), ("Con GPU", AZUL)]):
        d = df[df["configuracion"] == conf].sort_values("preguntas_a_la_vez")
        pos = [v + (i - 0.5) * 0.36 for v in x]
        a1.bar(pos, d["preguntas_por_minuto"], width=0.34, color=color, label=conf)
        a2.bar(pos, d["mediana_s_con_modelo"], width=0.34, color=color, label=conf)
        for p, v in zip(pos, d["preguntas_por_minuto"]):
            a1.text(p, v + 0.6, f"{v:.1f}", ha="center", fontsize=9.5, color=TINTA2)
        for p, v in zip(pos, d["mediana_s_con_modelo"]):
            a2.text(p, v + 0.9, f"{v:.0f} s", ha="center", fontsize=9.5, color=TINTA2)
    for ax in (a1, a2):
        ax.set_xticks(x, ["1 pregunta a la vez", "4 preguntas a la vez"])
    a1.set_title("Preguntas atendidas por minuto (más es mejor)")
    a2.set_title("Espera típica por respuesta del modelo (menos es mejor)", fontsize=12)
    a1.set_ylabel("preguntas por minuto")
    a2.set_ylabel("segundos (mediana)")
    a1.legend(loc="upper left")
    comb = df["aceleracion_vs_cpu_1"].max()
    fig.suptitle(f"Asistente con GPU y 4 preguntas a la vez: {comb:.1f} veces más rápido que solo con procesador",
                 x=0.01, ha="left", fontweight="bold", fontsize=13)
    fig.text(0.01, -0.03, "Banco de 42 preguntas; misma calidad en las cuatro corridas (100 % de rutas y contenido, "
             "0 cifras sin fuente). Laptop i5-13420H, RTX 3050 6 GB. Fuente: asistente/evaluacion/resultados.",
             fontsize=8.5, color=TINTA2)
    fig.tight_layout()
    return fig


if __name__ == "__main__":
    df = tabla()
    df.to_csv(PROCESSED / "hpc_asistente.csv", index=False)
    print(df.drop(columns="archivo").to_string(index=False))
    print("Figura:", guardar(figura(df), "hpc_asistente.png"))
