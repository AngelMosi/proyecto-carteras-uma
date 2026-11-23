# Cómputo de Alto Rendimiento: evidencia y cómo reproducirla

Actualizado el 17 de noviembre de 2026. Responsable: Daniel.

## Qué se paraleliza y por qué

| Etapa | Tipo de carga | Estrategia | Script |
|---|---|---|---|
| Descarga del SNIIV (ingesta) | Espera de red: cada consulta pasa casi todo el tiempo esperando al servidor | Hilos (`ThreadPoolExecutor`) | `src/descarga_sniiv.py` |
| Simulación de reestructuras crédito por crédito | Procesador: 15 proyecciones mensuales por crédito más una búsqueda por bisección | Procesos (`joblib`) | `src/hpc_cpu.py` |

Se usan hilos para la red porque el intérprete de Python libera el candado global mientras espera la respuesta. Se usan procesos para el cálculo porque los hilos no aceleran el código Python puro.

Métricas:
- **Aceleración** = tiempo secuencial / tiempo paralelo.
- **Eficiencia** = aceleración / número de hilos o procesos. Un valor de 1.0 sería un reparto perfecto.

## Prueba 1. Descarga concurrente del SNIIV

```bash
python -m src.descarga_sniiv --benchmark          # CDMX: 42 consultas
python -m src.descarga_sniiv --benchmark --estados todas   # 32 entidades: 1,344 consultas
```

Resultados en `data/processed/hpc_descarga_benchmark.csv`.

**Resultado medido con el servidor real del SNIIV** (CDMX, 42 consultas, 3,686 registros, 0 errores; `data/processed/hpc_descarga_benchmark.csv`):

| Hilos | Consultas | Segundos | Aceleración | Eficiencia |
|---|---|---|---|---|
| 1 | 42 | 18.9 | 1.00 | 1.00 |
| 2 | 42 | 9.4 | 2.02 | 1.01 |
| 4 | 42 | 4.9 | 3.83 | 0.96 |
| 8 | 42 | 3.0 | 6.36 | 0.79 |
| 16 | 42 | 2.1 | 9.08 | 0.57 |

La aceleración sigue creciendo hasta 16 hilos, pero la eficiencia cae: a partir de 8 hilos cada hilo adicional aporta menos, lo que sugiere que el servidor o la red empiezan a limitar. Para el informe, 8 hilos es un punto razonable (6.4 veces más rápido con eficiencia de 0.79). Con 42 consultas la prueba es corta y una sola corrida, así que las diferencias pequeñas pueden ser ruido. El código también se probó contra un servidor simulado (`tests/test_descarga_sniiv.py`).

Cuidados: es un servidor público. No pasar de 16 hilos, y correr la prueba completa una sola vez.

## Prueba 2. Evaluación de programas en paralelo

```bash
python -m src.hpc_cpu                     # cartera de 60,000 créditos: 144 tareas
python -m src.hpc_cpu --creditos 120000   # prueba de volumen
```

Cada tarea toma un bloque de créditos elegibles para un programa y lo proyecta 30 años dos veces (sin programa y con programa) con el motor de la microsimulación, en un escenario de inflación. Seis programas por tres escenarios por ocho bloques dan 144 tareas independientes y 368 mil proyecciones de crédito a 30 años.

Resultado medido el 17 de noviembre en una máquina de **2 núcleos** (`data/processed/hpc_cpu_benchmark.csv`):

| Procesos | Tareas | Proyecciones de crédito | Segundos | Proyecciones por segundo | Aceleración | Eficiencia | Mismo resultado |
|---|---|---|---|---|---|---|---|
| 1 | 144 | 368,496 | 20.7 | 17,818 | 1.00 | 1.00 | Sí |
| 2 | 144 | 368,496 | 11.3 | 32,540 | 1.83 | 0.91 | Sí |

"Mismo resultado" comprueba que la versión paralela da exactamente los mismos costos que la secuencial. Los costos por programa difieren hasta en un punto de los del notebook 07 porque cada bloque usa su propia secuencia aleatoria; es ruido de simulación, no un error del paralelismo.

**Pendiente:** repetir en una máquina con más núcleos (laptop del equipo o infraestructura de la UCA) para reportar 4 y 8 procesos. El script detecta los núcleos disponibles y no prueba más procesos que núcleos.

**Por qué el motor ya es rápido.** La microsimulación avanza mes a mes, pero cada mes opera sobre todos los créditos a la vez con NumPy (vectorización). La historia completa de 60 mil créditos de 2007 a 2026 tarda alrededor de un segundo. Esa vectorización es la primera optimización de alto rendimiento del proyecto; el paralelismo por procesos se suma encima.

## Qué reportar en el informe técnico

1. Arquitectura: ingesta con hilos, cálculo con procesos, y por qué cada una.
2. Tablas de tiempos de las dos pruebas, con la máquina usada (procesador, núcleos, memoria, conexión).
3. Límite teórico (ley de Amdahl): la parte que no se paraleliza (leer la cartera, unir resultados, escribir archivos) acota la aceleración.
4. Proyección de escala: con unas 17,800 proyecciones de crédito a 30 años por segundo en un núcleo, evaluar seis programas en tres escenarios sobre los unos 800 mil créditos vigentes de la cartera (unos 29 millones de proyecciones) tomaría cerca de media hora en secuencial; con 8 núcleos y eficiencia de 0.9, unos 4 minutos. Un análisis Monte Carlo con 100 escenarios de inflación multiplicaría el tiempo por 33.
5. Limitaciones y mejoras: el motor ya está vectorizado; el siguiente paso sería compilarlo (Numba) o usar GPU. Un clúster (Dask o Spark) solo se justifica para Monte Carlo masivo o carteras de varios millones de créditos.

## Relación con el Producto 3

La prueba 2 ejecuta el mismo cálculo que el notebook 07 (`src/programas.py`). Los costos por programa y escenario que imprime son los insumos de la propuesta de intervención, con el ruido de simulación indicado arriba.
