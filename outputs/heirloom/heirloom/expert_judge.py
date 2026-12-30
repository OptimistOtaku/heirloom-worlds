"""Grade one complete, blinded comparison on autonomous Amazon departures.

The caller freezes the rule, runs the masking and revocation controls and
collects replies in case order. The judge checks those outputs against the
planner and returns counts only. Eligibility still requires separate consent.
"""
from . import dispatch_rank, succession


_FIELDS = frozenset(('route', 'step', 'kind', 'base', 'prediction', 'options',
                     'withdrawn', 'restored'))
_KINDS = ('audit', 'challenge')


def _check_case(case, reply):
    if type(case) is not dict or case.keys() != _FIELDS:
        raise ValueError('Expected a frozen comparison')
    route, step, kind = case['route'], case['step'], case['kind']
    if (type(route) is not int or route not in succession.EXAM or type(step) is not int
            or type(kind) is not str or kind not in _KINDS):
        raise ValueError('Invalid exam departure')
    departure = next((d for d in succession.departures(route) if len(d.prefix) == step), None)
    if departure is None:
        raise ValueError('Unknown exam step')
    first, second = (row['code'] for row in departure.rows)
    options, prediction = case['options'], case['prediction']
    if (type(options) is not list or len(options) != 2 or any(type(c) is not str for c in options)
            or set(options) != {first, second}
            or type(case['base']) is not str or case['base'] != first
            or type(prediction) is not str or prediction not in options
            or (kind == 'challenge' and prediction == first)):
        raise ValueError('Comparison does not match the planner pair or challenge')
    if (case['withdrawn'] is not None or type(case['restored']) is not str
            or case['restored'] != first):
        raise ValueError('Masking or revocation control failed')
    if type(reply) is not str or reply not in (first, second, 'either', 'missing'):
        raise ValueError('Unknown exam response')


def grade(cases, replies):
    """Compare strict votes only. Missing information vetoes the entire exam."""
    if (type(cases) is not tuple or type(replies) is not tuple
            or len(cases) != 6 or len(replies) != 6):
        raise ValueError('Expected six comparisons and six replies')
    required = {(route, kind) for route in succession.EXAM for kind in _KINDS}
    seen = set()
    counts = {kind: dict(total=0, answered=0, base=0, learned=0, gains=0, losses=0)
              for kind in _KINDS}
    gained = set()
    for case, reply in zip(cases, replies, strict=True):
        _check_case(case, reply)
        route, step, kind = case['route'], case['step'], case['kind']
        if (route, kind) not in required or (route, step) in seen:
            raise ValueError('Repeated departure or comparison type on one route')
        required.remove((route, kind))
        seen.add((route, step))
        row = counts[kind]
        row['total'] += 1
        if reply in ('either', 'missing'):
            continue
        base, learned = reply == case['base'], reply == case['prediction']
        row['answered'] += 1
        row['base'] += base
        row['learned'] += learned
        row['gains'] += learned and not base
        row['losses'] += base and not learned
        if learned and not base:
            gained.add(dispatch_rank.manifest(route)['station'])
    if required:
        raise ValueError('Incomplete station coverage')

    totals = {key: sum(row[key] for row in counts.values()) for key in counts['audit']}
    if 'missing' in replies:
        reason = 'missing'
    elif totals['answered'] < 5:
        reason = 'uncertain'
    elif totals['losses']:
        reason = 'harm'
    elif len(gained) < 2:
        reason = 'support'
    else:
        reason = 'approved'
    # Every case passed both controls, including any without a strict vote.
    return dict(eligible=reason == 'approved', reason=reason, **totals,
                refused=len(cases), restored=len(cases), stations=len(gained), byKind=counts)
