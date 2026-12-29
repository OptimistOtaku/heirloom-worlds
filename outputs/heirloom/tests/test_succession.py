"""Exercise the interview as software, without recording invented operator evidence."""
from concurrent.futures import ThreadPoolExecutor
import json
from operator import eq
from unittest import TestCase
from unittest.mock import patch

from heirloom import dispatch, induction, interview, succession as study
from heirloom.dispatch_rank import manifest, rank
from tools.audit_succession import verify


class SuccessionTests(TestCase):
    def setUp(self):
        self.lab = interview.Sessions()
        self.state = self.lab.open()

    def action(self, action, **data):
        req = {k:self.state[k] for k in ('session','revision')}
        ret = self.lab.change(dict(**req, action=action, **data))
        if action != 'ask':
            self.state = ret
        return ret

    def respond(self, key, opposite=False):
        c = self.state['case']
        rows = rank(manifest(c['route']), c['visited'])[:2]
        choice = induction.vote(key, rows)
        side = 'either' if choice is None else 'AB'[c['options'].index(rows[choice ^ opposite]['code'])]
        self.action('answer', side=side)

    def teach(self, key='travel'):
        while self.state['stage'] == 'teach':
            self.respond(key)

    def review(self, key='travel'):
        self.teach(key)
        while self.state['stage'] == 'exam':
            self.respond(key)

    def test_partition_and_challenge_order(self):
        groups = [study.TEACH, study.EXAM, study.TRIAL]
        stations = [{manifest(r)['station'] for r in group} for group in groups]
        self.assertEqual(sum(map(len,stations)), len(set.union(*stations)))
        self.assertEqual(len(study.classroom()), 70)
        self.assertEqual(set().union(*groups), {r['route'] for r in study.model.catalog()})
        for key in induction.hypotheses():
            for challenge in study.challenges(key):
                first, other = challenge.rows
                gap = max(c.rows[0]['score'] - c.rows[1]['score'] for c in study.departures(challenge.route)
                          if induction.vote(key, c.rows) == 1)
                self.assertEqual(first['score'] - other['score'], gap)

    def test_display_is_blind_until_last_vote(self):
        self.teach()
        for i in range(3):
            self.assertEqual(self.state['stage'], 'exam')
            self.assertEqual(self.state['tested'], i)
            for field in ('lesson','score','draft','trials','agree','prediction','actual','base','switch'):
                self.assertNotIn('"'+field+'"', json.dumps(self.state))
            self.assertEqual(self.state['case']['route'], study.EXAM[i])
            with self.assertRaises(ValueError):
                self.action('approve', route=1383, consent=True)
            self.respond('travel', opposite=i == 0)
        self.assertEqual(self.state['reason'], 'disagreement')
        self.assertEqual([x['agree'] for x in self.state['results']], [False, True, True])
        with self.assertRaises(ValueError):
            self.action('answer', side='B')
        with self.assertRaises(ValueError):
            self.action('approve', route=1383, consent=True)

    def test_no_fixed_side_or_skip_shortcut(self):
        for side in ('A', 'B', 'either'):
            self.state = self.lab.open()
            while self.state['stage'] in ('teach','exam'):
                self.action('answer', side=side)
            self.assertEqual(self.state['stage'], 'blocked')
        self.assertEqual(self.state['reason'], 'unclear')
        self.assertEqual(self.state['possible'], self.state['total'])

    def test_all_rules_recover_or_refuse_insufficient_coverage(self):
        for key in induction.hypotheses():
            self.state = self.lab.open()
            self.review(key)
            self.assertEqual(self.state['lesson'], induction.describe(key))
            self.assertEqual(self.state['stage'], 'blocked' if key == 'zone' else 'review')
            if key == 'zone':
                self.assertEqual(self.state['reason'], 'coverage')
            else:
                self.assertEqual(len(self.state['trials']), 6)
                self.assertEqual(self.state['tested'], 3)
                self.assertTrue(all(r['agree'] for r in self.state['results']))

    def test_missing_evidence_and_private_questions(self):
        token = self.state['session']
        with patch('heirloom.interviewer._select') as select:
            with self.assertRaises(ValueError):
                self.action('ask', note='Question', consent=False)
            select.assert_not_called()
            with patch.dict('os.environ', HEIRLOOM_INTERVIEW='0'):
                response = self.action('ask', note='private text', consent=True)
            self.assertEqual(response['source'], 'fallback')
            self.assertEqual(response['revision'], 0)
            self.assertNotIn('private text', repr(self.lab.records))
            self.assertNotIn('private text', str(response))
            self.action('missing')
            self.assertEqual(self.state['reason'], 'missing')
            with self.assertRaises(ValueError):
                self.action('approve', route=1383, consent=True)
            self.action('discard')
            self.assertNotIn(token, self.lab.records)

    def test_fresh_recipient_is_restricted_and_reversible(self):
        self.review('load60')
        for args in [dict(route=1,consent=True), dict(route=1383,consent=1),
                     dict(route=1383,consent=True,key='load')]:
            with self.assertRaises(ValueError):
                self.action('approve', **args)
        token = self.state['session']
        req = dict(session=token, revision=self.state['revision'], action='approve', route=1383, consent=True)
        run = self.lab.change(req)
        with self.assertRaises(ValueError):
            self.lab.change(req)
        self.assertNotEqual(run['session'],token)
        self.assertNotIn(token, self.lab.records)
        self.assertFalse({'lesson','votes','results','case','side','trials','prefix'} & set(run))
        self.assertEqual([l['rule'] for l in run['lanes']], [None,'trial/load60'])
        for lane in run['lanes']:
            self.assertFalse(lane['skills'])
            self.assertEqual(lane['visited'], [manifest(1383)['depot']])
        revoked = dispatch.lab.change(dict(session=run['session'],revision=0,action='revoke'))
        self.assertEqual(*revoked['lanes'])
        with self.assertRaises(ValueError):
            dispatch.lab.change(dict(session=run['session'],revision=1,action='teach',cue='trial/load60'))

    def test_concurrent_vote_expiry_and_bad_fields(self):
        request = dict(action='answer', session=self.state['session'],revision=0,side='A')
        for invalid in [dict(side=None),dict(revision=False),dict(key='travel'),dict(side=1)]:
            with self.assertRaises(ValueError):
                self.lab.change({**request,**invalid})
        def attempt(_):
            try:
                return self.lab.change(request)['revision']
            except ValueError:
                return 0
        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sorted(pool.map(attempt,range(2))), [0,1])
        with patch('heirloom.interview.monotonic',return_value=float('inf')):
            with self.assertRaises(ValueError):
                self.lab.change({**request,'revision':1})
        self.assertFalse(self.lab.records)

    def test_audit_rejects_a_path_change_and_wrong_switch_count(self):
        w = manifest(1383)
        forecast = dispatch.project(w,dispatch.initial(w),'trial/load60')
        self.assertEqual(verify(w,'load60',forecast,eq),study.inspected()['load60'][3]['after'])
        for wrong in [dict(changes=forecast['changes']+1),dict(path=forecast['path'][::-1])]:
            with self.assertRaises(ValueError):
                verify(w,'load60',{**forecast,**wrong},eq)
