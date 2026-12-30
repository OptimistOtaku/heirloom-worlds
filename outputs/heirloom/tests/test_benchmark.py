"""Sanity checks use recorded data and real policy outputs only."""
import json
import unittest
from statistics import pstdev

from heirloom import city, dispatch_rank
from tools.benchmark_paths import PANEL
from tools.benchmark_score import DATA, evaluate


class BenchmarkTests(unittest.TestCase):
    def test_real_identity_and_directed_cost(self):
        w = dispatch_rank.manifest(1383)
        actual = [row[0] for row in city.replay(1382)['rows']]
        travel = {a:{b:round(dispatch_rank.travel(w,a,b)*10) for b in actual} for a in actual}
        scale = pstdev([v for row in travel.values() for v in row.values()])
        norm = {a:{b:t/scale for b,t in row.items()} for a,row in travel.items()}
        perfect = evaluate(actual,actual,travel,norm)
        self.assertEqual((perfect['score'],perfect['legs'],perfect['tau']), (0,18,1))
        self.assertEqual(perfect['seconds'], sum(travel[a][b] for a,b in zip(actual,actual[1:]))/10)
        with self.assertRaises(ValueError):
            evaluate(actual,actual[:-1],travel,norm)
        nearest = [actual[0]]
        while len(nearest)<len(actual):
            nearest.append(min((x for x in actual if x not in nearest),
                               key=lambda x:(travel[nearest[-1]][x],x)))
        metrics = evaluate(actual,nearest,travel,norm)
        mismatch = [norm[a][b] for a,b in zip(actual,nearest) if a!=b]
        self.assertLess(sum(mismatch),2000)
        self.assertAlmostEqual(metrics['erp'],sum(mismatch)/len(mismatch))
        self.assertAlmostEqual(metrics['score'],metrics['sd']*metrics['erp'])

    def test_no_selection_by_score(self):
        report = json.loads((DATA/'benchmark_routes.json').read_bytes())
        self.assertEqual(tuple(row['route'] for row in report['panel']),PANEL)
        self.assertEqual(len(set(PANEL)),128)
        self.assertFalse(set(PANEL) & {r['route'] for r in dispatch_rank.catalog()})
        for key, totals in report['summary'].items():
            rows = [r['results'][key] for r in report['panel']]
            self.assertEqual(sum(r['legs'] for r in rows),totals['legs'])
            self.assertAlmostEqual(sum(r['score'] for r in rows)/len(rows),totals['score'])
            self.assertTrue(all(r['seconds']>0 and 0<=r['sd']<=1 for r in rows))

    def test_aggregate_matches_frozen_receipts(self):
        counts = json.loads((DATA/'benchmark_accuracy.json').read_bytes())
        reference = json.loads((DATA/'search_receipt.json').read_bytes())['counts']
        self.assertEqual(counts['full'],reference['proposal'])
        self.assertEqual(counts['decisions'],reference['decisions'])
        self.assertEqual(counts['reviewedErrors'],reference['asked_errors'])
        self.assertLess(counts['accuracyCI'][0],counts['accuracy'])
        self.assertGreater(counts['accuracyCI'][1],counts['accuracy'])
