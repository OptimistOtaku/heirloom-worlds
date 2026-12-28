"""Describe the frozen lesson reversal. Run locally after lesson_inputs and score_lessons.

No fitting, packet edits or rule selection. See DATA.md for Amazon attribution and terms.
"""
import argparse
from collections import Counter
from dataclasses import dataclass, field
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import struct
import sys
import zlib

APP = Path(__file__).resolve().parents[1]
DATA = APP / "data"
if __name__ == "__main__":
    sys.path.insert(0, str(APP))
from heirloom.corrections import require
from heirloom.recipient import packet
from heirloom.skill import version


def read(name):
    return json.loads((DATA / (name + ".json")).read_bytes())


def ordered_rules(skill, study):
    """Use gallery example numbers for the UI and masks, independent of packet sorting."""
    def build(rules):
        return packet(skill["base_version"], skill["schema"], rules)
    require(skill == build(skill["rules"]) and skill["version"] == study["version"])
    versions = {build([r])["version"]: r for r in skill["rules"]}
    passed = {p["card"]: p["version"] for p in study["probes"] if p["passed"]}
    order = [passed[c["id"]] for c in study["cards"] if c["id"] in passed]
    require(set(order) == versions.keys() and len(order) == len(versions) == 3)
    return [dict(example=i, version=v, **versions[v]) for i, v in enumerate(order, 1)]


def mask(flags, rules):
    return sum(1 << i for i, r in enumerate(rules)
               if flags & r["on"] == r["on"] and not flags & r["off"])


@dataclass
class Change:
    route: int
    mask: int
    effect: int
    case: dict

    @property
    def flags(self):
        return self.case["flags"]


@dataclass
class Split:
    decisions: Counter = field(default_factory=Counter)
    eligible: Counter = field(default_factory=Counter)
    routes: Counter = field(default_factory=Counter)
    changes: list = field(default_factory=list)

    def stats(self, select, station=None):
        """Apply a subset of changes against the same baseline, retaining unchanged routes."""
        rows = [r for r in self.changes if (not station or r.case["station"] == station) and select(r)]
        effects = Counter(r.effect for r in rows)
        deltas = Counter()
        for r in rows:
            deltas[r.route] += r.effect
        wins = sum(v > 0 for v in deltas.values())
        losses = sum(v < 0 for v in deltas.values())
        def count(tally):
            return tally[station] if station else sum(tally.values())
        routes = count(self.routes)
        return dict(decisions=count(self.decisions), eligible=count(self.eligible), routes=routes,
                    changed=len(rows), gains=effects[1], losses=effects[-1], neutral=effects[0],
                    net=effects[1]-effects[-1], affected_routes=len(deltas),
                    by_route=dict(wins=wins, losses=losses, ties=routes-wins-losses))


def source(training, rules, seen, expected_sha, exam):
    from fit_lessons import part_data, ROOT
    out = Split()
    name = "lesson_validate.bin" if training else "lesson_replay.bin"
    blob = (DATA / name).read_bytes()
    require(sha256(blob).hexdigest() == expected_sha)
    raw = zlib.decompress(blob)
    if training:
        index = struct.iter_unpack("<QHb", raw)
    else:
        n = len(raw) // 9
        index = zip(struct.iter_unpack("<Q", raw[:8*n]), raw[8*n:], strict=True)
        switches = bytearray()
        records = (ROOT / "lessons.tsv").read_bytes()
        require(sha256(records).hexdigest() == exam["predictions_sha256"])
        predictions = iter(BytesIO(records))
        require(next(predictions) == b"actual\tbase\tinherited\trevoked\n")
    for part in (range(32, 48) if training else range(24)):
        d, meta = part_data("train" if training else "eval", part)
        j = 0
        for ordinal, route in enumerate(meta):
            require(route["id"] not in seen, "Repeated route across or within partitions")
            seen.add(route["id"])
            rid = 128 * part + ordinal
            station, codes = route["station"], route["codes"]
            out.routes[station] += 1
            out.decisions[station] += len(codes)-1
            for step, current in enumerate(route["stops"][:-1], 1):
                i = j
                j += 1
                valid = bool(d["valid"][i])
                if not training:
                    (frozen,), label = next(index)
                    prediction = next(predictions)
                    switches.append(0)
                    require((frozen != 1 << 63) == valid)
                if not valid:
                    continue
                out.eligible[station] += 1
                flags = int(d["flags"][i])
                base, alt, actual = (codes[d[k][i]] for k in ("base", "alt", "actual"))
                require(base != alt and not d["expanded"][i] and flags < 1 << 52)
                effect = (actual == alt) - (actual == base)
                if training:
                    require(next(index) == (flags, rid, effect), "Validation index mismatch")
                else:
                    require(flags == frozen and label == (2 if effect == 1 else int(effect == -1)),
                            "Replay index mismatch")
                hits = mask(flags, rules)
                if hits:
                    if not training:
                        switches[-1] = 1
                        require(prediction.decode("ascii").split() == [actual, base, alt, base])
                    case = dict(flags=flags, station=station, step=step, current=codes[current],
                                base=base, alternative=alt, actual=actual)
                    out.changes.append(Change(rid, hits, effect, case))
        require(j == len(d["valid"]))
    require(next(index, None) is None)
    if not training:
        require(next(predictions, None) is None and sha256(switches).hexdigest() == exam["switches_sha256"])
    return out


def closest(rows, names):
    """Exhaustive Hamming search. Prefer same-station ties, then source order."""
    gains = [r for r in rows if r.effect == 1]
    losses = [r for r in rows if r.effect == -1]
    best = None
    examined = identical = 0
    for i, g in enumerate(gains):
        for j, loss in enumerate(losses):
            if g.route == loss.route:
                continue
            examined += 1
            distance = (g.flags ^ loss.flags).bit_count()
            identical += distance == 0
            key = (distance, g.case["station"] != loss.case["station"], i, j)
            if best is None or key < best:
                best = key
    require(best is not None, "No opposing outcomes on different routes")
    distance, _, i, j = best
    gain, loss = gains[i], losses[j]
    differences = [dict(bit=k, name=name, gain=bool(gain.flags >> k & 1), loss=bool(loss.flags >> k & 1))
                   for k, name in enumerate(names) if (gain.flags ^ loss.flags) >> k & 1]
    return dict(gain=gain.case, loss=loss.case, distance=distance, differences=differences,
                pairs_examined=examined, identical_pairs=identical)


def rate(stats):
    return stats["net"] / stats["changed"]


def decompose(groups, union):
    """Symmetric decomposition of net matches per 100 changes. Keep unmatched groups separate."""
    v, r = union["validation"], union["regression"]
    mix = within = unmatched = 0.0
    for row in groups:
        a, b = row["validation"], row["regression"]
        if not a["changed"] or not b["changed"]:
            unmatched += b["net"] / r["changed"] - a["net"] / v["changed"]
            continue
        av, bv = a["changed"] / v["changed"], b["changed"] / r["changed"]
        mix += (bv-av) * (rate(b)+rate(a)) / 2
        within += (bv+av) * (rate(b)-rate(a)) / 2
    delta = rate(r) - rate(v)
    require(abs(delta - mix - within - unmatched) < 1e-10)
    return {k: round(value*100, 6) for k, value in
            dict(delta=delta, mix=mix, within=within, unmatched=unmatched).items()}


def cue_table(splits, names, minimum=200):
    """Largest drop in net per trigger, screening both sides for support in both splits."""
    candidates = []
    for bit, name in enumerate(names):
        sides = [{key: s.stats(lambda r: bool(r.flags >> bit & 1) == value)
                  for key, s in splits.items()} for value in (True, False)]
        if min(stats["changed"] for side in sides for stats in side.values()) < minimum:
            continue
        for present, side in zip((True, False), sides):
            drop = rate(side["validation"]) - rate(side["regression"])
            candidates.append((drop, dict(bit=bit, name=name, present=present, yes=sides[0], no=sides[1])))
    _, selected = max(candidates, key=lambda item: item[0])
    return dict(**selected, minimum_changed=minimum, sides_examined=len(candidates),
                selection="Largest decline in net matches per change. Both sides need support on both splits.")


def mine():
    skill, study, exam = map(read, ("lesson_skill", "lesson_training", "lessons"))
    require(skill["version"] == exam["version"] and skill["schema"] == study["schema"])
    require(version(dict(scope=study["scope"], names=study["names"])) == skill["schema"])
    require(sha256((DATA / "lesson_training.json").read_bytes()).hexdigest() == exam["training_sha256"])
    rules = ordered_rules(skill, study)
    seen = set()
    digests = dict(validation=study["validate_sha256"], regression=exam["replay_sha256"])
    splits = {key: source(key == "validation", rules, seen, digest, exam) for key, digest in digests.items()}

    def compare(select, station=None):
        return {key: s.stats(select, station) for key, s in splits.items()}

    union = compare(lambda r: True)
    for stats, expected in ((union["validation"], study["validation"]), (union["regression"], exam["totals"])):
        require(all(stats[k] == expected[k] for k in ("gains", "losses")))
    require(union["regression"]["by_route"] == exam["by_route"])
    for rule in rules:
        def triggered(r):
            return r.mask & (1 << (rule["example"] - 1))
        rows = list(filter(triggered, splits["regression"].changes))
        rule.update(**compare(triggered), pair=closest(rows, study["names"]))
    masks = [dict(mask=m, examples=[i+1 for i in range(len(rules)) if m >> i & 1],
                  **compare(lambda r: r.mask == m)) for m in range(1, 1 << len(rules))]
    stations = [dict(station=k, **compare(lambda r: True, k))
                for k in sorted(set.union(*(set(s.routes) for s in splits.values())))]
    drift = dict(units="Regression minus validation net matches per 100 changes",
                 method="Change in group share times mean rate, plus change in rate times mean share. "
                        "Groups missing on either side contribute separately. Breakdowns are alternatives.",
                 stations=decompose(stations, union), masks=decompose(masks, union))
    return dict(version=skill["version"], schema=skill["schema"], sources_sha256=digests,
                notice="Adapted Amazon Last Mile Challenge data (CC BY-NC 4.0). See DATA.md. "
                       "Internal validation and inspected regression. Descriptive only. No policy changes.",
                pairing="Different regression routes, fewest differing flags. Ties prefer same station then source order.",
                scope="Mask bits follow teaching example order. Each subset retains all decisions in its "
                      "partition or station and switches only on its own triggers.",
                names=study["names"], union=union, rules=rules, masks=masks, stations=stations,
                drift=drift, cue=cue_table(splits, study["names"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Compare with the saved report without writing")
    args = parser.parse_args()
    report = mine()
    content = (json.dumps(report, indent=2) + "\n").encode()
    target = DATA / "counterexamples.json"
    if args.check:
        require(content == target.read_bytes(), "Reconstructed report differs from the saved evidence")
    else:
        target.write_bytes(content)
    print(report["union"], sha256(content).hexdigest())
