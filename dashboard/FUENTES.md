# Mapa de fuentes del dashboard

## Cómo leer las rutas

Todas son relativas a la raíz de Git. `data/raw/` contiene bases originales; `data/processed/` contiene resultados de los notebooks; `data/synthetic/` contiene la población sintética y sus parámetros. `src/` contiene código reutilizable que los notebooks ejecutan. El generador del dashboard **no vuelve a ejecutar esos scripts**.

| Pantalla | Visual / pregunta | Archivos que alimentan la regeneración | Notebook |
|---|---|---|---|
| Resumen ejecutivo | Cartera, ilusión, deterioro, huecos de cobertura | `microsim_grupos.csv`, `microsim_grupos_por_situacion.csv`, `programas_huecos.csv` | 05, 07 |
| Resumen ejecutivo | Evidencia, costo y efecto | `tfovis_14U_resumen_anual.csv`, `tfovis_14U_historico_2014_2025.csv`, `programas_cobertura.csv`, `programas_costos.csv` | 03, 07 |
| Contexto económico | Variación UMA, salario mínimo, sueldo público, brecha e inflación | `data/processed/microsim_indices_2016_2026.csv`, `data/synthetic/microsim_parametros.json`, `data/raw/INPC.CSV` | 02, 05 |
| Diagnóstico TFOVIS | Saldo, abonos, revaluación, reducción | `tfovis_14U_resumen_anual.csv`, `tfovis_14U_historico_2014_2025.csv` | 03 |
| Diagnóstico CNSF | Moneda y plazo; atrasos; causas de siniestros | CSV originales 51, 53 y 54 en `data/raw/` | 02 |
| Cartera microsimulada | Estado y situación laboral; territorio y cohorte; sensibilidad | `microsim_grupos.csv`, `microsim_grupos_por_situacion.csv`, `data/synthetic/cartera_microsim.csv.gz`, `microsim_sensibilidad.csv` | 05 |
| Alerta temprana | Comparación y regla mecánica; calibración por deciles; factores; aporte de variables; equidad | `modelos_metricas.csv`, `modelo_resumen.json`, `modelo_calibracion_deciles.csv`, `modelo_shap_importancia.csv`, `modelo_aporte_variables.csv`, `modelo_sesgos_por_grupo.csv` | 06 |
| Reestructuración | Cobertura, huecos, costos, beneficios y riesgo residual | `programas_cobertura.csv`, `programas_huecos.csv`, `programas_costos.csv`, `programas_cdmx.csv` | 07 |
| Reestructuración | Escenarios teóricos y carga de pago | `simulador_resumen.csv`, `simulador_carga_de_pago.csv` | 04 |

Salvo indicación expresa, los archivos de la tabla se encuentran en `data/processed/`.

## Archivos requeridos (modo actualizado)

**data/raw/**

- `51_Informacion_estadistica_Credito_Vivienda_Datos_Credito_Asegurado_ok.csv`
- `53_Informacion_estadistica_Credito_Vivienda_Cobranza_ok.csv`
- `54_Informacion_estadistica_Credito_Vivienda_Siniestros_ok.csv`
- `INPC.CSV`

Se busca un único archivo de cada número CNSF cuyo nombre termine en `_ok.csv`. No usar nombres duplicados de descarga como `(2)`; conservar el nombre del repositorio original. Si los archivos se guardaron en otra subcarpeta, ajusta `raw_cnsf()` en el generador. La columna `numero_creditos` es el peso de cada registro agregado. Se filtra el universo histórico de 2015 a 2024 tal como se muestra en el dashboard. El atraso se recalcula desde CNSF 53; por tanto no se necesita también `cnsf_53_atraso_por_anio.csv`. CNSF 52 aporta contexto en el EDA, pero no alimenta directamente las visualizaciones de esta versión D.

**data/processed/**

- `microsim_indices_2016_2026.csv`
- `tfovis_14U_historico_2014_2025.csv`
- `tfovis_14U_resumen_anual.csv`
- `simulador_resumen.csv`
- `simulador_carga_de_pago.csv`
- `microsim_grupos.csv`
- `microsim_grupos_por_situacion.csv`
- `microsim_sensibilidad.csv`
- `modelos_metricas.csv`
- `modelo_resumen.json`
- `modelo_calibracion_deciles.csv`
- `modelo_shap_importancia.csv`
- `modelo_aporte_variables.csv`
- `modelo_sesgos_por_grupo.csv`
- `programas_cobertura.csv`
- `programas_huecos.csv`
- `programas_costos.csv`
- `programas_cdmx.csv`

**data/synthetic/**

- `cartera_microsim.csv.gz`
- `microsim_parametros.json`

### Columna calculada adicional en CDMX (opcional)

El notebook 07 imprime `sin_cdmx` pero no lo guarda en sus cuatro archivos CSV. Para mantener esa cifra dinámica, agrega **después de la celda que calcula `sin_cdmx`**:

```python
pd.DataFrame({'sin_programa_estimados': [sin_cdmx]}).to_csv(
    PROCESSED / 'programas_huecos_cdmx.csv', index=False
)
```

Ejecuta esa celda en la misma corrida del notebook 07. El generador detectará el CSV opcional. Si no existe, mostrará N/D en ese KPI, sin inferir cruces inexistentes.

## Qué se calcula al construir el dashboard

- CNSF: proporción por unidad de cuenta, media ponderada de plazo, causas acumuladas y anuales y proporción de atrasos. No se atribuyen atrasos a una moneda: CNSF 53 no contiene la variable.
- Economía: cambio porcentual anual de índices de junio y brecha entre aumento del sueldo público y actualización de la unidad. Para el INPC se usa diciembre contra diciembre y se desplaza un año; no se imputan los faltantes. Los aumentos públicos provienen de los parámetros, no de salarios de personas individuales.
- TFOVIS: saldos inicial y final en pesos, abonos acumulados, revaluación, ajuste del puente contable y reducción del saldo en unidades/pesos. Se verifican los saldos de cierre mensual y anual. La revaluación sobre abonos no es una tasa de incumplimiento.
- Microsimulación: conteos y porcentajes por estado, territorio y año de origen. El factor de expansión se recupera de la relación entre créditos estimados y simulados en `microsim_grupos.csv`. El HTML jamás incorpora las filas individuales del CSV comprimido; solo resultados agrupados. Se cotejan los conteos de los vigentes con el CSV de grupos.
- Modelos: se muestra el modelo elegido en `modelo_resumen.json`; comparación, deciles y equidad son resultados de prueba sintética. SHAP corresponde específicamente a XGBoost (independiente de qué modelo seleccione el usuario); la calibración y equidad corresponden al modelo elegido. No se carga `models/modelo_alerta_temprana.joblib` para visualizar resultados.
- Programas: costos en valor presente por programa y escenario, y efectos para inflación del 4%. Los porcentajes tienen como denominador la población elegible de cada programa; la elegibilidad puede solaparse. El explorador de presupuesto utiliza costo/saldo, no un presupuesto monetario autorizado. La carga del escenario financiero de 7% se calcula con la mensualidad final de cada alternativa, el ingreso inicial supuesto y su crecimiento anual, siguiendo la lógica del notebook 04. El costo de este ejercicio agregado es distinto del costo en el notebook 07.

## Qué no alimenta directamente el HTML

Los notebooks 01–07, el Excel de SM/UMA, las bases SNIIV y FOVISSSTE, las bases de consumo y la TIIE, `src/utils.py`, `src/microsim.py`, `src/programas.py`, `src/simulador.py` y otros scripts son parte del flujo de investigación. No se incorporan enteros al HTML. Los resultados procesados que sí usa el dashboard se detallan arriba. Cambios en scripts o bases que no se leen directamente solo se reflejan tras volver a ejecutar los notebooks correspondientes.
