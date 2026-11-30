# Metodología del laboratorio

## Servidor y clientes

Caddy sirve `/payload.bin` por TCP/TLS para HTTP/2 y UDP/QUIC para HTTP/3. La imagen genera el archivo de 1 048 576 bytes a partir de ceros. Cada cliente solicita la representación sin compresión y comprueba el código HTTP 200, la longitud y el SHA-256 del cuerpo. La CLI entrega el certificado público de la CA interna de Caddy por la entrada estándar del contenedor cliente. Ambos clientes validan la cadena y el nombre `caddy` sin modificar el almacén del equipo. [HTTPS local en Caddy](https://caddyserver.com/docs/running#local-https-with-docker)

HTTPX permite leer `response.http_version` sobre la respuesta, incluso si negocia HTTP/1.1. aioquic confirma HTTP/3 leyendo el ALPN `h3` del evento de finalización del handshake QUIC. Un desacuerdo con el protocolo solicitado invalida ese intento. Si la conexión termina antes de confirmar el protocolo, el campo negociado queda vacío y se registra el error. [Versión HTTP en HTTPX](https://www.python-httpx.org/http2/#inspecting-the-http-version) · [API de aioquic](https://aioquic.readthedocs.io/en/latest/quic.html)

Cada intento abre una conexión nueva con TLS 1.3, hace un GET y descarga el cuerpo completo. El calentamiento se registra con fase `calentamiento` y repetición 0. Se barajan las condiciones y el orden del par en las repeticiones impares. Las pares invierten el orden de la anterior. La semilla del CSV permite repetir el orden de solicitudes. Las pérdidas de `netem` se sortean en el kernel de forma independiente.

## Dirección y comprobación de red

```text
Cliente Linux ── egreso con netem ──► Caddy
Cliente Linux ◄── retorno directo ─── Caddy
```

Dentro de la red bridge, el recolector resuelve la IPv4 de Caddy y consulta `ip -4 -j route get` para identificar la interfaz cliente. Aplica una cola `netem` en la raíz de esa interfaz. El retardo, la pérdida aleatoria y la tasa de 100 Mbit/s afectan el tráfico que sale del cliente, incluidas las solicitudes, los paquetes del handshake y los ACK de TCP o QUIC. Los datos de respuesta salen de Caddy por el camino de retorno sin esa cola. La tasa configurada corresponde al egreso del cliente y el caudal medido corresponde al cuerpo descargado. [Manual de tc-netem](https://man7.org/linux/man-pages/man8/tc-netem.8.html)

Antes y después de un intento, se relee la cola con `tc -j -s -d qdisc show`. Se comprueban el tipo, el identificador y los valores de retardo, pérdida y tasa. Para aceptar el intento se exige que aumente un contador de paquetes enviados o descartados. `netem_antes` y `netem_despues` conservan las instantáneas del kernel. Los contadores incluyen todo el tráfico de esa interfaz durante el intento. Esta evidencia verifica la configuración y el paso de tráfico por la cola. El retardo efectivo por paquete, la tasa de pérdida observada por protocolo y el RTT requerirían instrumentación adicional.

El recolector exige una cola inicial `noqueue` y utiliza `NET_ADMIN` únicamente en el contenedor cliente. Un bloque de limpieza elimina la cola y verifica que vuelve a `noqueue` al terminar cada condición, incluso ante una excepción o SIGTERM. El contenedor es desechable mediante `docker compose run --rm` y su espacio de red desaparece al eliminarlo.

### Si Docker Desktop rechaza netem

Un error de permisos indica que debes comprobar `NET_ADMIN` en el servicio `client` y que el contexto apunta al motor Linux. Un error como `Specified qdisc kind is unknown` puede indicar que el kernel de Docker Desktop no ofrece `sch_netem`. Si falla la lectura de opciones o los contadores, el recolector invalida el intento o interrumpe esa ejecución.

La alternativa reproducible es usar una máquina o VM Ubuntu 24.04 con Docker Engine y el complemento Compose, ejecutar `sudo modprobe sch_netem` en el Linux que hospeda Docker y repetir los mismos comandos desde la misma revisión del proyecto. Crea el entorno con `python3.12 -m venv .venv` y actívalo con `source .venv/bin/activate`. Verifica la evidencia de la cola en el CSV de esa ejecución. En Windows, el tráfico de la prueba circula entre contenedores y los puertos publicados son independientes de ese recorrido.

## Métricas y análisis

- **TTFB (ms).** Tiempo desde que el cliente inicia la operación con una conexión nueva hasta que la biblioteca entrega los encabezados finales. Es una aproximación de aplicación al primer byte e incluye DNS y el establecimiento de la conexión. La lectura de encabezados incluye el trabajo de la biblioteca.
- **Duración (ms).** Tiempo hasta recibir el cuerpo completo. Incluye el procesamiento incremental del cuerpo y excluye el cierre de la conexión. Se mide con reloj monotónico.
- **Caudal útil (Mbit/s).** Bits del cuerpo recibido divididos por la duración total en segundos y por un millón. Incluye el coste temporal de establecer la conexión.

El CSV conserva todos los intentos, el orden, las marcas temporales en UTC y el resultado. El análisis excluye los calentamientos y las mediciones fallidas, con negociación incorrecta o con `netem` sin verificar. Para cada protocolo y condición calcula la mediana, Q1 y Q3 inclusivos e IQR (`Q3 − Q1`). Con una sola observación válida informa la mediana y deja vacía la dispersión. Los gráficos muestran los valores individuales, la mediana y el intervalo intercuartílico.

La comparación pareada usa únicamente repeticiones en que ambos protocolos son válidos. Informa las medianas de duración de cada protocolo y la mediana de las diferencias por par para cada métrica. Lee esos resultados junto con los recuentos de fallos, ya que las exclusiones pueden cambiar las comparaciones. Las conclusiones se limitan a estas implementaciones, a conexiones nuevas, a una descarga por conexión y a esta topología local. La biblioteca, el control de congestión, la CPU, la virtualización y el almacenamiento en caché pueden contribuir a las diferencias observadas.

El árbol opcional usa un registro por condición con al menos tres pares válidos. Su etiqueta es el protocolo con menor mediana de duración entre los pares. Se excluyen empates y se piden al menos ocho condiciones elegibles y dos condiciones por clase. Se evalúa con una condición completa reservada por partición y se informa la exactitud balanceada. El árbol final, de profundidad máxima 2, se ajusta con todas las condiciones elegibles y se presenta como descripción exploratoria del laboratorio. Con la matriz predeterminada se omite por falta de condiciones.
