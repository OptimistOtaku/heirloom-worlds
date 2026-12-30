"""Autonomous dispatch sandbox. The state contains only the agent's own visits."""
from collections import OrderedDict
from copy import deepcopy
from functools import lru_cache
import math
from secrets import token_urlsafe
from threading import Lock
from time import monotonic

from . import dispatch_rank as model
from . import dispatch_skills, induction, discovery_data, synthesis
from .world import packet, load


# The comparison is directional. A coach can only select facts that distinguish
# the demonstrated stop from the model's choice. None are inferred motives.
CUES = {
    'travel': (0, -1, 'Shorter drive'),
    'near': (4, -1, 'Closer on the map'),
    'zone': (7, 1, 'Stay in this zone'),
    'load': (15, 1, 'More parcels'),
    'service': (16, -1, 'Less service time'),
    'next': (13, -1, 'Shorter onward trip'),
    'cluster': (14, 1, 'More stops nearby'),
    'heading': (6, 1, 'Keep heading forward'),
}


def check(ok, reason='That action is unavailable. Refresh the shift and try again.'):
    if not ok:
        raise ValueError(reason)


@lru_cache(maxsize=1)
def study():
    """Optional inspection evidence, never part of agent observations."""
    record = load('dispatch_receipt.json')
    check(record['manifest'] == model.DIGEST and record['base_version'] == packet()['version']
          and record['dream_version'] == load('dream_skill.json')['version']
          and [r['route'] for r in record['routes']] == [r['route'] for r in model.catalog()]
          and record['comparisons'] == 9*len(record['routes']))
    return record


def cues(first, other):
    a, b = first['features'], other['features']
    return [key for key, (i, sign, _) in CUES.items() if sign * (b[i] - a[i]) > 1e-5]


def options(world, lane, held):
    """Recompute candidate scores from current state on every dispatch."""
    ranked = model.rank(world, lane['visited'], exclude=[held] if held else [])
    if not ranked:
        return [], None
    reason = None
    if lane['skills']:
        result = dispatch_skills.decide(world, lane['visited'], ranked)
        if result['switch']:
            ranked[0], ranked[1] = ranked[1], ranked[0]
            reason = result['skill']
    rule = lane['rule']
    switch = False
    if rule and len(ranked) >= 2:
        if isinstance(rule, dict):
            switch = synthesis.vote(rule, discovery_data.observations(ranked[:2])) == 1
        elif rule.startswith('trial/'):
            switch = induction.vote(rule[6:], ranked[:2]) == 1
        else:
            switch = rule in cues(*ranked[:2])
    if switch:
        ranked[0], ranked[1] = ranked[1], ranked[0]
        reason = rule
    return ranked, reason


def plan(world, lane):
    rows, effect = options(world, lane, lane['held'])
    lane['effect'] = effect
    lane['count'] = len(rows)
    lane['close'] = len(rows) > 1 and abs(rows[0]['score'] - rows[1]['score']) < .5
    lane['choices'] = []
    for item in rows[:3]:
        f = item['features']
        stop = dict(code=item['code'], travel=round(f[0], 1), service=round(f[16], 1),
                    packages=int(f[15]), same=bool(f[7]), neighbors=int(f[14]),
                    distance=round(f[4]), onward=round(f[13], 1), heading=round(f[6], 4),
                    score=round(item['score'], 4), cues=cues(rows[0], item))
        lane['choices'].append(stop)
    lane['target'] = rows[0]['code'] if rows else None
    lane['current'] = lane['visited'][-1]


def arrive(world, lane, code, effect):
    last = lane['visited'][-1]
    stop = world['stops'][code]
    check(code not in lane['visited'] and code != lane['held'])
    travel = model.travel(world, last, code)
    lane['travel'] += travel
    lane['service'] += stop['service']
    lane['parcels'] += stop['packages']
    lane['visited'].append(code)
    lane['history'].append(dict(start=last, end=code, effect=effect, held=lane['held'],
                                travel=round(travel, 1)))
    lane['held'] = None


def project(world, lane, rule):
    """An isolated end-to-end forecast. No guessed outcomes or teacher labels."""
    copy = deepcopy(lane)
    copy['rule'] = rule
    first = len(copy['visited'])
    changes = 0
    while len(copy['visited']) < len(world['stops']):
        rows, effect = options(world, copy, copy['held'])
        changes += int(rule is not None and effect == rule)
        arrive(world, copy, rows[0]['code'], effect)
    return dict(path=copy['visited'][first:], changes=changes,
                travel=round(copy['travel'] - lane['travel'], 1),
                service=round(copy['service'] - lane['service'], 1))


def map_rows(world):
    # Use only the stop manifest. The historical city archive stays out of this process.
    stops = world['stops']
    distances = sorted(math.hypot(s['x'], s['z']) for s in stops.values())
    radius = max(1, distances[int(.9 * (len(stops)-1))])
    rows = []
    for code in sorted(stops, key=lambda c: (c != world['depot'], c)):
        s = stops[code]
        scale = min(55/radius, 68/max(1, math.hypot(s['x'], s['z'])))
        rows.append([code, s['zone'], round(s['x']*scale, 1), round(s['z']*scale, 1)])
    return rows


def initial(world):
    return dict(visited=[world['depot']], travel=0., service=0., parcels=0, history=[],
                held=None, rule=None, skills=False)


def branch(lane, rule=None):
    control = deepcopy(lane)
    control['rule'] = None
    if rule is None:
        control['skills'] = False
    learner = deepcopy(control)
    learner['skills'] = control['skills'] or rule is None
    learner['rule'] = rule
    return [control, learner]


def public(lanes):
    """Expose stable effect labels. Programs stay in server-owned snapshots."""
    result = deepcopy(lanes)
    for lane in result:
        for obj, field in [(lane, 'rule'), (lane, 'effect'), *((h, 'effect') for h in lane['history'])]:
            if isinstance(obj.get(field), dict):
                obj[field] = 'discovered/' + discovery_data.identity(obj[field])
    return result


class Sessions:
    """Only the server can advance time, select the AI's action or update the ledger."""
    def __init__(self):
        self.records = OrderedDict()
        self.lock = Lock()

    def open(self, route, pair=False, *, preference=None, program=None):
        check(type(route) is int and route in {r['route'] for r in model.catalog()})
        check(preference is None or (pair and preference in induction.hypotheses()))
        check(program is None or (pair and preference is None))
        world = model.manifest(route)
        lane = initial(world)
        labels = {k:v[2] for k,v in CUES.items()}
        rule = None
        if program is not None:
            rule = deepcopy(program)
            labels['discovered/' + discovery_data.identity(rule)] = synthesis.describe(rule)
        if preference:
            rule = 'trial/' + preference
            labels[rule] = induction.describe(preference)
        lanes = branch(lane, rule) if pair else [lane]
        for lane in lanes:
            plan(world, lane)
        token = token_urlsafe(24)
        with self.lock:
            self.records[token] = (monotonic(), 0, route, lanes)
            while len(self.records) > 32:
                self.records.popitem(last=False)
        return dict(session=token, revision=0, route=route, station=world['station'],
                    routes=model.catalog(), rows=map_rows(world), lanes=public(lanes),
                    packages=sum(x['packages'] for x in world['stops'].values()),
                    cues=labels, model=packet()['version'],
                    trees=packet()['trees'])

    def change(self, req):
        token, rev, action = req.get('session'), req.get('revision'), req.get('action')
        inputs = {'step':set(), 'finish':set(), 'hold':{'code'}, 'release':set(), 'fork':set(), 'solo':set(),
                  'revoke':set(), 'inherit':set(), 'try':{'cue'}, 'teach':{'cue'}, 'send':{'code'}}
        check(isinstance(action, str) and action in inputs and
              set(req) == {'session','revision','action'} | inputs[action])
        with self.lock:
            check(isinstance(token, str) and token in self.records)
            started, current, route, saved = self.records[token]
            check(monotonic()-started < 1800 and type(rev) is int and current == rev,
                  'This shift changed or expired. Start a new shift.')
        # Never edit a published state. A second version check guards concurrent
        # requests without keeping the global lock through an entire forecast.
        world = model.manifest(route)
        lanes = deepcopy(saved)
        active = lanes[-1]
        check(active['target'] is not None, 'This route is complete.')
        code, cue = req.get('code'), req.get('cue')
        if action == 'finish':
            for lane in lanes:
                while len(lane['visited']) < len(world['stops']):
                    rows, effect = options(world, lane, lane['held'])
                    arrive(world, lane, rows[0]['code'], effect)
        elif action in ('step','send'):
            if action == 'send':
                check(code in [c['code'] for c in active['choices']])
            for lane in lanes:
                manual = action == 'send' and lane is active
                arrive(world, lane, code if manual else lane['target'],
                       'operator' if manual else lane['effect'])
        elif action == 'hold':
            check(code in [c['code'] for c in active['choices']] and
                  len(world['stops']) > len(active['visited'])+1 and not active['held'])
            # Both agents face the same constraint unless one has already visited it.
            for lane in lanes:
                lane['held'] = code if code not in lane['visited'] else None
        elif action == 'release':
            check(active['held'])
            for lane in lanes:
                lane['held'] = None
        elif action == 'fork':
            check(len(lanes) == 1)
            lanes = branch(active, active['rule'])
        elif action == 'solo':
            check(len(lanes) == 2)
            lanes = [active]
        elif action == 'revoke':
            check(active['rule'] or active['skills'])
            if active['rule']:
                active['rule'] = None
            else:
                active['skills'] = False
        elif action == 'inherit':
            check(not active['skills'] and not active['rule'])
            active['skills'] = True
        else:
            check(not active['rule'] and len(active['choices']) >= 2 and
                  cue in active['choices'][1]['cues'])
            if action == 'try':
                return dict(revision=rev, before=project(world, active, None),
                            after=project(world, active, cue))
            lanes = branch(active, cue)
        for lane in lanes:
            plan(world, lane)
        with self.lock:
            check(token in self.records and self.records[token][1] == rev,
                  'Another action changed this shift.')
            self.records[token] = (monotonic(), rev+1, route, lanes)
            self.records.move_to_end(token)
        return dict(session=token, revision=rev+1, lanes=public(lanes))


lab = Sessions()
