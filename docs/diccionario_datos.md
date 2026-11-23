# Diccionario de datos

Actualizado: 10 de noviembre de 2026. Complementa la memoria técnica 2.0 (`docs/Bitacora_memoria_tecnica_v2_2026-11-05.pdf`).

## Regla general de los archivos 51 a 54

Fuente: *Información estadística de crédito a la vivienda (sector asegurador)*, CNSF, datos.gob.mx. Periodo 2015-2024.
Cada fila es un **grupo estadístico**. La cantidad de créditos es `numero_creditos`; nunca se cuentan filas como créditos.
Los cuatro archivos no comparten una llave individual: no se pueden cruzar a nivel de acreditado.

### 51 · Crédito asegurado (76,526 filas, 16 variables)

| Variable | Tipo | Definición de trabajo | Uso |
|---|---|---|---|
| anio | Entero | Año del registro | Periodo |
| clave_administrador | Texto | Administrador del crédito | Desglose |
| apoyo_financiamiento | Texto | Apoyo o cofinanciamiento (Infonavit, Fovissste, sin apoyo) | Filtro FOVISSSTE |
| tipo_tasa | Texto | Categoría de tasa; no es una tasa numérica | Desglose |
| tipo_cartera | Texto | Interés social / Media y residencial | Desglose |
| moneda | Texto | Unidad de cuenta: Pesos, UDI, Salarios Minimos, UMA | Variable clave. `UMA` aparece desde 2021; se agrupa con `Salarios Minimos` como "SM / UMA" |
| plazo_credito | Entero | Plazo en meses (valores típicos 240, 300, 360) | Plazo ponderado |
| porcentaje_cobertura | Decimal | Cobertura del seguro; base por verificar | No se usa |
| frecuencia_pago | Texto | Periodicidad de pago | No se usa |
| numero_creditos | Entero | Créditos que representa la fila | **Peso de todos los conteos** |
| monto_enganche, monto_credito, saldo_principal | Entero | Importes; unidad y nivel de agregación por verificar | No se usan |
| prima_emitida, prima_cedida, prima_devengada | Entero | Primas del seguro; unidad por verificar | No se usan |

### 52 · Clientes (21,572 filas, 7 variables)

| Variable | Tipo | Definición de trabajo |
|---|---|---|
| anio | Entero | Año del registro |
| estado_civil | Texto | Estado civil del grupo (hay variantes de escritura: "Union libre" / "Union Libre") |
| grado_estudios | Texto | Nivel de estudios |
| tipo_empleo | Texto | Asalariado, profesionista independiente, informal, etc. |
| sector_laboral | Texto | Sector económico |
| comprobante_ingresos | Texto | Forma de comprobar ingresos |
| numero_creditos | Entero | Créditos que representa la fila |

### 53 · Cobranza (6,287 filas, 5 variables)

| Variable | Tipo | Definición de trabajo |
|---|---|---|
| anio | Entero | Año del registro |
| numero_mensualidades_no_pagadas | Entero | Mensualidades pendientes. Regla: > 0 = con pendientes; ≥ 12 = atraso severo |
| numero_meses_mora | Entero | Meses en mora; definición temporal por confirmar. No se intercambia con la anterior |
| numero_creditos | Entero | Créditos que representa la fila |
| saldo_inicial_principal | Entero | Saldo; unidad por verificar. No se usa |

No incluye unidad de cuenta ni entidad federativa.

### 54 · Siniestros (452 filas, 9 variables)

| Variable | Tipo | Definición de trabajo |
|---|---|---|
| anio | Entero | Año del registro |
| causa_incumplimiento | Texto | Causa registrada del incumplimiento |
| evento_origen_siniestro | Texto | Evento que originó el siniestro (adjudicación, dación en pago, etc.) |
| numero_creditos | Entero | Créditos siniestrados que representa la fila |
| monto_siniestro, monto_recuperado_reaseguro, monto_pagado, valor_ultimo_avaluo, valor_recuperado | Entero | Importes; unidad por verificar. No se usan |

## TFOVIS 14U · `data/processed/tfovis_14U_historico_2014_2025.csv`

Fuente: *Histórico de Reporte de Cobranza Mensual*, emisión TFOVIS 14U, fideicomiso F/310042 (HSBC), administrador FOVISSSTE. 137 meses (feb-2014 a jun-2025), una fila por mes.
Unidad de los saldos y pagos: **VSM mensuales, actualizados con la UMA desde 2017** (deducido; ver notebook 03, sección 3). Las columnas "(MXP)" están en pesos.

| Columna original | Nombre corto | Definición |
|---|---|---|
| (primera columna) | mes | Mes del periodo de cobranza |
| Saldo Inicial / Final de Principal | saldo_ini, saldo_fin | Principal pendiente al inicio y al cierre del mes |
| Saldo Final de Intereses | saldo_intereses | Intereses devengados no cobrados al cierre |
| Pagos de Principal | pago_principal | Amortización más prepagos del mes |
| Pago de Intereses | pago_intereses | Intereses cobrados en el mes |
| Intereses Devengados en el Período | intereses_devengados | Intereses generados en el mes |
| Descuento sobre Nómina (1) | cob_nomina | Cobranza por descuento de nómina |
| Aportaciones de Dependencias (2) | cob_dependencias | Cobranza por aportaciones de las dependencias |
| Otros Orígenes no Identificados | cob_otros | Cobranza de origen no identificado |
| Total de Cobranza del Período (9) | cob_total | Suma de los orígenes |
| Reporte de Cobranza (VSM) / (MXP) | cobranza_vsm, cobranza_mxp | Cobranza del mes en unidades y en pesos |
| Valor_Real_VSM_Cobrado | — | Calculada por el equipo: cobranza_mxp / cobranza_vsm |

Variables derivadas en el notebook 03: `valor_unidad`, `saldo_fin_mxp`, `principal_mxp`, `intereses_mxp`, `revaluacion_mxp`, `intereses_sobre_principal_pct`, `tasa_implicita_anual_pct`, `atipico`.

## Otros archivos

| Archivo | Fuente | Uso |
|---|---|---|
| `reports/Tabla_Comparativa_SM_vs_UMA_2016_2026.xlsx` | CONASAMI e INEGI | Indicador de brecha SM-UMA (notebook 01) |
| `data/raw/data-2026-10-26.csv` | Créditos otorgados FOVISSSTE, datos.gob.mx | Contexto territorial. Diciembre = total anual; 2026 = acumulado mensual |
| `data/raw/INPC.CSV` | INEGI, base 2Q julio 2018 = 100 | Inflación (llega a julio de 2024) |
| `data/raw/TIIE.xlsx` | Banco de México (SIE) | Tasa de fondeo diaria 2007-2026 |
| `data/raw/Historico_Consumo_*.csv` | CNBV | Tasas e IMOR de crédito al consumo; contexto |
| `historico_estado_municipio.csv` (355 MB, fuera del repositorio) | CNBV | Solo crédito al consumo. Reservado para la prueba de HPC |
| `financiamientos_2013`, `subsidios_2013`, `cnbv_2016` | SNIIV | Contexto de originación; no se usan en conclusiones |

## Cartera microsimulada · `data/synthetic/cartera_microsim.csv.gz`

60,000 créditos FOVISSSTE en UMA originados de 2007 a 2025, simulados mes a mes hasta octubre de 2026 con `src/microsim.py` (notebook 05, semilla 801). Cada crédito representa a unos 17.6 créditos reales. Parámetros usados: `data/synthetic/microsim_parametros.json`; su sustento: `docs/sustento_parametros.md`. **No son datos de personas reales.**

Sufijos: `_t0` = octubre de 2025 (lo que la institución sabe al predecir); `_corte` = octubre de 2026.

| Variable | Origen | Definición |
|---|---|---|
| id_credito | — | Identificador simulado |
| anio_origen, mes_origen, k_origen | Dato: créditos otorgados FOVISSSTE por año, entidad y tipo | Fecha de origen; k = meses desde enero de 2007 |
| entidad, es_cdmx | Dato: misma fuente | Entidad federativa; 1 si es Ciudad de México |
| tipo | Dato: misma fuente | Tradicional, Con subsidio, Pensionados o Conyugal |
| fuente_perfil | — | `SNIIV` si el perfil vino del cubo FOVISSSTE; `Provisional` si no |
| sexo, grupo_edad, rango_salarial | Supuesto provisional (o SNIIV) | Perfil al originar, con las categorías del cubo FOVISSSTE |
| edad_origen, veces_unidad_origen | Derivada | Edad y sueldo en veces la unidad, dentro de su grupo y rango |
| tasa_anual | Oficial: tasa por nivel salarial | 4 a 6 % |
| plazo_meses | Oficial | 360 (240 para pensionados) |
| ingreso_origen, obligacion_origen, monto_original | Oficial: 30 % del sueldo | Sueldo, mensualidad y monto en pesos del origen |
| monto_topado | Supuesto (tope de 520 UMA mensuales) | 1 si el monto se limitó |
| brecha_sm_uma_origen, brecha_acumulada_t0, factor_actualizacion_t0 | Datos oficiales (CONASAMI, INEGI) | Salario mínimo entre la unidad al origen; brecha acumulada y crecimiento de la unidad desde el origen |
| lat_edad_retiro, lat_reemplazo, lat_crecimiento_real | Supuesto o calibrado, **latente** | Futuro del acreditado; la institución no lo observa y los modelos no lo usan |
| vigente_*, cierre_corte | Simulación | Si sigue vigente; si no, cómo se cerró (liquidado, prepagado, plazo vencido con saldo) |
| situacion_* | Simulación | Activo, Pensionado o Fuera del servicio |
| edad_*, ingreso_* | Simulación | Edad; sueldo o pensión en pesos (0 si dejó el servicio) |
| saldo_*, obligacion_*, pago_mes_* | Simulación | Saldo en pesos (principal más intereses vencidos), mensualidad exigible y pago del mes |
| meses_vencidos_* | Simulación (definición oficial) | Adeudo vencido entre la mensualidad exigible |
| estado_* | Simulación | Sano, Ilusión de pago (saldo mayor al monto original) o Deteriorado (6 mensualidades vencidas o más) |
| antiguedad_anios_t0, saldo_sobre_monto_t0, pagado_sobre_monto_t0 | Simulación | Antigüedad; saldo y total pagado entre el monto original |
| obligacion_sobre_ingreso_t0, pago_sobre_obligacion_t0 | Simulación | Carga de la obligación y cobertura del pago |
| meses_vencidos_hace_un_anio, cambio_meses_vencidos_12m | Simulación | Mensualidades vencidas en octubre de 2024 y su cambio |
| meses_sin_descuento_nomina_t0 | Simulación | Meses seguidos sin descuento por nómina |
| quita_fin_corte | Simulación | Saldo que quedó al vencer el plazo |
| en_riesgo_t0 | Simulación | 1 si estaba vigente en octubre de 2025 con menos de 6 mensualidades vencidas |
| llega_a_6_meses_vencidos | Simulación | **Objetivo:** 1 si llega a 6 o más en octubre de 2026; −1 si no estaba en riesgo |

## Salidas de los notebooks 04 a 07 (`data/processed/`)

| Archivo | Notebook | Contenido |
|---|---|---|
| `simulador_resumen.csv`, `simulador_carga_de_pago.csv` | 04 | Alternativas de reestructura para un crédito: pagos, costo y carga |
| `microsim_parametros` (en `data/synthetic/`), `microsim_indices_2016_2026.csv` | 05 | Parámetros usados; índices de unidad, sueldo y salario mínimo |
| `microsim_calibracion_tfovis.csv` | 05 | TFOVIS 14U contra la simulación, por año |
| `microsim_validacion.csv` | 05 | Cifras simuladas frente a oficiales |
| `microsim_grupos.csv`, `microsim_grupos_por_situacion.csv` | 05 | Tres grupos en octubre de 2026 |
| `microsim_sensibilidad.csv` | 05 | Resultados con cada supuesto modificado |
| `modelos_metricas.csv` | 06 | Métricas en prueba de los cuatro modelos y la regla mecánica |
| `modelo_calibracion_deciles.csv` | 06 | Probabilidad predicha frente a observada por decil |
| `modelo_shap_importancia.csv`, `modelo_logistica_coeficientes.csv` | 06 | Interpretación |
| `modelo_aporte_variables.csv` | 06 | AUC con distintos conjuntos de variables (brecha, tiempo, historial de pago) |
| `modelo_sesgos_por_grupo.csv` | 06 | Señalados, recall, falsos positivos y precisión por grupo |
| `cartera_alerta_temprana.csv` | 06 | Créditos en riesgo con su probabilidad, decil y si se señalan (insumo del dashboard) |
| `modelo_resumen.json` | 06 | Modelo elegido, umbral, métricas e hiperparámetros |
| `programas_cobertura.csv`, `programas_huecos.csv`, `programas_cdmx.csv` | 07 | Quién califica a cada programa y quién queda fuera |
| `programas_costos.csv` | 07 | Costo y efecto de cada programa en tres escenarios de inflación |

El modelo guardado es `models/modelo_alerta_temprana.joblib`.

## Archivos agregados el 13 de noviembre de 2026

### `data/raw/sniiv/` (se genera con `python -m src.descarga_sniiv`)

Créditos FOVISSSTE otorgados, de la API del SNIIV. Cada fila es un grupo: la cantidad de créditos es `acciones`, nunca el número de filas.

| Archivo | Dimensiones | Uso |
|---|---|---|
| `fovissste_perfil.csv` | `anio`, `sexo`, `grupo_edad`, `rango_salarial`, `valor_vivienda` | Perfil del acreditado para recalibrar la cartera sintética |
| `fovissste_esquema.csv` | `anio`, `esquema`, `sexo`, `grupo_edad`, `rango_salarial` | Peso del esquema Pensionados y de los cofinanciados |
| `fovissste_producto.csv` | `anio`, `mes`, `esquema`, `modalidad`, `linea_credito` | Estacionalidad y tipo de producto |
| `bitacora_descarga.json` | URL, fecha, tiempos, errores y controles de calidad por consulta | Trazabilidad |

| Campo | Significado | Valores observados |
|---|---|---|
| `cve_ent` | Clave de la entidad consultada (09 = Ciudad de México) | 01 a 32 |
| `anio` | Año de otorgamiento | 2013 a 2026 |
| `sexo` | Sexo del acreditado | Hombre, Mujer |
| `grupo_edad` | Grupo de edad | 29 o menos, 30 a 59, 60 o más, No disponible |
| `rango_salarial` | Ingreso en veces la unidad (UMA o salario mínimo) | 2.6 o menos, 2.61 a 4.00, 4.01 a 6.00, 6.01 a 9.00, 9.01 a 12.00, Más de 12 |
| `valor_vivienda` | Segmento de la vivienda | Popular, Tradicional, Media, Residencial, Residencial plus, No disponible |
| `esquema` | Producto de crédito | Tradicional, Pensionados, Fovissste para todos, Fovissste infonavit conyugal, Individual fov-inf, entre otros |
| `acciones` | Número de créditos del grupo | Entero |
| `monto` | Monto otorgado del grupo, en pesos corrientes | Puede ser 0 en registros sin detalle (2015 y 2016) |

Los valores observados vienen de dos consultas manuales del 13 de noviembre; la lista completa se confirma al correr la descarga.

### `data/processed/`

| Archivo | Origen | Contenido |
|---|---|---|
| `hpc_cpu_benchmark.csv` | `src/hpc_cpu.py` | Tiempo, aceleración y eficiencia de la evaluación de programas por número de procesos |
| `hpc_descarga_benchmark.csv` | `src/descarga_sniiv.py --benchmark` | Tiempo, aceleración y eficiencia de la descarga por número de hilos (medido con el servidor real, ver docs/hpc.md) |
