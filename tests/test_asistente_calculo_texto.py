from asistente.chat import calculo_texto as T
from asistente.chat import rag


def test_extrae_saldo_y_pago():
    d = T.extraer('si debo 850000 y pago 5000 mensuales, cuanto tiempo tardare en liquidar mi credito')
    assert d == {'saldo': 850000.0, 'pago': 5000.0, 'tasa_real': None}


def test_extrae_con_comas_y_tasa():
    d = T.extraer('Debo $700,000 y pago $12,000 al mes al 4%, cuanto tardo en liquidar')
    assert d['saldo'] == 700000 and d['pago'] == 12000 and d['tasa_real'] == 0.04


def test_no_confunde_preguntas_normales():
    assert T.extraer('¿Qué es una UMA?') is None
    assert T.extraer('cuanto tiempo dura el tramite') is None


def test_meses_liquidar():
    assert T.meses_para_liquidar(120000, 10000, 0.0) == 12
    assert T.meses_para_liquidar(850000, 5000, 0.09) is None


def test_plurales():
    assert T._tiempo(13) == '1 año y 1 mes'
    assert T._tiempo(24) == '2 años'
    assert T._tiempo(5) == '5 meses'


def test_answer_no_llama_modelo():
    def boom(*a, **k):
        raise AssertionError('no debe llamar al modelo')
    texto, fuentes, nota = rag.answer('debo 850000 y pago 9000 mensuales, cuanto tiempo tardare en liquidar', None, transport=boom)
    assert 'pesos' in texto and fuentes == [] and 'Cálculo' in nota


def test_monto_pide_datos_y_luego_calcula():
    q = 'Me dices que me pueden dar hasta 520 umas pero quiero saber el monto exacto, cuanto me pueden prestar'
    r = T.responder(q)
    assert r and 'sueldo básico mensual' in r
    hist = [{'rol': 'user', 'texto': q}, {'rol': 'bot', 'texto': r}]
    r2 = T.responder('gano 25,000 a 20 años', hist)
    assert r2 and '$7,500' in r2 and 'UMA' in r2
    r3 = T.responder('25000', hist)
    assert r3 and '$7,500' in r3


def test_monto_no_se_activa_con_otras_preguntas():
    assert T.responder('¿Qué es una UMA?') is None
    assert T.responder('gano 25000') is None


def test_costo_total_dos_plazos():
    r = T.responder('Qué diferencia habría en el costo total de un crédito de un de un millón a 20 años y 30 años considerando una tasa de interés anual del 6%')
    assert r and '20 años' in r and '30 años' in r and '$7,164' in r and '$5,996' in r and 'más de intereses' in r


def test_costo_total_pide_monto():
    r = T.responder('cual es el costo total del credito')
    assert r and 'monto' in r


def test_amortizacion_texto_ilusion_de_pago():
    q = ('tengo un credito desde el 2015, mi sueldo mensual es de 20,000 pesos y lo pago a 30 años, '
         'me han retenido mensualmente 30% de mi sueldo pero no ha bajado mi deuda')
    r = T.responder(q)
    assert 'Me falta' not in r or '¿Cuánto te prestaron' in r          # primero pregunta lo que falta
    r2 = T.responder('no sé', [{'rol': 'user', 'texto': q}, {'rol': 'bot', 'texto': r}])
    assert 'Hacia adelante' in r2 and 'Tasa real de 4 %' in r2 and '(estimado)' in r2


def test_amortizacion_pide_datos():
    r = T.responder('quiero mi tabla de amortizacion')
    assert r and '¿En qué año empezó tu crédito?' in r
    hist = [{'rol': 'bot', 'texto': r}]
    r2 = T.responder('20000, 2016, 30 años', hist)
    assert r2 and 'Hacia adelante' in r2


def test_explica_por_que_pago_de_mas_con_los_datos_previos():
    q = 'tengo un credito desde el 2015, mi sueldo mensual es de 20,000 pesos y lo pago a 30 años, me han retenido 30% pero no ha bajado mi deuda'
    r = T.responder(q)
    r2 = T.responder('¿por qué estoy pagando de más si pedí un crédito?', [{'rol': 'user', 'texto': q}, {'rol': 'bot', 'texto': r}])
    assert 'excedente' in r2 and '30 % de tu sueldo' in r2 and 'Hacia adelante' not in r2


def test_explica_sin_datos_da_version_general():
    r = T.responder('no entiendo la tabla')
    assert r and 'sueldo' in r
