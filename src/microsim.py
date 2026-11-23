"""Microsimulación de la cartera FOVISSSTE en UMA (versión 2 del dataset sintético).

QUÉ CAMBIA FRENTE A LA VERSIÓN 1 (`sintetico.py`)
En la versión 1 el incumplimiento salía de una fórmula con coeficientes elegidos a
mano y el perfil venía de hipotecas aseguradas (CNSF), no de FOVISSSTE. Aquí el
incumplimiento NO se sortea: resulta de aplicar mes a mes las reglas oficiales del
crédito a cada acreditado.

    pago del mes   = 30 % del sueldo básico (+ aportaciones de la dependencia)   si está activo
                   = 30 % de la pensión                                         si está pensionado
                   = nada, salvo que pague por su cuenta                        si dejó el servicio
    obligación     = mensualidad fijada al originar, en unidades; en pesos sube con la unidad
    adeudo vencido = suma de (obligación - pago) cuando el pago no alcanza
    deteriorado    = adeudo vencido de 6 mensualidades o más (umbral de los programas oficiales)

Así, quién cae en mora depende de cómo evoluciona su ingreso frente a la unidad,
de si se pensiona, deja el servicio o su dependencia deja de enterar descuentos.

CADA PARÁMETRO DECLARA SU TIPO (tabla `PARAMETROS`)
- oficial:   regla publicada (ley, acuerdo del DOF, folleto de FOVISSSTE).
- dato:      medido en una base del proyecto (TFOVIS 14U, créditos otorgados, series oficiales).
- calibrado: ajustado para que la simulación reproduzca TFOVIS 14U (notebook 05).
- supuesto:  sin fuente directa; se declara y se prueba su sensibilidad.

Convenciones: montos en pesos corrientes; tasas anuales en decimales; meses como
índice entero k = (año - 2007) * 12 + (mes - 1).
"""
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .utils import EXTERNAL, RAW, leer_csv

ANIO_BASE = 2007
K_CORTE = (2026 - ANIO_BASE) * 12 + 9          # octubre de 2026: fecha de la foto actual
K_T0 = K_CORTE - 12                             # octubre de 2025: fecha de la foto para predecir


def k_de(anio, mes):
    return (anio - ANIO_BASE) * 12 + (mes - 1)


def fecha_de(k):
    return pd.Timestamp(year=ANIO_BASE + k // 12, month=k % 12 + 1, day=1)


# ------------------------------------------------------------------ parámetros
@dataclass
class Parametro:
    valor: object
    tipo: str            # oficial | dato | calibrado | supuesto
    fuente: str
    nota: str = ""


PARAMETROS = {
    # --- reglas del crédito
    "descuento_sueldo": Parametro(0.30, "oficial", "Folleto de créditos FOVISSSTE (gob.mx); Acuerdo 10.02.E.2025",
                                  "Descuento por nómina de 30 % del sueldo básico; al pensionarse, 30 % de la pensión"),
    "plazo_meses": Parametro(360, "oficial", "Folleto de créditos FOVISSSTE; art. 185 Ley del ISSSTE", "30 años"),
    "plazo_meses_pensionados": Parametro(240, "oficial", "Reglas del crédito para pensionados (hasta 20 años), según guías públicas",
                                         "Por confirmar en las Reglas de Otorgamiento"),
    "tasa_por_veces_uma": Parametro({2: 0.040, 3: 0.045, 4: 0.0475, 5: 0.050, 6: 0.0525, 7: 0.055, 99: 0.060}, "oficial",
                                    "Acuerdo 17.1389.2025 (SIDOF 5763196): rango de 2 a 6 % con descuentos por nivel salarial; folleto: 4 a 6 %",
                                    "Tasa base 6 % menos el descuento del tramo salarial. Se aplica también a créditos anteriores (supuesto)"),
    "tope_monto_veces_uma_mensual": Parametro(520, "supuesto", "Monto máximo del crédito tradicional reportado como 520 UMA mensuales (fuente secundaria)",
                                              "Verificar en las Reglas de Otorgamiento"),
    # --- medidos en TFOVIS 14U (2014-2024)
    "aportacion_sobre_descuento": Parametro(0.107, "dato", "TFOVIS 14U: aportaciones de dependencias / descuento sobre nómina, 2014-2024",
                                            "Las aportaciones de 5 % a la subcuenta de vivienda se aplican al crédito"),
    "prepago_anual": Parametro(0.0129, "dato", "TFOVIS 14U: principal de créditos prepagados / saldo de principal, promedio 2014-2024", ""),
    # --- calibrados contra TFOVIS 14U (notebook 05)
    "crecimiento_real_sueldo": Parametro(0.020, "calibrado", "Ajustado a la amortización regular y los intereses vencidos de TFOVIS 14U, 2014-2024 (notebook 05)",
                                         "Crecimiento anual medio del sueldo básico por encima de la unidad del crédito; se usa antes de 2019 y en las proyecciones. "
                                         "Puede estar sobrestimado: el fideicomiso tiene créditos más antiguos que la cohorte simulada"),
    "baja_anual": Parametro(0.006, "calibrado", "Ajustado a los intereses vencidos de TFOVIS 14U",
                            "Probabilidad anual de dejar el servicio público (se pierde el descuento por nómina)"),
    # --- supuestos declarados
    "aumento_salarial_sector_publico": Parametro({2019: 0.0335, 2020: 0.053, 2021: 0.054, 2022: 0.035, 2023: 0.077,
                                                  2024: 0.067, 2025: 0.090, 2026: 0.090}, "dato",
                                                 "Acuerdos SHCP-FSTSE (rama administrativa y servicios generales; salario y prestaciones, ponderado): "
                                                 "El Financiero, La Razón, La Jornada, La Silla Rota, Urbe Económica, 2019-2026",
                                                 "Aumento nominal de enero. 2019 solo incluye el 3.35 % ordinario. Maestros y rama médica negocian aparte. "
                                                 "Antes de 2019 el sueldo crece con la unidad más el crecimiento real calibrado"),
    "dispersion_crecimiento_sueldo": Parametro(0.040, "calibrado", "Ajustado a los 76 mil créditos de activos deteriorados que FOVISSSTE identificó en 2026",
                                               "Desviación entre personas del crecimiento anual del sueldo"),
    "choque_anual_sueldo": Parametro(0.030, "supuesto", "", "Variación aleatoria anual del sueldo (log)"),
    "piso_salario_minimo": Parametro(True, "supuesto", "Art. 123 constitucional: ningún salario puede ser inferior al mínimo",
                                     "El sueldo básico no baja del salario mínimo; da un canal real a la brecha SM-UMA"),
    "edad_retiro": Parametro((60, 3, 55, 68), "supuesto", "", "Normal(media, desviación) recortada a [mín, máx]"),
    "reemplazo_pension": Parametro((0.60, 1.00), "supuesto", "", "Pensión / sueldo básico al retiro, uniforme"),
    "pago_directo_tras_baja": Parametro(0.25, "supuesto", "", "Proporción que sigue pagando por su cuenta al dejar el servicio"),
    "dependencia_morosa_anual": Parametro(0.02, "supuesto", "Los programas excluyen a 'dependencias morosas': el fenómeno existe",
                                          "Probabilidad anual de que la dependencia deje de enterar descuentos de 3 a 9 meses"),
    "mujeres": Parametro(0.50, "supuesto", "Provisional hasta descargar el SNIIV", ""),
    "edad_origen": Parametro({"29 o menos": (0.20, 22, 29), "30 a 59": (0.78, 30, 59), "60 o más": (0.02, 60, 70)}, "supuesto",
                             "Provisional hasta descargar el SNIIV (grupos del cubo FOVISSSTE)", "Proporción, edad mínima y máxima"),
    "rango_salarial": Parametro({"2.6 o menos": (0.15, 1.5, 2.6), "2.61 a 4.00": (0.35, 2.61, 4.0), "4.01 a 6.00": (0.30, 4.01, 6.0),
                                 "6.01 a 9.00": (0.13, 6.01, 9.0), "9.01 a 12.00": (0.04, 9.01, 12.0), "Más de 12": (0.03, 12.01, 16.0)},
                                "supuesto", "Provisional hasta descargar el SNIIV (rangos del cubo FOVISSSTE, en veces la unidad mensual)",
                                "Proporción, mínimo y máximo de veces la unidad"),
    # --- población
    "tipos_incluidos": Parametro(["credito_tradicional", "credito_subsidio", "credito_pensionados", "credito_conyugales"], "dato",
                                 "Créditos FOVISSSTE otorgados por tipo y entidad, 2007-2025 (datos.gob.mx)",
                                 "Se excluyen cofinanciados (Aliados, Respaldados) y créditos en pesos, como hacen los programas"),
    "n_creditos": Parametro(60_000, "supuesto", "", "Tamaño de la muestra simulada; cada crédito representa a varios"),
    "semilla": Parametro(801, "supuesto", "", ""),
}


def valores(cambios=None):
    """Diccionario plano de valores, con cambios opcionales (para sensibilidad)."""
    v = {k: p.valor for k, p in PARAMETROS.items()}
    v.update(cambios or {})
    return v


def tabla_parametros():
    return pd.DataFrame([{"parametro": k, "valor": str(p.valor), "tipo": p.tipo, "fuente": p.fuente, "nota": p.nota}
                         for k, p in PARAMETROS.items()])


# ------------------------------------------------------------------ series oficiales
# Salario mínimo general (zona A) diario 2007-2015. 2014 y 2015 coinciden con el valor de la unidad
# del reporte TFOVIS 14U; 2007-2013 están PENDIENTES de cotejar contra CONASAMI.
SM_2007_2015 = {2007: 50.57, 2008: 52.59, 2009: 54.80, 2010: 57.46, 2011: 59.82,
                2012: 62.33, 2013: 64.76, 2014: 67.29, 2015: 70.10}
DIAS_MES = 30.4


@dataclass
class Serie:
    unidad: np.ndarray          # valor mensual de la unidad del crédito (pesos)
    sm: np.ndarray              # salario mínimo mensual (pesos)
    revalua: np.ndarray         # True en los meses en que cambia la unidad
    escenario: dict = field(default_factory=dict)


def serie(hasta_k=K_CORTE, inflacion_futura=0.04):
    """Unidad del crédito y salario mínimo, mes a mes.

    Hasta 2016 la unidad es el salario mínimo (cambia en enero); desde 2017 es la UMA
    (cambia en febrero). Lo confirma el reporte TFOVIS 14U. Después de octubre de 2026
    ambas crecen con la inflación del escenario (supuesto).
    """
    t = leer_csv(EXTERNAL / "uma_salario_minimo_2016_2026.csv").set_index("anio")
    uma = t["uma_diaria"].to_dict()
    smd = {**SM_2007_2015, **t["salario_minimo_diario"].to_dict()}
    ultimo = max(uma)
    n = hasta_k + 1
    U, S = np.empty(n), np.empty(n)
    for k in range(n):
        a, m = ANIO_BASE + k // 12, k % 12 + 1
        if a > ultimo:
            uma.setdefault(a, uma[a - 1] * (1 + inflacion_futura))
            smd.setdefault(a, smd[a - 1] * (1 + inflacion_futura))
        if a <= 2016:
            u = smd[a]
        else:
            u = uma[a] if m >= 2 else uma[a - 1] if a - 1 >= 2017 else smd[2016]
        U[k], S[k] = u * DIAS_MES, smd[a] * DIAS_MES
    rev = np.zeros(n, dtype=bool)
    rev[1:] = U[1:] != U[:-1]
    return Serie(U, S, rev, {"inflacion_futura": inflacion_futura})


# ------------------------------------------------------------------ población
ACTIVO, PENSIONADO, BAJA = 0, 1, 2
UNIDAD, PESOS = 0, 1
VIGENTE, LIQUIDADO, PREPAGADO, VENCIDO_CON_SALDO = 0, 1, 2, 3
ESTADO_LAB = {ACTIVO: "Activo", PENSIONADO: "Pensionado", BAJA: "Fuera del servicio"}
CIERRE = {VIGENTE: "Vigente", LIQUIDADO: "Liquidado", PREPAGADO: "Prepagado", VENCIDO_CON_SALDO: "Plazo vencido con saldo"}


def _otorgados(tipos):
    """Créditos FOVISSSTE otorgados por año, entidad y tipo (cierre de diciembre = total del año)."""
    t = leer_csv(RAW / "data-2026-10-26.csv")
    t["entidad"] = t["entidad_federativa"].replace(
        {"Distrito Federal": "Ciudad de México", "Ciudad de Mexico": "Ciudad de México", "Mexico": "Estado de México"})
    t = t[(t["mes"] == "Diciembre") & t["anio"].between(2007, 2025)]
    largo = t.melt(id_vars=["anio", "entidad"], value_vars=tipos, var_name="tipo", value_name="creditos")
    largo = largo.groupby(["anio", "entidad", "tipo"], as_index=False)["creditos"].sum()
    return largo[largo["creditos"] > 0].reset_index(drop=True)


def _perfil_sniiv():
    """Perfil (sexo, grupo de edad, rango salarial) por año desde el cubo FOVISSSTE del SNIIV, si ya se descargó.

    OJO: el archivo trae la entidad (`cve_ent`), pero aquí se SUMAN todas las entidades. El perfil es nacional
    por año de origen; lo que distingue a una entidad (p. ej. la Ciudad de México) son sus conteos reales de
    créditos otorgados por año y tipo (`_otorgados`). Usar `cve_ent` es una mejora pendiente.
    """
    ruta = RAW / "sniiv" / "fovissste_perfil.csv"
    if not ruta.exists():
        return None
    p = pd.read_csv(ruta)
    p = p[(p["anio"] > 0) & (p["grupo_edad"] != "No disponible") & (p["rango_salarial"] != "No disponible")]
    return p.groupby(["anio", "sexo", "grupo_edad", "rango_salarial"], as_index=False)["acciones"].sum()


def poblacion(p=None):
    """Muestra de créditos originados 2007-2025 con sus condiciones al origen.

    La muestra es NACIONAL: se sortean `n_creditos` de la tabla de créditos otorgados por año, entidad y tipo,
    con peso igual al número de créditos de cada celda. El factor de expansión (`attrs["expansion"]`) es único
    para todo el país. La Ciudad de México es el subconjunto con `es_cdmx == 1`; no se ajusta por separado.
    """
    p = valores(p)
    rng = np.random.default_rng(p["semilla"])
    n = p["n_creditos"]
    S = serie()

    celdas = _otorgados(p["tipos_incluidos"])
    w = celdas["creditos"].to_numpy(float)
    idx = rng.choice(len(celdas), size=n, p=w / w.sum())
    df = celdas.iloc[idx][["anio", "entidad", "tipo"]].reset_index(drop=True).rename(columns={"anio": "anio_origen"})
    df["mes_origen"] = rng.integers(1, 13, n)
    df["k_origen"] = k_de(df["anio_origen"], df["mes_origen"])
    df["es_cdmx"] = (df["entidad"] == "Ciudad de México").astype(int)
    df["tipo"] = df["tipo"].str.replace("credito_", "").map(
        {"tradicional": "Tradicional", "subsidio": "Con subsidio", "pensionados": "Pensionados", "conyugales": "Conyugal"})
    df.attrs["expansion"] = w.sum() / n
    df.attrs["otorgados"] = int(w.sum())

    # ---- perfil: SNIIV si existe; si no, distribuciones provisionales declaradas
    sniiv = _perfil_sniiv()
    rangos, edades = p["rango_salarial"], p["edad_origen"]
    if sniiv is not None:
        df["fuente_perfil"] = "SNIIV"
        sexo, gedad, rsal = [], [], []
        for a, g in df.groupby("anio_origen").groups.items():
            s = sniiv[sniiv["anio"] == a]
            s = s if len(s) else sniiv
            j = rng.choice(len(s), size=len(g), p=(s["acciones"] / s["acciones"].sum()).to_numpy())
            df.loc[g, "sexo"] = s["sexo"].to_numpy()[j]
            df.loc[g, "grupo_edad"] = s["grupo_edad"].to_numpy()[j]
            df.loc[g, "rango_salarial"] = s["rango_salarial"].to_numpy()[j]
    else:
        df["fuente_perfil"] = "Provisional"
        df["sexo"] = np.where(rng.random(n) < p["mujeres"], "Mujer", "Hombre")
        e = list(edades)
        df["grupo_edad"] = np.array(e)[rng.choice(len(e), size=n, p=[edades[x][0] for x in e])]
        r = list(rangos)
        df["rango_salarial"] = np.array(r)[rng.choice(len(r), size=n, p=[rangos[x][0] for x in r])]
    # Los créditos para pensionados se otorgan a personas ya pensionadas
    pens = (df["tipo"] == "Pensionados").to_numpy()
    df.loc[pens, "grupo_edad"] = "60 o más"

    lo = df["grupo_edad"].map({k: v[1] for k, v in edades.items()}).to_numpy(float)
    hi = df["grupo_edad"].map({k: v[2] for k, v in edades.items()}).to_numpy(float)
    df["edad_origen"] = np.floor(lo + rng.random(n) * (hi - lo + 1)).astype(int)
    lo = df["rango_salarial"].map({k: v[1] for k, v in rangos.items()}).to_numpy(float)
    hi = df["rango_salarial"].map({k: v[2] for k, v in rangos.items()}).to_numpy(float)
    df["veces_unidad_origen"] = (lo + rng.random(n) * (hi - lo)).round(3)

    # ---- condiciones al origen (reglas oficiales)
    U0 = S.unidad[df["k_origen"]]
    ingreso0 = df["veces_unidad_origen"].to_numpy() * U0
    tramos = p["tasa_por_veces_uma"]
    limites = np.array(sorted(tramos))
    df["tasa_anual"] = np.array([tramos[x] for x in limites])[np.searchsorted(limites, df["veces_unidad_origen"].to_numpy(), side="left")]
    df["plazo_meses"] = np.where(pens, p["plazo_meses_pensionados"], p["plazo_meses"])
    tm = df["tasa_anual"].to_numpy() / 12
    factor = (1 - (1 + tm) ** (-df["plazo_meses"].to_numpy())) / tm
    oblig = p["descuento_sueldo"] * ingreso0
    monto = oblig * factor
    tope = p["tope_monto_veces_uma_mensual"] * U0
    topado = monto > tope
    monto = np.minimum(monto, tope)
    oblig = np.where(topado, monto / factor, oblig)
    df["ingreso_origen"] = ingreso0.round(2)
    df["monto_original"] = monto.round(2)
    df["obligacion_origen"] = oblig.round(2)
    df["monto_topado"] = topado.astype(int)

    # ---- indicadores de brecha SM-UMA (series oficiales)
    df["brecha_sm_uma_origen"] = (S.sm[df["k_origen"]] / U0).round(3)

    # ---- características individuales que no se observan al originar (supuestos)
    m, de, mn, mx = p["edad_retiro"]
    df["lat_edad_retiro"] = np.clip(rng.normal(m, de, n), mn, mx).round(1)
    df["lat_reemplazo"] = rng.uniform(*p["reemplazo_pension"], n)
    df["lat_crecimiento_real"] = rng.normal(p["crecimiento_real_sueldo"], p["dispersion_crecimiento_sueldo"], n)
    df.insert(0, "id_credito", [f"F{str(i).zfill(6)}" for i in range(1, n + 1)])
    return df


# ------------------------------------------------------------------ motor
class Cartera:
    """Estado de todos los créditos, avanzado mes a mes con las reglas del crédito."""

    CAMPOS_FOTO = ["cierre", "estado_lab", "denominacion", "principal", "int_vencido", "adeudo", "obligacion",
                   "pago_fijo", "tasa", "pago_mes", "pagado_acum", "meses_sin_nomina", "sueldo",
                   "pension", "quita_fin", "k_cierre", "meses_dep_morosa"]

    def __init__(self, pob, p=None):
        self.p = valores(p)
        self.pob = pob
        n = len(pob)
        self.n = n
        self.inicio = pob["k_origen"].to_numpy()
        self.fin_plazo = self.inicio + pob["plazo_meses"].to_numpy()
        self.edad0 = pob["edad_origen"].to_numpy(float)
        self.edad_retiro = pob["lat_edad_retiro"].to_numpy()
        self.reemplazo = pob["lat_reemplazo"].to_numpy()
        self.crec = pob["lat_crecimiento_real"].to_numpy()
        pens = (pob["tipo"] == "Pensionados").to_numpy()
        self.cierre = np.full(n, VIGENTE)
        self.k_cierre = np.full(n, -1)
        self.estado_lab = np.where(pens, PENSIONADO, ACTIVO)
        self.denominacion = np.full(n, UNIDAD)
        self.tasa = pob["tasa_anual"].to_numpy(float).copy()
        self.principal = pob["monto_original"].to_numpy(float).copy()
        self.obligacion = pob["obligacion_origen"].to_numpy(float).copy()
        self.pago_fijo = np.zeros(n)
        self.int_vencido = np.zeros(n)
        self.adeudo = np.zeros(n)
        self.pago_mes = np.zeros(n)
        self.pagado_acum = np.zeros(n)
        self.meses_sin_nomina = np.zeros(n)
        ingreso0 = pob["ingreso_origen"].to_numpy(float)
        self.sueldo = np.where(pens, 0.0, ingreso0)
        self.pension = np.where(pens, ingreso0, 0.0)
        self.paga_directo = np.zeros(n, dtype=bool)
        self.meses_dep_morosa = np.zeros(n)
        self.meses_sin_interes = np.zeros(n)
        self.quita_fin = np.zeros(n)
        self.k = None

    # -- utilidades
    def subconjunto(self, mask):
        """Copia de la cartera con solo los créditos de `mask` (para proyectar programas)."""
        nueva = object.__new__(Cartera)
        nueva.__dict__ = {k: (v[mask].copy() if isinstance(v, np.ndarray) and v.shape[:1] == (self.n,) else v)
                          for k, v in self.__dict__.items()}
        nueva.pob = self.pob[mask].reset_index(drop=True)
        nueva.n = int(mask.sum())
        return nueva

    def vigentes(self, k):
        return (self.cierre == VIGENTE) & (self.inicio <= k)

    def foto(self, k):
        d = {c: getattr(self, c).copy() for c in self.CAMPOS_FOTO}
        d["k"] = k
        d["vigente"] = self.vigentes(k)
        d["edad"] = self.edad0 + (k - self.inicio) / 12
        return d

    def _cerrar(self, mask, motivo, k):
        self.cierre[mask] = motivo
        self.k_cierre[mask] = k

    # -- simulación
    def correr(self, k_ini, k_fin, S, rng, fotos=(), cohorte=None, descuento=None):
        """Avanza de k_ini a k_fin (inclusive). `fotos`: meses a guardar. `cohorte`: (mes, máscara de
        años de origen) para registrar los agregados que se comparan con TFOVIS. `descuento`: factor
        de valor presente por mes (arreglo indexado por k); si se da, acumula el valor presente de lo
        cobrado (`vp_cobrado`) y de los saldos que quedan al vencer el plazo (`vp_quita_fin`)."""
        if descuento is not None:
            self.vp_cobrado = np.zeros(self.n)
            self.vp_quita_fin = np.zeros(self.n)
        p = self.p
        h_baja = 1 - (1 - p["baja_anual"]) ** (1 / 12)
        h_prep = 1 - (1 - p["prepago_anual"]) ** (1 / 12)
        h_dm = 1 - (1 - p["dependencia_morosa_anual"]) ** (1 / 12)
        kappa = p["descuento_sueldo"] * p["aportacion_sobre_descuento"]
        d = p["descuento_sueldo"]
        aumentos = {a: g for a, g in p["aumento_salarial_sector_publico"].items() if a <= ANIO_BASE + K_CORTE // 12}
        salida, registro = {}, []
        en_cohorte = np.zeros(self.n, dtype=bool)
        for k in range(k_ini, k_fin + 1):
            v = self.vigentes(k)
            Uk = S.unidad[k]
            # 1. Revaluación de los saldos en unidades; las pensiones se actualizan con la inflación (≈ unidad)
            if S.revalua[k]:
                f = Uk / S.unidad[k - 1]
                m = v & (self.denominacion == UNIDAD)
                for a in (self.principal, self.int_vencido, self.adeudo, self.obligacion):
                    a[m] *= f
                self.pension[v] *= f
            # 2. Aumento anual del sueldo (enero) y piso del salario mínimo
            act = v & (self.estado_lab == ACTIVO)
            if k % 12 == 0:
                anio = ANIO_BASE + k // 12
                z = rng.normal(0, p["choque_anual_sueldo"], self.n)
                if anio in aumentos:
                    f = (1 + aumentos[anio]) * np.exp(self.crec - p["crecimiento_real_sueldo"] + z)
                else:
                    f = S.unidad[min(k + 5, len(S.unidad) - 1)] / S.unidad[k - 7] * np.exp(self.crec + z)
                self.sueldo[act] *= f[act]
            if p["piso_salario_minimo"]:
                self.sueldo[act] = np.maximum(self.sueldo[act], S.sm[k])
            # 3. Cambios de situación
            edad = self.edad0 + (k - self.inicio) / 12
            ret = act & (edad >= self.edad_retiro)
            self.estado_lab[ret] = PENSIONADO
            self.pension[ret] = self.reemplazo[ret] * self.sueldo[ret]
            act &= ~ret
            u = rng.random((4, self.n))
            baja = act & (u[0] < h_baja)
            self.estado_lab[baja] = BAJA
            self.paga_directo[baja] = u[1][baja] < p["pago_directo_tras_baja"]
            act &= ~baja
            nuevo_dm = act & (self.meses_dep_morosa <= 0) & (u[2] < h_dm)
            self.meses_dep_morosa[nuevo_dm] = rng.integers(3, 10, nuevo_dm.sum())
            prep = v & (u[3] < h_prep)
            self._cerrar(prep, PREPAGADO, k)
            if descuento is not None:                      # el prepago entrega el saldo completo
                self.vp_cobrado[prep] += (self.principal[prep] + self.int_vencido[prep]) * descuento[k]
            v &= ~prep
            act &= ~prep
            # 4. Pago del mes
            pen = v & (self.estado_lab == PENSIONADO)
            baj = v & (self.estado_lab == BAJA)
            sueldo, pension = self.sueldo, self.pension
            fijo = self.pago_fijo > 0
            pago = np.zeros(self.n)
            pago_act = np.where(fijo, self.pago_fijo, d * sueldo) + kappa * sueldo
            dm = act & (self.meses_dep_morosa > 0)
            pago[act & ~dm] = pago_act[act & ~dm]
            self.meses_dep_morosa[dm] -= 1
            pago[pen] = np.where(fijo[pen], np.minimum(self.pago_fijo[pen], d * pension[pen]), d * pension[pen])
            directo = baj & self.paga_directo
            pago[directo] = np.where(fijo[directo], self.pago_fijo[directo], self.obligacion[directo])
            nomina = act & ~dm
            self.meses_sin_nomina[v] = np.where(nomina[v], 0, self.meses_sin_nomina[v] + 1)
            # 5. Intereses, amortización y adeudo vencido
            tm = np.where(self.meses_sin_interes > 0, 0.0, self.tasa / 12)
            self.meses_sin_interes[v & (self.meses_sin_interes > 0)] -= 1
            interes = np.where(v, self.principal * tm, 0.0)
            debido = self.int_vencido + interes
            cubre = pago >= debido
            amort = np.where(v & cubre, np.minimum(pago - debido, self.principal), 0.0)
            int_pagado = np.where(v, np.minimum(pago, debido), 0.0)
            self.int_vencido = np.where(v, np.where(cubre, 0.0, debido - pago), self.int_vencido)
            self.principal -= amort
            exigible = np.where(fijo, self.pago_fijo, self.obligacion)
            self.adeudo = np.where(v, np.maximum(self.adeudo + exigible - pago, 0.0), self.adeudo)
            self.pago_mes = np.where(v, pago, self.pago_mes)
            self.pagado_acum += np.where(v, pago, 0.0)
            # 6. Cierres: liquidado o fin del plazo con saldo
            liq = v & (self.principal <= 0.01) & (self.int_vencido <= 0.01)
            self._cerrar(liq, LIQUIDADO, k)
            fin = v & ~liq & (k + 1 >= self.fin_plazo)
            self.quita_fin[fin] = self.principal[fin] + self.int_vencido[fin]
            self._cerrar(fin, VENCIDO_CON_SALDO, k)
            if descuento is not None:
                self.vp_cobrado += pago * descuento[k]
                self.vp_quita_fin[fin] += self.quita_fin[fin] * descuento[k]
            # 7. Registro de la cohorte comparable con TFOVIS 14U
            if cohorte is not None:
                k_sel, mask = cohorte
                if k == k_sel:
                    en_cohorte = v & mask & (self.adeudo < self.obligacion)
                if k >= k_sel:
                    c = en_cohorte & (v | prep)
                    registro.append({"k": k, "principal": self.principal[en_cohorte & v].sum(),
                                     "amort_regular": amort[c].sum(), "interes_devengado": interes[c].sum(),
                                     "interes_pagado": int_pagado[c].sum(), "int_vencido": self.int_vencido[en_cohorte & v].sum(),
                                     "prepago": 0.0, "unidad": Uk})
            if k in fotos:
                salida[k] = self.foto(k)
        self.k = k_fin
        return salida, pd.DataFrame(registro)


# ------------------------------------------------------------------ calibración contra TFOVIS 14U
K_TFOVIS = k_de(2014, 2)      # primer mes del reporte TFOVIS 14U


def objetivo_tfovis():
    """Indicadores anuales del fideicomiso TFOVIS 14U (2014-2024), a partir del histórico limpio."""
    from .utils import PROCESSED, fecha_mes_es
    h = pd.read_csv(PROCESSED / "tfovis_14U_historico_2014_2025.csv", index_col=0)
    h.index = [fecha_mes_es(i) for i in h.index]
    col = lambda inicio: next(c for c in h.columns if c.startswith(inicio))
    h["anio"] = h.index.year
    g = h.groupby("anio").agg(saldo_ini=(col("Saldo Inicial de Principal"), "first"), saldo_fin=(col("Saldo Final de Principal"), "last"),
                              amort=("Amortización de Principal", "sum"), int_pag=(col("Intereses Pagados"), "sum"),
                              int_dev=(col("Intereses Devengados"), "sum"), int_fin=(col("Saldo Final de Intereses"), "last"),
                              meses=("Amortización de Principal", "size"))
    g = g[g.index <= 2024]
    medio = (g["saldo_ini"] + g["saldo_fin"]) / 2
    return pd.DataFrame({"amort_regular_pct": 100 * g["amort"] / medio * 12 / g["meses"],
                         "int_vencidos_pct": 100 * g["int_fin"] / g["saldo_fin"],
                         "int_pagados_sobre_devengados": g["int_pag"] / g["int_dev"]})


def cohorte_tfovis(p=None, n=20_000):
    """Simula la cohorte comparable con TFOVIS 14U: créditos originados 2007-2013, vigentes y al
    corriente en febrero de 2014 (un fideicomiso se forma con créditos sin atraso). Regresa los
    mismos indicadores anuales que `objetivo_tfovis`."""
    cambios = dict(p or {}, n_creditos=n)
    pob = poblacion(cambios)
    S = serie()
    c = Cartera(pob, cambios)
    rng = np.random.default_rng(valores(cambios)["semilla"] + 1)
    mask = pob["anio_origen"].to_numpy() <= 2013
    _, reg = c.correr(0, k_de(2024, 12), S, rng, cohorte=(K_TFOVIS, mask))
    reg["anio"] = ANIO_BASE + reg["k"] // 12
    g = reg.groupby("anio").agg(amort=("amort_regular", "sum"), dev=("interes_devengado", "sum"), pag=("interes_pagado", "sum"),
                                p_ini=("principal", "first"), p_fin=("principal", "last"), iv=("int_vencido", "last"),
                                meses=("k", "size"))
    medio = (g["p_ini"] + g["p_fin"]) / 2
    return pd.DataFrame({"amort_regular_pct": 100 * g["amort"] / medio * 12 / g["meses"],
                         "int_vencidos_pct": 100 * g["iv"] / g["p_fin"],
                         "int_pagados_sobre_devengados": g["pag"] / g["dev"]})


def error_calibracion(sim, obj, peso_intereses=2.0):
    """Error cuadrático medio de las dos series que se ajustan (en puntos porcentuales).

    Los intereses vencidos se comparan como aumento desde 2014: el fideicomiso arrancó con
    0.5 % de intereses vencidos y la cohorte simulada arranca al corriente."""
    e1 = (sim["amort_regular_pct"] - obj["amort_regular_pct"]) ** 2
    d_sim = sim["int_vencidos_pct"] - sim["int_vencidos_pct"].iloc[0]
    d_obj = obj["int_vencidos_pct"] - obj["int_vencidos_pct"].iloc[0]
    e2 = (d_sim - d_obj) ** 2
    return float(np.sqrt(e1.mean() + peso_intereses * e2.mean()))


# ------------------------------------------------------------------ corrida histórica y tabla final
def correr_historia(p=None, pob=None, n=None):
    """Simula 2007 a octubre de 2026. Regresa (cartera a la fecha de corte, población, fotos)."""
    cambios = dict(p or {})
    if n is not None:
        cambios["n_creditos"] = n
    pob = poblacion(cambios) if pob is None else pob
    S = serie()
    c = Cartera(pob, cambios)
    rng = np.random.default_rng(valores(cambios)["semilla"] + 1)
    fotos, _ = c.correr(0, K_CORTE, S, rng, fotos=(K_T0 - 12, K_T0, K_CORTE))
    return tabla(pob, fotos, S), pob, fotos, c


def _estado(saldo, monto, meses_venc):
    return np.where(meses_venc >= 6, "Deteriorado", np.where(saldo > monto, "Ilusión de pago", "Sano"))


def tabla(pob, fotos, S):
    """Una fila por crédito con su situación en octubre de 2025 (variables del modelo) y en octubre de 2026 (resultado)."""
    a, f0, f1 = fotos[K_T0 - 12], fotos[K_T0], fotos[K_CORTE]
    df = pob.copy()
    U0 = S.unidad[df["k_origen"]]

    def meses_venc(f):
        exig = np.where(f["pago_fijo"] > 0, f["pago_fijo"], f["obligacion"])
        return np.where(exig > 0, f["adeudo"] / exig, 0.0)

    for sufijo, f in (("_t0", f0), ("_corte", f1)):
        k = f["k"]
        saldo = f["principal"] + f["int_vencido"]
        df["vigente" + sufijo] = f["vigente"].astype(int)
        df["situacion" + sufijo] = pd.Series(f["estado_lab"]).map(ESTADO_LAB).to_numpy()
        df["edad" + sufijo] = f["edad"].round(1)
        df["saldo" + sufijo] = saldo.round(2)
        df["obligacion" + sufijo] = f["obligacion"].round(2)
        df["pago_mes" + sufijo] = f["pago_mes"].round(2)
        df["meses_vencidos" + sufijo] = meses_venc(f).round(2)
        df["estado" + sufijo] = _estado(saldo, df["monto_original"].to_numpy(), meses_venc(f))
        df["ingreso" + sufijo] = np.where(f["estado_lab"] == ACTIVO, f["sueldo"],
                                          np.where(f["estado_lab"] == PENSIONADO, f["pension"], 0.0))
        df["ingreso" + sufijo] = df["ingreso" + sufijo].round(2)
    df["cierre_corte"] = pd.Series(f1["cierre"]).map(CIERRE).to_numpy()
    for sufijo, f in (("_t0", f0), ("_corte", f1)):
        df.loc[~f["vigente"], "estado" + sufijo] = pd.Series(f["cierre"]).map(CIERRE).to_numpy()[~f["vigente"]]

    # Variables observables en octubre de 2025 (las que tendría la institución)
    df["antiguedad_anios_t0"] = ((K_T0 - df["k_origen"]) / 12).round(2)
    df["saldo_sobre_monto_t0"] = (df["saldo_t0"] / df["monto_original"]).round(4)
    df["pagado_sobre_monto_t0"] = (f0["pagado_acum"] / df["monto_original"]).round(4)
    df["obligacion_sobre_ingreso_t0"] = np.where(df["ingreso_t0"] > 0, df["obligacion_t0"] / df["ingreso_t0"], np.nan).round(4)
    df["pago_sobre_obligacion_t0"] = np.where(df["obligacion_t0"] > 0, df["pago_mes_t0"] / df["obligacion_t0"], np.nan).round(4)
    df["meses_vencidos_hace_un_anio"] = meses_venc(a).round(2)
    df["cambio_meses_vencidos_12m"] = (df["meses_vencidos_t0"] - df["meses_vencidos_hace_un_anio"]).round(2)
    df["meses_sin_descuento_nomina_t0"] = f0["meses_sin_nomina"]
    df["factor_actualizacion_t0"] = (S.unidad[K_T0] / U0).round(4)
    df["brecha_acumulada_t0"] = ((S.sm[K_T0] / S.sm[df["k_origen"]]) / df["factor_actualizacion_t0"]).round(4)
    df["quita_fin_corte"] = f1["quita_fin"].round(2)

    # Objetivo para los modelos: entre los vigentes en octubre de 2025 con menos de 6 mensualidades
    # vencidas, ¿llegan a 6 o más en los 12 meses siguientes?
    en_riesgo = (df["vigente_t0"] == 1) & (df["meses_vencidos_t0"] < 6)
    df["en_riesgo_t0"] = en_riesgo.astype(int)
    llega = (df["vigente_corte"] == 1) & (df["meses_vencidos_corte"] >= 6)
    df["llega_a_6_meses_vencidos"] = np.where(en_riesgo, llega.astype(int), -1)
    return df


# Variables que la institución observa en octubre de 2025 (sin fuga de información)
VARIABLES_NUMERICAS = ["anio_origen", "antiguedad_anios_t0", "edad_origen", "edad_t0", "veces_unidad_origen", "tasa_anual",
                       "monto_original", "ingreso_origen", "ingreso_t0", "saldo_t0", "obligacion_t0", "pago_mes_t0",
                       "saldo_sobre_monto_t0", "pagado_sobre_monto_t0", "obligacion_sobre_ingreso_t0", "pago_sobre_obligacion_t0",
                       "meses_vencidos_t0", "cambio_meses_vencidos_12m", "meses_sin_descuento_nomina_t0",
                       "factor_actualizacion_t0", "brecha_sm_uma_origen", "brecha_acumulada_t0"]
VARIABLES_BINARIAS = ["es_cdmx", "monto_topado"]
VARIABLES_CATEGORICAS = ["sexo", "tipo", "situacion_t0", "rango_salarial"]
OBJETIVO = "llega_a_6_meses_vencidos"
