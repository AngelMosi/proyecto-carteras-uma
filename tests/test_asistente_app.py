"""API de la página «Mi crédito»: validación, cálculos con el motor del repositorio y errores del asistente."""
import httpx
import pytest
from fastapi.testclient import TestClient

from asistente import app as A, calculos as C
from asistente.chat import rag
from src import simulador as S

H = {'X-PP801': '1'}
TENGO = {'saldo': 1050000, 'monto_original': 900000, 'tasa_real': 4, 'meses_restantes': 240, 'obligacion': 8500, 'adeudo': 62000,
         'sueldo': 28000, 'situacion': 'activo', 'antiguedad_anios': 11, 'pago_por_nomina_ultimo_anio': True}
CLIENTE = TestClient(A.app)


def test_pagina_y_referencias():
    assert 'Mi crédito' in CLIENTE.get('/').text
    r = CLIENTE.get('/api/referencias').json()
    assert abs(r['escenarios']['medio']['tasa'] - 0.0485) < 0.0005 and abs(r['escenarios']['bajo']['tasa'] - 0.0283) < 1e-6
    assert r['tasa_pesos_reestructura'] == 0.09


def test_sin_cabecera_se_rechaza():
    assert CLIENTE.post('/api/tengo', json=TENGO).status_code == 403


def test_tengo_usa_el_motor_del_repositorio():
    r = CLIENTE.post('/api/tengo', json=TENGO, headers=H).json()
    assert r['diagnostico']['estado'] == 'Deteriorado' and r['elegibilidad']['cumple']
    df = S.simular(1050000, S.Alternativa('p', 'pesos', 0.09, 240), 0.0)
    assert r['pesos']['pago_inicial'] == pytest.approx(df['pago_mxn'].iloc[0])
    assert len(r['explicacion']) >= 4


def test_pensionado_no_califica_a_la_reestructura_2026():
    r = CLIENTE.post('/api/tengo', json={**TENGO, 'situacion': 'pensionado'}, headers=H).json()
    assert r['elegibilidad']['cumple'] is False and r['elegibilidad']['grupo_orientativo'] is None


@pytest.mark.parametrize('adeudo,saldo,estado', [(0, 800000, 'Sano'), (0, 1000000, 'Ilusión de pago'), (60000, 1000000, 'Deteriorado')])
def test_diagnostico(adeudo, saldo, estado):
    assert C.diagnostico(saldo, 900000, 8500, adeudo)['estado'] == estado


def test_solicitar_respeta_topes_y_capacidad():
    r = CLIENTE.post('/api/solicitar', json={'sueldo': 30000, 'plazo_anios': 25, 'tasa_real': 4, 'tasa_pesos': 9, 'crec_sueldo': 6.4}, headers=H).json()
    assert r['pago_max_inicial'] == pytest.approx(9000) and r['monto_uma'] > r['monto_pesos']
    r2 = CLIENTE.post('/api/solicitar', json={'sueldo': 200000, 'plazo_anios': 30}, headers=H).json()
    assert r2['monto_uma'] == pytest.approx(C.TOPE_UMA) and r2['monto_pesos'] == pytest.approx(C.TOPE_PESOS)


@pytest.mark.parametrize('cambio', [{'saldo': -1}, {'tasa_real': 50}, {'meses_restantes': 3}, {'situacion': 'otro'}, {'extra': 1}])
def test_validacion_rechaza_datos_absurdos(cambio):
    assert CLIENTE.post('/api/tengo', json={**TENGO, **cambio}, headers=H).status_code == 422


def test_estado_no_expone_la_clave(monkeypatch):
    monkeypatch.setenv('NVIDIA_API_KEY', 'nvapi-secreta-123')
    assert 'secreta' not in CLIENTE.get('/api/estado').text


def test_chat_sin_clave_dice_que_falta(monkeypatch):
    monkeypatch.setenv('LLM_PROVIDER', 'nvidia'); monkeypatch.setenv('NVIDIA_API_KEY', '')
    r = CLIENTE.post('/api/preguntar', json={'texto': '¿Qué es la ilusión de pago?'}, headers=H)
    assert r.status_code == 503 and 'clave' in r.json()['detail']


def _cfg():
    return {'provider': 'nvidia', 'label': 'NVIDIA', 'url': 'https://x/v1/chat/completions', 'model': 'm', 'key': 'k', 'configured': True}


def _transporte(texto, estado=200):
    def h(req):
        return httpx.Response(estado, json={'choices': [{'message': {'content': texto}}]})
    return httpx.MockTransport(h)


def test_chat_responde_con_fuentes():
    t, refs, modo = rag.answer('¿Quién califica a la reestructura?', _cfg(), transport=_transporte('Trabajadores en activo [1].'))
    assert 'activo' in t and refs and refs[0]['title'].startswith('[1]')


def test_chat_respaldo_ollama(monkeypatch):
    monkeypatch.setenv('LLM_FALLBACK', 'ollama')
    def h(req):
        if 'nvidia' in str(req.url) or 'x/v1' in str(req.url):
            return httpx.Response(500)
        return httpx.Response(200, json={'choices': [{'message': {'content': 'Respuesta local.'}}]})
    t, refs, modo = rag.answer('¿Qué es una quita?', _cfg(), transport=httpx.MockTransport(h))
    assert t == 'Respuesta local.' and 'Ollama' in modo


def test_chat_error_claro_con_clave_invalida():
    with pytest.raises(rag.ChatError) as e:
        rag.answer('¿Qué es una quita?', _cfg(), transport=_transporte('', 401))
    assert 'clave' in e.value.message


def test_chat_modelo_de_razonamiento_vacio_da_mensaje():
    with pytest.raises(rag.ChatError) as e:
        rag.answer('¿Qué es una quita?', _cfg(), transport=_transporte('<think>pensando</think>'))
    assert 'no devolvió texto' in e.value.message


def test_caso_cargado_llega_al_modelo():
    visto = {}
    def h(req):
        visto['cuerpo'] = req.content.decode()
        return httpx.Response(200, json={'choices': [{'message': {'content': 'ok'}}]})
    caso = C.resumen_para_chat(C.solicitar(30000, 25, 0.04, 0.09, 0.064))
    rag.answer('Explícame mi caso', _cfg(), transport=httpx.MockTransport(h), caso=caso)
    assert 'CASO DEL USUARIO' in visto['cuerpo'] and 'va a pedir un crédito' in visto['cuerpo']


def test_api_amortizacion(client=None):
    from fastapi.testclient import TestClient
    from asistente.app import app
    c = TestClient(app)
    b = {'sueldo': 20000, 'anio_inicio': 2016, 'plazo_anios': 30, 'tasa_real': 4}
    assert c.post('/api/amortizacion', json=b).status_code in (403, 400, 401, 422)   # sin cabecera de guardia
    r = c.post('/api/amortizacion', json=b, headers={'X-PP801': '1'})
    assert r.status_code == 200
    d = r.json()
    assert len(d['explicacion']) >= 4 and d['saldo_hoy'] > 0.95 * d['monto'] and len(d['anual']) >= 10 and d['filas'][0]['mes'] == 1
    assert c.post('/api/amortizacion', json={**b, 'anio_inicio': 2005}, headers={'X-PP801': '1'}).status_code == 422


def test_estado_indica_modo_local(monkeypatch):
    from fastapi.testclient import TestClient
    from asistente.app import app
    monkeypatch.setenv('LLM_PROVIDER', 'ollama')
    e = TestClient(app).get('/api/estado').json()
    assert e['local'] is True and e['clave'] == 'configurada'
