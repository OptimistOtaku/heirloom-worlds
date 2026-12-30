"""Observed facts for open-ended rule synthesis. Targets stay in the historical iterator."""
from hashlib import sha256
import json

from . import induction, synthesis


def observations(rows):
    facts = []
    for row in rows:
        obj = induction.facts(row)
        f = row['features']
        if obj['same'] is not None:
            obj['same'] = int(obj['same'])
        obj.update(back=round(f[3], 1), zoneLeft=int(f[10]) if f[10] else None,
                   twoHop=round(obj['travel'] + obj['onward'], 1))
        facts.append(obj)
    return facts


def identity(program):
    synthesis.validate(program)
    raw = json.dumps(program, sort_keys=True, separators=(',', ':'), allow_nan=False)
    return sha256(('discover/1\n' + raw).encode()).hexdigest()[:16]


def recorded(routes):
    """Only for offline fitting and examination. Never call from a live planner."""
    from . import city, dispatch_rank as model
    from .succession import Departure
    for route in routes:
        world = model.manifest(route)
        codes = [r[0] for r in city.replay(route-1)['rows']]
        if (codes[0] != world['depot'] or len(set(codes)) != len(codes)
                or set(codes) != set(world['stops'])):
            raise ValueError('Mismatched evidence for historical replay')
        for i in range(1, len(codes)-1):
            prefix = tuple(codes[:i])
            rows = tuple(model.rank(world, prefix)[:2])
            yield Departure(route, prefix, rows), codes[i]
