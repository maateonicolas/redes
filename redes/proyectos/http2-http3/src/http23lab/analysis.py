"""Analiza una ejecución local, con estadísticas descriptivas y gráficos."""

import csv
import math
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median, quantiles
from uuid import UUID

from .schema import (
    FIELDS,
    MEASUREMENT,
    METRICS,
    MODE,
    PATH_FIELDS,
    PAYLOAD_BYTES,
    PROTOCOLS,
    TOPOLOGY,
    WARMUP,
)

GROUP = ("retardo_ms", "perdida_pct", "tasa_mbit")
PAIRED_METRICS = tuple(f"dif_mediana_{metric}" for metric in METRICS)
COLORS = ("#005b96", "#ab471d")


def validation_error(row: dict) -> str:
    if row["resultado"] != "ok":
        return row["error"] or "Intento registrado como fallido."
    if row["protocolo_solicitado"] != row["protocolo_negociado"]:
        return "Protocolo negociado distinto del solicitado."
    if row["netem_verificado"] != "si":
        return "Cola netem sin verificar."
    try:
        times = [float(row[metric]) for metric in METRICS]
        if any(not math.isfinite(value) or value <= 0 for value in times):
            return "Métrica no positiva o no finita."
        if int(row["bytes_recibidos"]) != PAYLOAD_BYTES or times[0] > times[1]:
            return "Tamaño o tiempos inconsistentes."
        if not math.isclose(times[2], PAYLOAD_BYTES * 8 / (1000 * times[1]), rel_tol=1e-6):
            return "Caudal inconsistente con duración y bytes."
    except (TypeError, ValueError):
        return "Falta una métrica numérica válida."
    return ""


def load_run(source: Path) -> tuple[str, dict, list]:
    groups = defaultdict(list)
    run_ids = set()
    seen = set()
    observations = []
    with source.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        header = set(reader.fieldnames or ())
        bidirectional = bool(header.intersection(PATH_FIELDS))
        fields = (*FIELDS, *PATH_FIELDS) if bidirectional else FIELDS
        missing = set(fields).difference(header)
        if missing:
            raise ValueError(f"Columnas faltantes en {source.name}: {', '.join(sorted(missing))}")
        for row in reader:
            try:
                if None in row or any(row[field] is None for field in fields):
                    raise ValueError("La fila no coincide con el encabezado.")
                run_ids.add(UUID(row["ejecucion_id"]).hex)
                condition = (int(row[GROUP[0]]), float(row[GROUP[1]]), int(row[GROUP[2]]))
                delay, loss, rate = condition
                if delay < 0 or not 0 <= loss <= 100 or rate < 0:
                    raise ValueError("Condición de red fuera de rango.")
                if bidirectional and (
                    row["modo_degradacion"] != MODE or row["topologia"] != TOPOLOGY or rate != 0
                    or any(
                        (
                            int(row[f"retardo_{direction}_ms"]),
                            float(row[f"perdida_{direction}_pct"]),
                        )
                        != (delay, loss) for direction in ("ida", "vuelta")
                    )
                ):
                    raise ValueError("Los parámetros por sentido no concuerdan con el escenario.")
                if not bidirectional and rate == 0:
                    raise ValueError("Falta la tasa del experimento histórico.")
                protocol = row["protocolo_solicitado"]
                phase = row["fase"]
                repetition = int(row["repeticion"])
                expected_phase = WARMUP if repetition == 0 else MEASUREMENT
                if protocol not in PROTOCOLS or phase != expected_phase or repetition < 0:
                    raise ValueError("Protocolo, fase o repetición inválidos.")
                key = (condition, protocol, repetition)
                if key in seen:
                    raise ValueError("Protocolo y repetición duplicados en la misma condición.")
                seen.add(key)
                groups[condition]
                if phase == MEASUREMENT:
                    reason = validation_error(row)
                    observation = {field: row[field] for field in fields}
                    observation.update(valida_analisis="no" if reason else "si", exclusion=reason)
                    observations.append(observation)
                    groups[condition].append((protocol, repetition, observation))
            except (ValueError, TypeError) as exc:
                raise ValueError(f"{source.name}, línea {reader.line_num}. {exc}") from exc
    if len(run_ids) != 1 or not observations:
        raise ValueError("El CSV debe contener una ejecución y al menos un intento de medición.")
    return next(iter(run_ids)), dict(sorted(groups.items())), observations


def write_csv(path: Path, fields: tuple, rows: list) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fields)
        writer.writeheader()
        writer.writerows(rows)


def summarize(groups: dict) -> tuple[list, list, dict]:
    summaries = []
    comparisons = []
    series = {}
    for condition, rows in groups.items():
        condition_fields = dict(zip(GROUP, condition, strict=True))
        valid = {protocol: {} for protocol in PROTOCOLS}
        counts = Counter(protocol for protocol, _, _ in rows)
        for protocol, repetition, row in rows:
            if row["valida_analisis"] == "si":
                valid[protocol][repetition] = row
        for protocol, samples in valid.items():
            for metric in METRICS:
                values = [float(row[metric]) for row in samples.values()]
                q1, _, q3 = quantiles(values, method="inclusive") if len(values) > 1 else (
                    None, None, None
                )
                center = median(values) if values else None
                series[condition, protocol, metric] = (values, center, q1, q3)
                summaries.append({
                    **condition_fields,
                    "protocolo": protocol,
                    "metrica": metric,
                    "intentos": counts[protocol],
                    "validas": len(values),
                    "fallidas": counts[protocol] - len(values),
                    "mediana": center,
                    "q1": q1,
                    "q3": q3,
                    "iqr": q3 - q1 if q1 is not None else None,
                })

        h2, h3 = (valid[protocol] for protocol in PROTOCOLS)
        pairs = sorted(h2.keys() & h3.keys())
        times = [median(float(samples[n]["duracion_ms"]) for n in pairs)
                 if pairs else None for samples in (h2, h3)]
        differences = {
            column: median(float(h3[n][metric]) - float(h2[n][metric]) for n in pairs)
            if pairs else None
            for column, metric in zip(PAIRED_METRICS, METRICS, strict=True)
        }
        winner = ""
        if pairs:
            winner = "empate" if times[0] == times[1] else PROTOCOLS[times.index(min(times))]
        comparisons.append({
            **condition_fields,
            "pares_validos": len(pairs),
            "mediana_duracion_h2_ms": times[0],
            "mediana_duracion_h3_ms": times[1],
            "menor_mediana_duracion": winner,
            **differences,
        })
    return summaries, comparisons, series


def plot(
    figures: Path, source_name: str, conditions: dict, series: dict, bidirectional: bool = False,
) -> None:
    import matplotlib

    matplotlib.use("Agg")
    from matplotlib import pyplot as plt
    from matplotlib.lines import Line2D

    for metric, (title, unit) in METRICS.items():
        figure, axis = plt.subplots(figsize=(max(7, len(conditions) * 1.15), 4.7))
        try:
            for index, condition in enumerate(conditions):
                for protocol, color, offset in zip(PROTOCOLS, COLORS, (-0.16, 0.16), strict=True):
                    values, center, q1, q3 = series[condition, protocol, metric]
                    if not values:
                        continue
                    x = index + offset
                    step = 0.13 / max(1, len(values) - 1)
                    positions = [x + step * (i - (len(values) - 1) / 2) for i in range(len(values))]
                    axis.scatter(positions, values, color=color, alpha=0.45, s=16, zorder=2)
                    if q1 is not None:
                        axis.vlines(x, q1, q3, color=color, linewidth=2, zorder=3)
                    axis.scatter(x, center, color=color, marker="D", s=34, zorder=4)
            axis.legend(
                handles=[
                    Line2D([], [], marker="o", color=color, linestyle="none", label=protocol)
                    for protocol, color in zip(PROTOCOLS, COLORS, strict=True)
                ],
                loc="best",
            )
            axis.set_title(title)
            axis.set_ylabel(unit)
            axis.set_xticks(
                range(len(conditions)),
                [
                    f"{d} ms\n{p:g} %" if bidirectional else f"{d} ms\n{p:g} %\n{r} Mbit/s"
                    for d, p, r in conditions
                ],
            )
            axis.set_xlabel(
                "Retardo y pérdida configurados por sentido" if bidirectional
                else "Histórico · retardo, pérdida y tasa en el egreso del cliente"
            )
            axis.set_xlim(-0.5, len(conditions) - 0.5)
            axis.grid(axis="y", alpha=0.25)
            if not any(series[c, p, metric][0] for c in conditions for p in PROTOCOLS):
                axis.text(0.5, 0.5, "Sin mediciones válidas", transform=axis.transAxes, ha="center")
            figure.text(
                0.5, 0.01, f"Fuente: {source_name} · Puntos, mediana e IQR",
                ha="center", fontsize=9,
            )
            figure.tight_layout(rect=(0, 0.05, 1, 1))
            figure.savefig(figures / f"{metric}.png", dpi=160)
        finally:
            plt.close(figure)


def report(source: Path, observations: list, comparisons: list, include_tree: bool) -> str:
    valid = sum(row["valida_analisis"] == "si" for row in observations)
    bidirectional = observations[0].get("modo_degradacion") == MODE
    topology = (
        "Bridge IPv4 con degradación simétrica en ambos egresos. Retardo y pérdida por sentido. "
        "En las tablas, tasa 0 significa que no se configuró un límite en la cola."
        if bidirectional else
        "Ejecución histórica con degradación unidireccional en el egreso del cliente."
    )
    lines = [
        "# Análisis del laboratorio HTTP/2 y HTTP/3",
        "",
        f"CSV de origen: `{source.name}`.",
        f"Mediciones válidas: {valid} de {len(observations)} intentos.",
        topology,
        "",
        "Consulta `observaciones.csv` para ver cada valor individual y motivo de exclusión.",
        "En `estadisticas.csv` se muestran medianas, cuartiles, IQR y recuentos válidos "
        "por condición y protocolo. El IQR requiere al menos dos mediciones válidas.",
        "`comparaciones.csv` usa solo repeticiones válidas para ambos protocolos. Las diferencias "
        "pareadas son medianas de HTTP/3 menos HTTP/2 por repetición.",
        "",
        "| Retardo (ms) | Pérdida (%) | Tasa (Mbit/s) | Pares válidos | "
        "Mediana H2 (ms) | Mediana H3 (ms) | Menor mediana observada |",
        "| ---: | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    for row in comparisons:
        fields = [str(row[key]) for key in (*GROUP, "pares_validos")]
        for column in ("mediana_duracion_h2_ms", "mediana_duracion_h3_ms"):
            value = row[column]
            fields.append(f"{value:.3f}" if value is not None else "—")
        fields.append(row["menor_mediana_duracion"] or "Sin comparación")
        lines.append("| " + " | ".join(fields) + " |")
    lines += [
        "",
        "Las diferencias son descriptivas para esta ejecución, estas implementaciones y este "
        "laboratorio local. Los resultados corresponden a la topología indicada arriba.",
        "",
        "## Árbol de decisión exploratorio",
        "",
        tree_report(comparisons) if include_tree or len(comparisons) <= 4 else "Omitido.",
    ]
    return "\n".join(lines) + "\n"


def tree_report(comparisons: list) -> str:
    labeled = [
        row for row in comparisons
        if row["pares_validos"] >= 3 and row["menor_mediana_duracion"] in PROTOCOLS
    ]
    labels = [row["menor_mediana_duracion"] for row in labeled]
    counts = Counter(labels)
    if len(labeled) < 8 or min(counts[p] for p in PROTOCOLS) < 2:
        return (
            f"Omitido por datos insuficientes. Hay {len(labeled)} condiciones elegibles "
            f"({counts['HTTP/2']} con menor mediana HTTP/2 y {counts['HTTP/3']} con HTTP/3). "
            "Se requieren al menos ocho condiciones sin empate, tres pares válidos por condición "
            "y dos condiciones por clase."
        )
    try:
        from sklearn.metrics import balanced_accuracy_score
        from sklearn.model_selection import LeaveOneOut, cross_val_predict
        from sklearn.tree import DecisionTreeClassifier, export_text
    except ModuleNotFoundError:
        return 'Omitido. Instala scikit-learn con `python -m pip install -e ".[ml]"`.'

    features = [[row[key] for key in GROUP[:2]] for row in labeled]
    model = DecisionTreeClassifier(max_depth=2, min_samples_leaf=2, random_state=0)
    predictions = cross_val_predict(model, features, labels, cv=LeaveOneOut())
    score = balanced_accuracy_score(labels, predictions)
    model.fit(features, labels)
    rules = export_text(model, feature_names=list(GROUP[:2]))
    details = "\n".join(
        f"| {x[0]} | {x[1]:g} | {actual} | {predicted} |"
        for x, actual, predicted in zip(features, labels, predictions, strict=True)
    )
    return (
        f"Se reservó una condición completa en cada partición de validación. La exactitud "
        f"balanceada fue {score:.1%} en {len(labels)} condiciones. Las reglas de abajo provienen "
        "del ajuste final con todas las condiciones elegibles.\n\n"
        f"| Retardo (ms) | Pérdida (%) | Etiqueta observada | Predicción fuera de muestra |\n"
        f"| ---: | ---: | --- | --- |\n{details}\n\n```text\n{rules}```"
    )


def analyze(source: Path, include_tree: bool) -> None:
    try:
        run_id, groups, observations = load_run(source)
    except csv.Error as exc:
        raise ValueError(f"CSV inválido: {exc}") from exc
    if len({condition[2] for condition in groups}) != 1:
        raise ValueError("El CSV debe corresponder a una ejecución con tasa fija.")
    bidirectional = observations[0].get("modo_degradacion") == MODE
    category = MODE if bidirectional else "historico_unidireccional"
    processed = Path("data/processed") / category / run_id
    figures = Path("results/figures") / category / run_id
    processed.mkdir(parents=True, exist_ok=True)
    figures.mkdir(parents=True, exist_ok=True)
    summaries, comparisons, series = summarize(groups)
    write_csv(
        processed / "observaciones.csv", tuple(observations[0]), observations
    )
    write_csv(processed / "estadisticas.csv", tuple(summaries[0]), summaries)
    write_csv(processed / "comparaciones.csv", tuple(comparisons[0]), comparisons)
    (processed / "informe.md").write_text(
        report(source, observations, comparisons, include_tree), encoding="utf-8"
    )
    plot(figures, source.name, groups, series, bidirectional)
    print(f"Informe y tablas en {processed}. Gráficos en {figures}.")
