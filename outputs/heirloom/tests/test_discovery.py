"""Real manifests only. Scripted answers exercise behavior, not human agreement."""
from unittest import TestCase
from unittest.mock import patch

from heirloom import discovery, dispatch, succession


class DiscoveryTests(TestCase):
    def setUp(self):
        self.lab = discovery.Sessions()
        self.shifts = dispatch.Sessions()
        override = patch.object(dispatch, 'lab', self.shifts)
        override.start()
        self.addCleanup(override.stop)

    def act(self, state, action='answer', **fields):
        return self.lab.change(dict(session=state['session'], revision=state['revision'],
                                    action=action, **fields))

    def teach(self, cue='twoHop', bad=False):
        s = self.lab.open('teach')
        seen = set()
        while s['stage'] in ('teach', 'exam'):
            c = s['case']
            self.assertTrue({'lesson','results','id','program','prediction','trials'}.isdisjoint(s))
            self.assertEqual(set(c), {'route','rows','options','station','visited','facts'})
            key = c['route'], c['visited']
            self.assertNotIn(key, seen)
            seen.add(key)
            exam = s['stage'] == 'exam'
            self.assertIn(c['route'], succession.EXAM if exam else succession.TEACH)
            a, b = [f[cue] for f in c['facts']]
            side = 'either' if a == b or None in (a,b) else 'AB'[(a > b) ^ (bad and exam and not s['tested'])]
            s = self.act(s, side=side)
        self.assertEqual((len(seen), s['tested']), (11, 3))
        return s

    def test_new_cue_survives_blind_questions_and_exact_depot_trial(self):
        with patch('heirloom.city.replay', side_effect=AssertionError('history leak')):
            state = self.teach()
            self.assertEqual(state['lesson'], 'Shorter drive plus onward trip')
            self.assertTrue(all(item['agree'] for item in state['results']))
            self.assertEqual([t['route'] for t in state['trials']], list(succession.TRIAL))
            trial = state['trials'][3]
            shift = self.act(state, 'approve', consent=True, route=trial['route'])
            rule = 'discovered/' + state['id']
            self.assertEqual(shift['lanes'][1]['rule'], rule)
            self.assertEqual(shift['cues'][rule], state['lesson'])
            self.assertEqual(shift['lanes'][0]['visited'], shift['lanes'][1]['visited'])
            self.assertEqual(len(shift['lanes'][0]['visited']), 1)
            with self.assertRaises(ValueError):
                self.act(state, 'approve', consent=True, route=trial['route'])
            final = self.shifts.change(dict(action='finish', session=shift['session'], revision=0))
            left, right = final['lanes']
            self.assertEqual([round(l['travel'], 1) for l in (left, right)], [trial['before'], trial['after']])
            self.assertEqual(sum(h['effect'] == rule for h in right['history']), trial['switches'])
            self.assertCountEqual(left['visited'], right['visited'])

    def test_disagreement_on_reverse_drive_blocks_transfer(self):
        s = self.teach('back', bad=True)
        self.assertEqual((s['stage'], s['reason']), ('blocked', 'disagreement'))
        self.assertNotIn('trials', s)
        self.assertEqual(sum(x['agree'] for x in s['results']), 2)
        with self.assertRaises(ValueError):
            self.act(s, 'approve', consent=True, route=1383)

    def test_archive_warning_and_live_revoke(self):
        s = self.lab.open()
        self.assertEqual((s['stage'],s['reason']), ('review','regression'))
        self.assertEqual([r['agree'] for r in s['results']], [True,False,False])
        self.assertIn('11.7 + 13 × 4.3 = 67.6', s['results'][1]['calculation'])
        self.assertIn('34.3 + 7 × 4.3 = 64.4', s['results'][1]['calculation'])
        self.assertNotIn('program', s)
        for args in [dict(route=1383, consent=1), dict(route=1, consent=True),
                     dict(route=1383, consent=True, program={})]:
            with self.assertRaises(ValueError):
                self.act(s, 'approve', **args)
        with patch('heirloom.city.replay', side_effect=AssertionError('history leak')):
            shift = self.act(s, 'approve', consent=True, route=1383)
            left, right = shift['lanes']
            self.assertNotEqual(left['target'], right['target'])
            self.assertEqual(right['effect'], 'discovered/' + s['id'])
            revoked = self.shifts.change(dict(session=shift['session'], revision=0, action='revoke'))
            self.assertEqual(*revoked['lanes'])

    def test_skips_missing_stale_extra_fields_and_expiry(self):
        with self.assertRaises(ValueError):
            self.lab.open('test')
        s = self.lab.open('teach')
        for fields in [dict(side='C'), dict(side='A', program={}), dict(side=True)]:
            with self.assertRaises(ValueError):
                self.act(s, **fields)
        missing = self.act(s, side='missing')
        self.assertEqual((missing['stage'],missing['reason']), ('blocked','missing'))
        with self.assertRaises(ValueError):
            self.act(s, side='A')
        self.assertEqual(self.act(missing, 'discard'), {'stage':'closed'})
        s = self.lab.open('teach')
        for _ in range(8):
            s = self.act(s, side='either')
        self.assertEqual((s['reason'],s['taught'],s['skipped']), ('insufficient',0,8))
        with patch.object(discovery, 'monotonic', return_value=float('inf')):
            with self.assertRaises(ValueError):
                self.act(s, 'discard')
        self.assertFalse(self.lab.records)

    def test_report_tampering_stops_archive(self):
        with patch.object(discovery, 'RECEIPT', '0'*64):
            with self.assertRaisesRegex(ValueError, 'receipt'):
                self.lab.open()

    def test_no_program_injection_through_direct_dispatch(self):
        world = self.shifts.open(1383, True)
        with self.assertRaises(ValueError):
            self.shifts.change(dict(session=world['session'], revision=0, action='teach',
                                    cue='discovered/07acb1b7d312c61f'))
        with self.assertRaises(ValueError):
            self.shifts.open(1383, True, program={'op': 'prefer', 'cue':'code','sign':1})
