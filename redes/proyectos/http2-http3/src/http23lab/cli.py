"""Comandos ejecutados desde la raíz del proyecto."""

import argparse
import math
import subprocess
import sys
from pathlib import Path
from uuid import uuid4

CA_PATH = "/data/caddy/pki/authorities/local/root.crt"
COMPOSE = ("docker", "compose")


def positive_int(value: str) -> int:
    parsed = int(value)
    if parsed < 1:
        raise argparse.ArgumentTypeError("Se requiere un entero positivo.")
    return parsed


def delay(value: str) -> int:
    parsed = int(value)
    if parsed < 0:
        raise argparse.ArgumentTypeError("El retardo se expresa en ms y debe ser no negativo.")
    return parsed


def loss(value: str) -> float:
    parsed = float(value)
    if not 0 <= parsed <= 100:
        raise argparse.ArgumentTypeError("La pérdida debe estar entre 0 y 100 %.")
    return parsed


def seconds(value: str) -> float:
    parsed = float(value)
    if not math.isfinite(parsed) or parsed <= 0:
        raise argparse.ArgumentTypeError("El tiempo límite debe ser positivo y finito.")
    return parsed


def matrix_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--retardo", nargs="+", type=delay, default=[0, 40], metavar="MS")
    parser.add_argument("--perdida", nargs="+", type=loss, default=[0.0, 1.0], metavar="PCT")
    parser.add_argument("--repeticiones", type=positive_int, default=10)
    parser.add_argument("--semilla", type=int, default=42, help="Semilla del orden de solicitudes.")
    parser.add_argument("--timeout", type=seconds, default=30.0, metavar="SEGUNDOS")


def docker(*args: str, capture: bool = True, data: str | None = None) -> str:
    try:
        result = subprocess.run(
            args, encoding="utf-8", errors="replace", input=data, capture_output=capture,
        )
    except FileNotFoundError as exc:
        raise RuntimeError(
            "Falta Docker. Instala Docker Desktop o Docker Engine con Compose."
        ) from exc
    if result.returncode:
        detail = (result.stderr or result.stdout or "").strip()
        lower = detail.lower()
        if args[1] == "info":
            hint = "Docker no está disponible. Inicia el motor Linux y revisa el contexto activo."
        elif "already allocated" in lower or "address already in use" in lower or (
            "ports are not available" in lower or "bind for" in lower
        ):
            hint = "Puerto ocupado. Libera el puerto o cambia HTTP23LAB_PORT antes de iniciar."
        elif "not running" in lower or "no container" in lower:
            hint = "Caddy no está iniciado. Ejecuta http23lab iniciar."
        elif "not a docker command" in lower or "unknown flag" in lower:
            hint = "Se requiere una instalación actual de Docker Compose."
        else:
            hint = "Falló Docker. Revisa el mensaje del comando y los registros de Compose."
        raise RuntimeError(f"{hint}\n{detail}".strip())
    return result.stdout or ""


def collect_in_container(args: argparse.Namespace) -> None:
    ca = docker(*COMPOSE, "exec", "-T", "caddy", "cat", CA_PATH)
    if "-----BEGIN CERTIFICATE-----" not in ca:
        raise RuntimeError("No se pudo leer la CA de Caddy. Reinicia el servidor del laboratorio.")
    run_id = uuid4().hex
    name = f"http23lab-client-{run_id}"
    Path("data/raw").mkdir(parents=True, exist_ok=True)
    try:
        docker(
            *COMPOSE, "run", "--rm", "--build", "--no-deps", "-T", "--name", name,
            "client", run_id,
            "--retardo", *map(str, args.retardo), "--perdida", *map(str, args.perdida),
            "--repeticiones", str(args.repeticiones), "--semilla", str(args.semilla),
            "--timeout", str(args.timeout), capture=False, data=ca,
        )
    except KeyboardInterrupt:
        # --rm elimina el espacio de red al salir, incluso si el cliente CLI se interrumpe.
        subprocess.run(["docker", "stop", "--time", "8", name], capture_output=True)
        raise


def main() -> int:
    parser = argparse.ArgumentParser(description="Laboratorio local HTTP/2 y HTTP/3.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("iniciar", help="Construye e inicia Caddy en Docker.")
    commands.add_parser("detener", help="Detiene los contenedores del laboratorio.")
    matrix_options(commands.add_parser("medir", help="Recolecta la matriz en un contenedor Linux."))
    analysis = commands.add_parser("analizar", help="Genera estadísticas y gráficos de un CSV.")
    analysis.add_argument("csv", type=Path)
    analysis.add_argument(
        "--arbol", action="store_true", help="Evalúa el árbol si hay datos suficientes."
    )
    args = parser.parse_args()
    try:
        if not Path("compose.yaml").is_file():
            raise RuntimeError("Ejecuta el comando desde la carpeta proyectos/http2-http3.")
        if args.command == "analizar":
            from .analysis import analyze

            analyze(args.csv, args.arbol)
        else:
            if docker("docker", "info", "--format", "{{.OSType}}").strip() != "linux":
                raise RuntimeError("Selecciona el motor de contenedores Linux en Docker.")
            if args.command == "iniciar":
                print(docker(*COMPOSE, "up", "--build", "--wait", "--wait-timeout", "60", "caddy"))
                print("Caddy listo. Ejecuta http23lab medir para iniciar una recolección.")
            elif args.command == "detener":
                docker(*COMPOSE, "down")
                print("Contenedores del laboratorio detenidos.")
            else:
                collect_in_container(args)
    except ModuleNotFoundError as exc:
        print(
            f"Falta {exc.name}. Instala el proyecto con python -m pip install -e .", file=sys.stderr
        )
        return 1
    except (RuntimeError, OSError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("Operación interrumpida.", file=sys.stderr)
        return 130
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
