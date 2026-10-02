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

## Objetivo del MVP (8 semanas)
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
│   └── synthetic/    # Dataset sintético (si se genera)
├── notebooks/        # Jupyter notebooks por fase
├── src/              # Código reutilizable (funciones, pipelines)
├── dashboard/        # Código del dashboard (Streamlit/Dash)
├── docs/             # Documentación del proyecto
├── reports/          # Informes y entregables
└── figures/          # Gráficos exportados
```

## Cómo empezar
1. Clonar / descargar este repositorio
2. Crear entorno virtual e instalar dependencias (`requirements.txt`)
3. Seguir el plan en `docs/plan_proyecto.md` y el Excel de cronograma
4. Actualizar el estado de las tareas cada viernes

## Entregables principales
- Producto 1: Diagnóstico basado en datos
- Producto 2: Modelo analítico y escenarios
- Producto 3: Propuesta de intervención
- Producto 4: Dashboard + presentación ejecutiva
- Repositorio completo como evidencia transversal
