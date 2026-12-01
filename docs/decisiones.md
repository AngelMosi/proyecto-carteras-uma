# Registro de decisiones

| Fecha | Decisión | Motivo | Quién |
|---|---|---|---|
| 2026-10-02 | Usar la Zona del Salario Mínimo General (no la frontera norte) | El caso es CDMX | Equipo |
| 2026-11-05 | Ponderar con `numero_creditos`; no agregar importes de los archivos 51-54 | Cada fila es un grupo; unidades monetarias sin verificar | Equipo (memoria 2.0) |
| 2026-11-10 | Agrupar `Salarios Minimos` y `UMA` como "SM / UMA" | La categoría UMA solo existe desde 2021 | Equipo |
| 2026-11-10 | Tratar los archivos 51-54 como referencia del sector asegurador, no como cartera FOVISSSTE | FOVISSSTE es menos de 2 % de los créditos de 2024 | Equipo |
| 2026-11-10 | Usar el TFOVIS 14U como evidencia de cartera FOVISSSTE indexada | Única fuente con saldos y pagos reales en VSM/UMA | Equipo |
| 2026-11-10 | Eliminar la "matriz maestra anual" y sus correlaciones | Diez observaciones anuales | Equipo |
| 2026-11-10 | Versionar en GitHub los datos públicos ligeros; fuera los de más de 50 MB | Que los notebooks corran al clonar | Equipo |
| 2026-11-10 | Documento final de 80 a 100 cuartillas | La rúbrica lo exige para el nivel Experto; el plan anterior decía 50-70 | Equipo |
| 2026-11-10 | Alternativas de reestructura en pesos a tasa nominal fija, no "indexadas a la inflación" | La indexación a inflación es lo mismo que la UMA | Equipo |
| 2026-11-10 | Objetivo del modelo: 3 o más mensualidades pendientes | Equivale a 90 días de atraso; tasa real de 3.05 % (CNSF 53, 2024) | Equipo |
| 2026-11-10 | Umbral de decisión por F2 en validación cruzada | Se prioriza el recall: es más grave no detectar a quien va a incumplir | Equipo |
| 2026-11-10 | Modelo elegido: XGBoost, con regresión logística como referencia | Empate técnico en AUC (0.703 y 0.696); XGBoost capta no linealidad y se explica con SHAP | Equipo |
| 2026-11-10 | El modelo se usa para ofrecer reestructura, nunca para negar beneficios | Falsos positivos concentrados en pensionados e indexados | Equipo |
| 2026-11-13 | El caso es solo FOVISSSTE; INVI e Infonavit quedan como contexto | Es la única institución con saldos y pagos reales (TFOVIS) y perfil público de acreditados (SNIIV) | Equipo |
| 2026-11-13 | Marco de tres grupos: sano, ilusión de pago (paga y no baja el saldo) y moroso | Son dos problemas distintos: diseño del crédito y capacidad de pago; cada uno pide otra intervención | Equipo |
| 2026-11-13 | Enfoque híbrido confirmado: TFOVIS real para el diagnóstico y cartera sintética para los modelos | No hay microdatos públicos por acreditado | Equipo; falta visto bueno del profesorado |
| 2026-11-13 | Perfil del acreditado desde la API del SNIIV (cubo FOVISSSTE) en lugar de la CNSF | La CNSF describe hipotecas aseguradas (88.75 % en pesos, con empleo informal e independiente), no trabajadores del Estado | Equipo |
| 2026-11-13 | HPC en dos pruebas: descarga concurrente del SNIIV y simulación de reestructuras en procesos | La descarga es concurrencia de red; hace falta además una prueba de procesador | Equipo |
| 2026-11-13 | El indicador de brecha SM-UMA se reporta con prueba de aporte, no solo con SHAP | SHAP le da 0.2 % porque comparte la señal con el año de origen; sola aporta 1.2 puntos de AUC | Equipo |
| 2026-11-13 | Notebook 00 movido a `notebooks/archivo/` | Evitar que se citen conclusiones ya corregidas | Equipo |
| 2026-11-13 | Requisitos del profesorado: al menos dos modelos entre logística, random forest, XGBoost y redes; paralelización o API para la descarga; chatbot de respuestas precisas | Indicación de los profesores de Cómputo Cognitivo y HPC; el documento del problema es sugerente en métodos | Equipo |
| 2026-11-17 | La cartera sintética se reemplaza por una microsimulación con las reglas oficiales del crédito (versión 2) | En la versión 1 el incumplimiento salía de coeficientes elegidos a mano y el perfil era de la CNSF; ahora la mora resulta de aplicar 30 % de descuento, actualización por la unidad y el umbral oficial de 6 mensualidades | Equipo |
| 2026-11-17 | Cada parámetro declara su tipo (oficial, dato, calibrado o supuesto) y su fuente; `docs/sustento_parametros.md` se genera del código | Trazabilidad que pide la rúbrica | Equipo |
| 2026-11-17 | Calibración: crecimiento real del sueldo 2 % antes de 2019, baja del servicio 0.6 % anual y dispersión del sueldo 4 % | Reproducen TFOVIS 14U (error cercano a 1 punto porcentual: de 0.9 a 1.1 según semilla y entorno) y los 76 mil activos deteriorados de junio de 2026 | Equipo |
| 2026-11-17 | Desde 2019 el sueldo sigue los aumentos negociados SHCP-FSTSE | Explican años como 2022, en que la UMA subió 7.4 % y el aumento fue de 3.5 % | Equipo |
| 2026-11-17 | Nuevo objetivo de los modelos: llegar a 6 mensualidades vencidas en los 12 meses siguientes (alerta temprana) | Es el umbral de los programas oficiales; anticipar es lo que los programas no hacen | Equipo |
| 2026-11-17 | Se agrega una regla mecánica sin modelo como referencia obligatoria | Ordena el riesgo con AUC-ROC de 0.93; un modelo debe superarla | Equipo |
| 2026-11-17 | Se agrega random forest a los modelos comparados | Lo pidió el profesor de Cómputo Cognitivo | Equipo |
| 2026-11-17 | Modelo elegido: XGBoost | Empata con la red neuronal en AUC-PR (0.854 y 0.856) y gana en calibración, estabilidad e interpretación | Equipo |
| 2026-11-17 | Notebook 07 de programas oficiales como base del Producto 3 | El problema pide evaluar si los programas vigentes deben ampliarse o complementarse | Equipo |
| 2026-11-17 | La prueba de procesador de HPC usa la evaluación de programas del notebook 07 | Es el cálculo más costoso del proyecto y escala con créditos y escenarios | Equipo |
| 2026-11-17 | Versión 1 (notebooks 05 y 06, `creditos_sinteticos.csv`) archivada | Evitar mezclar cifras de dos versiones | Equipo |
| 2026-11-22 | Ámbito de la microsimulación: la muestra es nacional y la Ciudad de México es un subconjunto (`es_cdmx`) con el mismo factor de expansión | Los datos oficiales para calibrar y validar son nacionales; ajustar solo la ciudad a un total nacional sería incorrecto | Angel (por confirmar con el equipo) |
| 2026-11-22 | Los 76 mil activos deteriorados se presentan como calibración, no como validación; la comprobación independiente es el total de créditos vigentes | Esa cifra se usó para ajustar la dispersión del sueldo | Angel (por confirmar con el equipo) |
| 2026-11-22 | El perfil del SNIIV se describe como "por año de origen, nacional", no "por entidad" | `_perfil_sniiv()` suma las entidades; usar `cve_ent` queda como mejora | Angel (por confirmar con el equipo) |
| 2026-11-22 | Las cifras de la ciudad se citan redondeadas y con su rango entre semillas (deteriorados de 41 a 44 %) | Con unos 3 mil créditos simulados el ruido es de 1 a 2 puntos | Angel (por confirmar con el equipo) |
| 2026-11-30 | El asistente (chatbot) se integra al repositorio en `asistente/`, fuera de `dashboard/` | `dashboard/` es el Producto 4 y lo desarrolla otra integrante; el asistente es el componente de Cómputo Cognitivo | Angel |
| 2026-11-30 | Modelo del asistente: Nemotron 3.5 Bolt E4B q4_k_xl, 100 % local con Ollama; NVIDIA en la nube solo para comparar | Privacidad de los acreditados (LFPDPPP): las preguntas no salen de la computadora. q4 en lugar de q3 porque en un modelo de unos 4B la cuantización a 3 bits pierde calidad en español | Angel |
| 2026-11-30 | El asistente toma tasas y reglas de `src/` (programas y microsim) en lugar de copiarlas | Una sola fuente: si se corrige una regla, el asistente y los notebooks no se contradicen | Angel |
| 2026-11-30 | Banco de 37 preguntas y `python -m asistente.evaluar` como evaluación del asistente | Métricas reproducibles de rutas, contenido, cifras sin fuente, tiempos y memoria; base para comparar q3 contra q4 y para la prueba de concurrencia de HPC | Angel |
| 2026-12-01 | La tabla del asistente pregunta antes de calcular: año, monto o sueldo de entonces, y sueldo o pensión de hoy | Según FOVISSSTE (programa de reestructura), el descuento es el 30 % del sueldo básico vigente y la obligación se fija en UMA con el sueldo al originar; el resultado depende de cómo cambió el ingreso, sobre todo al pensionarse. Si falta un dato, se calcula con supuestos declarados | Angel |
| 2026-12-01 | La tabla del asistente cuenta la aportación de la dependencia (10.7 % del descuento, dato de TFOVIS 14U) mientras la persona trabaja | Así lo hace la microsimulación (`src/microsim.py`) y lo indican las fuentes sobre la Subcuenta de Vivienda | Angel |
| 2026-12-01 | Página del asistente: resumen primero, una gráfica por sección (franja entre la subida mínima y máxima de la UMA) y detalle desplegable; «Ya tengo un crédito» en dos modos (sin y con estado de cuenta) con la tabla de amortización dentro del resultado | Revisión de experiencia de usuario: cinco líneas por gráfica, texto repetido y datos pedidos dos veces dificultaban entender el resultado | Angel |
| 2026-12-01 | En «Ya tengo un crédito», la pensión crece con la UMA (no con el sueldo del sector público) y se avisa si el pago fijo en pesos supera el 30 % del ingreso | Una pensión se actualiza con la inflación (como en `src/microsim.py`); con 6.4 % el resultado de los pensionados salía demasiado optimista | Angel |
| 2026-12-01 | Informe de crisis (incidente de Analítica): se simula la falla sobre el modelo guardado del notebook 06 y su prueba; el atraso de 6 meses se obtiene repitiendo la microsimulación con la foto de abril de 2025 | Medir la degradación del modelo real, no de uno de juguete; la corrida repetida reproduce exactamente la cartera del notebook 05 | Angel |
| 2026-12-01 | Decisión del incidente: opción C (continuar con salvaguardas: modelo reentrenado para datos atrasados, revisión humana, nunca usar la alerta para negar, actualizar datos); C+ con la regla mecánica solo si alcanza la revisión | La causa es el atraso de los datos, no los faltantes ni los atípicos; A deja sin detectar a más de la mitad de los casos y B a todos; C+ multiplica las falsas alertas | Angel (por confirmar con el equipo) |
| 2026-12-01 | Prueba de HPC del componente cognitivo: banco de 42 preguntas en cuatro configuraciones (solo procesador o GPU, 1 o 4 preguntas a la vez); la de procesador usa una copia del modelo con `num_gpu 0` | Es la comparación secuencial contra paralelo que pide el incidente de Alto Rendimiento; `CUDA_VISIBLE_DEVICES=-1` no apagó la GPU en Windows y esas corridas se marcaron como descartadas | Angel |

## Decisiones pendientes

| Decisión | Opciones | Responsable | Fecha límite |
|---|---|---|---|
| Visto bueno del profesorado a la microsimulación | Presentar qué es oficial, qué es dato, qué se calibró y qué es supuesto (`docs/sustento_parametros.md`); las métricas miden el método, no el desempeño con acreditados reales | Angel | 19 de noviembre |
| Conectar el perfil del SNIIV a la microsimulación | Hecho el 22 de noviembre: notebooks 05 a 07 regenerados con el perfil nacional por año de origen. Opcional: usar el perfil por entidad (`cve_ent`) | Daniel | Cerrada |
| Confirmar en el DOF las reglas de 2026 no publicadas en notas | Definición de los grupos de pago inicial, cálculo de la quita y cómo se cobra el pago por encima de 30 % del sueldo | Daniela | 20 de noviembre |
| Cómo aplica FOVISSSTE el excedente cuando el 30 % del sueldo supera la obligación (¿a capital?) | Contrato o consulta directa; no se encontró en fuentes oficiales (1-dic-2026). El asistente lo trata como abono a capital y lo avisa | Daniela | Por confirmar |
| Monto real de las pensiones | Anuario estadístico del ISSSTE; es el supuesto con más efecto en el deterioro de pensionados | Daniela | 20 de noviembre |
| Modelo de lenguaje del chatbot | Decidido el 30 de noviembre: Nemotron 3.5 Bolt q4_k_xl local con Ollama. Pendiente: confirmar con Diego y el profesor de Cómputo Cognitivo, y revisar licencia y procedencia del empaquetado de TurinTech | Diego, con el profesor de Cómputo Cognitivo | Por confirmar |
| Cómo acotar la mora a CDMX | Decidido el 22 de noviembre: la ciudad es un segmento de la cartera simulada y la limitación se declara. Opcional: pedir por transparencia los beneficiarios por entidad para una primera comprobación local | Daniela | 18 de noviembre |
| Referencias exigidas por la rúbrica (Allen et al., 1998; Chandola et al., 2009; Brown et al., 2020) | Pedir la cita completa al profesor | Angel | 13 de noviembre |
