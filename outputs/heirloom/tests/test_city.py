"""The visualization must preserve all recorded steps and audit outcomes."""
from collections import Counter
import json
from pathlib import Path
import unittest

from heirloom.city import DATA, catalog, replay
from tools.compile_city import compile_routes


class CityTests(unittest.TestCase):
    def test_full_coverage_and_planner_alignment(self):
        meta = catalog()
        report = json.loads((DATA/"full_report.json").read_bytes())
        expected = json.loads((DATA/"search_receipt.json").read_bytes())["counts"]
        counts = Counter()
        for i, (entry, route) in enumerate(zip(meta["routes"],report["routes"],strict=True)):
            self.assertEqual(entry,[route["station"],route["date"],route["decisions"]+1])
            rows = replay(i)["rows"]
            order = {row[0]:idx for idx,row in enumerate(rows)}
            self.assertEqual(len(order),len(rows))
            self.assertIsNone(rows[-1][4])
            for j,(_,_,x,z,proposal,ask,expand) in enumerate(rows[:-1]):
                self.assertLessEqual(max(abs(x),abs(z)),62)
                self.assertGreater(order[proposal],j)
                match = proposal == rows[j+1][0]
                counts.update(decisions=1,proposal=int(match),asked=ask,expanded=expand,
                              asked_errors=ask*(not match),auto_matches=(1-ask)*match)
        self.assertEqual(dict(counts),{key:expected[key] for key in counts})
        for invalid in [-1,3052,True,"0",None]:
            with self.assertRaises(ValueError):
                replay(invalid)

    def test_rebuild_against_amazon(self):
        folder = DATA.parents[2]/"work"/"amazon-full"
        if not (folder/"search.tsv").exists():
            self.skipTest("Optional Amazon source audit")
        index, blob = compile_routes(folder)
        self.assertEqual(index,json.loads((DATA/"city.json").read_bytes()))
        self.assertTrue(blob == (DATA/"city.bin").read_bytes())
