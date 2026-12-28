"""Check the published study with only Python and the repository files."""
import hashlib
import json
import unittest
from unittest.mock import patch

from heirloom import observe, world
from heirloom.skill import Planner


class FullStudyTests(unittest.TestCase):
    def test_source_partition_and_shortlist(self):
        data = world.train()
        self.assertEqual(len(data["hashes"]), 8)
        self.assertEqual(data["holdout"],3052)
        train = world.load("full_training.json")
        test = world.load("full_report.json")
        self.assertFalse({r["id"] for r in test["routes"]} & {r["id"] for r in train["routes"]})
        for report, expected, decisions in ((train,6112,898415),(test,3052,430179)):
            self.assertEqual(len(report["routes"]),expected)
            self.assertEqual(report["totals"]["decisions"],decisions)
            self.assertEqual(report["version"],world.packet()["version"])
            self.assertEqual(report["source"]["compiler"],world.packet()["compiler"])
            for metric,value in report["totals"].items():
                self.assertEqual(value,sum(r[metric] for r in report["routes"]))
            for r in report["routes"]:
                self.assertLessEqual(r["inherited"],r["top3"])
                self.assertLessEqual(r["top3"],r["covered"])
                self.assertLessEqual(r["covered"],r["decisions"])
                self.assertEqual(r["gains"]-r["losses"],r["inherited"]-r["baseline"])
                self.assertLessEqual(r["gains"]+r["losses"], r["changed"])

    def test_real_interpreter_and_attributions(self):
        skill = world.packet()
        self.assertEqual(skill["trees"],144)
        self.assertEqual(len(skill["features"]),24)
        self.assertNotIn("RouteID_",json.dumps(skill))
        agent = Planner(skill)
        for file in ("full_training.json","full_report.json"):
            for case in world.load(file)["cases"]:
                rows = case["observation"]
                self.assertEqual(len(rows),skill["candidates"])
                winner = agent.choose(rows)
                self.assertEqual(winner, case["winner"])
                self.assertEqual(case["actual"],case["inherited"] if case["gain"] else case["baseline"])
                margin = agent.score(rows[winner])-agent.score(rows[0])
                self.assertAlmostEqual(case["score_gap"],margin)
                self.assertEqual(len(case["contributions"]),len(skill["features"]))
                self.assertAlmostEqual(sum(case["contributions"]),margin)

    def test_skill_integrity_and_authorization(self):
        with self.assertRaises(ValueError):
            Planner({**world.packet(),"trees":0})
        with self.assertRaises(ValueError):
            world.transfer(None)
        run = world.transfer(world.packet()["version"])
        self.assertEqual(run["live_checks"],len(run["cases"]))
        self.assertTrue(all("observation" not in c and "winner" not in c for c in run["cases"]))
        self.assertEqual(run["receipt"]["scope"],"full_holdout")
        self.assertEqual(run["totals"]["inherited"],328215)

    def test_same_zone_disagreements_are_disjoint(self):
        r = world.transfer(world.packet()["version"])
        cohort = r["zone_check"]
        self.assertEqual(cohort["decisions"],r["totals"]["decisions"])
        self.assertEqual(cohort["same_zone_disagreements"],20354)
        self.assertEqual(cohort["skill_only"]+cohort["original_only"]+cohort["neither"],20354)
        self.assertLessEqual(cohort["routes_with_disagreements"],len(r["routes"]))

    def test_future_agi_evidence_is_bound_to_predictions(self):
        receipt = world.verified_audit()
        self.assertEqual(receipt["checks"],10)
        self.assertEqual(receipt["passed"],10)
        real_load = world.load
        def changed(key):
            data = real_load(key)
            return {**data,"predictions_sha256":"mismatch"} if key=="fi_receipt.json" else data
        with patch.object(world, "load", side_effect=changed):
            with self.assertRaisesRegex(ValueError,"stale"):
                world.verified_audit()
        original = world.DATA.parents[2]/"work"/"amazon-full"/"predictions.tsv"
        if original.exists():
            digest = hashlib.sha256(original.read_bytes()).hexdigest()
            self.assertEqual(digest,world.load("fi_receipt.json")["predictions_sha256"])

    def test_observe_payload_is_aggregated(self):
        report=world.load("full_report.json")
        for branch in ("baseline","inherited"):
            trace = world.trace(report,branch)
            self.assertEqual(len(trace["events"]),24)
            self.assertEqual(sum(e["decisions"] for e in trace["events"]),430179)
            self.assertEqual(sum(e["matches"] for e in trace["events"]),report["totals"][branch])
            payload = observe._payload(trace, "local-test")
            self.assertNotIn(b"RouteID_",payload)
            self.assertNotIn(b"zone_id",payload)
            self.assertNotIn(b"station",payload)
            self.assertIn(b"evaluation.route_batch",payload)

    def test_local_export_requires_environment_and_explicit_opt_in(self):
        with patch.object(observe,"_local_config",return_value={}), patch.dict("os.environ",{},clear=True):
            self.assertFalse(observe.status()["configured"])
            with patch.object(observe,"HTTPSConnection") as connection:
                self.assertFalse(observe.publish({})["sent"])
                connection.assert_not_called()
