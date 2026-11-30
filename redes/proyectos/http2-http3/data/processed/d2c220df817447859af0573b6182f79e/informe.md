# Análisis del laboratorio HTTP/2 y HTTP/3

CSV de origen: `d2c220df817447859af0573b6182f79e.csv`.
Mediciones válidas: 80 de 80 intentos.

Consulta `observaciones.csv` para ver cada valor individual y motivo de exclusión.
En `estadisticas.csv` se muestran medianas, cuartiles, IQR y recuentos válidos por condición y protocolo. El IQR requiere al menos dos mediciones válidas.
`comparaciones.csv` usa solo repeticiones válidas para ambos protocolos. Las diferencias pareadas son medianas de HTTP/3 menos HTTP/2 por repetición.

| Retardo (ms) | Pérdida (%) | Tasa (Mbit/s) | Pares válidos | Mediana H2 (ms) | Mediana H3 (ms) | Menor mediana observada |
| ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 0 | 0.0 | 100 | 10 | 15.070 | 47.841 | HTTP/2 |
| 0 | 1.0 | 100 | 10 | 15.940 | 49.103 | HTTP/2 |
| 40 | 0.0 | 100 | 10 | 369.178 | 279.881 | HTTP/3 |
| 40 | 1.0 | 100 | 10 | 369.215 | 280.113 | HTTP/3 |

Las diferencias son descriptivas para esta ejecución, estas implementaciones y este laboratorio local con degradación unidireccional.

## Árbol de decisión exploratorio

Omitido. Para evaluarlo, añade `--arbol`.
