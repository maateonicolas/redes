# Evaluación comparativa del rendimiento de HTTP/2 y HTTP/3 bajo condiciones de red controladas

Laboratorio de Redes de Computadores. Caddy entrega el mismo archivo de 1 MiB a HTTP/2 y HTTP/3 por una red bridge IPv4. Cada escenario configura el mismo retardo y pérdida en el egreso del cliente y en el de Caddy. La referencia de 0 ms y 0 % conserva ambas interfaces sin emulación.

## Preparar el módulo en IntelliJ

Abre la carpeta `redes` que contiene `labs` y `redes.iml`. Habilita el complemento Python de IntelliJ y, desde **File → Project Structure → Modules**, agrega `proyectos/http2-http3` como módulo Python. Marca `src` como **Sources Root** y `tests` como **Test Sources Root**. Selecciona `.venv\Scripts\python.exe` como SDK del módulo después de crear el entorno. [Guía de JetBrains](https://www.jetbrains.com/help/idea/python.html)

Ejecuta los comandos de esta guía desde `redes/proyectos/http2-http3/`. En PowerShell con Python 3.12 instalado:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e .
```

Si PowerShell bloquea la activación, sustituye `http23lab` por `.\.venv\Scripts\http23lab.exe` y usa `.\.venv\Scripts\python.exe` para instalar el paquete.

## Docker Desktop y WSL 2

Inicia Docker Desktop con el motor de contenedores Linux y el backend WSL 2. Comprueba que `docker info` muestre `OSType: linux` y que `docker compose version` responda. La primera compilación descarga las imágenes y dependencias. [Guía de Docker para WSL 2](https://docs.docker.com/desktop/features/wsl/)

```powershell
http23lab iniciar
http23lab medir --retardo 0 40 --perdida 0 1 --repeticiones 10 --semilla 42
http23lab detener
```

Las listas se cruzan para formar cuatro condiciones. Cada condición incluye un calentamiento por protocolo y luego diez repeticiones con ambos protocolos. El límite predeterminado es de 30 s por intento de conexión y descarga y se puede ajustar con `--timeout`. Ejecuta una recolección a la vez.

La matriz produce 80 intentos de medición y 8 calentamientos. Guarda la salida de `iniciar`, `medir`, `tc -s -d qdisc show` en Caddy, `docker compose --profile experiment ps -a` antes y después de detener, y `detener`. Para auditar la matriz desde la raíz del proyecto, ejecuta `python entrega/verificar_mediciones.py data/raw/bidireccional/UUID.csv`. Consulta el [informe final](docs/informe_final.md) y el [índice de entrega](entrega/CONTENIDO_ENTREGA.md).

Caddy publica TCP y UDP en `127.0.0.1:8443`. Si el puerto está ocupado, establece `$env:HTTP23LAB_PORT = "9443"` antes de iniciar. Dentro de Compose, las descargas usan `https://caddy/payload.bin`. Los CSV nuevos aparecen en `data/raw/bidireccional/`. El recolector verifica y restaura las dos colas al salir de cada escenario, y conserva los intentos ya guardados. Si el proceso se termina a la fuerza, sigue la [limpieza de espacios de red](docs/metodologia.md#dirección-y-comprobación-de-red).

Para comprobar un solo escenario y guardar evidencia en PowerShell, desde el directorio del proyecto:

```powershell
http23lab iniciar
http23lab medir --retardo 40 --perdida 1 --repeticiones 1 2>&1 | Tee-Object verificacion-netem.txt
docker compose exec -T caddy tc -s -d qdisc show | Tee-Object -Append verificacion-netem.txt
docker compose --profile experiment ps -a | Tee-Object -Append verificacion-netem.txt
http23lab detener
```

Repite con `--retardo 0 --perdida 0` para comprobar la referencia. Guarda los dos CSV y sus registros de terminal con nombres distintos. Comprueba HTTP/2 y HTTP/3 negociados, `netem_verificado=si`, las cuatro instantáneas de cada intento y el aumento de contadores en ambos sentidos. Espera `netem 23:` con los valores solicitados en el escenario degradado y `noqueue` durante la referencia. Tras medir, el registro debe mostrar la restauración de ambas interfaces para el escenario degradado, la interfaz de Caddy debe mostrar `noqueue` y el cliente temporal debe haber desaparecido.

## Análisis en Python

El análisis se puede ejecutar con Docker apagado. Sustituye el nombre del ejemplo por el CSV que imprimió `medir`.

```powershell
http23lab analizar data/raw/bidireccional/UUID.csv
```

Encontrarás `observaciones.csv`, `estadisticas.csv`, `comparaciones.csv` e `informe.md` en `data/processed/bidireccional/<UUID>/`. Las figuras aparecen en `results/figures/bidireccional/<UUID>/`. Si vuelves a analizar un CSV anterior, las salidas se escriben bajo `historico_unidireccional/` en las respectivas carpetas.

La matriz predeterminada tiene cuatro condiciones. Con ese volumen se omite el árbol de decisión porque las repeticiones de una condición no aportan condiciones independientes para validarlo.

## Resultados históricos unidireccionales

Las dos ejecuciones históricas registraron 80 mediciones válidas cada una, con 10 pares HTTP/2–HTTP/3 por condición. `d2c220df…` fue la ejecución principal de esa topología, y `6da84dcf…` su repetición. Los archivos se conservan en el repositorio bajo `data/raw/`, `data/processed/` y `results/figures/` y quedan fuera del paquete bidireccional.

En ambas ejecuciones, HTTP/2 completó antes la descarga con 0 ms de retardo configurado. Con 40 ms, HTTP/3 redujo la duración mediana en unos 89 ms. El cambio de 0 % a 1 % de pérdida mantuvo ese orden y su efecto en la mediana varió entre ejecuciones. La degradación se aplicó en el egreso del cliente, por lo que los resultados describen esta topología local.

## Archivos del proyecto

| Ruta | Contenido |
| --- | --- |
| `src/http23lab/` | Comandos, clientes, control de red, esquema CSV y análisis |
| `compose.yaml`, `docker/` | Servidor Caddy y cliente Linux desechable |
| `data/raw/`, `data/processed/` | Intentos originales y tablas derivadas |
| `results/figures/` | Gráficos por ejecución |
| `docs/metodologia.md` | Diseño, interpretación y diagnóstico de `tc netem` |

Lee la [metodología y el diagnóstico de red](docs/metodologia.md) antes de interpretar las mediciones.
