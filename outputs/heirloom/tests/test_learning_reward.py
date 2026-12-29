"""Exercise the offline scoring boundary with real Arena draws and local test doubles."""

from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch
import sys

from heirloom.strategies import move
from heirloom.trial_proof import play
from heirloom.trials import sample, visible
from tools.learning_reward import open_reward


class LocalAdapter:
    def __init__(self, handlers):
        self.handlers = handlers

    def reset(self):
        self.calls = []

    def handle_tool_call(self, call):
        name = call["name"]
        self.calls.append(name)
        value = self.handlers[name](call["arguments"], {})
        return SimpleNamespace(tool_name=name, success=True,
                               result=value["result"] if name == "reset" else value)


class RewardTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = sample(70000)

    def setUp(self):
        self.matches = Mock(side_effect=lambda actual, expected: int(actual == expected))
        sdk = SimpleNamespace(ToolMockEnvironment=LocalAdapter)
        with patch.dict(sys.modules, {"fi.alk.simulate": sdk}), patch(
                "tools.learning_reward.offline_metric", return_value=self.matches):
            self.score = open_reward(Path("local"))

    def test_all_choices_and_refusals(self):
        for case in self.cases:
            actions = []

            def respond(state):
                actions.append(move("competent", visible(state)))
                return actions[-1]

            state, _ = play(case, respond)
            best = state["result"]["chosen"]
            for mask in range(len(state["offers"]) + 1):
                actions[-1] = dict(action="submit", mask=mask)
                original = deepcopy(actions)
                outcome = self.score(case, actions)
                self.assertEqual(original, actions)
                self.assertIs(outcome["passed"], mask == best)
                self.assertEqual(outcome["reward"], int(mask == best))
                self.assertEqual((outcome["chosen"], outcome["correct"]), (mask, best))
        self.assertEqual(self.score.comparisons, self.matches.call_count)

    def test_protocol_failure_and_truncated_records(self):
        case = self.cases[0]
        probe = dict(action="probe", mask=1)
        submit = dict(action="submit", mask=0)
        for actions in ([submit], [probe, probe], [dict(submit, reward=1)], [dict(submit, mask=True)]):
            outcome = self.score(case, actions)
            self.assertIsNone(outcome["correct"])
            self.assertEqual(outcome["reward"], 0)
            self.matches.assert_called_with("False", "False")
        for actions in ([], [probe], [submit, probe]):
            with self.assertRaises(ValueError):
                self.score(case, actions)
        self.assertEqual(self.score.comparisons, 4)

    def test_metric_disagreement_and_transport_mutation(self):
        actions = [dict(action="submit", mask=0)]
        self.matches.side_effect = None
        self.matches.return_value = 0
        with self.assertRaises(ValueError):
            self.score(self.cases[0], actions)

        def mutate(adapter, call):
            if call["name"] == "step":
                call["arguments"]["move"]["mask"] = False
            return original(adapter, call)

        original = LocalAdapter.handle_tool_call
        with patch.object(LocalAdapter, "handle_tool_call", mutate):
            with self.assertRaisesRegex(ValueError, "changed in transport"):
                self.score(self.cases[0], actions)
        self.assertIs(type(actions[0]["mask"]), int)
        self.assertEqual(self.score.comparisons, 0)
