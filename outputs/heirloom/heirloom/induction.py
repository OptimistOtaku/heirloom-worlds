"""Learn a preference over two live finalists by eliminating inconsistent rules.

Rules see only the facts shown to the teacher. The caller owns the pool of
feasible pairs, the remaining keys and any decision to try a draft.
"""

# Public id -> displayed fact, direction to prefer, short explanation.
_SIMPLE = {
    'travel': ('travel', -1, 'Shorter drive'),
    'load': ('packages', 1, 'More parcels'),
    'service': ('service', -1, 'Less planned service time'),
    'next': ('onward', -1, 'Shorter onward trip'),
    'cluster': ('neighbors', 1, 'More stops within a 90s drive'),
    'near': ('distance', -1, 'Closer in a straight line'),
    'zone': ('same', 1, 'Stay in the current zone'),
    'heading': ('heading', 1, 'Keep heading forward'),
}
_CONDITIONAL = {
    'load30': ('load', 30),
    'load60': ('load', 60),
    'service30': ('service', 30),
    'zone60': ('zone', 60),
}


def hypotheses() -> tuple[str, ...]:
    return (*_SIMPLE, *_CONDITIONAL)


def describe(key: str) -> str:
    if key in _CONDITIONAL:
        cue, seconds = _CONDITIONAL[key]
        return f'{_SIMPLE[cue][2]} if drives differ by ≤{seconds}s, otherwise shorter drive'
    return _SIMPLE[key][2]


def facts(row) -> dict:
    """Round *before* comparing so no rule relies on invisible precision."""
    f = row['features']
    return dict(travel=round(f[0], 1), packages=int(f[15]), service=round(f[16], 1),
                onward=round(f[13], 1), neighbors=int(f[14]), distance=round(f[4]),
                same=bool(f[7]) if f[8] else None, heading=round(f[6], 2))


def _preference(key, left, right):
    conditional = key in _CONDITIONAL
    if conditional:
        key, seconds = _CONDITIONAL[key]
        # Compare integer tenths to preserve the inclusive boundary.
        gap = abs(round(left['travel'] * 10) - round(right['travel'] * 10))
        if gap > seconds * 10:
            key = 'travel'
    field, sign, _ = _SIMPLE[key]
    a, b = left[field], right[field]
    if a is None or b is None:
        return None
    if conditional and a == b:
        # A known tie on the priority cue falls back to the shorter drive.
        a, b, sign = left['travel'], right['travel'], -1
    return None if a == b else int(sign * b > sign * a)


def vote(key: str, rows) -> int | None:
    """Return a strict preference, or abstain for a tie or unavailable fact."""
    if len(rows) < 2 or key not in _SIMPLE and key not in _CONDITIONAL:
        return None
    return _preference(key, facts(rows[0]), facts(rows[1]))


def _ordered(keys):
    remaining = set(keys)
    return tuple(k for k in hypotheses() if k in remaining)


def narrow(keys, rows, answer: int) -> tuple[str, ...]:
    """Keep only rules explaining this strict answer, including its direction.

    An abstaining rule cannot explain a strict preference. For an indifferent
    teacher or a skipped pair, the caller leaves the keys unchanged instead.
    """
    if type(answer) is not int or answer not in (0, 1) or len(rows) < 2:
        raise ValueError('Choose one of two finalists')
    return tuple(k for k in _ordered(keys) if vote(k, rows) == answer)


def select(keys, pairs) -> int | None:
    """Seek opposing votes and maximize the size of the smaller decisive camp.

    Break equal splits by preferring fewer abstentions, then pool order. A
    tie or missing observation alone never counts as a disagreement.
    """
    keys = _ordered(keys)
    if len(keys) < 2:
        return None
    best, index = (0, 0), None
    for i, rows in enumerate(pairs):
        if len(rows) < 2:
            continue
        a, b = facts(rows[0]), facts(rows[1])
        votes = [_preference(k, a, b) for k in keys]
        left, right = votes.count(0), votes.count(1)
        score = min(left, right), left + right
        if left and right and score > best:
            best, index = score, i
    return index


def propose(keys) -> str | None:
    """Draft a simple rule first. Multiple survivors remain genuine alternatives."""
    remaining = _ordered(keys)
    if not remaining or remaining == hypotheses():
        return None
    return remaining[0]
