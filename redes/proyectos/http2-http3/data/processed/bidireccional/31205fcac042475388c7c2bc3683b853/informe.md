# Análisis del laboratorio HTTP/2 y HTTP/3

CSV de origen: `31205fcac042475388c7c2bc3683b853.csv`.
Mediciones válidas: 2 de 2 intentos.
Bridge IPv4 con degradación simétrica en ambos egresos. Retardo y pérdida por sentido. En las tablas, tasa 0 significa que no se configuró un límite en la cola.

Consulta `observaciones.csv` para ver cada valor individual y motivo de exclusión.
En `estadisticas.csv` se muestran medianas, cuartiles, IQR y recuentos válidos por condición y protocolo. El IQR requiere al menos dos mediciones válidas.
`comparaciones.csv` usa solo repeticiones válidas para ambos protocolos. Las diferencias pareadas son medianas de HTTP/3 menos HTTP/2 por repetición.

| Retardo (ms) | Pérdida (%) | Tasa (Mbit/s) | Pares válidos | Mediana H2 (ms) | Mediana H3 (ms) | Menor mediana observada |
| ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 40 | 1.0 | 0 | 1 | 2187.778 | 1121.100 | HTTP/3 |

Las diferencias son descriptivas para esta ejecución, estas implementaciones y este laboratorio local. Los resultados corresponden a la topología indicada arriba.

## Árbol de decisión exploratorio

Omitido por datos insuficientes. Hay 0 condiciones elegibles (0 con menor mediana HTTP/2 y 0 con HTTP/3). Se requieren al menos ocho condiciones sin empate, tres pares válidos por condición y dos condiciones por clase.
