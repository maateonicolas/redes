# Análisis del laboratorio HTTP/2 y HTTP/3

CSV de origen: `6da84dcf1d9d4f2fa83d2f3ebcc390f8.csv`.
Mediciones válidas: 80 de 80 intentos.

Consulta `observaciones.csv` para ver cada valor individual y motivo de exclusión.
En `estadisticas.csv` se muestran medianas, cuartiles, IQR y recuentos válidos por condición y protocolo. El IQR requiere al menos dos mediciones válidas.
`comparaciones.csv` usa solo repeticiones válidas para ambos protocolos. Las diferencias pareadas son medianas de HTTP/3 menos HTTP/2 por repetición.

| Retardo (ms) | Pérdida (%) | Tasa (Mbit/s) | Pares válidos | Mediana H2 (ms) | Mediana H3 (ms) | Menor mediana observada |
| ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 0 | 0.0 | 100 | 10 | 14.124 | 46.703 | HTTP/2 |
| 0 | 1.0 | 100 | 10 | 13.298 | 41.061 | HTTP/2 |
| 40 | 0.0 | 100 | 10 | 368.710 | 279.802 | HTTP/3 |
| 40 | 1.0 | 100 | 10 | 368.618 | 280.081 | HTTP/3 |

Las diferencias son descriptivas para esta ejecución, estas implementaciones y este laboratorio local con degradación unidireccional.

## Árbol de decisión exploratorio

Omitido. Para evaluarlo, añade `--arbol`.
