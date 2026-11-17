"""Funciones compartidas por los notebooks del proyecto.

Regla central: en los archivos 51-54 (CNSF, sector asegurador) cada fila es un
GRUPO estadístico. La cantidad de créditos es la columna `numero_creditos`;
nunca se cuenta el número de filas como si fueran créditos.
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

# ---------------------------------------------------------------- rutas
RAIZ = Path(__file__).resolve().parents[1]
RAW = RAIZ / "data" / "raw"
PROCESSED = RAIZ / "data" / "processed"
EXTERNAL = RAIZ / "data" / "external"
FIGURES = RAIZ / "figures"
REPORTS = RAIZ / "reports"

# ---------------------------------------------------------------- estilo
# Paleta categórica en orden fijo (validada para daltonismo); el color sigue
# a la entidad, no a su posición en la gráfica.
AZUL, NARANJA, AQUA, AMARILLO, MAGENTA = "#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4"
# Rampa secuencial (un solo tono, claro a oscuro) para magnitudes u órdenes
SEQ_AZUL = ["#86b6ef", "#2a78d6", "#104281"]
TINTA, TINTA2, MUTED = "#0b0b0b", "#52514e", "#898781"
GRID, EJE, FONDO = "#e1e0d9", "#c3c2b7", "#fcfcfb"


def aplicar_estilo():
    plt.rcParams.update({
        "figure.figsize": (10, 5), "figure.dpi": 110,
        "figure.facecolor": FONDO, "axes.facecolor": FONDO, "savefig.facecolor": FONDO,
        "axes.edgecolor": EJE, "axes.linewidth": 0.8,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "axes.grid.axis": "y", "grid.color": GRID, "grid.linewidth": 0.8,
        "axes.axisbelow": True,
        "axes.titlesize": 13, "axes.titleweight": "bold", "axes.titlelocation": "left",
        "axes.titlepad": 12, "axes.labelsize": 10, "axes.labelcolor": TINTA2,
        "text.color": TINTA, "xtick.color": MUTED, "ytick.color": MUTED,
        "xtick.labelcolor": TINTA2, "ytick.labelcolor": TINTA2,
        "lines.linewidth": 2, "lines.markersize": 5,
        "legend.frameon": False, "font.size": 10,
    })
    pd.set_option("display.float_format", "{:,.2f}".format)
    pd.set_option("display.max_columns", 40)
    pd.set_option("display.width", 200)


def guardar(fig, nombre):
    """Guarda la figura en figures/ y regresa la ruta."""
    FIGURES.mkdir(parents=True, exist_ok=True)
    ruta = FIGURES / nombre
    fig.savefig(ruta, dpi=150, bbox_inches="tight")
    return ruta


def etiqueta_final(ax, x, y, texto, color=TINTA2, dx=6, dy=0):
    """Etiqueta directa al final de una línea (el texto va en tinta, no en color de serie)."""
    ax.annotate(texto, (x, y), xytext=(dx, dy), textcoords="offset points",
                va="center", ha="left", fontsize=9, color=color)


# ---------------------------------------------------------------- carga
def leer_csv(ruta, **kw):
    """Lee un CSV probando utf-8 y luego latin-1."""
    try:
        return pd.read_csv(ruta, encoding="utf-8", low_memory=False, **kw)
    except UnicodeDecodeError:
        return pd.read_csv(ruta, encoding="latin-1", low_memory=False, **kw)


ARCHIVOS_CNSF = {
    "51": "51_Informacion_estadistica_Credito_Vivienda_Datos_Credito_Asegurado_ok.csv",
    "52": "52_Informacion_estadistica_Credito_Vivienda_Clientes_ok.csv",
    "53": "53_Informacion_estadistica_Credito_Vivienda_Cobranza_ok.csv",
    "54": "54_Informacion_estadistica_Credito_Vivienda_Siniestros_ok.csv",
}


def cargar_cnsf(clave):
    return leer_csv(RAW / ARCHIVOS_CNSF[clave])


def cargar_sm_uma():
    """Tabla SM vs UMA 2016-2026 (una fila por periodo; 2017 tiene dos)."""
    df = pd.read_excel(REPORTS / "Tabla_Comparativa_SM_vs_UMA_2016_2026.xlsx",
                       sheet_name="Tabla_SM_vs_UMA", skiprows=2)
    df.columns = ["Año", "Periodo", "SM_Diario", "Vigencia_SM", "UMA_Diaria",
                  "Vigencia_UMA", "Ratio_SM_UMA", "Diferencia"]
    df = df[pd.to_numeric(df["Año"], errors="coerce").notna()].copy()
    for c in ["Año", "SM_Diario", "UMA_Diaria", "Ratio_SM_UMA", "Diferencia"]:
        df[c] = pd.to_numeric(df[c])
    df["Año"] = df["Año"].astype(int)
    return df.reset_index(drop=True)


# ---------------------------------------------------------------- ponderación
def creditos_por(df, columnas, peso="numero_creditos"):
    """Suma de créditos por categoría, con su participación porcentual."""
    t = df.groupby(columnas, observed=True)[peso].sum().sort_values(ascending=False).to_frame("creditos")
    t["pct"] = 100 * t["creditos"] / t["creditos"].sum()
    return t


def mediana_ponderada(valores, pesos):
    v = np.asarray(valores, dtype=float)
    w = np.asarray(pesos, dtype=float)
    orden = np.argsort(v)
    v, w = v[orden], w[orden]
    acumulado = np.cumsum(w) / w.sum()
    return v[np.searchsorted(acumulado, 0.5)]


def media_ponderada(valores, pesos):
    return float(np.average(np.asarray(valores, dtype=float), weights=np.asarray(pesos, dtype=float)))


MESES = {"ene": 1, "feb": 2, "mar": 3, "abr": 4, "may": 5, "jun": 6,
         "jul": 7, "ago": 8, "sep": 9, "oct": 10, "nov": 11, "dic": 12}


def fecha_mes_es(texto):
    """'feb-2014' o 'feb-14' -> Timestamp del primer día del mes."""
    mes, anio = str(texto).strip().lower().split("-")
    anio = int(anio)
    if anio < 100:
        anio += 2000 if anio < 50 else 1900
    return pd.Timestamp(year=anio, month=MESES[mes[:3]], day=1)
