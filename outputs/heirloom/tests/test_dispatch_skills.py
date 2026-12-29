"""Live Dream inference against Amazon route inputs and offline reference margins."""
import unittest

from heirloom.dispatch_rank import manifest, rank
from heirloom.dispatch_skills import decide


class DispatchSkillTests(unittest.TestCase):
    def setUp(self):
        self.world = manifest(1)

    def test_offline_pair_margins(self):
        # Reference scores from tools/dream_inputs.py on evaluation route 1.
        for visited, skill, margin in [
            (["UZ"], "boundary", -1.4459906226705839),
            (["UZ", "YM"], "local", -4.501907456789278),
        ]:
            with self.subTest(visited=visited):
                result = decide(self.world, visited, rank(self.world, visited))
                self.assertEqual(result["skill"], skill)
                self.assertAlmostEqual(result["margin"], margin, places=12)
                self.assertFalse(result["switch"])

    def test_planner_generated_prefix_can_switch(self):
        visited = [self.world["depot"]]
        visited.append(rank(self.world, visited)[0]["code"])
        ranked = rank(self.world, visited)
        result = decide(self.world, visited, ranked)
        self.assertEqual(result["skill"], "local")
        self.assertTrue(result["switch"])
        self.assertAlmostEqual(result["margin"], 1.6404897252622423, places=12)

    def test_no_third_candidate_and_forced_departure(self):
        visited = [self.world["depot"]]
        remaining = sorted(self.world["stops"].keys() - set(visited))
        visited.extend(remaining[:-2])
        ranked = rank(self.world, visited)
        result = decide(self.world, visited, ranked)
        self.assertEqual(result["skill"], "boundary")
        self.assertAlmostEqual(result["margin"], -2.103716963297751, places=12)
        self.assertFalse(result["switch"])
        visited.append(ranked[0]["code"])
        self.assertEqual(decide(self.world, visited, rank(self.world, visited)),
                         dict(skill=None, switch=False, margin=0.0))
