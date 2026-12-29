"""Evidence, action masking, early failures and leak-free notebook packaging."""
from hashlib import sha256
import unittest
from unittest.mock import patch

from heirloom.action_policy import ATOMS, candidates, action
from heirloom.arena import read, DATA
from heirloom.learning_cases import sample_split
from heirloom.trials import visible
from tools.collect_preferences import failed_patterns
from tools.pack_training import notebook, SOURCE
from tools.receive_training import check_source


class PreferenceTests(unittest.TestCase):
    def test_actions_are_not_filtered(self):
        env, state = sample_split(81002, "fit")[0].open()
        original = tuple(dict(candidates(visible(state))))
        self.assertIn(("submit", 0), original)
        self.assertEqual(len(original), 2 * len(state["offers"]) + 1)
        for offer in state["offers"]:
            state = env.step(dict(action="probe", mask=offer["mask"]))[0]
            self.assertEqual(tuple(dict(candidates(visible(state)))), original)
        with self.assertRaises(ValueError):
            action([float("nan")]*len(ATOMS),visible(state))

    def test_actual_failures_and_evidence(self):
        failed = failed_patterns()
        self.assertEqual(sum(failed.values()), 24)
        self.assertEqual(failed[(("probe",1),("probe",1))], 7)
        study = read("training_preferences.json")
        self.assertEqual(study["atoms"],list(ATOMS))
        self.assertEqual(study["episodes"], 17280)
        self.assertEqual(study["source"], sha256((DATA / "lesson_discover.bin").read_bytes()).hexdigest())
        pairs = study["pairs"]
        self.assertEqual(len(pairs), 2437)
        self.assertEqual(sum(n for _,n in pairs),38880)
        self.assertTrue(all(len(row)==len(ATOMS) and n>0 and any(row) for row,n in pairs))
        unique = {tuple(row) for row,_ in pairs}
        self.assertEqual(len(unique),len(pairs))
        self.assertFalse(any(tuple(-v for v in row) in unique for row in unique))

    def test_worker_embeds_only_bound_aggregates(self):
        pkt = notebook()
        self.assertEqual(pkt["metadata"]["accelerator"],"GPU")
        self.assertEqual(len(pkt["cells"]),3)
        worker, run = ("".join(c["source"]) for c in pkt["cells"][1:])
        self.assertNotIn("access_token", worker)
        self.assertNotIn("KAGGLE_KEY", worker)
        self.assertNotIn("lesson_replay", worker)
        compile(worker,"worker","exec")
        captured = []
        exec(compile(run,"training","exec"), {"main":lambda a,b:captured.append((a,b))})
        self.assertEqual(captured,[((DATA/"training_preferences.json").read_bytes(),SOURCE)])
        self.assertEqual(sha256(captured[0][0]).hexdigest(),SOURCE)

    def test_reject_edited_training_worker_and_extra_cells(self):
        packet = notebook()
        worker = "".join(packet["cells"][1]["source"]).encode()
        with patch("tools.receive_training.subprocess.check_output",return_value=worker):
            self.assertEqual(check_source(packet, "97fdace"), sha256(worker).hexdigest())
            packet["cells"].append(packet["cells"][-1])
            with self.assertRaises(ValueError):
                check_source(packet, "97fdace")
            packet["cells"].pop()
            packet["cells"][1]["source"].append("# modification")
            with self.assertRaises(ValueError):
                check_source(packet, "97fdace")
