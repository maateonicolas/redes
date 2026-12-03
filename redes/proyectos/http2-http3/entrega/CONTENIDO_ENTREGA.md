# Contenido de la entrega

Abre `README.md` en la raíz del proyecto extraído. Usa Python 3.12 y Docker Compose con contenedores Linux. La primera construcción descarga imágenes y dependencias.

| Ruta dentro del paquete | Contenido |
| --- | --- |
| `README.md`, `PROMPT_CODEX.md` | Guía de reproducción y propuesta disponible. |
| `docs/metodologia.md`, `docs/informe_final.md` | Diseño, evidencia, análisis y alcance. |
| `compose.yaml`, `docker/`, `.dockerignore`, `pyproject.toml`, `src/`, `tests/` | Topología, servidor, cliente, análisis, instalación y pruebas. |
| `data/raw/bidireccional/` | CSV de la matriz y del piloto, identificados por UUID. |
| `data/processed/bidireccional/` | Observaciones, estadísticas, comparaciones pareadas e informe generado por ejecución. |
| `results/figures/bidireccional/` | Figuras de TTFB, duración total y caudal útil por ejecución. |
| `entrega/evidencias/` | Registros de arranque, medición, cierre y auditorías. |
| `entrega/verificar_mediciones.py` | Auditoría de cobertura, negociación, opciones de las dos colas y contadores por intento. |
| `entrega/diapositivas/Proyecto_HTTP2_vs_HTTP3.pptx` | Presentación editable de 12 láminas con notas del expositor y gráficos vinculados a sus tablas de datos. |
| `entrega/diapositivas/Proyecto_HTTP2_vs_HTTP3.pdf` | Copia de proyección de las doce láminas, generada a partir de la vista renderizada. |

Desde la carpeta extraída, instala el paquete con `python -m pip install -e .`. Ejecuta `http23lab iniciar`, luego `http23lab medir --retardo 0 40 --perdida 0 1 --repeticiones 10 --semilla 42`, y termina con `http23lab detener`. Audita el CSV nuevo con `python entrega/verificar_mediciones.py data/raw/bidireccional/UUID.csv` y genera tablas y figuras con `http23lab analizar data/raw/bidireccional/UUID.csv`. Sustituye `UUID` por el identificador impreso al medir.

La matriz principal es `6137508388c64557a4c51fa2d291cc2d`. El piloto es `31205fcac042475388c7c2bc3683b853` y su auditoría usa `--piloto`. Los CSV históricos unidireccionales permanecen en el repositorio y quedan fuera del paquete bidireccional.
