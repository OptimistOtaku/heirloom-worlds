"""Integration checks for the local Amazon challenge files. No downloads or fixtures."""

import json
import unittest

from tools.audit_full import DEFAULT_ROOT, audit


INPUTS = {
    "train/route_data.json": "da3a5d4e73b683d756111f0d9e6d3f20eb8e82adf7c89ee6ee0cb2239abd2f38",
    "train/actual_sequences.json": "3de44067242e8fa841d4b852db8809afaa23fe852e452ee4a2f54f0f0fb77e3c",
    "eval/route_data.json": "dfd8a198b9df5e3b194d3a268f6f442edcd77f028870d54a8d7397a7bc366466",
    "eval/actual_sequences.json": "30e924b5f263bd5e0a4bb58a756c8f6767b49d59a6bfa718ce26d2767a2c90e9",
}


class FullAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        missing = [name for name in INPUTS if not (DEFAULT_ROOT / name).is_file()]
        if missing:
            raise unittest.SkipTest("Optional Amazon audit inputs unavailable: " + ", ".join(missing))
        cls.report = audit()

    def test_snapshot_and_discrepancy(self):
        self.assertEqual(self.report["input_sha256"], INPUTS)
        self.assertEqual(self.report["published_route_counts"], {"train": 6112, "eval": 3072})
        self.assertEqual(self.report["shortfall_vs_published"], {"train": 0, "eval": 20})
        self.assertEqual(self.report["distinct_routes"], 9164)
        self.assertNotIn("RouteID_", json.dumps(self.report, allow_nan=False))

    def test_complete_sequences_and_station_origins(self):
        for split, routes, dropoffs, low, middle, high in (
            ("train", 6112, 898415, 32, 150, 237),
            ("eval", 3052, 430179, 18, 144, 224),
        ):
            row = self.report[split]
            self.assertEqual(row["routes"], routes)
            self.assertEqual(row["station_origins"], routes)
            self.assertEqual(row["valid_sequences"], routes)
            self.assertEqual(row["dropoffs"], dropoffs)
            self.assertEqual(row["stops_including_stations"], dropoffs + routes)
            self.assertEqual(row["dropoffs_per_route"], {"min": low, "median": middle, "max": high})

    def test_missingness_excludes_station_zones(self):
        for split, scores, zones, affected in (("train", 0, 6515, 2544), ("eval", 3052, 3573, 1319)):
            row = self.report[split]
            self.assertEqual(row["routes_missing_score"], scores)
            self.assertEqual(row["dropoffs_missing_zone"], zones)
            self.assertEqual(row["dropoffs_with_zone"] + zones, row["dropoffs"])
            self.assertEqual(row["routes_missing_any_dropoff_zone"], affected)
            self.assertEqual(row["routes_missing_all_dropoff_zones"], 0)

    def test_split_boundaries_and_legacy_overlap(self):
        train, evaluation = self.report["train"], self.report["eval"]
        self.assertEqual(self.report["shared_route_ids"], 0)
        self.assertEqual(self.report["shared_stations"], 17)
        self.assertEqual(self.report["shared_dates"], 1)
        self.assertEqual(train["dates"], {"first": "2018-07-19", "last": "2018-08-26", "distinct": 39})
        self.assertEqual(evaluation["dates"], {"first": "2018-06-01", "last": "2018-10-02", "distinct": 85})
        self.assertEqual(self.report["legacy_routes"], 13)
        self.assertEqual(train["legacy_route_id_matches"], 13)
        self.assertEqual(evaluation["legacy_route_id_matches"], 0)
        self.assertEqual(self.report["legacy_ids_absent_from_both"], 0)
        self.assertGreater(train["legacy_metadata_matches"], train["legacy_route_id_matches"])
