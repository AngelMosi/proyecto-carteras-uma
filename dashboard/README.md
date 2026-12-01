# La Baticuenta | Centro de inteligencia hipotecaria

Dashboard ejecutivo del proyecto de créditos hipotecarios en UMA (FOVISSSTE como caso de estudio). Conserva el diseño aprobado de la versión D: seis pantallas, sin scrolling, menú lateral sin numeración, paleta azul grisácea/dorada, filtros cruzados, desglose por grupos, animaciones, exportación CSV y restablecimiento.

## Instalación

Copia esta carpeta completa `dashboard/` en la raíz de tu repositorio, al mismo nivel que `src/`, `notebooks/` y `data/`. No reemplaces las carpetas existentes. Abre `dashboard/index.html` con un navegador para ver la instantánea aprobada sin instalar nada.

Desde una terminal de VS Code situada en la raíz del proyecto (Windows):

```powershell
py -m pip install -r dashboard/requirements.txt
py dashboard/generar_dashboard.py
```

En macOS/Linux, sustituye `py` por `python3` (o `python` en tu entorno virtual). Si utilizas el mismo entorno Python que los notebooks, quizás ya tengas las dependencias instaladas.

Abre `dashboard/index.html` y recarga con Ctrl+R si estaba abierto. F11 activa pantalla completa. El HTML incorpora sus datos, CSS y JavaScript; no requiere servidor, Python ni Internet al visualizarlo.

## Qué contiene la carpeta

| Archivo | Función |
|---|---|
| `generar_dashboard.py` | Lee los resultados del proyecto, construye agregados e inserta JSON en la plantilla. |
| `plantilla.html` | Diseño, estilos, gráficos SVG, controles y lógica JavaScript de la versión D. No abrir directamente: tiene marcadores para los datos. |
| `index.html` | Único HTML final de visualización, generado. No editar a mano; se reemplaza al regenerar. |
| `snapshot_D.json` y `snapshot_annualCNSF.json` | Agregados históricos incorporados en la versión D aprobada. Solo se usan en modo instantánea. No son datos actualizados. |
| `requirements.txt` | Dependencias Python del generador, no de todo el proyecto. |
| `FUENTES.md` | Rutas, columnas y procedencia de cada sección. |
| `GUION.md` | Storytelling y demostración ejecutiva. |
| `test_dashboard.py` | Pruebas básicas de generación y protección contra sobrescritura por datos ausentes. |

## Actualizar el dashboard

1. Actualiza las bases en su ubicación original. No cambies encabezados ni estructura sin adaptar el código.
2. Ejecuta los notebooks afectados. Si cambian los datos de la microsimulación, ejecuta primero 05, después 06 y 07. Si cambia TFOVIS, actualiza también 03, 04 y 05–07. Si cambian solamente los archivos de resultados, puedes pasar al siguiente paso.
3. Cuando los notebooks hayan terminado, ejecuta `py dashboard/generar_dashboard.py`.
4. Recarga `index.html` en el navegador. El rótulo superior indica «Resultados de archivos locales» y su tooltip muestra la fecha de construcción.

El generador **no descarga datos, no ejecuta notebooks, no reentrena el modelo y no calcula nuevas intervenciones de cartera**. Los selectores exploran resultados ya calculados. La actualización depende de que los resultados de los notebooks correspondan a la misma corrida y versión de fuentes. La vigilancia de cambios no garantiza coherencia entre archivos de varias corridas: es mejor generar después de completar todos los notebooks necesarios.

### Actualización local al guardar archivos (opcional)

```powershell
py dashboard/generar_dashboard.py --watch
```

Mientras esta terminal permanezca abierta, se revisan cambios en CSV, JSON y archivos comprimidos de `data/raw`, `data/processed` y `data/synthetic`, además de la plantilla. Si los archivos se estabilizan, se regenera el HTML. Recarga el navegador manualmente; las pestañas abiertas no se recargan solas. Detén el proceso con Ctrl+C. Si falta algún archivo o ocurre un error, se conserva el último HTML válido. No se sustituye ningún dato ausente por cifras antiguas en el modo normal.

### Reproducir únicamente la versión aprobada D

```powershell
py dashboard/generar_dashboard.py --snapshot
```

Usa los JSON incluidos (no lee el repositorio ni actualiza cifras). El rótulo muestra «Instantánea aprobada · D». No requiere pandas ni numpy. Sirve para reproducir el diseño y probar la navegación cuando aún no están todos los archivos.

### Rutas alternativas

```powershell
py dashboard/generar_dashboard.py --root "C:\ruta\al\proyecto" --output dashboard/index.html
```

El parámetro `--root` identifica la carpeta que contiene `data/`. `--output` permite elegir otra ubicación del HTML. Los archivos de entrada esperados están en `FUENTES.md`.

## Git

Revisa los cambios antes de subirlos:

```powershell
git status
git add dashboard/
git diff --cached --stat
git commit -m "Agrega dashboard interactivo de riesgo hipotecario"
```

Si se autoriza publicarlo, el HTML contiene solo los agregados previstos, pero deben revisarse antes de hacer público el repositorio. No publiques bases individuales, identificadores, ni modelos o archivos financieros privados. No se incluyen los CSV originales ni las filas sintéticas en este paquete. `index.html` puede versionarse para que todos abran la misma versión sin ejecutar Python. Los JSON de instantánea también son agregados.

## Alcance y pruebas

- Se conserva el periodo y esquema de los notebooks existentes (CNSF 2015–2024; índices 2016–2026; simulación nacional 2007–2025, corte octubre 2026). Si el proyecto cambia de periodo o añade programas/modelos, revisar explícitamente la plantilla, etiquetas y orden de tablas.
- El contexto en modo archivos se calcula desde los índices de junio del notebook 05; la inflación usa diciembre contra diciembre del año anterior. Puede variar ligeramente respecto a la tabla anual del notebook 02.
- El costo de los programas se explora con inflación del 3%, 4% o 7%; los demás impactos se muestran para el escenario base del 4%, rotulado como tal. Los programas tienen distintos grupos elegibles y sus costos no se suman.
- El desglose de cartera conserva la selección independiente por situación laboral, territorio o año de origen; no cruza dimensiones simultáneamente. Los conteos por cohorte se añaden al regenerar desde la base sintética; la instantánea no los tenía.
- La cifra de créditos sin cobertura en CDMX requiere un archivo agregado adicional (opcional, ver FUENTES.md). Sin él se muestra N/D en modo actualizado; no se utiliza la cifra antigua.
- Se revisó la sintaxis y se probaron navegación, pestañas, selección, restablecimiento y exportación en Chromium a 1024×600, 1366×768 y 1920×1080. También se probó el flujo de generación con las bases CNSF/INPC disponibles y archivos de prueba de los esquemas procesados. Falta ejecutar la regeneración contra el repositorio completo para validar los datos finales. Los datos de prueba no se distribuyen.
- Prueba básica local: `py -m unittest discover -s dashboard -p test_dashboard.py`.

Los indicadores predictivos y los resultados de programas son estimaciones basadas en datos sintéticos, no desempeño validado en personas reales. FOVISSSTE es el caso de estudio; no extrapolar automáticamente a INVI o Infonavit. El costo institucional estimado no es un presupuesto aprobado ni determina por sí solo la fuente de financiamiento.
