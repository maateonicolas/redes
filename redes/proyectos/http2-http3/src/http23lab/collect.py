"""Recolecta los intentos y conserva el CSV aunque la ejecución se interrumpa."""

import argparse
import asyncio
import csv
import json
import os
import random
import signal
import socket
import sys
from datetime import UTC, datetime
from itertools import product
from pathlib import Path
from uuid import UUID

from .cli import matrix_options
from .netem import interface_for, shaped, verified_qdisc
from .schema import FIELDS, MEASUREMENT, PROTOCOLS, RATE_MBIT, WARMUP, Condition


async def collect(args: argparse.Namespace) -> bool:
    try:
        from .clients import HOST, attempt
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            f"Falta {exc.name}. Reconstruye la imagen del cliente con Compose."
        ) from exc
    rng = random.Random(args.semilla)
    conditions = [Condition(*pair) for pair in product(set(args.retardo), set(args.perdida))]
    conditions.sort(key=lambda condition: (condition.delay_ms, condition.loss_pct))
    rng.shuffle(conditions)
    try:
        address = socket.gethostbyname(HOST)
    except socket.gaierror as exc:
        raise RuntimeError(
            "No se encuentra Caddy en la red de Compose. Ejecuta http23lab iniciar."
        ) from exc
    interface = interface_for(address)
    output = Path("data/raw") / f"{args.run_id}.csv"
    print(f"CSV de la ejecución: {output}")
    failures = 0
    ca = sys.stdin.read()
    if "-----BEGIN CERTIFICATE-----" not in ca:
        raise RuntimeError("Falta la CA pública de Caddy en la entrada del contenedor.")
    with output.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, FIELDS)
        writer.writeheader()
        stream.flush()
        for condition in conditions:
            print(
                f"{condition.delay_ms} ms, {condition.loss_pct:g} % de pérdida, egreso {interface}"
            )
            metadata = {
                "ejecucion_id": args.run_id,
                "ip_servidor": address,
                "interfaz_cliente": interface,
                "retardo_ms": condition.delay_ms,
                "perdida_pct": condition.loss_pct,
                "tasa_mbit": RATE_MBIT,
                "semilla_orden": args.semilla,
            }
            with shaped(interface, condition):
                for repetition in range(args.repeticiones + 1):
                    phase = WARMUP if repetition == 0 else MEASUREMENT
                    if repetition < 2 or repetition % 2:
                        order = rng.sample(PROTOCOLS, k=len(PROTOCOLS))
                    else:
                        order.reverse()
                    observed_traffic = False
                    for position, protocol in enumerate(order, start=1):
                        before = verified_qdisc(interface, condition)
                        date = datetime.now(UTC).isoformat()
                        row = await attempt(protocol, ca, args.timeout)
                        try:
                            after = verified_qdisc(interface, condition)
                        except RuntimeError as exc:
                            after, problem = {}, str(exc)
                        else:
                            changed = any(after[key] > before[key] for key in ("packets", "drops"))
                            observed_traffic |= changed
                            problem = "" if changed else "Sin tráfico registrado en la cola netem."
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
                            "netem_antes": json.dumps(before, separators=(",", ":")),
                            "netem_despues": json.dumps(after, separators=(",", ":")),
                        })
                        stream.flush()
                        if not after:
                            raise RuntimeError(problem)
                        if row["error"]:
                            print(
                                f"  {phase} {repetition}, {protocol}: {row['error']}",
                                file=sys.stderr,
                            )
                            failures += phase == MEASUREMENT
                    if not observed_traffic:
                        raise RuntimeError(
                            "No se observó tráfico en netem. Consulta docs/metodologia.md."
                        )
    print(f"Recolección terminada. Intentos de medición fallidos: {failures}. CSV: {output}")
    return failures < len(conditions) * args.repeticiones * len(PROTOCOLS)


def interrupt(signum, frame) -> None:
    raise KeyboardInterrupt


def main() -> int:
    parser = argparse.ArgumentParser(description="Recolector interno del laboratorio.")
    parser.add_argument("run_id", type=lambda value: UUID(value).hex)
    matrix_options(parser)
    args = parser.parse_args()
    if os.environ.get("HTTP23LAB_CONTAINER") != "1":
        parser.error("Ejecuta http23lab medir desde el proyecto para usar el contenedor cliente.")
    signal.signal(signal.SIGTERM, interrupt)
    try:
        return 0 if asyncio.run(collect(args)) else 1
    except (RuntimeError, OSError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("Recolección interrumpida. Se conservan los intentos ya escritos.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
