"""Pruebas de la microsimulación y de los programas oficiales.

    python -m pytest tests/ -q        (o)        python tests/test_microsim.py
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src import microsim as M, programas as P  # noqa: E402

N = 8_000


def _historia():
    if not hasattr(_historia, "cache"):
        _historia.cache = M.correr_historia(n=N)
    return _historia.cache


def test_serie_unidad():
    S = M.serie()
    assert np.isclose(S.unidad[M.k_de(2014, 6)], 67.29 * 30.4)          # salario mínimo 2014 (coincide con TFOVIS)
    assert np.isclose(S.unidad[M.k_de(2016, 1)], 73.04 * 30.4)          # 2016: SM = UMA
    assert np.isclose(S.unidad[M.k_de(2017, 1)], 73.04 * 30.4)          # enero 2017: sigue la UMA 2016
    assert np.isclose(S.unidad[M.k_de(2017, 2)], 75.49 * 30.4)          # febrero 2017: UMA 2017
    assert np.isclose(S.sm[M.k_de(2026, 1)], 315.04 * 30.4)
    assert S.revalua[M.k_de(2017, 2)] and not S.revalua[M.k_de(2017, 1)]


def test_parametros_documentados():
    t = M.tabla_parametros()
    assert set(t["tipo"]) <= {"oficial", "dato", "calibrado", "supuesto"}
    assert (t.loc[t["tipo"].isin(["oficial", "dato", "calibrado"]), "fuente"].str.len() > 0).all()


def test_poblacion_y_reglas_de_origen():
    df, pob, _, _ = _historia()
    assert len(pob) == N and pob["anio_origen"].between(2007, 2025).all()
    assert pob.attrs["otorgados"] > 1_000_000
    # obligación = 30 % del ingreso salvo que el monto se haya topado
    sin_tope = pob["monto_topado"] == 0
    assert np.allclose(pob.loc[sin_tope, "obligacion_origen"], 0.30 * pob.loc[sin_tope, "ingreso_origen"], rtol=1e-6, atol=0.01)
    assert pob["tasa_anual"].between(0.04, 0.06).all()


def test_estados_coherentes():
    df, _, _, c = _historia()
    v = df["vigente_corte"] == 1
    assert (df.loc[v, "saldo_corte"] >= -0.01).all()
    det = v & (df["meses_vencidos_corte"] >= 6)
    assert (df.loc[det, "estado_corte"] == "Deteriorado").all()
    il = v & (df["meses_vencidos_corte"] < 6) & (df["saldo_corte"] > df["monto_original"])
    assert (df.loc[il, "estado_corte"] == "Ilusión de pago").all()
    assert set(df.loc[~v, "estado_corte"]) <= set(M.CIERRE.values())
    # el objetivo solo se define para los créditos en riesgo
    assert (df.loc[df["en_riesgo_t0"] == 0, M.OBJETIVO] == -1).all()
    assert set(df.loc[df["en_riesgo_t0"] == 1, M.OBJETIVO]) <= {0, 1}


def test_validacion_orden_de_magnitud():
    df, pob, _, _ = _historia()
    E = pob.attrs["expansion"]
    vig = (df["vigente_corte"] == 1).sum() * E
    assert 650_000 < vig < 950_000, vig                          # oficial: 800 a 850 mil
    tasa = df.loc[df["en_riesgo_t0"] == 1, M.OBJETIVO].mean()
    assert 0.01 < tasa < 0.08, tasa


def test_calibracion_tfovis():
    err = M.error_calibracion(M.cohorte_tfovis(n=10_000), M.objetivo_tfovis())
    assert err < 1.5, err


def test_programas():
    _, pob, _, c = _historia()
    E = pob.attrs["expansion"]
    el = P.elegibles(c)
    antig = (M.K_CORTE - c.inicio) / 12
    assert (antig[el["deteriorados_2026"]] >= 5).all()
    assert (c.estado_lab[el["deteriorados_2026"]] == M.ACTIVO).all()
    assert (antig[el["congelamiento_2025"]] >= 10).all()
    # base contra base: costo cero exacto (números aleatorios comunes)
    r, _ = P.evaluar(c, "base", el["deteriorados_2026"], 0.04, E)
    assert abs(r["costo_mdp"]) < 1e-9
    # reestructura 2026: quita no negativa, tasa 9 %, pago no menor a la obligación previa
    sub = c.subconjunto(el["deteriorados_2026"])
    oblig = sub.obligacion.copy()
    q = P.aplicar(sub, "deteriorados_2026", np.ones(sub.n, dtype=bool))
    assert (q >= 0).all() and np.allclose(sub.tasa, 0.09) and (sub.pago_fijo >= oblig - 1e-6).all()
    assert (sub.denominacion == M.PESOS).all() and (sub.adeudo == 0).all()


if __name__ == "__main__":
    for nombre, f in list(globals().items()):
        if nombre.startswith("test_"):
            f()
            print("ok", nombre)
    print("Pruebas correctas")
