"""Protect draw reservation, exact scoring and the checkpoint boundary."""
from copy import deepcopy
import unittest
from unittest.mock import patch

from heirloom.arena import read
from heirloom.learning_cases import sample_split
from heirloom.learning_report import learning
from heirloom.trial_proof import describe
from tools.adapter_artifacts import ADAPTERS, check_weights, load_adapters, validate
from tools.evaluate_adapters import DEV, check_dev, digest, episode, freeze, summarize
from tools.paired_guest import public, assess
from tools.learning_diagnosis import difference


class EvaluationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = sample_split(81001, "fit")
        cls.control = read("adapters/linear.json")["logits"]

    @staticmethod
    def replay(case, actions):
        env, state = case.open()
        for move in actions:
            state = env.step(move)[0]
        record = describe(case, state)
        return dict(passed=record["passed"], reason=record["reason"],
                    chosen=record["chosen"], correct=record["optimal"])

    def test_unmasked_episodes_and_protocol_failures(self):
        runs = [episode(case, self.control, self.replay) for case in self.cases]
        summary = summarize([dict(runs={"test":runs})], "test")
        self.assertEqual(summary["correct"], 12)
        self.assertEqual(summary["actions"], 72)
        self.assertEqual(summary["passed"], 1)
        # Constant logits select the first advertised probe twice. No repair.
        invalid = episode(self.cases[0], [0.0]*8, self.replay)
        self.assertEqual(invalid["error"], "protocol")
        self.assertEqual(invalid["actions"][0], invalid["actions"][1])
        with self.assertRaisesRegex(ValueError, "Incomplete draw"):
            summarize([dict(runs={"test":runs[:-1]})], "test")

    def test_replay_disagreement_and_no_seeds_for_policy(self):
        with patch("tools.evaluate_adapters.action") as respond:
            respond.return_value = dict(action="submit", mask=0)
            with self.assertRaisesRegex(ValueError, "Replay disagrees"):
                episode(self.cases[0], self.control, lambda c,a:dict(passed=True))
            weights, state = respond.call_args.args
            self.assertEqual(weights, self.control)
            self.assertEqual(set(state), {"level","budget","offers","probes"})
            self.assertEqual(state["probes"], [])
        self.assertEqual(digest(self.cases[0]), digest(self.cases[0]))

    def test_reject_wrong_artifacts(self):
        for raw in (b"", b"not a tensor", bytes(100001)):
            with self.assertRaises(ValueError):
                check_weights(raw,"llama")

    def test_first_failure_alignment_preserves_shared_prefix(self):
        case = self.cases[0]
        bad = episode(case, [0.0]*8, self.replay)["actions"]
        good = episode(case, self.control, self.replay)["actions"]
        self.assertEqual(bad[0], good[0])
        contrast = difference(case, bad, good)
        self.assertEqual(contrast[1], -1)
        self.assertTrue(any(contrast))
        with self.assertRaises(ValueError):
            difference(case, good, good)

    def test_no_draw_on_stale_development(self):
        with patch("tools.evaluate_adapters.secrets.randbits") as draw:
            with self.assertRaisesRegex(ValueError, "Dev evidence"):
                freeze(dict(version="stale"), {})
            draw.assert_not_called()

    def test_guest_has_only_counts_and_owns_probes(self):
        openings = public(self.cases)
        self.assertTrue(all(set(frame) == {"round","offers","budget"} for frame in openings))
        orders = [[1,1] for _ in self.cases]
        frames = public(self.cases, orders)
        self.assertTrue(all(f["closed"] and len(f["counts"]) == 1 for f in frames))
        records = assess(self.cases, orders, [0]*12, self.replay)
        self.assertTrue(all(len(r["actions"]) == 2 and r["error"] == "protocol" for r in records))

    def test_learning_summary_excludes_hidden_data(self):
        view = learning()
        self.assertEqual((view["grades"], view["contrasts"], view["cases"]), (17280,2437,1152))
        for key in ("'draw':", "'draws':", "'orders':", "'probes':", "'tables':", "'logits':"):
            self.assertNotIn(key, repr(view))
        self.assertEqual(view["test"] is not None, (ADAPTERS/"test.json").exists())
        self.assertEqual(view["guest"] is not None, (ADAPTERS/"guest.json").exists())

    def test_paired_blind_coverage_and_repeat_accounting(self):
        result = learning()["test"]
        self.assertEqual(result["grades"], 32*12*5)
        counts, coverage = result["observations"], result["coverage"]
        self.assertEqual(coverage["newRounds"], counts["total"] - counts["seen_in_fit"]
                         - counts["seen_in_dev"] + coverage["both"])
        self.assertEqual((coverage["newRounds"], coverage["newTables"]), (292,285))
        self.assertEqual(set(coverage["results"]), set(result["totals"]))
        for key, row in coverage["results"].items():
            expected = (0,0,0) if key.endswith("_before") else (292,285,120)
            self.assertEqual((row["correct"], row["distinctCorrect"], row["refused"]), expected)
        self.assertEqual(learning()["guest"], dict(correct=12, grades=12))

    @unittest.skipUnless((ADAPTERS/"dev.json").is_file(), "Requires recorded GPU development outputs")
    def test_recompute_checkpoint_scores_and_dev_binding(self):
        policies, hashes = load_adapters()
        self.assertEqual(set(policies), {"linear","llama_before","llama_after","qwen_before","qwen_after"})
        dev = read("adapters/dev.json")
        self.assertEqual(len(DEV),len(dev["exams"]))
        check_dev(dev,hashes)
        for name in policies:
            self.assertEqual(dev["totals"][name],summarize(dev["exams"], name))
        for key in ("llama","qwen"):
            raw = (ADAPTERS / (key+".safetensors")).read_bytes()
            info = read("adapters/"+key+".json")
            pairs = read("training_preferences.json")["pairs"]
            for field,value in (("reload_max_error",float("nan")), ("revision","wrong")):
                with self.assertRaises(ValueError):
                    validate(dict(info,**{field:value}),raw,key,pairs)
            with self.assertRaises(ValueError):
                validate(info,raw[:-1]+bytes([raw[-1]^1]),key,pairs)
            changed = deepcopy(info)
            changed["after"]["logits"][0] += 10000
            changed["after"]["wins"] = -1
            with self.assertRaises(ValueError):
                validate(changed,raw,key,pairs)
