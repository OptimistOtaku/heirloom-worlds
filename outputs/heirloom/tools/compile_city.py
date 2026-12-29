"""Compile the historical city replay from the audited Amazon evaluation files."""
import argparse
from hashlib import sha256
import json
from math import asinh, cos, radians
from pathlib import Path
from statistics import median
import zlib

DATA = Path(__file__).resolve().parents[1] / "data"


def load(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError("Evidence changed: " + path.name)
    return raw


def project(stops):
    """Local east/south offsets with radial compression of distant depots."""
    lat = median(s["lat"] for s in stops)
    lng = median(s["lng"] for s in stops)
    coords = [((s["lng"]-lng)*cos(radians(lat)), lat-s["lat"]) for s in stops]
    radii = sorted(max(abs(x),abs(z)) for x,z in coords)
    scale = max(1e-8, radii[int(.90*len(radii))])
    for x,z in coords:
        r = max(abs(x),abs(z)) / scale
        k = min(62, 47*asinh(r)/asinh(1)) / max(r,1e-10)
        yield round(x*k/scale,1),round(z*k/scale,1)


def compile_routes(folder):
    inputs = json.loads((DATA/"inputs.json").read_bytes())
    def source(key):
        return json.loads(load(folder/key,inputs[key]["sha256"]))
    routes = source("eval/route_data.json")
    sequences = source("eval/actual_sequences.json")
    report = json.loads((DATA/"full_report.json").read_bytes())
    receipt = json.loads((DATA/"search_receipt.json").read_bytes())
    raw = load(folder/"search.tsv",receipt["predictions_sha256"])
    lines = iter(raw.decode("ascii").splitlines())
    if next(lines).split() != "actual base proposal missing expanded ask".split():
        raise ValueError("Unexpected planner columns")
    directory, payload = [], bytearray()
    for info in report["routes"]:
        key = info["id"]
        route = routes.pop(key)
        actual = sequences.pop(key)["actual"]
        order = sorted(actual, key=actual.get)
        stops = [route["stops"][s] for s in order]
        if (set(order) != set(route["stops"]) or len(order) != info["decisions"]+1
                or [actual[s] for s in order] != list(range(len(order)))
                or stops[0]["type"] != "Station" or route["station_code"] != info["station"]
                or route["date_YYYY_MM_DD"] != info["date"]):
            raise ValueError("Route alignment failed")
        rows = []
        for i,(x,z) in enumerate(project(stops)):
            proposal, ask, expanded = None, "0", "0"
            if i+1 < len(order):
                target, _, proposal, _, expanded, ask = next(lines).split()
                if target != order[i+1] or actual[proposal] <= i:
                    raise ValueError("Planner and recorded sequence disagree")
            zone = stops[i]["zone_id"]
            rows.append([order[i],zone if isinstance(zone,str) else None,x,z,
                         proposal,int(ask),int(expanded)])
        block = zlib.compress(json.dumps(rows,separators=(",",":"),allow_nan=False).encode(),9)
        directory.append([info["station"],info["date"],len(order),len(block)])
        payload.extend(block)
    if routes or sequences or next(lines,None) or sum(r[2]-1 for r in directory)!=430179:
        raise ValueError("Partial coverage")
    index = dict(format=1, routes=directory, planner=receipt["predictions_sha256"],
                 sha256=sha256(payload).hexdigest())
    return index, payload


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    args = parser.parse_args()
    index, payload = compile_routes(args.folder)
    (DATA/"city.bin").write_bytes(payload)
    (DATA/"city.json").write_text(json.dumps(index,separators=(",",":"))+"\n",encoding="utf8",newline="\n")
    print(len(index["routes"]),len(payload),index["sha256"])
