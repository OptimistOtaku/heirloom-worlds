"""Check the retrospective candidate study independently of any trained search policy."""
import json
from pathlib import Path
import unittest

DATA = Path(__file__).resolve().parents[1] / "data"


class OmissionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.study = json.loads((DATA / "omissions.json").read_bytes())
        cls.report = json.loads((DATA / "full_report.json").read_bytes())
        cls.atlas = json.loads((DATA / "failure_atlas.json").read_bytes())

    def test_frozen_coverage_and_groups(self):
        study = self.study
        for field in ("version", "predictions_sha256"):
            self.assertEqual(study[field], self.report[field])
            self.assertEqual(study[field], self.atlas[field])
        self.assertEqual(study["routes"], len(self.report["routes"]))
        self.assertEqual(study["departure"]["decisions"], study["routes"])
        for field in ("decisions", "candidates", "covered"):
            self.assertEqual(study["all"][field], self.report["source"][field])
            self.assertEqual(study["all"][field], study["departure"][field] + study["other"][field])
        groups = [study[key] for key in ("all", "departure", "other")]
        self.assertEqual([g["missing"] for g in groups], [9895, 2011, 7884])
        for g in groups:
            self.assertEqual(g["covered"] + g["missing"], g["decisions"])
            self.assertEqual(sum(g["omitted_travel_rank"].values()), g["missing"])
        for band, count in groups[0]["omitted_travel_rank"].items():
            self.assertEqual(count, sum(g["omitted_travel_rank"][band] for g in groups[1:]))

    def test_search_work_from_route_lengths(self):
        # With n decisions there are n, n-1, ..., 1 options at consecutive prefixes.
        # The work above the shortlist is a capped triangular sum for each route.
        lengths = [r["decisions"] for r in self.report["routes"]]

        def work(n, cap):
            outside = max(0, n - 12)
            excess = max(0, outside - cap)
            return (outside * (outside + 1) - excess * (excess + 1)) // 2

        for group in ("all", "departure", "other"):
            base = self.study[group]
            self.assertEqual([r["extra"] for r in base["expansion"]], [12, 36, 84, "all"])
            previous = 0
            for row in base["expansion"]:
                cap = max(lengths) if row["extra"] == "all" else row["extra"]
                total = sum(work(n, cap) for n in lengths)
                first = sum(min(cap, max(0, n - 12)) for n in lengths)
                expected = {"all": total, "departure": first, "other": total - first}
                self.assertEqual(row["added"], expected[group])
                self.assertEqual(row["covered"], base["covered"] + row["recovered"])
                self.assertEqual(row["missing"], base["missing"] - row["recovered"])
                self.assertLessEqual(previous, row["recovered"])
                previous = row["recovered"]
            self.assertEqual(previous, base["missing"])
        for rows in zip(*(self.study[k]["expansion"] for k in ("all", "departure", "other")), strict=True):
            self.assertEqual(rows[0]["recovered"], rows[1]["recovered"] + rows[2]["recovered"])

    def test_recovery_by_static_budget(self):
        self.assertEqual([r["recovered"] for r in self.study["all"]["expansion"]],
                         [5414, 7858, 9146, 9895])
        self.assertEqual([r["recovered"] for r in self.study["departure"]["expansion"]],
                         [342, 802, 1420, 2011])
        # Reserved slots can displace a stop ranked inside the first twelve by travel.
        self.assertEqual(self.study["all"]["omitted_travel_rank"]["1-12"], 125)
        for group in ("all", "departure", "other"):
            data = self.study[group]
            bands = list(data["omitted_travel_rank"].values())
            for i, row in enumerate(data["expansion"][:-1]):
                self.assertLessEqual(sum(bands[:i + 1]), row["recovered"])
                self.assertLessEqual(row["recovered"], sum(bands[:i + 2]))

    def test_examples_revisit_original_omissions(self):
        original = {r["id"]: r["example"] for r in self.atlas["categories"] if r["kind"] == "missing"}
        self.assertCountEqual([e["category"] for e in self.study["examples"]], original.keys())
        for e in self.study["examples"]:
            prior = original[e["category"]]
            for field in ("route", "station", "step", "current", "predicted", "actual"):
                self.assertEqual(e[field], prior[field])
            self.assertEqual(e["remaining"], prior["total"] - e["step"] + 1)
            self.assertEqual(len(set(e["shortlist"])), 12)
            self.assertIn(e["predicted"], e["shortlist"])
            self.assertNotIn(e["actual"], e["shortlist"])
            self.assertNotIn(e["current"], e["shortlist"])
            self.assertTrue(1 <= e["outside_rank"] <= e["remaining"] - 12)
            self.assertIn(e["travel_rank"] - e["outside_rank"], (10, 11, 12))


class LocalOmissionTests(unittest.TestCase):
    def test_directed_order_before_next_recorded_stop(self):
        try:
            from tools.omission_study import ROOT, choices, objects
        except ImportError:
            self.skipTest("Requires training dependencies")
        folder = ROOT / "eval"
        if not (folder / "travel_times.json").exists():
            self.skipTest("Requires local Amazon evaluation inputs")
        rid, route = next(objects(folder / "route_data.json"))
        mid, matrix = next(objects(folder / "travel_times.json"))
        e = json.loads((DATA / "omissions.json").read_bytes())["examples"][0]
        self.assertEqual((rid, mid, e["step"]), (e["route"], e["route"], 1))
        codes = sorted(route["stops"])
        prefix = [codes.index(e["current"])]
        ranked, selected, outside, known = next(choices(route["stops"], matrix, prefix))
        costs = matrix[e["current"]]
        expected = sorted((c for c in codes if c != e["current"]), key=lambda c: (costs[c], c))
        self.assertEqual([codes[i] for i in ranked], expected)
        self.assertFalse(known)
        self.assertEqual([codes[i] for i in selected], e["shortlist"])
        rest = [c for c in expected if c not in e["shortlist"]]
        self.assertEqual([codes[i] for i in outside], rest)
        self.assertEqual(expected.index(e["actual"]) + 1, e["travel_rank"])
        self.assertEqual(rest.index(e["actual"]) + 1, e["outside_rank"])
