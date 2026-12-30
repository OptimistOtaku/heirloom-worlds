"""Memory-only expert test. Freeze a fresh recipient's actions before collecting votes."""
from collections import OrderedDict
from copy import deepcopy
from dataclasses import dataclass
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
from threading import BoundedSemaphore, Lock
from time import monotonic

from . import discovery, dispatch, expert_judge, expert_protocol as protocol
from . import succession, synthesis, dispatch_rank
from .discovery_data import identity
from .dispatch import check

WORKERS = BoundedSemaphore(2)
CHILD = Path(__file__).with_name('expert_child.py')


def recipient(program):
    """Start a new interpreter, without SDK, environment keys, or a transcript."""
    synthesis.validate(program)
    env = {k: os.environ[k] for k in ('SystemRoot','WINDIR','TMP','TEMP') if k in os.environ}
    with WORKERS:
        try:
            child = subprocess.run([sys.executable, '-I', '-S', '-B', str(CHILD)],
                                   input=protocol.canonical(program), env=env, text=True,
                                   capture_output=True, timeout=30, check=True)
        except (OSError, subprocess.SubprocessError) as exc:
            raise ValueError('Could not verify a fresh apprentice. Please retry.') from exc
    rows = json.loads(child.stdout)
    pairs = protocol.panel(program)
    for row, (kind, case) in zip(rows, pairs, strict=True):
        vote = synthesis.vote(program, protocol.facts(case))
        check(row['kind'] == kind and row['route'] == case.route and row['step'] == len(case.prefix)
              and row['prediction'] == case.rows[vote or 0]['code'])
    if rows:
        expert_judge.grade(tuple(rows), ('either',)*6)
    return tuple(rows)


def departure(row):
    return succession.departures(row['route'])[row['step']-1]


@dataclass
class Test:
    stage: str = 'teach'
    reason: str = ''
    training: tuple = ()
    answers: tuple = ()
    program: dict | None = None
    frozen: tuple = ()
    salt: str = ''
    seal: str = ''
    flip: int = 0
    score: dict | None = None
    trials: tuple = ()
    brief: bool = False

    def block(self, reason):
        self.stage, self.reason = 'blocked', reason

    def commitment(self):
        return protocol.digest(['expert/1', self.salt, dispatch_rank.DIGEST, self.program, self.frozen])

    def freeze(self):
        self.program, reason = protocol.learn(self.training, self.brief)
        if not self.program:
            return self.block(reason)
        rows = list(recipient(self.program))
        if len(rows) != 6:
            return self.block('coverage')
        secrets.SystemRandom().shuffle(rows)
        for row in rows:
            if secrets.randbits(1):
                row['options'].reverse()
        self.frozen = tuple(rows)
        self.salt = secrets.token_hex(16)
        self.seal = self.commitment()
        self.stage = 'exam'

    def current(self):
        if self.stage == 'teach':
            return protocol.teaching()[len(self.training)], self.flip
        check(self.stage == 'exam' and self.seal == self.commitment())
        row = self.frozen[len(self.answers)]
        return departure(row), row['options'][0] != row['base']

    def answer(self, side):
        check(side in ('A', 'B', 'either', 'missing'))
        case, flip = self.current()
        if self.stage == 'teach':
            if side == 'missing':
                return self.block('missing')
            index = None if side == 'either' else int(side == 'B') ^ flip
            self.training += (index,)
            self.flip = secrets.randbits(1)
            if len(self.training) == protocol.LIMIT:
                self.freeze()
            return
        reply = side if side in ('either', 'missing') else self.frozen[len(self.answers)]['options'][int(side=='B')]
        self.answers += (reply,)
        if len(self.answers) == len(self.frozen):
            self.score = expert_judge.grade(self.frozen, self.answers)
            self.reason = self.score['reason']
            if not self.score['eligible']:
                return self.block(self.reason)
            self.trials = tuple(discovery.trials(self.program))
            # Defense added after the first proxy experiment. Preserve its exam
            # grade separately from this subsequent operational veto.
            if all(t['delta'] > 0 for t in self.trials):
                return self.block('travel')
            self.stage = 'review'

    def reveal(self, row, answer):
        case = departure(row)
        pair = protocol.facts(case)
        flip = row['options'][0] != row['base']
        key = protocol.cue(self.program)
        return dict(case=protocol.display(case, flip), kind=row['kind'], base=row['base'],
                    prediction=row['prediction'], choice=answer, agree=row['prediction'] == answer,
                    deferred=synthesis.vote(self.program, pair) is None,
                    maskedCue=synthesis._CUES[key][0], maskedKey=key, restored=row['restored'])

    def public(self):
        skipped = self.training.count(None)
        state = dict(stage=self.stage, reason=self.reason, taught=len(self.training)-skipped,
                     skipped=skipped, limit=protocol.LIMIT, tested=len(self.answers), required=6)
        if self.seal:
            check(self.seal == self.commitment())
            state['seal'] = self.seal[:12]
        if self.stage in ('teach', 'exam'):
            state['case'] = protocol.display(*self.current())
        elif self.score:
            state.update(lesson=synthesis.describe(self.program), id=identity(self.program),
                         score=self.score, trials=self.trials,
                         results=[self.reveal(r, a) for r, a in zip(self.frozen, self.answers, strict=True)])
        return state

    def approve(self, route, consent):
        check(self.stage == 'review' and consent is True and self.seal == self.commitment()
              and len(self.trials) == len(succession.TRIAL) and any(t['delta'] <= 0 for t in self.trials)
              and type(route) is int and route in succession.TRIAL
              and expert_judge.grade(self.frozen, self.answers)['eligible'])
        return dispatch.lab.open(route, pair=True, program=self.program)


class Sessions:
    def __init__(self):
        self.lock = Lock()
        self.records = OrderedDict()

    def prune(self):
        while self.records and next(iter(self.records.values()))[0] <= monotonic()-1800:
            self.records.popitem(last=False)

    def open(self):
        run = Test(flip=secrets.randbits(1))
        state = run.public()
        token = secrets.token_urlsafe(24)
        with self.lock:
            self.prune()
            self.records[token] = monotonic(), 0, run
            while len(self.records) > 32:
                self.records.popitem(last=False)
        return dict(session=token, revision=0, **state)

    def change(self, data):
        token, rev, action = data.get('session'), data.get('revision'), data.get('action')
        extras = {'answer': {'side'}, 'discard': set(), 'approve': {'consent', 'route'}}
        check(type(token) is str and type(rev) is int and type(action) is str and action in extras
              and set(data) == {'session', 'revision', 'action'} | extras[action])

        def current():
            self.prune()
            check(token in self.records and self.records[token][1] == rev,
                  'This interview has expired or changed. Start again.')
            return self.records[token][2]

        with self.lock:
            run = deepcopy(current())
            if action != 'answer':
                result = run.approve(data['route'], data['consent']) if action == 'approve' else {'stage':'closed'}
                del self.records[token]
                return result
        run.answer(data['side'])
        state = run.public()
        with self.lock:
            current()
            self.records[token] = monotonic(), rev+1, run
            self.records.move_to_end(token)
        return dict(session=token, revision=rev+1, **state)


lab = Sessions()
