"""Configura y comprueba la cola de egreso del contenedor cliente."""

import json
import math
import subprocess
from contextlib import contextmanager

from .schema import RATE_MBIT, Condition

HANDLE = "23:"


def command(*args: str) -> str:
    try:
        result = subprocess.run(args, capture_output=True, text=True, timeout=5)
    except FileNotFoundError as exc:
        raise RuntimeError(f"Falta {args[0]}. Reconstruye la imagen Linux del cliente.") from exc
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"Tiempo agotado al ejecutar {' '.join(args)}.") from exc
    if result.returncode:
        detail = result.stderr.strip()
        if "permitted" in detail.lower() or "permission" in detail.lower():
            hint = "Faltan permisos para tc. Usa el servicio client de Compose con NET_ADMIN."
        else:
            hint = "Comprueba que el kernel Linux soporte sch_netem. Consulta docs/metodologia.md."
        raise RuntimeError(f"{hint}\n{' '.join(args)}: {detail}")
    return result.stdout


def interface_for(address: str) -> str:
    routes = json.loads(command("ip", "-4", "-j", "route", "get", address))
    interface = routes[0].get("dev") if routes else None
    if not interface or interface == "lo" or routes[0].get("gateway"):
        raise RuntimeError("Caddy debe estar en la misma red bridge que el cliente.")
    return interface


def root_qdisc(interface: str) -> dict:
    entries = json.loads(command("tc", "-j", "-s", "-d", "qdisc", "show", "dev", interface))
    return next((entry for entry in entries if entry.get("root")), {})


def verified_qdisc(interface: str, condition: Condition) -> dict:
    root = root_qdisc(interface)
    options = root.get("options", {})
    delay = options.get("delay", {}).get("delay", 0) * 1000
    loss = options.get("loss-random", {}).get("loss", 0) * 100
    rate = options.get("rate", {}).get("rate", 0) * 8 / 1_000_000
    if (
        root.get("kind") != "netem"
        or root.get("handle") != HANDLE
        or not math.isclose(delay, condition.delay_ms, abs_tol=0.001)
        or not math.isclose(loss, condition.loss_pct, abs_tol=0.0001)
        or rate != RATE_MBIT
        or "packets" not in root
        or "drops" not in root
    ):
        raise RuntimeError(f"No se pudo verificar netem en {interface}: {root}")
    return root


@contextmanager
def shaped(interface: str, condition: Condition):
    if root_qdisc(interface).get("kind") != "noqueue":
        raise RuntimeError(f"La cola raíz de {interface} debe ser noqueue al iniciar.")
    try:
        command(
            "tc", "qdisc", "replace", "dev", interface, "root", "handle", HANDLE, "netem",
            "limit", "10000", "delay", f"{condition.delay_ms}ms", "loss", "random",
            f"{condition.loss_pct:.15f}%", "rate", f"{RATE_MBIT}mbit",
        )
        verified_qdisc(interface, condition)
        yield
    finally:
        root = root_qdisc(interface)
        if root.get("kind") == "netem" and root.get("handle") == HANDLE:
            command("tc", "qdisc", "del", "dev", interface, "root", "handle", HANDLE)
            if root_qdisc(interface).get("kind") != "noqueue":
                raise RuntimeError(f"La cola raíz de {interface} no volvió a noqueue.")
