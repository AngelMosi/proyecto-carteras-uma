# Plan de Proyecto

Actualizado el 17 de noviembre de 2026. Entrega: finales de noviembre de 2026.

## 1. Información general
- **Nombre**: Ciencia de datos para la gestión del riesgo en carteras hipotecarias indexadas a UMAs
- **Equipo**: Angel (líder e integración), Daniela (datos y diagnóstico), Diego (modelado y cómputo cognitivo), Daniel (dashboard, HPC y documentación técnica)

## 2. Objetivos
1. Diagnosticar con evidencia el comportamiento de carteras indexadas a UMA.
2. Desarrollar y comparar al menos dos modelos de incumplimiento, con escenarios de reestructura.
3. Proponer una reestructuración (principalmente conversión a pesos) con criterios de elegibilidad.
4. Comunicar los resultados con un dashboard interactivo.
5. Integrar las cinco UCAs y resolver sus incidentes críticos.

## 3. Alcance
- Caso: cartera hipotecaria de FOVISSSTE. Diagnóstico, modelos, programas y dashboard acotados a la Ciudad de México; la calibración y la validación usan cifras nacionales, y la ciudad se obtiene como segmento de la cartera simulada.
- Datos públicos agregados (SNIIV, CNSF, FOVISSSTE, INEGI, Banxico, CONASAMI) y el reporte TFOVIS 14U.
- Microsimulación por crédito con las reglas oficiales del crédito, calibrada con TFOVIS 14U y cifras oficiales, y declarada como tal.
- Simulación de conversión UMA → pesos sobre el TFOVIS 14U.
- Documento final de 80 a 100 cuartillas en APA 7.

## 4. Fuera de alcance
- Microdatos reales de acreditados.
- HPC de producción; se hace una prueba comparativa secuencial contra paralela.
- Modelos de lenguaje entrenados desde cero.

## 5. Estado al 17 de noviembre
| Entregable | Estado |
|---|---|
| Producto 1 · Diagnóstico | Notebooks 01 a 03 terminados; notebook 05 agrega los tres grupos y el mecanismo del deterioro; falta redactarlo |
| Producto 2 · Modelo y escenarios | Microsimulación calibrada (05) y modelos de alerta temprana (06) terminados y regenerados con el perfil del SNIIV (22 de noviembre); falta redactarlo |
| Producto 3 · Propuesta | Base de evidencia lista (07): cobertura, huecos y costo de los programas oficiales; falta definir la propuesta del equipo |
| Producto 4 · Dashboard y presentación | Dashboard terminado (Daniela, `dashboard/`, 1 de diciembre); falta la presentación |
| Incidente HPC | Dos pruebas programadas; la de procesador corre sobre la evaluación de programas; descarga real ya medida (hasta 16 hilos); falta repetir la de procesos con más núcleos (`docs/hpc.md`) |
| Incidente Cómputo Cognitivo (PLN y chatbot) | Asistente en `asistente/` con Nemotron 3.5 Bolt local (Ollama) y banco de 42 preguntas (`python -m asistente.evaluar`); falta redactarlo |
| Incidente Analítica (informe de crisis) | Hecho el 1 de diciembre: `notebooks/08_informe_crisis_modelo.ipynb` (degradación, grupos, monitoreo, corrección, decisión A/B/C, viabilidad, informe ejecutivo); falta redactarlo |
| Incidentes Ciberseguridad y Gestión | Sin iniciar |

## 6. Calendario
| Fechas | Entregables | Responsables |
|---|---|---|
| 13 al 17 de noviembre | Microsimulación con reglas oficiales, modelos de alerta temprana y evaluación de programas (hecho) | Equipo |
| 18 al 19 de noviembre (hecho el 22) | Descarga del SNIIV y nueva corrida de los notebooks 05 a 07; visto bueno del profesorado; reglas de 2026 en el DOF | Daniel, Angel, Daniela |
| 17 al 22 de noviembre | Chatbot con recuperación sobre corpus cerrado; informe de crisis (degradación del modelo con datos faltantes, atípicos y desactualizados); estrategia de ciberseguridad; replaneación con 25 % menos presupuesto; informe de HPC | Diego, Daniela, Daniel, Angel |
| 23 al 28 de noviembre | Propuesta de intervención; dashboard; documento integrado; presentación | Todos |
| 29 y 30 de noviembre | Revisión final, ortografía, APA 7, ensayo de la presentación | Todos |

## 7. Gestión de cambios
Cualquier cambio de alcance se propone por escrito en `docs/decisiones.md` y lo aprueba Angel.
