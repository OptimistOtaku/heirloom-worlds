"""Audit invariants using recorded Dream gains and regressions."""

from hashlib import sha256
from io import BytesIO
import json
import operator
import unittest
from unittest.mock import patch

from tools import audit_search


class SearchAuditTests(unittest.TestCase):
    def setUp(self):
        cases = json.loads((audit_search.ROOT / "data/dream.json").read_bytes())["cases"]
        original = ["actual\tbase\tinherited\trevoked"]
        self.rows = ["actual\tbase\tproposal\tmissing\texpanded\task"]
        self.choices = []
        # Reuse both recorded model choices. Exercise deferral on both outcomes.
        for gain in (True, False):
            case = next(c for c in cases if c["gain"] == gain)
            actual, base, inherited = case["actual"], case["base"], case["alternate"]
            original.append(f"{actual}\t{base}\t{inherited}\t{base}")
            self.rows.append(f"{actual}\t{inherited}\t{base}\t0\t1\t1")
            self.choices.append((actual, set(case["codes"]), set(case["codes"])))
        self.original = "\n".join(original).encode("ascii")
        self.digest = sha256(self.original).hexdigest()
        self.totals = dict(decisions=2, base=1, proposal=1, missing=0, expanded=2, recovered=0,
                           rescued=0, asked=2, auto_matches=0, asked_errors=1, asked_missing=0,
                           gains=1, losses=1)

    def audit(self):
        predictions = "\n".join(self.rows).encode("ascii")
        dream = dict(predictions_sha256=self.digest, totals=dict(decisions=2, inherited=1))
        search = dict(base_predictions_sha256=self.digest, predictions_sha256=sha256(predictions).hexdigest(),
                      totals=self.totals)
        with patch.object(audit_search, "version", return_value="unit-test"):
            return audit_search.audit(json.dumps(dream).encode(), json.dumps(search).encode(),
                                      self.original, predictions, self.choices, operator.eq)

    def test_asked_predictions_are_scored_but_receive_no_automatic_credit(self):
        result = self.audit()
        self.assertEqual(result["counts"], self.totals)
        self.assertEqual(result["comparisons"], 4)

    def test_no_change_without_expansion(self):
        self.rows[1] = self.rows[1].replace("\t0\t1\t1", "\t0\t0\t1")
        with self.assertRaisesRegex(ValueError, "without expansion"):
            self.audit()

    def test_missing_flag_checked_against_shortlist(self):
        self.rows[1] = self.rows[1].replace("\t0\t1\t1", "\t1\t1\t1")
        with self.assertRaisesRegex(ValueError, "missing flag"):
            self.audit()

    def test_visited_proposal_rejected(self):
        self.choices[0][2].remove(self.rows[1].split("\t")[2])
        with self.assertRaisesRegex(ValueError, "Ineligible"):
            self.audit()

    def test_source_label_checked_even_when_both_files_agree(self):
        self.choices.reverse()
        with self.assertRaisesRegex(ValueError, "Historical"):
            self.audit()

    def test_strict_population_and_order(self):
        self.rows[1:] = reversed(self.rows[1:])
        with self.assertRaisesRegex(ValueError, "Historical"):
            self.audit()
        self.rows.pop(1)
        with self.assertRaises(ValueError):
            self.audit()

    def test_digest_precedes_scoring(self):
        self.original += b"\n"
        with self.assertRaisesRegex(ValueError, "digest"):
            self.audit()

    def test_reject_imputed_expert_success(self):
        self.totals["auto_matches"] = 2
        with self.assertRaisesRegex(ValueError, "auto_matches"):
            self.audit()

    def test_local_omission_keeps_recorded_label_eligible(self):
        folder = audit_search.ROOT.parents[1] / "work/amazon-full"
        if not (folder / "dream.tsv").exists() or not (folder / "eval/choices/index.json").exists():
            self.skipTest("Local Amazon evaluation shards required")
        with (folder / "dream.tsv").open("rb") as stream:
            header = stream.readline()
            for old, state in zip(stream, audit_search.shortlists(folder / "eval"), strict=True):
                actual, shortlist, remaining = state
                if actual not in shortlist:
                    self.assertIn(actual, remaining)
                    base = old.decode("ascii").split("\t")[2]
                    row = f"{actual}\t{base}\t{base}\t1\t0\t1"
                    predictions = BytesIO((self.rows[0] + "\n" + row).encode("ascii"))
                    result = audit_search.score(BytesIO(header + old), predictions, [state], operator.eq)
                    self.assertEqual(result["asked_missing"], 1)
                    self.assertEqual(result["recovered"], 0)
                    self.assertEqual(result["rescued"], 0)
                    return
        self.fail("Expected a historical omission")
