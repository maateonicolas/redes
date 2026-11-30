# Evaluación comparativa del rendimiento de HTTP/2 y HTTP/3 bajo condiciones de red controladas

Laboratorio de Redes de Computadores. Un servidor Caddy entrega el mismo archivo de 1 MiB a clientes HTTP/2 y HTTP/3. El experimento cambia el retardo y la pérdida en el egreso del cliente Linux y mantiene allí una tasa de 100 Mbit/s.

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

Caddy publica TCP y UDP en `127.0.0.1:8443`. Si el puerto está ocupado, establece `$env:HTTP23LAB_PORT = "9443"` antes de iniciar. Dentro de Compose, las descargas usan `https://caddy/payload.bin`. Los CSV aparecen en `data/raw/` y se identifican por el UUID de la ejecución. Los intentos guardados se conservan si interrumpes la recolección.

## Análisis en Python

El análisis se puede ejecutar con Docker apagado. Sustituye el nombre del ejemplo por el CSV que imprimió `medir`.

```powershell
http23lab analizar data/raw/UUID.csv
```

Encontrarás `observaciones.csv`, `estadisticas.csv`, `comparaciones.csv` e `informe.md` en `data/processed/<UUID>/`. Las figuras de TTFB, duración y caudal aparecen en `results/figures/<UUID>/`. Las tablas conservan los fallos y el informe indica cuántas observaciones válidas sustentan cada comparación.

El árbol es exploratorio. La matriz predeterminada sirve para el análisis descriptivo y tiene cuatro condiciones. Para solicitar el árbol sobre un CSV con más condiciones:

```powershell
python -m pip install -e ".[ml]"
http23lab analizar data/raw/UUID.csv --arbol
```

## Resultados disponibles

Las dos ejecuciones registraron 80 mediciones válidas cada una, con 10 pares HTTP/2–HTTP/3 por condición. La primera ejecución, `d2c220df…`, se usa como resultado principal. La segunda, `6da84dcf…`, reproduce el mismo patrón de duración mediana.

| Ejecución | Datos y resultados |
| --- | --- |
| Principal | [CSV original](data/raw/d2c220df817447859af0573b6182f79e.csv) · [Informe](data/processed/d2c220df817447859af0573b6182f79e/informe.md) · [Figuras](results/figures/d2c220df817447859af0573b6182f79e/) |
| Repetición | [CSV original](data/raw/6da84dcf1d9d4f2fa83d2f3ebcc390f8.csv) · [Informe](data/processed/6da84dcf1d9d4f2fa83d2f3ebcc390f8/informe.md) · [Figuras](results/figures/6da84dcf1d9d4f2fa83d2f3ebcc390f8/) |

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
