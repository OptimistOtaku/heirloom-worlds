"""Portable, label-free next-stop ranking from any valid dispatch history."""
from collections import Counter
from functools import lru_cache
from hashlib import sha256
import json
from math import sqrt
from pathlib import Path
from struct import Struct, unpack_from

from .skill import Planner

DATA = Path(__file__).resolve().parents[1] / "data"
DIGEST = "05c5fe77686530d86a2cb9260b167668bb673a0454102ae8399ca900109fd96e"
ROW = Struct("<24f")


@lru_cache(maxsize=1)
def _planner():
    packet = json.loads((DATA / "skill.json").read_bytes())
    if packet["version"] != "311241343728003a":
        raise ValueError("Dispatch requires the frozen rank/2 packet")
    return Planner(packet)


@lru_cache(maxsize=1)
def _archive():
    raw = (DATA / "dispatch.bin").read_bytes()
    if sha256(raw).hexdigest() != DIGEST:
        raise ValueError("Dispatch evidence mismatch")
    header, _, payload = raw.partition(b"\n")
    routes, offset = {}, 0
    for world in json.loads(header):
        n = len(world["stops"])
        ticks = unpack_from(f"<{n*n}H", payload, offset)
        offset += 2*n*n
        # Match the original compiler's float32 directed travel matrix.
        matrix = Struct(f"<{n*n}f")
        world["_seconds"] = matrix.unpack(matrix.pack(*(t / 10 for t in ticks)))
        routes[world["route"]] = world
    if offset != len(payload):
        raise ValueError("Invalid dispatch archive")
    return routes


def catalog():
    return [dict(route=i, station=w["station"], count=len(w["stops"]))
            for i, w in _archive().items()]


def manifest(route):
    if type(route) is not int or route not in _archive():
        raise ValueError("Unknown dispatch route")
    world = _archive()[route].copy()
    world["stops"] = {c: row.copy() for c, row in world["stops"].items()}
    world["_index"] = {c: i for i, c in enumerate(world["stops"])}
    return world


def travel(world, from_code, to_code):
    index = world["_index"]
    return world["_seconds"][index[from_code]*len(index) + index[to_code]]


def rank(world, visited, exclude=()):
    """Score a single departure. A one-turn hold does not remove onward work."""
    stops = world["stops"]
    if (not visited or visited[0] != world["depot"]
            or any(c not in stops for c in visited) or len(set(visited)) != len(visited)):
        raise ValueError("Expected a distinct prefix starting at the depot")
    remaining = stops.keys() - set(visited)
    held = set(exclude)
    if not held <= remaining:
        raise ValueError("Only unvisited stops may be held")
    eligible = sorted(remaining - held)
    if not eligible:
        return []
    cur = visited[-1]
    prev = visited[-2] if len(visited) > 1 else cur
    zone = stops[cur]["zone"]
    past = Counter(stops[c]["zone"] for c in visited if stops[c]["zone"])
    left = Counter(stops[c]["zone"] for c in remaining if stops[c]["zone"])
    dx = stops[cur]["x"] - stops[prev]["x"]
    dz = stops[cur]["z"] - stops[prev]["z"]
    old = sqrt(dx*dx + dz*dz)
    distances, times = {}, {}
    for c in eligible:
        x = stops[c]["x"] - stops[cur]["x"]
        z = stops[c]["z"] - stops[cur]["z"]
        distances[c] = sqrt(x*x + z*z)
        times[c] = travel(world, cur, c)

    # Preserve anonymous code order for ties, then travel order for score ties.
    ordered = sorted(eligible, key=times.get)
    ranks = {c: i for i, c in enumerate(ordered)}
    inside = next((c for c in ordered if zone and stops[c]["zone"] == zone), None)
    outside = next((c for c in ordered if not zone or stops[c]["zone"] != zone), None)
    nearest = min(eligible, key=distances.get)
    reserved = {nearest}
    if inside:
        reserved.add(inside)
    shortlist = reserved.union([c for c in ordered if c not in reserved][:12-len(reserved)])
    rows = []
    for c in sorted(shortlist, key=ranks.get):
        stop = stops[c]
        candidate_zone = stop["zone"]
        delta = (stop["x"] - stops[cur]["x"])*dx + (stop["z"] - stops[cur]["z"])*dz
        align = delta / max(1, distances[c]*old)
        back = travel(world, c, cur)
        onward = [travel(world, c, d) for d in remaining if d != c]
        best = min(onward, default=0)
        # Feature order and final float32 cast match heirloom.features.features.
        values = ROW.pack(
            times[c], times[c] - times[ordered[0]], ranks[c], back,
            distances[c], distances[c] - distances[nearest], align,
            zone is not None and zone == candidate_zone, bool(zone and candidate_zone),
            c == inside, left[candidate_zone], past[candidate_zone], left[zone],
            best, sum(t <= 90 for t in onward), stop["packages"], stop["service"],
            (len(visited)-1) / (len(stops)-1), travel(world, prev, cur),
            travel(world, prev, c), back - times[c], best - times[c],
            len(remaining), c == outside)
        features = list(ROW.unpack(values))
        rows.append(dict(code=c, score=_planner().score(features), features=features))
    return sorted(rows, key=lambda row: -row["score"])
