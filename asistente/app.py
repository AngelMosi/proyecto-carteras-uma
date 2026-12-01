"""Servidor de la herramienta para acreditados FOVISSSTE (PP 801).

Uso (desde la raíz del repositorio):  uvicorn asistente.app:app --port 8001
Sirve la página (asistente/static) y una API pequeña: calculadora «Mi crédito» y asistente.
"""
import time
from collections import defaultdict, deque
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from . import calculos as C
from .chat import rag

AQUI = Path(__file__).resolve().parent
app = FastAPI(title='PP 801 · Mi crédito FOVISSSTE', docs_url=None, redoc_url=None, openapi_url=None)


class EstaticosSinCache(StaticFiles):
    """Archivos de la página siempre frescos: evita que el navegador use una versión vieja del JavaScript."""

    async def get_response(self, path, scope):
        r = await super().get_response(path, scope)
        r.headers['Cache-Control'] = 'no-store'
        return r


app.mount('/static', EstaticosSinCache(directory=AQUI / 'static'), name='static')

LIMITE_POR_HORA, LIMITE_POR_DIA = 30, 300
_visitas: dict[str, deque] = defaultdict(deque)
_dia: deque = deque()


class Base(BaseModel):
    model_config = ConfigDict(extra='forbid')


class Supuestos(Base):
    tasa_pesos: float = Field(9.0, ge=5, le=15, description='% anual fijo en pesos')
    crec_sueldo: float = Field(6.4, ge=0, le=15, description='% anual de aumento del sueldo')


class Tengo(Supuestos):
    saldo: float = Field(..., ge=10_000, le=20_000_000)
    monto_original: float = Field(..., ge=10_000, le=20_000_000)
    tasa_real: float = Field(..., ge=0, le=10, description='% anual real del crédito en UMA')
    meses_restantes: int = Field(..., ge=12, le=360)
    obligacion: float = Field(..., ge=500, le=500_000)
    adeudo: float = Field(0, ge=0, le=20_000_000)
    sueldo: float = Field(..., ge=1_000, le=500_000, description='sueldo básico o pensión')
    situacion: Literal['activo', 'pensionado', 'fuera']
    pensionado_desde: int | None = Field(None, ge=2007, le=2026, description='solo para la tabla de amortización')
    antiguedad_anios: float = Field(..., ge=0, le=30)
    pago_por_nomina_ultimo_anio: bool


class Amort(BaseModel):
    model_config = ConfigDict(extra='forbid')
    sueldo: float | None = Field(None, ge=3_000, le=500_000, description='sueldo básico de hoy')
    sueldo_inicial: float | None = Field(None, ge=1_000, le=500_000, description='sueldo básico cuando empezó el crédito')
    pensionado_desde: int | None = Field(None, ge=2007, le=2026)
    pension_hoy: float | None = Field(None, ge=1_000, le=500_000)
    anio_inicio: int = Field(..., ge=2007, le=2026)
    plazo_anios: int = Field(30, ge=5, le=30)
    tasa_real: float = Field(4, ge=0, le=10, description='% anual real')
    monto: float | None = Field(None, ge=50_000, le=20_000_000)
    sueldo_es_inicial: bool = False
    escenario: Literal['bajo', 'medio', 'alto'] = 'medio'


class Solicitar(Supuestos):
    sueldo: float = Field(..., ge=3_000, le=500_000)
    plazo_anios: int = Field(..., ge=5, le=30)
    tasa_real: float = Field(4.0, ge=1, le=8)


class Turno(Base):
    rol: Literal['user', 'bot']
    texto: str = Field(..., max_length=1500)


class Pregunta(Base):
    texto: str = Field(..., min_length=1, max_length=1000)
    caso: dict | None = None
    historial: list[Turno] = Field(default_factory=list, max_length=8)


def _calcular_tengo(b: Tengo) -> dict:
    return C.tengo_credito(b.saldo, b.monto_original, b.tasa_real / 100, b.meses_restantes, b.obligacion, b.adeudo,
                           b.sueldo, b.situacion, b.antiguedad_anios, b.pago_por_nomina_ultimo_anio,
                           b.crec_sueldo / 100, b.tasa_pesos / 100)


def _calcular_solicitar(b: Solicitar) -> dict:
    return C.solicitar(b.sueldo, b.plazo_anios, b.tasa_real / 100, b.tasa_pesos / 100, b.crec_sueldo / 100)


def _guardia(request: Request):
    # Cabecera propia: evita que otra página abierta en el navegador use el servidor desde otro origen.
    if request.headers.get('x-pp801') != '1':
        raise HTTPException(403, 'Solicitud no permitida.')


def _limitar(request: Request):
    ahora = time.time()
    quien = request.client.host if request.client else 'local'
    v = _visitas[quien]
    while v and ahora - v[0] > 3600:
        v.popleft()
    while _dia and ahora - _dia[0] > 86400:
        _dia.popleft()
    if len(v) >= LIMITE_POR_HORA or len(_dia) >= LIMITE_POR_DIA:
        raise HTTPException(429, 'Se alcanzó el límite de preguntas por ahora. Inténtalo más tarde.')
    v.append(ahora)
    _dia.append(ahora)


@app.get('/')
def inicio():
    return FileResponse(AQUI / 'static' / 'index.html', headers={'Cache-Control': 'no-store'})


@app.get('/api/referencias')
def referencias():
    esc = C.escenarios_uma()
    hist = C.historia_uma()
    return {
        'escenarios': esc, 'crec_sueldo_observado': C.crecimiento_sueldo_publico(),
        'tasa_pesos_reestructura': C.TASA_PESOS_REESTRUCTURA, 'tope_uma': C.TOPE_UMA, 'tope_pesos': C.TOPE_PESOS,
        'uma_mensual_2026': C.UMA_MENSUAL_2026, 'grupos': C.GRUPOS_REESTRUCTURA,
        'historia': [{'anio': int(r.anio), 'crecimiento': None if r.crecimiento_uma_pct != r.crecimiento_uma_pct else float(r.crecimiento_uma_pct)}
                     for r in hist.itertuples()],
    }


@app.post('/api/tengo')
def api_tengo(b: Tengo, request: Request):
    _guardia(request)
    r = _calcular_tengo(b)
    r['explicacion'] = C.explicacion(r)
    return JSONResponse(r)


@app.post('/api/amortizacion')
def api_amortizacion(b: Amort, request: Request):
    _guardia(request)
    from . import amortizacion as A
    if not (b.sueldo or b.sueldo_inicial or b.monto or (b.pension_hoy and b.pensionado_desde)):
        raise HTTPException(422, 'Escribe al menos cuánto te prestaron, tu sueldo de cuando empezó el crédito o tu sueldo (o pensión) de hoy.')
    r = A.simular(b.sueldo, b.anio_inicio, b.plazo_anios, b.tasa_real / 100, b.monto, b.sueldo_es_inicial, b.escenario,
                  sueldo_inicial=b.sueldo_inicial, pensionado_desde=b.pensionado_desde, pension_hoy=b.pension_hoy)
    r['explicacion'] = A.explicar(r)
    r['filas'] = [{k: (round(v, 2) if isinstance(v, float) else v) for k, v in f.items()} for f in r['filas']]
    return JSONResponse(r)


@app.post('/api/solicitar')
def api_solicitar(b: Solicitar, request: Request):
    _guardia(request)
    r = _calcular_solicitar(b)
    r['explicacion'] = C.explicacion(r)
    return JSONResponse(r)


@app.get('/api/estado')
def estado():
    cfg = rag.configuration()
    fb = rag.fallback_configuration()
    return {'proveedor': cfg['label'], 'modelo': cfg['model'], 'clave': 'configurada' if cfg['configured'] else 'FALTA',
            'local': cfg['provider'] == 'ollama', 'respaldo': fb['label'] if fb else None, 'fragmentos': rag.get_index().n}


def _contexto_caso(caso: dict | None) -> str | None:
    """Reconstruye el caso en el servidor (con los mismos límites de validación) y lo resume sin datos personales."""
    if not caso:
        return None
    try:
        if caso.get('entrada') == 'tengo':
            return C.resumen_para_chat(_calcular_tengo(Tengo(**caso['datos'])))
        if caso.get('entrada') == 'solicitar':
            return C.resumen_para_chat(_calcular_solicitar(Solicitar(**caso['datos'])))
    except Exception:
        return None
    return None


@app.post('/api/preguntar')
def api_preguntar(p: Pregunta, request: Request):
    _guardia(request)
    _limitar(request)
    cfg = rag.configuration()
    if not cfg['configured']:
        raise HTTPException(503, f"Falta la clave de {cfg['label']}. Pégala en asistente/.env y reinicia el servidor (ver asistente/LEEME.md).")
    try:
        texto, refs, modo = rag.answer(p.texto, cfg, caso=_contexto_caso(p.caso), historial=[t.model_dump() for t in p.historial])
    except rag.ChatError as e:
        raise HTTPException(e.status, e.message) from None
    return {'respuesta': texto, 'fuentes': refs, 'modo': modo}
