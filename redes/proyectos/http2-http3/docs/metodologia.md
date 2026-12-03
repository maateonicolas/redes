# Metodología del laboratorio

## Servidor y clientes

Caddy sirve `/payload.bin` por TCP/TLS para HTTP/2 y UDP/QUIC para HTTP/3. La imagen genera el archivo de 1 048 576 bytes a partir de ceros. Cada cliente solicita la representación sin compresión y comprueba el código HTTP 200, la longitud y el SHA-256 del cuerpo. La CLI entrega el certificado público de la CA interna de Caddy por la entrada estándar del contenedor cliente. Ambos clientes validan la cadena y el nombre `caddy` sin modificar el almacén del equipo. [HTTPS local en Caddy](https://caddyserver.com/docs/running#local-https-with-docker)

HTTPX permite leer `response.http_version` sobre la respuesta, incluso si negocia HTTP/1.1. aioquic confirma HTTP/3 leyendo el ALPN `h3` del evento de finalización del handshake QUIC. Un desacuerdo con el protocolo solicitado invalida ese intento. Si la conexión termina antes de confirmar el protocolo, el campo negociado queda vacío y se registra el error. [Versión HTTP en HTTPX](https://www.python-httpx.org/http2/#inspecting-the-http-version) · [API de aioquic](https://aioquic.readthedocs.io/en/latest/quic.html)

Cada intento abre una conexión nueva con TLS 1.3, hace un GET y descarga el cuerpo completo. El calentamiento se registra con fase `calentamiento` y repetición 0. Se barajan las condiciones y el orden del par en las repeticiones impares. Las pares invierten el orden de la anterior. La semilla del CSV permite repetir el orden de solicitudes. Las pérdidas de `netem` se sortean en el kernel de forma independiente.

## Dirección y comprobación de red

```text
Cliente ── egreso cliente ── bridge IPv4 ──► Caddy
Cliente ◄── bridge IPv4 ── egreso Caddy ─── Caddy
```

El controlador resuelve la IPv4 de Caddy desde el cliente y consulta `ip -4 -j route get` en los dos contenedores para detectar las interfaces hacia sus pares. Los escenarios degradados instalan `netem 23:` en los dos egresos, con retardo y pérdida iguales por sentido. Por ejemplo, con 40 ms configurados se añaden nominalmente 40 ms a un paquete en cada sentido y 80 ms a un viaje de ida y vuelta. Las colas se aplican al tráfico de interfaz, incluidos TCP, UDP/QUIC, handshakes y ACK. La referencia 0 ms y 0 % usa `noqueue` en ambos extremos. Se prescinde del límite artificial de 100 Mbit/s de la topología anterior en toda la matriz para mantener una referencia sin emulación y separar el efecto de retardo y pérdida del efecto de limitar la tasa. [Manual de tc-netem](https://man7.org/linux/man-pages/man8/tc-netem.8.html)

El CSV identifica el escenario, la topología, las IP, las interfaces y los parámetros aplicados por sentido. `tasa_mbit=0` indica ausencia de limitación configurada. Los campos `netem_antes` y `netem_despues` guardan la ida, y `netem_vuelta_antes` y `netem_vuelta_despues` guardan la vuelta. El controlador verifica ambas colas antes y después de cada intento y exige que aumenten los contadores en los dos sentidos. Para la referencia usa el contador TX de cada interfaz. Los contadores son de interfaz y pueden incluir tráfico ajeno al intento. La comprobación de salud de Caddy usa loopback. La evidencia confirma las opciones de cola y actividad en ambos egresos. Medir el RTT o la pérdida efectiva por protocolo requeriría una captura o instrumentación adicional. La segmentación y las optimizaciones del kernel también pueden afectar qué unidades procesa la cola.

Compose concede `NET_ADMIN` a ambos contenedores. El controlador ejecuta las operaciones `tc` desde el anfitrión mediante Docker. Los contextos de limpieza restauran y comprueban `noqueue` en ambos extremos al finalizar un escenario degradado, ante errores y al interrumpir normalmente con Ctrl+C. El cliente temporal usa un nombre fijo para impedir recolecciones simultáneas. Si la terminación forzada impide la limpieza, detén primero cualquier cliente residual con `docker stop http23lab-medicion`, si aparece en `docker compose --profile experiment ps -a`. Después ejecuta `http23lab detener` e `iniciar` para recrear los espacios de red.

### Si Docker Desktop rechaza netem

Un error de permisos indica que debes comprobar `NET_ADMIN` en `client` y `caddy` y que el contexto apunta al motor Linux. Un error como `Specified qdisc kind is unknown` puede indicar que el kernel de Docker Desktop no ofrece `sch_netem`. Si falla la lectura de opciones o los contadores, el recolector invalida el intento o interrumpe esa ejecución.

La alternativa reproducible es usar una máquina o VM Ubuntu 24.04 con Docker Engine y el complemento Compose, ejecutar `sudo modprobe sch_netem` en el Linux que hospeda Docker y repetir los mismos comandos desde la misma revisión del proyecto. Crea el entorno con `python3.12 -m venv .venv` y actívalo con `source .venv/bin/activate`. Verifica la evidencia de la cola en el CSV de esa ejecución. En Windows, el tráfico de la prueba circula entre contenedores y los puertos publicados son independientes de ese recorrido.

## Métricas y análisis

- **TTFB (ms).** Tiempo desde que el cliente inicia la operación con una conexión nueva hasta que la biblioteca entrega los encabezados finales. Es una aproximación de aplicación al primer byte e incluye DNS y el establecimiento de la conexión. La lectura de encabezados incluye el trabajo de la biblioteca.
- **Duración (ms).** Tiempo hasta recibir el cuerpo completo. Incluye el procesamiento incremental del cuerpo y excluye el cierre de la conexión. Se mide con reloj monotónico.
- **Caudal útil (Mbit/s).** Bits del cuerpo recibido divididos por la duración total en segundos y por un millón. Incluye el coste temporal de establecer la conexión.

El CSV conserva todos los intentos, el orden, las marcas temporales en UTC y el resultado. El análisis excluye los calentamientos y las mediciones fallidas, con negociación incorrecta o con `netem` sin verificar. Para cada protocolo y condición calcula la mediana, Q1 y Q3 inclusivos e IQR (`Q3 − Q1`). Con una sola observación válida informa la mediana y deja vacía la dispersión. Los gráficos muestran los valores individuales, la mediana y el intervalo intercuartílico.

La comparación pareada usa únicamente repeticiones en que ambos protocolos son válidos. Informa las medianas de duración de cada protocolo y la mediana de las diferencias por par para cada métrica. Lee esos resultados junto con los recuentos de fallos, ya que las exclusiones pueden cambiar las comparaciones. Las conclusiones se limitan a estas implementaciones, a conexiones nuevas, a una descarga por conexión y a esta topología local. La biblioteca, el control de congestión, la CPU, la virtualización y el almacenamiento en caché pueden contribuir a las diferencias observadas.

La matriz de cuatro condiciones se analiza de forma descriptiva. Cuatro escenarios no bastan para validar un árbol con rigor y las repeticiones no aumentan el número de condiciones independientes.

Un escenario de 40 ms añade nominalmente unos 80 ms al RTT por encima de la latencia base. El 1 % se configura como probabilidad de descarte independiente en cada egreso. Dos contadores distintos permiten verificar actividad y descartes por sentido. La auditoría reproducible se ejecuta con `python entrega/verificar_mediciones.py data/raw/bidireccional/UUID.csv` desde la raíz del proyecto.

Los resultados anteriores corresponden al egreso del cliente con un límite de 100 Mbit/s. Se conservan como evidencia histórica. El cambio de topología y de control de tasa requiere una nueva recolección para sacar conclusiones sobre la configuración bidireccional.
