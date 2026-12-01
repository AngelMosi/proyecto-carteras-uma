"""Recuperación del asistente: responde preguntas de acreditados y rechaza lo ajeno, sin llamar a ningún modelo."""
import pytest

from asistente.chat import rag

DENTRO = [
    '¿Qué porcentaje de créditos de la CDMX está deteriorado?', '¿Qué es la ilusión de pago?',
    '¿Quién califica a la reestructura?', '¿Cuánto cuesta el pago inicial de la reestructura?',
    '¿Los créditos nuevos serán en pesos en 2027?', '¿Por qué mi deuda es mayor que lo que me prestaron?',
    '¿Me conviene pedir un crédito en UMA o en pesos?', '¿Cuánto prestan en pesos?', '¿Qué tasa cobra Banorte?',
    '¿Cuánto subió la UMA en 2023?', '¿Cómo solicito el crédito?', '¿Puede un pensionado entrar a la reestructura?',
    '¿Me cobran por el trámite?', '¿Qué es una quita?', '¿Es asesoría financiera esto?', '¿Qué es el CAT?',
    '¿Qué es la subcuenta de vivienda?', 'mi saldo no baja aunque pago', '¿cuánto es el tope de crédito en UMA?',
    '¿Cuántos años tengo para pagar?', '¿Qué documentos necesito?', '¿Qué es una UMA?', 'que es la uma', '¿Qué es el FOVISSSTE?', '¿Qué es el SAR?', '¿Qué es la inflación?', '¿Qué es un crédito hipotecario?',
]
FUERA = [
    '¿Cuál es la capital de Francia?', '¿Quién ganó el mundial?', 'dame una receta de pozole', '¿Qué es XGBoost?',
    '¿Cómo funciona una red neuronal?', 'Explícame el modelo SHAP', '¿Cuál es el AUC del modelo?',
    '¿Qué opinas del presidente?', 'Escribe un poema', '¿Cuánto cuesta un iPhone?', '¿Cómo se instala Python?',
    '¿Cuál es el clima hoy?',
]


def relevante(q):
    idx = rag.get_index()
    hits = idx.search(q)
    return bool(hits) and hits[0][0] >= rag.MIN_SCORE and idx.cobertura(q, hits) >= rag.MIN_COBERTURA


@pytest.mark.parametrize('q', DENTRO)
def test_pregunta_del_tema_recupera_fuentes(q):
    assert relevante(q), q


@pytest.mark.parametrize('q', FUERA)
def test_pregunta_ajena_se_rechaza_sin_llamar_al_modelo(q):
    cfg = {'provider': 'nvidia', 'label': 'X', 'url': 'http://x', 'model': 'm', 'key': 'k', 'configured': True}
    texto, refs, modo = rag.answer(q, cfg, transport=None)
    assert texto.startswith(rag.REFUSAL) and refs == []


def test_corpus_sin_metodologia():
    fuentes = {c['source'] for c in rag.get_index().chunks}
    assert not any(n in fuentes for n in ('resultados_modelos.md', 'hpc.md', 'resultados_hpc.md'))


@pytest.mark.parametrize('q,debe', [('hola', 'Hola'), ('¡Buenas tardes!', 'Hola'), ('gracias', 'gusto'), ('Muchas gracias', 'gusto'), ('adiós', 'Hasta luego')])
def test_charla_basica_sin_modelo(q, debe):
    t, refs, modo = rag.answer(q, {'configured': True}, transport=None)
    assert debe in t and 'no se consultó el modelo' in modo


def test_pregunta_de_seguimiento_usa_la_anterior():
    hist = [{'rol': 'user', 'texto': '¿Quién califica a la reestructura?'}, {'rol': 'bot', 'texto': 'Los trabajadores en activo [1].'}]
    assert 'reestructura' in rag._consulta('¿y los pensionados?', hist)
    assert rag._consulta('¿Qué es una quita?', hist) == '¿Qué es una quita?'


def test_rechazo_ofrece_temas():
    cfg = {'provider': 'nvidia', 'label': 'X', 'url': 'http://x', 'model': 'm', 'key': 'k', 'configured': True}
    t, _, _ = rag.answer('¿Cuál es la capital de Francia?', cfg)
    assert 'Puedo ayudarte con' in t


# ---- modo flexible -----------------------------------------------------------------------------------
import httpx


def _cfg():
    return {'provider': 'nvidia', 'label': 'NVIDIA', 'url': 'https://x/v1/chat/completions', 'model': 'm', 'key': 'k', 'configured': True}


def _mock(texto):
    visto = []

    def h(req):
        visto.append(req.content.decode())
        return httpx.Response(200, json={'choices': [{'message': {'content': texto}}]})
    return httpx.MockTransport(h), visto


def test_concepto_general_se_explica_con_etiqueta():
    tr, visto = _mock('El interés es el costo de usar dinero prestado.')
    t, refs, modo = rag.answer('¿Qué es el interés?', _cfg(), transport=tr)
    assert t.startswith(rag.ETIQUETA_GENERAL) and refs == [] and 'Explicación general' in modo and visto


def test_modo_general_avisa_si_hay_cifras():
    tr, _ = _mock('Si pides prestado 100 y pagas 10 % de interés, devuelves 110.')
    t, _, _ = rag.answer('¿Cómo funciona el interés compuesto?', _cfg(), transport=tr)
    assert rag.AVISO_CIFRAS in t


def test_modo_general_respeta_el_rechazo_del_modelo():
    tr, _ = _mock(rag.REFUSAL)
    t, _, _ = rag.answer('¿Qué es el interés?', _cfg(), transport=tr)
    assert t.startswith(rag.REFUSAL) and not t.startswith(rag.ETIQUETA_GENERAL)


@pytest.mark.parametrize('q', ['¿Cuál es la tasa de Santander?', '¿Cuánto cobra Banorte de interés en 2027?', '¿Qué tasa tendrá la UMA en 2027?',
                               '¿Cuál es la tasa del crédito del ISSSTE para pensionados?'])
def test_cifras_y_reglas_especificas_nunca_salen_del_modo_general(q):
    tr, visto = _mock('Es del 9 %.')
    t, _, modo = rag.answer(q, _cfg(), transport=tr)
    if 'Explicación general' in modo:
        pytest.fail(q)


@pytest.mark.parametrize('q', FUERA)
def test_preguntas_ajenas_no_llegan_al_modelo_en_modo_general(q):
    tr, visto = _mock('texto')
    rag.answer(q, _cfg(), transport=tr)
    assert not visto, q


def test_modo_razonado_usa_fragmentos_y_modelo():
    import httpx, json
    visto = {}
    def h(req):
        visto['m'] = json.loads(req.content)['messages']
        return httpx.Response(200, json={'choices': [{'message': {'content': 'Con lo que tenemos [1], parece que depende de tu pago.'}}]})
    cfg = {'configured': True, 'provider': 'nvidia', 'label': 'X', 'url': 'http://x', 'model': 'm', 'key': 'k'}
    texto, refs, modo = rag.answer('si la UMA sube mucho, ¿me conviene más el crédito en pesos de FOVISSSTE?', cfg, transport=httpx.MockTransport(h))
    assert 'Fragmentos:' in visto['m'][-1]['content'] or 'FRAGMENTOS:' in visto['m'][-1]['content']
    assert texto


def test_citas_numericas_se_vuelven_nombres():
    hits = [(5, {'section': '¿Qué es la UMA?', 'source': 'a.md', 'text': ''}), (4, {'section': 'Tasas y plazos', 'source': 'b.md', 'text': ''})]
    t = rag._citas_legibles('La UMA sube cada año [1]. La tasa es real [1, 2] y [9].', hits)
    assert '[' not in t and '(fuente: ¿Qué es la UMA?)' in t and 'Tasas y plazos' in t


def test_ollama_apaga_el_razonamiento():
    import httpx, json
    visto = {}
    def h(req):
        visto['p'] = json.loads(req.content)
        return httpx.Response(200, json={'choices': [{'message': {'content': 'ok'}}]})
    cfg = {'provider': 'ollama', 'label': 'Ollama (local)', 'url': 'http://localhost:11434/v1/chat/completions', 'model': 'm', 'key': '', 'configured': True}
    assert rag.call_llm([{'role': 'user', 'content': 'hola'}], cfg, httpx.MockTransport(h)) == 'ok'
    assert visto['p']['reasoning_effort'] == 'none'
