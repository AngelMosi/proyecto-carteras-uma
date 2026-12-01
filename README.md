# Ciencia de Datos para la gestión del riesgo en carteras hipotecarias indexadas a UMAs

**Universidad Nacional “Rosario Castellanos”**  
Licenciatura en Ciencia de Datos para Negocios – 8° Semestre 2026-2  
Problema Prototípico

## Equipo
| Integrante | Rol principal |
|------------|---------------|
| **Angel**     | Líder de Proyecto + Integración |
| **Daniela**   | Datos y Diagnóstico |
| **Diego**     | Modelado y Cómputo Cognitivo |
| **Daniel**    | Dashboard, HPC y Documentación técnica |

## Objetivo
Diseñar un sistema predictivo de riesgo crediticio que permita:
1. Diagnosticar la cartera vencida indexada a UMA en CDMX
2. Modelar y simular probabilidad de incumplimiento
3. Proponer una reestructuración ética y viable (conversión a pesos)
4. Comunicar resultados mediante dashboard interactivo

## Estructura del repositorio
```
proyecto_carteras_uma/
├── data/
│   ├── raw/          # Datos originales descargados
│   ├── processed/    # Datos limpios listos para modelar
│   ├── external/     # Fuentes externas (UMA, SM, reportes)
│   └── synthetic/    # Cartera microsimulada (notebook 05)
├── notebooks/        # Jupyter notebooks por fase
├── src/              # Código: microsim, programas, simulador, descarga_sniiv, hpc_cpu, utils
├── scripts/          # Generadores de los notebooks 05 a 08 (fuente versionada)
├── tests/            # Pruebas automáticas
├── models/           # Modelo entrenado (joblib)
├── dashboard/        # Código del dashboard (Streamlit/Dash)
├── docs/             # Documentación del proyecto
├── reports/          # Informes y entregables
└── figures/          # Gráficos exportados
```

## Notebooks
| Notebook | Contenido |
|---|---|
| `01_diagnostico_brecha_SM_UMA` | Indicador de brecha salario mínimo-UMA 2016-2026 |
| `02_eda_sector_asegurador` | Composición, perfiles, atraso y causas de siniestro (CNSF 2015-2024), ponderado por número de créditos |
| `03_tfovis_14U_ilusion_de_pago` | Cartera FOVISSSTE indexada: saldo en unidades contra pesos, revaluación, origen de la cobranza |
| `04_simulador_reestructura` | Cinco alternativas de reestructura en tres escenarios de inflación: pagos, costo institucional y carga por tipo de ingreso |
| `05_microsimulacion_fovissste` | Cartera de 60,000 créditos FOVISSSTE simulada mes a mes con las reglas oficiales del crédito; muestra nacional de la que la Ciudad de México es un subconjunto; calibración con TFOVIS 14U y con los 76 mil activos deteriorados, validación con el total de créditos vigentes, tres grupos y sensibilidad |
| `06_modelos_incumplimiento` | Alerta temprana a 12 meses: regla mecánica contra regresión logística, random forest, XGBoost y red neuronal; SHAP, aporte de la brecha y sesgos |
| `07_programas_oficiales` | Cobertura, costo y efecto de los programas de FOVISSSTE 2019-2026 y de dos alternativas ilustrativas; quién queda fuera |
| `08_informe_crisis_modelo` | Incidente de Analítica: el modelo de alerta temprana con faltantes, atípicos y datos con 6 meses de atraso; degradación, a quién afecta, monitoreo, corrección, decisión ética, viabilidad e informe ejecutivo |
| `archivo/` | Versiones anteriores (00 de Colab; 05 y 06 de la versión 1). Evidencia; no citar |

## Scripts
| Script | Qué hace | Cómo se corre |
|---|---|---|
| `src/descarga_sniiv.py` | Baja el perfil de créditos FOVISSSTE de la API del SNIIV con hilos y mide secuencial contra paralelo | `python -m src.descarga_sniiv --benchmark` |
| `src/microsim.py` | Motor de microsimulación y tabla de parámetros con su fuente | Lo usan los notebooks 05 a 07 |
| `src/programas.py` | Reglas de elegibilidad y condiciones de los programas oficiales; proyección y costo | Lo usa el notebook 07 |
| `src/hpc_cpu.py` | Evalúa los programas sobre la cartera en bloques y mide secuencial contra paralelo | `python -m src.hpc_cpu` |
| `scripts/construir_notebook_0X.py` | Regenera los notebooks 05 a 08 desde su fuente | `python scripts/construir_notebook_05.py` |
| `tests/` | Pruebas de la microsimulación, los programas y la descarga | `python tests/test_microsim.py` y `python tests/test_descarga_sniiv.py` |

Estado, alcance y pendientes: `docs/plan_proyecto.md`. Sustento de cada parámetro: `docs/sustento_parametros.md`. Reglas y programas de FOVISSSTE: `docs/investigacion_fovissste.md`. Evidencia de alto rendimiento: `docs/hpc.md`.

## Cómo empezar
Ver `docs/primeros_pasos.md`. Documentación de datos: `docs/diccionario_datos.md`, `docs/bitacora_calidad.md` y `docs/decisiones.md`.

## Entregables principales
- Producto 1: Diagnóstico basado en datos
- Producto 2: Modelo analítico y escenarios
- Producto 3: Propuesta de intervención
- Producto 4: Dashboard + presentación ejecutiva
- Repositorio completo como evidencia transversal
