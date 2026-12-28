"""Reproduce the frozen evaluation's error taxonomy and route-split risk screen."""
import argparse
import base64
import hashlib
from itertools import combinations
import json
from pathlib import Path
import sys
import zlib

import lightgbm as lgb
import numpy as np

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))
from heirloom.features import FEATURES, ROOT
from heirloom.skill import Planner

DATA = PROJECT / "data"
MIN_DECISIONS = 750
MIN_ROUTES = 150
MAX_PATTERNS = 6


def archive(mask):
    """One little-endian bit per evaluation row, padded with zeroes at the end."""
    raw = np.packbits(mask, bitorder="little").tobytes()
    return base64.b64encode(zlib.compress(raw, 9)).decode("ascii")

# All conditions are observable before opening the recorded next stop.
# Labels and review prompts are attached to the feature definition, never inferred
# from a driver's actions. The first column is the identifier used for pairing.
def conditions(x, mask, order, facts, current_known):
    rows = np.arange(len(x))
    a, b = order[:, 0], order[:, 1]
    lead, second = x[rows, a], x[rows, b]
    near = x[:, 0]
    return {
        "departure": ("First departure", "The route starts at the station.",
            "What information would help narrow the first stop before ranking it?",
            near[:, 17] == 0),
        "empty": ("Zone exhausted", "The current zone is known and has no unvisited stops.",
            "How would you compare the next zones once this one is complete?",
            current_known & (lead[:, 12] == 0)),
        "last": ("One stop left in zone", "One unvisited stop remains in the current zone.",
            "When would you leave the last stop in a zone for later?",
            lead[:, 12] == 1),
        "exit": ("Early zone exit", "The model leaves a known zone with stops still available.",
            "Which details would justify leaving a zone before finishing it?",
            (lead[:, 8] == 1) & (lead[:, 7] == 0) & (lead[:, 12] > 0)),
        "split": ("Zone disagreement", "One of the top two stops stays in the current zone and the other switches to a known zone.",
            "Which zone should be checked first, and what evidence would settle it?",
            mask[rows, b] & (lead[:, 8] == 1) & (second[:, 8] == 1)
            & (lead[:, 7] != second[:, 7])),
        "return": ("Zone revisit", "The model enters a different zone visited earlier in the route.",
            "What would you check before returning to a partially visited zone?",
            (lead[:, 8] == 1) & (lead[:, 7] == 0) & (lead[:, 11] > 0)),
        "close": ("Close scores", "The top two raw model scores differ by at most 0.5.",
            "Which detail would help break a close tie between the leading options?",
            mask[rows, b] & (facts["gap"] <= 0.5)),
        "tie": ("Similar travel", "The two shortest travel estimates differ by at most 10 seconds.",
            "What distinguishes two options with nearly equal travel estimates?",
            mask[:, 1] & (facts["delta"] <= 10)),
        "long": ("Long approach", "The shortest travel estimate is at least 180 seconds.",
            "Would you compare groups of stops before choosing a longer leg?",
            near[:, 0] >= 180),
        "detour": ("Farther choice", "The model adds at least 60 estimated seconds over the nearest stop.",
            "What would justify passing a stop at least a minute closer by estimate?",
            facts["extra"] >= 60),
        "turn": ("Reverse heading", "The proposed leg turns at least 120° from the previous direction on the anonymized map.",
            "Would street access change how you interpret this apparent turn?",
            lead[:, 6] <= -0.5),
        "dense": ("Dense cluster", "From the proposed stop at least five other stops are within 90 estimated seconds.",
            "How would you order several nearby stops in a cluster?",
            lead[:, 14] >= 5),
        "sparse": ("Isolated stop", "No other stop is within 90 estimated seconds of the proposed stop, with more stops left.",
            "What should be checked before visiting an isolated stop?",
            (lead[:, 14] == 0) & (lead[:, 22] > 1)),
        "load": ("Multiple parcels", "The proposed stop has at least three packages.",
            "How would you check whether the parcel count matters to the next choice?",
            lead[:, 15] >= 3),
        "early": ("Early route", "Less than a quarter of the route is complete after leaving the station.",
            "What context from the start of the route would help choose the next stop?",
            (lead[:, 17] > 0) & (lead[:, 17] < 0.25)),
        "late": ("Late route", "At least three quarters of the route is complete.",
            "Which remaining constraints should be checked near the end of a route?",
            lead[:, 17] >= 0.75),
    }


def discover(flags, miss, group):
    """Rank rules using only discovery rows, with pair and redundancy penalties."""
    base = miss.mean()
    rates = {}
    scored = []
    for ids in [(key,) for key in flags] + list(combinations(flags, 2)):
        subset = flags[ids[0]] & flags[ids[-1]]
        n = int(subset.sum())
        if not n:
            continue
        rate = float(miss[subset].mean())
        if len(ids) == 1:
            rates[ids[0]] = rate
        elif rate < max(rates[k] for k in ids) + 0.05:
            continue
        if n >= MIN_DECISIONS and rate >= base + 0.1 and len(np.unique(group[subset])) >= MIN_ROUTES:
            scored.append(((rate - base) * n**0.5, ids, subset))
    selected = []
    for _, ids, subset in sorted(scored, key=lambda row: (-row[0], row[1])):
        if any((prior & subset).sum() > 0.6 * min(prior.sum(), subset.sum())
               for _, prior in selected):
            continue
        selected.append((ids, subset))
        if len(selected) == MAX_PATTERNS:
            break
    return [ids for ids, _ in selected]


# A missing target cannot be repaired by changing only the order of the shortlist.
# For available targets the categories compare the actual and predicted zone moves.
CATEGORIES = {
    "missing_start": ("Station departure", "What should qualify a first stop for the shortlist?"),
    "missing_open": ("Stops left in zone", "Which remaining stops should we add when the current zone still has options?"),
    "missing_other": ("No known option in zone", "Could we reserve a place for each nearby zone?"),
    "start": ("First stop misranked", "How would you choose between the station departure options?"),
    "unknown": ("Incomplete zone data", "What evidence can replace a missing zone identifier?"),
    "within": ("Within the current zone", "What would change the order of two stops in the same zone?"),
    "stay": ("Stayed instead of switching", "When would you switch zones with stops still available?"),
    "leave": ("Switched instead of staying", "Which signals would favor finishing the current zone?"),
    "next": ("Same next zone", "How would you choose the first stop when entering a different zone?"),
    "different": ("Different next zones", "How would you compare two possible next zones?"),
}


def category(rank, first, available, current, predicted, actual):
    if rank == 0:
        return "missing_start" if first else "missing_open" if available else "missing_other"
    if first:
        return "start"
    if not all((current, predicted, actual)):
        return "unknown"
    if current == predicted:
        return "within" if current == actual else "stay"
    if current == actual:
        return "leave"
    return "next" if predicted == actual else "different"


def read_choices(root, report):
    packet = json.loads((DATA / "skill.json").read_bytes())
    Planner(packet)  # Checks the packet digest and format before native replay.
    folder = root / "eval" / "choices"
    index = json.loads((folder / "index.json").read_bytes())
    if (packet["features"] != FEATURES or packet["version"] != report["version"]
            or packet["compiler"] != index["compiler"] or index != report["source"]):
        raise ValueError("Stale evaluation or compiler")
    path = root / "predictions.tsv"
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != report["predictions_sha256"]:
            raise ValueError("Predictions do not match the evaluation")

    booster = lgb.Booster(model_str=packet["model_text"])
    offset = 0
    routes, batches = [], []
    with path.open(encoding="ascii") as stream:
        if next(stream).split() != ["actual", "baseline", "inherited", "wave1", "zone_first"]:
            raise ValueError("Unexpected prediction format")
        for part in range(index["parts"]):
            with np.load(folder / f"part-{part:03d}.npz", allow_pickle=False) as data:
                x, options, mask, target = (data[k] for k in ("x", "candidates", "mask", "target"))
                meta = json.loads(str(data["meta"]))
            scores = booster.predict(x.reshape(-1, len(FEATURES)), raw_score=True,
                                     num_threads=2).reshape(mask.shape)
            scores[~mask] = -np.inf
            order = np.argsort(-scores, axis=1, kind="stable")
            rows = np.arange(len(x))
            best = options[rows, order[:, 0]]
            lead = x[rows, order[:, 0]]
            known = np.array([bool(m["zones"][i]) for m in meta for i in m["stops"][:-1]])
            # Use the same tenth-second units as the frozen baseline, including
            # near the risk thresholds where subtraction in float32 loses precision.
            travel = np.rint(x[:, :, 0] * 10).astype(np.int64)
            facts = dict(gap=scores[rows, order[:, 0]] - scores[rows, order[:, 1]],
                         delta=(travel[:, 1] - travel[:, 0]) / 10,
                         extra=(travel[rows, order[:, 0]] - travel[:, 0]) / 10,
                         shortest=travel[:, 0] / 10, neighbors=lead[:, 14])
            flags = conditions(x, mask, order, facts, known)
            hit = np.take_along_axis((options == target[:, None]) & mask, order, axis=1)
            ranks = np.where(hit.any(1), hit.argmax(1) + 1, 0)
            start = 0
            for m in meta:
                r = report["routes"][len(routes)]
                stops, codes = m["stops"], m["codes"]
                end = start + len(stops) - 1
                rank = ranks[start:end]
                if (m["id"] != r["id"] or m["station"] != r["station"]
                        or end - start != r["decisions"] or (rank == 1).sum() != r["inherited"]
                        or (rank > 0).sum() != r["covered"] or ((rank > 0) & (rank <= 3)).sum() != r["top3"]
                        or not np.array_equal(target[start:end], stops[1:])):
                    raise ValueError("Incorrect route subtotal or targets")
                for j in range(start, end):
                    actual, nearest, predicted, _, _ = next(stream).split()
                    if (actual, nearest, predicted) != (codes[target[j]], codes[options[j, 0]], codes[best[j]]):
                        raise ValueError("Frozen predictions disagree with replay")
                routes.append((m, offset + start))
                start = end
            if start != len(x):
                raise ValueError("Incorrect route boundaries")
            batches.append(dict(rank=ranks, best=best, available=x[:, 0, 12] > 0, **facts,
                                **{k: v[3] for k, v in flags.items()}))
            offset += len(x)
        if next(stream, None) is not None or offset != index["decisions"] or len(routes) != index["routes"]:
            raise ValueError("Incomplete evaluation")
    arrays = {k: np.concatenate([batch[k] for batch in batches]) for k in batches[0]}
    return routes, arrays, {k: v[:3] for k, v in flags.items()}


def mine(root):
    report = json.loads((DATA / "full_report.json").read_bytes())
    routes, arrays, rules = read_choices(root, report)
    ranks = arrays["rank"]
    miss = ranks != 1
    group = np.repeat(np.arange(len(routes)), [len(m["stops"]) - 1 for m, _ in routes])
    discovery = np.array([hashlib.sha256(m["id"].encode()).digest()[0] % 2 == 0
                          for m, _ in routes])[group]
    all_rows = np.ones(len(miss), dtype=bool)

    def summary(rows):
        n = int(rows.sum())
        errors = int(miss[rows].sum())
        missing = int((ranks[rows] == 0).sum())
        return dict(routes=len(np.unique(group[rows])), decisions=n, misses=errors, missing=missing,
                    misranked=errors - missing, rate=errors / n if n else None)

    def splits(rows):
        return dict(totals=summary(rows), discovery=summary(rows & discovery),
                    confirmation=summary(rows & ~discovery))

    def example(i):
        m, offset = routes[group[i]]
        j = int(i) - offset
        stops, codes, zones = m["stops"], m["codes"], m["zones"]
        current, predicted, actual = stops[j], arrays["best"][i], stops[j + 1]
        return dict(route=m["id"], station=m["station"], step=j + 1, total=len(stops) - 1,
                    current=codes[current], predicted=codes[predicted], actual=codes[actual],
                    current_zone=zones[current], predicted_zone=zones[predicted],
                    actual_zone=zones[actual], rank=int(ranks[i]) or None)

    def representative(indices, stations):
        # Spread the gallery across stations rather than repeating one early route.
        for i in indices:
            station = routes[group[i]][0]["station"]
            if station not in stations:
                stations.add(station)
                return i
        return indices[0]

    buckets = {k: [] for k in CATEGORIES}
    for i in np.flatnonzero(miss):
        m, offset = routes[group[i]]
        j = i - offset
        current, actual = m["stops"][j:j + 2]
        z = m["zones"]
        key = category(ranks[i], j == 0, arrays["available"][i],
                       z[current], z[arrays["best"][i]], z[actual])
        buckets[key].append(i)
    categories, stations = [], set()
    masks = dict(version=report["version"], predictions_sha256=report["predictions_sha256"],
                 patterns={}, categories={})
    for key, indices in buckets.items():
        if not indices:
            continue
        title, question = CATEGORIES[key]
        members = np.zeros(len(miss), dtype=bool)
        members[indices] = True
        masks["categories"][key] = archive(members)
        kind = "missing" if key.startswith("missing_") else "misranked"
        categories.append(dict(id=key, title=title, question=question, kind=kind,
                               count=len(indices), example=example(representative(indices, stations))))

    chosen = discover({k: arrays[k][discovery] for k in rules}, miss[discovery], group[discovery])
    patterns, stations = [], set()
    for ids in chosen:
        rows = arrays[ids[0]] & arrays[ids[-1]]
        masks["patterns"]["_".join(ids)] = archive(rows)
        title = " + ".join(rules[k][0] for k in ids)
        condition = " ".join(rules[k][1] for k in ids)
        choices = discovery & rows & miss
        mode = int(np.bincount(ranks[choices]).argmax())
        i = representative(np.flatnonzero(choices & (ranks == mode)), stations)
        case = example(i)
        evidence = {
            "close": f"The raw score gap was {arrays['gap'][i]:.3f}.",
            "tie": f"The two shortest travel estimates differed by {arrays['delta'][i]:.1f} seconds.",
            "empty": f"No stops remained in {case['current_zone']}.",
            "departure": f"The station had {case['total']} unvisited destinations.",
            "long": f"The shortest estimate was {arrays['shortest'][i]:.1f} seconds.",
            "dense": f"{int(arrays['neighbors'][i])} stops were within 90 estimated seconds of {case['predicted']}.",
            "detour": f"The proposed leg added {arrays['extra'][i]:.1f} estimated seconds over the nearest option.",
        }
        case["evidence"] = " ".join(evidence.get(k, rules[k][1]) for k in ids)
        patterns.append(dict(id="_".join(ids), title=title, condition=condition,
                             question=rules[ids[0]][2], **splits(rows), example=case))

    weaker = np.array([r["inherited"] < r["wave1"] for r in report["routes"]])[group]
    atlas = dict(version=report["version"], predictions_sha256=report["predictions_sha256"],
                **splits(all_rows), categories=categories, patterns=patterns,
                routes_below_wave1=summary(weaker),
                method=dict(split="Even first byte of SHA-256 of the route ID for discovery, odd for confirmation.",
                            rules=len(rules), pairs=len(rules) * (len(rules) - 1) // 2,
                            minimum_decisions=MIN_DECISIONS, minimum_routes=MIN_ROUTES,
                            screen="At least 10 percentage points above the discovery miss rate. Pairs must also exceed each parent by at least 5 points.",
                            ranking="Descending rate difference times square root of decision count. Skip overlap above 60% of the smaller group. Keep up to six, then remeasure all on confirmation routes.",
                            examples="First matching miss in source order, preferring different stations within each gallery. Pattern examples use the most common missed rank on discovery routes, counting omissions as rank zero."),
                caveat="Patterns can overlap. Both route groups come from the previously inspected evaluation. These associations cannot establish intent or future performance.",
                source="Adapted from the 2021 Amazon Last Mile Routing Research Challenge Dataset. © Amazon.com, Inc. or its affiliates. CC BY-NC 4.0 https://creativecommons.org/licenses/by-nc/4.0/ · See DATA.md.")
    return atlas, masks


def artifact(name, payload, verify):
    path = DATA / name
    content = (json.dumps(payload, ensure_ascii=False, allow_nan=False, indent=2) + "\n").encode("utf8")
    if verify:
        if path.read_bytes() != content:
            raise SystemExit(f"{name} differs from replay")
    else:
        path.write_bytes(content)
    return hashlib.sha256(content).hexdigest()


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path, default=ROOT)
    cli.add_argument("--verify", action="store_true", help="Compare against the committed atlas without writing")
    args = cli.parse_args()
    atlas, masks = mine(args.root)
    masks["atlas_sha256"] = artifact("failure_atlas.json", atlas, args.verify)
    artifact("atlas_masks.json", masks, args.verify)
    print(atlas["totals"])
    for item in atlas["patterns"]:
        print(item["title"], item["totals"], item["confirmation"]["rate"])
