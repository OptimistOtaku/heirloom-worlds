"""Intervention tests using actual, unlabelled Amazon manifests."""
from concurrent.futures import ThreadPoolExecutor
from unittest import TestCase
from unittest.mock import patch

from heirloom import dispatch
from heirloom.dispatch_rank import catalog, manifest, rank, travel
from tools.audit_dispatch import judge, run
from operator import eq


class LiveTests(TestCase):
    def setUp(self):
        self.lab = dispatch.Sessions()
        self.shift = self.lab.open(1415)

    def act(self, action, **data):
        req = {k:self.shift[k] for k in ('session','revision')}
        result = self.lab.change(dict(**req, action=action, **data))
        if action != 'try':
            self.shift.update(result)
        return result

    def test_no_answer_key(self):
        with patch('heirloom.city.replay', side_effect=AssertionError), \
             patch('heirloom.parallel.experiment', side_effect=AssertionError):
            for item in catalog():
                state = self.lab.open(item['route'], True)
                self.assertEqual(len(state['rows']), item['count'])
                self.assertTrue(all(len(r)==4 for r in state['rows']))
                self.assertEqual(state['lanes'][0]['visited'], [state['rows'][0][0]])
                self.assertNotIn('actual',state)

    def test_hold_replans_then_releases(self):
        a = self.shift['lanes'][0]
        self.assertEqual(a['target'],'AH')
        b = self.act('hold',code=a['target'])['lanes'][0]
        self.assertNotIn('AH', [o['code'] for o in b['choices']])
        self.assertEqual(a['visited'], b['visited'])
        self.assertEqual(a,self.act('release')['lanes'][0])
        self.act('hold',code=a['target'])
        c = self.act('step')['lanes'][0]
        self.assertIsNone(c['held'])
        self.assertEqual(c['current'], b['target'])
        self.assertEqual(c['history'][0]['held'],'AH')
        self.assertEqual(c['target'], rank(manifest(1415),c['visited'])[0]['code'])

    def test_parallel_divergence_and_revocation(self):
        left,right = self.act('fork')['lanes']
        self.assertEqual([left['target'],right['target']],['AH','KM'])
        self.assertEqual(*self.act('revoke')['lanes'])
        self.act('inherit')
        left,right = self.act('step')['lanes']
        self.assertNotEqual(left['visited'],right['visited'])
        original = self.act('revoke')['lanes']
        self.assertEqual([left['visited'],right['visited']], [x['visited'] for x in original])
        for lane in original:
            self.assertEqual(lane['target'],rank(manifest(1415),lane['visited'])[0]['code'])
        self.assertEqual(self.act('solo')['lanes'],[original[1]])

    def test_expert_rule_forecast_matches_autonomous_execution(self):
        self.shift = self.lab.open(1383)
        test = self.act('try',cue='travel')
        self.assertEqual(self.shift['revision'],0)
        self.assertGreater(test['after']['changes'], 0)
        lanes = self.act('teach',cue='travel')['lanes']
        self.assertNotEqual(lanes[0]['target'],lanes[1]['target'])
        self.act('solo')
        self.assertEqual(self.act('fork')['lanes'],lanes)
        while lanes[0]['target']:
            lanes = self.act('step')['lanes']
        for lane,key in zip(lanes,['before','after']):
            self.assertEqual(lane['visited'][1:],test[key]['path'])
            self.assertEqual(round(lane['travel'],1),test[key]['travel'])
        with self.assertRaises(ValueError):
            self.act('step')

    def test_all_routes_finish_and_conserve_work(self):
        for item in catalog():
            self.shift = self.lab.open(item['route'],True)
            world = manifest(item['route'])
            for lane in self.act('finish')['lanes']:
                steps = lane['visited']
                self.assertEqual(len(steps), item['count'])
                self.assertEqual(set(steps), set(world['stops']))
                self.assertIsNone(lane['target'])
                self.assertEqual(lane['parcels'],self.shift['packages'])
                self.assertAlmostEqual(lane['travel'], sum(travel(world,a,b) for a,b in zip(steps,steps[1:])))
                self.assertAlmostEqual(lane['service'], sum(s['service'] for s in world['stops'].values()))

    def test_human_choice_and_invalid_requests(self):
        for data in [dict(action='step',target='AH'),dict(action='send',code='UD'),
                     dict(action='teach',cue='zone'),dict(action='hold',code='ZZ'),
                     dict(action='inherit',label='AH'),dict(action='release')]:
            with self.assertRaises(ValueError):
                self.act(**data)
        after = self.act('send',code='YK')['lanes'][0]
        self.assertEqual(after['current'],'YK')
        self.assertEqual(after['history'][0]['effect'],'operator')
        self.assertEqual(after['target'],rank(manifest(1415),['UD','YK'])[0]['code'])

    def test_concurrent_step_is_exactly_once(self):
        request = dict(session=self.shift['session'],revision=0,action='step')
        def attempt(_):
            try:
                return self.lab.change(request)['revision']
            except ValueError:
                return 0
        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sorted(pool.map(attempt,range(2))),[0,1])
        with self.assertRaises(ValueError):
            self.lab.change(request)

    def test_study_recomputed_from_depots(self):
        rows = run(eq)
        self.assertEqual(rows,dispatch.study()['routes'])
        self.assertEqual(sum(r['shorter']>r['base'] for r in rows),4)
        self.assertEqual(sum(r['dream']<r['base'] for r in rows),12)

    def test_audit_rejects_duplicate_and_wrong_clock(self):
        world = manifest(1383)
        forecast = dispatch.project(world, dispatch.initial(world), 'travel')
        self.assertEqual(judge(world,forecast,eq),2525.3)
        for key in ('travel','service'):
            with self.assertRaises(ValueError):
                judge(world,{**forecast,key:forecast[key]+1},eq)
        forecast['path'][0] = forecast['path'][1]
        with self.assertRaises(ValueError):
            judge(world,forecast,eq)
