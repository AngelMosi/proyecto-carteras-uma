"""Cálculos adicionales del capítulo 5 del informe (Producto 3) que no están en el notebook 07.

1. Alternativa B focalizada: la conversión preventiva a pesos aplicada solo a los créditos elegibles que la regla
   de alerta del capítulo 4 señala a octubre de 2026 (mensualidades vencidas + 12 × (1 − pago / obligación) ≥ 6).
2. Paquete inicial de la propuesta: B focalizada + apoyo a pensionados (2025), en las tres inflaciones.
3. Costo por crédito que deja de estar deteriorado a cinco años (costo en valor presente / créditos que dejan de
   estar deteriorados), para cada programa y alternativa, con inflación base de 4 %.
4. Hueco de cobertura en la Ciudad de México: créditos con problemas que no califican a ningún programa reciente.
5. Población objetivo de la propuesta (grupos A, B y C), nacional y en la Ciudad de México.

Usa la misma corrida de referencia que los notebooks 05 a 07 (semilla 801, corte en octubre de 2026) y las mismas
funciones de `src/programas.py`.

Uso, desde la raíz del repositorio:
    python scripts/calculos_capitulo5.py

Salidas en data/processed/: capitulo5_focalizada.csv, capitulo5_costo_por_deterioro_evitado.csv,
capitulo5_hueco_cdmx.csv y capitulo5_poblacion_objetivo.csv; figura en figures/05_costo_por_deterioro_evitado.png. (El nombre evita `programas_huecos_cdmx.csv`, que el dashboard leería si existiera.)
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from src import microsim as M, programas as P  # noqa: E402
from src.utils import PROCESSED  # noqa: E402


def regla_alerta(df):
    """Regla mecánica del notebook 06, con el estado a la fecha de corte."""
    obligacion = df["obligacion_corte"].to_numpy()
    pago = np.where(obligacion > 0, df["pago_mes_corte"].to_numpy() / np.where(obligacion > 0, obligacion, 1), 0.0)
    return df["meses_vencidos_corte"].fillna(0).to_numpy() + 12 * np.clip(1 - pago, 0, None)


def deterioro_evitado(r):
    """Créditos (expandidos) que dejan de estar deteriorados a cinco años."""
    return r["creditos"] * (r["deteriorados_en_5_anios_base_pct"] - r["deteriorados_en_5_anios_programa_pct"]) / 100


def figura(cpd):
    """Figura 9 del informe: costo por crédito que deja de estar deteriorado, escala logarítmica."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch
    etiquetas = {"pensionados_2025": "Apoyo a pensionados (2025)", "deteriorados_2026": "Reestructura de deteriorados (nov. 2026)",
                 "preventiva_activos_focalizada": "Alt. B focalizada con la regla de alerta",
                 "ampliacion_pensionados": "Alt. A: 2026 extendida a pensionados", "uma_pesos_2019": "Reestructura UMA a pesos (2019-2024)",
                 "preventiva_activos": "Alt. B: conversión preventiva a activos (universal)", "congelamiento_2025": "Congelamiento del saldo (dic. 2025)"}
    d = cpd.loc[list(etiquetas)].sort_values("costo_por_deterioro_evitado_miles")
    oficial, equipo = "#22507A", "#C0762F"
    colores = [equipo if k.startswith(("preventiva", "ampliacion")) else oficial for k in d.index]
    fig, ax = plt.subplots(figsize=(11.2, 5.5))
    y = np.arange(len(d))[::-1]
    ax.barh(y, d["costo_por_deterioro_evitado_miles"], color=colores, height=0.6)
    for yi, v in zip(y, d["costo_por_deterioro_evitado_miles"]):
        ax.text(v * 1.08, yi, f"{v:.1f}", va="center", fontsize=11)
    ax.set_yticks(y, [etiquetas[k] for k in d.index], fontsize=11)
    ax.set_xscale("log"); ax.set_xlim(5, 3500)
    ax.set_xlabel("Miles de pesos de costo (valor presente) por crédito que deja de estar deteriorado a cinco años\n"
                  "(escala logarítmica; inflación base de 4 %)", fontsize=11)
    ax.grid(axis="x", color="#dddddd"); ax.set_axisbelow(True)
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)
    ax.legend(handles=[Patch(color=oficial, label="Programa oficial"), Patch(color=equipo, label="Alternativa del equipo")],
              loc="upper right", frameon=False, fontsize=11)
    fig.tight_layout()
    fig.savefig(RAIZ / "figures" / "05_costo_por_deterioro_evitado.png", dpi=150, facecolor="white")
    plt.close(fig)


def main():
    df, pob, _, cartera = M.correr_historia()
    E = pob.attrs["expansion"]
    el = P.elegibles(cartera)
    TODOS = {**P.PROGRAMAS, **P.ALTERNATIVAS}

    # ---- 1 y 2. B focalizada y paquete inicial, en las tres inflaciones
    focal = el["preventiva_activos"] & (regla_alerta(df) >= 6)
    filas = []
    for esc, pi in P.ESCENARIOS.items():
        rf, _ = P.evaluar(cartera, "preventiva_activos", focal, pi, E)
        ru, _ = P.evaluar(cartera, "preventiva_activos", el["preventiva_activos"], pi, E)
        rp, _ = P.evaluar(cartera, "pensionados_2025", el["pensionados_2025"], pi, E)
        filas.append({
            "escenario": esc,
            "focalizada_creditos": rf["creditos"],
            "focalizada_pct_de_elegibles_B": 100 * focal.sum() / el["preventiva_activos"].sum(),
            "focalizada_costo_mdp": rf["costo_mdp"],
            "focalizada_costo_pct_saldo": rf["costo_pct_saldo"],
            "focalizada_costo_por_credito_miles": rf["costo_por_credito"] / 1e3,
            "focalizada_costo_pct_del_universal": 100 * rf["costo_mdp"] / ru["costo_mdp"],
            "focalizada_deterioro_evitado_miles": deterioro_evitado(rf) / 1e3,
            "universal_deterioro_evitado_miles": deterioro_evitado(ru) / 1e3,
            "focalizada_deterioro_5a_base_pct": rf["deteriorados_en_5_anios_base_pct"],
            "focalizada_deterioro_5a_programa_pct": rf["deteriorados_en_5_anios_programa_pct"],
            "focalizada_costo_por_deterioro_evitado_miles": rf["costo_mdp"] * 1e3 / deterioro_evitado(rf),
            "universal_costo_mdp": ru["costo_mdp"],
            "pensionados_costo_mdp": rp["costo_mdp"],
            "paquete_inicial_mdp": rf["costo_mdp"] + rp["costo_mdp"],
        })
    focalizada = pd.DataFrame(filas).set_index("escenario")
    focalizada.to_csv(PROCESSED / "capitulo5_focalizada.csv")

    # ---- 3. Costo por crédito que deja de estar deteriorado (inflación base)
    costos = pd.read_csv(PROCESSED / "programas_costos.csv")
    base = costos[costos["escenario"] == "Inflación base (4%)"].set_index("clave")
    cpd = pd.DataFrame({
        "programa": [TODOS[k].nombre for k in base.index],
        "costo_mdp": base["costo_mdp"].to_numpy(),
        "deterioro_evitado": [deterioro_evitado(base.loc[k]) for k in base.index],
    }, index=base.index)
    cpd["costo_por_deterioro_evitado_miles"] = np.where(cpd["deterioro_evitado"] > 0, cpd["costo_mdp"] * 1e3 / cpd["deterioro_evitado"], np.nan)
    f4 = focalizada.loc["Inflación base (4%)"]
    cpd.loc["preventiva_activos_focalizada"] = ["Alternativa B focalizada con la regla de alerta", f4["focalizada_costo_mdp"],
                                                f4["focalizada_costo_mdp"] * 1e3 / f4["focalizada_costo_por_deterioro_evitado_miles"],
                                                f4["focalizada_costo_por_deterioro_evitado_miles"]]
    cpd.to_csv(PROCESSED / "capitulo5_costo_por_deterioro_evitado.csv")

    # ---- 4. Hueco de cobertura en la Ciudad de México (misma definición que el notebook 07)
    v = df["vigente_corte"].to_numpy() == 1
    estado = df["estado_corte"].to_numpy()
    cdmx = df["es_cdmx"].to_numpy() == 1
    recientes = el["congelamiento_2025"] | el["pensionados_2025"] | el["deteriorados_2026"]
    con_problema = v & (estado != "Sano")
    hueco = pd.DataFrame([{
        "ambito": nombre,
        "creditos_con_problemas": (con_problema & m).sum() * E,
        "sin_programa_reciente": (con_problema & m & ~recientes).sum() * E,
        "pct_sin_programa": 100 * (con_problema & m & ~recientes).sum() / (con_problema & m).sum(),
        "sin_programa_activos_en_ilusion": (con_problema & m & ~recientes & (estado == "Ilusión de pago")
                                            & (df["situacion_corte"].to_numpy() == "Activo")).sum() * E,
    } for nombre, m in [("Nacional", np.ones_like(cdmx)), ("Ciudad de México", cdmx)]]).set_index("ambito")
    hueco.to_csv(PROCESSED / "capitulo5_hueco_cdmx.csv")

    # ---- 5. Población objetivo (Tabla 35 del informe): grupos A, B y C, nacional y Ciudad de México
    grupos = {"A. Activos en ilusión de pago (5 años o más, menos de 6 vencidas)": el["preventiva_activos"],
              "B. Pensionados con crédito originado como activo": el["pensionados_2025"],
              "C. Activos deteriorados que entran a la reestructura de 2026": el["deteriorados_2026"]}
    poblacion = pd.DataFrame([{"grupo": g, "creditos_nacional": m.sum() * E, "pct_de_vigentes": 100 * m.sum() / v.sum(),
                               "creditos_cdmx": (m & cdmx).sum() * E} for g, m in grupos.items()]).set_index("grupo")
    poblacion.to_csv(PROCESSED / "capitulo5_poblacion_objetivo.csv")
    print(poblacion.round(1))

    figura(cpd)

    pd.set_option("display.width", 200)
    print(focalizada.round(1).T)
    print(cpd.round(1))
    print(hueco.round(1))


if __name__ == "__main__":
    main()
