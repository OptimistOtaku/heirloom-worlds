"""Validate the small, non-executable Kaggle output and its portable readout."""
from hashlib import sha256
import json
from math import fsum, isclose, isfinite, hypot
from pathlib import Path
import struct

from heirloom.action_policy import ATOMS
from heirloom.arena import DATA
from heirloom.corrections import require
from tools.kaggle_fit import MODELS
from tools.pack_training import SOURCE

SHAPES = {"llama": (31, 14336), "qwen": (35, 12288)}
ADAPTERS = DATA / "adapters"


def check_weights(raw, key):
    """Accept just the two declared float matrices. Never unpickle model exports."""
    require(8 < len(raw) < 100000, "Invalid adapter size")
    length = struct.unpack_from("<Q", raw)[0]
    require(0 < length <= 4096 and length % 8 == 0 and length + 8 < len(raw), "Invalid header")
    header = json.loads(raw[8:8 + length])
    model, revision = MODELS[key]
    layer_id, hidden = SHAPES[key]
    layer = f"model.layers.{layer_id}.mlp.down_proj"
    require(header.pop("__metadata__") == dict(base=model, revision=revision,
                                              scale="1", evidence=SOURCE), "Adapter binding changed")
    start = 0
    for suffix, shape in (("A", [1, hidden]), ("B", [4096, 1])):
        stop = start + 4 * shape[0] * shape[1]
        desc = header.pop(layer + ".lora_" + suffix + ".weight")
        require(desc == dict(dtype="F32", shape=shape, data_offsets=[start, stop]), "Wrong projection")
        values = [x for x, in struct.iter_unpack("<f", raw[8+length+start:8+length+stop])]
        norm2 = fsum(x*x for x in values)
        require(isfinite(norm2) and norm2 > 0, "Bad projection values")
        if suffix == "B":
            require(isclose(norm2, 1, abs_tol=1e-5), "Unexpected readout norm")
        start = stop
    require(not header and len(raw) == 8 + length + start, "Unexpected weights")
    return layer, hidden


def validate(info, raw, key, pairs):
    model, revision = MODELS[key]
    layer, hidden = check_weights(raw, key)
    require(info["format"] == "heirloom.rank1/1" and info["model"] == model
            and info["revision"] == revision and info["layer"] == layer
            and info["hidden"] == hidden and info["width"] == 4096
            and info["weights"] == sha256(raw).hexdigest() and info["evidence"] == SOURCE,
            "Wrong checkpoint or training inputs")
    require(info["gpu"] and info["peak_bytes"] > 0 and info["seed"] == 8127
            and 0 <= info["parity"] <= .08 and 0 <= info["reload_max_error"] <= 1e-6,
            "Missing or inconsistent forward pass")
    require([h["penalty"] for h in info["history"]] == [1e-3, 1e-6, 1e-9],
            "Incomplete schedule")
    for stats in [info["before"], *info["history"], info["after"]]:
        logits = stats["logits"]
        require(len(logits) == len(ATOMS) and all(type(x) is float and isfinite(x) for x in logits),
                "Invalid vocabulary readout")
        margins = [fsum(x*y for x, y in zip(row, logits, strict=True)) for row, _ in pairs]
        require(stats["comparisons"] == len(pairs)
                and stats["wins"] == sum(m > 0 for m in margins)
                and isclose(stats["min_margin"], min(margins), abs_tol=1e-8),
                "Training margin mismatch")
    require(info["before"]["logits"] != info["after"]["logits"], "Readout was unchanged")


def load_adapters(directory: Path = ADAPTERS):
    payload = (DATA / "training_preferences.json").read_bytes()
    require(sha256(payload).hexdigest() == SOURCE, "Training input hash changed")
    evidence = json.loads(payload)
    require(evidence["atoms"] == list(ATOMS), "Evidence vocabulary changed")
    policies, hashes = {}, {}
    for key in MODELS:
        report = (directory / (key + ".json")).read_bytes()
        raw = (directory / (key + ".safetensors")).read_bytes()
        info = json.loads(report)
        validate(info, raw, key, evidence["pairs"])
        hashes[key] = dict(weights=info["weights"], report=sha256(report).hexdigest())
        for stage in ("before", "after"):
            policies[key + "_" + stage] = tuple(info[stage]["logits"])
    control = (directory / "linear.json").read_bytes()
    info = json.loads(control)
    weights = tuple(info["logits"])
    require(info["evidence"] == SOURCE and len(weights) == len(ATOMS)
            and all(isfinite(v) for v in weights)
            and all(fsum(x*y for x, y in zip(row, weights, strict=True)) >= (1-1e-6)*hypot(*row)
                    for row, _ in evidence["pairs"]), "Invalid linear control")
    policies["linear"] = weights
    hashes["linear"] = dict(report=sha256(control).hexdigest())
    return policies, hashes
