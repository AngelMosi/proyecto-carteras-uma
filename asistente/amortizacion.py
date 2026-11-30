"""Tabla de amortización de un crédito en UMA que ya está corriendo (para quien lleva años pagando).

Idea central: el saldo se expresa en pesos, gana interés real cada mes y cada año (en febrero) se actualiza con la UMA.
Lo que te retienen cada mes es el 30 % de tu sueldo básico. Si esa retención no alcanza a cubrir el interés + la actualización
de la UMA, tu saldo en pesos sube aunque pagues puntual: eso es la «ilusión de pago».

Supuestos (se dicen siempre en la respuesta):
 - La unidad del crédito es la histórica: salario mínimo de 2007 a 2015 (así lo confirma el reporte TFOVIS 14U; ver
   src/microsim.py) y UMA de 2016 a 2026. Después se proyecta con un escenario (bajo / medio / alto de la historia real de la UMA).
 - El sueldo sube cada año al ritmo del sector público (índice del proyecto) de 2017 en adelante. Hasta 2016 sube con la unidad
   más el crecimiento real calibrado de la microsimulación, igual que en src/microsim.py.
 - Si no se da el monto original, se estima como lo que un 30 % del sueldo inicial alcanza a pagar en el plazo, con tope de 520 UMA.
"""
from __future__ import annotations

from . import calculos as C
from src import microsim as M

ANIO_HOY, MES_HOY = 2026, 10      # mes 10 del año-crédito = noviembre (el año-crédito empieza en febrero, cuando se actualiza la UMA)
ANIO_MIN = M.ANIO_BASE            # 2007: primer año de la serie del proyecto


def unidad_por_anio() -> dict:
    """Valor mensual de la unidad del crédito por año: salario mínimo 2007-2015 y UMA 2016-2026 (pesos)."""
    h = {int(a): float(M.SM_2007_2015[a] * M.DIAS_MES) for a in M.SM_2007_2015}
    h.update({int(r.anio): float(r.uma_mensual) for r in C.historia_uma().itertuples()})
    return dict(sorted(h.items()))


def _crec_uma_por_anio() -> tuple[dict, dict]:
    h = unidad_por_anio()
    g = {a: h[a] / h[a - 1] - 1 for a in h if a - 1 in h}
    return g, h


def _crec_sueldo(anio: int, g_unidad: dict, crec_sueldo: float) -> float:
    """Aumento del sueldo al entrar a `anio`. Desde 2017, el del sector público; antes, la unidad más el crecimiento real."""
    if anio >= 2017 or anio not in g_unidad:
        return crec_sueldo
    real = M.PARAMETROS['crecimiento_real_sueldo'].valor
    return (1 + g_unidad[anio]) * (1 + real) - 1


def simular(sueldo: float, anio_inicio: int = 2016, plazo_anios: int = 30, tasa_real: float = 0.04,
            monto: float | None = None, sueldo_es_inicial: bool = False, escenario: str = 'medio',
            retencion: float = C.DESCUENTO_NOMINA, crec_sueldo: float | None = None, tope_meses: int = 600) -> dict:
    anio_inicio = max(ANIO_MIN, min(int(anio_inicio), ANIO_HOY))
    crec_sueldo = C.crecimiento_sueldo_publico() if crec_sueldo is None else crec_sueldo
    g_hist, h = _crec_uma_por_anio()
    g_fut = C.escenarios_uma()[escenario]['tasa']
    años_hasta_hoy = ANIO_HOY - anio_inicio
    crec = {a: _crec_sueldo(a, g_hist, crec_sueldo) for a in range(anio_inicio + 1, anio_inicio + tope_meses // 12 + 2)}
    factor_hoy = 1.0                                           # cuánto creció el sueldo del año de inicio a hoy
    for a in range(anio_inicio + 1, ANIO_HOY + 1):
        factor_hoy *= 1 + crec[a]
    sueldo0 = sueldo if sueldo_es_inicial else sueldo / factor_hoy
    sueldos, f = {anio_inicio: sueldo0}, sueldo0
    for a in range(anio_inicio + 1, anio_inicio + tope_meses // 12 + 2):
        f *= 1 + crec[a]
        sueldos[a] = f
    uma0 = float(h[anio_inicio])
    estimado = monto is None
    if estimado:
        cap = C.monto_por_capacidad(retencion * sueldo0, tasa_real, plazo_anios * 12)
        monto = min(cap, C.TOPE_UMA / C.UMA_MENSUAL_2026 * uma0)
    tm = tasa_real / 12
    n = plazo_anios * 12
    pago_req0 = monto * tm / (1 - (1 + tm) ** (-n))           # lo que se necesita pagar (en pesos del año de inicio) para terminar en el plazo

    filas, saldo, factor_uma, acumulado = [], float(monto), 1.0, 0.0
    for m in range(1, tope_meses + 1):
        k = (m - 1) // 12
        anio = anio_inicio + k
        act = 0.0
        if m % 12 == 1 and k > 0:                              # cada año se actualiza con la UMA
            g = g_hist.get(anio, g_fut)
            act = saldo * g
            saldo += act
            factor_uma *= 1 + g
        interes = saldo * tm
        sueldo_m = sueldos[anio]
        pago = min(retencion * sueldo_m, saldo + interes)
        req = pago_req0 * factor_uma
        saldo_ini = saldo
        saldo = saldo + interes - pago
        acumulado += pago
        filas.append({'mes': m, 'anio': anio, 'sueldo': sueldo_m, 'pago': pago, 'pago_requerido': req,
                      'diferencia': pago - req, 'interes': interes, 'actualizacion_uma': act,
                      'capital': pago - interes, 'saldo_inicial': saldo_ini, 'saldo': max(saldo, 0.0),
                      'pagado_acumulado': acumulado, 'proyectado': (anio > ANIO_HOY or (anio == ANIO_HOY and (m - 1) % 12 + 1 > MES_HOY))})
        if saldo <= 0.5:
            break
    anual = []
    for a in sorted({f['anio'] for f in filas}):
        fs = [f for f in filas if f['anio'] == a]
        anual.append({'anio': a, 'pagado': sum(f['pago'] for f in fs), 'intereses': sum(f['interes'] for f in fs),
                      'actualizacion_uma': sum(f['actualizacion_uma'] for f in fs), 'saldo_fin': fs[-1]['saldo'],
                      'pago_mensual_fin': fs[-1]['pago'], 'requerido_fin': fs[-1]['pago_requerido'],
                      'proyectado': fs[-1]['proyectado']})
    mh = min(años_hasta_hoy * 12 + MES_HOY, len(filas))
    hoy = filas[mh - 1]
    meses_total = len(filas)
    return {'monto': monto, 'monto_estimado': estimado, 'sueldo_inicial': sueldo0, 'sueldo_hoy': sueldos[ANIO_HOY],
            'anio_inicio': anio_inicio, 'plazo_anios': plazo_anios, 'tasa_real': tasa_real, 'escenario': escenario, 'crec_sueldo': crec_sueldo,
            'filas': filas, 'anual': anual, 'hoy': hoy, 'meses_hoy': mh,
            'saldo_hoy': hoy['saldo'], 'pagado_hoy': hoy['pagado_acumulado'],
            'liquida_en_meses': meses_total if filas[-1]['saldo'] <= 0.5 else None, 'saldo_final': filas[-1]['saldo'],
            'anio_pico_saldo': max(anual, key=lambda r: r['saldo_fin'])['anio']}


def tres_escenarios(**kw) -> dict:
    return {e: simular(escenario=e, **kw) for e in ('bajo', 'medio', 'alto')}


def explicar(r: dict) -> list[str]:
    """Explicación en lenguaje sencillo de lo que pasa dentro de la tabla (usa los números de la propia tabla)."""
    mx = lambda n: f"${n:,.0f}"  # noqa: E731
    a0, a1 = r['anual'][0], (r['anual'][1] if len(r['anual']) > 1 else r['anual'][0])
    h, plazo = r['hoy'], r['plazo_anios']
    exc = h['pago'] - h['pago_requerido']
    pico = max(r['anual'], key=lambda a: a['saldo_fin'])
    p = []
    p.append(f"1) Qué significa «se necesita». Es la mensualidad que, actualizada cada año con la UMA, te dejaría en cero justo a los {plazo} años. "
             f"Se calcula con lo que te prestaron y la tasa: al inicio eran {mx(a0['requerido_fin'])} al mes y hoy son {mx(h['pago_requerido'])} porque sube igual que la UMA.")
    if exc > 0:
        p.append(f"2) Por qué te retienen más de lo necesario aunque pediste un crédito. Porque lo que te quitan no sale de ese cálculo: es el 30 % de tu sueldo. "
                 f"Tu sueldo suele subir más rápido que la UMA (aquí ≈{r['crec_sueldo'] * 100:.1f} % contra ≈{C.escenarios_uma()[r['escenario']]['tasa'] * 100:.1f} % de la UMA), "
                 f"así que con los años el 30 % de tu sueldo rebasa lo que el crédito necesita: hoy {mx(h['pago'])} contra {mx(h['pago_requerido'])}.")
        p.append(f"3) A dónde va ese excedente de {mx(exc)} al mes. No se pierde: si se abona a capital (supuesto, confírmalo con FOVISSSTE), baja tu saldo más rápido y adelanta tu último pago; "
                 "por eso la tabla termina antes del plazo. No es un cobro de más, es un adelanto; lo que sí implica es que cada mes sale de tu sueldo más de lo que el contrato pediría.")
    else:
        p.append(f"2) Por qué te retienen menos de lo necesario. El 30 % de tu sueldo ({mx(h['pago'])}) ya no alcanza para la mensualidad que pide el crédito ({mx(h['pago_requerido'])}) y la diferencia ({mx(-exc)} al mes) se suma a tu deuda.")
    cap0 = a0['pagado'] - a0['intereses']
    p.append(f"4) Por qué aun así debes más de lo que pediste. En {a0['anio']} pagaste {mx(a0['pagado'])}, pero {mx(a0['intereses'])} fueron intereses: solo {mx(cap0)} bajaron la deuda. "
             f"Y en febrero de {a1['anio']} la UMA subió tu saldo en {mx(a1['actualizacion_uma'])}, que borra ese avance. "
             f"El saldo llegó a su punto más alto en {pico['anio']} ({mx(pico['saldo_fin'])}); desde ahí baja porque tu pago ya pesa más que el interés y la UMA.")
    p.append("5) Qué hacer con esto. Revisa en tu estado de cuenta si coincide tu saldo, pregunta a FOVISSSTE cómo se aplica lo que pagas de más y si tu crédito califica a la reestructura a pesos; "
             "y compara las dos opciones en la calculadora «Ya tengo un crédito».")
    return p
