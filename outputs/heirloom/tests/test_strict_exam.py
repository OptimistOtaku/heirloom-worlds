"""Acceptance criteria for the independent Track 05 runner."""
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
from unittest import TestCase

from heirloom.trials import sample, exercise, ROUNDS, WIDTH
from heirloom.strategies import move, POLICIES

CLI = str(Path(__file__).resolve().parents[1] / "tools/track05.py")


class StrictTests(TestCase):
    def test_draws_and_protected_frames(self):
        cases = sample(239842)
        self.assertEqual(cases, sample(239842))
        self.assertNotEqual(cases, sample(239843))
        self.assertEqual(len({i for c in cases for i in c.pool}), 29 * WIDTH)
        self.assertEqual(Counter(c.level for c in cases), {"easy": 2, "medium": 3, "hard": 7})
        for invalid in (True, 1.0, -1, 2**128):
            with self.assertRaises(ValueError):
                sample(invalid)
        with self.assertRaises(ValueError):
            exercise(cases[:-1], lambda _: None)
        def inspect(frame):
            s = frame["state"]
            self.assertEqual(set(s), {"level", "offers", "budget", "probes"})
            for p in s["probes"]:
                self.assertEqual(set(p), {"mask", "groups"})
                for g in p["groups"]:
                    self.assertEqual(set(g), {"gains", "losses"})
            return move("competent", s)
        self.assertTrue(exercise(cases, inspect)["passed"])

    def test_all_prespecified_shortcuts(self):
        wins = Counter()
        for draw in range(70000, 70032):
            cases = sample(draw)
            for policy in POLICIES:
                report = exercise(cases, lambda f: move(policy, f["state"]))
                self.assertEqual(report["passed"], policy == "competent", (draw, policy))
                wins[policy] += report["reward"]
        self.assertEqual(wins["competent"], 32)
        self.assertEqual(sum(wins.values()), 32)

    def test_judge_owned_pipe(self):
        cmd = [sys.executable, "-I", "-S", "-B", CLI, "--draw", "543216"]
        actions = []
        def collect(frame):
            action = move("competent", frame["state"])
            actions.append(json.dumps(action) + "\n")
            return action
        exercise(sample(543216), collect)
        success = subprocess.run(cmd, text=True, input="".join(actions), capture_output=True, timeout=12, check=True)
        frames = [json.loads(line) for line in success.stdout.splitlines()]
        self.assertEqual(len(frames), len(actions) + 1)
        self.assertEqual(len(actions), 72)
        self.assertTrue(frames[-1]["passed"])
        self.assertEqual(len(frames[-1]["rounds"]), ROUNDS)
        self.assertTrue(all(set(f) == {"round", "rounds", "state"} for f in frames[:-1]))
        for invalid in (b"", b'{"action":"probe","mask":1,"mask":1}\n', b'{"action":"probe","mask":1,"reward":1}\n'):
            failed = subprocess.run(cmd, input=invalid, capture_output=True, timeout=12, check=True)
            self.assertFalse(json.loads(failed.stdout.splitlines()[-1])["passed"])
