"""Verify the frozen teaching and validation partitions without the exam or native ML."""
from hashlib import sha256
from unittest import TestCase
import zlib

from heirloom.corrections import Teacher, screen
from heirloom.world import DATA, load


class Corrections(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.study = load("lesson_training.json")
        cls.skill = load("lesson_skill.json")
        chunks = []
        for name in ("discover","validate"):
            blob = (DATA/f"lesson_{name}.bin").read_bytes()
            if sha256(blob).hexdigest()!=cls.study[name+"_sha256"]:
                raise ValueError("Modified training index")
            chunks.append(zlib.decompress(blob))
        cls.teacher = Teacher(cls.study,*chunks)

    def test_frozen_packet_relearned_using_only_demonstrated_switches(self):
        rules = []
        for card in self.study["cards"]:
            if card["actual"]==card["alternative"]["code"]:
                result = self.teacher.propose(card["flags"])
                probe = next(p for p in self.study["probes"] if p["card"]==card["id"])
                for key in ("version","discovery","validation","passed"):
                    self.assertEqual(probe[key],result[key])
                if result["passed"]:
                    rules.append(result["rule"])
        self.assertEqual(len(rules),3)
        self.assertEqual(self.teacher.packet(rules),self.skill)
        self.assertEqual(self.study["approved"],10)
        self.assertEqual(len(self.study["probes"]),128)

    def test_gate_and_overlap_counting(self):
        for p in self.study["probes"]:
            self.assertEqual(p["passed"],not screen(p["discovery"],p["validation"]))
        for key in ("discovery","validation"):
            idx = getattr(self.teacher,key)
            mask = 0
            for r in self.skill["rules"]:
                mask |= idx.select(r)
            self.assertEqual(idx.metrics(mask),self.study[key])
        self.assertFalse(screen(self.study["discovery"],self.study["validation"]))
        self.assertEqual(sum(x["decisions"] for x in self.study["splits"]),898415)
        self.assertTrue(512<=min(self.teacher.discovery.routes)<=max(self.teacher.discovery.routes)<4096)
        self.assertTrue(4096<=min(self.teacher.validation.routes)<=max(self.teacher.validation.routes)<6112)

    def test_cue_changes_scope_without_consulting_validation(self):
        flags = self.study["cards"][0]["flags"]
        automatic = self.teacher.discovery.learn(flags)
        cues = (automatic["on"]|automatic["off"])
        j = next(i for i in range(len(self.teacher.names)) if not cues>>i & 1)
        revised = self.teacher.discovery.learn(flags,j)
        self.assertNotEqual(automatic,revised)
        combined = revised["on"]|revised["off"]
        self.assertTrue(combined>>j & 1)
        self.assertEqual(combined & flags,revised["on"])
        self.assertLessEqual(combined.bit_count(),5)
