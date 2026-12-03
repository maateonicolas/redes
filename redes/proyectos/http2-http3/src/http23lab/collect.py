"""Recolecta los intentos y conserva el CSV aunque la ejecución se interrumpa."""

import argparse
import csv
import json
import random
import sys
from datetime import UTC, datetime
from itertools import product
from pathlib import Path

from .cli import docker
from .netem import Egress, traffic_seen
from .schema import FIELDS, MEASUREMENT, MODE, PATH_FIELDS, PROTOCOLS, TOPOLOGY, WARMUP, Condition


def collect(args: argparse.Namespace, run_id: str, client: str, server: str, ca: str) -> bool:
    rng = random.Random(args.semilla)
    conditions = [Condition(*pair) for pair in product(set(args.retardo), set(args.perdida))]
    conditions.sort(key=lambda condition: (condition.delay_ms, condition.loss_pct))
    rng.shuffle(conditions)
    address = docker(
        "docker", "exec", client, "python", "-c",
        "import socket; print(socket.gethostbyname('caddy'))", timeout=10,
    ).strip()
    ida = Egress.toward(client, address)
    vuelta = Egress.toward(server, ida.address)
    if vuelta.address != address:
        raise RuntimeError("La IP de origen de Caddy difiere de la IP resuelta por el cliente.")
    output = Path("data/raw/bidireccional") / f"{run_id}.csv"
    output.parent.mkdir(parents=True, exist_ok=True)
    print(f"CSV de la ejecución: {output}")
    failures = 0
    with output.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, (*FIELDS, *PATH_FIELDS))
        writer.writeheader()
        stream.flush()
        for condition in conditions:
            scenario = f"{condition.delay_ms}ms_{condition.loss_pct:g}pct"
            print(f"{scenario} por sentido: cliente/{ida.interface} y Caddy/{vuelta.interface}")
            metadata = {
                "ejecucion_id": run_id,
                "modo_degradacion": MODE,
                "topologia": TOPOLOGY,
                "escenario": scenario,
                "ip_servidor": address,
                "ip_cliente": ida.address,
                "interfaz_cliente": ida.interface,
                "interfaz_servidor": vuelta.interface,
                "retardo_ms": condition.delay_ms,
                "perdida_pct": condition.loss_pct,
                "retardo_ida_ms": condition.delay_ms,
                "perdida_ida_pct": condition.loss_pct,
                "retardo_vuelta_ms": condition.delay_ms,
                "perdida_vuelta_pct": condition.loss_pct,
                "tasa_mbit": 0,
                "semilla_orden": args.semilla,
            }
            with ida.shaped(condition), vuelta.shaped(condition):
                for repetition in range(args.repeticiones + 1):
                    phase = WARMUP if repetition == 0 else MEASUREMENT
                    if repetition < 2 or repetition % 2:
                        order = rng.sample(PROTOCOLS, k=len(PROTOCOLS))
                    else:
                        order.reverse()
                    for position, protocol in enumerate(order, start=1):
                        before = [end.snapshot(condition) for end in (ida, vuelta)]
                        date = datetime.now(UTC).isoformat()
                        row = json.loads(docker(
                            "docker", "exec", "-i", client, "python", "-m", "http23lab.worker",
                            protocol, str(args.timeout), data=ca, timeout=args.timeout + 30,
                        ))
                        after = []
                        problems = []
                        for direction, end, initial in zip(
                            ("ida", "vuelta"), (ida, vuelta), before, strict=True,
                        ):
                            try:
                                snapshot = end.snapshot(condition)
                            except RuntimeError as exc:
                                snapshot = {}
                                problems.append(f"{direction}: {exc}")
                            if snapshot and not traffic_seen(initial, snapshot, condition):
                                problems.append(f"{direction}: sin tráfico registrado.")
                            after.append(snapshot)
                        problem = " ".join(problems)
                        if problem:
                            row["error"] = " ".join(filter(None, (row["error"], problem)))
                            row["resultado"] = "error"
                            row["caudal_mbps"] = None
                        writer.writerow({
                            **metadata,
                            **row,
                            "fecha_utc": date,
                            "fase": phase,
                            "protocolo_solicitado": protocol,
                            "repeticion": repetition,
                            "orden": position,
                            "netem_verificado": "no" if problem else "si",
                            "netem_antes": json.dumps(before[0], separators=(",", ":")),
                            "netem_despues": json.dumps(after[0], separators=(",", ":")),
                            "netem_vuelta_antes": json.dumps(before[1], separators=(",", ":")),
                            "netem_vuelta_despues": json.dumps(after[1], separators=(",", ":")),
                        })
                        stream.flush()
                        if not all(after):
                            raise RuntimeError(problem)
                        if row["error"]:
                            print(
                                f"  {phase} {repetition}, {protocol}: {row['error']}",
                                file=sys.stderr,
                            )
                            failures += phase == MEASUREMENT
    print(f"Recolección terminada. Intentos de medición fallidos: {failures}. CSV: {output}")
    return failures < len(conditions) * args.repeticiones * len(PROTOCOLS)
