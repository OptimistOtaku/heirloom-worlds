"""Verify search and deferral decisions with offline Future AGI Equals."""

import argparse
from ast import literal_eval
from hashlib import sha256
from importlib.metadata import version
from io import BytesIO
import json
import os
from pathlib import Path
import re
import struct
import sys
from zipfile import BadZipFile, ZipFile


ROOT = Path(__file__).resolve().parents[1]


def array(archive, name):
    """Read the compiler's C-order NPY v1 entries without importing NumPy in the SDK."""
    raw = archive.read(name + ".npy")
    if raw[:8] != b"\x93NUMPY\x01\x00":
        raise ValueError(f"Unexpected NPY format for {name}")
    start = 10 + int.from_bytes(raw[8:10], "little")
    header = literal_eval(raw[10:start].decode("ascii"))
    if header["fortran_order"]:
        raise ValueError(f"Unexpected array layout for {name}")
    return header["descr"], header["shape"], raw[start:]


def shortlists(folder):
    """Reconstruct eligible stops from Amazon and original shortlists from frozen shards."""
    source = (folder / "actual_sequences.json").read_bytes()
    manifest = json.loads((ROOT / "data/inputs.json").read_bytes())
    if sha256(source).hexdigest() != manifest["eval/actual_sequences.json"]["sha256"]:
        raise ValueError("Evaluation sequence digest mismatch")
    sequences = json.loads(source)
    choices = folder / "choices"
    index = json.loads((choices / "index.json").read_bytes())
    for part in range(index["parts"]):
        with ZipFile(choices / f"part-{part:03d}.npz") as archive:
            dtype, shape, data = array(archive, "meta")
            if shape or dtype != f"<U{len(data) // 4}":
                raise ValueError("Invalid route metadata")
            routes = json.loads(data.decode("utf-32-le"))
            rows = sum(len(route["stops"]) - 1 for route in routes)
            picks, flags = array(archive, "candidates"), array(archive, "mask")
        if picks[:2] != ("<i2", (rows, 12)) or flags[:2] != ("|b1", (rows, 12)):
            raise ValueError("Invalid shortlist arrays")
        candidates = struct.iter_unpack("<12h", picks[2])
        masks = struct.iter_unpack("12B", flags[2])
        for route in routes:
            order = sequences.pop(route["id"])["actual"]
            codes = route["codes"]
            recorded = sorted(order, key=order.get)
            if codes != sorted(order) or [codes[i] for i in route["stops"]] != recorded:
                raise ValueError("Route metadata disagrees with the recorded sequence")
            remaining = set(recorded[1:])
            for actual in recorded[1:]:
                indices, mask = next(candidates), next(masks)
                size = min(12, len(remaining))
                if mask != (1,) * size + (0,) * (12 - size):
                    raise ValueError("Invalid shortlist mask")
                shortlist = {codes[i] for i in indices[:size] if 0 <= i < len(codes)}
                if len(shortlist) != size or not shortlist <= remaining:
                    raise ValueError("Invalid shortlist membership")
                yield actual, shortlist, remaining
                remaining.remove(actual)
        if next(candidates, None) or next(masks, None):
            raise ValueError("Extra shortlist rows")
    if sequences:
        raise ValueError("Incomplete evaluation routes")


def score(original, predictions, choices, matches):
    if original.readline().rstrip(b"\r\n") != b"actual\tbase\tinherited\trevoked":
        raise ValueError("Invalid Dream prediction columns")
    if predictions.readline().rstrip(b"\r\n") != b"actual\tbase\tproposal\tmissing\texpanded\task":
        raise ValueError("Invalid search prediction columns")
    counts = dict(decisions=0, base=0, proposal=0, missing=0, expanded=0, recovered=0,
                  rescued=0, asked=0, auto_matches=0, asked_errors=0, asked_missing=0,
                  gains=0, losses=0)
    for line, (old, new, state) in enumerate(zip(original, predictions, choices, strict=True), 2):
        recorded, _, inherited, _ = old.decode("ascii").rstrip("\r\n").split("\t")
        row = new.decode("ascii").rstrip("\r\n")
        if not re.fullmatch(r"[A-Z]{2}(\t[A-Z]{2}){2}(\t[01]){3}", row):
            raise ValueError(f"Invalid search prediction on line {line}")
        actual, base, proposal, missing, expanded, ask = row.split("\t")
        truth, shortlist, remaining = state
        if actual != recorded or actual != truth or base != inherited:
            raise ValueError(f"Historical label or inherited choice changed on line {line}")
        if base not in shortlist or proposal not in remaining:
            raise ValueError(f"Ineligible stop on line {line}")
        if int(missing) != (actual not in shortlist):
            raise ValueError(f"Wrong missing flag on line {line}")
        if expanded == "0" and base != proposal:
            raise ValueError(f"Changed choice without expansion on line {line}")
        before = matches(base, actual)
        after = matches(proposal, actual)
        counts["decisions"] += 1
        counts["base"] += before
        counts["proposal"] += after
        counts["missing"] += int(missing)
        counts["expanded"] += int(expanded)
        counts["recovered"] += missing == expanded == "1"
        counts["rescued"] += missing == "1" and after
        counts["asked"] += int(ask)
        counts["auto_matches"] += ask == "0" and after
        counts["asked_errors"] += ask == "1" and not after
        counts["asked_missing"] += ask == missing == "1"
        counts["gains"] += after > before
        counts["losses"] += before > after
    return counts


def audit(dream_data, search_data, original, predictions, choices, matches):
    dream = json.loads(dream_data)
    search = json.loads(search_data)
    original_hash = sha256(original).hexdigest()
    prediction_hash = sha256(predictions).hexdigest()
    if original_hash != dream["predictions_sha256"] or original_hash != search["base_predictions_sha256"]:
        raise ValueError("Dream prediction digest mismatch")
    if prediction_hash != search["predictions_sha256"]:
        raise ValueError("Search prediction digest mismatch")
    counts = score(BytesIO(original), BytesIO(predictions), choices, matches)
    if not counts["decisions"] or counts["decisions"] != dream["totals"]["decisions"]:
        raise ValueError("Wrong evaluation population")
    if counts["base"] != dream["totals"]["inherited"]:
        raise ValueError("Inherited score mismatch")
    for key, value in counts.items():
        if type(search["totals"][key]) is not int or search["totals"][key] != value:
            raise ValueError(f"Search score mismatch for {key}")
    return {
        "evaluator": "fi.alk.evals.Equals",
        "agent_learning_kit": version("agent-learning-kit"),
        "scope": "full_holdout",
        "comparisons": 2 * counts["decisions"],
        "counts": counts,
        "dream_sha256": sha256(dream_data).hexdigest(),
        "search_sha256": sha256(search_data).hexdigest(),
        "base_predictions_sha256": original_hash,
        "predictions_sha256": prediction_hash,
    }


def disable_sockets(event, args):
    if event == "socket.__new__":
        raise RuntimeError("Sockets are disabled during the search audit")


def offline_metric(sdk):
    sys.path.insert(0, str(ROOT))
    from tools.evaluate_local import offline

    sys.addaudithook(offline)
    sys.addaudithook(disable_sockets)
    for key in list(os.environ):
        if key not in {"SYSTEMROOT", "APPDATA", "USERPROFILE", "HOME", "PATH"}:
            del os.environ[key]
    os.environ.update(LITELLM_LOCAL_MODEL_COST_MAP="True", LITELLM_TELEMETRY="False",
                      DO_NOT_TRACK="1", PYTHON_DOTENV_DISABLED="1", HF_HUB_OFFLINE="1")
    sys.path[1:1] = [str(sdk / "imports"), str(sdk)]
    from heirloom.fi_local import local_metric

    return local_metric()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sdk", type=Path, required=True)
    parser.add_argument("--predictions", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = audit(
            (ROOT / "data/dream.json").read_bytes(),
            (ROOT / "data/search.json").read_bytes(),
            args.predictions.with_name("dream.tsv").read_bytes(),
            args.predictions.read_bytes(),
            shortlists(args.predictions.parent / "eval"),
            offline_metric(args.sdk),
        )
    except (OSError, ValueError, KeyError, ImportError, RuntimeError, BadZipFile) as exc:
        parser.error(f"{exc} (see FI_LOCAL.md)")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
