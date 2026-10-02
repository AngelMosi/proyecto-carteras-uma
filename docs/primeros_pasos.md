# Primeros pasos – Qué hacer HOY / esta semana

## Orden recomendado (no saltarse pasos)

### Día 1 (hoy)
1. **Reunión de kick-off** (60-90 min)
   - Revisar el Excel de plan de ejecución
   - Confirmar roles
   - Elegir canal de comunicación y día de reunión semanal (viernes)
   - Angel explica que es el único que aprueba cambios de alcance

2. **Crear el repositorio en GitHub**
   - Subir la carpeta `proyecto_carteras_uma` que ya está preparada
   - Invitar a los 4 integrantes
   - Cada quien clona el repo en su computadora

3. **Crear entorno virtual**
   ```bash
   python -m venv venv
   source venv/bin/activate   # Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

### Día 2
4. **Daniela**: Abrir el notebook `notebooks/01_carga_datos_oficiales.ipynb` y ejecutarlo.
   - Verificar que se genera el gráfico de la brecha SM-UMA
   - Guardar el CSV procesado

5. **Diego**: Empezar a buscar papers de credit scoring y SHAP (guardar referencias en Zotero o en `docs/`).

6. **Daniel**: Verificar que la estructura de carpetas y el `.gitignore` están correctos. Preparar el esqueleto del dashboard (archivo vacío de Streamlit).

7. **Angel**: Completar el documento `docs/plan_proyecto.md` con fechas reales y subir el Excel de cronograma a la carpeta `docs/`.

### Día 3-5
8. **Daniela**: Buscar reportes de cartera vencida de Infonavit (2025-2026) y datos de FOVISSSTE.
9. Empezar el EDA completo (notebook `02_eda_diagnostico.ipynb`).
10. Actualizar el estado de las tareas en el Excel (columna Estado).

## Fuentes prioritarias para datos (Daniela)
- UMA: https://www.inegi.org.mx/temas/uma/
- Salario mínimo: https://www.gob.mx/conasami
- FOVISSSTE datos abiertos: https://www.datos.gob.mx/dataset/creditos_otorgados_fovissste
- Reportes Infonavit: buscar “informe financiero Infonavit 2026” o “cartera vencida Infonavit”
- ENIGH / ENOE: sitio de INEGI

## Regla de oro
No avancen a modelado hasta tener el Producto 1 (Diagnóstico) cerrado y documentado.
