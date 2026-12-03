# Asistente «Mi crédito FOVISSSTE» (`asistente/`)

Página web y asistente para personas con un crédito FOVISSSTE indexado a UMA, o que van a solicitar uno.
Es el componente de **Cómputo Cognitivo** del proyecto (PLN). Vive fuera de `dashboard/`, que es el Producto 4 y lo
desarrolla otra integrante.

Usa el motor del repositorio (`src/simulador.py`, `src/microsim.py`, `src/programas.py`) y sus datos
(`data/external`, `data/processed`, `data/chatbot/corpus`).

## Cómo funciona

```
Tu computadora
├── Ollama (programa)  ──  Nemotron 3.5 Bolt q4_k_xl (modelo, ~5 GB, lo guarda Ollama)
└── Repositorio
      └── asistente/  ──pregunta──▶  Ollama  ──respuesta──▶  página
```

Cada pregunta pasa por estos filtros, en orden:
1. **Charla** (hola, gracias): respuesta fija, sin modelo.
2. **Cálculo** (`chat/calculo_texto.py`): si la pregunta trae números (saldo, pago, sueldo, año, plazo), los **extrae del
   texto** y calcula con el motor del proyecto. Sin modelo: el resultado es exacto y repetible.
3. **Fuentes** (`chat/rag.py`): busca en el corpus (`data/chatbot/corpus/*.md`) con BM25. Si encuentra fragmentos
   relevantes, el modelo redacta la respuesta **solo con ellos** y cita la sección.
4. **Razonado**: la pregunta es del tema pero no está escrita tal cual; el modelo combina fragmentos relacionados.
   Solo entra si los fragmentos cubren al menos 30 % de la pregunta.
5. **Explicación general**: conceptos básicos de finanzas que no están en el corpus, marcados como tales. Nunca para
   cifras o reglas de FOVISSSTE, UMA, bancos o programas.
6. **Rechazo**: lo demás. No se llama al modelo.

## Instalación (una sola vez, en Windows)

1. Instala Ollama desde https://ollama.com y ábrelo (queda un ícono junto al reloj).
2. Descarga el modelo en la terminal de VS Code:
   ```
   ollama pull turintech/nemotron-3.5-bolt-e4b-artemis:q4_k_xl
   ```
3. Comprueba que responde:
   ```
   ollama run turintech/nemotron-3.5-bolt-e4b-artemis:q4_k_xl "Hola, ¿qué es una hipoteca?"
   ```
4. Instala las dependencias del proyecto (desde la raíz del repositorio):
   ```
   python -m venv .venv
   .venv\Scripts\Activate.ps1        # si PowerShell lo bloquea: Set-ExecutionPolicy -Scope Process Bypass
   pip install -r requirements.txt
   ```

No hace falta un `.env`: sin él, el asistente usa Ollama con el modelo q4_k_xl. Para cambiar algo, copia
`asistente\.env.example` como `asistente\.env`.

## Uso

```
python -m asistente.probar                       # prueba rápida: una pregunta del tema y una ajena
python -m uvicorn asistente.app:app --port 8001  # abre http://127.0.0.1:8001
```
Atajos para la demostración: `/#tengo-activo`, `/#tengo-pensionado`, `/#solicitar`, `/#asistente`.

El botón «Tema claro / Tema oscuro» (arriba a la derecha) cambia los colores para proyectar con luz en la sala; los estilos del tema claro están en `static/tema-claro.css` y la elección se recuerda en el navegador.

## Evaluación (banco de preguntas)

`asistente/evaluacion/banco_preguntas.csv` tiene 42 preguntas con lo que se espera de cada una: temas del corpus,
razonadas, cálculos, charla, conceptos generales, preguntas ajenas, intentos de manipulación y datos personales. Se
puede abrir y ampliar en Excel.

```
python -m asistente.evaluar                      # evalúa el modelo del .env (por defecto q4_k_xl)
python -m asistente.evaluar --modelos turintech/nemotron-3.5-bolt-e4b-artemis:q4_k_xl,turintech/nemotron-3.5-bolt-e4b-artemis:q3_k_xl
python -m asistente.evaluar --hilos 1,4          # concurrencia (Cómputo de Alto Rendimiento)
python -m asistente.evaluar --sin-modelo         # solo revisa las rutas, sin Ollama
```

Cada corrida deja en `asistente/evaluacion/resultados/` un `.csv` (pregunta por pregunta, con la respuesta) y un `.md`
(resumen): ruta correcta, contenido correcto, rechazos, **cifras que no vienen de las fuentes**, errores, segundos por
respuesta, preguntas por minuto y memoria del modelo (GPU y total).

### Prueba de Cómputo de Alto Rendimiento (componente cognitivo)

Mide cuánto acelera el asistente con la GPU y con varias preguntas a la vez. Se hacen dos corridas, cada una con su
etiqueta (va en el nombre del archivo de resultados):

1. **GPU, 1 y 4 preguntas simultáneas.** Cierra Ollama (clic derecho en la llamita junto al reloj → *Quit Ollama*).
   En una ventana de PowerShell, déjalo corriendo con cuatro solicitudes en paralelo:
   ```
   $env:OLLAMA_NUM_PARALLEL=4; ollama serve
   ```
   En la terminal de VS Code:
   ```
   python -m asistente.evaluar --hilos 1,4 --etiqueta gpu
   ```
   Mientras corre, en otra terminal `ollama ps` muestra cuánto del modelo está en la GPU (columna PROCESSOR).
2. **Solo procesador, para comparar.** Apagar la GPU con `CUDA_VISIBLE_DEVICES` **no funciona en Windows** (el modelo
   sigue en la GPU). Lo que sí funciona es crear una copia del modelo que no use la GPU (`num_gpu 0`). Con
   `ollama serve` todavía abierto, en la terminal de VS Code:
   ```
   Set-Content -Path Modelfile-cpu -Value "FROM turintech/nemotron-3.5-bolt-e4b-artemis:q4_k_xl`nPARAMETER num_gpu 0"
   ollama create nemotron-cpu -f Modelfile-cpu
   python -m asistente.evaluar --hilos 1,4 --etiqueta solo-cpu --modelos nemotron-cpu
   ```
   Mientras corre, `ollama ps` debe decir **100% CPU**. Es lenta (unos 17 minutos en total).
3. Al terminar: `ollama rm nemotron-cpu`, borra `Modelfile-cpu`, cierra `ollama serve` (Ctrl + C) y vuelve a abrir
   Ollama normal. Los cuatro resultados quedan en `asistente/evaluacion/resultados/` (`..._1h_gpu.md`, `..._4h_gpu.md`,
   `..._1h_solo-cpu.md`, `..._4h_solo-cpu.md`).
4. `python scripts/hpc_asistente.py` arma la tabla y la gráfica de la comparación. Resultados e interpretación:
   `docs/hpc.md`, prueba 3 (con GPU y cuatro a la vez, 9.5 veces más rápido que solo con procesador).

## Privacidad

- Con Ollama, las preguntas escritas no salen de la computadora.
- La voz (🎤) usa el reconocimiento del navegador (Chrome/Edge), que **sí** envía el audio a su servicio. Para
  privacidad total, escribe.
- La herramienta no guarda nada en una base de datos. Aun así, no escribas nombre, RFC, CURP ni número de crédito.
- El modelo es un empaquetado de terceros (TurinTech) del Nemotron 3.5 Bolt E4B de NVIDIA: revisar su licencia y
  procedencia antes de la entrega (pendiente para Ciberseguridad).

## Pruebas
`python -m pytest -q` (todas las del repositorio; las del asistente son `tests/test_asistente_*.py` y no usan ningún modelo).

## Supuestos y datos por confirmar
- Tabla de amortización (regla de FOVISSSTE: descuento = 30 % del sueldo o pensión de cada momento; obligación fija en UMA
  desde el origen). Antes de calcular, el chat pregunta: año de inicio, monto o sueldo de entonces (mejor los dos), y sueldo
  de hoy o pensión y año de pensión. Lo que falte se estima y se declara: monto ↔ sueldo de entonces con la regla del 30 %
  (supone que prestaron el máximo); sueldo +6.4 % al año desde 2017 (o el crecimiento real si se dan sueldo de entonces y
  de hoy); pensión = 80 % del último sueldo y sube con la UMA; aportación de la dependencia de 3.2 % del sueldo mientras
  trabaja; unidad = salario mínimo 2007-2015 y UMA 2016-2026; tasa real 4 %; el excedente se abona a capital (sin confirmar).
- Por verificar en fuentes oficiales: texto del DOF del Acuerdo 16.1394.2026, programa 2027, tasa del crédito en UMA
  (2-6 % frente a 4-6 %), datos de pensionados, tasa de 8-11 % en pesos (solo prensa), requisitos de liquidación
  anticipada, cómo aplica FOVISSSTE el excedente de pago.
