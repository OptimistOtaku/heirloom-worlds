"""Exercise the independent audit on the four bundled Amazon regression routes."""

from hashlib import sha256
from io import BytesIO
import json
import operator
import unittest
from unittest.mock import Mock, patch

from heirloom import amazon
from tools import audit_lessons


def tsv(rows):
    return "".join("\t".join(row) + "\n" for row in rows).encode("ascii")


class LessonAuditTests(unittest.TestCase):
    def setUp(self):
        # Reuse the sample's two real policy outputs, including 25 wrong-to-wrong changes.
        self.original = [["actual", "base", "proposal", "missing", "expanded", "ask"]]
        self.rows = [["actual", "base", "inherited", "revoked"]]
        self.choices = []
        skill = amazon.train()["packet"]
        for route in amazon.dataset()["routes"][amazon.SPLIT:]:
            remaining = {row[4][0] for row in route["decisions"]}
            for row in route["decisions"]:
                actual = row[4][0]
                shortlist = {option[0] for option in row[2:4] if option}
                base = amazon.infer(row, 0)[0]
                inherited = amazon.infer(row, skill["add_seconds"])[0]
                self.choices.append((actual, shortlist, remaining.copy()))
                remaining.remove(actual)
                self.original.append([actual, base, base, str(int(actual not in shortlist)), "0", "0"])
                self.rows.append([actual, base, inherited, base])
        digest = sha256(tsv(self.original)).hexdigest()
        self.search = dict(version=skill["version"], predictions_sha256=digest,
                           totals=dict(decisions=587, proposal=386))
        self.packet = dict(base_version=skill["version"])
        self.packet["version"] = audit_lessons.packet_version(self.packet)
        self.report = dict(**self.packet, base_predictions_sha256=digest,
                           predictions_sha256=sha256(tsv(self.rows)).hexdigest(),
                           totals=dict(decisions=587, base=386, inherited=431, revoked=386, gains=46,
                                       losses=1, changed=72, restored=587),
                           by_route=dict(wins=4, ties=0, losses=0))

    def audit(self, matches=operator.eq):
        with patch.object(audit_lessons, "POPULATION", (587, 4)), \
                patch.object(audit_lessons, "version", return_value="unit-test"):
            return audit_lessons.audit(
                json.dumps(self.search).encode(), json.dumps(self.report).encode(),
                json.dumps(self.packet).encode(), tsv(self.original), tsv(self.rows),
                self.choices, matches)

    def score(self):
        return audit_lessons.score(BytesIO(tsv(self.original)), BytesIO(tsv(self.rows)),
                                   self.choices, operator.eq)

    def test_all_three_columns_scored_on_every_decision(self):
        metric = Mock(side_effect=operator.eq)
        result = self.audit(metric)
        self.assertEqual(result["counts"], self.report["totals"])
        self.assertEqual(result["by_route"], self.report["by_route"])
        self.assertEqual(result["comparisons"], 1761)
        self.assertEqual(metric.call_count, 1761)
        for name, data in (("search", self.search), ("lessons", self.report), ("skill", self.packet)):
            self.assertEqual(result[name + "_sha256"], sha256(json.dumps(data).encode()).hexdigest())

    def test_route_subtotals_reset_between_routes(self):
        # Reverse the two policies for route one and leave route two unchanged.
        first, second = (len(r["decisions"]) for r in amazon.dataset()["routes"][9:11])
        for i in range(1, first + 1):
            actual, base, inherited, _ = self.rows[i]
            self.original[i][1:3] = [inherited, inherited]
            self.rows[i] = [actual, inherited, base, inherited]
        for row in self.rows[first + 1:first + second + 1]:
            row[2] = row[1]
        self.assertEqual(self.score()[1], dict(wins=2, ties=1, losses=1))

    def test_equal_scores_do_not_prove_revocation(self):
        row = next(row for row in self.rows[1:] if len(set(row)) == 3)
        row[3] = row[2]
        with self.assertRaisesRegex(ValueError, "Revocation"):
            self.score()

    def test_expansion_does_not_authorize_a_new_outside_choice(self):
        actual, shortlist, _ = self.choices[0]
        self.assertNotIn(actual, shortlist)
        self.original[1][4] = "1"
        self.rows[1][2] = actual
        with self.assertRaisesRegex(ValueError, "outside the shortlist"):
            self.score()
        # A previously chosen outside proposal can stand after inheritance.
        self.original[1][2] = actual
        self.rows[1][1:] = [actual] * 3
        self.assertEqual(self.score()[0]["restored"], 587)

    def test_baseline_is_the_search_proposal(self):
        self.original[1][2] = self.original[1][0]
        self.original[1][4] = "1"
        with self.assertRaisesRegex(ValueError, "search proposal"):
            self.score()

    def test_expanded_search_is_out_of_scope_even_for_shortlisted_stops(self):
        i = next(i for i,row in enumerate(self.rows[1:],1) if row[1]!=row[2])
        self.original[i][4] = "1"
        with self.assertRaisesRegex(ValueError,"changed an expanded search"):
            self.score()

    def test_source_checked_even_if_files_agree(self):
        self.original[1][0] = self.rows[1][0] = self.rows[1][1]
        with self.assertRaisesRegex(ValueError, "Historical"):
            self.score()

    def test_population_and_schema_enforced(self):
        self.rows.pop()
        with self.assertRaises(ValueError):
            self.score()
        self.rows[0].reverse()
        with self.assertRaisesRegex(ValueError, "columns"):
            self.score()

    def test_checks_digests_before_scoring(self):
        self.rows[1][2] = self.rows[1][0]
        with self.assertRaisesRegex(ValueError, "Lesson prediction digest"):
            self.audit()
        self.original.pop()
        with self.assertRaisesRegex(ValueError, "Search prediction digest"):
            self.audit()

    def test_packet_revision_and_dependency(self):
        self.packet["base_version"] = "stale"
        with self.assertRaisesRegex(ValueError, "Lesson packet version"):
            self.audit()
        self.report["version"] = self.packet["version"] = audit_lessons.packet_version(self.packet)
        with self.assertRaisesRegex(ValueError, "Search version"):
            self.audit()

    def test_rejects_incorrect_counts_even_at_unchanged_accuracy(self):
        for group, key, bad in (("totals", "losses", True), ("totals", "changed", 47),
                                ("totals", "restored", 586), ("by_route", "wins", 3)):
            with self.subTest(key=key), patch.dict(self.report[group], {key: bad}):
                with self.assertRaisesRegex(ValueError, key):
                    self.audit()

    def test_frozen_search_is_available_offline(self):
        report = audit_lessons.frozen_search(audit_lessons.ROOT / "data")
        self.assertEqual(json.loads(report)["totals"]["proposal"], 345080)
