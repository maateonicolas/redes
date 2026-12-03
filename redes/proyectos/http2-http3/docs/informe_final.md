# Rendimiento de HTTP/2 y HTTP/3 con retardo y pérdida bidireccionales

## Objetivo y pregunta

Comparar HTTP/2 y HTTP/3 al descargar el mismo archivo de 1 MiB desde Caddy. ¿Cómo cambian el tiempo hasta el primer byte (TTFB), la duración total y el caudal útil cuando el retardo y la pérdida afectan la ida y la vuelta?

## Diseño y conceptos del curso

Cliente y Caddy comparten una red bridge IPv4. HTTP/2 usa TCP y TLS. HTTP/3 usa QUIC sobre UDP con TLS integrado. Cada intento establece una conexión nueva y verifica el protocolo negociado y el contenido recibido. El retardo y la pérdida se aplican al egreso del cliente hacia Caddy y al egreso de Caddy hacia el cliente. Con 40 ms por sentido, el RTT aumenta nominalmente unos 80 ms sobre la latencia base. La pérdida aleatoria se configura de forma independiente en cada cola y el 1 % representa la probabilidad configurada por egreso.

Se cruzaron 0 y 40 ms con 0 % y 1 %. Se planificaron diez pares medidos y un par de calentamiento por condición. El orden se alternó con semilla 42 y el análisis excluyó calentamientos e intentos inválidos. La referencia de 0 ms y 0 % usa `noqueue` en ambas interfaces. La matriz usa el enlace sin límite artificial de tasa.

El diseño relaciona encapsulación y transporte con lo observado en aplicación. Los handshakes, los ACK, la recuperación ante pérdida y el control de congestión pueden afectar las métricas. El TTFB aproxima el tiempo hasta recibir las cabeceras finales e incluye el establecimiento de conexión. El caudal útil se calcula con los bits del cuerpo y la duración completa. Este diseño compara las dos pilas utilizadas y no separa experimentalmente la contribución de cada mecanismo. [Metodología y definiciones](metodologia.md)

## Comprobación inicial

El piloto de 40 ms y 1 % por sentido aportó un par válido y dos calentamientos. El CSV confirma HTTP/2 con ALPN `h2` y HTTP/3 con `h3`, `eth0` en ambos extremos, las cuatro instantáneas por intento y el aumento de contadores. Su registro muestra dos restauraciones a `noqueue`. No contiene un listado posterior de contenedores. Una repetición permite comprobar el funcionamiento y deja el IQR sin estimar. El piloto se mantiene separado de la matriz. [CSV del piloto](../data/raw/bidireccional/31205fcac042475388c7c2bc3683b853.csv) · [Registro](../entrega/evidencias/verificacion-netem.txt)

## Resultados de la matriz

La ejecución `6137508388c64557a4c51fa2d291cc2d` produjo 80 mediciones válidas y ocho calentamientos. Hubo diez pares válidos por condición y cero intentos fallidos. En todas las filas, el protocolo negociado coincidió con el solicitado, `netem_verificado` fue `si`, y las cuatro instantáneas confirmaron las opciones y actividad en ambos egresos `eth0`. La referencia conservó `noqueue` y registró incrementos TX.

| Retardo por sentido | Pérdida por sentido | Protocolo | TTFB mediano (ms) | Duración mediana (ms) | IQR de duración (ms) | Caudal mediano (Mbit/s) |
| ---: | ---: | --- | ---: | ---: | ---: | ---: |
| 0 ms | 0 % | HTTP/2 | 20,07 | 29,20 | 0,99 | 287,26 |
| 0 ms | 0 % | HTTP/3 | 8,88 | 46,16 | 7,04 | 181,74 |
| 0 ms | 1 % | HTTP/2 | 20,25 | 28,30 | 1,43 | 296,42 |
| 0 ms | 1 % | HTTP/3 | 9,12 | 46,98 | 13,16 | 178,63 |
| 40 ms | 0 % | HTTP/2 | 260,99 | 745,33 | 58,03 | 11,25 |
| 40 ms | 0 % | HTTP/3 | 169,89 | 554,42 | 2,01 | 15,13 |
| 40 ms | 1 % | HTTP/2 | 261,12 | 1424,89 | 866,04 | 5,89 |
| 40 ms | 1 % | HTTP/3 | 170,16 | 1166,44 | 654,80 | 7,19 |

[CSV original](../data/raw/bidireccional/6137508388c64557a4c51fa2d291cc2d.csv) · [Estadísticas completas](../data/processed/bidireccional/6137508388c64557a4c51fa2d291cc2d/estadisticas.csv) · [Comparaciones pareadas](../data/processed/bidireccional/6137508388c64557a4c51fa2d291cc2d/comparaciones.csv)

![TTFB por condición](../results/figures/bidireccional/6137508388c64557a4c51fa2d291cc2d/ttfb_ms.png)

![Duración total por condición](../results/figures/bidireccional/6137508388c64557a4c51fa2d291cc2d/duracion_ms.png)

![Caudal útil por condición](../results/figures/bidireccional/6137508388c64557a4c51fa2d291cc2d/caudal_mbps.png)

## Interpretación y conclusiones

Con 0 ms configurados, HTTP/3 entregó las cabeceras unos 11 ms antes en mediana pareada, mientras que HTTP/2 completó la descarga entre 17,7 y 19,1 ms antes y alcanzó mayor caudal útil. Con 40 ms por sentido, HTTP/3 entregó las cabeceras unos 91 ms antes, completó antes la descarga y alcanzó mayor caudal en ambos niveles de pérdida.

Con 40 ms, subir la pérdida de 0 % a 1 % coincidió con un aumento de la duración mediana de 745,33 a 1424,89 ms en HTTP/2 y de 554,42 a 1166,44 ms en HTTP/3. Los IQR también aumentaron, hasta 866,04 y 654,80 ms, respectivamente. Con 0 ms, las medianas cambiaron poco. El contraste con 40 ms y 1 % muestra por qué conviene conservar los valores individuales. La mediana de la diferencia por repetición y la diferencia entre las dos medianas de grupo pueden tener magnitudes distintas.

El registro de terminal mostró seis restauraciones, dos por cada escenario degradado. Después de medir, `tc` confirmó `noqueue` en `eth0` de Caddy y el listado de Compose mostró únicamente el servidor. Tras `detener`, el listado quedó vacío. [Registro de la matriz](../entrega/evidencias/matriz.txt) · [Auditoría de los CSV](../entrega/evidencias/auditoria_matriz.txt)

## Limitaciones, alcance y recomendaciones

- Los resultados describen esta red local, este servidor, las bibliotecas utilizadas, conexiones nuevas y un archivo de 1 MiB. El tamaño, el control de congestión, la CPU y la virtualización pueden cambiar el patrón.
- Los contadores incluyen tráfico de interfaz y corroboran actividad de egreso. Para estimar el RTT y las pérdidas efectivas por flujo, conviene capturar el tráfico en ambos extremos y registrar versiones del motor, kernel y bibliotecas.
- Conviene repetir la matriz en sesiones independientes y variar tamaño de archivo y reutilización de conexiones como factores separados. Cuatro condiciones son insuficientes para validar rigurosamente un árbol de decisión. Las repeticiones de cada condición no amplían esa cobertura.
- Las dos ejecuciones históricas usaron degradación solo en el egreso del cliente y un límite de 100 Mbit/s. Se conservaron fuera del conjunto bidireccional.

## Correspondencia con los materiales académicos

La propuesta disponible es [PROMPT_CODEX.md](../PROMPT_CODEX.md). Este informe documenta la pregunta, el diseño experimental, la verificación de transporte y de colas, las estadísticas descriptivas, la interpretación y la reproducción. No se encontró una rúbrica específica de este proyecto en el repositorio, así que no se han asignado criterios ni puntajes oficiales.
