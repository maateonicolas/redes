"""Audita un CSV bidireccional. Ejecutar desde la raíz del proyecto extraído."""

import argparse
import csv
import json
from collections import Counter
from itertools import product
from pathlib import Path


def audit(path: Path, pilot: bool) -> None:
    conditions = [(40, 1)] if pilot else list(product((0, 40), (0, 1)))
    repetitions = range(2 if pilot else 11)
    protocols = ("HTTP/2", "HTTP/3")
    expected = Counter(product(conditions, repetitions, protocols))
    observed = Counter()
    totals = Counter()
    with path.open(encoding="utf-8-sig", newline="") as source:
        for row in csv.DictReader(source):
            repetition = int(row["repeticion"])
            delay = int(row["retardo_ms"])
            loss = float(row["perdida_pct"])
            protocol = row["protocolo_solicitado"]
            key = ((delay, loss), repetition, protocol)
            observed[key] += 1
            if (
                row["ejecucion_id"] != path.stem
                or row["fase"] != ("medicion" if repetition else "calentamiento")
                or row["topologia"] != "bridge_ipv4_dos_egresos"
                or row["modo_degradacion"] != "bidireccional"
                or row["escenario"] != f"{delay}ms_{loss:g}pct"
                or row["tasa_mbit"] != "0"
                or row["protocolo_negociado"] != protocol
                or row["alpn"] != {"HTTP/2": "h2", "HTTP/3": "h3"}.get(protocol)
                or row["netem_verificado"] != "si"
                or row["resultado"] != "ok"
                or int(row["bytes_recibidos"]) != 1_048_576
            ):
                raise ValueError(f"Intento inválido: {key}")
            for direction, prefix, interface in (
                ("ida", "netem", "interfaz_cliente"),
                ("vuelta", "netem_vuelta", "interfaz_servidor"),
            ):
                if (
                    not row[interface]
                    or int(row[f"retardo_{direction}_ms"]) != delay
                    or float(row[f"perdida_{direction}_pct"]) != loss
                ):
                    raise ValueError(f"Configuración incoherente: {key}, {direction}")
                before, after = (
                    json.loads(row[f"{prefix}_{moment}"]) for moment in ("antes", "despues")
                )
                baseline = delay == loss == 0
                for state in (before, after):
                    if baseline and state["kind"] == "noqueue":
                        continue
                    options = state.get("options", {})
                    if (
                        baseline or state["kind"] != "netem" or state["handle"] != "23:"
                        or abs(options.get("delay", {}).get("delay", 0) * 1000 - delay) > 0.001
                        or abs(options.get("loss-random", {}).get("loss", 0) * 100 - loss) > 0.0001
                        or options.get("rate", {}).get("rate", 0)
                    ):
                        raise ValueError(f"Cola incorrecta: {key}, {direction}, {state}")
                counters = ("tx_packets",) if baseline else ("packets", "drops")
                if not any(after[k] > before[k] for k in counters):
                    raise ValueError(f"Sin actividad de egreso: {key}, {direction}")
                if repetition:
                    for counter in counters:
                        totals[delay, loss, protocol, direction, row[interface], counter] += (
                            after[counter] - before[counter]
                        )
    if observed != expected:
        raise ValueError(f"Faltan {expected - observed}. Sobran {observed - expected}.")
    print(f"{path.name}: {len(conditions)} condiciones, {len(expected)} filas válidas.")
    print("retardo_ms,perdida_pct,protocolo,sentido,interfaz,contador,incremento_en_mediciones")
    for keys, value in sorted(totals.items()):
        print(",".join(map(str, (*keys, value))))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--piloto", action="store_true")
    args = parser.parse_args()
    audit(args.csv, args.piloto)
