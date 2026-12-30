"""Real teaching cases plus a post-freeze replay of the recorded study. See DATA.md."""
from copy import deepcopy
from hashlib import sha256
from operator import eq, ne
from unittest import TestCase
from unittest.mock import patch

from heirloom import discovery_data, dispatch, dispatch_rank, induction, succession, synthesis
from heirloom.world import DATA, load
from tools import audit_discovery as audit


class DiscoveryAuditTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.world = dispatch_rank.manifest(653)
        cls.cases = list(audit.departures(cls.world))
        cls.rules = audit.references()
        cls.program = load('discovery_skill.json')['program']

    def test_membership_cannot_drift_even_with_same_stations_and_sizes(self):
        self.assertEqual(audit.partitions()['teach'], succession.TEACH)
        with patch.object(succession, 'TEACH', succession.TEACH[::-1]):
            with self.assertRaisesRegex(ValueError, 'partition membership'):
                audit.partitions()

    def test_all_teaching_prefixes_and_old_controls(self):
        frozen = audit.check_freeze(self.program)
        total = eligible = missing_zone = 0
        for route in succession.TEACH:
            world = dispatch_rank.manifest(route)
            for prefix, rows, actual in audit.departures(world):
                total += 1
                eligible += actual in [row['code'] for row in rows]
                missing_zone += any(audit.facts(row)['same'] is None for row in rows)
                choices = dict(audit.reference_choices(self.rules, rows))
                self.assertEqual(len(choices), 12)
                a, b = (round(r['features'][0] * 10) + 43 * int(r['features'][14]) for r in rows)
                self.assertEqual(audit.choice(self.program, rows), int(b < a))
                self.assertNotIn(actual, prefix)
        self.assertEqual((total, eligible, missing_zone), (591, 514, 21))
        self.assertEqual((eligible, total - eligible), (frozen['pairs'], frozen['skipped']))

    def test_unrelated_valid_program_fails_before_replay(self):
        with patch.object(discovery_data, 'recorded') as read:
            with self.assertRaisesRegex(ValueError, 'Frozen skill'):
                audit.audit(dict(program=self.rules['travel']), eq)
            read.assert_not_called()

    def test_inverted_metric_fails_on_first_teaching_comparison(self):
        with patch.object(audit, 'partitions', return_value=dict(teach=(653,))):
            with self.assertRaisesRegex(ValueError, 'Equals disagrees'):
                audit.audit(dict(program=self.program), ne)

    def test_dropped_or_reordered_departures_are_rejected(self):
        exported = list(discovery_data.recorded((self.world['route'],)))
        for damaged in (exported[:-1], exported[::-1], exported + exported[:1]):
            with patch.object(discovery_data, 'recorded', return_value=damaged):
                with self.assertRaises(ValueError):
                    list(audit.departures(self.world))

    def test_inclusive_gap_tie_missing_and_weighted_arithmetic(self):
        drive, load = self.rules['travel'], self.rules['load']
        priority = dict(op='then', first=load, fallback=drive)
        trade = dict(op='sum', a=drive, b=load, weight=2.345679)
        pairs = [[audit.facts(r) for r in rows] for _, rows, _ in self.cases]
        tie = next(p for p in pairs if audit.interpret(load, p) is None
                   and audit.interpret(drive, p) is not None)
        self.assertEqual(audit.interpret(priority, tie), audit.interpret(drive, tie))
        unknown = next(p for p in pairs if any(row['same'] is None for row in p))
        self.assertIsNone(audit.interpret(self.rules['zone60']['within'], unknown))
        for pair in pairs:
            gap = round(abs(pair[0]['travel'] - pair[1]['travel']), 1)
            split = dict(op='if', cue='travel', gap=gap, within=priority, above=drive)
            self.assertEqual(audit.interpret(split, pair), audit.interpret(priority, pair))
            for rule in (priority, split, trade):
                for ordered in (pair, pair[::-1]):
                    self.assertEqual(audit.interpret(rule, ordered), synthesis.vote(rule, ordered))

    def test_extra_information_or_vote_drift_is_rejected(self):
        _, rows, _ = self.cases[0]
        observed = [dict(audit.facts(r), code=r['code']) for r in rows]
        with patch.object(discovery_data, 'observations', return_value=observed):
            with self.assertRaisesRegex(ValueError, 'policy observations'):
                audit.choice(self.rules['travel'], rows)
        with patch.object(synthesis, 'vote', return_value=True):
            with self.assertRaisesRegex(ValueError, 'Program vote'):
                audit.choice(self.rules['travel'], rows)
        with patch.object(induction, 'vote', return_value=True):
            with self.assertRaisesRegex(ValueError, 'Reference disagrees'):
                dict(audit.reference_choices(self.rules, rows))

    def test_depot_run_rejects_wrong_order_or_change_count(self):
        rule = self.program
        world = self.world
        forecast = dispatch.project(world, dispatch.initial(world), rule)
        self.assertEqual(audit.check_rollout(world, rule, forecast, eq), forecast['travel'])
        with self.assertRaisesRegex(ValueError, 'path'):
            audit.check_rollout(world, rule, dict(forecast, path=forecast['path'][::-1]), eq)
        with self.assertRaisesRegex(ValueError, 'switch count'):
            audit.check_rollout(world, rule, dict(forecast, changes=forecast['changes'] + 1), eq)
        self.assertEqual(audit.trial(world['route'], rule, eq)['after'], forecast['travel'])

    def test_switch_accounting_and_restoration_on_a_teaching_route(self):
        # This old control has examples of all three switch outcomes on route 653.
        row, controls, first = audit.score_route(self.world, self.rules['load60'], eq, detailed=True)
        self.assertEqual(row, dict(route=653, all=45, eligible=39, base=32, learned=25,
                                   changed=14, gains=3, losses=10, bothMiss=1, restored=32))
        self.assertEqual(controls['load60'], dict(matches=25, differences=0))
        self.assertEqual(set(first), {'gains', 'losses', 'bothMiss'})
        for kind, case in first.items():
            _, rows, actual = self.cases[case['step'] - 1]
            self.assertEqual(induction.vote('load60', rows), 1)
            self.assertEqual(rows[0]['code'] == actual, kind == 'losses')
            self.assertEqual(rows[1]['code'] == actual, kind == 'gains')

    def test_frozen_replay_and_displayed_evidence(self):
        report = load('discovery.json')
        result = audit.audit(report, eq)
        self.assertEqual(result['comparisons'], 9306)
        receipt = load('discovery_receipt.json')
        self.assertEqual(receipt['source']['report'], sha256((DATA / 'discovery.json').read_bytes()).hexdigest())
        self.assertEqual(result, {k: receipt[k] for k in result})
        for key in ('screen', 'examples', 'controls', 'routes', 'bothMiss'):
            damaged = deepcopy(report)
            if key in ('screen', 'examples'):
                damaged[key].reverse()
            elif key == 'routes':
                damaged['evidence'][key].reverse()
            elif key == 'controls':
                damaged['evidence'][key]['travel']['differences'] += 1
            else:
                damaged['evidence'][key] += 1
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, 'Incorrect historical'):
                audit.check_breakdown(damaged, result)
