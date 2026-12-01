"""El evaluador del asistente: revisa rutas, contenido y cifras sin fuente."""
from pathlib import Path

from asistente import evaluar as E


def test_revisar_contenido_alternativas_y_prohibidos():
    ok, fallas = E.revisar_contenido('La tasa es fija de 9 % y el trámite es gratuito.', 'fija/fijo;gratuito', 'pesos siempre es mejor')
    assert ok and not fallas
    ok, fallas = E.revisar_contenido('Pesos siempre es mejor.', 'gratuito', 'pesos siempre es mejor')
    assert not ok and len(fallas) == 2


def test_cifras_sin_fuente_detecta_numeros_inventados():
    fuentes = 'El pago inicial es de 17 mil, 24 mil o 113 mil pesos. La UMA vale 3,566.22 al mes.'
    assert E.cifras_sin_fuente('Pagas 17 mil y la UMA vale 3,566.22 [1].', fuentes, '¿cuánto?') == []
    assert E.cifras_sin_fuente('Pagas 45 mil.', fuentes, '¿cuánto?') == ['45']


def test_ruta_de_modo():
    assert E.ruta_de('Cálculo con el motor del proyecto · no se consultó el modelo', 'x') == 'calculo'
    assert E.ruta_de('Ollama (local) · m', 'No tengo esa información en las fuentes del proyecto.') == 'rechazo'
    assert E.ruta_de('Ollama (local) · m', 'La UMA es...') == 'corpus'


def test_banco_completo_sin_modelo(tmp_path, monkeypatch):
    monkeypatch.setattr(E, 'SALIDA', tmp_path)
    assert E.main(['--sin-modelo']) == 0
    md = next(tmp_path.glob('*.md')).read_text(encoding='utf-8')
    assert '| ruta_correcta_pct | 100.0 |' in md and 'Para revisar' not in md


def test_nombre_del_archivo_conserva_el_modelo_completo(tmp_path, monkeypatch):
    monkeypatch.setattr(E, 'SALIDA', tmp_path)
    filas = [E.evaluar_pregunta({'id': '1', 'categoria': 'charla', 'pregunta': 'Hola', 'ruta_esperada': 'charla',
                                 'debe_contener': 'hola', 'no_debe_contener': ''}, {'configured': True})]
    cfg = {'model': 'turintech/nemotron-3.5-bolt-e4b-artemis:q4_k_xl', 'label': 'Ollama (local)'}
    ruta = E.guardar(filas, E.resumir(filas, 1.0), cfg, 1, None, [], False)
    assert ruta.name.endswith('nemotron-3.5-bolt-e4b-artemis-q4-k-xl_1h.md') and Path(str(ruta)[:-3] + '.csv').exists()
