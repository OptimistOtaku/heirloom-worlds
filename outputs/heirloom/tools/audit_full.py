"""Read-only audit of the two original Amazon route and sequence partitions.

Run with Python 3.11+ and --root pointing to the directory containing train/
and eval/. No predictions, raw identifiers or visit orders leave the audit.
"""

import argparse
import hashlib
import json
import math
from datetime import date, time
from pathlib import Path
from statistics import median
from uuid import UUID


PROJECT = Path(__file__).resolve().parents[1]
DEFAULT_ROOT = PROJECT.parents[1] / "work" / "amazon-full"
PUBLISHED = {"train": 6112, "eval": 3072}
SNAPSHOT = {"train": 6112, "eval": 3052}


def _unique(pairs):
    """Reject duplicate object keys before the decoder can silently overwrite them."""
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate JSON key in source data.")
    return result


def _read(path):
    with path.open(encoding="utf-8") as source:
        return json.load(source, object_pairs_hook=_unique)


def _missing(value):
    return value is None or value == "" or (isinstance(value, float) and math.isnan(value))


def _legacy():
    """Compare IDs and coarse metadata without inspecting any candidate outcomes."""
    routes = _read(PROJECT / "data" / "amazon.json")["routes"]
    ids = {r["id"] for r in routes}
    if len(ids) != 13 or len(routes) != 13:
        raise ValueError("Expected 13 distinct legacy routes.")
    signatures = {(r["date"], r["station"], r["departure"], len(r["decisions"])) for r in routes}
    return ids, signatures


def _check_sequence(stops, order):
    """Check validity only. Do not derive features from recorded positions."""
    if stops.keys() != order.keys() or len(stops) < 2:
        raise ValueError("Incomplete stop coverage or empty delivery route.")
    if any(type(pos) is not int for pos in order.values()) or set(order.values()) != set(range(len(stops))):
        raise ValueError("Sequence positions must form a zero-based permutation.")
    origins = [key for key, stop in stops.items() if stop["type"] == "Station"]
    if len(origins) != 1 or order[origins[0]] != 0:
        raise ValueError("Expected a single station at sequence position zero.")


def _split(folder, expected, legacy_ids, signatures):
    routes = _read(folder / "route_data.json")
    sequences = _read(folder / "actual_sequences.json")
    if len(routes) != expected or routes.keys() != sequences.keys():
        raise ValueError(f"{folder.name} requires {expected} matching route and sequence IDs.")
    dates, stations, lengths = set(), set(), []
    missing_scores = missing_zones = partial_routes = no_zones = legacy_matches = 0
    for index, (rid, route) in enumerate(routes.items(), 1):
        try:
            if rid != "RouteID_" + str(UUID(rid.removeprefix("RouteID_"))):
                raise ValueError("Malformed route ID.")
            day, station = route["date_YYYY_MM_DD"], route["station_code"]
            departure = route["departure_time_utc"]
            if date.fromisoformat(day).year != 2018 or time.fromisoformat(departure).isoformat() != departure:
                raise ValueError("Invalid route date or departure.")
            if not isinstance(station, str) or not station.strip():
                raise ValueError("Missing station code.")
            dates.add(day)
            stations.add(station)
            missing_scores += _missing(route.get("route_score"))
            stops = route["stops"]
            _check_sequence(stops, sequences[rid]["actual"])
            count = len(stops) - 1
            lengths.append(count)
            legacy_matches += (day, station, departure, count) in signatures
            unknown = 0
            for key, stop in stops.items():
                if not key.strip() or stop["type"] not in ("Station", "Dropoff"):
                    raise ValueError("Invalid stop identifier or type.")
                if stop["type"] == "Dropoff":
                    zone = stop.get("zone_id")
                    if _missing(zone):
                        unknown += 1
                    elif not isinstance(zone, str) or not zone.strip():
                        raise ValueError("Invalid zone ID.")
            missing_zones += unknown
            partial_routes += unknown > 0
            no_zones += unknown == count
        except (KeyError, ValueError, AttributeError, TypeError) as exc:
            raise ValueError(f"{folder.name} record {index} failed validation ({exc}).") from None

    total = sum(lengths)
    report = {
        "routes": len(routes), "valid_sequences": len(sequences), "station_origins": len(routes),
        "stops_including_stations": total + len(routes), "dropoffs": total,
        "dropoffs_per_route": {"min": min(lengths), "median": median(lengths), "max": max(lengths)},
        "dates": {"first": min(dates), "last": max(dates), "distinct": len(dates)},
        "distinct_stations": len(stations), "routes_missing_score": missing_scores,
        "dropoffs_missing_zone": missing_zones, "dropoffs_with_zone": total - missing_zones,
        "routes_missing_any_dropoff_zone": partial_routes,
        "routes_missing_all_dropoff_zones": no_zones,
        "legacy_route_id_matches": len(legacy_ids.intersection(routes)),
        "legacy_metadata_matches": legacy_matches,
    }
    return report, set(routes), dates, stations


def audit(root=DEFAULT_ROOT):
    """Validate each split separately so the two raw datasets never coexist in memory."""
    legacy_ids, signatures = _legacy()
    train, train_ids, train_dates, train_stations = _split(
        root / "train", SNAPSHOT["train"], legacy_ids, signatures)
    evaluation, eval_ids, eval_dates, eval_stations = _split(
        root / "eval", SNAPSHOT["eval"], legacy_ids, signatures)
    overlap = train_ids & eval_ids
    if overlap:
        raise ValueError(f"Found {len(overlap)} route IDs shared between training and evaluation.")
    digests = {}
    for split in SNAPSHOT:
        for name in ("route_data.json", "actual_sequences.json"):
            with (root / split / name).open("rb") as source:
                digests[f"{split}/{name}"] = hashlib.file_digest(source, "sha256").hexdigest()
    return {
        "train": train, "eval": evaluation,
        "input_sha256": digests,
        "published_route_counts": dict(PUBLISHED),
        "shortfall_vs_published": {"train": PUBLISHED["train"] - len(train_ids),
                                    "eval": PUBLISHED["eval"] - len(eval_ids)},
        "distinct_routes": len(train_ids | eval_ids),
        "shared_route_ids": len(overlap),
        "shared_dates": len(train_dates & eval_dates),
        "shared_stations": len(train_stations & eval_stations),
        "legacy_routes": len(legacy_ids),
        "legacy_ids_absent_from_both": len(legacy_ids - train_ids - eval_ids),
        "caveats": [
            "Both evaluation files contain 3,052 routes, 20 fewer than the published 3,072. The cause is unknown.",
            "Distinct route IDs do not establish independence of drivers, stations or locations.",
            "Legacy metadata matches use date, station, UTC departure and dropoff count. Collisions are possible.",
            "Zone coverage excludes stations. Missing fields, null, NaN and empty strings count as missing.",
            "Sequence checks establish structural validity only. This audit excludes packages and travel matrices.",
        ],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    args = parser.parse_args()
    try:
        print(json.dumps(audit(args.root), indent=2, allow_nan=False))
    except (OSError, ValueError) as error:
        parser.error(str(error))
