"""Induce small, inspectable comparisons from strict choices on public facts.

Programs are data. Only a single gap test, two levels of priority or a
two-term trade-off are allowed. No stop, presentation order, score, recorded
choice or route identifier is an operand. A fit ranks explanations of the
examples, without estimating probabilities or granting transfer authority.
"""
from collections import Counter
from copy import deepcopy
from itertools import combinations
from math import isfinite


# Label for a difference, unit, preference for smaller and larger values.
_CUES = {
    'travel': ('drive time', 's', 'shorter drive', 'longer drive'),
    'packages': ('parcel count', '', 'fewer parcels', 'more parcels'),
    'service': ('planned service', 's', 'less planned service', 'more planned service'),
    'onward': ('onward drive', 's', 'shorter onward drive', 'longer onward drive'),
    'neighbors': ('nearby stops', '', 'fewer stops within 90s', 'more stops within 90s'),
    'distance': ('straight-line distance', 'm', 'closer in a straight line', 'farther in a straight line'),
    'same': ('current-zone match', '', 'leave the current zone', 'stay in the current zone'),
    'heading': ('heading alignment', '', 'turn farther from the current heading', 'keep heading forward'),
    'back': ('reverse drive', 's', 'shorter reverse drive', 'longer reverse drive'),
    'zoneLeft': ('stops left in the zone', '', 'fewer stops left in the zone', 'more stops left in the zone'),
    'twoHop': ('drive plus onward time', 's', 'shorter drive plus onward trip', 'longer drive plus onward trip'),
}
_SCALE = 1_000_000
_MAX = 10_000_000


def _number(x, places):
    return type(x) in (int, float) and 0 <= x <= _MAX and x == round(x, places)


def _valid(p, ops):
    if type(p) is not dict or p.get('op') not in ops:
        return False
    op = p['op']
    if op in ('prefer', 'if') and (type(p.get('cue')) is not str or p['cue'] not in _CUES):
        return False
    if op == 'prefer':
        return (p.keys() == {'op', 'cue', 'sign'} and type(p['sign']) is int
                and p['sign'] in (-1, 1))
    if op == 'if':
        return (p.keys() == {'op', 'cue', 'gap', 'within', 'above'}
                and _number(p['gap'], 2)
                and all(_valid(p[k], ('prefer', 'then')) for k in ('within', 'above'))
                and p['within'] != p['above'])
    if op == 'then':
        a, b = 'first', 'fallback'
        if p.keys() != {'op', a, b}:
            return False
    else:
        a, b = 'a', 'b'
        if (p.keys() != {'op', a, b, 'weight'} or not _number(p['weight'], 6)
                or p['weight'] == 0):
            return False
    return (_valid(p[a], ('prefer',)) and _valid(p[b], ('prefer',))
            and p[a]['cue'] != p[b]['cue'])


def validate(program):
    """Check the grammar. The caller separately binds a specific approved fit."""
    if not _valid(program, ('prefer', 'then', 'if', 'sum')):
        raise ValueError('Invalid preference program')


def _delta(pair, cue):
    a, b = pair[0].get(cue), pair[1].get(cue)
    if a is None or b is None:
        return None
    for x in (a, b):
        if (type(x) not in (int, float) and not (cue == 'same' and type(x) is bool)
                or not -_MAX <= x <= _MAX or not isfinite(x)):
            raise ValueError('Expected a finite public fact')
    return round(a * 100) - round(b * 100)


def _value(p, pair):
    op = p['op']
    if op in ('prefer', 'if'):
        d = _delta(pair, p['cue'])
        if d is None:
            return None
        if op == 'prefer':
            return d * p['sign']
        branch = 'within' if abs(d) <= round(p['gap'] * 100) else 'above'
        return _value(p[branch], pair)
    if op == 'then':
        d = _value(p['first'], pair)
        # Only a known tie calls the fallback. Missing information stays missing.
        return _value(p['fallback'], pair) if d == 0 else d
    a, b = _value(p['a'], pair), _value(p['b'], pair)
    if a is not None and b is not None:
        return a * _SCALE + b * round(p['weight'] * _SCALE)


def vote(program, pair) -> int | None:
    """Return the preferred index or abstain for a tie or missing fact."""
    validate(program)
    if len(pair) != 2:
        raise ValueError('Expected two options')
    d = _value(program, pair)
    return int(d < 0) if d else None


def _format(x):
    return f'{x:.6f}'.rstrip('0').rstrip('.')


def _quantity(cue, amount):
    label, unit = _CUES[cue][:2]
    if unit:
        return f'{_format(amount)}{unit} of {label}'
    singular, plural = {
        'packages': ('parcel', 'parcels'),
        'neighbors': ('nearby stop', 'nearby stops'),
        'zoneLeft': ('remaining stop in the zone', 'remaining stops in the zone'),
        'same': ('current-zone match', 'current-zone matches'),
        'heading': ('point of heading alignment', 'points of heading alignment'),
    }[cue]
    noun = singular if amount == 1 else plural
    return f'{_format(amount)} {noun}'


def _explain(p):
    if p['op'] == 'prefer':
        return _CUES[p['cue']][2 if p['sign'] == -1 else 3]
    if p['op'] == 'then':
        return f"{_explain(p['first'])}, breaking ties by {_explain(p['fallback'])}"
    if p['op'] == 'if':
        label, unit = _CUES[p['cue']][:2]
        return (f"If the difference in {label} is at most {_format(p['gap'])}{unit}, "
                f"prefer {_explain(p['within'])}. Otherwise prefer {_explain(p['above'])}")
    a, b = p['a'], p['b']
    return (f"Balance {_explain(a)} against {_explain(b)}. "
            f"{_quantity(b['cue'], 1)} carries the same weight as {_quantity(a['cue'], p['weight'])}")


def describe(program) -> str:
    validate(program)
    text = _explain(program)
    return text[0].upper() + text[1:]


def _prefer(cue, sign):
    return dict(op='prefer', cue=cue, sign=sign)


def _leaves(columns):
    """Bit i records whether a leaf explained, contradicted or tied choice i."""
    simple = []
    for cue, values in columns.items():
        pos = neg = ties = 0
        for i, d in enumerate(values):
            if d is None:
                continue
            if d > 0:
                pos |= 1 << i
            elif d < 0:
                neg |= 1 << i
            else:
                ties |= 1 << i
        simple.append((_prefer(cue, -1), neg, pos, ties))
        simple.append((_prefer(cue, 1), pos, neg, ties))
    for p, yes, no, _ in simple:
        yield p, yes, no, 0
    for p, yes, no, ties in simple:
        if not ties or not (yes | no):
            continue
        for fallback, fy, fn, _ in simple:
            if ties & (fy | fn):
                yield (dict(op='then', first=p, fallback=fallback),
                       yes | (ties & fy), no | (ties & fn), 2)


def _splits(columns, leaves, n):
    """Find the least costly pair of leaves at every observed boundary.

    Losses add across branches, so each side can be optimized independently.
    A missing guard contributes an abstention under every branch choice.
    """
    minimum = max(2, (n + 9) // 10)
    if n < 2 * minimum:
        return

    def best(mask):
        # Each row starts at a cost of 3. A match saves 3, a mistake adds 1.
        winner = None
        for p, yes, no, penalty in leaves:
            hits = (yes & mask).bit_count()
            key = ((no & mask).bit_count() - 3 * hits + penalty, penalty, -hits)
            if winner is None or key < winner:
                winner, result = key, p
        return winner, result

    for cue, values in columns.items():
        groups = {}
        for i, d in enumerate(values):
            if d is not None:
                gap = abs(d)
                groups[gap] = groups.get(gap, 0) | (1 << i)
        left, right = 0, sum(groups.values())
        for gap, rows in sorted(groups.items()):
            left |= rows
            right ^= rows
            if min(left.bit_count(), right.bit_count()) < minimum or gap > _MAX * 100:
                continue
            (lo, lp, lh), within = best(left)
            (hi, hp, hh), above = best(right)
            if within != above and lh and hh:
                p = dict(op='if', cue=cue, gap=gap / 100, within=within, above=above)
                yield (3 * n + lo + hi + 6, lp + hp + 6, lh + hh), p


def _tradeoffs(columns, n):
    """Sweep the observed exchange rates where two signed cues disagree.

    Between consecutive rates every vote is constant. Fit one coefficient
    per orientation in the interior of the best supported interval, avoiding
    accidental ties. Negating both terms reverses all strict votes.
    """
    for a, b in combinations(columns, 2):
        for direction in (-1, 1):
            yes = no = 0
            changes = {}
            for x, y in zip(columns[a], columns[b]):
                if x is None or y is None:
                    continue
                y *= direction
                yes += (x or y) > 0
                no += (x or y) < 0
                if x * y < 0:
                    # First millionth with the second term strictly stronger.
                    q, r = divmod(abs(x) * _SCALE, abs(y))
                    shift, tie = changes.get(q + 1, (0, False))
                    changes[q + 1] = (shift + (1 if y > 0 else -1), tie or r == 0)
            best = {}
            lower = None
            for switch, (shift, tie) in sorted(changes.items()):
                upper = min(switch - 1 - tie, _MAX * _SCALE)
                if lower is not None and lower <= upper:
                    for sign, hits, errors in ((1, yes, no), (-1, no, yes)):
                        cost = 3 * n - 3 * hits + errors + 5
                        if sign not in best or cost < best[sign][0]:
                            best[sign] = cost, hits, (lower + upper) // 2
                yes += shift
                no -= shift
                lower = switch
            for sign, (cost, hits, ticks) in best.items():
                yield (cost, 5, -hits), dict(op='sum', a=_prefer(a, sign),
                                             b=_prefer(b, sign * direction), weight=ticks / _SCALE)


def fit(samples) -> list[dict]:
    """Rank up to 48 programs. On no evidence return the signed cues.

    A mistake costs 4 and abstention costs 3. Tie breakers cost 2, a fitted
    exchange rate 5 and a fitted split 6. Prefer simpler programs on ties.
    Limit siblings sharing a primary cue, guard or pair of weighted cues so
    the caller can ask questions across different plausible explanations.
    """
    columns = {k: [] for k in _CUES}
    for pair, choice in samples:
        if len(pair) != 2 or type(choice) is not int or choice not in (0, 1):
            raise ValueError('Expected two options and a strict choice')
        for cue, values in columns.items():
            d = _delta(pair, cue)
            values.append(-d if choice and d is not None else d)
    n = len(columns['travel'])
    leaves = list(_leaves(columns))
    ranked = [((3 * n - 3 * yes.bit_count() + no.bit_count() + penalty,
                penalty, -yes.bit_count()), program) for program, yes, no, penalty in leaves]
    ranked.extend(_splits(columns, leaves, n))
    ranked.extend(_tradeoffs(columns, n))
    counts = Counter()
    result = []
    for _, p in sorted(ranked, key=lambda item: item[0]):
        if p['op'] == 'then':
            group = 'then', p['first']['cue']
        elif p['op'] == 'sum':
            group = 'sum', p['a']['cue'], p['b']['cue']
        else:
            group = p['op'], p['cue']
        if counts[group] < 2:
            counts[group] += 1
            result.append(deepcopy(p))
            if len(result) == 48:
                break
    return result
