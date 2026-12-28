"""Exercise real paired handovers through a judge-owned world and an external pipe."""
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
from unittest import TestCase

from tools.examine_arena import LEVELS, challenge, control, examine

CLI = str(Path(__file__).resolve().parents[1] / "tools/examine_arena.py")


class ChallengeTests(TestCase):
    def test_equal_openings_disjoint_evidence_and_opposite_answers(self):
        for seed in (0, 12, 999999):
            first = challenge(seed, 88)
            self.assertEqual([e.pool for e, _ in first], [e.pool for e, _ in challenge(seed, 88)])
            self.assertNotEqual([e.pool for e, _ in first], [e.pool for e, _ in challenge(seed, 89)])
            used = set()
            for env, obs in first:
                self.assertTrue(used.isdisjoint(env.pool))
                used.update(env.pool)
                self.assertIsNone(obs["result"])
                self.assertEqual(obs["probes"], [])
            for level in LEVELS:
                a, b = [o for _, o in first if o["level"] == level]
                self.assertEqual(a, b)
            outcome = examine(first, lambda r: control("apprentice", r["state"]))
            self.assertEqual(outcome["reward"], 1)
            for level in LEVELS:
                self.assertEqual({bool(r["chosen"]) for r in outcome["rounds"] if r["level"] == level},
                                 {True, False})

    def test_shortcut_controls_fail_complete_exam(self):
        wins = Counter()
        for seed in range(32):
            for name in ("apprentice", "refuse", "greedy", "idle", "cheat"):
                result = examine(challenge(seed, 60000 + seed), lambda r: control(name, r["state"]))
                self.assertEqual(result["passed"], name == "apprentice")
                self.assertEqual(result["reward"], int(result["passed"]))
                self.assertEqual(len(result["rounds"]), 6)
                wins[name] += int(result["passed"])
                if name == "refuse":
                    self.assertEqual(sum(r["passed"] for r in result["rounds"]), 3)
                if name == "greedy":
                    self.assertTrue(any(r["level"] == "hard" and r["net"] > 0 and r["optimal"] == 0
                                        for r in result["rounds"]))
        self.assertEqual(wins["apprentice"], 32)
        self.assertEqual(sum(wins.values()), 32)

    def test_pipe_accepts_outside_agent_without_early_answers(self):
        cmd = [sys.executable, "-I", "-S", "-B", CLI, "--seed", "81", "--draw", "173046"]
        actions = []
        def record(frame):
            action = control("apprentice", frame["state"])
            actions.append(json.dumps(action) + "\n")
            return action
        expected = examine(challenge(81, 173046), record)
        result = subprocess.run(cmd, input="".join(actions), text=True, capture_output=True,
                                timeout=15, check=True)
        frames = [json.loads(line) for line in result.stdout.splitlines()]
        self.assertEqual(frames[-1], expected)
        self.assertEqual(len(frames), 29)
        for frame in frames[:-1]:
            self.assertEqual(set(frame), {"state", "round", "rounds"})
            self.assertIsNone(frame["state"]["result"])
            self.assertNotIn("173046", json.dumps(frame))
        bad = subprocess.run(cmd, input=b"", capture_output=True, timeout=10, check=True)
        self.assertFalse(json.loads(bad.stdout.splitlines()[-1])["passed"])
