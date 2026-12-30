"""Regression checks for the recorded replay and separate depot simulations."""
from unittest import TestCase
from unittest.mock import patch

from heirloom import city, dispatch, dispatch_rank, induction, succession
from heirloom.world import load
from tools import score_discovery as scorer


class DiscoveryScoreTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = load('discovery.json')

    def test_preserves_the_frozen_program_and_negative_results(self):
        skill = scorer.frozen_skill()
        self.assertEqual(self.report['program'], skill['program'])
        self.assertEqual(self.report['id'], skill['id'])
        screen = self.report['screen']
        self.assertEqual([r['route'] for r in screen], list(succession.EXAM))
        self.assertEqual([(r['all'], r['base'], r['learned']) for r in screen],
                         [(52, 35, 33), (60, 43, 41), (63, 51, 49)])
        evidence = self.report['evidence']
        self.assertEqual(evidence['fit'], skill['pairs'])
        self.assertEqual([r['route'] for r in evidence['routes']], list(succession.TRIAL))
        for key in (*scorer.COUNTS, 'restored'):
            self.assertEqual(evidence[key], sum(r[key] for r in evidence['routes']))
        self.assertEqual((evidence['all'], evidence['base'], evidence['learned']), (452, 331, 316))
        controls = evidence['controls']
        self.assertEqual(set(controls), set(induction.hypotheses()))
        self.assertEqual(max(c['matches'] for c in controls.values()), evidence['best12'])
        self.assertEqual(evidence['best12'], 330)
        self.assertTrue(all(c['differences'] > 0 for c in controls.values()))

    def test_switches_include_both_wrong_and_revocation_restores_every_route(self):
        for row in self.report['evidence']['routes']:
            self.assertEqual(row['base'], row['restored'])
            self.assertEqual(row['base'] + row['gains'] - row['losses'], row['learned'])
            self.assertEqual(row['changed'], row['gains'] + row['losses'] + row['bothMiss'])
            self.assertLessEqual(row['bothMiss'], row['all'] - row['eligible'])
            self.assertEqual(row['all'], len(dispatch_rank.manifest(row['route'])['stops']) - 2)
        self.assertEqual(self.report['evidence']['bothMiss'], 21)

    def test_first_examples_replay_on_the_recorded_prefix(self):
        # Independent arithmetic in tenths for the frozen 4.3s/neighbor tradeoff.
        def cost(row):
            f = row['features']
            return round(10 * f[0]) + 43 * int(f[14])

        world = dispatch_rank.manifest(262)
        codes = [row[0] for row in city.replay(261)['rows']]
        examples = {}
        for step in range(1, len(codes) - 1):
            a, b = dispatch_rank.rank(world, codes[:step])[:2]
            if cost(b) < cost(a):
                actual = codes[step]
                kind = 'gains' if b['code'] == actual else 'losses' if a['code'] == actual else 'bothMiss'
                examples.setdefault(kind, dict(route=262, step=step, choice=actual))
        self.assertEqual(self.report['examples'], [examples[k] for k in ('gains', 'losses', 'bothMiss')])

    def test_depot_simulations_and_historical_switches_are_separate(self):
        trials = self.report['trials']
        self.assertEqual([r['route'] for r in trials], list(succession.TRIAL))
        for row in trials:
            self.assertEqual(row['delta'], round(row['after'] - row['before'], 1))
        self.assertEqual([r['route'] for r in trials if r['delta'] > 0], [262])
        self.assertEqual(sum(r['switches'] for r in trials), 81)
        self.assertEqual(self.report['evidence']['changed'], 64)

    def test_wrong_rollback_is_rejected_even_if_an_aggregate_could_match(self):
        options = dispatch.options

        def faulty(world, lane, held):
            rows, effect = options(world, lane, held)
            if lane['rule'] is None:
                rows[0], rows[1] = rows[1], rows[0]
            return rows, effect

        with patch.object(dispatch, 'options', faulty), self.assertRaisesRegex(ValueError, 'Recipient'):
            scorer.score(262, self.report['program'], controls={})
