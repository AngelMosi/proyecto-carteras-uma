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


REEMPLAZO_PENSION = sum(M.PARAMETROS['reemplazo_pension'].valor) / 2     # 0.8: punto medio del supuesto de la microsimulación
APORTACION = M.PARAMETROS['aportacion_sobre_descuento'].valor              # aportaciones de la dependencia / descuento (TFOVIS 14U)


def simular(sueldo: float | None = None, anio_inicio: int = 2016, plazo_anios: int = 30, tasa_real: float = 0.04,
            monto: float | None = None, sueldo_es_inicial: bool = False, escenario: str = 'medio',
            retencion: float = C.DESCUENTO_NOMINA, crec_sueldo: float | None = None, tope_meses: int = 600,
            sueldo_inicial: float | None = None, pensionado_desde: int | None = None, pension_hoy: float | None = None) -> dict:
    """Tabla mes a mes de un crédito que ya corre.

    Datos (todos opcionales salvo el año; hace falta al menos el monto, el sueldo de entonces o el de hoy):
    - `monto` y `sueldo_inicial`: se ligan por la regla del 30 %. Con uno se estima el otro (supuesto: le prestaron el
      máximo para su sueldo); con los dos, la obligación es la real aunque no haya pedido el máximo.
    - `sueldo` (de hoy, o el inicial si `sueldo_es_inicial`): con sueldo de entonces y de hoy se usa el crecimiento real.
    - `pensionado_desde` y `pension_hoy`: desde ese año el descuento es el 30 % de la pensión, que sube con la unidad.
    Regla (FOVISSSTE, programa de reestructura): descuento = 30 % del sueldo básico vigente; obligación = el equivalente
    en UMA del 30 % del sueldo al originar. Si el descuento no alcanza, la diferencia se acumula como adeudo.
    """
    anio_inicio = max(ANIO_MIN, min(int(anio_inicio), ANIO_HOY))
    if sueldo is not None:
        if sueldo_es_inicial:
            sueldo_inicial = sueldo_inicial or sueldo
            sueldo_hoy = None
        else:
            sueldo_hoy = sueldo
    else:
        sueldo_hoy = None
    pens_anio = None if pensionado_desde is None else max(anio_inicio, min(int(pensionado_desde), ANIO_HOY))
    if pens_anio is not None and sueldo_hoy is not None and pension_hoy is None:
        pension_hoy, sueldo_hoy = sueldo_hoy, None             # ya pensionado: el ingreso de hoy es la pensión
    crec_publico = C.crecimiento_sueldo_publico() if crec_sueldo is None else crec_sueldo
    g_hist, h = _crec_uma_por_anio()
    g_fut = C.escenarios_uma()[escenario]['tasa']
    tm, n = tasa_real / 12, plazo_anios * 12
    anualidad = lambda mto: mto * tm / (1 - (1 + tm) ** (-n)) if tm else mto / n  # noqa: E731
    uma0 = float(h[anio_inicio])
    tope = C.TOPE_UMA / C.UMA_MENSUAL_2026 * uma0
    supuestos = []
    anios = range(anio_inicio, anio_inicio + tope_meses // 12 + 2)
    g_unidad = lambda a: g_hist.get(a, g_fut)  # noqa: E731

    # ---- sueldo de entonces: dato, o estimado con el monto (le prestaron el máximo para su sueldo)
    sueldo_inicial_estimado = False
    if sueldo_inicial is None and monto is not None:
        sueldo_inicial = anualidad(monto) / retencion
        sueldo_inicial_estimado = True
        supuestos.append(f'Tu sueldo de {anio_inicio} lo estimé con lo que te prestaron, suponiendo que era el máximo para tu sueldo: '
                         f'unos ${sueldo_inicial:,.0f}.')

    # ---- trayectoria del sueldo mientras trabaja
    ultimo_activo = (pens_anio - 1) if pens_anio is not None else anios[-1]
    crec = {a: _crec_sueldo(a, g_hist, crec_publico) for a in anios}
    crec_real = None
    if sueldo_inicial is not None and sueldo_hoy is not None and ANIO_HOY > anio_inicio:
        crec_real = (sueldo_hoy / sueldo_inicial) ** (1 / (ANIO_HOY - anio_inicio)) - 1
        for a in range(anio_inicio + 1, ANIO_HOY + 1):
            crec[a] = crec_real
        supuestos.append(f'Con tu sueldo de entonces y el de hoy, tu sueldo creció {crec_real * 100:.1f} % al año; hacia adelante uso '
                         f'el aumento del sector público ({crec_publico * 100:.1f} %).')
    sueldos = {}
    if sueldo_inicial is not None:
        sueldos[anio_inicio] = sueldo_inicial
        for a in anios[1:]:
            sueldos[a] = sueldos[a - 1] * (1 + crec[a])
        if crec_real is None:
            supuestos.append(f'Tu sueldo sube cada año como el del sector público (≈{crec_publico * 100:.1f} % desde 2017; antes, con el '
                             'salario mínimo más el crecimiento real de la microsimulación).')
    elif sueldo_hoy is not None:
        f = 1.0
        for a in range(anio_inicio + 1, ANIO_HOY + 1):
            f *= 1 + crec[a]
        sueldos[anio_inicio] = sueldo_hoy / f
        for a in anios[1:]:
            sueldos[a] = sueldos[a - 1] * (1 + crec[a])
        supuestos.append(f'Tu sueldo de años anteriores lo calculé hacia atrás con el aumento del sector público (≈{crec_publico * 100:.1f} % al año).')
    elif pension_hoy is not None and pens_anio is not None:
        # Solo la pensión: el último sueldo se estima con el reemplazo medio y se lleva hacia atrás
        p_ret = pension_hoy
        for a in range(pens_anio + 1, ANIO_HOY + 1):
            p_ret /= 1 + g_unidad(a)
        ultimo = p_ret / REEMPLAZO_PENSION
        f = 1.0
        for a in range(anio_inicio + 1, pens_anio):
            f *= 1 + crec[a]
        sueldos[anio_inicio] = ultimo / f
        for a in anios[1:]:
            sueldos[a] = sueldos[a - 1] * (1 + crec[a])
        supuestos.append(f'Tu último sueldo lo estimé como tu pensión entre {REEMPLAZO_PENSION:.0%} (supuesto de la microsimulación) y lo llevé '
                         'hacia atrás con el aumento del sector público.')
    else:
        raise ValueError('Hace falta el monto, el sueldo de entonces, el sueldo de hoy o la pensión.')

    # ---- pensión: desde el año en que se pensionó; sube con la unidad del crédito (como en src/microsim.py)
    pensiones = {}
    if pens_anio is not None:
        if pension_hoy is not None:
            pensiones[ANIO_HOY] = pension_hoy
            for a in range(ANIO_HOY - 1, pens_anio - 1, -1):
                pensiones[a] = pensiones[a + 1] / (1 + g_unidad(a + 1))
        else:
            pensiones[pens_anio] = REEMPLAZO_PENSION * sueldos[pens_anio - 1] if pens_anio > anio_inicio else REEMPLAZO_PENSION * sueldos[anio_inicio]
            supuestos.append(f'No me dijiste tu pensión: supuse {REEMPLAZO_PENSION:.0%} de tu último sueldo (≈${pensiones[pens_anio]:,.0f} en {pens_anio}).')
        for a in anios:
            if a > max(pensiones):
                pensiones[a] = pensiones[a - 1] * (1 + g_unidad(a))
        supuestos.append(f'Desde {pens_anio} el descuento es el 30 % de tu pensión, que sube cada año con la UMA.')

    # ---- monto: dato, o lo que alcanza a pagar el 30 % del sueldo de entonces (con tope de 520 unidades)
    estimado = monto is None
    if estimado:
        monto = min(C.monto_por_capacidad(retencion * sueldos[anio_inicio], tasa_real, n), tope)
        supuestos.append(f'Lo que te prestaron lo estimé en ${monto:,.0f}: lo que el 30 % de tu sueldo de entonces alcanza a pagar en {plazo_anios} años.')
    pago_req0 = anualidad(monto)                                # la obligación: lo que pide el crédito al originar
    supuestos.append('Además del 30 %, cuento la aportación de tu dependencia a la Subcuenta de Vivienda mientras trabajas '
                     f'(≈{retencion * APORTACION * 100:.1f} % de tu sueldo, dato de TFOVIS 14U); si te descuentan más de lo que pide el crédito, '
                     'el excedente se abona a capital (sin confirmar con FOVISSSTE).')

    filas, saldo, factor_uma, acumulado, adeudo = [], float(monto), 1.0, 0.0, 0.0
    for m in range(1, tope_meses + 1):
        k = (m - 1) // 12
        anio = anio_inicio + k
        act = 0.0
        if m % 12 == 1 and k > 0:                              # cada año se actualiza con la unidad (salario mínimo o UMA)
            g = g_unidad(anio)
            act = saldo * g
            saldo += act
            adeudo *= 1 + g
            factor_uma *= 1 + g
        pensionado = pens_anio is not None and anio >= pens_anio
        ingreso = pensiones[anio] if pensionado else sueldos[anio]
        descuento = retencion * ingreso + (0.0 if pensionado else retencion * APORTACION * ingreso)
        interes = saldo * tm
        pago = min(descuento, saldo + interes)
        req = pago_req0 * factor_uma
        adeudo = max(adeudo + req - pago, 0.0)
        saldo_ini = saldo
        saldo = saldo + interes - pago
        acumulado += pago
        filas.append({'mes': m, 'anio': anio, 'situacion': 'Pensionado' if pensionado else 'Activo', 'sueldo': ingreso, 'pago': pago,
                      'pago_requerido': req, 'diferencia': pago - req, 'interes': interes, 'actualizacion_uma': act,
                      'capital': pago - interes, 'saldo_inicial': saldo_ini, 'saldo': max(saldo, 0.0), 'adeudo': adeudo,
                      'meses_vencidos': adeudo / req if req else 0.0, 'pagado_acumulado': acumulado,
                      'proyectado': (anio > ANIO_HOY or (anio == ANIO_HOY and (m - 1) % 12 + 1 > MES_HOY))})
        if saldo <= 0.5:
            break
    anual = []
    for a in sorted({f['anio'] for f in filas}):
        fs = [f for f in filas if f['anio'] == a]
        anual.append({'anio': a, 'situacion': fs[-1]['situacion'], 'pagado': sum(f['pago'] for f in fs), 'intereses': sum(f['interes'] for f in fs),
                      'actualizacion_uma': sum(f['actualizacion_uma'] for f in fs), 'saldo_fin': fs[-1]['saldo'],
                      'pago_mensual_fin': fs[-1]['pago'], 'requerido_fin': fs[-1]['pago_requerido'],
                      'meses_vencidos_fin': fs[-1]['meses_vencidos'], 'proyectado': fs[-1]['proyectado']})
    mh = min((ANIO_HOY - anio_inicio) * 12 + MES_HOY, len(filas))
    hoy = filas[mh - 1]
    venc = hoy['meses_vencidos']
    estado = 'Deteriorado' if venc >= 6 else ('Ilusión de pago' if hoy['saldo'] > monto else 'Sano')
    deteriora = next((f['anio'] for f in filas if f['meses_vencidos'] >= 6), None)
    return {'monto': monto, 'monto_estimado': estimado, 'sueldo_inicial': sueldos[anio_inicio], 'sueldo_inicial_estimado': sueldo_inicial_estimado,
            'sueldo_hoy': None if pens_anio is not None else sueldos.get(ANIO_HOY), 'pension_hoy': pensiones.get(ANIO_HOY), 'pensionado_desde': pens_anio,
            'ingreso_hoy': hoy['sueldo'], 'anio_inicio': anio_inicio, 'plazo_anios': plazo_anios, 'tasa_real': tasa_real,
            'escenario': escenario, 'crec_sueldo': crec_real if crec_real is not None else crec_publico, 'crec_sueldo_real': crec_real,
            'filas': filas, 'anual': anual, 'hoy': hoy, 'meses_hoy': mh, 'estado_hoy': estado, 'meses_vencidos_hoy': venc,
            'anio_deterioro': deteriora, 'saldo_hoy': hoy['saldo'], 'pagado_hoy': hoy['pagado_acumulado'],
            'liquida_en_meses': len(filas) if filas[-1]['saldo'] <= 0.5 else None, 'saldo_final': filas[-1]['saldo'],
            'anio_pico_saldo': max(anual, key=lambda r: r['saldo_fin'])['anio'], 'supuestos': supuestos}


def tres_escenarios(**kw) -> dict:
    return {e: simular(escenario=e, **kw) for e in ('bajo', 'medio', 'alto')}


def explicar(r: dict) -> list[str]:
    """Explicación en lenguaje sencillo de lo que pasa dentro de la tabla (usa los números de la propia tabla)."""
    mx = lambda n: f"${n:,.0f}"  # noqa: E731
    a0, a1 = r['anual'][0], (r['anual'][1] if len(r['anual']) > 1 else r['anual'][0])
    h, plazo = r['hoy'], r['plazo_anios']
    exc = h['pago'] - h['pago_requerido']
    en_plazo = [a for a in r['anual'] if a['anio'] < r['anio_inicio'] + plazo] or r['anual']
    pico = max(en_plazo, key=lambda a: a['saldo_fin'])
    pens = r.get('pensionado_desde')
    de_que = 'tu pensión' if h['situacion'] == 'Pensionado' else 'tu sueldo'
    p = []
    p.append(f"1) Qué significa «se necesita». Es la mensualidad que, actualizada cada año con la UMA, te dejaría en cero justo a los {plazo} años. "
             f"Se calcula con lo que te prestaron y la tasa: al inicio eran {mx(a0['requerido_fin'])} al mes y hoy son {mx(h['pago_requerido'])} porque sube igual que la UMA.")
    if pens is not None:
        p.append(f"Desde {pens} estás pensionado: el descuento pasó a ser el 30 % de tu pensión ({mx(h['sueldo'])} hoy), que suele ser menor que tu último "
                 "sueldo, y ya no hay aportación de tu dependencia. Mientras tanto, lo que pide el crédito sigue subiendo con la UMA.")
    if exc > 0:
        p.append(f"2) Por qué te retienen más de lo necesario aunque pediste un crédito. Porque lo que te quitan no sale de ese cálculo: es el 30 % de {de_que}. "
                 f"Si tu sueldo sube más rápido que la UMA (aquí ≈{r['crec_sueldo'] * 100:.1f} % contra ≈{C.escenarios_uma()[r['escenario']]['tasa'] * 100:.1f} % de la UMA), "
                 f"con los años el 30 % rebasa lo que el crédito necesita: hoy {mx(h['pago'])} contra {mx(h['pago_requerido'])}.")
        p.append(f"3) A dónde va ese excedente de {mx(exc)} al mes. Si se abona a capital (supuesto, confírmalo con FOVISSSTE), baja tu saldo más rápido y adelanta tu último pago. "
                 "No es un cobro de más, es un adelanto; lo que sí implica es que cada mes sale más de lo que el contrato pediría.")
    else:
        venc = r.get('meses_vencidos_hoy', 0.0)
        det = (f" Con 6 o más el crédito se considera deteriorado; según este cálculo llegaste ahí en {r['anio_deterioro']}." if r.get('anio_deterioro') else
               " Con 6 o más el crédito se considera deteriorado.")
        p.append(f"2) Por qué te retienen menos de lo necesario. El 30 % de {de_que} ({mx(h['pago'])}) ya no alcanza para la mensualidad que pide el crédito "
                 f"({mx(h['pago_requerido'])}). La diferencia ({mx(-exc)} al mes) se acumula como adeudo vencido: hoy serían unas {venc:.1f} mensualidades." + det)
    cap0 = a0['pagado'] - a0['intereses']
    subida = (f"El saldo llegó a su punto más alto en {pico['anio']} ({mx(pico['saldo_fin'])}); desde ahí baja porque tu pago ya pesa más que el interés y la UMA."
              if pico['anio'] < en_plazo[-1]['anio'] and pico['anio'] <= ANIO_HOY else
              f"Con estos datos tu saldo sigue subiendo: al terminar tu plazo, en {en_plazo[-1]['anio']}, deberías unos {mx(en_plazo[-1]['saldo_fin'])}.")
    titulo = 'Por qué aun así debes más de lo que pediste' if pico['saldo_fin'] > r['monto'] else 'Por qué tu deuda baja tan despacio'
    p.append(f"4) {titulo}. En {a0['anio']} pagaste {mx(a0['pagado'])}, pero {mx(a0['intereses'])} fueron intereses: solo {mx(cap0)} bajaron la deuda. "
             f"Y en {a1['anio']} la actualización de la unidad subió tu saldo en {mx(a1['actualizacion_uma'])}, que borra ese avance. " + subida)
    p.append("5) Qué hacer con esto. Revisa en tu estado de cuenta si coincide tu saldo, pregunta a FOVISSSTE cómo se aplica lo que pagas de más y si tu crédito califica a la reestructura a pesos; "
             "y compara las dos opciones en la calculadora «Ya tengo un crédito».")
    return p
