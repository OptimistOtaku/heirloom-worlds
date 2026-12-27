import json
import unittest
from copy import deepcopy

from heirloom.amazon import (Observation, SPLIT, Successor, dataset, evaluate, fit, predict,
                             trace, train, transfer)


class AmazonTest(unittest.TestCase):
    def test_train_on_whole_routes(self):
        training = dataset()["routes"][:SPLIT]
        evaluation = dataset()["routes"][SPLIT:]
        self.assertFalse({r["id"] for r in training} & {r["id"] for r in evaluation})
        skill, curve = fit(training)
        self.assertEqual(train()["packet"], skill)
        self.assertEqual(skill["support"], 1451)
        self.assertEqual(max(r["matches"] for r in curve), 1040)
        self.assertEqual(skill["add_seconds"], 300)
        self.assertEqual(skill["add_seconds"], min(r["penalty"] for r in curve if r["matches"] == 1040))

    def test_successor_receives_only_decision_features(self):
        packet = train()["packet"]
        body = json.dumps(packet)
        self.assertNotIn("RouteID_", body)
        agent = Successor(body)
        case = train()["training"]["cases"][0]
        obs = Observation(case["zone"], case["inherited"], case["baseline"])
        self.assertEqual(predict(obs, 0), case["baseline"])
        self.assertEqual(agent.choose(obs), case["inherited"])
        self.assertEqual(agent.choose(Observation(None, obs.inside, obs.outside)), case["baseline"])
        with self.assertRaises(ValueError):
            Successor(json.dumps({**packet, "add_seconds": 0}))

    def test_transfer_has_gate(self):
        with self.assertRaises(ValueError):
            transfer(None)
        with self.assertRaises(ValueError):
            transfer("old")

    def test_replay_count_includes_both_wrong(self):
        report = transfer(train()["packet"]["version"])
        t = report["totals"]
        self.assertEqual(t, dict(decisions=587, baseline=386, inherited=431,
                                 gains=46, losses=1, changed=72, zone_first=430))
        self.assertEqual(len(report["cases"]), t["gains"] + t["losses"])
        self.assertEqual(t["inherited"] - t["baseline"], t["gains"] - t["losses"])
        for row in report["cases"]:
            self.assertEqual(row["actual"], row["inherited"] if row["gain"] else row["baseline"])

    def test_relabeling_cannot_change_prediction(self):
        source = dataset()["routes"][SPLIT:]
        revised = deepcopy(source)
        for route in revised:
            for row in route["decisions"]:
                row[4] = row[2] or row[3]
        before, after = (evaluate(r,train()["packet"])["totals"] for r in (source, revised))
        self.assertEqual(after["changed"], before["changed"])
        self.assertNotEqual(after["inherited"], before["inherited"])

    def test_trace_contains_counts_only(self):
        report = transfer(train()["packet"]["version"])
        payload = trace(report, "inherited")
        self.assertEqual(len(payload["events"]), 4)
        self.assertEqual(sum(e["matches"] for e in payload["events"]), 431)
        self.assertEqual(payload["metrics"]["zone_penalty_seconds"], 300)
        self.assertEqual(trace(report, "baseline")["metrics"]["zone_penalty_seconds"], 0)
        self.assertNotIn("RouteID_", json.dumps(payload))
