"""Interactive skill discovery. All programs are fitted server-side."""
from collections import OrderedDict
from copy import copy
from dataclasses import dataclass
from functools import lru_cache
from hashlib import sha256
import json
from secrets import randbelow, token_urlsafe
from threading import Lock
from time import monotonic

from . import dispatch, dispatch_rank as model, succession, synthesis
from .discovery_data import identity, observations
from .dispatch import check
from .world import DATA, packet

LIMIT = 8
MIN_STRICT = 5
RECEIPT = 'a1d57e1497568b294c8dc448c85700aab7b7ac36a1a24d1e78a7321f8d54fd34'


@lru_cache(maxsize=len(succession.TRIAL))
def _base(route):
    world = model.manifest(route)
    return dispatch.project(world, dispatch.initial(world), None)['travel']


def trials(program):
    """Start a new autonomous planner per route, with no historical prefix."""
    synthesis.validate(program)
    results = []
    for route in succession.TRIAL:
        world = model.manifest(route)
        before = _base(route)
        after = dispatch.project(world, dispatch.initial(world), program)
        results.append(dict(route=route, before=before, after=after['travel'],
                            delta=round(after['travel']-before, 1), switches=after['changes']))
    return results


def present(case, flip=False):
    state = case.present(flip)
    state['facts'] = observations(case.rows[::-1] if flip else case.rows)
    return state


def result(case, flip, choice, program):
    prediction = case.rows[synthesis.vote(program, observations(case.rows)) or 0]['code']
    shown = present(case, flip)
    out = dict(case=shown, base=case.rows[0]['code'], prediction=prediction,
               choice=choice, agree=choice == prediction)
    if program['op'] == 'sum':
        # Explain signed weights in the first cue's units. Use the same hundredths
        # as the interpreter, including for heading. These are preference scores.
        a, b, w = program['a'], program['b'], program['weight']
        parts = []
        sign = a['sign'] * b['sign']
        for code, f in zip(shown['options'], shown['facts'], strict=True):
            if f[a['cue']] is None or f[b['cue']] is None:
                return out
            x, y = (round(f[t['cue']] * 100) / 100 for t in (a,b))
            score = f'{x+sign*y*w:.8f}'.rstrip('0').rstrip('.')
            parts.append(f"{code} {x:g} {'+' if sign > 0 else '−'} {y:g} × {w} = {score}")
        out['calculation'] = ('Lower' if a['sign'] < 0 else 'Higher') + ' wins. ' + ' · '.join(parts)
    return out


def archive():
    """Reconstruct only the audited examples for display. Never train from this receipt."""
    from . import city
    receipt = (DATA / 'discovery_receipt.json').read_bytes()
    report = (DATA / 'discovery.json').read_bytes()
    check(sha256(receipt).hexdigest() == RECEIPT, 'Recheck the discovery receipt.')
    source = json.loads(receipt)['source']
    check(source == dict(report=sha256(report).hexdigest(), manifest=model.DIGEST,
                         planner=packet()['version'], archive=city.catalog()['version']),
          'Recheck the archive and planner before using this lesson.')
    data = json.loads(report)
    program = data['program']
    check(identity(program) == data['id'])
    examples = []
    for row in data['examples']:
        route, step = row['route'], row['step']
        world = model.manifest(route)
        codes = [item[0] for item in city.replay(route-1)['rows']]
        prefix = tuple(codes[:step])
        check(codes[step] == row['choice'])
        case = succession.Departure(route, prefix, tuple(model.rank(world, prefix)[:2]))
        examples.append(result(case, False, row['choice'], program))
    return program, dict(results=examples, trials=data['trials'], evidence=data['evidence'])


@lru_cache(maxsize=1)
def classroom():
    return tuple(observations(c.rows) for c in succession.classroom())


def question(asked, candidates):
    """Prefer disagreement between plausible programs, then a fresh route and broad coverage."""
    cases = succession.classroom()
    used = {cases[i].route for i in asked}

    def value(i):
        votes = [0, 0]
        for rank, program in enumerate(candidates):
            side = synthesis.vote(program, classroom()[i])
            if side is not None:
                votes[side] += 1 / (rank + 1)
        return min(votes), cases[i].route not in used, sum(votes)

    return max((i for i in range(len(cases)) if i not in asked), key=value)


def challenges(program):
    cases = []
    for route in succession.EXAM:
        changes = (c for c in succession.departures(route)
                   if synthesis.vote(program, observations(c.rows)) == 1)
        hardest = max(changes, default=None, key=lambda c: c.rows[0]['score']-c.rows[1]['score'])
        if hardest is None:
            return ()
        cases.append(hardest)
    return tuple(cases)


@dataclass
class Discovery:
    mode: str
    stage: str = 'teach'
    reason: str = ''
    asked: tuple = ()
    samples: tuple = ()
    exams: tuple = ()
    replies: tuple = ()
    sides: tuple = ()
    program: dict | None = None
    current: int = 0
    flip: int = 0
    review: dict | None = None

    def block(self, reason):
        self.stage, self.reason = 'blocked', reason

    def select(self):
        candidates = synthesis.fit(self.samples)
        if len(self.asked) < LIMIT:
            self.current = question(self.asked, candidates)
            self.flip = randbelow(2)
            return
        if len(self.samples) < MIN_STRICT:
            return self.block('insufficient')
        self.program = next((p for p in candidates if all(synthesis.vote(p, pair) == side
                             for pair, side in self.samples)), None)
        if self.program is None:
            return self.block('conflict')
        self.exams = challenges(self.program)
        if not self.exams:
            return self.block('coverage')
        pattern = 1 + randbelow((1 << len(self.exams))-2)
        self.sides = tuple((pattern >> i) & 1 for i in range(len(self.exams)))
        self.stage, self.flip = 'exam', self.sides[0]

    def case(self):
        check(self.stage in ('teach', 'exam'))
        if self.stage == 'exam':
            return self.exams[len(self.replies)]
        return succession.classroom()[self.current]

    def answer(self, side):
        check(side in ('A', 'B', 'either', 'missing'))
        case = self.case()
        if side == 'missing':
            return self.block('missing')
        picked = None if side == 'either' else int(side == 'B') ^ self.flip
        if self.stage == 'teach':
            self.asked += (self.current,)
            if picked is not None:
                self.samples += ((classroom()[self.current], picked),)
            return self.select()
        self.replies += (case.rows[picked]['code'] if picked is not None else None,)
        if len(self.replies) < len(self.exams):
            self.flip = self.sides[len(self.replies)]
            return
        results = [result(c, flip, choice, self.program)
                   for c, flip, choice in zip(self.exams, self.sides, self.replies, strict=True)]
        self.review = dict(results=results)
        if not all(item['agree'] for item in results):
            return self.block('disagreement')
        self.review['trials'] = trials(self.program)
        self.stage = 'review'

    def public(self):
        state = dict(mode=self.mode, stage=self.stage, reason=self.reason, taught=len(self.samples),
                     skipped=len(self.asked)-len(self.samples), limit=LIMIT, tested=len(self.replies),
                     required=len(succession.EXAM))
        if self.stage in ('teach', 'exam'):
            state['case'] = present(self.case(), self.flip)
        elif self.review:
            state.update(self.review, lesson=synthesis.describe(self.program), id=identity(self.program))
        return state


class Sessions:
    """One-time approval, bounded local history and optimistic revision checks."""
    def __init__(self):
        self.lock = Lock()
        self.records = OrderedDict()

    def prune(self):
        while self.records and next(iter(self.records.values()))[0] <= monotonic()-1800:
            self.records.popitem(last=False)

    def open(self, mode='archive'):
        check(mode in ('archive', 'teach'))
        session = Discovery(mode)
        if mode == 'archive':
            session.program, session.review = archive()
            session.stage, session.reason = 'review', 'regression'
        else:
            session.select()
        token = token_urlsafe(24)
        with self.lock:
            self.prune()
            self.records[token] = (monotonic(), 0, session)
            while len(self.records) > 32:
                self.records.popitem(last=False)
        return dict(session=token, revision=0, **session.public())

    def change(self, data):
        action, token, rev = data.get('action'), data.get('session'), data.get('revision')
        extra = {'approve': {'route', 'consent'}, 'answer': {'side'}, 'discard': set()}
        check(isinstance(action, str) and action in extra and type(rev) is int
              and isinstance(token, str) and set(data) == {'session','revision','action'} | extra[action])

        def current():
            self.prune()
            check(token in self.records and self.records[token][1] == rev,
                  'This lesson changed or expired. Start again.')
            return self.records[token][2]

        with self.lock:
            session = copy(current())
            if action == 'discard':
                del self.records[token]
                return dict(stage='closed')
            if action == 'approve':
                check(session.stage == 'review' and data['consent'] is True and
                      type(data['route']) is int and data['route'] in succession.TRIAL)
                shift = dispatch.lab.open(data['route'], True, program=session.program)
                del self.records[token]
                return shift
        session.answer(data['side'])
        state = session.public()
        with self.lock:
            current()
            self.records[token] = (monotonic(), rev+1, session)
            self.records.move_to_end(token)
        return dict(session=token, revision=rev+1, **state)


lab = Sessions()
