"""Software controls on live teaching manifests. No archived choices are used."""
from collections import Counter
import json
from unittest import TestCase

from heirloom import dispatch_rank, induction, succession, synthesis


def observe(row):
    f = row['features']
    obs = induction.facts(row)
    if obs['same'] is not None:
        obs['same'] = int(obs['same'])
    return dict(obs, back=round(f[3], 1), zoneLeft=int(f[10]) if f[10] else None,
                twoHop=round(obs['travel'] + obs['onward'], 1))


DRIVE = dict(op='prefer', cue='travel', sign=-1)
LOAD = dict(op='prefer', cue='packages', sign=1)
PRIORITY = dict(op='then', first=LOAD, fallback=DRIVE)
BALANCE = dict(op='sum', a=DRIVE, b=LOAD, weight=30)


def score(program, samples):
    """Independently reconstruct the fit order using public votes."""
    def penalty(p):
        if p['op'] == 'if':
            return 6 + penalty(p['within']) + penalty(p['above'])
        return {'prefer': 0, 'then': 2, 'sum': 5}[p['op']]

    votes = [synthesis.vote(program, pair) for pair, _ in samples]
    hits = sum(v == answer for v, (_, answer) in zip(votes, samples))
    misses = len(samples) - hits - votes.count(None)
    cost = 4 * misses + 3 * votes.count(None) + penalty(program)
    return cost, penalty(program), -hits


class SynthesisTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pairs = [tuple(map(observe, case.rows)) for case in succession.classroom()]

    def samples(self, key):
        result = []
        for pair in self.pairs:
            a, b = map(key, pair)
            if a != b:
                result.append((pair, int(b < a)))
        return result

    def test_empty_fit_offers_only_both_directions_of_each_public_fact(self):
        seeds = synthesis.fit([])
        self.assertCountEqual(seeds, [dict(op='prefer', cue=cue, sign=sign)
                                      for cue in self.pairs[0][0] for sign in (-1, 1)])
        self.assertEqual(len(set(map(synthesis.describe, seeds))), len(seeds))

    def test_recovers_each_simple_control_from_strict_comparisons(self):
        for cue in self.pairs[0][0]:
            with self.subTest(cue=cue):
                samples = []
                for pair in self.pairs:
                    a, b = (x[cue] for x in pair)
                    if a is not None and b is not None and a != b:
                        samples.append((pair, int(b < a)))
                self.assertTrue(samples)
                self.assertEqual(synthesis.fit(samples)[0], dict(DRIVE, cue=cue))

    def test_recovers_a_priority_control(self):
        ordered = self.samples(lambda x: (-x['packages'], x['travel']))
        self.assertEqual(synthesis.fit(ordered)[0], PRIORITY)

    def test_fits_an_observed_gap_instead_of_copying_a_fixed_threshold(self):
        samples = [(pair, induction.vote('load30', case.rows))
                   for pair, case in zip(self.pairs, succession.classroom())]
        p = synthesis.fit(samples)[0]
        # On this pool the last relevant disagreement within 30 seconds is at 28.6.
        self.assertEqual(p, dict(op='if', cue='travel', gap=28.6, within=PRIORITY, above=DRIVE))
        self.assertEqual(score(p, samples), (8, 8, -len(samples)))
        self.assertIn('28.6s', synthesis.describe(p))

    def test_weight_uses_an_interior_rate_and_abstains_at_an_exact_tie(self):
        samples = self.samples(lambda x: round(x['travel'] * 10) - 300 * x['packages'])
        learned = synthesis.fit(samples)[0]
        # The adjacent conflicting drive gaps per extra parcel are 28.4 and 32.3.
        self.assertEqual(learned, dict(BALANCE, weight=30.35))
        self.assertEqual(score(learned, samples), (5, 5, -len(samples)))
        self.assertIn('1 parcel carries the same weight as 30.35s of drive time',
                      synthesis.describe(learned))
        pair = self.pairs[1]
        for weight, expected in [(34.599999, 0), (34.6, None), (34.600001, 1)]:
            self.assertEqual(synthesis.vote(dict(BALANCE, weight=weight), pair), expected)

    def test_exact_guard_boundary_on_alternate_teaching_prefix(self):
        world = dispatch_rank.manifest(1)
        rows = dispatch_rank.rank(world, [world['depot'], 'CF'])[:2]
        pair = tuple(map(observe, rows))
        self.assertEqual([x['travel'] for x in pair], [14.9, 44.9])
        service = dict(op='prefer', cue='service', sign=-1)
        p = dict(op='if', cue='travel', gap=30, within=service, above=DRIVE)
        self.assertEqual(synthesis.vote(p, pair), 1)
        self.assertEqual(synthesis.vote(dict(p, gap=29.99), pair), 0)

    def test_unknown_zone_abstains_but_a_known_tie_uses_the_fallback(self):
        zone = dict(op='prefer', cue='same', sign=1)
        prefer_zone = dict(PRIORITY, first=zone)
        depot, known = self.pairs[0], self.pairs[3]
        self.assertIsNone(synthesis.vote(prefer_zone, depot))
        self.assertIsNone(synthesis.vote(dict(BALANCE, b=zone), depot))
        guard = dict(op='if', cue='same', gap=0, within=LOAD, above=DRIVE)
        self.assertIsNone(synthesis.vote(guard, depot))
        self.assertIsNone(synthesis.vote(zone, known))
        self.assertEqual(synthesis.vote(prefer_zone, known), 0)
        self.assertEqual(synthesis.vote(guard, known), 1)

    def test_ranking_is_stable_and_agrees_with_replayed_program_costs(self):
        samples = self.samples(lambda x: x['travel'] - 30 * x['packages'])
        ranked = synthesis.fit(samples)
        self.assertEqual(len(ranked), 48)
        self.assertEqual(ranked, synthesis.fit((pair[::-1], 1 - answer)
                                               for pair, answer in reversed(samples)))
        keys = [score(p, samples) for p in ranked]
        self.assertEqual(keys, sorted(keys))
        groups = Counter()
        for p in json.loads(json.dumps(ranked)):
            synthesis.validate(p)
            self.assertTrue(synthesis.describe(p))
            if p['op'] == 'sum':
                groups['sum', p['a']['cue'], p['b']['cue']] += 1
            elif p['op'] == 'then':
                groups['then', p['first']['cue']] += 1
            else:
                groups[p['op'], p['cue']] += 1
            for pair, _ in samples:
                vote = synthesis.vote(p, pair)
                self.assertEqual(synthesis.vote(p, pair[::-1]), None if vote is None else 1 - vote)
        self.assertLessEqual(max(groups.values()), 2)

    def test_rejects_invalid_choices_and_nonportable_programs(self):
        pair = self.pairs[0]
        for invalid in (True, None, 0.0, -1, 2, '1'):
            with self.assertRaises(ValueError):
                synthesis.fit([(pair, invalid)])
        with self.assertRaises(ValueError):
            synthesis.vote(DRIVE, pair[:1])
        guard = dict(op='if', cue='travel', gap=10, within=LOAD, above=DRIVE)
        for p in [dict(DRIVE, cue='code'), dict(DRIVE, cue='score'), dict(LOAD, sign=True),
                  dict(DRIVE, route=1), dict(PRIORITY, first=DRIVE), dict(PRIORITY, first=guard),
                  dict(guard, within=guard), dict(guard, above=LOAD), dict(guard, gap=1.001),
                  dict(guard, gap=float('nan')), dict(BALANCE, weight=0),
                  dict(BALANCE, weight=float('inf')), dict(BALANCE, weight=0.0000001)]:
            with self.subTest(program=p), self.assertRaises(ValueError):
                synthesis.validate(p)
