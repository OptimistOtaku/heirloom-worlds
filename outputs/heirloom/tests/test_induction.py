"""Teaching-pool checks using only the live ranker and Amazon manifests."""
from itertools import combinations
from unittest import TestCase

from heirloom.dispatch_rank import manifest, rank
from heirloom.induction import describe, facts, hypotheses, narrow, propose, select, vote


class InductionTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pool = {}
        for route in (1, 1176, 653, 661, 1130, 792, 881):
            world = manifest(route)
            visited = [world['depot']]
            for step in range(1, 11):
                pair = rank(world, visited)[:2]
                cls.pool[route, step] = pair
                visited.append(pair[0]['code'])

    def test_feasible_conflicts_for_every_rule_pair(self):
        keys = hypotheses()
        self.assertEqual(len(keys), 12)
        self.assertEqual(len(set(map(describe, keys))), len(keys))
        for a, b in combinations(keys, 2):
            self.assertTrue(any({vote(a, p), vote(b, p)} == {0, 1}
                                for p in self.pool.values()), (a, b))

    def test_conditional_priority_changes_with_the_drive_gap(self):
        # At each departure the second stop has more parcels and a longer drive.
        for position, expected in [((881, 1), (1, 1)), ((1130, 1), (0, 1)),
                                   ((1, 3), (0, 0))]:
            pair = self.pool[position]
            self.assertEqual((vote('travel', pair), vote('load', pair)), (0, 1))
            self.assertEqual((vote('load30', pair), vote('load60', pair)), expected)

    def test_inclusive_boundaries_on_alternate_departures(self):
        # These valid prefixes exercise exact 30.0s and 60.0s gaps with float32 inputs.
        for route, stop, key, gap, choice in [(1, 'CF', 'service30', 30, 1),
                                              (661, 'VF', 'zone60', 60, 0)]:
            world = manifest(route)
            pair = rank(world, [world['depot'], stop])[:2]
            a, b = (facts(row)['travel'] for row in pair)
            self.assertAlmostEqual(abs(a - b), gap)
            self.assertEqual(vote('travel', pair), 1 - choice)
            self.assertEqual(vote(key, pair), choice)

    def test_only_displayed_facts_matter(self):
        for pair in self.pool.values():
            plain = [dict(features=row['features']) for row in pair]
            for key in hypotheses():
                answer = vote(key, pair)
                self.assertEqual(vote(key, plain), answer)
                self.assertEqual(vote(key, plain[::-1]), None if answer is None else 1 - answer)
        pair = self.pool[653, 3]
        self.assertNotEqual(pair[0]['features'][6], pair[1]['features'][6])
        self.assertEqual([facts(row)['heading'] for row in pair], [.25, .25])
        self.assertIsNone(vote('heading', pair))

    def test_unknown_zone_and_known_ties_differ(self):
        depot = self.pool[1, 1]
        self.assertIsNone(facts(depot[0])['same'])
        self.assertIsNone(vote('zone60', depot))
        pair = self.pool[1, 4]
        self.assertEqual([facts(row)['same'] for row in pair], [True, True])
        self.assertIsNone(vote('zone', pair))
        self.assertEqual(vote('zone60', pair), 0)
        self.assertIsNone(select(('travel', 'zone'), [depot, pair]))
        self.assertEqual(narrow(('zone', 'zone60'), pair, 0), ('zone60',))

    def test_pool_selection_adapts_to_both_answers(self):
        pairs = list(self.pool.values())
        keys = hypotheses()
        first = select(keys, pairs)
        self.assertEqual(pairs[first], self.pool[653, 4])
        branches = [narrow(keys, pairs[first], answer) for answer in (0, 1)]
        self.assertEqual([len(b) for b in branches], [6, 6])
        self.assertNotEqual(*(select(b, pairs) for b in branches))
        self.assertEqual(first, select(reversed(keys), [p[::-1] for p in pairs]))
        self.assertEqual(0, select(keys, [pairs[first], pairs[first]]))

    def test_identify_each_in_class_simulated_teacher(self):
        # A software check of exact consistency, not evidence about a human.
        for teacher in hypotheses():
            keys, pairs = hypotheses(), list(self.pool.values())
            while (i := select(keys, pairs)) is not None:
                pair = pairs.pop(i)
                answer = vote(teacher, pair)
                if answer is None:
                    continue
                before = keys
                keys = narrow(keys, pair, answer)
                self.assertLess(len(keys), len(before))
                self.assertIn(teacher, keys)
            self.assertEqual(keys, (teacher,))
            self.assertEqual(propose(keys), teacher)

    def test_ambiguous_draft_and_contradictory_answers(self):
        pair = self.pool[881, 1]
        self.assertIsNone(propose(hypotheses()))
        keys = narrow(hypotheses(), pair, 1)
        self.assertTrue({'load', 'load30', 'load60'} <= set(keys))
        self.assertEqual(propose(reversed(keys)), 'load')
        self.assertIsNone(select(keys, [pair]))
        conflict = narrow(keys, pair, 0)
        self.assertEqual(conflict, ())
        self.assertIsNone(propose(conflict))
        self.assertIsNone(select(conflict, list(self.pool.values())))
        self.assertIsNone(vote('travel', pair[:1]))
        for invalid in (True, None, 0.0, -1, 2, '1'):
            with self.assertRaises(ValueError):
                narrow(keys, pair, invalid)
