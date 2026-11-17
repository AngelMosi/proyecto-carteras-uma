"""Simulador de alternativas de reestructura para una cartera indexada a UMA.

Trabaja a nivel de cartera (o de un crédito): recibe el saldo en pesos de hoy y
proyecta, mes a mes, pagos y saldo bajo distintas reglas.

Convenciones
- Tasas anuales en decimales (0.0534 = 5.34 %).
- La UMA se actualiza una vez al año con la inflación del escenario.
- Un crédito "en UMA" tiene tasa REAL: su saldo y su pago en pesos suben con la UMA.
- Un crédito "en pesos" tiene tasa NOMINAL fija: su pago en pesos no cambia.
"""
from dataclasses import dataclass

import numpy as np
import pandas as pd


def pago_nivelado(saldo, tasa_mensual, meses):
    """Pago mensual constante que liquida `saldo` en `meses`."""
    if tasa_mensual == 0:
        return saldo / meses
    return saldo * tasa_mensual / (1 - (1 + tasa_mensual) ** (-meses))


def plazo_implicito(saldo, pago, tasa_mensual):
    """Meses que faltan si se sigue pagando `pago` constante (en las mismas unidades que el saldo)."""
    if pago <= saldo * tasa_mensual:
        return np.inf
    return float(-np.log(1 - saldo * tasa_mensual / pago) / np.log(1 + tasa_mensual))


def tasa_nominal_equivalente(tasa_real, inflacion):
    """Tasa nominal que equivale a una tasa real dada una inflación esperada (Fisher)."""
    return (1 + tasa_real) * (1 + inflacion) - 1


@dataclass
class Alternativa:
    nombre: str
    unidad: str            # 'uma' o 'pesos'
    tasa: float            # real si unidad='uma'; nominal si unidad='pesos'
    meses: int
    quita: float = 0.0     # fracción del saldo que se condona al inicio


def simular(saldo_mxn, alt, inflacion):
    """Proyección mensual de una alternativa bajo una inflación anual constante.

    Regresa un DataFrame con: mes, pago_mxn, interes_mxn, principal_mxn, saldo_mxn.
    """
    saldo0 = saldo_mxn * (1 - alt.quita)
    tm = alt.tasa / 12
    filas = []
    if alt.unidad == "pesos":
        pago = pago_nivelado(saldo0, tm, alt.meses)
        saldo = saldo0
        for m in range(1, alt.meses + 1):
            interes = saldo * tm
            principal = pago - interes
            saldo = max(saldo - principal, 0.0)
            filas.append((m, pago, interes, principal, saldo))
    elif alt.unidad == "uma":
        # Se trabaja en unidades (valor inicial de la unidad = 1 peso) y se convierte a pesos.
        pago_u = pago_nivelado(saldo0, tm, alt.meses)
        saldo_u = saldo0
        for m in range(1, alt.meses + 1):
            valor = (1 + inflacion) ** ((m - 1) // 12)   # sube cada 12 meses
            interes_u = saldo_u * tm
            principal_u = pago_u - interes_u
            saldo_u = max(saldo_u - principal_u, 0.0)
            filas.append((m, pago_u * valor, interes_u * valor, principal_u * valor, saldo_u * valor))
    else:
        raise ValueError("unidad debe ser 'uma' o 'pesos'")
    return pd.DataFrame(filas, columns=["mes", "pago_mxn", "interes_mxn", "principal_mxn", "saldo_mxn"])


def valor_presente(flujos, tasa_real, inflacion):
    """Valor presente de flujos mensuales en pesos (el primero ocurre al final del mes 1).

    Se descuenta con la misma convención que usa el crédito en UMA: tasa real
    mensual (tasa_real / 12) y actualización por inflación una vez al año. Con esta
    convención, un crédito en UMA vale hoy exactamente su saldo.
    """
    m = np.arange(1, len(flujos) + 1)
    factor = (1 + tasa_real / 12) ** m * (1 + inflacion) ** ((m - 1) // 12)
    return float(np.sum(np.asarray(flujos) / factor))


def tasa_fija_indiferente(meses, tasa_real, inflacion_esperada):
    """Tasa nominal fija en pesos con la que la institución recibe, en valor presente,
    lo mismo que si el crédito siguiera en UMA y la inflación fuera la esperada.

    Es cercana a la suma de la tasa real y la inflación esperada. Se resuelve por bisección.
    """
    def vp_por_peso(tasa):
        pago = pago_nivelado(1.0, tasa / 12, meses)
        return valor_presente(np.full(meses, pago), tasa_real, inflacion_esperada)
    lo, hi = 0.0001, 0.60
    for _ in range(80):
        mid = (lo + hi) / 2
        if vp_por_peso(mid) < 1.0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def resumen(saldo_mxn, alt, inflacion, tasa_real_referencia):
    """Indicadores de una alternativa en un escenario.

    El costo para la institución es el saldo de hoy menos el valor presente de los
    pagos que recibirá, descontados a la tasa real de referencia y con la inflación
    del escenario.
    """
    p = simular(saldo_mxn, alt, inflacion)
    vp = valor_presente(p["pago_mxn"], tasa_real_referencia, inflacion)
    return {
        "alternativa": alt.nombre,
        "inflacion": inflacion,
        "meses": alt.meses,
        "pago_inicial": p["pago_mxn"].iloc[0],
        "pago_final": p["pago_mxn"].iloc[-1],
        "pago_maximo": p["pago_mxn"].max(),
        "total_pagado": p["pago_mxn"].sum(),
        "valor_presente": vp,
        "costo_institucion": saldo_mxn - vp,
        "costo_institucion_pct": 100 * (saldo_mxn - vp) / saldo_mxn,
    }


def comparar(saldo_mxn, alternativas, escenarios, tasa_real_referencia):
    """Tabla de todas las alternativas en todos los escenarios."""
    filas = [dict(resumen(saldo_mxn, a, pi, tasa_real_referencia), escenario=nombre)
             for nombre, pi in escenarios.items() for a in alternativas]
    return pd.DataFrame(filas)


def carga_de_pago(proyeccion, crecimiento_ingreso_anual, carga_inicial_referencia, pago_referencia):
    """Pago como porcentaje del ingreso a lo largo del tiempo.

    `carga_inicial_referencia` es la carga (pago/ingreso) que tendría hoy el acreditado
    con el pago de referencia (`pago_referencia`); con eso se fija su ingreso inicial.
    """
    ingreso0 = pago_referencia / carga_inicial_referencia
    m = proyeccion["mes"].to_numpy()
    ingreso = ingreso0 * (1 + crecimiento_ingreso_anual) ** ((m - 1) // 12)
    return 100 * proyeccion["pago_mxn"].to_numpy() / ingreso
