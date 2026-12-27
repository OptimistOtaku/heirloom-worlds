"""Compile one depot, two offices and one observed visit order from four templates."""

import csv
import re
from io import StringIO
from pathlib import Path


_IDS = ("depot", "east", "west")
_POLICY = "Arrive at each office by its listed closing time."
_FILES = {
    "sites_csv": "sites.csv",
    "travel_csv": "travel.csv",
    "history_csv": "history.csv",
    "handbook": "handbook.txt",
}


def example_sources() -> dict:
    """Read the editable example inputs for compile_world."""
    folder = Path(__file__).resolve().parent.parent / "examples"
    return {key: (folder / file).read_text(encoding="utf-8") for key, file in _FILES.items()}


def _lines(text, file):
    if not isinstance(text, str) or not text.strip():
        raise ValueError(f"{file} requires nonempty text.")
    if len(text) > 65536:
        raise ValueError(f"{file} exceeds the 65536-character template limit.")
    return StringIO(text.removeprefix("\ufeff"), newline="")


def _rows(text, file, header):
    """Yield nonempty, single-line records with physical line numbers."""
    reader = csv.reader(_lines(text, file), strict=True)
    columns = header.split(",")
    try:
        if next(reader, None) != columns:
            raise ValueError(f"{file}:1 expected header {header}")
        for row in reader:
            if not row:
                continue
            ref = f"{file}:{reader.line_num}"
            if len(row) != len(columns) or any(
                not cell.strip() or not cell.isprintable() for cell in row
            ):
                raise ValueError(f"{ref} needs one line with all fields filled in ({header}).")
            yield ref, [cell.strip() for cell in row]
    except csv.Error as exc:
        raise ValueError(f"{file}:{reader.line_num} invalid CSV ({exc}).") from exc


def _time(value, ref, *, allow_end=False):
    if allow_end and value == "24:00":
        return 1440
    if not re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]", value):
        raise ValueError(f"{ref} expected a time in HH:MM format, 00:00 to 23:59.")
    return int(value[:2]) * 60 + int(value[3:])


def _minutes(value, ref):
    if not re.fullmatch(r"[0-9]{1,4}", value) or not 1 <= int(value) < 1440:
        raise ValueError(f"{ref} expected 1 to 1439 whole minutes.")
    return int(value)


def compile_world(sites_csv: str, travel_csv: str, history_csv: str, handbook: str) -> dict:
    """Validate the templates and attach citations. History supplies order, never intent."""
    sources = []

    def cite(label, ref, value):
        sources.append({"label": label, "source": ref, "value": value})

    rules = {}
    for line, raw in enumerate(_lines(handbook, "handbook.txt"), 1):
        if not raw.strip():
            continue
        ref = f"handbook.txt:{line}"
        label, _, value = raw.strip().partition(":")
        value = value.strip()
        if label not in ("World", "Departure", "Policy") or not value or not value.isprintable():
            raise ValueError(f"{ref} expected World, Departure or Policy followed by ': ' and a value.")
        if label in rules:
            raise ValueError(f"{ref} duplicate {label}.")
        if label == "Policy" and value != _POLICY:
            raise ValueError(f"{ref} the supported policy is '{_POLICY}'")
        rules[label] = _time(value, ref) if label == "Departure" else value
        cite(label, ref, value)
    if len(rules) != 3:
        raise ValueError("handbook.txt requires World, Departure and Policy.")

    sites = {}
    for ref, (key, name, close, service) in _rows(sites_csv, "sites.csv", "id,name,close,service"):
        if key not in _IDS or key in sites:
            raise ValueError(f"{ref} use each site ID exactly once (depot, east, west).")
        if any(site["name"].casefold() == name.casefold() for site in sites.values()):
            raise ValueError(f"{ref} each site needs a distinct name.")
        if key == "depot" and service != "0":
            raise ValueError(f"{ref} depot service must be 0.")
        sites[key] = {
            "id": key, "name": name, "close": _time(close, ref, allow_end=key == "depot"),
            "service": 0 if key == "depot" else _minutes(service, ref),
        }
        cite(f"{name} ({key})", ref, f"Closes {close}, {service} min service")
    if len(sites) != 3:
        raise ValueError("sites.csv requires depot, east and west.")
    if sites["depot"]["close"] < rules["Departure"]:
        raise ValueError("Departure in handbook.txt is after the depot closes in sites.csv.")

    travel = {key: {} for key in _IDS}
    for ref, (a, b, minutes) in _rows(travel_csv, "travel.csv", "from,to,minutes"):
        if a not in sites or b not in sites or a == b:
            raise ValueError(f"{ref} choose two different site IDs from sites.csv.")
        if b in travel[a]:
            raise ValueError(f"{ref} duplicate trip from {a} to {b}.")
        travel[a][b] = _minutes(minutes, ref)
        cite(f"{sites[a]['name']} to {sites[b]['name']}", ref, f"{minutes} min")
    for a in _IDS:
        for b in _IDS:
            if a != b and b not in travel[a]:
                raise ValueError(f"travel.csv missing trip from {a} to {b}.")

    order = []
    expert = ""
    for ref, (seq, person, key) in _rows(history_csv, "history.csv", "sequence,expert,site"):
        if seq != str(len(order) + 1) or key not in ("east", "west") or key in order:
            raise ValueError(f"{ref} list each office once, in sequence 1 then 2.")
        if order and person != expert:
            raise ValueError(f"{ref} both visits must be by the same expert.")
        expert = person
        order.append(key)
        cite(f"{person}, visit {seq}", ref, sites[key]["name"])
    if len(order) != 2:
        raise ValueError("history.csv needs one visit to each office.")

    gaps = [
        f"The log records {expert}'s visit order without explaining the choice.",
        "The handbook gives arrival deadlines but no rule for choosing the first office.",
    ]
    clock, previous = rules["Departure"], "depot"
    for key in order:
        clock += travel[previous][key]
        if clock > sites[key]["close"]:
            gaps.append(f"With these timings, the logged route misses closing at {sites[key]['name']}.")
        clock += sites[key]["service"]
        previous = key

    return {
        "name": rules["World"], "sites": [sites[key] for key in _IDS], "travel": travel,
        "start": rules["Departure"], "expert_first": order[0], "expert": expert,
        "sources": sources, "gaps": gaps,
    }
