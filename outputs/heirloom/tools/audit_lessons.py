"""Verify lesson inheritance and exact revocation with offline Future AGI Equals."""

import argparse
from hashlib import sha256
from importlib.metadata import version
from io import BytesIO
import json
from pathlib import Path
import re
import sys
from zipfile import BadZipFile


ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))

from heirloom.skill import version as packet_version
from tools.audit_search import offline_metric, shortlists


POPULATION = (430179, 3052)


def score(original, predictions, choices, matches):
    if original.readline().rstrip(b"\r\n") != b"actual\tbase\tproposal\tmissing\texpanded\task":
        raise ValueError("Invalid search prediction columns")
    if predictions.readline().rstrip(b"\r\n") != b"actual\tbase\tinherited\trevoked":
        raise ValueError("Invalid lesson prediction columns")
    counts = dict(decisions=0, base=0, inherited=0, revoked=0, gains=0, losses=0,
                  changed=0, restored=0)
    by_route = dict(wins=0, ties=0, losses=0)
    delta = 0
    rows = zip(original, predictions, choices, strict=True)
    for line, (old, new, state) in enumerate(rows, 2):
        recorded, incumbent, proposal, missing, expanded, _ = old.decode("ascii").rstrip("\r\n").split("\t")
        row = new.decode("ascii").rstrip("\r\n")
        if not re.fullmatch(r"[A-Z]{2}(\t[A-Z]{2}){3}", row):
            raise ValueError(f"Invalid lesson stop codes on line {line}")
        actual, base, inherited, revoked = row.split("\t")
        truth, shortlist, remaining = state
        if actual != truth or actual != recorded or base != proposal:
            raise ValueError(f"Historical label or search proposal changed on line {line}")
        if (incumbent not in shortlist or base not in remaining or
                (expanded == "0" and base != incumbent) or int(missing) != (truth not in shortlist)):
            raise ValueError(f"Invalid search choices on line {line}")
        # A previous expansion can stand. The lesson may only switch to a shortlisted stop.
        if inherited != base and inherited not in shortlist:
            raise ValueError(f"Lesson change outside the shortlist on line {line}")
        if expanded=="1" and inherited!=base:
            raise ValueError(f"Lesson changed an expanded search on line {line}")
        if revoked != base:
            raise ValueError(f"Revocation failed on line {line}")
        before = matches(base, actual)
        after = matches(inherited, actual)
        removed = matches(revoked, actual)
        counts["decisions"] += 1
        counts["base"] += before
        counts["inherited"] += after
        counts["revoked"] += removed
        counts["gains"] += after > before
        counts["losses"] += before > after
        counts["changed"] += inherited != base
        counts["restored"] += revoked == base
        delta += after - before
        # The verified Amazon sequence reaches a singleton exactly once per route.
        if len(remaining) == 1:
            by_route["wins" if delta > 0 else "losses" if delta < 0 else "ties"] += 1
            delta = 0
    return counts, by_route


def audit(search_data, lesson_data, skill_data, original, predictions, choices, matches):
    search = json.loads(search_data)
    lessons = json.loads(lesson_data)
    skill = json.loads(skill_data)
    if not (packet_version(skill) == skill["version"] == lessons["version"]):
        raise ValueError("Lesson packet version mismatch")
    if not (search["version"] == lessons["base_version"] == skill["base_version"]):
        raise ValueError("Search version mismatch")
    original_hash = sha256(original).hexdigest()
    prediction_hash = sha256(predictions).hexdigest()
    if not (original_hash == search["predictions_sha256"] == lessons["base_predictions_sha256"]):
        raise ValueError("Search prediction digest mismatch")
    if prediction_hash != lessons["predictions_sha256"]:
        raise ValueError("Lesson prediction digest mismatch")
    counts, by_route = score(BytesIO(original), BytesIO(predictions), choices, matches)
    if (counts["decisions"], sum(by_route.values())) != POPULATION:
        raise ValueError("Wrong evaluation population")
    if (counts["decisions"] != search["totals"]["decisions"] or
            counts["base"] != search["totals"]["proposal"] or counts["revoked"] != counts["base"]):
        raise ValueError("Search or revoked score mismatch")
    for group, observed in (("totals", counts), ("by_route", by_route)):
        for key, value in observed.items():
            expected = lessons[group][key]
            if type(expected) is not int or expected != value:
                raise ValueError(f"Lesson score mismatch for {group}.{key}")
    return {
        "evaluator": "fi.alk.evals.Equals",
        "agent_learning_kit": version("agent-learning-kit"),
        "scope": "full_holdout",
        "comparisons": 3 * counts["decisions"],
        "counts": counts,
        "by_route": by_route,
        "search_sha256": sha256(search_data).hexdigest(),
        "lessons_sha256": sha256(lesson_data).hexdigest(),
        "skill_sha256": sha256(skill_data).hexdigest(),
        "predictions_sha256": prediction_hash,
        "base_predictions_sha256": original_hash,
    }


def frozen_search(data):
    report = (data / "search.json").read_bytes()
    search = json.loads(report)
    packet = json.loads((data / "search_skill.json").read_bytes())
    receipt = json.loads((data / "search_receipt.json").read_bytes())
    if not (packet_version(packet) == packet["version"] == search["version"]):
        raise ValueError("Search packet version mismatch")
    if (sha256(report).hexdigest() != receipt["search_sha256"] or
            search["predictions_sha256"] != receipt["predictions_sha256"]):
        raise ValueError("Search baseline differs from its receipt")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sdk", type=Path, required=True)
    parser.add_argument("--predictions", type=Path, required=True)
    args = parser.parse_args()
    data = ROOT / "data"
    try:
        result = audit(
            frozen_search(data),
            (data / "lessons.json").read_bytes(),
            (data / "lesson_skill.json").read_bytes(),
            args.predictions.with_name("search.tsv").read_bytes(),
            args.predictions.read_bytes(),
            shortlists(args.predictions.parent / "eval"),
            offline_metric(args.sdk),
        )
    except (OSError, ValueError, KeyError, ImportError, RuntimeError, BadZipFile) as exc:
        parser.error(f"{exc} (see FI_LOCAL.md)")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
