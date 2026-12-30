"""Compile label-free Amazon evaluation manifests for noncommercial research.

Copyright Amazon.com, Inc. or its affiliates. See DATA.md for source and CC BY-NC 4.0.
"""
import argparse
from hashlib import sha256
import json
from math import cos, fsum, isfinite, radians
from mmap import ACCESS_READ, mmap
from pathlib import Path
from struct import pack

DATA = Path(__file__).resolve().parents[1] / "data"
# Four existing examples, the three shortest routes, then the shortest route
# from each of the next nine stations by minimum stop count. One-based ordinals.
ROUTES = (1, 262, 653, 661, 792, 881, 927, 1130, 1176, 1366, 1383, 1415, 1835, 1894, 1915, 2211)


def sources(folder, selected_routes=ROUTES):
    """Read only application inputs. Score inputs and saved predictions play no role."""
    inputs = json.loads((DATA / "inputs.json").read_bytes())

    def selected(name, ids=None):
        key = f"eval/{name}.json"
        with (folder / key).open("rb") as f, mmap(f.fileno(), 0, access=ACCESS_READ) as raw:
            if len(raw) != inputs[key]["bytes"] or sha256(raw).hexdigest() != inputs[key]["sha256"]:
                raise ValueError("Evidence changed: " + key)
            if ids is None:
                return json.loads(raw[:])
            # The verified large objects use the same route order and separators.
            # Slice one selected value at a time to avoid materializing a GB of JSON.
            result, offset = {}, 0
            for rid in ids:
                marker = f'"{rid}": '.encode("ascii")
                start = raw.find(marker, offset)
                if start < 0:
                    raise ValueError("Missing or misaligned route in " + key)
                start += len(marker)
                offset = raw.find(b', "RouteID_', start)
                result[rid] = json.loads(raw[start:offset])
            return result

    routes = selected("route_data")
    if len(routes) != 3052:
        raise ValueError("Incomplete evaluation partition")
    ids = [k for i, k in enumerate(routes, 1) if i in selected_routes]
    packages = selected("package_data", ids)
    matrix = selected("travel_times", ids)
    for ordinal, rid in zip(selected_routes, ids, strict=True):
        yield ordinal, routes[rid], packages[rid], matrix[rid]


def compile_route(ordinal, route, packages, matrix):
    stops = route["stops"]
    codes = sorted(stops)
    depots = [c for c in codes if stops[c]["type"] == "Station"]
    if (len(depots) != 1 or stops.keys() != packages.keys() or stops.keys() != matrix.keys()
            or any(row.keys() != stops.keys() for row in matrix.values())):
        raise ValueError("Misaligned route manifest")
    # Match the two-column float64 mean and projection in features.compile_route.
    lat = lng = 0.0
    for c in codes:
        lat += stops[c]["lat"]
        lng += stops[c]["lng"]
    lat /= len(codes)
    lng /= len(codes)
    scale = 111_195 * cos(radians(stops[codes[0]]["lat"]))
    rows, seconds = {}, bytearray()
    for c in codes:
        stop = stops[c]
        zone = stop.get("zone_id")
        service = fsum(p["planned_service_time_seconds"] for p in packages[c].values()) or 0
        if not isfinite(service) or service < 0:
            raise ValueError("Invalid planned service")
        rows[c] = dict(packages=len(packages[c]), service=service,
                       zone=zone if isinstance(zone, str) and zone else None,
                       x=(stop["lng"] - lng) * scale,
                       z=(lat - stop["lat"]) * 111_195)
        times = [matrix[c][d] for d in codes]
        ticks = [round(t * 10) for t in times]
        if any(t != tick / 10 or not 0 <= tick <= 65535 for t, tick in zip(times, ticks)):
            raise ValueError("Travel estimate cannot be represented in tenths of a second")
        seconds.extend(pack(f"<{len(codes)}H", *ticks))
    return dict(route=ordinal, station=route["station_code"], depot=depots[0], stops=rows), seconds


def encode(records):
    """One JSON header, LF, then dense row-major uint16 little-endian matrices."""
    manifests, payload = [], bytearray()
    for row in records:
        manifest, seconds = compile_route(*row)
        manifests.append(manifest)
        payload.extend(seconds)
    header = json.dumps(manifests, separators=(",", ":"), allow_nan=False).encode("ascii")
    return header + b"\n" + payload


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    blob = encode(sources(args.folder))
    path = DATA / "dispatch.bin"
    if args.check:
        if blob != path.read_bytes():
            raise SystemExit("Dispatch archive differs from the verified sources")
    else:
        path.write_bytes(blob)
    print(len(ROUTES), len(blob), sha256(blob).hexdigest())
