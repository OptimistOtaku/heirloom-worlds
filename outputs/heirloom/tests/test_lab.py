import unittest
from dataclasses import asdict, replace

from heirloom.compiler import compile_world, example_sources
from heirloom.engine import Shift, choices, simulate
from heirloom.lab import interview, exercise, practice, _fresh_successor


class Lab(unittest.TestCase):
    def setUp(self):
        self.world = compile_world(**example_sources())
        self.lesson = Shift(995, "west", 1020, "unavailable")
        self.package = interview(self.world, self.lesson, ["east"])["candidate"]

    def test_handbook_before_interview(self):
        self.assertEqual([x["finish"] for x in choices(self.world, 995)], [1030, 1035])
        self.assertNotIn("interview", exercise(self.world, {}))
        run = simulate(self.world, self.lesson)
        self.assertEqual([x["end"] for x in run["legs"]], [1005, 1025])
        self.assertEqual(run["metrics"]["delivered"], 1)

    def test_cross_examination(self):
        state = interview(self.world, self.lesson, [])
        self.assertEqual(len(state["remaining"]), 3)
        self.assertIsNone(state["candidate"])
        self.assertEqual(state["question"]["shift"]["response"], "confirmed")
        self.assertEqual(interview(self.world, self.lesson, ["west","east"])["candidate"]["policy"], "cutoff")
        self.assertIsNone(interview(self.world, self.lesson, ["neither"])["candidate"])
        self.assertIsNone(interview(self.world, self.lesson, ["west","west"])["candidate"])

    def test_packet_contains_no_answers_or_fixed_site(self):
        self.assertEqual(self.package["policy"], "verify")
        for text in ("west", "Maya", "1020", "unavailable", "answers"):
            self.assertNotIn(text, str(self.package))
        with self.assertRaises(ValueError):
            _fresh_successor(self.world, self.lesson, {**self.package, "policy":"cutoff"})

    def test_explicit_approval_and_invalidation(self):
        data = dict(lesson=asdict(self.lesson), answers=["east"])
        self.assertNotIn("comparison", exercise(self.world, data))
        data["approval"] = self.package["id"]
        self.assertIn("comparison", exercise(self.world, data))
        with self.assertRaises(ValueError):
            exercise({**self.world, "name": "new"}, data)

    def test_counterfactuals_and_lookup_cost(self):
        for answer, first in [("expired","west"),("confirmed","east"),
                              ("unknown","west"),("unavailable","west")]:
            shift = replace(self.lesson, response=answer)
            r = _fresh_successor(self.world, shift, self.package)
            self.assertEqual(r["first"], first)
            self.assertEqual(r["metrics"]["delivered"], 2)
            self.assertEqual(r["legs"][0]["start"], 996)
            self.assertEqual(r["events"][0]["kind"], "lookup")
            self.assertEqual(r, _fresh_successor(self.world, shift, self.package))

    def test_check_not_always_desirable(self):
        for start, first in [(965,"east"),(1005,"west")]:
            run = simulate(self.world, replace(self.lesson, start=start), self.package)
            self.assertEqual(run["first"], first)
            self.assertEqual(run["metrics"]["checks"], 0)

    def test_escalation_is_not_a_delivery(self):
        r = simulate(self.world, replace(self.lesson, start=1006), self.package)
        self.assertTrue(r["metrics"]["escalated"])
        self.assertEqual(r["metrics"]["delivered"], 0)
        self.assertEqual(r["legs"], [])

    def test_office_policy_wins(self):
        r = simulate(self.world, Shift(1075, "west", 1020, "confirmed"), self.package)
        self.assertTrue(r["metrics"]["escalated"])
        self.assertEqual(r["metrics"]["checks"], 0)

    def test_shift_matrix(self):
        self.assertEqual(len(practice(self.world, self.lesson, self.package)), 6)
        for start in range(930,1090,3):
            for place in ["east","west"]:
                for response in ["unknown","confirmed","expired","unavailable"]:
                    s = Shift(start, place, 1020, response)
                    r = simulate(self.world, s, self.package)
                    self.assertEqual(r["metrics"]["missed"], 0)
                    minutes = [e["minute"] for e in r["events"]]
                    self.assertEqual(sorted(minutes), minutes)
                    self.assertEqual(r["metrics"]["delivered"], 0 if r["metrics"]["escalated"] else 2)
