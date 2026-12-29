"""One local interview. Only a reviewed preference may cross into live dispatch."""
from collections import OrderedDict
from copy import copy
from dataclasses import dataclass
import os
from secrets import randbelow, token_urlsafe
from threading import Lock
from time import monotonic

from . import dispatch, induction, interviewer, succession as study
from .dispatch import check


@dataclass
class Interview:
    keys: tuple = induction.hypotheses()
    asked: tuple = ()
    votes: tuple = ()
    exams: tuple = ()
    sides: tuple = ()
    frozen: str | None = None
    stage: str = 'teach'
    reason: str = ''
    current: int = 0
    flip: int = 0
    skipped: int = 0

    def block(self, reason):
        self.stage, self.reason = 'blocked', reason

    def select(self):
        if not self.keys:
            return self.block('conflict')
        if len(self.keys) == 1:
            self.frozen = induction.propose(self.keys)
            self.exams = study.challenges(self.frozen)
            if not self.exams:
                return self.block('coverage')
            # All three displays have an independent identity from planner rank.
            # Exclude the two constant patterns, so a fixed side always fails.
            pattern = randbelow(6) + 1
            self.sides = tuple((pattern >> i) & 1 for i in range(3))
            self.stage, self.flip = 'exam', self.sides[0]
            return
        if len(self.asked) >= 10:
            return self.block('unclear')
        available = [(i, c.rows) for i, c in enumerate(study.classroom()) if i not in self.asked]
        best = induction.select(self.keys, [pair for _, pair in available])
        if best is None:
            return self.block('unclear')
        self.current, self.flip = available[best][0], randbelow(2)

    def case(self):
        check(self.stage in ('teach', 'exam'))
        if self.stage == 'exam':
            return self.exams[len(self.votes)]
        return study.classroom()[self.current]

    def answer(self, side):
        check(side in ('A', 'B', 'either'))
        case = self.case()
        answer = None if side == 'either' else int(side == 'B') ^ self.flip
        if self.stage == 'teach':
            self.asked += (self.current,)
            if answer is None:
                self.skipped += 1
            else:
                self.keys = induction.narrow(self.keys, case.rows, answer)
            return self.select()
        self.votes += (answer,)
        if len(self.votes) < len(self.exams):
            self.flip = self.sides[len(self.votes)]
        elif not all(a == induction.vote(self.frozen, c.rows)
                     for c, a in zip(self.exams, self.votes, strict=True)):
            self.block('disagreement')
        else:
            self.stage = 'review'

    def public(self):
        out = dict(stage=self.stage, reason=self.reason, possible=len(self.keys),
                   total=len(induction.hypotheses()), taught=len(self.asked)-self.skipped,
                   skipped=self.skipped, tested=len(self.votes), required=len(study.EXAM))
        if self.stage in ('teach','exam'):
            out['case'] = self.case().present(self.flip)
            out['language'] = os.environ.get('HEIRLOOM_INTERVIEW') == '1'
        elif self.stage == 'review' or self.reason in ('coverage','disagreement'):
            out['lesson'] = induction.describe(self.frozen)
            out['results'] = []
            for case, answer, flip in zip(self.exams, self.votes, self.sides, strict=True):
                chosen = case.rows[answer]['code'] if answer is not None else None
                predicted = case.rows[induction.vote(self.frozen, case.rows)]['code']
                out['results'].append(dict(case=case.present(flip), choice=chosen, prediction=predicted,
                                           base=case.rows[0]['code'], agree=predicted == chosen))
            if self.stage == 'review':
                out['trials'] = study.inspected()[self.frozen]
        return out


class Sessions:
    """Bounded, versioned, deliberately transient. No free text in the record."""
    def __init__(self):
        self.lock = Lock()
        self.records = OrderedDict()

    def _prune(self):
        while self.records and next(iter(self.records.values()))[0] <= monotonic() - 1800:
            self.records.popitem(last=False)

    def open(self):
        interview = Interview()
        interview.select()
        token = token_urlsafe(24)
        with self.lock:
            self._prune()
            self.records[token] = (monotonic(), 0, interview)
            while len(self.records) > 32:
                self.records.popitem(last=False)
        return dict(session=token, revision=0, **interview.public())

    def change(self, data):
        fields = {'answer':{'side'}, 'ask':{'note','consent'}, 'missing':set(),
                  'approve':{'route','consent'}, 'discard':set()}
        action, token, rev = data.get('action'), data.get('session'), data.get('revision')
        check(isinstance(action,str) and action in fields and type(rev) is int
              and isinstance(token,str) and set(data) == {'action','session','revision'} | fields[action])

        def current():
            self._prune()
            check(token in self.records and self.records[token][1] == rev,
                  'This interview changed or expired. Start again.')
            return self.records[token][2]

        with self.lock:
            session = copy(current())
            if action == 'discard':
                del self.records[token]
                return dict(stage='closed')
            if action == 'approve':
                check(data['consent'] is True and session.stage == 'review'
                      and type(data['route']) is int and data['route'] in study.TRIAL)
                # A new depot session receives the rule id only. Approval is single-use.
                shift = dispatch.lab.open(data['route'], True, preference=session.frozen)
                del self.records[token]
                return shift
        # Matrix searches and optional CPU inference must not block other sessions.
        if action == 'ask':
            check(data['consent'] is True)
            case = session.case().present(session.flip)
            prompt = interviewer.ask(data['note'], [dict(code=x) for x in case['options']])
            with self.lock:
                current()
            return dict(revision=rev, **prompt)
        if action == 'missing':
            session.case()
            session.block('missing')
        else:
            session.answer(data['side'])
        result = session.public()
        with self.lock:
            current()
            self.records[token] = (monotonic(), rev+1, session)
            self.records.move_to_end(token)
        return dict(session=token, revision=rev+1, **result)


lab = Sessions()
