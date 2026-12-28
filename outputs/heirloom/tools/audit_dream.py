"""Rescore Dream inheritance and revocation with offline Future AGI Equals."""

import argparse
from hashlib import sha256
from importlib.metadata import version
from io import BytesIO
import json
import os
from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parents[1]


def score(original, predictions, matches):
    if original.readline().rstrip(b"\r\n") != b"actual\tbaseline\tinherited\twave1\tzone_first":
        raise ValueError("Invalid original prediction columns")
    if predictions.readline().rstrip(b"\r\n") != b"actual\tbase\tinherited\trevoked":
        raise ValueError("Invalid Dream prediction columns")
    counts = dict(decisions=0, base=0, inherited=0, revoked=0, changed=0, gains=0, losses=0)
    for line, (old, new) in enumerate(zip(original, predictions, strict=True), 2):
        recorded, _, prior, _, _ = old.decode("ascii").rstrip("\r\n").split("\t")
        row = new.decode("ascii").rstrip("\r\n")
        if not re.fullmatch(r"[A-Z]{2}(\t[A-Z]{2}){3}", row):
            raise ValueError(f"Invalid stop codes on line {line}")
        actual, base, inherited, revoked = row.split("\t")
        if recorded != actual or prior != base:
            raise ValueError(f"Historical label or base changed on line {line}")
        if revoked != base:
            raise ValueError(f"Revocation failed on line {line}")
        before = matches(base, actual)
        after = matches(inherited, actual)
        counts["decisions"] += 1
        counts["base"] += before
        counts["inherited"] += after
        counts["revoked"] += matches(revoked, actual)
        counts["changed"] += base != inherited
        counts["gains"] += after > before
        counts["losses"] += before > after
    return counts


def audit(report_data, dream_data, original, predictions, matches):
    report = json.loads(report_data)
    dream = json.loads(dream_data)
    original_hash = sha256(original).hexdigest()
    prediction_hash = sha256(predictions).hexdigest()
    if original_hash != report["predictions_sha256"] or original_hash != dream["base_predictions_sha256"]:
        raise ValueError("Original prediction digest mismatch")
    if prediction_hash != dream["predictions_sha256"]:
        raise ValueError("Dream prediction digest mismatch")
    if dream["base_version"] != report["version"]:
        raise ValueError("Wrong base version")
    counts = score(BytesIO(original), BytesIO(predictions), matches)
    if not counts["decisions"] or counts["decisions"] != report["totals"]["decisions"]:
        raise ValueError("Wrong evaluation population")
    if counts["base"] != report["totals"]["inherited"] or counts["revoked"] != counts["base"]:
        raise ValueError("Base or revoked score mismatch")
    for key, value in counts.items():
        if value != dream["totals"][key]:
            raise ValueError(f"Dream score mismatch for {key}")
    return {
        "evaluator": "fi.alk.evals.Equals",
        "agent_learning_kit": version("agent-learning-kit"),
        "scope": "full_holdout",
        "comparisons": 3 * counts["decisions"],
        "counts": counts,
        "report_sha256": sha256(report_data).hexdigest(),
        "dream_sha256": sha256(dream_data).hexdigest(),
        "base_predictions_sha256": original_hash,
        "predictions_sha256": prediction_hash,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sdk", type=Path, required=True)
    parser.add_argument("--predictions", type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(ROOT))
    from tools.evaluate_local import offline

    sys.addaudithook(offline)
    for key in list(os.environ):
        if key not in {"SYSTEMROOT", "APPDATA", "USERPROFILE", "HOME", "PATH"}:
            del os.environ[key]
    os.environ.update(LITELLM_LOCAL_MODEL_COST_MAP="True", LITELLM_TELEMETRY="False",
                      DO_NOT_TRACK="1", PYTHON_DOTENV_DISABLED="1", HF_HUB_OFFLINE="1")
    sys.path[1:1] = [str(args.sdk / "imports"), str(args.sdk)]
    from heirloom.fi_local import local_metric

    try:
        result = audit(
            (ROOT / "data/full_report.json").read_bytes(),
            (ROOT / "data/dream.json").read_bytes(),
            args.predictions.with_name("predictions.tsv").read_bytes(),
            args.predictions.read_bytes(),
            local_metric(),
        )
    except (OSError, ValueError, KeyError, ImportError, RuntimeError) as exc:
        parser.error(f"{exc} (see FI_LOCAL.md)")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
