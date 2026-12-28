"""Public transcript checks on the committed Amazon replay."""

from copy import deepcopy
from unittest import TestCase
from unittest.mock import Mock

from heirloom.arena import Arena, LEVELS, act
from tools.audit_trials import verify_episode


def transcript(level="hard", seed=0, actions=None):
    env = Arena()
    state = env.reset(level, seed)
    events = []
    while not state["done"]:
        action = act("apprentice", state) if actions is None else next(actions)
        after, reward, done, _ = env.step(action)
        events.append(dict(state=state, action=action, next=after, reward=reward, done=done))
        state = after
    return events


class TrialAuditTests(TestCase):
    def check_verdict(self, events, expected):
        matches = Mock(side_effect=lambda actual, predicted: int(actual == predicted))
        self.assertIs(verify_episode(events, matches), expected)
        matches.assert_called_once_with(str(expected), str(expected))

    def test_complete_audits(self):
        for level in LEVELS:
            for seed in range(32):
                with self.subTest(level=level, seed=seed):
                    self.check_verdict(transcript(level, seed), True)

    def test_unsafe_positive_total_and_safe_tie(self):
        for seed, choice, best in [(0, 1, 0), (76, 3, 1)]:
            actions = [dict(action="probe", mask=i) for i in reversed(range(1, 8))]
            actions.append(dict(action="submit", mask=choice))
            events = transcript(seed=seed, actions=iter(actions))
            result = events[-1]["next"]["result"]
            self.assertEqual(result["optimal"], best)
            self.assertGreater(result["net"], 0)
            self.assertEqual(result["regret"], 0)
            self.check_verdict(events, False)

    def test_invalid_attempts_are_real_failures(self):
        probe = dict(action="probe", mask=1)
        for actions in ([None], [{}], [probe, probe], [dict(action="submit", mask=0)],
                        [dict(action="submit", mask=0, passed=True)], [dict(action="wait", mask=1)],
                        [dict(action="probe", mask=True)], [dict(action="probe", mask=0)]):
            self.check_verdict(transcript(actions=iter(actions)), False)

    def test_tamper_and_incomplete_chains(self):
        events = transcript(seed=76)
        for bad in ([], events[1:], events[:-1], events + events[-1:], [dict(events[0], draw=0)]):
            with self.assertRaises(ValueError):
                verify_episode(bad, lambda a, b: a == b)
        for index, field, key, value in (
                (0, "state", "cost", False), (1, "state", "seed", 77),
                (0, "action", "mask", True), (1, "next", "budget", 1),
                (-1, "action", "mask", 0), (-1, "next", "done", 1)):
            bad = deepcopy(events)
            bad[index][field][key] = value
            with self.assertRaises(ValueError):
                verify_episode(bad, lambda a, b: a == b)
        for field, value in (("reward", 0.), ("done", False)):
            bad = deepcopy(events)
            bad[-1][field] = value
            with self.assertRaises(ValueError):
                verify_episode(bad, lambda a, b: a == b)

    def test_persistent_evidence_edits(self):
        for key in ("gains", "losses", "net", "routes", "neutral"):
            events = transcript()
            # Propagate the edit through the whole history, including adjacent states.
            events[0]["next"]["probes"][0]["groups"][0][key] += 1
            for event in events[1:]:
                event["next"]["probes"][0]["groups"][0][key] += 1
            with self.assertRaises(ValueError):
                verify_episode(events, lambda a, b: a == b)

    def test_terminal_attribution_and_metric_disagreement(self):
        events = transcript(seed=76)
        for field, value in dict(chosen=True, optimal=3, regret=1, net=0, reward=True,
                                 passed=False, reason="").items():
            bad = deepcopy(events)
            bad[-1]["next"]["result"][field] = value
            with self.assertRaises(ValueError):
                verify_episode(bad, lambda a, b: a == b)
        matches = Mock(return_value=0)
        with self.assertRaises(ValueError):
            verify_episode(events, matches)
        matches.assert_called_once_with("True", "True")
