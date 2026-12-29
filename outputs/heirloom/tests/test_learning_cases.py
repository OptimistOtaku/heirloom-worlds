"""Wave 8 partition, provenance and policy-control regressions."""
from collections import Counter
from dataclasses import replace
from unittest import TestCase
from unittest.mock import patch

from heirloom.arena import read
from heirloom.learning_cases import env_for, partition, sample_split
from heirloom.strategies import POLICIES, move
from heirloom.trials import exercise, sample


class LearningCaseTests(TestCase):
    def test_route_isolation_and_source_totals(self):
        parts = [set(partition(key)) for key in ("fit", "dev", "test")]
        self.assertEqual([len(ids) for ids in parts], [3584, 2016, 3052])
        self.assertEqual(len(set.union(*parts)), sum(map(len, parts)))
        with patch("heirloom.arena.ledger", side_effect=AssertionError("Read exam ledger")):
            for split, source in (("fit", "discovery"), ("dev", "validation")):
                env, _ = sample_split(0, split)[0].open()
                self.assertEqual(set(env.routes), set(partition(split)))
                counts = Counter(d for row in env.routes.values() for mask, d in row)
                self.assertEqual(
                    dict(support=sum(counts.values()), routes=sum(map(bool, env.routes.values())),
                         gains=counts[1], losses=counts[-1], neutral=counts[0]),
                    read("lesson_training.json")[source])

    def test_public_exam_unchanged_and_practice_has_identical_contract(self):
        exam = sample_split(70000, "test")
        self.assertEqual(exam, sample(70000))
        expected = sorted((c.condition, c.level, len(c.pool)) for c in exam)
        for split in ("fit", "dev", "test"):
            cases = sample_split(70000, split)
            self.assertEqual(cases, sample_split(70000, split))
            self.assertEqual(sorted((c.condition, c.level, len(c.pool)) for c in cases), expected)
            ids = [i for case in cases for i in case.pool]
            self.assertEqual(len(ids), 928)
            self.assertEqual(len(set(ids)), 928)
            self.assertLessEqual(set(ids), set(partition(split)))
            for case in cases:
                first, initial = case.open()
                replay = env_for(case)
                self.assertEqual(replay.reset(case.level, case.seed), initial)
                for offer in initial["offers"]:
                    self.assertEqual(replay.measure(offer["mask"]), first.measure(offer["mask"]))

    def test_shortcuts_rejected_on_practice(self):
        for split in ("fit", "dev"):
            cases = sample_split(17, split)
            for policy in POLICIES:
                with self.subTest(split=split, policy=policy):
                    result = exercise(cases, lambda frame: move(policy, frame["state"]))
                    self.assertIs(result["passed"], policy == "competent")

    def test_invalid_draw_and_cross_split_pool_rejected(self):
        for split in ("fit", "dev", "test"):
            for draw in (True, 2.5, -1, 1 << 128):
                with self.assertRaises(ValueError):
                    sample_split(draw, split)
        with self.assertRaises(ValueError):
            sample_split(1, "unknown")
        case = sample_split(1, "fit")[0]
        for other in ("dev", "test"):
            mixed = replace(case, pool=case.pool[:-1] + (partition(other)[0],))
            with self.assertRaises(ValueError):
                mixed.open()
