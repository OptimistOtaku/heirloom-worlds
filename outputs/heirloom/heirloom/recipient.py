"""Portable correction rules. The isolated interpreter receives one JSON line
followed by little-endian (predicate flags, baseline, alternative) records.
"""
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import sys


_ROW = struct.Struct("<QHH")
_MAX_BYTES = 430_179 * _ROW.size
_MAX_HEADER = 8192
_FORMAT = "heirloom.correction/1"


def _revision(value):
    return type(value) is str and re.fullmatch("[0-9a-f]{16}", value)


def packet(base_version, schema, rules):
    """Bind a canonical ordered list of conjunctions to a planner and vocabulary."""
    if not _revision(base_version) or not _revision(schema):
        raise ValueError("Invalid planner or predicate revision.")
    if type(rules) is not list or len(rules) > 64:
        raise ValueError("Expected a list of at most 64 rules.")
    copies = []
    previous = (0, 0)
    for rule in rules:
        if type(rule) is not dict or rule.keys() != {"on", "off"}:
            raise ValueError("Expected on and off masks.")
        on, off = rule["on"], rule["off"]
        if any(type(mask) is not int or not 0 <= mask < 2**64 for mask in (on, off)):
            raise ValueError("Invalid unsigned mask.")
        if on & off or (on, off) <= previous:
            raise ValueError("Rules must be nonempty, consistent, unique and sorted.")
        previous = (on, off)
        copies.append({"on": on, "off": off})
    result = dict(format=_FORMAT, base_version=base_version, schema=schema, rules=copies)
    material = json.dumps(result, sort_keys=True, separators=(",", ":")).encode()
    result["version"] = hashlib.sha256(material).hexdigest()[:16]
    return result


def _validate(skill, base_version, schema):
    if type(skill) is not dict or skill.keys() != {"format", "version", "base_version", "schema", "rules"}:
        raise ValueError("Invalid correction packet fields.")
    expected = packet(base_version, schema, skill["rules"])
    if skill != expected:
        raise ValueError("Modified or incompatible correction packet.")
    return expected


def run(packet, observations: bytes, *, base_version: str, schema: str) -> bytes:
    """Run one fresh recipient. Each output byte selects the baseline (0) or alternative (1)."""
    checked = _validate(packet, base_version, schema)
    if type(observations) is not bytes or len(observations) > _MAX_BYTES or len(observations) % _ROW.size:
        raise ValueError("Invalid observation stream.")
    header = json.dumps(checked, separators=(",", ":")).encode() + b"\n"
    try:
        result = subprocess.run(
            [sys.executable, "-I", "-S", "-B", str(Path(__file__).resolve())],
            input=header + observations, capture_output=True, env={}, timeout=30,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise ValueError("Recipient unavailable.") from error
    if (result.returncode or len(result.stdout) != len(observations) // _ROW.size
            or result.stdout.strip(b"\x00\x01")):
        raise ValueError("Recipient rejected the stream or returned invalid choices.")
    return result.stdout


def _interpret():
    source = sys.stdin.buffer
    header = source.readline(_MAX_HEADER)
    if not header.endswith(b"\n"):
        raise ValueError("Invalid header.")
    skill = json.loads(header)
    _validate(skill, skill["base_version"], skill["schema"])
    # With disjoint positive and negative masks, a single masked comparison
    # checks every literal in a rule, including required absent predicates.
    rules = [(r["on"] | r["off"], r["on"]) for r in skill["rules"]]
    rows = source.read(_MAX_BYTES + 1)
    if len(rows) > _MAX_BYTES or len(rows) % _ROW.size:
        raise ValueError("Invalid record count.")
    choices = bytearray(len(rows) // _ROW.size)
    for index, (flags, baseline, alternative) in enumerate(_ROW.iter_unpack(rows)):
        if baseline >= 676 or alternative >= 676:
            raise ValueError("Invalid stop code.")
        if baseline != alternative:
            for mask, required in rules:
                if flags & mask == required:
                    choices[index] = 1
                    break
    sys.stdout.buffer.write(choices)


if __name__ == "__main__":
    _interpret()
