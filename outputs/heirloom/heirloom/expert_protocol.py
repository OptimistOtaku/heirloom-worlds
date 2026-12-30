"""The human test samples real departures without looking at historical targets."""
from functools import lru_cache
from hashlib import sha256
import json

from . import discovery, succession, synthesis
from .discovery_data import observations
from .dispatch import check

LIMIT = 8
MIN_STRICT = 5
BRIEF = ('travel', 'packages', 'service', 'onward', 'neighbors', 'same', 'twoHop')


def canonical(data):
    return json.dumps(data, sort_keys=True, separators=(',', ':'), allow_nan=False)


def digest(data):
    return sha256(canonical(data).encode()).hexdigest()


def facts(case, brief=False):
    pair = observations(case.rows)
    return [{k: row[k] for k in BRIEF} for row in pair] if brief else pair


@lru_cache(maxsize=1)
def teaching():
    """Fixed before the interview. Spread the questions over conflicting priorities."""
    cases = succession.classroom()
    directions = (-1, 1, -1, -1, 1, 1, -1)
    def pattern(c):
        left, right = facts(c, True)
        def sign(k):
            x, y = left[k], right[k]
            return 0 if x is None or y is None else (x > y) - (x < y)
        row = tuple(s * sign(k) for k, s in zip(BRIEF, directions))
        return row if row[0] >= 0 else tuple(-x for x in row)
    patterns = [pattern(c) for c in cases]
    chosen = []
    for _ in range(LIMIT):
        used = {cases[i].route for i in chosen}
        def priority(i):
            p = patterns[i]
            diversity = min((sum(x != y for x, y in zip(p, patterns[j])) for j in chosen), default=0)
            return (cases[i].route not in used, bool(p[0]), min(p.count(-1), p.count(1)),
                    diversity, -p.count(0))
        chosen.append(max((i for i in range(len(cases)) if i not in chosen), key=priority))
    return tuple(cases[i] for i in chosen)


def learn(answers, brief=False):
    check(len(answers) == LIMIT)
    samples = [(facts(c, brief), pick) for c, pick in zip(teaching(), answers, strict=True)
               if pick is not None]
    if len(samples) < MIN_STRICT:
        return None, 'insufficient'
    for program in synthesis.fit(samples):
        if all(synthesis.vote(program, pair) == side for pair, side in samples):
            return program, ''
    return None, 'conflict'


@lru_cache(maxsize=1)
def audit():
    """One fixed departure per exam station. No model predictions enter this draw."""
    return tuple(min(succession.departures(r),
                     key=lambda c: digest(['expert-audit/1', r, len(c.prefix)]))
                 for r in succession.EXAM)


def panel(program):
    # Keep the fixed question even when the rule ties. Never substitute a better one.
    pairs = []
    for fixed in audit():
        route = fixed.route
        changes = (c for c in succession.departures(route) if c != fixed
                   and synthesis.vote(program, facts(c)) == 1)
        hardest = max(changes, default=None, key=lambda c: c.rows[0]['score'] - c.rows[1]['score'])
        if hardest is None:
            return ()
        pairs.extend((('audit', fixed), ('challenge', hardest)))
    return tuple(pairs)


def cue(program):
    if program['op'] in ('if', 'prefer'):
        return program['cue']
    return program['first' if program['op']=='then' else 'a']['cue']


def display(case, flip):
    return discovery.present(case, flip)
