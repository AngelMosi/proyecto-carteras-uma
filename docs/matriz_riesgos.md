# Matriz de riesgos del proyecto

Escala 1 (bajo) a 3 (alto). Prioridad = probabilidad × impacto. Actualizada el 10 de noviembre de 2026.

| # | Riesgo | Prob. | Impacto | Prioridad | Respuesta | Responsable |
|---|---|---|---|---|---|---|
| R1 | No hay datos por acreditado para el modelo predictivo | 3 | 3 | 9 | Dataset sintético calibrado con 51-54 y declarado como limitación; conclusiones apoyadas en el TFOVIS real | Diego |
| R2 | Faltan tres semanas para la entrega y los Productos 2, 3 y 4 no han iniciado | 3 | 3 | 9 | Calendario semanal con entregables cerrados; documento escrito en paralelo | Angel |
| R3 | El modelo sobre datos sintéticos se percibe como circular | 2 | 3 | 6 | Explicar la calibración, reportar sensibilidad a los supuestos, no presentarlo como predicción real | Diego |
| R4 | Sin datos de CDMX en mora | 3 | 2 | 6 | Calibrar y validar con cifras nacionales; presentar CDMX como segmento de la cartera simulada con la limitación declarada; pedir por transparencia beneficiarios por entidad para una comprobación local | Daniela |
| R5 | Conclusiones anteriores erróneas quedan en el documento o el dashboard | 2 | 3 | 6 | Solo se citan los notebooks 01-03; revisión cruzada antes de entregar | Angel |
| R6 | El panel HTML existente no coincide con las cifras corregidas | 2 | 2 | 4 | Rehacer el dashboard sobre `data/processed/` | Daniela |
| R7 | Un TFOVIS no representa a toda la cartera | 3 | 2 | 6 | Declararlo; si hay tiempo, agregar otras emisiones | Daniela |
| R8 | Integrante sin disponibilidad en la última semana | 2 | 2 | 4 | Todo en GitHub; ninguna tarea con un solo conocedor | Angel |
| R9 | Las tres referencias de la rúbrica no se localizan | 2 | 1 | 2 | Preguntar al profesor esta semana | Angel |

## Estado al 1 de diciembre de 2026

| # | Estado | Nota |
|---|---|---|
| R1, R3, R4, R7 | Mitigados y declarados | Limitaciones explicadas en el informe (capítulos 3, 4 y 9) |
| R2, R8 | Cerrados | Los cuatro productos y los cinco incidentes están en el informe final |
| R5 | Cerrado | Cifras del informe tomadas de los notebooks y de `data/processed/` |
| R6 | Cerrado | El dashboard se genera desde `data/processed/` y se cotejó con el informe (`docs/decisiones.md`, 1 de diciembre) |
| R9 | Cerrado | Se citan Chandola et al. (2009) y Brown et al. (2020); Allen et al. (1998) no se localizó y se omite |
