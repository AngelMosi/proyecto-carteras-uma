# Contexto del proyecto (leer antes de trabajar)

Proyecto escolar: **Problema Prototípico, 8° semestre 2026-2**, Licenciatura en Ciencia de Datos para Negocios,
Universidad Nacional "Rosario Castellanos" (UNRC). Documento original: `docs/problema_prototipico_2026-2.pdf`.

Título: **"Ciencia de datos para la gestión del riesgo en carteras hipotecarias indexadas a UMAs"**.
El equipo eligió el caso **FOVISSSTE / Ciudad de México**.

## El problema
- Los créditos de vivienda de interés social (INVI, Infonavit, FOVISSSTE) están indexados a la UMA: el saldo y la
  mensualidad en pesos suben cada año. Muchas familias de bajos ingresos y jubiladas pagan por décadas y el saldo
  no baja ("espiral de deuda").
- Desde 2016 el salario mínimo crece más que la UMA (2026: SM diario $315.04 = 2.69 × UMA diaria $117.31;
  UMA mensual $3,566.22). Pero pensionados e informales no reciben esa recuperación, y las deudas originadas
  cuando SM ≈ UMA siguen siendo impagables.
- Cifras del documento: más de **917,000** casos de cobros excesivos; cartera vencida de Infonavit mayor a
  **410 mil millones de pesos**.
- Programas de excepción existentes (subsidio hasta 2.6 UMA, apoyo a jubilados, condonación parcial) tienen
  vacíos y pueden discriminar indirectamente a quien no pertenece a esos sectores.

## Objetivo: sistema predictivo de riesgo crediticio que permita
1. **Diagnosticar** la cartera vencida en UMA en la CDMX: magnitud, grupos vulnerables, factores de riesgo.
2. **Modelar y simular** la probabilidad de incumplimiento (al menos dos modelos; métricas: precisión, recall, AUC-ROC).
3. **Proponer una intervención ética y viable** (conversión a pesos, extensión de plazo, condonación parcial)
   con criterios de elegibilidad claros e impacto económico y social.
4. **Comunicar** con un dashboard interactivo para tomadores de decisiones.

## Entregables
- **Producto 1. Diagnóstico:** contexto, fuentes, calidad de datos, EDA, indicadores, **indicador de brecha SM-UMA**
  por periodo (¿los créditos originados con alta brecha incumplen menos?), comportamiento de la cartera,
  grupos de riesgo, limitaciones.
- **Producto 2. Modelo y escenarios:** preparación, selección de variables (incluye **brecha acumulada SM-UMA al
  origen**), modelos, evaluación, interpretación, escenarios, simulación de reestructuras.
- **Producto 3. Propuesta de intervención:** conversión de UMA a pesos con el valor de la UMA al convertir,
  evaluada en escenarios de inflación y crecimiento; población objetivo; elegibilidad; relación con programas
  vigentes (ampliar, modificar o complementar); impacto económico y social; riesgos; ética; aspectos legales;
  seguridad y privacidad; viabilidad; indicadores de seguimiento. Debe incluir aportes de cada UCA:
  Analítica (decisiones con evidencia), Gestión de Proyectos (plan), Ciberseguridad (protección de datos),
  Cómputo Cognitivo (automatización inteligente), Alto Rendimiento (cómo escalar).
- **Producto 4. Dashboard + presentación ejecutiva (coloquio).** Debe responder: ¿cuál es el problema?,
  ¿dónde se concentra?, ¿qué factores se relacionan?, ¿qué escenarios se analizaron?, ¿qué se recomienda?,
  ¿cuál sería su impacto?
- **Repositorio** como evidencia transversal: código, notebooks, datos procesados, documentación, versiones, metodología.
- **Documento final de 80 a 100 cuartillas**, citas en **APA 7**.

## Rúbrica (100 puntos)
| Criterio | Peso |
|---|---|
| Planteamiento del problema y alcance (incluir 917 mil casos y 410 mil mdp, con fuentes) | 15 |
| Metodología (fuentes, preparación, EDA, selección y comparación de modelos, evaluación, criterios de decisión) | 20 |
| Datos y trazabilidad (fuentes, supuestos, calidad, **diccionario de datos**, limitaciones, **bitácoras**) | 15 |
| Resultados y análisis (comparación de escenarios y reestructuras, métricas) | 20 |
| Discusión, limitaciones y recomendaciones (sesgos, incertidumbre, mejoras) | 10 |
| Integración interdisciplinaria de las 5 UCAs | 10 |
| Redacción, ortografía y estilo académico | 5 |
| Citación APA 7 | 5 |

## Incidentes críticos por UCA (cada uno con su entregable)
- **Analítica de Negocios:** el modelo en operación (500+ reestructuras) da resultados inconsistentes: 30 % de
  faltantes en ingreso y antigüedad, atípicos (ingreso $0, montos negativos), datos con 6 meses de atraso,
  presión mediática. Entregable: **Informe de Crisis Integral** (diagnóstico técnico con matriz de confusión,
  AUC-ROC, sensibilidad, imputación y atípicos; decisión ética: opción A continuar o B suspender; plan de
  viabilidad; informe ejecutivo / dashboard simplificado: qué pasó, qué se hace, impacto, costo y quién paga).
- **Cómputo Cognitivo:** componente inteligente que **use PLN** con una función concreta (extracción,
  clasificación de textos o identificación de factores de riesgo); resultados interpretables (SHAP,
  Lundberg & Lee 2017); sesgos, privacidad, explicabilidad; la predicción apoya, no decide (NIST AI RMF).
- **Cómputo de Alto Rendimiento:** acelerar el componente cognitivo (paralelización, GPU, Spark, etc.),
  comparar secuencial contra paralelo con métricas, informe técnico de arquitectura, pruebas y reflexión.
- **Ciberseguridad:** estrategia para usar y compartir datos sin exponer a los acreditados (LFPDPPP,
  ISO 27001:2022, NIST CSF 2.0: Govern, Identify, Protect, Detect, Respond, Recover): riesgos, activos,
  controles de acceso, CIA, logs, respuesta a incidentes, manejo seguro, continuidad.
- **Planeación y Gestión de Proyectos:** recorte de 25 % del presupuesto, nueva regulación y pérdida de
  personal clave en un proyecto de 4 meses: plan de recuperación (diagnóstico, riesgos, cronograma, presupuesto,
  comunicación, informe ejecutivo; mantener, reducir o replantear el alcance). Referencia: PMBOK 7.

## Dilemas que el trabajo debe atender
Rapidez contra justicia con datos de mala calidad; comunicar la incertidumbre; transparencia de algoritmos que
afectan la vivienda; viabilidad financiera contra justicia social; protección de datos personales (CURP,
ingresos); hasta dónde intervenir contratos sin riesgo moral; resistencia institucional; adopción real en la CDMX.
Problemas previstos: calidad de datos, **sesgos contra mujeres, adultos mayores e indígenas**, resistencia
institucional, conflictos legales, presión mediática, escalabilidad (917 mil casos), LFPDPPP.

## Cómo trabajar en este repositorio
- El **dashboard** (`dashboard/`, Producto 4) lo desarrolla otra integrante del equipo por separado: no crearlo
  ni modificarlo salvo que se pida. Sí cuidar que los datos de `data/processed/` que consume sigan estables.
- El **asistente** (chatbot, componente de Cómputo Cognitivo) vive en `asistente/`; ver `asistente/LEEME.md`. Modelo:
  Nemotron 3.5 Bolt q4_k_xl local con Ollama. Toma tasas y reglas de `src/`; no copiarlas. Evaluación: `python -m asistente.evaluar`.
- Escribir en español. Cada parámetro de `src/microsim.py` declara tipo y fuente; mantener esa disciplina.
- Las decisiones van en `docs/decisiones.md`; la calidad de datos en `docs/bitacora_calidad.md`.
- Los notebooks 05 a 07 se regeneran desde `scripts/construir_notebook_0X.py`: editar el script, no el notebook.
- Pruebas: `python -m pytest -q`.
