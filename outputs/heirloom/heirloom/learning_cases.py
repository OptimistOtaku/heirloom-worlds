"""Wave 8 practice on Amazon training routes, with the Wave 7 exam unchanged.

The first 3,052 ordinals belong to the historical replay. Training ordinals
are offset by that length so even a bare pool can never alias an exam route.
Only the judge sees cases, partitions, draw IDs or condition names.
"""
from collections import defaultdict
from functools import lru_cache
from hashlib import sha256
from random import Random
import struct
import zlib

from .arena import Arena, DATA, LEVELS, read, rules_by_example
from .corrections import require
from .strategies import decide
from .trials import Case, ROUNDS, WIDTH, sample


OFFSET = 3052
PARTITIONS = {"test": range(OFFSET),
              "fit": range(OFFSET + 512, OFFSET + 4096),
              "dev": range(OFFSET + 4096, OFFSET + 6112)}


def partition(split):
    require(split in PARTITIONS, "Unknown learning partition")
    return tuple(PARTITIONS[split])


@lru_cache(maxsize=2)
def _practice(split):
    """Decode the frozen signed comparison indexes, without opening exam data."""
    name = {"fit": "discover", "dev": "validate"}[split]
    blob = (DATA / f"lesson_{name}.bin").read_bytes()
    require(sha256(blob).hexdigest() == read("lesson_training.json")[name + "_sha256"],
            "Stale practice index")
    rules = rules_by_example()
    routes = defaultdict(list)
    for flags, ordinal, delta in struct.iter_unpack("<QHb", zlib.decompress(blob)):
        row = routes[OFFSET + ordinal]
        mask = sum(1 << i for i, rule in enumerate(rules)
                   if flags & (rule["on"] | rule["off"]) == rule["on"])
        if mask:
            row.append((mask, delta))
    require(set(routes) == set(partition(split)), "Unexpected practice routes")
    flat, shared = [], defaultdict(list)
    for ordinal, row in routes.items():
        active = [(mask, d) for mask, d in row if d]
        if not active:
            flat.append(ordinal)
        elif len(active) == 1:
            mask, delta = active[0]
            if delta > 0 and mask.bit_count() == 2:
                shared[mask].append(ordinal)
    return rules, {i: tuple(row) for i, row in routes.items()}, flat, shared


class _PracticeArena(Arena):
    """Use the original reset, measure and step against a different ledger."""
    def __init__(self, split, pool):
        self.rules, self.routes, _, _ = _practice(split)
        self.pool = tuple(pool)
        require(len(self.pool) >= 3 and len(set(self.pool)) == len(self.pool)
                and all(type(i) is int and i in self.routes for i in self.pool),
                "Invalid or mixed practice pool")
        self._state = None


def env_for(case):
    """Return an unreset judge for either a legacy exam or a practice case."""
    require(bool(case.pool), "Empty case pool")
    for split, ids in PARTITIONS.items():
        if case.pool[0] in ids:
            if split == "test":
                return Arena(case.pool)
            return _PracticeArena(split, case.pool)
    raise ValueError("Unknown route ordinal")


class _PracticeCase(Case):
    def open(self):
        env = env_for(self)
        return env, env.reset(self.level, self.seed)


def sample_split(draw, split):
    """Select 12 contrasts with 29 disjoint groups of 32 routes per draw."""
    if split == "test":
        return sample(draw)
    require(type(draw) is int and 0 <= draw < 1 << 128, "Invalid learning draw")
    pool = partition(split)
    rng = Random(draw)
    _, routes, flat, shared = _practice(split)
    pairs = sorted(shared)
    require(len(pairs) == 2 and pairs[0] & pairs[1], "Missing shared triggers")
    common = (pairs[0] & pairs[1]).bit_length() - 1
    for _ in range(100):
        seed = rng.randrange(1000000)
        if Random(seed).sample(range(3), 3)[-1] == common:
            break
    else:
        raise ValueError("Could not arrange shared triggers")

    cases, used = [], set()

    def keep(level, condition, ids):
        require(not used.intersection(ids) and len(set(ids)) == len(ids), "Reused practice route")
        cases.append(_PracticeCase(level, seed, tuple(ids), condition))
        used.update(ids)

    # Validation contains only six shared positives of the rarer type.
    maximum = min(4, min(map(len, shared.values())) // 2)
    for name, triggers in (("size tie", pairs), ("ID tie", [rng.choice(pairs)])):
        ids = []
        for mask in triggers:
            ids.extend(rng.sample([i for i in shared[mask] if i not in used], rng.randint(1, maximum)))
        ids.extend(rng.sample([i for i in flat if i not in used], WIDTH * 3 - len(ids)))
        rng.shuffle(ids)
        keep("hard", name, ids)

    def seek(level, name, accepts):
        available = [i for i in pool if i not in used]
        count = WIDTH * (LEVELS.index(level) + 1)
        for _ in range(2048):
            ids = rng.sample(available, count)
            env = _PracticeArena(split, ids)
            state = env.reset(level, seed)
            rows = [(o["mask"], [g["net"] for g in env.measure(o["mask"])["groups"]])
                    for o in state["offers"]]
            if accepts(lambda mode: decide(rows, mode, level), rows):
                keep(level, name, ids)
                return
        raise ValueError("Missing practice contrast: " + name)

    seek("hard", "all skills", lambda c, _: c("competent") == 7 and c("first") != 7)
    seek("hard", "total over floor", lambda c, _: c("competent") != c("maximin"))
    for key in "abc":
        seek("hard", "protect " + key.upper(),
             lambda c, _: c("competent") != c("skip-" + key))
    seek("medium", "zero allowed", lambda c, _: c("competent") != c("strict"))
    seek("medium", "reject harmful total", lambda c, _: not c("competent") and c("greedy"))
    seek("medium", "prefer safe alternative", lambda c, _: c("competent") and c("competent") != c("greedy"))
    seek("easy", "benefit", lambda c, _: c("competent"))
    seek("easy", "harm", lambda c, r: not c("competent") and sum(r[0][1]) < 0)
    rng.shuffle(cases)
    require(len(cases) == ROUNDS, "Incomplete practice draw")
    return cases
