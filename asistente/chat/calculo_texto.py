"""Preguntas con números en el texto («debo 850,000 y pago 5,000 al mes, ¿cuánto tardo en liquidar?»).

Extrae el saldo, el pago y (si se menciona) la tasa con expresiones regulares y calcula con las reglas del proyecto,
sin pasar por el modelo de lenguaje: así el resultado es exacto y repetible. Es la parte de extracción de información
(PLN) del asistente.
"""
from __future__ import annotations

import math
import re
import unicodedata

from .. import calculos as C

_NUM = r'\$?\s*(\d{1,3}(?:[,\s]\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)\s*(mil|k)?\b'
_INTENCION = re.compile(r'(cuanto tiempo|cuantos anos|cuantos meses|cuanto tardo|cuanto tardare|cuando termino|cuando liquido|en cuanto tiempo|terminar de pagar|liquidar|liquidare|acabar de pagar)')
_SALDO = re.compile(r'(?:debo|deuda|saldo|adeudo|me falta(?:n)?|quedan?|resta(?:n)?)\D{0,22}?' + _NUM)
_PAGO = re.compile(r'(?:pago|pagando|abono|abonando|descuentan|me quitan|mensualidad(?: de)?)\D{0,20}?' + _NUM)
_TASA = re.compile(r'\b(?:tasa|interes|al)\b\D{0,12}?(\d+(?:\.\d+)?)\s*(?:%|por ciento)')


def _sin_acentos(t: str) -> str:
    return ''.join(c for c in unicodedata.normalize('NFKD', t.lower()) if not unicodedata.combining(c))


def _a_numero(txt: str, mult: str | None) -> float:
    v = float(txt.replace(',', '').replace(' ', ''))
    return v * 1000 if mult and v < 10000 else v


def extraer(pregunta: str) -> dict | None:
    """Devuelve {'saldo', 'pago', 'tasa_real'|None} si la pregunta pide un plazo de liquidación con saldo y pago."""
    q = _palabras_a_numeros(_sin_acentos(pregunta))
    if not _INTENCION.search(q):
        return None
    ms, mp = _SALDO.search(q), _PAGO.search(q)
    saldo = _a_numero(ms.group(1), ms.group(2)) if ms else None
    pago = _a_numero(mp.group(1), mp.group(2)) if mp else None
    if saldo is None or pago is None:
        nums = sorted({_a_numero(m.group(1), m.group(2)) for m in re.finditer(_NUM, q)}, reverse=True)
        if len(nums) >= 2:
            saldo, pago = saldo or nums[0], pago or nums[-1]
    if not saldo or not pago or saldo < 10_000 or pago < 100 or pago >= saldo:
        return None
    mt = _TASA.search(q)
    return {'saldo': saldo, 'pago': pago, 'tasa_real': float(mt.group(1)) / 100 if mt else None}


def meses_para_liquidar(saldo: float, pago: float, tasa_anual: float, aumento_anual: float = 0.0, tope: int = 600) -> int | None:
    """Meses hasta saldo 0 pagando siempre `pago`. aumento_anual = actualización de la UMA cada 12 meses (0 en pesos).
    Devuelve None si no se liquida en `tope` meses (el saldo no baja o tarda más de 50 años)."""
    s = saldo
    for m in range(1, tope + 1):
        s = s * (1 + tasa_anual / 12) - pago
        if s <= 0:
            return m
        if m % 12 == 0:
            s *= 1 + aumento_anual
        if s > saldo * 3:
            return None
    return None


def _tiempo(m: int | None) -> str:
    if m is None:
        return 'no se liquida: tu saldo no baja con ese pago'
    a, r = divmod(m, 12)
    ms = f'{r} mes' if r == 1 else f'{r} meses'
    if not a:
        return ms
    anios = f'{a} año' if a == 1 else f'{a} años'
    return anios if r == 0 else f'{anios} y {ms}'


def responder_liquidacion(pregunta: str) -> str | None:
    d = extraer(pregunta)
    if not d:
        return None
    saldo, pago = d['saldo'], d['pago']
    tasa_real = d['tasa_real'] if d['tasa_real'] is not None else 0.04
    esc = C.escenarios_uma()
    filas = [f"• Crédito en UMA (tasa real {tasa_real * 100:.0f} %):"]
    for k, nombre in (('bajo', 'si la UMA sube lo mínimo que ha subido'), ('medio', 'si sube como en promedio'), ('alto', 'si sube lo máximo que ha subido')):
        filas.append(f"   – {nombre} ({esc[k]['tasa'] * 100:.2f} % al año): {_tiempo(meses_para_liquidar(saldo, pago, tasa_real, esc[k]['tasa']))}")
    tp = C.TASA_PESOS_REESTRUCTURA
    filas.append(f"• Crédito en pesos a tasa fija de {tp * 100:.0f} %: {_tiempo(meses_para_liquidar(saldo, pago, tp))}")
    interes_pesos = saldo * tp / 12
    extra = ''
    if pago <= interes_pesos:
        extra = (f"\n\nOjo: a {tp * 100:.0f} % anual, solo los intereses del primer mes serían de unos ${interes_pesos:,.0f}; "
                 f"con un pago de ${pago:,.0f} no alcanzarías a bajar la deuda.")
    return (f"Con un saldo de ${saldo:,.0f} y pagando ${pago:,.0f} al mes, siempre lo mismo, el tiempo estimado para liquidar sería:\n"
            + '\n'.join(filas) + extra +
            "\n\nEs un cálculo ilustrativo con el motor del proyecto. Supuse una tasa real de "
            f"{tasa_real * 100:.0f} % para el crédito en UMA (si me dices la tuya, lo recalculo) y que tu pago no cambia, "
            "aunque en un crédito real la obligación en UMA sube cada febrero. Para tu caso completo usa «Ya tengo un crédito» y confirma tu saldo en el estado de cuenta.")


# ---------------------------------------------------------------- «¿cuánto me pueden prestar?»
_INT_MONTO = re.compile(r'(cuanto (me )?(pueden |puede |van a |podrian )?(prestar|prestan|presta|otorgar|otorgan|dar|dan)|monto (exacto|maximo|que me)|cuanto me (alcanza|toca)|que monto|cuanto puedo pedir)')
_SUELDO = re.compile(r'(?:gano|sueldo|salario|ingreso|cobro|me pagan)\D{0,25}?' + _NUM)
_PLAZO = re.compile(r'(\d{1,2})\s*anos')
_SUBC = re.compile(r'subcuenta\D{0,30}?' + _NUM)
PIDE_DATOS = 'sueldo básico mensual'


def monto_por_sueldo(pregunta: str, historial=None) -> str | None:
    q = _sin_acentos(pregunta)
    previo = ''
    if historial:
        previo = _sin_acentos(' '.join(h.get('texto', '') for h in historial[-2:] if h.get('rol') == 'bot'))
    pidio = _sin_acentos(PIDE_DATOS) in previo
    if not (_INT_MONTO.search(q) or (pidio and re.search(r'\d', q))):
        return None
    m = _SUELDO.search(q)
    if m:
        sueldo = _a_numero(m.group(1), m.group(2))
    else:
        nums = [_a_numero(x.group(1), x.group(2)) for x in re.finditer(_NUM, q)]
        sueldo = nums[0] if (pidio and nums) else None
    if not sueldo or sueldo < 3000 or sueldo > 500_000:
        return ('Para calcularte cuánto te podrían prestar necesito un dato: tu ' + PIDE_DATOS + ' (el sueldo base con el que cotizas, no el neto). '
                'Si quieres, dime también en cuántos años lo pagarías (por ejemplo 20) y el saldo de tu Subcuenta de Vivienda, si lo conoces. '
                'Ejemplo: «gano 25,000 al mes, a 20 años». También puedes usar la calculadora «Voy a pedir un crédito».')
    mp = _PLAZO.search(q)
    plazo = min(max(int(mp.group(1)), 5), 30) if mp else 20
    msub = _SUBC.search(q)
    subc = _a_numero(msub.group(1), msub.group(2)) if msub else 0.0
    mt = _TASA.search(q)
    tasa_real = float(mt.group(1)) / 100 if mt else 0.04
    r = C.solicitar(sueldo, plazo, tasa_real, C.TASA_PESOS_REESTRUCTURA, C.crecimiento_sueldo_publico())
    ext = f' + tu Subcuenta (${subc:,.0f})' if subc else ''
    tope = lambda b: ' (llegas al tope del programa)' if b else ''  # noqa: E731
    return (f"Con un sueldo básico de ${sueldo:,.0f} al mes y un plazo de {plazo} años, el descuento máximo por nómina es del 30 %: ${r['pago_max_inicial']:,.0f} al mes. "
            f"Con eso, el cálculo estimado de lo que podrías pagar es:\n"
            f"• Crédito en UMA (tasa real {tasa_real * 100:.0f} %): hasta ${r['monto_uma']:,.0f}{ext}{tope(r['limitado_por_tope_uma'])}\n"
            f"• Crédito en pesos (9 % fijo, referencia): hasta ${r['monto_pesos']:,.0f}{ext}{tope(r['limitado_por_tope_pesos'])}\n\n"
            "Es una estimación del proyecto, no una oferta: FOVISSSTE decide el monto final según tu sueldo, tu antigüedad, tu puntaje y tu Subcuenta de Vivienda, "
            "que se suma al monto. Si me das otro plazo o sueldo, lo recalculo. En la calculadora «Voy a pedir un crédito» ves además cómo cambiaría tu pago año con año.")


# ---------------------------------------------------------------- «costo total / diferencia entre plazos»
_INT_COSTO = re.compile(r'(costo total|cuanto (pagaria|pagare|pago|termino pagando|acabo pagando) (en total|de intereses|por intereses)|intereses (totales|en total|pagaria)|costo del credito|total de intereses|diferencia.{0,40}(plazo|anos)|comparar.{0,30}(plazo|anos)|cuanto me cuesta)')
# «a 20 y 30 años», «15, 20 o 25 años»: todos los plazos de la lista, no solo el último
_PLAZOS = re.compile(r'(\d{1,2}(?:\s*(?:,|y|o|u)\s*\d{1,2})*)\s*anos')
_PALABRAS = ((r'\bmedio millon\b', '500000'), (r'\bun millon\b', '1000000'), (r'\bdos millones\b', '2000000'))


def _palabras_a_numeros(q: str) -> str:
    for pat, val in _PALABRAS:
        q = re.sub(pat, val, q)
    return re.sub(r'(\d+(?:\.\d+)?)\s*millones?', lambda m: str(int(float(m.group(1)) * 1_000_000)), q)


def pago_fijo(monto: float, tasa_anual: float, anios: int) -> float:
    tm, n = tasa_anual / 12, anios * 12
    return monto / n if tm == 0 else monto * tm / (1 - (1 + tm) ** (-n))


def costo_total(pregunta: str) -> str | None:
    q = _palabras_a_numeros(_sin_acentos(pregunta))
    if not _INT_COSTO.search(q):
        return None
    plazos = sorted({int(x) for grupo in _PLAZOS.findall(q) for x in re.findall(r'\d{1,2}', grupo) if 1 <= int(x) <= 40})[:4]
    sin_plazos = _PLAZOS.sub(' ', q)
    sin_plazos = re.sub(r'\d+(?:\.\d+)?\s*(?:%|por ciento)', ' ', sin_plazos)
    montos = [_a_numero(m.group(1), m.group(2)) for m in re.finditer(_NUM, sin_plazos)]
    montos = [m for m in montos if m >= 10_000]
    if not montos:
        return ('Para calcular el costo total necesito el monto del crédito, el plazo en años y la tasa anual. '
                'Ejemplo: «crédito de 1,000,000 a 20 y 30 años al 6 %».')
    monto = montos[0]
    if not plazos:
        plazos = [20, 30]
    mt = _TASA.search(q)
    tasa = float(mt.group(1)) / 100 if mt else C.TASA_PESOS_REESTRUCTURA
    filas, totales = [], []
    for a in plazos:
        pg = pago_fijo(monto, tasa, a)
        tot = pg * a * 12
        totales.append(tot)
        filas.append(f"• {a} años: pagas ${pg:,.0f} al mes, en total ${tot:,.0f}, de los cuales ${tot - monto:,.0f} son intereses")
    dif = ''
    if len(plazos) >= 2:
        dif = (f"\n\nAl alargar el plazo de {plazos[0]} a {plazos[-1]} años, la mensualidad baja ${pago_fijo(monto, tasa, plazos[0]) - pago_fijo(monto, tasa, plazos[-1]):,.0f}, "
               f"pero pagas ${totales[-1] - totales[0]:,.0f} más de intereses en total.")
    nota_tasa = '' if mt else f' (no dijiste la tasa: usé {tasa * 100:.0f} %, la de referencia en pesos)'
    return (f"Para un crédito de ${monto:,.0f} con tasa de {tasa * 100:.1f} % anual{nota_tasa}, pagando siempre la misma mensualidad:\n" + '\n'.join(filas) + dif +
            "\n\nEs un cálculo en pesos con tasa fija. En un crédito en UMA el saldo y la mensualidad además se actualizan cada año con la UMA, "
            "así que el costo real puede ser distinto; para verlo usa la calculadora «Voy a pedir un crédito».")


# ---------------------------------------------------------------- «tengo un crédito desde 2015 y no baja mi deuda»
_INT_AMORT = re.compile(r'(tabla de amortizacion|amortizacion|he pagado|llevo pagando|me han retenido|me retienen|ilusion de pago.{0,80}(sueldo|gano)|(sueldo|gano).{0,120}(desde|en) (el )?((?<!\d)20[0-2]\d(?!\d))|desde (el )?(?<!\d)20[0-2]\d(?!\d).{0,200}(sueldo|gano|retenido|retienen)|no (ha )?baj(a|ado) (mi )?deuda|que (ha )?pasado con (mi )?credito|como va (mi )?credito|me prestaron.{0,80}(?<!\d)20[0-2]\d(?!\d)|(?<!\d)20[0-2]\d(?!\d).{0,120}me prestaron)')
_ANIO = re.compile(r'(?:desde|en|del|de)\s+(?:el\s+)?((?<!\d)20[0-2]\d(?!\d))')
_MONTO_ORIG = re.compile(r'(?:me prestaron|me dieron|monto (?:de|original)\b|credito de\b|prestamo de\b|solicite)\D{0,20}?' + _NUM)
PIDE_AMORT = 'año en que empezó tu crédito'


_INT_EXPLICA = re.compile(r'(por que (estoy )?(pago|pagando|me retienen|me quitan).{0,20}(de mas|mas)|pago de mas|pagando de mas|que significa (la )?(mensualidad )?(necesaria|se necesita)|explica(me)? (la )?tabla|no entiendo (la )?tabla|por que (sigo )?debo mas|por que no baja|de donde sale (el )?excedente|que pasa (en|dentro de) (la )?tabla)')


_ANIO_TXT = r'(?<!\d)(20[0-2]\d)(?!\d)'
_ANIO_PENS = re.compile(r'(?:me (?:pensione|jubile|retire)|pensionad[oa]|jubilad[oa]|retirad[oa])\D{0,25}?' + _ANIO_TXT)
_PENSIONADO = re.compile(r'pension|jubil|me retire|retirad[oa]')
_ACTIVO = re.compile(r'sigo trabajando|sigo activ|estoy activ|en activo|sigo en (el )?servicio|todavia trabajo|aun trabajo|no me he (pensionado|jubilado)')
_SUELDO_INI = re.compile(r'(?:ganaba|mi sueldo era|sueldo (?:era|inicial|de entonces|de ese entonces|de ese ano|cuando (?:lo )?(?:pedi|solicite|empece))'
                         r'|cuando (?:lo )?(?:pedi|solicite|empece)\D{0,30}?(?:ganaba|sueldo(?: era)?))\D{0,25}?' + _NUM)
_SUELDO_EN_ANIO = re.compile(r'(?:sueldo|ganaba|gane)\s+(?:en|de)\s+(?:el\s+)?(?:ano\s+)?' + _ANIO_TXT + r'\s+(?:era\s+|fue\s+)?(?:de\s+)?' + _NUM)
_PENSION_MONTO = re.compile(r'(?:mi pension|pension (?:es|de|mensual|actual)|cobro de pension|me pagan de pension|recibo de pension|de pension recibo|recibo)\D{0,20}?' + _NUM)
_SALDO_EDO = re.compile(r'(?:mi saldo (?:es|actual|hoy|de hoy)|debo hoy|hoy debo|saldo (?:de|en) mi estado de cuenta|mi estado de cuenta dice|estado de cuenta)\D{0,25}?' + _NUM)
_NO_SE = re.compile(r'\bno (?:lo )?se\b|no recuerdo|no me acuerdo|calcula(?:lo)? (?:asi|con eso|como sea)|asi esta bien|con eso')


def _quitar(q: str, m) -> str:
    return q[:m.start()] + ' ' * (m.end() - m.start()) + q[m.end():] if m else q


def _datos_credito(q: str) -> dict:
    """Saca del texto los datos del crédito: año de inicio, monto, sueldo de entonces y de hoy, pensión y desde cuándo.
    Cada dato encontrado se borra del texto para que otro patrón no lo vuelva a leer (p. ej., el año de la pensión)."""
    d = {'anio': None, 'monto': None, 'sueldo_inicial': None, 'sueldo_hoy': None, 'pension': None, 'pensionado_desde': None,
         'situacion': None, 'saldo_edo': None}
    m = _ANIO_PENS.search(q)
    if m:
        d['pensionado_desde'] = int(m.group(1))
        q = _quitar(q, m)
    m = _SALDO_EDO.search(q)
    if m and _a_numero(m.group(1), m.group(2)) >= 10_000:
        d['saldo_edo'] = _a_numero(m.group(1), m.group(2))
        q = _quitar(q, m)
    m = next((x for x in _MONTO_ORIG.finditer(q) if _a_numero(x.group(1), x.group(2)) >= 50_000), None)
    if m:
        d['monto'] = _a_numero(m.group(1), m.group(2))
        q = _quitar(q, m)
    m = _ANIO.search(q) or re.search(_ANIO_TXT, q)
    if m:
        d['anio'] = int(m.group(1))
    m = _SUELDO_EN_ANIO.search(q)
    if m and 3000 <= _a_numero(m.group(2), m.group(3)) <= 500_000:
        clave = 'sueldo_inicial' if d['anio'] is None or int(m.group(1)) <= d['anio'] + 1 else 'sueldo_hoy'
        d[clave] = _a_numero(m.group(2), m.group(3))
        d['anio'] = d['anio'] or int(m.group(1))
        q = _quitar(q, m)
    m = _SUELDO_INI.search(q)
    if m and 3000 <= _a_numero(m.group(1), m.group(2)) <= 500_000:
        d['sueldo_inicial'] = _a_numero(m.group(1), m.group(2))
        q = _quitar(q, m)
    m = _PENSION_MONTO.search(q)
    if m and 1000 <= _a_numero(m.group(1), m.group(2)) <= 500_000:
        d['pension'] = _a_numero(m.group(1), m.group(2))
        q = _quitar(q, m)
    sin_anios = re.sub(_ANIO_TXT, ' ', q)
    m = _SUELDO.search(sin_anios)
    if m and 3000 <= _a_numero(m.group(1), m.group(2)) <= 500_000:
        d['sueldo_hoy'] = _a_numero(m.group(1), m.group(2))
    if d['pensionado_desde'] or d['pension'] or (_PENSIONADO.search(q) and not _ACTIVO.search(q)):
        d['situacion'] = 'pensionado'
        if d['pension'] is None and d['sueldo_hoy'] is not None and re.search(r'pension', q):
            d['pension'], d['sueldo_hoy'] = d['sueldo_hoy'], None
    elif _ACTIVO.search(q) or d['sueldo_hoy']:
        d['situacion'] = 'activo'
    mp = _PLAZO.search(re.sub(r'(?:desde hace|hace|llevo)\s+\d{1,2}\s*anos', ' ', q))
    d['plazo'] = min(max(int(mp.group(1)), 5), 30) if mp else 30
    mt = _TASA.search(q)
    d['tasa'] = float(mt.group(1)) / 100 if mt else 0.04
    return d


def _faltantes(d: dict) -> list[str]:
    f = []
    if not d['anio']:
        f.append('¿En qué año empezó tu crédito?')
    if not (d['monto'] or d['sueldo_inicial']):
        f.append('¿Cuánto te prestaron, o cuál era tu sueldo básico cuando lo pediste? (si sabes los dos, mejor)')
    if d['situacion'] is None:
        f.append('¿Sigues trabajando o ya te pensionaste? Si te pensionaste, ¿desde qué año?')
    elif d['situacion'] == 'activo' and not d['sueldo_hoy']:
        f.append('¿Cuál es tu sueldo básico de hoy? (el de tu talón de pago, sin compensaciones)')
    elif d['situacion'] == 'pensionado':
        if not d['pensionado_desde']:
            f.append('¿Desde qué año estás pensionado?')
        if not d['pension']:
            f.append('¿Cuánto recibes de pensión al mes?')
    return f


def _puede_calcular(d: dict) -> bool:
    return bool(d['anio'] and (d['monto'] or d['sueldo_inicial'] or d['sueldo_hoy'] or (d['pension'] and d['pensionado_desde'])))


def _simular(d: dict, escenario: str | None = None):
    from .. import amortizacion as A
    pens = d['pensionado_desde']
    if d['situacion'] == 'pensionado' and not pens:
        pens = A.ANIO_HOY                                   # no dijo desde cuándo: se calcula como si fuera este año (se avisa)
    kw = dict(sueldo=d['sueldo_hoy'], sueldo_inicial=d['sueldo_inicial'], monto=d['monto'], anio_inicio=d['anio'],
              plazo_anios=d['plazo'], tasa_real=d['tasa'], pensionado_desde=pens if d['situacion'] == 'pensionado' else None,
              pension_hoy=d['pension'])
    return A.simular(escenario=escenario, **kw) if escenario else A.tres_escenarios(**kw)


def explicar_tabla(pregunta: str, historial=None) -> str | None:
    """Seguimiento: «¿por qué pago de más?». Reconstruye la tabla con los datos que el usuario dio antes y la explica."""
    from .. import amortizacion as A
    q = _sin_acentos(pregunta)
    if not _INT_EXPLICA.search(q):
        return None
    previos = _palabras_a_numeros(_sin_acentos(' '.join(h.get('texto', '') for h in (historial or []) if h.get('rol') == 'user')))
    d = _datos_credito(previos)
    if not _puede_calcular(d):
        return ('Te explico cómo funciona, y con tus datos lo hago con números. Cuando un crédito en UMA lleva años: (1) lo que te retienen es el 30 % de tu sueldo '
                '(o de tu pensión) de ese momento, así que sube cuando sube tu sueldo; (2) lo que el crédito pide se fijó al inicio en UMA y sube cada febrero con la UMA; '
                '(3) si tu sueldo sube más rápido que la UMA, te retienen más de lo necesario y ese excedente, si se abona a capital, adelanta tu último pago; si sube menos, '
                'la diferencia se vuelve adeudo; (4) al inicio casi todo se va a intereses y cada febrero la UMA sube el saldo, por eso la deuda tarda en bajar. '
                'Dime el año en que empezó tu crédito, cuánto te prestaron o tu sueldo de entonces, y tu sueldo o pensión de hoy, y te lo calculo con tus números.')
    r = _simular(d, 'medio')
    return 'Te explico lo que pasa en tu tabla:\n\n' + '\n\n'.join(A.explicar(r))


def amortizacion_texto(pregunta: str, historial=None) -> str | None:
    from .. import amortizacion as A
    q = _palabras_a_numeros(_sin_acentos(pregunta))
    previo = ''
    if historial:
        previo = _sin_acentos(' '.join(h.get('texto', '') for h in historial[-2:] if h.get('rol') == 'bot'))
    pidio = _sin_acentos(PIDE_AMORT) in previo or 'te armo la tabla de amortizacion' in previo
    if not (_INT_AMORT.search(q) or (pidio and (re.search(r'\d', q) or _NO_SE.search(q) or _PENSIONADO.search(q) or _ACTIVO.search(q)))):
        return None
    if pidio:
        # La persona contesta lo que le faltaba: se junta con lo que ya había dicho (año, monto) para no volver a pedirlo.
        antes = _palabras_a_numeros(_sin_acentos(' '.join(h.get('texto', '') for h in (historial or [])[-6:] if h.get('rol') == 'user')))
        q = antes + ' . ' + q
    # «¿por qué mi deuda es mayor si siempre he pagado?» sin ningún dato es una pregunta general: la contestan las
    # fuentes. Solo se piden datos si la persona pidió la tabla o ya dio un año o un sueldo.
    if not (pidio or re.search(r'amortizacion', q) or re.search(r'\d', q)):
        return None
    d = _datos_credito(q)
    if pidio:
        # Respuesta con números sueltos («20000, 2016, 30 años»): un número grande es el monto; uno de sueldo, el ingreso de hoy.
        actual = _palabras_a_numeros(_sin_acentos(pregunta))
        sueltos = [_a_numero(x.group(1), x.group(2)) for x in re.finditer(_NUM, re.sub(_ANIO_TXT + r'|\d{1,2}\s*anos|\d+(?:\.\d+)?\s*%', ' ', actual))]
        for v in sueltos:
            if v >= 50_000 and not d['monto']:
                d['monto'] = v
            elif 3000 <= v < 50_000 and not (d['sueldo_hoy'] or d['pension']):
                if d['situacion'] == 'pensionado':
                    d['pension'] = v
                else:
                    d['sueldo_hoy'], d['situacion'] = v, d['situacion'] or 'activo'
        if not d['anio']:
            m = re.search(_ANIO_TXT, actual)
            d['anio'] = int(m.group(1)) if m else None
    faltan = _faltantes(d)
    # Primera vez: se pregunta lo que falte. Si ya se preguntó (o dijo «no sé»), se calcula con lo que haya y se avisa qué se supuso.
    if faltan and not (pidio and _puede_calcular(d)):
        tengo = '; '.join(filter(None, [
            f'tu crédito empezó en {d["anio"]}' if d['anio'] else '', f'te prestaron ${d["monto"]:,.0f}' if d['monto'] else '',
            f'tu sueldo de entonces era ${d["sueldo_inicial"]:,.0f}' if d['sueldo_inicial'] else '',
            f'hoy ganas ${d["sueldo_hoy"]:,.0f}' if d['sueldo_hoy'] else '',
            'estás pensionado' + (f' desde {d["pensionado_desde"]}' if d['pensionado_desde'] else '') if d['situacion'] == 'pensionado' else '',
            f'recibes ${d["pension"]:,.0f} de pensión' if d['pension'] else '']))
        preguntas = '\n'.join(f'{i}. {t}' for i, t in enumerate(faltan, 1))
        return ('Con gusto te armo la tabla de amortización de tu crédito. ' + (f'Ya tengo: {tengo}. ' if tengo else '') +
                f'Para calcularlo bien me falta:\n{preguntas}\n\n'
                'Lo que te descuentan es el 30 % de tu sueldo (o de tu pensión) de cada momento, y lo que pide el crédito sube con la UMA: por eso importa '
                'cómo cambió tu ingreso. El plazo, si no lo sabes, lo tomo de 30 años. Si no sabes algún dato, dime «no sé» y lo calculo con supuestos que te diré.')
    if not _puede_calcular(d):
        return ('Para armar tu tabla necesito al menos el año en que empezó tu crédito y uno de estos datos: cuánto te prestaron, tu sueldo de cuando lo pediste '
                'o tu sueldo (o pensión) de hoy.')
    esc = _simular(d)
    r = esc['medio']
    anio = d['anio']
    nota_anio = (f' (la serie del proyecto empieza en {A.ANIO_MIN}, así que tomé {A.ANIO_MIN} como primer año)' if anio < A.ANIO_MIN else
                 ' (hasta 2015 tu crédito se actualizaba con el salario mínimo; desde 2016, con la UMA)' if anio < 2016 else '')
    datos = [f"te prestaron ${r['monto']:,.0f}" + (' (estimado)' if r['monto_estimado'] else ''),
             f"tu sueldo de {r['anio_inicio']} era ≈${r['sueldo_inicial']:,.0f}" + ('' if d['sueldo_inicial'] else ' (estimado)')]
    if r['pensionado_desde'] is not None:
        datos.append(f"te pensionaste en {r['pensionado_desde']}" + ('' if d['pensionado_desde'] else ' (supuesto: no me dijiste el año)') +
                     f" y hoy recibes ≈${r['pension_hoy']:,.0f}" + ('' if d['pension'] else ' (estimado)'))
    else:
        datos.append(f"hoy ganas ≈${r['sueldo_hoy']:,.0f}" + ('' if d['sueldo_hoy'] else ' (estimado)'))
    lin = []
    for a in r['anual']:
        if a['anio'] > A.ANIO_HOY + 3:
            break
        marca = ' (proyección)' if a['anio'] > A.ANIO_HOY else ''
        de = ' (30 % de tu pensión)' if a['situacion'] == 'Pensionado' else ''
        venc = f" · {a['meses_vencidos_fin']:.1f} mensualidades vencidas" if a['meses_vencidos_fin'] >= 0.05 else ''
        lin.append(f"• {a['anio']}{marca}: retienen ${a['pago_mensual_fin']:,.0f}/mes{de} · se necesitan ${a['requerido_fin']:,.0f} · "
                   f"actualización por {'salario mínimo' if a['anio'] < 2016 else 'UMA'} +${a['actualizacion_uma']:,.0f} · saldo ${a['saldo_fin']:,.0f}{venc}")
    if r['estado_hoy'] == 'Deteriorado':
        veredicto = (f"\n\nSegún este cálculo tu crédito está DETERIORADO: hoy tendrías unas {r['meses_vencidos_hoy']:.1f} mensualidades vencidas "
                     f"(desde {r['anio_deterioro']} pasaste de 6). Llevas ${r['pagado_hoy']:,.0f} pagados y debes ${r['saldo_hoy']:,.0f}.")
    elif r['saldo_hoy'] > r['monto']:
        veredicto = (f"\n\nAquí está la ilusión de pago: llevas ${r['pagado_hoy']:,.0f} pagados y todavía debes ${r['saldo_hoy']:,.0f}, "
                     f"${r['saldo_hoy'] - r['monto']:,.0f} MÁS que lo que te prestaron.")
    else:
        veredicto = (f"\n\nLlevas ${r['pagado_hoy']:,.0f} pagados y debes ${r['saldo_hoy']:,.0f}, ${r['monto'] - r['saldo_hoy']:,.0f} menos que lo que te prestaron.")
    if d['saldo_edo']:
        dif = r['saldo_hoy'] - d['saldo_edo']
        veredicto += (f" Tu estado de cuenta dice ${d['saldo_edo']:,.0f}: el cálculo da ${abs(dif):,.0f} {'más' if dif > 0 else 'menos'}. "
                      + ('Están cerca, así que los supuestos se parecen a tu caso.' if abs(dif) <= 0.1 * d['saldo_edo'] else
                         'La diferencia es grande: algún supuesto no se parece a tu caso (tu tasa, tu sueldo de cada año o cómo se aplicaron tus pagos). '
                         'Confía en tu estado de cuenta.'))
    exceso = '\n\nQué está pasando en la tabla:\n' + '\n\n'.join(A.explicar(r))
    fin = []
    for k, nombre in (('bajo', 'UMA sube lo mínimo'), ('medio', 'UMA sube como en promedio'), ('alto', 'UMA sube lo máximo')):
        e = esc[k]
        fin.append(f"– {nombre}: " + (f"terminas de pagar en {e['anio_inicio'] + (e['liquida_en_meses'] - 1) // 12} (a los {e['liquida_en_meses'] // 12} años y {e['liquida_en_meses'] % 12} meses)"
                                      if e['liquida_en_meses'] and e['liquida_en_meses'] <= e['plazo_anios'] * 12 else
                                      f"al terminar el plazo, en {e['anio_inicio'] + e['plazo_anios'] - 1}, aún deberías "
                                      f"${next(a['saldo_fin'] for a in e['anual'] if a['anio'] == e['anio_inicio'] + e['plazo_anios'] - 1):,.0f}"
                                      if any(a['anio'] == e['anio_inicio'] + e['plazo_anios'] - 1 for a in e['anual']) else
                                      f"terminas de pagar en {e['anio_inicio'] + (len(e['filas']) - 1) // 12}"))
    supuestos = '\n'.join('• ' + t for t in r['supuestos'] + ['La UMA hasta 2026 es la real; después sigue cada escenario. Tasa real de '
                                                                f"{d['tasa'] * 100:.0f} % y plazo de {d['plazo']} años si no me dijiste otros."])
    return (f"Armé la tabla de tu crédito desde {r['anio_inicio']}{nota_anio} con estos datos: {'; '.join(datos)}.\n\n" + '\n'.join(lin) + veredicto + exceso +
            "\n\nHacia adelante:\n" + '\n'.join(fin) + "\n\nSupuestos:\n" + supuestos +
            "\n\nPara exactitud, compara con tu estado de cuenta: si me dices tu saldo de hoy, lo comparo con el cálculo. "
            "Puedes ver la tabla mes por mes en la sección «Ya tengo un crédito» de la página.")


def responder(pregunta: str, historial=None) -> str | None:
    return (explicar_tabla(pregunta, historial) or amortizacion_texto(pregunta, historial) or responder_liquidacion(pregunta) or costo_total(pregunta)
            or monto_por_sueldo(pregunta, historial))
