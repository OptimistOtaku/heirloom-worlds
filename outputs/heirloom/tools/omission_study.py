"""Rebuild frozen evaluation shortlists and measure static expansion coverage offline."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import sys
import zlib

import numpy as np

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))
from heirloom.features import ROOT, objects

DATA = PROJECT / "data"
LIMIT = 12
BUDGETS = (12, 36, 84, "all")
TYPES = ("missing_start", "missing_open", "missing_other")
RANK_BANDS = {"1-12": 12, "13-24": 24, "25-48": 48, "49-96": 96, "97+": sys.maxsize}


def choices(stops, matrix, prefix):
    """Yield each shortlist and its ordered complement before reading the next stop."""
    codes = sorted(stops)
    # Match the original compiler's precision and local projection. Stable ties
    # follow anonymous stop code, independent of recorded order and JSON order.
    costs = np.array([[matrix[a][b] for b in codes] for a in codes], dtype=np.float32)
    coords = np.array([[stops[c]["lat"], stops[c]["lng"]] for c in codes])
    coords -= coords.mean(0)
    coords *= [111_195, 111_195 * np.cos(np.radians(stops[codes[0]]["lat"]))]
    distances = np.linalg.norm(coords[:, None] - coords[None, :], axis=2)
    travel = np.argsort(costs, kind="stable").tolist()
    geo = np.argsort(distances, kind="stable").tolist()
    zones = [stops[c].get("zone_id") for c in codes]
    left = [True] * len(codes)
    for current in prefix:
        left[current] = False
        ranked = [i for i in travel[current] if left[i]]
        zone = zones[current]
        inside = None
        if isinstance(zone, str) and zone:
            inside = next((i for i in ranked if zones[i] == zone), None)
        keep = {next(i for i in geo[current] if left[i])}
        if inside is not None:
            keep.add(inside)
        for i in ranked:
            if len(keep) == LIMIT:
                break
            keep.add(i)
        shortlist = [i for i in ranked if i in keep]
        outside = [i for i in ranked if i not in keep]
        yield ranked, shortlist, outside, inside is not None


def archived(folder, parts):
    """Read only the original candidate and mask columns, one shard at a time."""
    for part in range(parts):
        with np.load(folder / f"part-{part:03d}.npz", allow_pickle=False) as batch:
            for candidates, mask in zip(batch["candidates"], batch["mask"], strict=True):
                yield candidates[mask].tolist()


def counts():
    return dict(decisions=0, candidates=0, covered=0, missing=0,
                omitted_travel_rank=dict.fromkeys(RANK_BANDS, 0),
                expansion=[dict(extra=b, added=0, recovered=0, covered=0, missing=0) for b in BUDGETS])


def record(group, size, outside, travel_rank, outside_rank):
    group["decisions"] += 1
    group["candidates"] += size
    group["covered" if not outside_rank else "missing"] += 1
    if outside_rank:
        band = next(k for k, end in RANK_BANDS.items() if travel_rank <= end)
        group["omitted_travel_rank"][band] += 1
    for row in group["expansion"]:
        added = outside if row["extra"] == "all" else min(outside, row["extra"])
        row["added"] += added
        row["recovered"] += 0 < outside_rank <= added
        row["covered"] += outside_rank <= added
        row["missing"] += outside_rank > added


def verify_file(path, expected):
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
            raise ValueError(f"Digest mismatch for {path.name}")


def study(root):
    manifest = json.loads((DATA / "inputs.json").read_bytes())
    sources = []
    for name in ("route_data", "travel_times", "actual_sequences"):
        key = f"eval/{name}.json"
        verify_file(root / key, manifest[key]["sha256"])
        sources.append(objects(root / key))

    receipt = json.loads((DATA / "fi_receipt.json").read_bytes())
    verify_file(DATA / "full_report.json", receipt["report_sha256"])
    report = json.loads((DATA / "full_report.json").read_bytes())
    predictions = root / "predictions.tsv"
    digest = report["predictions_sha256"]
    verify_file(predictions, digest)
    masks = json.loads((DATA / "atlas_masks.json").read_bytes())
    verify_file(DATA / "failure_atlas.json", masks["atlas_sha256"])
    if digest != receipt["predictions_sha256"] or digest != masks["predictions_sha256"]:
        raise ValueError("Inconsistent original prediction evidence")
    atlas = json.loads((DATA / "failure_atlas.json").read_bytes())
    gallery = {(x["example"]["route"], x["example"]["step"]): x["example"]
               for x in atlas["categories"] if x["id"] in TYPES}
    bits = [zlib.decompress(base64.b64decode(masks["categories"][k])) for k in TYPES]
    original = archived(root / "eval" / "choices", report["source"]["parts"])
    total, departure, other = counts(), counts(), counts()
    examples = []
    with predictions.open(encoding="ascii") as stream:
        if next(stream).split() != ["actual", "baseline", "inherited", "wave1", "zone_first"]:
            raise ValueError("Unexpected prediction columns")
        for (rid, route), (mid, matrix), (sid, sequence), summary in zip(
                *sources, report["routes"], strict=True):
            stops, actual = route["stops"], sequence["actual"]
            codes = sorted(stops)
            order = sorted(range(len(codes)), key=lambda i: actual[codes[i]])
            if not (rid == mid == sid == summary["id"] and route["station_code"] == summary["station"]
                    and stops.keys() == actual.keys() == matrix.keys()
                    and sorted(actual.values()) == list(range(len(codes)))
                    and stops[codes[order[0]]]["type"] == "Station"
                    and len(order) - 1 == summary["decisions"]):
                raise ValueError(f"Route mismatch for {rid}")
            before = total["covered"]
            for step, (ranked, shortlist, outside, inside) in enumerate(
                    choices(stops, matrix, order[:-1]), 1):
                target = order[step]
                observed, nearest, predicted, wave1, zone_first = next(stream).split()
                selected = [codes[i] for i in shortlist]
                if (shortlist != next(original) or observed != codes[target]
                        or nearest != codes[ranked[0]]
                        or any(c not in selected for c in (predicted, wave1, zone_first))):
                    raise ValueError(f"Shortlist or prediction mismatch for {rid} at {step}")
                rank = ranked.index(target) + 1
                extra = 0 if target in shortlist else outside.index(target) + 1
                idx = total["decisions"]
                category = 0 if step == 1 else 1 if inside else 2
                for k, mask in enumerate(bits):
                    if bool(mask[idx // 8] & (1 << (idx % 8))) != (extra > 0 and category == k):
                        raise ValueError(f"Atlas omission mismatch for {rid} at {step}")
                for group in (total, departure if step == 1 else other):
                    record(group, len(shortlist), len(outside), rank, extra)
                if (rid, step) in gallery:
                    example = dict(route=rid, station=route["station_code"], step=step,
                                   current=codes[order[step - 1]], actual=observed, predicted=predicted)
                    expected = gallery[rid, step]
                    if not extra or any(expected[k] != v for k, v in example.items()):
                        raise ValueError("Atlas example mismatch")
                    examples.append(dict(**example, category=TYPES[category], remaining=len(ranked),
                                         travel_rank=rank, outside_rank=extra, shortlist=selected))
            if total["covered"] - before != summary["covered"]:
                raise ValueError(f"Coverage mismatch for {rid}")
        if next(stream, None) is not None or next(original, None) is not None:
            raise ValueError("Unmatched rows after final route")
    if (any(total[k] != report["source"][k] for k in ("decisions", "covered", "candidates"))
            or total["missing"] != atlas["totals"]["missing"] or len(examples) != len(TYPES)):
        raise ValueError("Incomplete replay")
    return dict(version=report["version"], predictions_sha256=digest, routes=len(report["routes"]),
                all=total, departure=departure, other=other, examples=examples,
                method="Keep the original shortlist. Add up to the specified number of remaining stops "
                       "in ascending order of directed travel estimate, breaking ties by stop code. "
                       "Ranks start at one. Outside rank excludes the original shortlist. "
                       "Examples revisit the three omission categories from the failure atlas.",
                caveat="Retrospective coverage on recorded prefixes. Added counts extra candidate rows. "
                       "Recovered counts newly available answers. Prediction accuracy is unmeasured here.",
                source=atlas["source"])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path, default=ROOT)
    cli.add_argument("--verify", action="store_true", help="Compare to the saved study without writing")
    args = cli.parse_args()
    result = study(args.root)
    path = DATA / "omissions.json"
    content = (json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode("utf8")
    if args.verify:
        if path.read_bytes() != content:
            raise SystemExit("Saved omission study differs from replay")
    else:
        path.write_bytes(content)
    print(result["all"])
