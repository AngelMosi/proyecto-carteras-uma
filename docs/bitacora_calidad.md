# Bitácora de calidad de datos

Registro cronológico de revisiones y hallazgos. La memoria técnica 2.0 del 5 de noviembre está en `docs/Bitacora_memoria_tecnica_v2_2026-11-05.pdf`; aquí se registra lo posterior.

## 10 de noviembre de 2026 · Revisión integral del diagnóstico

| # | Hallazgo | Evidencia | Acción | Estado |
|---|---|---|---|---|
| C01 | Las gráficas del notebook original contaban filas en lugar de créditos | En 2024, el grupo "12 o más mensualidades" ocupa 80 % de las filas con solo 1.68 % de los créditos | Notebook 02 pondera todo con `numero_creditos` | Corregido |
| C02 | Se concluía que la mora crece | Créditos con pendientes: 15.62 % (2015) → 8.80 % (2024) | Conclusión reescrita | Corregido |
| C03 | Conclusiones atribuidas a "clientes FOVISSSTE" | 88.75 % de los créditos de 2024 está en pesos; solo 3,988 de 221,139 tienen apoyo FOVISSSTE | Se renombra a sector asegurador | Corregido |
| C04 | Dirección de la brecha invertida (celdas 23 y 25 del original) | UMA +61 %, salario mínimo +331 % (2016-2026) | Texto eliminado; rige el notebook 01 | Corregido |
| C05 | Los totales anuales de 51, 52 y 53 no concilian en 2015, 2019 y 2022 | 2022: archivo 52 con 139,327 créditos frente a 259,051 en 51 y 53 | Documentado; perfiles de 2022 con reserva. Corrige lo dicho en la memoria 2.0 | Abierto: consultar fuente |
| C06 | La categoría `UMA` no existe antes de 2021 | Salarios Minimos baja de 23,749 a 6,198 y UMA aparece con 15,506 en 2021 | Se agrupan como "SM / UMA" | Corregido |
| C07 | Archivo territorial: dos nombres para la capital y cortes acumulados de 2026 | "Distrito Federal" y "Ciudad de Mexico"; enero-julio 2026 acumulan | Se unifican; solo cortes de diciembre | Corregido |
| C08 | Quiebre en créditos otorgados en CDMX desde 2023 | 2,765 (2022) → 556 (2023) al volver la etiqueta "Distrito Federal" | Documentado | Abierto: verificar con la fuente |
| C09 | Saldos de consumo CNBV sumados entre periodos | Suma de saldos vigentes de 2019 a 2026 | Se usa el último periodo con promedio ponderado | Corregido |
| C10 | Correlaciones sobre "matriz maestra anual" | Solo 10 observaciones (2015-2024) | Eliminada | Corregido |
| C11 | TFOVIS 14U: unidad no declarada en el PDF | Cobranza MXP / VSM = SM mensual hasta 2016 y UMA mensual desde 2017 | Supuesto documentado (notebook 03, sección 3) | Supuesto vigente |
| C12 | TFOVIS 14U: meses atípicos | abr-2023, feb-2024 y may-2025 con "otros orígenes no identificados"; may-2025 con intereses pagados de −10,656 | Marcados; análisis de sensibilidad (0.483 frente a 0.479) | Documentado |
| C13 | TFOVIS 14U: 2025 incompleto y diferencia de saldos | 6 meses de 2025; saldo_ini − pago − saldo_fin acumula −16,113 VSM (0.45 %) | Documentado como ajuste del reporte | Documentado |
| C14 | El CSV del TFOVIS coincide con el PDF | Cotejo del número de meses (137) y de los valores del primer y último mes; falta cotejo celda por celda | Cotejo completo por un integrante | Verificado parcialmente |
| C15 | Archivos sin uso ni registro en fuentes | `declaratorias_desastres.csv`, `desastreshistoricos_2000_a_2024.xlsx` | Excluidos del repositorio | Cerrado |
| C16 | Texto residual de asistente en el notebook original | "[cite: 6]", "tu Colab" | No se traslada a los notebooks nuevos | Corregido |

## 10 de noviembre de 2026 · Simulador, dataset sintético y modelos

| # | Hallazgo | Evidencia | Acción | Estado |
|---|---|---|---|---|
| M01 | "Convertir a pesos indexados a la inflación" equivale a seguir en UMA | Proyecciones idénticas, diferencia de 0 pesos (notebook 04, sección 3) | Las alternativas en pesos usan tasa nominal fija | Documentado |
| M02 | La primera versión del simulador daba costo distinto de cero a "seguir en UMA" | Descuento con capitalización anual frente a crédito con tasa mensual | Se descuenta con la misma convención del crédito; la referencia vale exactamente el saldo | Corregido |
| M03 | Salario mínimo 2007-2015 sin PDF de respaldo en el repositorio | Valores escritos en `src/sintetico.py` | Verificar contra CONASAMI y agregar los PDF | Abierto |
| M04 | El dataset sintético reproduce los agregados reales | Atraso de 3 o más: 3.05 % real, 3.01 % sintético; plazos y perfiles con diferencias menores a 1 punto | `sintetico_validacion.csv` | Verificado |
| M05 | Intensidad de la señal del generador | Con los primeros coeficientes el AUC máximo posible era 0.77 | Se ajustaron para un techo cercano a 0.85, rango habitual en riesgo hipotecario; es criterio de diseño y está declarado en el código | Documentado |
| M06 | Los modelos no usan variables latentes | Ingreso y carga actuales (`lat_`) excluidos | Lista de variables en `src/sintetico.py` | Verificado |
| M07 | Falsos positivos concentrados en créditos indexados y pensionados | Cerca de la mitad de los indexados queda señalada | El modelo se limita a ofrecer apoyo, con revisión humana | Documentado |

## 13 de noviembre de 2026 · Verificación de reproducibilidad, alcance FOVISSSTE y SNIIV

| # | Hallazgo | Evidencia | Acción | Estado |
|---|---|---|---|---|
| V01 | Los notebooks 01 a 06 corren completos en una instalación limpia | Ejecución de principio a fin sin errores (pandas 3.0, scikit-learn 1.9, xgboost 3.4); cartera sintética, validación y simulador idénticos byte a byte; métricas de los modelos idénticas | Ninguna | Verificado |
| V02 | El perfil de la cartera sintética no corresponde a FOVISSSTE | Viene de la CNSF: 72 % de los créditos de prueba en pesos; categorías "informal" e "independiente" que no existen entre trabajadores del Estado; `grupo_empleo` es la variable de mayor importancia SHAP (15.9 %) | Recalibrar con el cubo FOVISSSTE del SNIIV | Abierto |
| V03 | La cartera sintética no tiene sexo | El problema pide revisar sesgos contra mujeres | El SNIIV trae sexo; se agrega al recalibrar | Abierto |
| V04 | Importancia SHAP casi nula del indicador de brecha | 0.2 % al origen y 0 % acumulada | Prueba de aporte en el notebook 06, sección 7.3: base 0.693, base + brecha 0.705, base + año 0.706 (AUC en validación cruzada) | Resuelto |
| V05 | API del SNIIV: campos distintos a los solicitados | Se pide `genero` y regresa `sexo`; `rango_edad` regresa `grupo_edad`; sin la dimensión `anio` regresa año 0 (todo sumado) | `src/descarga_sniiv.py` siempre pide `anio` y documenta los nombres | Documentado |
| V06 | API del SNIIV: registros sin detalle en 2015 y 2016 | Filas con edad y valor de vivienda "No disponible" y monto 0 (consulta de CDMX del 13 de noviembre) | La descarga reporta el porcentaje de acciones "No disponible" y las filas con monto 0 por corte | Abierto: cuantificar al descargar |
| V07 | La descarga del SNIIV no se ha corrido contra el servidor real | El código se probó con un servidor simulado (formato observado en el navegador); falta confirmar que la API acepta un solo año como rango (`2020,2020`) | Correr `python -m src.descarga_sniiv --benchmark` y revisar `bitacora_descarga.json` | Abierto |
| V08 | Tiempos de la prueba de procesador medidos en una máquina de 2 núcleos | `hpc_cpu_benchmark.csv`: 18.6 s secuencial y 10.0 s con 2 procesos (aceleración 1.87) | Repetir en el equipo o infraestructura de la UCA para reportar más núcleos | Abierto |
| V09 | El resumen `base_contextual_credito_vivienda_2022_2025.xlsx` usa otra definición de mora | 18.3 % en 2022 frente a cerca de 4 % con 3 o más mensualidades | No se incorpora; rige la definición de 3 o más mensualidades | Cerrado |
| V10 | Archivos recibidos sin relación con el caso | Crédito al consumo por municipio (355 MB), desastres, `subsidios_2013`, `cnbv_2016` | No se incorporan | Cerrado |

## 17 de noviembre de 2026 · Microsimulación (versión 2 de la cartera)

| # | Hallazgo | Evidencia | Acción | Estado |
|---|---|---|---|---|
| M01 | La versión 1 de la cartera sorteaba el incumplimiento con coeficientes elegidos a mano | `src/sintetico.py`, `SUPUESTOS["coeficientes"]` | Se sustituye por `src/microsim.py`: la mora resulta de las reglas oficiales | Resuelto |
| M02 | TFOVIS 14U da tres parámetros directos | Aportaciones / descuento = 10.7 %; prepago 1.3 % anual; tasa implícita 5.4 % | Se usan como datos en la tabla de parámetros | Resuelto |
| M03 | La cohorte simulada amortiza menos que el fideicomiso al inicio | 4.4 % contra 5.4 % en 2014 | Probable diferencia de antigüedad (el fideicomiso tiene créditos anteriores a 2007). Se declara y el crecimiento real calibrado puede estar sobrestimado; sensibilidad con 0 % en el notebook 05 | Abierto |
| M04 | Con el sueldo atado a la UMA, la simulación daba 8 mil activos deteriorados contra 76 mil oficiales | Corrida del 17 de noviembre | Se incorporan los aumentos SHCP-FSTSE 2019-2026 y se calibra la dispersión del sueldo: 81 mil | Resuelto |
| M05 | Validación externa sin calibrar | Vigentes simulados: 798 mil; oficial: 800 a 850 mil | — | Verificado |
| M06 | Créditos con problemas por encima de la cifra oficial | 558 mil simulados contra cerca de 400 mil | Esperable: la simulación no aplica los programas de 2025-2026 y cuenta como problema cualquier saldo mayor al monto original | Documentado |
| M07 | Perfil del acreditado provisional | Sexo, edad y rango salarial sin datos | El código toma el SNIIV en automático cuando existe `data/raw/sniiv/fovissste_perfil.csv` | Cerrado el 22 de noviembre: el perfil ya viene del SNIIV, por año y sin entidad (ver W01) |
| M08 | Créditos anteriores a 2007 fuera de la población | No hay datos de otorgamiento por año antes de 2007 | Declarado en limitaciones | Abierto |
| M09 | Ruido de simulación en los costos de los programas | Cinco semillas: desviación de 0.1 a 0.3 puntos; por bloques (HPC) hasta 1 punto | Declarado en el notebook 07 y en `docs/hpc.md` | Documentado |
| M10 | La reestructura 2026 sube el pago de quien entra | Pago medio +36 %; 9 de cada 10 pagan más de 30 % del sueldo | Hallazgo que depende de la regla "obligación vigente o pago actual, el mayor"; confirmar en el DOF | Abierto |
| M11 | Archivos de la versión 1 retirados | `creditos_sinteticos.csv`, `supuestos.json`, `cartera_sintetica_con_riesgo.csv`, `sintetico_validacion.csv`, `modelo_valor_de_actualizar_ingreso.csv`, `modelo_aporte_brecha.csv`, `reestructura_cartera_indexada.csv`, `modelo_incumplimiento.joblib` | Se regeneran con `src/sintetico.py` y los notebooks archivados si hace falta | Cerrado |

## 22 de noviembre de 2026 · Ámbito de la Ciudad de México y consistencia de cifras

| # | Hallazgo | Evidencia | Acción | Estado |
|---|---|---|---|---|
| W01 | El perfil del SNIIV no se usa por entidad | `_perfil_sniiv()` agrupa por año, sexo, edad y rango salarial y suma las entidades (el archivo sí trae `cve_ent`); el Plan maestro y una nota del notebook decían "por entidad" | Texto corregido en notebook 05, docs y plan; usar la entidad queda como mejora | Documentado |
| W02 | Los 76 mil activos deteriorados figuraban como validación | `microsim.py` y el notebook los usan para calibrar la dispersión del sueldo (`uso: calibración`) | Se presentan como calibración; la comprobación independiente es el total de vigentes | Corregido |
| W03 | La Ciudad de México no se ajusta a un total nacional | `poblacion()` sortea una muestra nacional con factor de expansión único (17.6); `es_cdmx` solo marca el subconjunto (cerca de 6 % de los vigentes) | Se declara en la sección 4 del notebook 05 y en `decisiones.md` | Documentado |
| W04 | Texto del notebook 05 desactualizado frente a sus salidas | La sección 5 decía 38 % frente a 32 % para la ciudad y 3.3 % de mora anual; la salida guardada mostraba 44.0 % frente a 36.5 % y 4.0 % | Texto reescrito con rangos | Corregido |
| W05 | Las cifras cambian entre semillas y entornos | Revisión con numpy 2.5.3 y pandas 3.0.5, semilla 801: 802 mil vigentes, 42.7 % de deteriorados en la ciudad, 82.8 mil activos deteriorados; cinco semillas: ciudad de 41.4 a 43.8 %. Salida guardada: 799.7 mil, 44.0 % y 78.8 mil | Citar cifras redondeadas con su rango; fijar versiones en `requirements.txt` o repetir con varias semillas | Abierto |
| W06 | Parámetros del Plan maestro distintos de los del repositorio | Plan: baja del servicio de 0.4 % y error de 0.90 puntos; repositorio: 0.6 % y error de 0.97 a 1.12 | Rige el repositorio; plan actualizado | Corregido |
| W07 | Salidas guardadas de los notebooks 05 a 07 construidas con un perfil del SNIIV solo de la ciudad | Al comparar columnas generadas con la misma semilla, las del perfil diferían de lo que produce el código actual (perfil sumado sobre entidades) | Se regeneraron los notebooks 05 a 07, los datos procesados, los modelos y las figuras | Corregido |
| W08 | Cifras de hpc.md: 917 mil créditos y tabla de la descarga con servidor simulado | 917 mil es una cifra del PDF del problema, no de la cartera simulada (unos 800 mil vigentes); la descarga ya se midió con el servidor real | hpc.md actualizado | Corregido |
| W09 | Posible quiebre en los créditos de la ciudad en 2023 | Créditos otorgados de diciembre: 2,752 en 2022 y 552, 569 y 449 en 2023 a 2025 | Se agregó como limitación; falta confirmar con la fuente si es real o cambio de registro | Abierto |

## Pendientes heredados de la memoria 2.0

- **H07 Unidades monetarias** de los archivos 51 a 54: siguen sin verificar; no se usan importes.
- **H08 Catálogo de categorías**: homologación parcial (solo estado civil).
- **H09 Validación del panel HTML**: resuelto el 1 de diciembre. El dashboard (`dashboard/`) se regeneró desde `data/processed/` en un directorio aparte y sus datos son idénticos a los de `dashboard/index.html`; las cifras coinciden con el informe salvo tres indicadores que solo calcula el informe (ver `docs/decisiones.md`).
- **H06 Ilusión de pago**: resuelto con el notebook 03.
