import io
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from heirloom import fi_local


class LocalEvaluationTests(unittest.TestCase):
    def setUp(self):
        counts = dict(decisions=3, baseline=1, inherited=2, gains=1, losses=0, zone_first=1)
        self.report = {"totals": counts, "routes": [counts.copy()], "cases": [
            {"actual": ["XZ"], "baseline": ["XA"], "inherited": ["XZ"], "gain": False},
        ]}
        metric = patch.object(fi_local, "local_metric", return_value=str.__eq__)
        self.addCleanup(metric.stop)
        metric.start()
        package = patch.object(fi_local, "version", return_value="unit-test")
        self.addCleanup(package.stop)
        package.start()

    def test_gallery_is_separate_from_population(self):
        result = fi_local.evaluate(self.report)
        self.assertEqual(result["scope"], "selected_cases")
        self.assertEqual(result["counts"]["decisions"], 1)
        self.assertEqual(result["counts"]["gains"], 1)
        self.assertNotIn("XZ", str(result))

    def test_full_score_includes_both_wrong_and_both_right(self):
        predictions = Mock(spec=Path)
        predictions.open.return_value = io.StringIO(
            "actual\tbaseline\tinherited\nXZ\tXA\tXZ\nXX\tXA\tXC\nXD\tXD\tXD\n"
        )
        result = fi_local.evaluate(self.report, predictions)
        self.assertEqual(result["scope"], "full_holdout")
        self.assertAlmostEqual(result["inherited_accuracy"], 2 / 3)
        self.assertAlmostEqual(result["delta_percentage_points"], 100 / 3)

    def test_freeze_both_fixed_policies(self):
        self.report["totals"]["wave1"] = 2
        self.report["routes"][0]["wave1"] = 2
        predictions = Mock(spec=Path)
        predictions.open.return_value = io.StringIO(
            "actual\tbaseline\tinherited\twave1\tzone_first\n"
            "XZ\tXA\tXZ\tXZ\tXA\nXX\tXA\tXC\tXC\tXC\nXD\tXD\tXD\tXD\tXD\n"
        )
        result = fi_local.evaluate(self.report, predictions)
        self.assertEqual(result["counts"]["wave1"], 2)
        self.assertEqual(result["counts"]["zone_first"], 1)

    def test_incomplete_predictions_fail(self):
        predictions = Mock(spec=Path)
        predictions.open.return_value = io.StringIO("actual\tbaseline\tinherited\nXZ\tXA\tXZ\n")
        with self.assertRaisesRegex(ValueError, "decisions"):
            fi_local.evaluate(self.report, predictions)

    def test_disagreeing_route_counts_fail(self):
        self.report["routes"][0]["baseline"] = 0
        with self.assertRaisesRegex(ValueError, "baseline"):
            fi_local.evaluate(self.report)
