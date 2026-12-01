# Cómo ejecutar el proyecto

1. Clonar el repositorio.
2. Crear el entorno e instalar dependencias:
   ```bash
   python -m venv venv
   source venv/bin/activate   # Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```
3. Abrir Jupyter desde la carpeta `notebooks/` y ejecutar en orden:
   - `01_diagnostico_brecha_SM_UMA.ipynb`
   - `02_eda_sector_asegurador.ipynb`
   - `03_tfovis_14U_ilusion_de_pago.ipynb`
   - `04_simulador_reestructura.ipynb`
   - `05_microsimulacion_fovissste.ipynb` (genera la cartera; menos de un minuto)
   - `06_modelos_incumplimiento.ipynb` (tarda unos tres minutos)
   - `07_programas_oficiales.ipynb` (menos de un minuto)
   - `08_informe_crisis_modelo.ipynb` (informe de crisis de Analítica; unos dos minutos)

Los datos necesarios ya están en `data/raw/` y `data/processed/`. El único archivo que no se versiona es `historico_estado_municipio.csv` (355 MB); quien lo necesite lo copia a `data/raw/` desde el Drive del equipo.

`archivo/` guarda versiones anteriores: la exploración inicial de Colab (00) y la versión 1 de la cartera sintética y los modelos (05 y 06). Se conservan como evidencia; no se citan.

Los notebooks 05 a 08 se generan con `scripts/construir_notebook_0X.py`. Para cambiar su texto o su código, se edita el script y se vuelve a generar; así la fuente queda versionada.

## Descarga del SNIIV y pruebas de rendimiento

4. Bajar el perfil de créditos FOVISSSTE (requiere internet; tarda menos de un minuto para CDMX):
   ```bash
   python -m src.descarga_sniiv --benchmark
   ```
   Deja tres tablas y la bitácora en `data/raw/sniiv/`, y los tiempos en `data/processed/hpc_descarga_benchmark.csv`. Después hay que volver a correr los notebooks 05 a 07: la microsimulación toma en automático el perfil del SNIIV en lugar del provisional.
5. Prueba de cómputo paralelo (sin internet):
   ```bash
   python -m src.hpc_cpu
   ```
6. Pruebas automáticas (159, no necesitan internet ni el modelo de lenguaje): `python -m pytest -q`

## Dashboard y asistente

7. Dashboard: abrir `dashboard/index.html` en el navegador. Para actualizarlo después de correr los notebooks: `python dashboard/generar_dashboard.py` (ver `dashboard/README.md`).
8. Página «Mi crédito» y asistente: instalar Ollama y el modelo como indica `asistente/LEEME.md`, y luego `python -m uvicorn asistente.app:app --port 8001` (abrir http://127.0.0.1:8001). Evaluación: `python -m asistente.evaluar`; prueba de alto rendimiento: `docs/hpc.md`, prueba 3.

## Reglas del equipo
- Las cifras del documento y del dashboard salen solo de los notebooks 01 a 08 y de `data/processed/`.
- En los archivos 51 a 54 siempre se suma `numero_creditos`; no se cuentan filas.
- Todo hallazgo de calidad se anota en `docs/bitacora_calidad.md` y toda decisión en `docs/decisiones.md`.
