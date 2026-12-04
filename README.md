# Ciencia de Datos para la gestión del riesgo en carteras hipotecarias indexadas a UMAs

**Universidad Nacional “Rosario Castellanos”**  
Licenciatura en Ciencia de Datos para Negocios – 8° Semestre 2026-2  
Problema Prototípico

## Ver en línea
- Portada: https://angelmosi.github.io/proyecto-carteras-uma/
- Guía de entregables (PDF): https://angelmosi.github.io/proyecto-carteras-uma/reports/Guia_de_entregables.pdf
- Dashboard: https://angelmosi.github.io/proyecto-carteras-uma/dashboard/
- Presentación ejecutiva: https://angelmosi.github.io/proyecto-carteras-uma/presentacion/

## Equipo
| Integrante | Rol asignado | Contribución principal |
|------------|--------------|------------------------|
| **Angel Monsivais Lara** | Líder e integración | Integración y asistente (con Daniel) |
| **Daniela Ochoa Romero** | Datos y diagnóstico | Dashboard |
| **Diego Emiliano Sixtos Genis** | Modelado y cómputo cognitivo | Redacción del reporte final |
| **Daniel Oswaldo Jiménez Cortés** | Dashboard, alto rendimiento y documentación técnica | Asistente (con Angel) y alto rendimiento |

El rol asignado es el del plan del proyecto (reporte, sección 7.4). Todos los integrantes colaboraron en todos los paquetes, como indica el propio reporte; la última columna dice quién realizó cada componente.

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
├── scripts/          # Generadores de los notebooks 05 a 08, gráfica de HPC del asistente y capturas
├── tests/            # Pruebas automáticas
├── models/           # Modelo entrenado (joblib)
├── dashboard/        # Dashboard «La Baticuenta» (HTML autónomo; Producto 4)
├── asistente/        # Página «Mi crédito» y asistente con PLN (Cómputo Cognitivo)
├── presentacion/     # Presentación ejecutiva de 10 minutos (HTML autónomo)
├── docs/             # Documentación del proyecto
├── reports/          # Informe final (PDF y Word) y tabla comparativa SM-UMA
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
| `scripts/calculos_capitulo5.py` | Cálculos del capítulo 5 que no están en el notebook 07: alternativa B focalizada, paquete inicial, costo por crédito que deja de estar deteriorado, población objetivo y hueco de la CDMX (y la Figura 9) | `python scripts/calculos_capitulo5.py` |
| `scripts/hpc_asistente.py` | Tabla y gráfica de la prueba 3 de alto rendimiento (asistente con GPU y en paralelo) | `python scripts/hpc_asistente.py` |
| `scripts/construir_corpus_chatbot.py` | Arma el corpus del asistente en `data/chatbot/corpus/` | `python scripts/construir_corpus_chatbot.py` |
| `scripts/capturas_interfaz.js` | Capturas del dashboard y de «Mi crédito» en `figures/capturas/` | `node scripts/capturas_interfaz.js` (con el asistente corriendo) |
| `asistente/` | Página «Mi crédito» y asistente (Nemotron 3.5 Bolt local con Ollama); ver `asistente/LEEME.md` | `python -m uvicorn asistente.app:app --port 8001` |
| `asistente/evaluar.py` | Banco de 42 preguntas: calidad, tiempos y memoria del asistente | `python -m asistente.evaluar` |
| `dashboard/generar_dashboard.py` | Regenera `dashboard/index.html` desde `data/processed/` | `python dashboard/generar_dashboard.py` |
| `tests/` | Pruebas de la microsimulación, la descarga y el asistente (159) | `python -m pytest -q` |

Estado, alcance y pendientes: `docs/plan_proyecto.md`. Sustento de cada parámetro: `docs/sustento_parametros.md`. Reglas y programas de FOVISSSTE: `docs/investigacion_fovissste.md`. Evidencia de alto rendimiento: `docs/hpc.md`. Matriz de riesgos: `docs/matriz_riesgos.md`.

## Cómo empezar
Ver `docs/primeros_pasos.md`. Documentación de datos: `docs/diccionario_datos.md`, `docs/bitacora_calidad.md` y `docs/decisiones.md`.

## Entregables principales
- Producto 1: Diagnóstico basado en datos
- Producto 2: Modelo analítico y escenarios
- Producto 3: Propuesta de intervención
- Producto 4: Dashboard (`dashboard/index.html`, se abre en el navegador sin instalar nada); la presentación ejecutiva de 10 minutos está en `presentacion/index.html` (ver `presentacion/LEEME.md`) y se expone en el coloquio
- Componente de Cómputo Cognitivo: página «Mi crédito» y asistente (`asistente/`)
- Informe final: `reports/Reporte_Baticuenta.pdf` (versión de entrega, 208 páginas)
- Repositorio completo como evidencia transversal

## Licencia
- **Código** (`src/`, `scripts/`, `asistente/`, `dashboard/`, `presentacion/`, `tests/`): licencia MIT, ver `LICENSE`.
- **Documentos y resultados propios** (`reports/`, `docs/`, `notebooks/`, `figures/`, `data/processed/`, `data/synthetic/`): [Creative Commons Atribución 4.0 Internacional (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/deed.es). Se pueden reutilizar citando al equipo.
- **Materiales de terceros**, que conservan los términos de quien los publicó y no quedan cubiertos por estas licencias: los datos de `data/raw/` (CNSF, SNIIV, INEGI, Banxico y demás fuentes citadas en `docs/diccionario_datos.md`) y `docs/problema_prototipico_2026-2.pdf` (UNRC).

Los datos de acreditados de este repositorio son simulados: no corresponden a personas reales.
