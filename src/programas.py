"""Programas oficiales de FOVISSSTE aplicados a la cartera microsimulada.

Cada programa tiene una regla de elegibilidad y unas condiciones (tasa, pago, plazo,
quita). Se aplican a la cartera a la fecha de corte (octubre de 2026) y se proyecta
hacia adelante con el mismo motor de `microsim`, bajo un escenario de inflación.

Costo para la institución = valor presente de lo que cobraría sin programa menos
valor presente de lo que cobra con programa, en los mismos créditos y con los mismos
eventos aleatorios (números aleatorios comunes). Se descuenta a la tasa real de
referencia más la inflación del escenario, igual que `simulador.valor_presente`.

Fuentes de las reglas: ver `docs/sustento_parametros.md` y la investigación del
proyecto. Las condiciones que no están publicadas (definición de los grupos de pago
inicial de 2026, cálculo exacto de la quita) se resuelven con el criterio del
programa 2019-2024 y se declaran como supuesto.
"""
from dataclasses import dataclass

import numpy as np
import pandas as pd

from . import microsim as M

TASA_REAL_REFERENCIA = 0.0534        # tasa implícita de TFOVIS 14U (notebook 03)
ESCENARIOS = {"Inflación baja (3%)": 0.03, "Inflación base (4%)": 0.04, "Inflación alta (7%)": 0.07}
HORIZONTE = 360                      # meses proyectados después del corte
TASA_UMA_PESOS_2019 = 0.1054         # Acuerdo 30.1367.2019: tasa fija en pesos de la reestructura 2019-2024
TASA_REESTRUCTURA_2026 = 0.09        # Acuerdo 16.1394.2026: tasa fija en pesos de la reestructura de deteriorados


@dataclass
class Programa:
    clave: str
    nombre: str
    fuente: str
    elegibilidad: str
    condiciones: str


PROGRAMAS = {
    "uma_pesos_2019": Programa(
        "uma_pesos_2019", "Reestructura de UMA a pesos (2019-2024)",
        "Acuerdo 30.1367.2019, modificado (DOF 12-feb-2021); vigente hasta 2024",
        "Activo o pensionado; saldo en pesos mayor al monto original; adeudo vencido de 6 mensualidades o más",
        "Pesos; tasa fija 10.54 %; mensualidad fija de 30 % del sueldo básico o la pensión; plazo remanente; "
        "quita inicial por lo que esa mensualidad no alcanza a pagar"),
    "congelamiento_2025": Programa(
        "congelamiento_2025", "Congelamiento del saldo (diciembre de 2025)",
        "Políticas para reestructurar créditos deteriorados (DOF 1-dic-2025)",
        "Crédito de 10 años o más; saldo en pesos mayor al monto original; sin dependencia morosa",
        "Quita anual igual a la actualización de la UMA (el saldo y la obligación dejan de subir); "
        "tasa del contrato; plazo remanente"),
    "pensionados_2025": Programa(
        "pensionados_2025", "Apoyo a jubilados y pensionados (2025)",
        "Acuerdo 10.02.E.2025, línea 2",
        "Pensionado con crédito originado como activo; descuento de 30 % de la pensión",
        "Seis meses sin intereses; obligación ajustada a 30 % de la pensión; adeudo regularizado; "
        "quita del saldo que quede al vencer el plazo"),
    "deteriorados_2026": Programa(
        "deteriorados_2026", "Reestructura para créditos deteriorados (noviembre de 2026)",
        "Acuerdo 16.1394.2026 (DOF 11-nov-2026)",
        "Activo; crédito de 5 años o más; descuento por nómina en el último año; adeudo vencido de 6 mensualidades o más",
        "Pesos; tasa fija 9 %; pago fijo igual a la obligación vigente o al pago actual, el mayor; plazo remanente; "
        "quita inicial cuando el pago no alcanza (supuesto: mismo cálculo que 2019). No se modela el pago inicial por grupo"),
}

# Alternativas ilustrativas del equipo (no son programas oficiales): sirven para mostrar cómo
# se evalúa una propuesta en el Producto 3. Sus condiciones las decide el equipo.
ALTERNATIVAS = {
    "ampliacion_pensionados": Programa(
        "ampliacion_pensionados", "Alternativa A: reestructura 2026 extendida a pensionados",
        "Propuesta del equipo (ilustrativa)",
        "Pensionado con crédito originado como activo; adeudo vencido de 6 mensualidades o más",
        "Pesos; tasa fija 9 %; pago fijo de 30 % de la pensión; plazo remanente; quita inicial por lo que no alcance"),
    "preventiva_activos": Programa(
        "preventiva_activos", "Alternativa B: conversión preventiva para activos en ilusión de pago",
        "Propuesta del equipo (ilustrativa)",
        "Activo; crédito de 5 años o más; saldo en pesos mayor al monto original; menos de 6 mensualidades vencidas",
        "Pesos; tasa fija 9 %; pago fijo igual al descuento actual (30 % del sueldo); plazo remanente; sin quita inicial"),
}


def _vp_anualidad(pago, tasa_anual, meses):
    tm = tasa_anual / 12
    return pago * (1 - (1 + tm) ** (-meses)) / tm


def elegibles(c, k=M.K_CORTE):
    """Máscaras de elegibilidad de cada programa, con el estado de la cartera en el mes k."""
    v = c.vigentes(k)
    saldo = c.principal + c.int_vencido
    monto = c.pob["monto_original"].to_numpy()
    meses_venc = np.where(c.obligacion > 0, c.adeudo / c.obligacion, 0.0)
    antig = (k - c.inicio) / 12
    act, pen = c.estado_lab == M.ACTIVO, c.estado_lab == M.PENSIONADO
    origen_activo = (c.pob["tipo"] != "Pensionados").to_numpy()
    return {
        "uma_pesos_2019": v & (act | pen) & (saldo > monto) & (meses_venc >= 6),
        "congelamiento_2025": v & (antig >= 10) & (saldo > monto) & (c.meses_dep_morosa <= 0),
        "pensionados_2025": v & pen & origen_activo,
        "deteriorados_2026": v & act & (antig >= 5) & (c.meses_sin_nomina < 12) & (meses_venc >= 6),
        "ampliacion_pensionados": v & pen & origen_activo & (meses_venc >= 6),
        "preventiva_activos": v & act & (antig >= 5) & (saldo > monto) & (meses_venc < 6),
    }


def aplicar(c, clave, mask, k=M.K_CORTE):
    """Aplica las condiciones del programa `clave` a los créditos de `mask` (modifica `c`).
    Regresa la quita inicial en pesos por crédito."""
    quita = np.zeros(c.n)
    if clave == "base" or not mask.any():
        return quita
    n_rem = np.maximum(c.fin_plazo - k - 1, 1)
    saldo = c.principal + c.int_vencido
    ingreso = np.where(c.estado_lab == M.PENSIONADO, c.pension, c.sueldo)
    d = c.p["descuento_sueldo"]

    def a_pesos(tasa, pago, con_quita=True):
        nonlocal quita
        vp = _vp_anualidad(pago, tasa, n_rem)
        q = np.where(mask & con_quita, np.maximum(saldo - vp, 0.0), 0.0)
        quita = q
        c.principal = np.where(mask, saldo - q, c.principal)
        c.int_vencido[mask] = 0.0
        c.adeudo[mask] = 0.0
        c.denominacion[mask] = M.PESOS
        c.tasa[mask] = tasa
        c.pago_fijo[mask] = pago[mask]
        c.obligacion[mask] = pago[mask]

    if clave == "uma_pesos_2019":
        a_pesos(TASA_UMA_PESOS_2019, d * ingreso)
    elif clave == "deteriorados_2026":
        a_pesos(TASA_REESTRUCTURA_2026, np.maximum(c.obligacion, d * ingreso))
    elif clave == "ampliacion_pensionados":
        a_pesos(TASA_REESTRUCTURA_2026, d * c.pension)
    elif clave == "preventiva_activos":
        a_pesos(TASA_REESTRUCTURA_2026, d * c.sueldo, con_quita=False)
    elif clave == "congelamiento_2025":
        c.denominacion[mask] = M.PESOS          # deja de actualizarse; conserva tasa y obligación vigentes
    elif clave == "pensionados_2025":
        c.meses_sin_interes[mask] = 6
        c.obligacion[mask] = d * c.pension[mask]
        c.adeudo[mask] = 0.0
    else:
        raise ValueError(clave)
    return quita


def proyectar(c, clave, mask, inflacion, semilla=2026, k=M.K_CORTE, horizonte=HORIZONTE):
    """Proyecta los créditos de `mask` con el programa `clave` (o 'base'). Regresa una tabla por crédito."""
    sub = c.subconjunto(mask)
    S = M.serie(hasta_k=k + horizonte, inflacion_futura=inflacion)
    m = np.arange(len(S.unidad)) - k
    descuento = np.where(m >= 1, 1 / ((1 + TASA_REAL_REFERENCIA / 12) ** m * (1 + inflacion) ** ((m - 1) // 12)), 0.0)
    saldo0 = sub.principal + sub.int_vencido
    pago_antes = sub.pago_mes.copy()
    ingreso0 = np.where(sub.estado_lab == M.PENSIONADO, sub.pension, np.where(sub.estado_lab == M.ACTIVO, sub.sueldo, 0.0))
    # Aportaciones de la dependencia (no salen del bolsillo del trabajador): se restan para medir la carga
    aportacion = np.where(sub.estado_lab == M.ACTIVO, sub.p["descuento_sueldo"] * sub.p["aportacion_sobre_descuento"] * sub.sueldo, 0.0)
    quita = aplicar(sub, clave, np.ones(sub.n, dtype=bool), k)
    rng = np.random.default_rng(semilla)
    fotos, _ = sub.correr(k + 1, k + horizonte, S, rng, fotos=(k + 1, k + 60), descuento=descuento)
    f1, f60 = fotos[k + 1], fotos[k + 60]
    return pd.DataFrame({
        "id_credito": sub.pob["id_credito"].to_numpy(),
        "saldo_corte": saldo0, "quita_inicial": quita,
        "vp_cobrado": sub.vp_cobrado, "vp_quita_fin": sub.vp_quita_fin,
        "pago_antes": pago_antes, "pago_despues": f1["pago_mes"], "ingreso_corte": ingreso0, "aportacion": aportacion,
        "meses_vencidos_5a": np.where(f60["vigente"], f60["adeudo"] / np.maximum(np.where(f60["pago_fijo"] > 0, f60["pago_fijo"], f60["obligacion"]), 1e-9), 0.0),
        "vigente_5a": f60["vigente"],
        "cierre_final": sub.cierre,
    })


def evaluar(c, clave, mask, inflacion, expansion, semilla=2026):
    """Compara programa contra base en los mismos créditos. Regresa (resumen, detalle por crédito)."""
    base = proyectar(c, "base", mask, inflacion, semilla)
    prog = proyectar(c, clave, mask, inflacion, semilla)
    # Carga: lo que paga el propio acreditado (sin aportaciones de la dependencia) entre su sueldo o pensión
    carga_antes = np.where(base["ingreso_corte"] > 0, (base["pago_antes"] - base["aportacion"]) / base["ingreso_corte"], np.nan)
    carga_despues = np.where(prog["ingreso_corte"] > 0, (prog["pago_despues"] - prog["aportacion"]) / prog["ingreso_corte"], np.nan)
    det = pd.DataFrame({"id_credito": base["id_credito"], "saldo_corte": base["saldo_corte"],
                        "vp_base": base["vp_cobrado"], "vp_programa": prog["vp_cobrado"],
                        "quita_inicial": prog["quita_inicial"], "pago_antes": base["pago_antes"],
                        "pago_despues": prog["pago_despues"], "carga_antes": carga_antes, "carga_despues": carga_despues,
                        "deteriorado_5a_base": base["vigente_5a"] & (base["meses_vencidos_5a"] >= 6),
                        "deteriorado_5a_programa": prog["vigente_5a"] & (prog["meses_vencidos_5a"] >= 6),
                        "saldo_al_vencer_base": base["cierre_final"] == M.VENCIDO_CON_SALDO,
                        "saldo_al_vencer_programa": prog["cierre_final"] == M.VENCIDO_CON_SALDO})
    E = expansion
    saldo = det["saldo_corte"].sum()
    res = {
        "creditos": len(det) * E,
        "saldo_mdp": saldo * E / 1e6,
        "quita_inicial_mdp": det["quita_inicial"].sum() * E / 1e6,
        "vp_cobranza_base_mdp": det["vp_base"].sum() * E / 1e6,
        "vp_cobranza_programa_mdp": det["vp_programa"].sum() * E / 1e6,
        "costo_mdp": (det["vp_base"].sum() - det["vp_programa"].sum()) * E / 1e6,
        "costo_pct_saldo": 100 * (det["vp_base"].sum() - det["vp_programa"].sum()) / saldo if saldo else np.nan,
        "costo_por_credito": (det["vp_base"] - det["vp_programa"]).mean(),
        "pago_medio_antes": det["pago_antes"].mean(), "pago_medio_despues": det["pago_despues"].mean(),
        "carga_mediana_antes_pct": 100 * np.nanmedian(det["carga_antes"]), "carga_mediana_despues_pct": 100 * np.nanmedian(det["carga_despues"]),
        "deteriorados_en_5_anios_base_pct": 100 * det["deteriorado_5a_base"].mean(),
        "deteriorados_en_5_anios_programa_pct": 100 * det["deteriorado_5a_programa"].mean(),
        "con_saldo_al_vencer_base_pct": 100 * det["saldo_al_vencer_base"].mean(),
        "con_saldo_al_vencer_programa_pct": 100 * det["saldo_al_vencer_programa"].mean(),
    }
    return res, det
