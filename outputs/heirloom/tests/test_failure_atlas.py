"""Standard-library audit of the atlas and its row-order linkage to skill replay."""
import base64
import hashlib
import json
from pathlib import Path
import unittest
import zlib


DATA = Path(__file__).resolve().parents[1] / "data"


class FailureAtlasTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = json.loads((DATA / "full_report.json").read_bytes())
        cls.atlas = json.loads((DATA / "failure_atlas.json").read_bytes())
        cls.archive = json.loads((DATA / "atlas_masks.json").read_bytes())
        cls.masks = {group: {key: int.from_bytes(zlib.decompress(base64.b64decode(s, validate=True)), "little")
                             for key, s in cls.archive[group].items()}
                     for group in ("patterns", "categories")}
        cls.n = cls.report["totals"]["decisions"]
        cls.all_rows = (1 << cls.n) - 1
        cls.error = sum(cls.masks["categories"].values())
        cls.missing = sum(cls.masks["categories"][row["id"]] for row in cls.atlas["categories"]
                          if row["kind"] == "missing")
        offset = cls.discovery = cls.weaker = cls.departures = 0
        cls.routes = {}
        for r in cls.report["routes"]:
            cls.routes[r["id"]] = (r, offset)
            cls.departures |= 1 << offset
            bits = ((1 << r["decisions"]) - 1) << offset
            if hashlib.sha256(r["id"].encode()).digest()[0] % 2 == 0:
                cls.discovery |= bits
            if r["inherited"] < r["wave1"]:
                cls.weaker |= bits
            offset += r["decisions"]

    def test_frozen_sources_and_order(self):
        digest = hashlib.sha256((DATA / "failure_atlas.json").read_bytes()).hexdigest()
        self.assertEqual(self.archive["atlas_sha256"], digest)
        for document in (self.atlas, self.archive):
            for field in ("version", "predictions_sha256"):
                self.assertEqual(document[field], self.report[field])
        for group, masks in self.masks.items():
            self.assertCountEqual(masks.keys(), [row["id"] for row in self.atlas[group]])
            for key, mask in masks.items():
                raw = zlib.decompress(base64.b64decode(self.archive[group][key]))
                self.assertEqual(len(raw), (self.n + 7) // 8)
                self.assertLessEqual(mask.bit_length(), self.n)
        self.assertEqual(self.masks["patterns"]["departure"], self.departures)
        self.assertEqual(len(self.routes), 3052)
        self.assertEqual(self.n, 430179)

    def test_categories_partition_every_routes_errors(self):
        union = 0
        for entry in self.atlas["categories"]:
            bits = self.masks["categories"][entry["id"]]
            self.assertFalse(union & bits)
            union |= bits
            self.assertEqual(entry["count"], bits.bit_count())
            self.assertIn(entry["kind"], ("missing", "misranked"))
            self.assertEqual(entry["kind"] == "missing", entry["example"]["rank"] is None)
        self.assertEqual(union.bit_count(), 101964)
        self.assertEqual(self.missing.bit_count(), 9895)
        for r, offset in self.routes.values():
            n = r["decisions"]
            bits = (1 << n) - 1
            self.assertEqual(((union >> offset) & bits).bit_count(), n - r["inherited"])
            self.assertEqual(((self.missing >> offset) & bits).bit_count(), n - r["covered"])

    def check_summary(self, rows, result):
        n = rows.bit_count()
        errors = (rows & self.error).bit_count()
        omitted = (rows & self.missing).bit_count()
        routes = sum(bool((rows >> start) & ((1 << r["decisions"]) - 1))
                     for r, start in self.routes.values())
        self.assertEqual(result, dict(routes=routes, decisions=n, misses=errors, missing=omitted,
                                      misranked=errors - omitted, rate=errors / n))

    def test_route_split_and_all_pattern_denominators(self):
        self.check_summary(self.weaker, self.atlas["routes_below_wave1"])
        self.assertEqual(self.atlas["routes_below_wave1"]["routes"], 148)
        self.assertEqual(len(self.atlas["patterns"]), 6)
        for entry in [self.atlas, *self.atlas["patterns"]]:
            bits = self.masks["patterns"][entry["id"]] if "id" in entry else self.all_rows
            self.check_summary(bits, entry["totals"])
            self.check_summary(bits & self.discovery, entry["discovery"])
            self.check_summary(bits & ~self.discovery, entry["confirmation"])
            if "id" in entry:
                self.assertGreaterEqual(entry["discovery"]["decisions"], 750)
                self.assertGreaterEqual(entry["discovery"]["routes"], 150)
                self.assertGreaterEqual(entry["discovery"]["rate"], self.atlas["discovery"]["rate"] + 0.1)
        close = self.atlas["patterns"][0]
        self.assertEqual((close["id"], close["confirmation"]["misses"],
                          close["confirmation"]["decisions"]), ("close", 11113, 18046))

    def test_examples_and_local_predictions(self):
        examples = {}
        for group in self.masks:
            for row in self.atlas[group]:
                e = row["example"]
                route, offset = self.routes[e["route"]]
                self.assertEqual((route["station"], route["decisions"]), (e["station"], e["total"]))
                self.assertTrue(1 <= e["step"] <= e["total"])
                self.assertNotEqual(e["actual"], e["predicted"])
                self.assertTrue(e["rank"] is None or 2 <= e["rank"] <= 12)
                self.assertTrue(row["question"].endswith("?"))
                i = offset + e["step"] - 1
                bit = 1 << i
                self.assertTrue(bit & self.masks[group][row["id"]] & self.error)
                self.assertEqual(bool(self.missing & bit), e["rank"] is None)
                if group == "patterns":
                    self.assertTrue(bit & self.discovery)
                    self.assertTrue(e["evidence"])
                examples.setdefault(i, []).append(e)

        # Full offline workspaces also have a row-level independent prediction file.
        predictions = DATA.parents[2] / "work" / "amazon-full" / "predictions.tsv"
        if predictions.is_file():
            errors = self.error.to_bytes((self.n + 7) // 8, "little")
            with predictions.open(encoding="ascii") as stream:
                next(stream)
                for i, line in enumerate(stream):
                    actual, _, predicted, _, _ = line.split()
                    self.assertEqual(bool(errors[i // 8] & (1 << (i % 8))), actual != predicted)
                    for case in examples.get(i, ()):
                        self.assertEqual((case["actual"], case["predicted"]), (actual, predicted))
                self.assertEqual(i + 1, self.n)
