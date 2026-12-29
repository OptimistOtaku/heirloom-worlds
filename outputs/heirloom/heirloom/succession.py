"""Decision-time interview material from unlabelled, autonomous planner paths."""
from dataclasses import dataclass
from functools import lru_cache
from hashlib import sha256
import json

from . import dispatch, dispatch_rank as model, induction
from .world import DATA, packet

TEACH = (1, 653, 661, 792, 881, 1130, 1176)
EXAM = (1894, 1915, 2211)
TRIAL = (262, 927, 1366, 1383, 1415, 1835)


@dataclass(frozen=True)
class Departure:
    route: int
    prefix: tuple
    rows: tuple

    def present(self, flip):
        world = model.manifest(self.route)
        rows = self.rows[::-1] if flip else self.rows
        return dict(route=self.route, station=world['station'], rows=dispatch.map_rows(world),
                    visited=self.prefix, options=[r['code'] for r in rows],
                    facts=[induction.facts(r) for r in rows])


@lru_cache(maxsize=len(TEACH) + len(EXAM))
def departures(route):
    """Teaching uses ten departures per route. Search the entire challenge path."""
    dispatch.check(route in TEACH + EXAM)
    world = model.manifest(route)
    prefix = [world['depot']]
    cases = []
    while len(prefix) + 1 < len(world['stops']):
        rows = model.rank(world, prefix)[:2]
        cases.append(Departure(route, tuple(prefix), tuple(rows)))
        prefix.append(rows[0]['code'])
        if route in TEACH and len(cases) == 10:
            break
    return tuple(cases)


@lru_cache(maxsize=1)
def classroom():
    return tuple(case for route in TEACH for case in departures(route))


@lru_cache(maxsize=16)
def challenges(key):
    """Maximize the original planner's opposition, without looking at any response."""
    result = []
    for route in EXAM:
        switches = (c for c in departures(route) if induction.vote(key, c.rows) == 1)
        case = max(switches, default=None, key=lambda c: c.rows[0]['score'] - c.rows[1]['score'])
        if case is None:
            return ()
        result.append(case)
    return tuple(result)


def lineage():
    """Bind the receipt to all rule definitions, controls and exercised votes."""
    cases = classroom() + tuple(c for route in EXAM for c in departures(route))
    contract = [(k, induction.describe(k), [induction.vote(k, c.rows) for c in cases])
                for k in induction.hypotheses()]
    return dict(manifest=model.DIGEST, planner=packet()['version'],
                protocol='succession/1', teach=list(TEACH), exam=list(EXAM), trial=list(TRIAL),
                catalogue=sha256(json.dumps(contract, separators=(',', ':')).encode()).hexdigest())


@lru_cache(maxsize=1)
def inspected():
    raw = (DATA / 'succession_receipt.json').read_bytes()
    dispatch.check(sha256(raw).hexdigest() ==
                   '34037388971b1a6f57bb154260049d8b233fbb724ac959fe66bf764b9395ad0d',
                   'The saved rehearsal results changed. Recheck them before transfer.')
    report = json.loads(raw)
    dispatch.check(report['source'] == lineage() and
                   list(report['results']) == list(induction.hypotheses()) and
                   all([r['route'] for r in rows] == list(TRIAL) for rows in report['results'].values()),
                   'Recheck the rehearsal data before approving a lesson.')
    return report['results']
