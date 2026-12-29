"""Run the frozen Dream comparison trees on a live dispatch prefix."""
from functools import lru_cache
from struct import Struct

from .dispatch_rank import travel
from .skill import Planner, version
from .world import load, packet


_FLOAT = Struct("f")
_DELTA = (0, 3, 4, 6, 13, 14, 15, 16, 19, 20)


def _f32(value):
    """Match the offline compiler's single-precision intermediate operations."""
    return _FLOAT.unpack(_FLOAT.pack(value))[0]


@lru_cache(maxsize=1)
def _rules():
    bundle = load("dream_skill.json")
    if bundle["version"] != version(bundle) or bundle["base_version"] != packet()["version"]:
        raise ValueError("Dream skills and planner revisions differ")
    rules = {}
    for rule in bundle["skills"]:
        if rule["base_version"] != bundle["base_version"]:
            raise ValueError("Dream skill requires a different planner")
        rules[rule["id"]] = Planner(rule)
    return rules


def _context(world, visited, first, second):
    current = visited[-1]
    stops = world["stops"]
    others = stops.keys() - set(visited) - {first, second}
    ab = travel(world, first, second)
    ba = travel(world, second, first)
    a = travel(world, current, first)
    b = travel(world, current, second)
    diff = _f32(_f32(b + ba) - _f32(a + ab))
    outward = [travel(world, current, code) for code in others]

    def context_for(code, direct):
        inward = [travel(world, other, code) for other in others]
        onward = [travel(world, code, other) for other in others]
        via = min((_f32(x + y) for x, y in zip(outward, inward)), default=0.)
        extra = min((_f32(x - y) for x, y in zip(onward, outward)), default=0.)
        return (inward, min(inward, default=0.), min(onward, default=0.),
                via - direct, _f32(direct + extra))

    to_a, entry_a, exit_a, via_a, insert_a = context_for(first, a)
    to_b, entry_b, exit_b, via_b, insert_b = context_for(second, b)
    zone = stops[first]["zone"]
    return [
        ab, ba, diff, entry_a, entry_b, entry_a - entry_b,
        exit_a, exit_b, _f32(diff + exit_a) - exit_b,
        entry_a - a, entry_b - b, via_a, via_b,
        insert_a, insert_b, insert_a - insert_b,
        sum(x < y for x, y in zip(to_a, to_b)),
        sum(y < x for x, y in zip(to_a, to_b)),
        int(zone is not None and zone == stops[second]["zone"]),
    ]


def _comparison(world, visited, ranked):
    """The 71 inputs in tools/dream_inputs.py order, with pre-cast score gaps."""
    first, second = ranked[:2]
    a, b = first["score"], second["score"]
    c = ranked[2]["score"] if len(ranked) > 2 else b
    context = _context(world, visited, first["code"], second["code"])
    f, s = first["features"], second["features"]
    delta = [f[i] - s[i] for i in _DELTA]
    return list(map(_f32, [a, b, a - b, b - c, *context, *f, *s, *delta]))


def decide(world, visited, ranked):
    """Return the applicable skill and its raw margin for taking the runner-up."""
    if len(ranked) < 2:
        return dict(skill=None, switch=False, margin=0.0)
    skill = "local" if all(row["features"][7] > 0 for row in ranked[:2]) else "boundary"
    margin = _rules()[skill].score(_comparison(world, visited, ranked))
    return dict(skill=skill, switch=margin > 0, margin=margin)
