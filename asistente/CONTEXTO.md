# Contexto del asistente (para retomar el trabajo)

Asistente web + chat para personas con crédito FOVISSSTE indexado a UMA (CDMX) o que van a solicitar uno. Es el
componente de Cómputo Cognitivo (PLN) del proyecto. Lo empezaron Angel y Daniel fuera del repositorio; se integró en
`asistente/` el 30 de noviembre de 2026. Instrucciones de uso: `asistente/LEEME.md`. Decisiones: `docs/decisiones.md`.

## Decisiones vigentes
- Solo para usuarios de crédito: no muestra modelos ni metodología (eso va en el informe).
- Escenarios con la historia real de la UMA 2017-2026, no con una inflación escrita por el usuario.
- Cifras, reglas y fechas solo del corpus (`data/chatbot/corpus/*.md`); conceptos básicos en «modo general» etiquetado;
  cálculos exactos en código, sin modelo.
- Modelo: Nemotron 3.5 Bolt E4B q4_k_xl, local con Ollama. NVIDIA en la nube solo para comparar.
- Tasas y reglas importadas de `src/programas.py` y `src/microsim.py`.

## Qué hace cada archivo
- `app.py`: servidor FastAPI (`/api/tengo`, `/api/solicitar`, `/api/amortizacion`, `/api/preguntar`, `/api/estado`).
- `calculos.py`: diagnóstico, elegibilidad a la reestructura 2026, UMA frente a pesos en tres escenarios.
- `amortizacion.py`: tabla mes a mes de un crédito que ya corre, desde 2007 (salario mínimo hasta 2015, UMA desde 2016).
- `chat/rag.py`: filtros, búsqueda BM25, modos y llamada al modelo con respaldo.
- `chat/calculo_texto.py`: extracción de datos del texto (PLN) y cálculos: liquidación, monto, costo total, tabla.
- `evaluar.py` + `evaluacion/banco_preguntas.csv`: evaluación con métricas.
- `static/`: página (HTML, JS, CSS), voz, gráficas SVG, tabla.

## Pendientes
- Correr `python -m asistente.evaluar` con Ollama (q4 y q3) y guardar los resultados como evidencia.
- Prueba de concurrencia (`--hilos 1,4` con `OLLAMA_NUM_PARALLEL=4`) para Cómputo de Alto Rendimiento.
- Propuestas para Cómputo Cognitivo, por decidir con Diego: clasificador de intención entrenado (TF-IDF + regresión
  logística, con precisión y recall) y estimación de riesgo con el modelo del notebook 06 explicada con SHAP.
- Revisar licencia y procedencia del modelo (empaquetado de TurinTech).
- Verificar en fuentes oficiales los datos marcados en `LEEME.md`.
