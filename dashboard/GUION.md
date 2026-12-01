# Guion de exposición | La Baticuenta

Audiencia: directivos y funcionarios responsables de evaluar intervenciones hipotecarias. Caso de estudio FOVISSSTE. Duración sugerida: 3–5 minutos. No hace falta explicar código durante la demostración.

## Resumen ejecutivo — ¿Qué pasó?

«Nuestro problema es la dificultad de amortización y el riesgo de incumplimiento de créditos indexados a UMA. Aunque un acreditado realice pagos, la actualización de la unidad puede contrarrestar la amortización del capital en pesos. El tablero reúne evidencia histórica y estimaciones de nuestra microsimulación para decidir a quién atender, cómo hacerlo y qué costo asumiría la institución.»

Demostración: señalar la relación entre capital pagado y revaluación; seleccionar pensionados o activos para cambiar indicadores de cartera; seleccionar un programa para comparar impacto y costo. La evidencia histórica TFOVIS es independiente del filtro sintético de perfil. No implica que esa cartera histórica tenga los mismos porcentajes por perfil.

Decisión: determinar la necesidad y prioridad de intervención.

## Contexto económico — ¿Por qué puede ocurrir?

«La UMA sigue la inflación, mientras los ingresos no necesariamente se actualizan igual. El salario mínimo y el sueldo de trabajadores públicos tampoco son lo mismo. La brecha relevante para estos acreditados es la diferencia entre el incremento de su obligación y el incremento de su ingreso.»

Demostración: seleccionar un año, por ejemplo 2022, en la línea o barra. Mostrar cómo se sincronizan los indicadores y la brecha. Un promedio salarial no representa cada ingreso individual.

Decisión: vigilar periodos y perfiles con menor crecimiento de ingresos que de su obligación.

## Diagnóstico hipotecario — ¿Tenemos evidencia?

«En TFOVIS 14U observamos cómo la revaluación contrarresta parte de los pagos a capital. En el sector asegurador de la CNSF analizamos plazos, atrasos y las causas registradas de siniestros. Estas son carteras distintas: la CNSF no permite atribuir los atrasos específicamente a la UMA.»

Demostración: seleccionar un año TFOVIS y observar saldos, abonos y revaluación; cambiar a la pestaña CNSF y seleccionar un año para actualizar cobranza, composición, causas y plazo promedio.

Decisión: justificar medidas de amortización y seguimiento sin confundir fuentes ni asumir causalidad.

## Cartera microsimulada — ¿Dónde está la vulnerabilidad?

«No disponemos de historiales individuales reales. Construimos 60,000 créditos sintéticos usando estadísticas, reglas y supuestos calibrados. Los distinguimos entre sanos, en ilusión de pago y deteriorados. En nuestra simulación, pensionados y personas fuera del servicio presentan más deterioro, mientras los activos también requieren prevención por ilusión de pago.»

Demostración: seleccionar un segmento haciendo clic en una barra, seleccionar un estado, cambiar el desglose a territorio o cohorte de origen. Mostrar porcentajes y tamaños; no priorizar solo por porcentaje. Consultar sensibilidad y recordar que son estimaciones sin programas previos.

Decisión: priorizar segmentos por gravedad y número de acreditados.

## Alerta temprana — ¿Podemos actuar antes?

«Entrenamos regresión logística, random forest, XGBoost y una red neuronal, además de una regla mecánica de referencia. Con información de octubre de 2025 buscamos identificar créditos que alcanzarán seis mensualidades vencidas al corte de octubre de 2026. La corrida original seleccionó XGBoost. El historial de pagos y la relación pago/obligación fueron los factores más importantes; la brecha salarial aportó poco al modelo por sí sola.»

Demostración: seleccionar modelos y métricas; señalar SHAP de XGBoost y el aporte del historial de pago. Abrir perfiles y equidad para comparar recall y falsos positivos. Las métricas pertenecen a datos sintéticos, no a personas reales; comprobar el modelo elegido si se regeneraron los datos.

Decisión: definir señales de alerta para ofrecer apoyo, no para negar derechos ni etiquetar personas.

## Reestructuración e impacto — ¿Qué estamos haciendo y qué cuesta?

«Evaluamos los programas oficiales descritos en el proyecto y dos propuestas ilustrativas. Existe un hueco entre los activos que presentan ilusión de pago y todavía no cumplen los requisitos. Proponemos evaluar la conversión preventiva a pesos para determinados activos y la continuidad del apoyo a pensionados. Analizamos cuánto se reduciría el deterioro, qué sucede con la mensualidad y el saldo al vencimiento, y cuánto dejaría de cobrar la institución en valor presente.»

Demostración: cambiar la inflación para comparar el costo; consultar cobertura y brechas; mostrar el escenario financiero teórico; abrir el explorador costo-beneficio, ajustar el límite y seleccionar un programa. El límite es ilustrativo, los grupos elegibles son distintos y los demás efectos se muestran para el escenario base del 4%. La propuesta preventiva puede reducir el deterioro pero dejar más créditos con saldo residual; no es una solución gratuita ni un programa oficial.

Decisión: seleccionar alternativas para una evaluación formal considerando beneficiarios, costo, capacidad de pago, saldo residual y elegibilidad. El modelo estima la pérdida de cobranza de FOVISSSTE; quién financia esa diferencia debe definirse mediante decisiones normativas y presupuestarias.

## Cierre

«Este dashboard convierte el informe en una herramienta de decisión: muestra qué pasó, dónde está el problema, qué se está haciendo y qué impacto podría tener cada intervención. La estrategia es pasar de una atención reactiva a una preventiva, equilibrando el bienestar de los acreditados con la sostenibilidad institucional. Los resultados simulados requieren validación con datos reales antes de implementar una política.»

Antes de exponer, confirma que los números corresponden al HTML actualizado. No memorices cifras de un boceto; léelas desde las tarjetas. Usa el botón Restablecer al terminar una demostración y Exportar CSV si te piden la evidencia de una vista.
