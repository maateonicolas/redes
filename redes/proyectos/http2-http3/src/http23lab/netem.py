"""Controla las colas de los dos egresos mediante el Docker del anfitrión."""

import json
import math
from contextlib import contextmanager
from dataclasses import dataclass

from .cli import docker
from .schema import Condition

HANDLE = "23:"


def command(container: str, *args: str) -> str:
    try:
        return docker("docker", "exec", container, *args, timeout=8)
    except RuntimeError as exc:
        raise RuntimeError(
            f"Falló {' '.join(args)} en {container}. Comprueba iproute2, NET_ADMIN y sch_netem. "
            f"{exc}"
        ) from exc


@dataclass(frozen=True)
class Egress:
    container: str
    interface: str
    address: str

    @classmethod
    def toward(cls, container: str, peer: str):
        routes = json.loads(command(container, "ip", "-4", "-j", "route", "get", peer))
        route = routes[0] if routes else {}
        if route.get("dev") in (None, "lo") or route.get("gateway") or not route.get("prefsrc"):
            raise RuntimeError(f"Se requiere una ruta IPv4 directa hacia {peer}: {routes}")
        return cls(container, route["dev"], route["prefsrc"])

    def root(self) -> dict:
        entries = json.loads(
            command(self.container, "tc", "-j", "-s", "-d", "qdisc", "show", "dev", self.interface)
        )
        return next((entry for entry in entries if entry.get("root")), {})

    def require_noqueue(self) -> dict:
        root = self.root()
        if root.get("kind") != "noqueue":
            raise RuntimeError(
                f"Se esperaba noqueue en {self.container}/{self.interface}: {root}. "
                "Si quedó una ejecución interrumpida, usa http23lab detener e iniciar."
            )
        return root

    def snapshot(self, condition: Condition) -> dict:
        if condition.baseline:
            root = self.require_noqueue()
            entries = json.loads(
                command(self.container, "ip", "-j", "-s", "link", "show", "dev", self.interface)
            )
            entry = entries[0]
            stats = entry.get("stats64") or entry["stats"]
            return {**root, "tx_packets": stats["tx"]["packets"]}

        root = self.root()
        options = root.get("options", {})
        delay = options.get("delay", {}).get("delay", 0) * 1000
        loss = options.get("loss-random", {}).get("loss", 0) * 100
        if (
            root.get("kind") != "netem"
            or root.get("handle") != HANDLE
            or not math.isclose(delay, condition.delay_ms, abs_tol=0.001)
            or not math.isclose(loss, condition.loss_pct, abs_tol=0.0001)
            or options.get("rate", {}).get("rate", 0)
            or "packets" not in root
            or "drops" not in root
        ):
            raise RuntimeError(
                f"No se pudo verificar netem en {self.container}/{self.interface}: {root}"
            )
        return root

    @contextmanager
    def shaped(self, condition: Condition):
        self.require_noqueue()
        if condition.baseline:
            yield
            return
        try:
            command(
                self.container, "tc", "qdisc", "replace", "dev", self.interface, "root",
                "handle", HANDLE, "netem", "limit", "10000", "delay", f"{condition.delay_ms}ms",
                "loss", "random", f"{condition.loss_pct:.15f}%",
            )
            self.snapshot(condition)
            yield
        finally:
            root = self.root()
            if root.get("kind") == "netem" and root.get("handle") == HANDLE:
                command(
                    self.container, "tc", "qdisc", "del", "dev", self.interface,
                    "root", "handle", HANDLE,
                )
            self.require_noqueue()
            print(f"Cola restaurada a noqueue: {self.container}/{self.interface}")


def traffic_seen(before: dict, after: dict, condition: Condition) -> bool:
    counters = ("tx_packets",) if condition.baseline else ("packets", "drops")
    return any(after[key] > before[key] for key in counters)
