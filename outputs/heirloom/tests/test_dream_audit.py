"""Exercise the verifier with recorded gallery decisions and existing policy outputs."""

from hashlib import sha256
import json
import unittest
from unittest.mock import patch

from tools import audit_dream


class DreamAuditTests(unittest.TestCase):
    def setUp(self):
        report = json.loads((audit_dream.ROOT / "data/full_report.json").read_bytes())
        cases = report["cases"][:2]
        old = ["actual\tbaseline\tinherited\twave1\tzone_first"]
        new = ["actual\tbase\tinherited\trevoked"]
        for case in cases:
            actual, nearest, base = (case[key][0] for key in ("actual", "baseline", "inherited"))
            old.append(f"{actual}\t{nearest}\t{base}\t\t")
            new.append(f"{actual}\t{base}\t{nearest}\t{base}")
        self.original = "\n".join(old).encode()
        self.rows = new
        digest = sha256(self.original).hexdigest()
        self.report = dict(version=report["version"], predictions_sha256=digest,
                           totals=dict(decisions=2, inherited=1))
        self.dream = dict(base_version=report["version"], base_predictions_sha256=digest,
                          totals=dict(decisions=2, base=1, inherited=1, revoked=1,
                                      changed=2, gains=1, losses=1))

    def audit(self):
        predictions = "\n".join(self.rows).encode()
        self.dream["predictions_sha256"] = sha256(predictions).hexdigest()
        with patch.object(audit_dream, "version", return_value="unit-test"):
            return audit_dream.audit(json.dumps(self.report).encode(), json.dumps(self.dream).encode(),
                                     self.original, predictions, str.__eq__)

    def test_paired_changes(self):
        result = self.audit()
        self.assertEqual(result["counts"], self.dream["totals"])
        self.assertEqual(result["comparisons"], 6)

    def test_revocation_must_restore_the_code(self):
        actual, base, inherited, _ = self.rows[1].split("\t")
        self.rows[1] = "\t".join([actual, base, inherited, inherited])
        with self.assertRaisesRegex(ValueError, "Revocation"):
            self.audit()

    def test_order_and_length_are_fixed(self):
        self.rows[1:] = reversed(self.rows[1:])
        with self.assertRaisesRegex(ValueError, "Historical"):
            self.audit()
        self.rows.pop(1)
        with self.assertRaises(ValueError):
            self.audit()

    def test_original_digest_required(self):
        self.original += b"\n"
        with self.assertRaisesRegex(ValueError, "digest"):
            self.audit()

    def test_check_gains_even_if_accuracy_agrees(self):
        self.dream["totals"]["gains"] = 0
        with self.assertRaisesRegex(ValueError, "gains"):
            self.audit()
