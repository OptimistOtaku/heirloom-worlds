"""Amazon route-to-choice compiler. No scan outcomes or future sequence features."""
import json
from pathlib import Path
import time

import numpy as np

ROOT = Path(__file__).resolve().parents[3] / "work" / "amazon-full"
K = 12
FEATURES = [
    "Travel seconds", "Extra travel vs nearest", "Travel rank", "Return travel seconds",
    "Approximate distance m", "Extra distance m", "Heading alignment",
    "Same zone", "Known zone pair", "Nearest in current zone",
    "Unvisited in candidate zone", "Previously visited in candidate zone",
    "Unvisited in current zone", "Closest onward travel", "Nearby unvisited within 90s",
    "Packages", "Planned service seconds", "Shift progress", "Previous leg seconds",
    "Travel from previous stop", "Return cost vs outward", "Best onward vs outward",
    "Remaining stops", "Nearest outside current zone",
]


def objects(path, follow=False):
    """Iterate the public, route-keyed JSON map a few MiB at a time."""
    text, offset, i, decoder = "", 0, 0, json.JSONDecoder()
    done = False
    while True:
        text = text[i:]
        i = 0
        # Close each read handle so a concurrent downloader can finalize the file on Windows.
        p = path.with_suffix(".part") if follow and not path.exists() else path
        if not p.exists() and follow:
            time.sleep(2)
            continue
        try:
            with p.open("rb") as f:
                f.seek(offset)
                blob = f.read(4_194_304)
        except FileNotFoundError:
            if follow:
                continue
            raise
        if not blob and follow and not path.exists():
            time.sleep(2)
            continue
        offset += len(blob)
        text += blob.decode("ascii")
        while True:
            while i < len(text) and text[i] in " {,\t\r\n":
                i += 1
            if i == len(text):
                break
            if text[i] == "}":
                done = True
                i += 1
                continue
            if done:
                raise ValueError(f"Trailing data in {path}")
            try:
                key, k = decoder.raw_decode(text, i)
                while k < len(text) and text[k] in " :\r\n\t":
                    k += 1
                obj, end = decoder.raw_decode(text, k)
            except json.JSONDecodeError:
                if not blob or len(text)-i > 12_000_000:
                    raise
                break
            i = end
            yield key, obj
        if not blob:
            if not done:
                raise ValueError(f"Incomplete input: {path}")
            break


def records(root, split, follow=False):
    sources = [objects(root/split/(n+".json"), follow) for n in
               ("route_data", "actual_sequences", "package_data", "travel_times")]
    ids = set()
    for row in zip(*sources, strict=True):
        rid = row[0][0]
        if rid in ids or any(k != rid for k, _ in row):
            raise ValueError("Source orders differ or a duplicate route was found: "+rid)
        ids.add(rid)
        yield (rid, *(part[1] for part in row))
    if len(ids) != {"train":6112,"eval":3052}[split]:
        raise ValueError("Incomplete source partition")


def compile_route(rid, route, sequence, packages, matrix):
    stops = route["stops"]
    codes = sorted(stops)
    order = sequence["actual"]
    n = len(codes)
    if not (stops.keys() == order.keys() == packages.keys() == matrix.keys()
            and sorted(order.values()) == list(range(n))):
        raise ValueError("Misaligned stops "+rid)
    if any(x.keys() != stops.keys() for x in matrix.values()):
        raise ValueError("Missing travel pairs "+rid)
    # Sorted anonymous IDs, never the array order of the recorded target.
    seconds = np.array([[matrix[a][b] for b in codes] for a in codes], dtype=np.float32)
    if not np.isfinite(seconds).all() or seconds.min() < 0:
        raise ValueError("Invalid travel times")
    zones = [stops[c].get("zone_id") for c in codes]
    zones = [z if isinstance(z,str) and z else None for z in zones]
    zmap = {z:j+1 for j,z in enumerate(sorted({z for z in zones if z}))}
    z = np.array([zmap.get(v,0) for v in zones])
    coords = np.array([[stops[c]["lat"],stops[c]["lng"]] for c in codes])
    coords -= coords.mean(0)
    coords *= [111_195,111_195*np.cos(np.radians(stops[codes[0]]["lat"]))]
    service = np.array([sum(pkg["planned_service_time_seconds"] for pkg in packages[c].values())
                        for c in codes])
    loads = np.array([len(packages[c]) for c in codes])
    # For each historical prefix expose current, previous, and remaining membership only.
    position = np.array([order[c] for c in codes])
    ordered = np.argsort(position)
    if stops[codes[ordered[0]]]["type"] != "Station":
        raise ValueError("Route does not start at station")
    cur = ordered[:-1]
    prev = np.r_[cur[0],cur[:-1]]
    left = position[None,:] > np.arange(n-1)[:,None]
    x, options, mask = features(seconds, coords, z, service, loads, cur, prev, left)
    target = ordered[1:]
    info = dict(id=rid, station=route["station_code"], date=route["date_YYYY_MM_DD"],
                codes=codes, zones=zones, stops=ordered.tolist(), packages=int(loads.sum()))
    return x, options, mask, target, info


def features(sec, coords, z, service, loads, cur, prev, left):
    """Score inputs depend only on the active prefix, remaining set and known covariates."""
    count = len(cur)
    row = np.arange(count)[:,None]
    c, p = cur[:,None], prev[:,None]
    times = np.where(left, sec[cur], np.inf)
    nearest = np.argsort(times, axis=1, kind="stable")
    geo = np.linalg.norm(coords[cur,None] - coords[None,:],axis=2)
    geo[~left] = np.inf
    same = (z[c]==z[None,:]) & (z[c]!=0)
    first_inside = np.argmin(np.where(same,times,np.inf),axis=1)
    first_outside = np.argmin(np.where(~same,times,np.inf),axis=1)
    # Reserve slots for geographic nearest and nearest known same-zone candidate.
    # Fill all remaining slots in travel order, breaking ties by anonymous stop code.
    priority = np.zeros_like(times,dtype=np.int16)
    priority[row,nearest] = np.arange(times.shape[1])
    rank = priority.copy()
    # argmin on an all-infinite row returns column zero. It is not a valid
    # same-zone candidate and must never displace a genuinely near stop.
    valid_inside = np.nonzero((same & left).any(axis=1))[0]
    priority[valid_inside, first_inside[valid_inside]] = -1
    priority[row[:,0],geo.argmin(1)] = -2
    priority[~left] = 32000
    shortlist = np.argsort(priority,axis=1,kind="stable")[:,:K]
    options = np.take_along_axis(shortlist,np.argsort(rank[row,shortlist],axis=1),axis=1)
    mask = left[row,options]
    a = options
    travel = sec[c,a]
    back = sec[a,c]
    old = coords[cur]-coords[prev]
    delta = coords[a]-coords[c]
    norm = np.linalg.norm(delta,axis=2)
    align = (delta*old[:,None,:]).sum(2)/np.maximum(1,norm*np.linalg.norm(old,axis=1)[:,None])
    adj = sec[a].copy()
    adj[~np.broadcast_to(left[:,None,:], adj.shape)] = np.inf
    np.put_along_axis(adj,a[:,:,None],np.inf,axis=2)
    onward = adj.min(2)
    onward[~np.isfinite(onward)] = 0
    # Counts per zone from the remaining set. Unknown zones do not form a cluster.
    membership = (z[:,None]==np.arange(z.max()+1)[None,:]).astype(np.float32)
    membership[:,0] = 0
    remaining = np.cumsum(membership[cur],axis=0)
    available = membership.sum(0)-remaining
    known = (z[c]!=0) & (z[a]!=0)
    values = [travel, travel-times.min(1)[:,None], rank[row,a], back,
              norm, norm-geo.min(1)[:,None], align,
              same[row,a], known, (a==first_inside[:,None]) & same[row,a],
              available[row,z[a]], remaining[row,z[a]], available[row,z[c]],
              onward, (adj<=90).sum(2), loads[a], service[a],
              np.arange(count)[:,None]/count, sec[p,c], sec[p,a], back-travel,
              onward-travel, left.sum(1)[:,None], (a==first_outside[:,None]) & ~same[row,a]]
    x = np.stack(np.broadcast_arrays(*values),axis=-1).astype(np.float32)
    if not np.isfinite(x[mask]).all() or not np.all(mask[:,0]):
        raise ValueError("Invalid choice set")
    return x, options, mask
