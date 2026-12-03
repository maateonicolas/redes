# Análisis del laboratorio HTTP/2 y HTTP/3

CSV de origen: `6137508388c64557a4c51fa2d291cc2d.csv`.
Mediciones válidas: 80 de 80 intentos.
Bridge IPv4 con degradación simétrica en ambos egresos. Retardo y pérdida por sentido. En las tablas, tasa 0 significa que no se configuró un límite en la cola.

Consulta `observaciones.csv` para ver cada valor individual y motivo de exclusión.
En `estadisticas.csv` se muestran medianas, cuartiles, IQR y recuentos válidos por condición y protocolo. El IQR requiere al menos dos mediciones válidas.
`comparaciones.csv` usa solo repeticiones válidas para ambos protocolos. Las diferencias pareadas son medianas de HTTP/3 menos HTTP/2 por repetición.

| Retardo (ms) | Pérdida (%) | Tasa (Mbit/s) | Pares válidos | Mediana H2 (ms) | Mediana H3 (ms) | Menor mediana observada |
| ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 0 | 0.0 | 0 | 10 | 29.202 | 46.159 | HTTP/2 |
| 0 | 1.0 | 0 | 10 | 28.304 | 46.980 | HTTP/2 |
| 40 | 0.0 | 0 | 10 | 745.331 | 554.416 | HTTP/3 |
| 40 | 1.0 | 0 | 10 | 1424.895 | 1166.439 | HTTP/3 |

Las diferencias son descriptivas para esta ejecución, estas implementaciones y este laboratorio local. Los resultados corresponden a la topología indicada arriba.

## Árbol de decisión exploratorio

Omitido por datos insuficientes. Hay 4 condiciones elegibles (2 con menor mediana HTTP/2 y 2 con HTTP/3). Se requieren al menos ocho condiciones sin empate, tres pares válidos por condición y dos condiciones por clase.
