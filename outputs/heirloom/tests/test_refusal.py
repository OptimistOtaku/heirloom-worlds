"""The handover screen must run without loading a single exam outcome."""
import copy
import json
from unittest import TestCase
from unittest.mock import patch
from pathlib import Path

from heirloom.refusal import DATA,shield,Shield,training,route_noise
from heirloom.skill import version


class GuardTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.guard = shield()
        cls.packet = json.loads((DATA/"lesson_skill.json").read_bytes())

    def test_train_only_bound_for_union_and_singles(self):
        real = Path.read_bytes
        reads = []
        def read(path):
            reads.append(path.name)
            return real(path)
        with patch.object(Path,"read_bytes",read):
            teacher,_ = training()
            choice = Shield(teacher,self.guard.fit).filter(self.packet)
        self.assertEqual(set(reads),{"lesson_training.json","lesson_discover.bin","lesson_validate.bin"})
        self.assertEqual(self.guard.fit["distinct"],85)
        self.assertEqual(choice["outcome"],"refuse")
        self.assertEqual(choice["packet"]["rules"],[])
        self.assertEqual(choice["original"]["observed"],124)
        self.assertAlmostEqual(choice["original"]["margin"],134.171,places=2)
        self.assertEqual([r["observed"] for r in choice["checks"]],[64,40,44])
        self.assertTrue(all(r["lower"]<0 for r in choice["checks"]))
        self.assertTrue(self.guard.fit["control"]["clears_margin"])

    def test_unseen_revision_or_unmapped_conditions_fail_closed(self):
        guard = self.guard
        bad = copy.deepcopy(guard.fit)
        bad["critical"] /= 10
        with self.assertRaises(ValueError):
            Shield(guard.teacher,bad)
        bad["base_version"] = "0"*16
        bad["version"] = version(bad)
        with self.assertRaises(ValueError):
            Shield(guard.teacher,bad)
        with self.assertRaises(ValueError):
            guard.filter(guard.teacher.packet([dict(on=1<<52,off=0)]))
        with self.assertRaises(ValueError):
            guard.filter(dict(self.packet,version="0"*16))
        with self.assertRaises(ValueError):
            guard.filter(guard.teacher.packet([]))

    def test_whole_route_uncertainty_is_invariant_to_record_order(self):
        from heirloom.refusal import deltas
        idx = self.guard.teacher.validation
        effects = list(deltas(idx,idx.select(self.packet["rules"][0])).values())
        self.assertEqual(sum(effects),64)
        self.assertEqual(route_noise(effects,2016),route_noise(effects[::-1],2016))
        self.assertGreater(route_noise(effects,2016),0)
