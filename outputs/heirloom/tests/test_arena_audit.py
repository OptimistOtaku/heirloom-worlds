"""Check the independent cohort judge and its fail-closed handling of arena traces."""

from copy import deepcopy
import operator
import unittest
from unittest.mock import Mock

from tools import audit_arena as audit


def probe(mask, *deltas):
    groups = [dict(name=str(index), routes=12, gains=max(0, delta), losses=max(0, -delta),
                   neutral=12 - abs(delta), net=delta) for index, delta in enumerate(deltas)]
    return dict(mask=mask, groups=groups, net=sum(deltas), worst=min(deltas))


class ArenaAuditTests(unittest.TestCase):
    def test_safety_refusal_and_ties(self):
        slices = ["0", "1"]
        harmful = probe(1, 11, -1)
        self.assertEqual(audit.objective([harmful, probe(2, 0, 0)], slices), 0)
        tied = [harmful, probe(3, 1, 2), probe(4, 2, 1), probe(2, 3, 0)]
        self.assertEqual(audit.objective(tied, slices), 2)

    def test_forged_or_missing_cohort(self):
        original = probe(1, 5, -2)
        for change in (dict(worst=0), dict(net=5), dict(groups=original["groups"][:1])):
            with self.assertRaises(ValueError):
                audit.objective([dict(original, **change)], ["0", "1"])
        original["groups"][1]["losses"] = 0
        with self.assertRaises(ValueError):
            audit.objective([original], ["0", "1"])

    def test_observation_leaks(self):
        from heirloom.arena import Arena

        state = Arena().reset("easy", 0)
        audit.check_state(state, "easy", 0)
        for nested in (False, True):
            leaked = deepcopy(state)
            location = leaked["offers"][0] if nested else leaked
            location["optimal"] = 0
            with self.assertRaises(ValueError):
                audit.check_state(leaked, "easy", 0)
        with self.assertRaises(ValueError):
            audit.check_state(dict(state, result={"passed": True}), "easy", 0)

    def test_terminal_tampering(self):
        from heirloom.arena import Arena, act

        world = Arena()

        def dispatch(call):
            if call["name"] == "reset":
                result = world.reset(**call["arguments"])
            else:
                result = world.step(call["arguments"])
                if result[2]:
                    result[0]["result"]["passed"] = True
                    result = (result[0], 1, True, result[3])
            return Mock(tool_name=call["name"], success=True, result=result)

        adapter = Mock()
        adapter.handle_tool_call.side_effect = dispatch
        with self.assertRaisesRegex(ValueError, "Pass verdict"):
            audit.episode(adapter, act, operator.eq, "hard", 0, "cheat")
