"""Reproduce the frozen reversal and control totals in any checkout."""
from hashlib import sha256
from unittest import TestCase
from unittest.mock import patch

from heirloom.lesson_exam import Exam
from heirloom.world import DATA, load


class ExamTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = load("lessons.json")
        cls.packet = load("lesson_skill.json")
        cls.exam = Exam((DATA/"lesson_replay.bin").read_bytes(),cls.report["lengths"],
                        cls.packet["base_version"],cls.packet["schema"])

    def test_full_replay_and_verified_exact_restoration(self):
        branch, switched = self.exam.compare(self.packet)
        result, choices = self.exam.revoke(branch)
        self.assertEqual(choices,bytes(430179))
        self.assertEqual(sum(switched),2908)
        self.assertEqual(result["totals"]["inherited"]-result["totals"]["base"],-86)
        for key,value in result.items():
            self.assertEqual(value,self.report[key])
        audit = load("lesson_receipt.json")
        self.assertEqual(audit["counts"],result["totals"])
        self.assertEqual(audit["by_route"],result["by_route"])
        self.assertEqual(audit["comparisons"],1290537)
        self.assertEqual(sha256((DATA/"lessons.json").read_bytes()).hexdigest(),audit["lessons_sha256"])

    def test_revocation_checks_choices_before_counting(self):
        with patch.object(self.exam,"run",return_value=b"\1"+bytes(430178)):
            with self.assertRaisesRegex(ValueError,"Revocation"):
                self.exam.revoke(self.report)
            with self.assertRaisesRegex(ValueError,"Baseline"):
                self.exam.compare(self.packet)

    def test_observations_separate_from_outcomes(self):
        self.assertEqual(len(self.exam.observations),430179*12)
        before = self.exam.run(self.packet)
        with patch.object(self.exam,"labels",None):
            self.assertEqual(self.exam.run(self.packet),before)
