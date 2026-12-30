"""Software controls only. Exercise real Amazon observations, never proxy labels."""
from unittest import TestCase
from unittest.mock import patch

from heirloom import expert, expert_protocol as protocol, succession
from tools.contrast_expert import ratio_vote


class ExpertTests(TestCase):
    def setUp(self):
        self.lab = expert.Sessions()
        self.state = self.lab.open()

    def send(self, action, **extra):
        request = {k:self.state[k] for k in ('session','revision')}
        self.state = self.lab.change(dict(request, action=action, **extra))

    def select(self, opposite=False):
        x, y = [r['travel'] for r in self.state['case']['facts']]
        return 'either' if x == y else 'AB'[(x > y) ^ opposite]

    def teach(self):
        for _ in range(8):
            self.send('answer', side=self.select())
        self.assertEqual(self.state['stage'],'exam')

    def test_frozen_prediction_concealed_and_explicit_single_launch(self):
        self.teach()
        seal = self.state['seal']
        for _ in range(6):
            self.assertEqual(seal, self.state['seal'])
            self.assertFalse({'id','program','lesson','score','trials','results','kind'} & self.state.keys())
            self.send('answer', side=self.select())
        self.assertEqual(self.state['stage'], 'review')
        self.assertEqual(self.state['score']['learned'],6)
        self.assertEqual(self.state['score']['restored'],6)
        self.assertEqual(self.state['score']['refused'],6)
        self.assertEqual({c['case']['route'] for c in self.state['results']},set(succession.EXAM))
        for route, consent in ((1383,False),(1383,1),(succession.EXAM[0],True)):
            with self.assertRaises(ValueError):
                self.send('approve',route=route,consent=consent)
        prior = self.state
        self.send('approve',route=1383,consent=True)
        self.assertEqual(self.state['lanes'][1]['rule'],'discovered/'+prior['id'])
        self.assertEqual(len(self.state['lanes'][1]['visited']),1)
        self.state = prior
        with self.assertRaises(ValueError):
            self.send('approve',route=1383,consent=True)

    def test_session_and_missing_fact(self):
        old = self.state.copy()
        self.send('answer',side='missing')
        self.assertEqual(self.state['reason'],'missing')
        with self.assertRaises(ValueError):
            self.lab.change(dict(session=old['session'],revision=0,action='answer',side='A'))
        with self.assertRaises(ValueError):
            self.send('approve',route=1383,consent=True)
        self.send('discard')
        self.assertFalse(self.lab.records)
        self.state = self.lab.open()
        self.teach()
        for i in range(6):
            self.send('answer',side=self.select() if i else 'missing')
        self.assertEqual(self.state['reason'],'missing')
        self.assertEqual(self.state['stage'],'blocked')

    def test_tampering_and_early_approval(self):
        self.teach()
        with self.assertRaises(ValueError):
            self.send('answer',side='A',prediction='A')
        with self.assertRaises(ValueError):
            self.send('approve',route=1383,consent=True)
        run = self.lab.records[self.state['session']][2]
        run.frozen[1]['options'].reverse()
        with self.assertRaises(ValueError):
            self.send('answer',side='A')

    def test_bad_transfer_is_refused(self):
        self.teach()
        for _ in range(6):
            self.send('answer',side=self.select(opposite=True))
        self.assertEqual(self.state['reason'],'harm')
        self.assertNotIn('approve',self.state)
        with self.assertRaises(ValueError):
            self.send('approve',route=1383,consent=True)

    def test_all_forecasts_longer_blocks_even_on_perfect_imitation(self):
        # An intentionally bad decision policy using the two longer drives.
        for _ in range(14):
            a,b=[r['twoHop'] for r in self.state['case']['facts']]
            self.send('answer',side='either' if a==b else 'AB'[a<b])
        self.assertEqual(self.state['reason'],'travel')
        self.assertTrue(self.state['score']['eligible'])
        self.assertTrue(all(row['delta'] > 0 for row in self.state['trials']))
        with self.assertRaises(ValueError):
            self.send('approve',route=1383,consent=True)

    def test_split_and_missing_terms(self):
        self.assertEqual(len(protocol.teaching()),8)
        self.assertEqual({c.route for c in protocol.teaching()},set(succession.TEACH))
        self.assertEqual({c.route for c in protocol.audit()},set(succession.EXAM))
        for case in protocol.teaching():
            pair = protocol.facts(case,True)
            x,y = [(r['twoHop']+r['service'])/r['packages'] for r in pair]
            self.assertEqual(ratio_vote(pair),int(x>y) if x!=y else None)
            for key in ('travel','onward','packages','service'):
                self.assertIsNone(ratio_vote([{**pair[0],key:None},pair[1]]))

    def test_expiry_and_discard(self):
        with patch.object(expert,'monotonic',return_value=float('inf')):
            with self.assertRaises(ValueError):
                self.send('answer',side='either')
        self.assertFalse(self.lab.records)
