"""Second, explicitly assisted study. No fit, respondent history or labels at prediction."""
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from heirloom import dispatch_rank, succession, synthesis
from heirloom.expert_protocol import digest, facts


def ratio_vote(pair):
    # Cross-multiply displayed tenths. No invented close-call threshold.
    def terms(row):
        values = [row.get(key) for key in ('travel', 'service', 'onward')]
        n = row.get('packages')
        if None in values or type(n) is not int or n <= 0:
            return None
        return sum(round(x*10) for x in values), n
    a, b = map(terms, pair)
    if a is None or b is None:
        return None
    delta = a[0]*b[1] - b[0]*a[1]
    return int(delta > 0) if delta else None


def contrasts(program):
    """One disagreement per separate trial route. Ignore exam and teaching routes."""
    synthesis.validate(program)
    rows = []
    for route in succession.TRIAL:
        world = dispatch_rank.manifest(route)
        path = [world['depot']]
        options = []
        while len(path)+1 < len(world['stops']):
            ranked = tuple(dispatch_rank.rank(world, path)[:2])
            case = succession.Departure(route, tuple(path), ranked)
            pair = facts(case, True)
            old, explained = synthesis.vote(program, pair), ratio_vote(pair)
            if None not in (old, explained) and old != explained:
                codes = [r['code'] for r in ranked]
                options.append(dict(route=route, step=len(path), base=codes[0], shortcut=codes[old],
                                    assisted=codes[explained], facts=pair, options=codes))
            path.append(ranked[0]['code'])
        if not options:
            raise ValueError('Missing contrast on a trial route')
        rows.append(min(options, key=lambda r:digest(['proxy-contrast/1',route,r['step']])))
    return rows


if __name__ == '__main__':
    print(json.dumps(contrasts(json.load(sys.stdin)), allow_nan=False))
