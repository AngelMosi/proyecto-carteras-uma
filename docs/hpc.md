# Cómputo de Alto Rendimiento: evidencia y cómo reproducirla

Actualizado el 1 de diciembre de 2026 (prueba 3). Responsable: Daniel.

## Qué se paraleliza y por qué

| Etapa | Tipo de carga | Estrategia | Script |
|---|---|---|---|
| Descarga del SNIIV (ingesta) | Espera de red: cada consulta pasa casi todo el tiempo esperando al servidor | Hilos (`ThreadPoolExecutor`) | `src/descarga_sniiv.py` |
| Simulación de reestructuras crédito por crédito | Procesador: 15 proyecciones mensuales por crédito más una búsqueda por bisección | Procesos (`joblib`) | `src/hpc_cpu.py` |
| Asistente (componente cognitivo): respuestas del modelo de lenguaje | Multiplicaciones de matrices del modelo (Nemotron 3.5 Bolt, unos 4 mil millones de parámetros) | GPU y varias solicitudes a la vez en Ollama (`OLLAMA_NUM_PARALLEL`) | `asistente/evaluar.py`, `scripts/hpc_asistente.py` |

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

**Repetición en la laptop del equipo** (1 de diciembre de 2026; i5-13420H, 12 núcleos lógicos, Windows 11; `data/processed/hpc_cpu_benchmark_laptop_12nucleos.csv`). La cartera ya estaba regenerada con el perfil del SNIIV, por eso hay más proyecciones (200,871 créditos-escenario):

| Procesos | Tareas | Proyecciones de crédito | Segundos | Proyecciones por segundo | Aceleración | Eficiencia | Mismo resultado |
|---|---|---|---|---|---|---|---|
| 1 | 144 | 401,742 | 44.8 | 8,960 | 1.00 | 1.00 | Sí |
| 2 | 144 | 401,742 | 13.3 | 30,103 | 3.36 | 1.68 | Sí |
| 4 | 144 | 401,742 | 7.6 | 52,603 | 5.87 | 1.47 | Sí |
| 8 | 144 | 401,742 | 6.6 | 60,648 | 6.77 | 0.85 | Sí |

Lectura: de cuatro a ocho procesos el tiempo apenas baja (7.6 a 6.6 s), así que más de ocho aportaría poco. Las eficiencias mayores que 1 indican que la corrida secuencial salió penalizada, no que un proceso rinda más que uno solo: probablemente, en el proceso principal NumPy reparte operaciones pequeñas entre muchos hilos (BLAS) y pierde tiempo coordinándolos, mientras que joblib limita esos hilos en cada proceso. Por eso 6.8 veces es un máximo; la comparación más limpia es entre procesos (de 2 a 8, el tiempo baja a la mitad). Para una base secuencial justa se puede repetir con `$env:OMP_NUM_THREADS=1; python -m src.hpc_cpu` (PowerShell). Al correr el script se sobrescribe `hpc_cpu_benchmark.csv`; la medición de la laptop se guardó aparte para conservar las dos máquinas.

**Por qué el motor ya es rápido.** La microsimulación avanza mes a mes, pero cada mes opera sobre todos los créditos a la vez con NumPy (vectorización). La historia completa de 60 mil créditos de 2007 a 2026 tarda alrededor de un segundo. Esa vectorización es la primera optimización de alto rendimiento del proyecto; el paralelismo por procesos se suma encima.

## Prueba 3. El asistente (componente cognitivo) con GPU y en paralelo

Es la prueba que pide el incidente de Cómputo de Alto Rendimiento: acelerar el componente cognitivo y comparar la
versión secuencial con la paralela. Se corre el banco de 42 preguntas del asistente (`asistente/evaluacion/banco_preguntas.csv`)
en cuatro configuraciones: solo procesador o con GPU, y una o cuatro preguntas a la vez.

Máquina: laptop Windows 11, Intel Core i5-13420H (12 núcleos lógicos), 24 GB de RAM, NVIDIA RTX 3050 con 6 GB.
Modelo: Nemotron 3.5 Bolt E4B q4_k_xl en Ollama. Corridas del 1 de diciembre de 2026.

```bash
# con GPU (Ollama abierto con OLLAMA_NUM_PARALLEL=4)
python -m asistente.evaluar --hilos 1,4 --etiqueta gpu
# solo procesador: el mismo modelo con num_gpu 0 (ver asistente/LEEME.md)
python -m asistente.evaluar --hilos 1,4 --etiqueta solo-cpu --modelos nemotron-cpu
python scripts/hpc_asistente.py   # tabla y figura
```

Resultados en `data/processed/hpc_asistente.csv` y `figures/hpc_asistente.png`:

| Configuración | Preguntas a la vez | Segundos (42 preguntas) | Preguntas por minuto | Espera típica por respuesta del modelo (mediana) | Memoria en GPU | Aceleración contra solo procesador, 1 a la vez | Eficiencia del paralelo |
|---|---|---|---|---|---|---|---|
| Solo procesador | 1 | 707.5 | 3.6 | 30.1 s | 0 de 5.55 GB | 1.00 | — |
| Solo procesador | 4 | 296.3 | 8.5 | 48.1 s | 0 de 5.55 GB | 2.39 | 0.60 |
| Con GPU | 1 | 219.8 | 11.5 | 9.2 s | 3.71 de 5.86 GB | 3.22 | — |
| Con GPU | 4 | 74.7 | 33.7 | 11.1 s | 3.71 de 5.86 GB | 9.47 | 0.74 |

La calidad fue la misma en las cuatro corridas: 100 % de rutas y de contenido correctos, 6 de 6 rechazos, ningún rechazo
de más, 0 respuestas con cifras sin fuente y 0 errores. Acelerar no cambió las respuestas en lo que mide el banco.

Lectura:
- **GPU contra procesador (una pregunta a la vez): 3.2 veces más rápido.** La espera típica baja de 30 a 9 segundos.
  El modelo cupo solo en parte en la GPU de 6 GB (3.7 de 5.9 GB, alrededor de 63 %); el resto corrió en el procesador.
  Una GPU con más memoria daría más aceleración.
- **Cuatro preguntas a la vez en GPU: 2.9 veces más preguntas por minuto (eficiencia 0.74),** y cada persona espera
  apenas 2 segundos más (de 9.2 a 11.1). En procesador el paralelo rinde menos (2.4 veces, eficiencia 0.60) y la
  espera de cada persona sube de 30 a 48 segundos, porque los cuatro turnos compiten por los mismos núcleos.
- **Combinado (GPU y cuatro a la vez): 9.5 veces más rápido** que la versión secuencial en procesador: de 3.6 a 33.7
  preguntas por minuto.
- Por qué la eficiencia no llega a 1: las cuatro solicitudes comparten la misma GPU y el mismo ancho de banda de
  memoria, y una parte de cada pregunta no se paraleliza (búsqueda en las fuentes, armado del texto). De las 42 preguntas, 18
  se resuelven sin modelo (9 cálculos, 2 de charla y 7 rechazos) y tardan milisegundos en cualquier configuración;
  la aceleración viene de las 24 que sí usan el modelo.

Proyección de escala (supuesto, no medido): con 33.7 preguntas por minuto, una laptop atendería unas 2 mil preguntas
por hora. Para un servicio público con cientos de usuarios a la vez haría falta un servidor con GPU de más memoria
(el modelo completo en la GPU) y varias copias del modelo detrás de un balanceador; los cálculos y la búsqueda ya son
rápidos y no son el cuello de botella.

**Corrida descartada.** Los archivos `..._0139_..._1h_gpu-sin-control` y `..._0141_..._4h_gpu-sin-control` fueron un
primer intento de la prueba de procesador. `CUDA_VISIBLE_DEVICES=-1` no apagó la GPU en Windows: la línea de memoria
muestra el modelo completo en la GPU. Se conservan como registro y no se usan. La prueba válida usa el modelo
`nemotron-cpu` (el mismo archivo con `num_gpu 0`), y su línea de memoria muestra 0.0 GB en GPU.

Limitaciones: una sola corrida por configuración y en una laptop (el ruido puede ser de algunos segundos); 42
preguntas; la GPU de 6 GB no aloja el modelo completo.

## Qué reportar en el informe técnico

1. Arquitectura: ingesta con hilos, cálculo con procesos, modelo de lenguaje en GPU con solicitudes en paralelo, y por qué cada una.
2. Tablas de tiempos de las tres pruebas, con la máquina usada (procesador, núcleos, memoria, conexión).
3. Límite teórico (ley de Amdahl): la parte que no se paraleliza (leer la cartera, unir resultados, escribir archivos) acota la aceleración.
4. Proyección de escala: con unas 17,800 proyecciones de crédito a 30 años por segundo en un núcleo, evaluar seis programas en tres escenarios sobre los unos 800 mil créditos vigentes de la cartera (unos 29 millones de proyecciones) tomaría cerca de media hora en secuencial; con 8 núcleos y eficiencia de 0.9, unos 4 minutos. La laptop, con 8 procesos, midió unas 60,600 proyecciones por segundo: unos 8 minutos para la cartera completa. Un análisis Monte Carlo con 100 escenarios de inflación multiplicaría el tiempo por 33.
5. Limitaciones y mejoras: el motor ya está vectorizado; el siguiente paso sería compilarlo (Numba) o usar GPU. Un clúster (Dask o Spark) solo se justifica para Monte Carlo masivo o carteras de varios millones de créditos.

## Relación con el Producto 3 y con Cómputo Cognitivo

La prueba 2 ejecuta el mismo cálculo que el notebook 07 (`src/programas.py`). Los costos por programa y escenario que imprime son los insumos de la propuesta de intervención, con el ruido de simulación indicado arriba.

La prueba 3 mide el asistente del componente de Cómputo Cognitivo (`asistente/`), el mismo que se evalúa por calidad con `python -m asistente.evaluar`.
