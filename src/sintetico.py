"""VERSIÓN 1, SUSTITUIDA por `src/microsim.py` el 17 de noviembre de 2026.
Se conserva solo para reproducir los notebooks de `notebooks/archivo/`.

Generador del dataset sintético de créditos.

POR QUÉ EXISTE
Ninguna fuente pública trae registros por acreditado con su resultado de pago.
Para poder comparar modelos de incumplimiento se construye una cartera hipotética
crédito por crédito. Sus distribuciones se toman de datos reales; las relaciones
entre variables y el incumplimiento son SUPUESTOS declarados en `SUPUESTOS`.

QUÉ ES REAL (calibrado con datos)
- Año de origen y entidad: créditos otorgados por FOVISSSTE 2007-2024 (datos.gob.mx).
- Unidad de cuenta, tipo de cartera y plazo: archivo 51 de la CNSF.
- Perfil conjunto (empleo, estudios, estado civil, sector, comprobación): archivo 52, 2024.
- Tasa de los créditos indexados: tasa implícita del TFOVIS 14U.
- Actualización del pago: series oficiales de salario mínimo y UMA.
- Nivel y severidad del atraso: archivo 53, 2024.

QUÉ ES SUPUESTO
- Montos, edades, relación pago/ingreso al origen, trayectoria del ingreso y la
  función que convierte la carga de pago en probabilidad de incumplimiento.

Un modelo entrenado aquí aprende las relaciones que el generador le puso. Sirve
para demostrar el método y comparar algoritmos, no para predecir casos reales.
"""
import numpy as np
import pandas as pd

from .utils import RAW, cargar_cnsf, cargar_sm_uma, leer_csv

ANIO_CORTE = 2026

# Salario mínimo diario del área geográfica A / general (CONASAMI). Los valores de
# 2007 a 2015 no están entre los PDF del repositorio: VERIFICAR contra CONASAMI.
SM_HISTORICO = {2007: 50.57, 2008: 52.59, 2009: 54.80, 2010: 57.46, 2011: 59.82,
                2012: 62.33, 2013: 64.76, 2014: 67.29, 2015: 70.10}

SUPUESTOS = {
    "n_creditos": 60_000,
    "semilla": 801,
    "supervivencia_anual": 0.04,          # salida de créditos por prepago, por año de antigüedad
    "edad_origen_media": 37, "edad_origen_de": 8,
    "edad_retiro": 62, "prob_pension_tras_retiro": 0.85, "prob_pension_55_61": 0.25,
    "tasa_real_indexado": (0.0534, 0.004),   # media y desviación; media = TFOVIS 14U
    "tasa_real_udi": (0.065, 0.007),
    "tasa_nominal_pesos": (0.105, 0.012),
    "monto_mediano_interes_social_2024": 450_000, "monto_mediano_media_residencial_2024": 1_200_000,
    "pti_origen_media": 0.27,              # pago / ingreso al contratar
    "traspaso_sm_a_salario": (2, 5),       # Beta(a, b): parte del aumento real del SM que llega al asalariado
    "tasa_reemplazo_pension": (0.60, 0.90),
    "deriva_real_no_asalariado": -0.01,    # crecimiento real anual del ingreso independiente/informal
    "volatilidad_ingreso": 0.12,
    "prob_choque_ingreso": 0.04,           # pérdida de empleo o caída fuerte de ingreso
    "tasa_incumplimiento_objetivo": 0.0305,  # créditos con 3 o más mensualidades pendientes (CNSF 53, 2024)
    # Efecto sobre el logit del incumplimiento. La intensidad de la carga de pago y del
    # choque de ingreso se fijó para que, conociendo TODA la información (incluida la
    # latente), el AUC máximo alcanzable quede cerca de 0.85, dentro del rango habitual
    # de los modelos de riesgo hipotecario. Es un criterio de diseño, no un resultado.
    "coeficientes": {
        "por_cada_10pts_de_carga": 0.70, "carga_mayor_a_45": 1.30, "choque_ingreso": 1.80,
        "informal": 0.45, "no_comprueba_ingresos": 0.50, "descuento_nomina": -0.40,
        "pensionado_con_credito_indexado": 0.35,
    },
}


def indice_unidad():
    """Índice anual del valor de la unidad del crédito indexado: salario mínimo hasta 2016, UMA después.
    También regresa el salario mínimo diario por año."""
    smu = cargar_sm_uma().drop_duplicates("Año", keep="first").set_index("Año")
    sm = pd.concat([pd.Series(SM_HISTORICO), smu["SM_Diario"]]).sort_index()
    unidad = pd.concat([pd.Series({a: v for a, v in SM_HISTORICO.items()}), smu["UMA_Diaria"]]).sort_index()
    return unidad, sm


def _grupo_empleo(texto):
    t = texto.lower()
    if t.startswith("asalariado"):
        return "Asalariado"
    if "independiente" in t or "negocio" in t:
        return "Independiente"
    if "informal" in t:
        return "Informal"
    return "Otro"


def generar(supuestos=None):
    """Genera la cartera sintética. Regresa (DataFrame, dict de supuestos usados)."""
    S = dict(SUPUESTOS, **(supuestos or {}))
    rng = np.random.default_rng(S["semilla"])
    n = S["n_creditos"]
    unidad_idx, sm = indice_unidad()

    # ---- 1. Año de origen y entidad (FOVISSSTE, créditos otorgados) -----------------
    terr = leer_csv(RAW / "data-2026-10-26.csv")
    terr["entidad"] = terr["entidad_federativa"].replace(
        {"Distrito Federal": "Ciudad de México", "Ciudad de Mexico": "Ciudad de México", "Mexico": "Estado de México"})
    tipos = [c for c in terr.columns if c.startswith("credito_") or c == "fovissste_todos"]
    terr["creditos"] = terr[tipos].sum(axis=1)
    anual = terr[(terr["mes"] == "Diciembre") & terr["anio"].between(2007, 2024)]
    celdas = anual.groupby(["anio", "entidad"])["creditos"].sum().reset_index()
    antig = ANIO_CORTE - celdas["anio"]
    peso = celdas["creditos"] * np.exp(-S["supervivencia_anual"] * antig)
    elegidas = celdas.iloc[rng.choice(len(celdas), size=n, p=peso / peso.sum())].reset_index(drop=True)
    df = pd.DataFrame({"anio_origen": elegidas["anio"].to_numpy(), "entidad": elegidas["entidad"].to_numpy()})
    df["antiguedad_anios"] = ANIO_CORTE - df["anio_origen"]
    df["es_cdmx"] = (df["entidad"] == "Ciudad de México").astype(int)

    # ---- 2. Unidad de cuenta, tipo de cartera y plazo (CNSF 51) ---------------------
    d51 = cargar_cnsf("51")
    d51["unidad"] = d51["moneda"].replace({"UMA": "SM/UMA", "Salarios Minimos": "SM/UMA"})
    comp = d51.pivot_table(index="anio", columns="unidad", values="numero_creditos", aggfunc="sum").fillna(0)
    comp = comp.div(comp.sum(axis=1), axis=0)
    comp = comp.reindex(range(2007, 2025)).bfill()          # antes de 2015 se usa la composición de 2015
    unidades = list(comp.columns)
    u = rng.random(n)
    acum = comp.loc[df["anio_origen"]].to_numpy().cumsum(axis=1)
    df["unidad_cuenta"] = np.array(unidades)[(u[:, None] > acum).sum(axis=1).clip(max=len(unidades) - 1)]

    a24 = d51[d51["anio"] == 2024]
    df["tipo_cartera"] = ""
    df["plazo_meses"] = 0
    for unidad in unidades:
        m = (df["unidad_cuenta"] == unidad).to_numpy()
        g = a24[a24["unidad"] == unidad]
        filas = g.iloc[rng.choice(len(g), size=m.sum(), p=(g["numero_creditos"] / g["numero_creditos"].sum()).to_numpy())]
        df.loc[m, "tipo_cartera"] = filas["tipo_cartera"].to_numpy()
        df.loc[m, "plazo_meses"] = filas["plazo_credito"].to_numpy()
    df["plazo_meses"] = df["plazo_meses"].clip(60, 360)
    df["indexado"] = (df["unidad_cuenta"] != "Pesos").astype(int)

    # ---- 3. Perfil conjunto del acreditado (CNSF 52, 2024) --------------------------
    d52 = cargar_cnsf("52")
    c24 = d52[d52["anio"] == 2024].copy()
    for col in ["estado_civil", "grado_estudios", "tipo_empleo", "sector_laboral", "comprobante_ingresos"]:
        c24[col] = c24[col].astype(str).str.strip()
    c24["estado_civil"] = c24["estado_civil"].replace({"Union libre": "Union Libre"})
    perfil = c24.iloc[rng.choice(len(c24), size=n, p=(c24["numero_creditos"] / c24["numero_creditos"].sum()).to_numpy())]
    for col in ["estado_civil", "grado_estudios", "tipo_empleo", "sector_laboral", "comprobante_ingresos"]:
        df[col] = perfil[col].to_numpy()
    df["grupo_empleo"] = df["tipo_empleo"].map(_grupo_empleo)
    df["no_comprueba_ingresos"] = (df["comprobante_ingresos"] == "No puede comprobar ingresos").astype(int)

    # ---- 4. Edad y pensión (supuesto) ------------------------------------------------
    edad0 = rng.normal(S["edad_origen_media"], S["edad_origen_de"], n).clip(22, 60).round()
    df["edad_origen"] = edad0.astype(int)
    df["edad_actual"] = df["edad_origen"] + df["antiguedad_anios"]
    p_pension = np.where(df["edad_actual"] >= S["edad_retiro"], S["prob_pension_tras_retiro"],
                         np.where(df["edad_actual"] >= 55, S["prob_pension_55_61"], 0.0))
    df["pensionado"] = (rng.random(n) < p_pension).astype(int)
    df["descuento_nomina"] = ((df["grupo_empleo"] == "Asalariado") & (df["comprobante_ingresos"] == "Comprobante de nomina")
                              & (df["pensionado"] == 0)).astype(int)

    # ---- 5. Condiciones financieras al origen ---------------------------------------
    nivel = (unidad_idx / unidad_idx.loc[2024]).loc[df["anio_origen"]].to_numpy()     # precios del año de origen
    mediana = np.where(df["tipo_cartera"] == "Interes Social", S["monto_mediano_interes_social_2024"],
                       S["monto_mediano_media_residencial_2024"])
    sigma = np.where(df["tipo_cartera"] == "Interes Social", 0.35, 0.45)
    df["monto_credito"] = (mediana * nivel * np.exp(rng.normal(0, 1, n) * sigma)).round(-2)

    tasa = np.empty(n)
    for unidad, (mu, de), lim in [("SM/UMA", S["tasa_real_indexado"], (0.04, 0.065)),
                                  ("UDI", S["tasa_real_udi"], (0.045, 0.09)),
                                  ("Pesos", S["tasa_nominal_pesos"], (0.075, 0.14))]:
        m = (df["unidad_cuenta"] == unidad).to_numpy()
        tasa[m] = rng.normal(mu, de, m.sum()).clip(*lim)
    df["tasa_anual"] = tasa.round(4)
    tm = df["tasa_anual"] / 12
    df["pago_origen"] = df["monto_credito"] * tm / (1 - (1 + tm) ** (-df["plazo_meses"]))
    df["pti_origen"] = (0.12 + rng.beta(4, 3.5, n) * 0.28).round(4)                   # entre 0.12 y 0.40
    df["ingreso_origen"] = df["pago_origen"] / df["pti_origen"]

    # ---- 6. Indicadores de brecha SM-UMA (datos oficiales) --------------------------
    f_unidad = (unidad_idx.loc[ANIO_CORTE] / unidad_idx.loc[df["anio_origen"]]).to_numpy()
    f_sm = (sm.loc[ANIO_CORTE] / sm.loc[df["anio_origen"]]).to_numpy()
    df["brecha_sm_uma_origen"] = (sm / unidad_idx).loc[df["anio_origen"]].to_numpy().round(3)
    df["brecha_acumulada_desde_origen"] = (f_sm / f_unidad).round(3)
    df["factor_actualizacion_pago"] = np.where(df["indexado"] == 1, f_unidad, 1.0).round(4)
    df["pago_actual"] = df["pago_origen"] * df["factor_actualizacion_pago"]

    # ---- 7. Trayectoria del ingreso (supuesto; NO observable para la institución) ----
    k = rng.beta(*S["traspaso_sm_a_salario"], n)
    f_asalariado = f_unidad * (f_sm / f_unidad) ** k
    anios = df["antiguedad_anios"].to_numpy()
    f_no_asal = f_unidad * np.exp(S["deriva_real_no_asalariado"] * anios)
    f_pension = f_unidad * rng.uniform(*S["tasa_reemplazo_pension"], n)
    f_ingreso = np.where(df["pensionado"] == 1, f_pension,
                         np.where(df["grupo_empleo"] == "Asalariado", f_asalariado, f_no_asal))
    ruido = np.exp(rng.normal(0, S["volatilidad_ingreso"], n))
    choque = rng.random(n) < S["prob_choque_ingreso"]
    f_ingreso = f_ingreso * ruido * np.where(choque, rng.uniform(0.3, 0.7, n), 1.0)
    df["lat_ingreso_actual"] = df["ingreso_origen"] * f_ingreso
    df["lat_choque_ingreso"] = choque.astype(int)
    df["lat_pti_actual"] = (df["pago_actual"] / df["lat_ingreso_actual"]).clip(upper=1.5)

    # ---- 8. Incumplimiento (supuesto, calibrado a la tasa real del archivo 53) ------
    c = S["coeficientes"]
    z = (c["por_cada_10pts_de_carga"] * (df["lat_pti_actual"] - 0.30) / 0.10
         + c["carga_mayor_a_45"] * (df["lat_pti_actual"] > 0.45)
         + c["choque_ingreso"] * df["lat_choque_ingreso"]
         + c["informal"] * (df["grupo_empleo"] == "Informal")
         + c["no_comprueba_ingresos"] * df["no_comprueba_ingresos"]
         + c["descuento_nomina"] * df["descuento_nomina"]
         + c["pensionado_con_credito_indexado"] * (df["pensionado"] * df["indexado"])).to_numpy(dtype=float)
    lo, hi = -15.0, 5.0
    for _ in range(60):                                   # intercepto que reproduce la tasa objetivo
        b0 = (lo + hi) / 2
        if (1 / (1 + np.exp(-(b0 + z)))).mean() < S["tasa_incumplimiento_objetivo"]:
            lo = b0
        else:
            hi = b0
    p = 1 / (1 + np.exp(-(b0 + z)))
    df["lat_prob_incumplimiento"] = p
    df["incumplimiento"] = (rng.random(n) < p).astype(int)

    # ---- 9. Mensualidades pendientes, con la severidad del archivo 53 (2024) --------
    d53 = cargar_cnsf("53")
    g24 = d53[(d53["anio"] == 2024)]
    total = g24["numero_creditos"].sum()
    mens = np.zeros(n, dtype=int)
    graves = g24[g24["numero_mensualidades_no_pagadas"] >= 3]
    inc = df["incumplimiento"].to_numpy() == 1
    mens[inc] = graves["numero_mensualidades_no_pagadas"].to_numpy()[
        rng.choice(len(graves), size=inc.sum(), p=(graves["numero_creditos"] / graves["numero_creditos"].sum()).to_numpy())]
    share_leve = g24.loc[g24["numero_mensualidades_no_pagadas"].between(1, 2), "numero_creditos"].sum() / total
    sanos = np.flatnonzero(~inc)
    n_leve = int(round(share_leve * n))
    w = p[sanos] / p[sanos].sum()
    leves = rng.choice(sanos, size=n_leve, replace=False, p=w)
    mens[leves] = rng.choice([1, 2], size=n_leve, p=[0.7, 0.3])
    df["mensualidades_no_pagadas"] = mens

    df.insert(0, "id_credito", [f"S{str(i).zfill(6)}" for i in range(1, n + 1)])
    for col in ["pago_origen", "ingreso_origen", "pago_actual", "lat_ingreso_actual"]:
        df[col] = df[col].round(2)
    df["lat_pti_actual"] = df["lat_pti_actual"].round(4)
    df["lat_prob_incumplimiento"] = df["lat_prob_incumplimiento"].round(5)
    S["intercepto_calibrado"] = round(float(b0), 4)
    return df, S


# Variables que una institución sí podría observar y usar en un modelo
VARIABLES_NUMERICAS = ["anio_origen", "antiguedad_anios", "plazo_meses", "monto_credito", "tasa_anual", "pago_origen",
                       "pti_origen", "ingreso_origen", "edad_origen", "edad_actual", "brecha_sm_uma_origen",
                       "brecha_acumulada_desde_origen", "factor_actualizacion_pago", "pago_actual"]
VARIABLES_BINARIAS = ["indexado", "es_cdmx", "pensionado", "descuento_nomina", "no_comprueba_ingresos"]
VARIABLES_CATEGORICAS = ["unidad_cuenta", "tipo_cartera", "grupo_empleo", "grado_estudios", "estado_civil",
                         "sector_laboral", "comprobante_ingresos"]
OBJETIVO = "incumplimiento"
