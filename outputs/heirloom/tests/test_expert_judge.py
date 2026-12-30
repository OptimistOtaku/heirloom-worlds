"""Software controls on real unlabelled Amazon manifests. No participant data."""
from copy import deepcopy
from itertools import product
from unittest import TestCase

from heirloom import dispatch_rank, succession, synthesis
from heirloom.discovery_data import observations
from heirloom.expert_judge import grade


def drive_cases():
    """Exercise the shorter-drive rule, its masked vote and a clean rerank."""
    rule = dict(op='prefer', cue='travel', sign=-1)
    for i, route in enumerate(succession.EXAM):
        world = dispatch_rank.manifest(route)
        departures = iter(succession.departures(route))
        # Include a switch in the first audit to exercise two gains at one station.
        for kind, switch in (('audit', int(i == 0)), ('challenge', 1)):
            case = next(c for c in departures if synthesis.vote(rule, observations(c.rows)) == switch)
            facts = observations(case.rows)
            codes = [row['code'] for row in case.rows]
            prediction = codes[synthesis.vote(rule, facts)]
            facts[0]['travel'] = None
            withdrawn = synthesis.vote(rule, facts)
            restored = dispatch_rank.rank(world, case.prefix)[0]['code']
            yield dict(route=route, step=len(case.prefix), kind=kind, base=codes[0],
                       prediction=prediction, options=codes, withdrawn=withdrawn, restored=restored)


class ExpertJudgeTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = tuple(drive_cases())
        cls.picks = tuple(case['prediction'] for case in cls.cases)

    def test_counts_and_privacy_are_invariant_to_presentation(self):
        expected = dict(
            eligible=True, reason='approved', total=6, answered=6, base=2, learned=6,
            gains=4, losses=0, refused=6, restored=6, stations=3,
            byKind=dict(
                audit=dict(total=3, answered=3, base=2, learned=3, gains=1, losses=0),
                challenge=dict(total=3, answered=3, base=0, learned=3, gains=3, losses=0)))
        cases = deepcopy(self.cases)
        self.assertEqual(grade(cases, self.picks), expected)
        self.assertEqual(cases, self.cases)
        for case in cases:
            case['options'].reverse()
        self.assertEqual(grade(cases[::-1], self.picks[::-1]), expected)

    def test_all_response_patterns_on_one_frozen_batch(self):
        """Independently account for all 4**6 software input combinations."""
        cases = self.cases
        for replies in product(*(c['options'] + ['either', 'missing'] for c in cases)):
            result = grade(cases, replies)
            firm = {i for i, reply in enumerate(replies) if reply in cases[i]['options']}
            base = {i for i in firm if replies[i] == cases[i]['base']}
            learned = {i for i in firm if replies[i] == cases[i]['prediction']}
            stations = {cases[i]['route'] for i in learned - base}  # One route per station.
            reason = ('missing' if 'missing' in replies else 'uncertain' if len(firm) < 5
                      else 'harm' if base - learned else 'support' if len(stations) < 2
                      else 'approved')
            self.assertEqual((result['reason'], result['eligible']), (reason, reason == 'approved'))
            self.assertEqual(result['stations'], len(stations))
            self.assertEqual((result['refused'], result['restored']), (6, 6))
            for key, indices in (('answered', firm), ('base', base), ('learned', learned),
                                 ('gains', learned - base), ('losses', base - learned)):
                self.assertEqual(result[key], len(indices))
                for kind in ('audit', 'challenge'):
                    self.assertEqual(result['byKind'][kind][key],
                                     sum(cases[i]['kind'] == kind for i in indices))

    def test_exact_contract_and_source_binding(self):
        first, challenge, *rest = self.cases
        for change in (
            dict(route=succession.TEACH[0]), dict(route=float(first['route'])),
            dict(step=0), dict(step=True), dict(step=float(first['step'])),
            dict(step=len(succession.departures(first['route'])) + 1),
            dict(kind='teach'), dict(kind='challenge'), dict(extra=None),
            dict(base=first['prediction'], restored=first['prediction']),
            dict(prediction='either'), dict(options=tuple(first['options'])),
            dict(options=[first['base']] * 2), dict(options=[first['base'], []]),
            dict(options=first['options'] + [first['base']]),
            dict(options=[first['base'], succession.departures(first['route'])[0].prefix[0]]),
            dict(withdrawn=False), dict(withdrawn=first['base']), dict(restored=first['prediction']),
        ):
            with self.subTest(field=next(iter(change))), self.assertRaises(ValueError):
                grade((first | change, challenge, *rest), self.picks)
        with self.assertRaises(ValueError):
            grade((dict(challenge, kind='audit'), challenge, *rest), self.picks[1:2] + self.picks[1:])
        with self.assertRaises(ValueError):
            grade((first, dict(challenge, prediction=challenge['base']), *rest), self.picks)
        with self.assertRaises(ValueError):
            grade(({k: v for k, v in first.items() if k != 'withdrawn'}, challenge, *rest), self.picks)

    def test_invalid_batches_never_return_partial_scores(self):
        for cases, replies in (
            (list(self.cases), self.picks), (self.cases, list(self.picks)),
            (self.cases[:-1], self.picks[:-1]), (self.cases, self.picks[:-1]),
            (self.cases + self.cases[:1], self.picks), ((None,) + self.cases[1:], self.picks),
            (self.cases, ('missing', *self.picks[1:-1], None)),
            (self.cases, self.picks[:-1] + ('A',)), (self.cases, self.picks[:-1] + ([],)),
        ):
            with self.assertRaises(ValueError):
                grade(cases, replies)
