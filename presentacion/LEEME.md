# Presentación ejecutiva «La Baticuenta» (`presentacion/`)

Presentación de 10 minutos para el coloquio (Producto 4). Es un resumen del informe: no forma parte de él.

## Cómo abrirla
Doble clic en `presentacion/index.html`. Abre en Chrome o Edge, sin internet ni instalar nada: las imágenes, los
videos (recorrido del dashboard y del asistente) y el guion van dentro del archivo (10.6 MB).

Los videos de las diapositivas 10 (dashboard) y 11 (asistente) tienen una versión para cada tema y cambian junto con él;
también están sueltos en `presentacion/videos/` y se regeneran con `scripts/videos_presentacion/`. El del asistente se
grabó sin Nemotron: el cálculo y el rechazo corren en vivo, y la respuesta sobre la ilusión de pago es la salida real de
Nemotron de la evaluación con GPU del 1 de diciembre, reproducida por `replay_ollama.py` y rotulada en el video como
«prueba registrada».

## Controles
| Tecla o botón | Acción |
|---|---|
| Flechas, «Siguiente» y «Anterior» | Cambiar de diapositiva |
| `F` o «Pantalla completa» | Pantalla completa |
| `T` o «Tema claro / Tema oscuro» | Cambia el tema; el claro se ve mejor al proyectar con luz en la sala. La elección se recuerda en ese navegador |
| `M` o «Secciones» | Índice de las 12 diapositivas |
| `N` o «Guion» | Notas del orador de la diapositiva |
| `Inicio` / `Fin` | Primera / última diapositiva |
| `Esc` | Cerrar el índice o el guion |

## Contenido y tiempos
| # | Diapositiva | Tiempo |
|---|---|---|
| 1 | Pagar y seguir debiendo | 0:00–0:35 |
| 2 | Imaginemos a Rosa (caso ilustrativo) | 0:35–1:15 |
| 3 | Dos relojes: UMA contra sueldo | 1:15–2:00 |
| 4 | Evidencia histórica: TFOVIS 14U | 2:00–2:45 |
| 5 | Construcción de la evidencia y alto rendimiento | 2:45–3:35 |
| 6 | Estado de la cartera | 3:35–4:20 |
| 7 | Alerta temprana | 4:20–5:15 |
| 8 | Huecos de atención | 5:15–5:55 |
| 9 | La propuesta | 5:55–7:00 |
| 10 | Dashboard (video) | 7:00–8:00 |
| 11 | Chatbot (video) | 8:00–9:15 |
| 12 | De reaccionar a prevenir | 9:15–9:40 |

Las cifras salen de los notebooks 03 a 07, de `data/processed/` y de `docs/hpc.md`; cada diapositiva cita su fuente al pie.
La diapositiva 9 muestra la alternativa B aplicada a todos los elegibles (costo de 8,399 mdp); el paquete que recomienda
el informe es focalizado y por etapas (capítulo 5).
