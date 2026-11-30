# Proyecto HTTP/2 y HTTP/3

Proyecto independiente del curso Redes de Computadores. Compara HTTP/2 y HTTP/3 en un servidor local, bajo retardo y pérdida de paquetes controlados. El análisis de mediciones es el resultado principal; el árbol de decisión queda como extensión exploratoria.

## Herramientas necesarias

1. **Git for Windows**, para traer y actualizar esta rama.
2. **Python 3.12 de 64 bits**, como intérprete local del proyecto.
3. **IntelliJ IDEA** con el complemento oficial **Python** habilitado.
4. **Docker Desktop para Windows** con motor Linux y backend WSL 2. Docker Compose se usa desde Docker Desktop.
5. **Wireshark** es opcional para observar paquetes UDP/QUIC. El contenido QUIC está cifrado, así que la captura sirve para revisar tráfico y tiempos, no para leer las solicitudes HTTP.

No hace falta instalar Caddy, curl ni un servidor web en Windows: Codex debe dejar el servidor de prueba y el cliente reproducibles en contenedores. El cliente debe comprobar que negoció HTTP/2 o HTTP/3 antes de guardar una medición; no debe asumir que el curl de Windows tiene soporte HTTP/3.

## Estructura objetivo

```text
redes/
├── labs/
│   └── ospf-docker/            # Laboratorio existente; conservarlo
└── proyectos/
    └── http2-http3/
        ├── README.md
        ├── PROMPT_CODEX.md
        ├── pyproject.toml
        ├── compose.yaml
        ├── docker/
        │   ├── caddy/
        │   └── client/
        ├── src/
        │   └── http23lab/
        ├── tests/
        ├── data/
        │   ├── raw/
        │   └── processed/
        ├── results/
        │   └── figures/
        └── docs/
```

## Preparar IntelliJ

1. Abre como proyecto la carpeta `redes` que contiene `labs` y `redes.iml`.
2. Abre `proyectos/http2-http3` como módulo Python o marca `src` como **Sources Root** y `tests` como **Test Sources Root**.
3. Configura el intérprete del proyecto como `proyectos/http2-http3/.venv`.
4. En la terminal de IntelliJ, desde `proyectos/http2-http3`, crea el entorno e instala el paquete:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev,ml]"
```

5. En Docker Desktop, comprueba que el motor Linux esté iniciado. Habilita WSL 2 si Docker lo solicita.

## Documentación oficial

- [Python en IntelliJ IDEA](https://www.jetbrains.com/help/idea/python.html)
- [Docker Desktop con backend WSL 2](https://docs.docker.com/desktop/features/wsl/)
- [Protocolos HTTP disponibles en Caddy](https://caddyserver.com/docs/caddyfile/options)
- [Requisitos de HTTP/3 en curl](https://curl.se/docs/http3.html)

La forma inicial del estudio y las tareas de implementación están en [PROMPT_CODEX.md](PROMPT_CODEX.md).