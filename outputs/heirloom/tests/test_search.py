"""Outcome isolation, frozen branch parity and the optional human review queue."""
from copy import deepcopy
from unittest import TestCase
from unittest.mock import patch

from heirloom import search


class SearchTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lab = search.study()
        cls.result = cls.lab.results()

    def test_frozen_counts_and_queue(self):
        t = self.result["totals"]
        self.assertEqual((t["decisions"],t["base"],t["proposal"]),(430179,344933,345080))
        self.assertEqual((t["missing"],t["recovered"],t["rescued"]),(9895,8213,336))
        self.assertEqual((t["gains"],t["losses"]),(336,189))
        self.assertEqual(t["asked_errors"],15894)
        self.assertEqual(t["asked"],21898)
        self.assertEqual(sum(self.result["by_route"].values()),3052)
        self.assertEqual(self.result["receipt"]["comparisons"],860358)
        self.assertEqual([b["asked"] for b in self.result["budgets"]],[0,4256,21898,43127,85804])
        for row in self.result["budgets"]:
            self.assertEqual(row["auto_matches"]+row["asked"]-row["asked_errors"],t["proposal"])
        for bins in self.result["reliability"].values():
            self.assertEqual(sum(r["decisions"] for r in bins),430179)

    def test_replay_and_separate_reveal(self):
        cases = self.result["cases"]
        self.assertEqual(len(cases),28)
        self.assertEqual(len(set(c["id"] for c in cases)),len(cases))
        for c in cases:
            self.assertFalse({"actual","missing","kind","inputs"}.intersection(c))
            answer = self.lab.reveal(c["id"])
            self.assertEqual(answer["missing"],answer["actual"] not in c["shortlist"])
            self.assertIn(answer["actual"],{r["code"] for r in c["options"]})
            if c["expanded"]:
                self.assertNotIn(c["challenger"],c["shortlist"])
                self.assertIn(c["proposal"],(c["challenger"],c["base"]))
            else:
                self.assertEqual(c["proposal"],c["base"])

    def test_modified_policy_and_receipt_block_serving(self):
        modified = deepcopy(self.lab.bundle)
        modified["expand_threshold"] = 0
        with self.assertRaises(ValueError):
            search.Policy(modified)
        with patch.object(search,"digest",return_value="stale"):
            with self.assertRaises(ValueError):
                search.Study()

    def test_clean_clone_retains_gallery(self):
        with patch.object(search,"QUEUE",search.DATA/"missing-index"):
            data = self.lab.results()
        self.assertFalse(data["full_queue"])
        self.assertEqual(data["cases"],self.result["cases"])

    def test_no_automatic_claim_of_hosted_acceptance(self):
        with patch.object(search,"ACCEPTANCE",search.DATA/"absent"):
            self.assertIsNone(self.lab.accepted_trace())
        with patch.object(search,"ACCEPTANCE",search.DATA/"search_receipt.json"):
            self.assertIsNone(self.lab.accepted_trace())
        if search.ACCEPTANCE.exists():
            self.assertRegex(self.lab.accepted_trace(),r"^[0-9a-f]{32}$")

    def test_question_order_never_uses_outcome(self):
        if not search.QUEUE.exists():
            self.skipTest("Optional review index unavailable")
        self.assertTrue(self.result["full_queue"])
        for b in self.result["budgets"][1:]:
            page = self.lab.page(b["budget"],0)
            end = self.lab.page(b["budget"],(b["asked"]-1)//search.PAGE*search.PAGE)
            self.assertEqual(end["offset"]+len(end["cases"]),b["asked"])
            cases = page["cases"]+end["cases"]
            self.assertEqual(cases,sorted(cases,key=lambda r:(-r["risk"],r["id"])))
            for c in cases:
                self.assertGreaterEqual(c["risk"],b["threshold"])
                self.assertNotIn("actual",c)
                truth = self.lab.reveal(c["id"])
                self.assertIn(truth["actual"],{o["code"] for o in c["options"]})
        for offset in (-1,5,999999):
            with self.assertRaises(ValueError):
                self.lab.page(5,offset)
