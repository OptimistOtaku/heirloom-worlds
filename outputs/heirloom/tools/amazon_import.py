"""Reproduce the compact Amazon research extract. See DATA.md for terms."""
import argparse
import hashlib
import json
import math
from pathlib import Path
from urllib.request import urlopen

BASE = "https://amazon-last-mile-challenges.s3.us-west-2.amazonaws.com/almrrc2021/almrrc2021-data-training/"
FILES = ("model_apply_inputs/new_route_data.json", "model_apply_inputs/new_travel_times.json",
         "model_apply_inputs/new_package_data.json", "model_score_inputs/new_actual_sequences.json")
TARGET = Path(__file__).resolve().parents[1] / "data" / "amazon.json"


def extract(routes, times, packages, sequences):
    if not (routes.keys() == times.keys() == packages.keys() == sequences.keys()):
        raise ValueError("Route identifiers do not align across the four files.")
    rows = []
    for rid, route in sorted(routes.items()):
        stops = route["stops"]
        order = sequences[rid]["actual"]
        if set(stops) != set(order) or sorted(order.values()) != list(range(len(order))):
            raise ValueError("Incomplete sequence " + rid)
        keys = sorted(order, key=order.get)
        if stops[keys[0]]["type"] != "Station":
            raise ValueError("Missing starting station")
        def zone(key):
            z = stops[key]["zone_id"]
            return z if isinstance(z, str) and z else None
        def seconds(a, b):
            travel = times[rid][a][b]
            if not math.isfinite(travel) or travel < 0:
                raise ValueError("Invalid travel duration.")
            return int(round(travel * 10))
        def service(key):
            return int(round(sum(p["planned_service_time_seconds"]
                                 for p in packages[rid][key].values()) * 10))
        def option(a, b):
            return [b, zone(b), seconds(a, b)] if b else None
        decisions = []
        for idx in range(len(keys)-1):
            a, actual = keys[idx:idx+2]
            # Only two minima are necessary for any nonnegative zone switching cost.
            # Do not use actual order to break ties. Every unvisited stop competes.
            same, different = [], []
            for b in keys[idx+1:]:
                group = same if zone(a) and zone(a) == zone(b) else different
                group.append((seconds(a, b), b))
            inside = min(same)[1] if same else None
            outside = min(different)[1] if different else None
            decisions.append([a, zone(a), option(a, inside), option(a, outside),
                              option(a, actual), service(actual), len(packages[rid][actual])])
        rows.append(dict(id=rid, date=route["date_YYYY_MM_DD"], station=route["station_code"],
                         departure=route["departure_time_utc"], decisions=decisions))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--from-dir", type=Path, help="Use local files by basename instead of AWS.")
    parser.add_argument("--verify", action="store_true", help="Check the extract without overwriting.")
    args = parser.parse_args()
    contents, hashes = [], {}
    for name in FILES:
        if args.from_dir:
            data = (args.from_dir / Path(name).name).read_bytes()
        else:
            with urlopen(BASE+name, timeout=75) as source:
                data = source.read(12_000_000)
        hashes[name] = hashlib.sha256(data).hexdigest()
        contents.append(json.loads(data))
    routes = extract(*contents)
    result = dict(source=BASE, sha256=hashes, routes=routes,
                  credit="2021 Amazon Last Mile Routing Research Challenge Dataset. "
                         "Copyright Amazon.com, Inc. or its affiliates. CC BY-NC 4.0. "
                         "Adapted by Heirloom Worlds. See DATA.md.")
    encoded = (json.dumps(result, separators=(",", ":"), allow_nan=False) + "\n").encode()
    if args.verify:
        if encoded != TARGET.read_bytes():
            raise SystemExit("Input or transformation changed. Review before updating.")
    else:
        TARGET.parent.mkdir(exist_ok=True)
        TARGET.write_bytes(encoded)
    print(len(routes), "routes,", sum(len(r["decisions"]) for r in routes), "transitions.",
          hashlib.sha256(encoded).hexdigest())


if __name__ == "__main__":
    main()
