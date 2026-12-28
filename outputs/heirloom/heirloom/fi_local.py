"""Audit next-stop predictions with Future AGI's local Equals evaluator."""

import csv
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path


def local_metric():
    from fi.alk.evals import Equals
    from fi.evals.types import TextMetricInput

    metric = Equals(config={"case_sensitive": True})

    def matches(predicted, actual):
        inputs = TextMetricInput(response=predicted, expected_response=actual)
        return int(metric.compute_one(inputs)["output"])

    return matches


def _score(rows, matches, extra=()):
    counts = dict(decisions=0, baseline=0, inherited=0, gains=0, losses=0)
    counts.update(dict.fromkeys(extra, 0))
    for row in rows:
        if len(row) != 3 + len(extra):
            raise ValueError("Unexpected prediction row length")
        actual, baseline, inherited, *references = row
        if not all(isinstance(stop, str) and stop.strip() for stop in row):
            raise ValueError("Missing stop code in prediction row")
        before = matches(baseline, actual)
        after = matches(inherited, actual)
        for name, reference in zip(extra, references):
            counts[name] += matches(reference, actual)
        counts["decisions"] += 1
        counts["baseline"] += before
        counts["inherited"] += after
        counts["gains"] += int(after > before)
        counts["losses"] += int(after < before)
    return counts


def _examples(cases):
    for case in cases:
        yield case["actual"][0], case["baseline"][0], case["inherited"][0]


def evaluate(report, predictions=None):
    totals = report["totals"]
    routes = report["routes"]
    if not routes or totals["decisions"] <= 0:
        raise ValueError("A nonempty evaluation is required")
    for key in ("decisions", "baseline", "inherited", "zone_first", "wave1", "gains", "losses", "top3"):
        if key in totals and sum(route[key] for route in routes) != totals[key]:
            raise ValueError(f"Route totals disagree for {key}")

    matches = local_metric()
    if predictions is None:
        counts = _score(_examples(report["cases"]), matches)
        scope = "selected_cases"
    elif isinstance(predictions, Path):
        with predictions.open(encoding="utf-8-sig", newline="") as stream:
            rows = csv.reader(stream, delimiter="\t")
            fields = next(rows, [])
            if fields[:3] != ["actual", "baseline", "inherited"] or fields[3:] not in (
                    [], ["wave1", "zone_first"]):
                raise ValueError("Invalid prediction TSV columns")
            counts = _score(rows, matches, fields[3:])
        scope = "full_holdout"
    else:
        counts = _score(predictions, matches)
        scope = "sample_holdout"
    if predictions is not None:
        for key, value in counts.items():
            if value != totals[key]:
                raise ValueError(f"Future AGI rescoring disagrees with the report for {key}")
    n = counts["decisions"]
    if not n:
        raise ValueError("No decisions to evaluate")
    return {
        "evaluator": "fi.alk.evals.Equals",
        "agent_learning_kit": version("agent-learning-kit"),
        "scope": scope,
        "counts": counts,
        "baseline_accuracy": counts["baseline"] / n,
        "inherited_accuracy": counts["inherited"] / n,
        "delta_percentage_points": 100 * (counts["inherited"] - counts["baseline"]) / n,
    }


def evaluate_sample():
    from .amazon import DATA, SPLIT, dataset, infer, train, transfer

    packet = train()["packet"]
    report = transfer(packet["version"])
    rows = (
        (row[4][0], infer(row, 0)[0], infer(row, packet["add_seconds"])[0])
        for route in dataset()["routes"][SPLIT:]
        for row in route["decisions"]
    )
    result = evaluate(report, rows)
    result["sample_sha256"] = sha256(DATA.read_bytes()).hexdigest()
    return result


def evaluate_file(report_path: Path, predictions: Path | None = None):
    data = report_path.read_bytes()
    report = json.loads(data)
    if predictions is not None and report.get("predictions_sha256"):
        if sha256(predictions.read_bytes()).hexdigest() != report["predictions_sha256"]:
            raise ValueError("Prediction digest differs from scored model output")
    result = evaluate(report, predictions)
    result["report_sha256"] = sha256(data).hexdigest()
    if predictions is not None:
        result["predictions_sha256"] = sha256(predictions.read_bytes()).hexdigest()
    return result
