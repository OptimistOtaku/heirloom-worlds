"""Recheck the original actions without calling a model. Verify both subprocess clients."""
from copy import deepcopy
from unittest import TestCase

from heirloom.arena import read
from heirloom.strategies import move
from heirloom.trial_proof import agents, checked
from tools import entrants, live_entrant


class ExternalTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.packet = read("trial_actions.json")
        cls.draw = int(cls.packet["draw"])

    def test_replay_recorded_results(self):
        summaries = agents(self.packet)
        self.assertEqual(len(summaries), 7)
        self.assertEqual(sum(s["passed"] for s in summaries if s["mode"] == "live"), 1)
        self.assertEqual(sum(s["passed"] for s in summaries if s["mode"] == "decisions"), 2)
        for row in summaries:
            self.assertEqual(sum(row["errors"].values()) + row["correct"], 12)

    def test_live_client_owns_actions(self):
        agent = next(a for a in self.packet["agents"] if a["mode"] == "live" and a["passed"])
        stream = iter(action for round_ in agent["choices"] for action in round_)
        actual = live_entrant.run(self.draw, lambda frame: next(stream))
        self.assertEqual(actual["actions"], agent["choices"])
        self.assertEqual(actual["correct"], 12)
        # A real client can also make a protocol mistake. The runner must not fix it.
        repeated = live_entrant.run(self.draw, lambda frame: move("repeat", frame["state"]))
        self.assertEqual(repeated["correct"], 0)
        self.assertTrue(all(len(actions) == 2 for actions in repeated["actions"]))

    def test_card_binding_and_invalid_submissions(self):
        for row in self.packet["agents"]:
            if row["mode"] == "decisions":
                choices = iter(row["choices"])
                got = entrants.run(self.draw, lambda *_: next(choices))
                self.assertEqual(got["digest"], row["digest"])
                self.assertEqual(got["votes"], row["choices"])
                self.assertEqual(got["correct"], row["correct"])
        self.assertEqual(entrants.run(self.draw, lambda *_: None)["correct"], 0)

    def test_reject_false_claims_and_extra_moves(self):
        for change in ("score", "trailing", "missing", "invalid", "reordered"):
            packet = deepcopy(self.packet)
            row = packet["agents"][0]
            if change == "score":
                row["correct"] -= 1
            elif change == "trailing":
                actions = min(row["choices"], key=len)
                actions.append(actions[-1])
            elif change == "missing":
                row["choices"][0].pop()
            elif change == "invalid":
                row["choices"][0][0]["mask"] = True
            else:
                row["choices"].reverse()
            with self.assertRaises(ValueError, msg=change):
                agents(packet)

    def test_receipt_bound_to_source_and_choices(self):
        report = read("trial_receipt.json")
        self.assertEqual(checked(report, self.packet)["comparisons"], 6644)
        report["controls"][0]["after"] = 0
        with self.assertRaises(ValueError):
            checked(report, self.packet)
