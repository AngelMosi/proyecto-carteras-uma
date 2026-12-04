# Plan de Proyecto

Actualizado el 1 de diciembre de 2026. Entrega: 1 de enero de 2027.

## 1. Información general
- **Nombre**: Ciencia de datos para la gestión del riesgo en carteras hipotecarias indexadas a UMAs
- **Equipo** (rol asignado según el reporte, sección 7.4): Angel (líder e integración), Daniela (datos y diagnóstico), Diego (modelado y cómputo cognitivo), Daniel (dashboard, alto rendimiento y documentación técnica). Todos colaboraron en todos los paquetes; contribución principal: Angel y Daniel, asistente; Daniela, dashboard; Diego, redacción del reporte final; Daniel, alto rendimiento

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

## 5. Estado al 1 de diciembre
| Entregable | Estado |
|---|---|
| Producto 1 · Diagnóstico | Terminado: notebooks 01 a 03 y 05; capítulo 3 del informe |
| Producto 2 · Modelo y escenarios | Terminado: notebooks 04 a 06; capítulo 4 del informe |
| Producto 3 · Propuesta | Terminado: notebook 07; capítulo 5 del informe |
| Producto 4 · Dashboard | Terminado (Daniela, `dashboard/`) y verificado contra el informe; capítulo 8. La presentación ejecutiva (`presentacion/`) se expone en el coloquio y no va en el informe |
| Incidente Analítica (informe de crisis) | Terminado: notebook 08; sección 6.5 del informe |
| Incidente Cómputo Cognitivo (PLN y asistente) | Terminado: `asistente/`, banco de 42 preguntas evaluado con el modelo real; sección 6.2 |
| Incidente Alto Rendimiento | Tres pruebas medidas (descarga, procesos y asistente con GPU); sección 6.4 y `docs/hpc.md`. La de procesos se repitió en la laptop (12 núcleos): 6.8 veces más rápido con 8 procesos |
| Incidente Ciberseguridad | Estrategia redactada (sección 6.3 del informe) |
| Incidente Gestión de Proyectos | Plan de recuperación redactado (capítulo 7 del informe) |
| Informe final | `reports/Reporte_Baticuenta.pdf` (entrega) |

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
