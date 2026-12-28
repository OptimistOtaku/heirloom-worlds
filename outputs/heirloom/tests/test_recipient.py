"""Correction wire format, process boundary and deterministic selection."""
import json
import struct
import subprocess
import sys
import unittest
from unittest.mock import patch

from heirloom import recipient
from heirloom.skill import version
from heirloom.world import load


class RecipientTests(unittest.TestCase):
    def setUp(self):
        self.base = load("search_skill.json")["version"]
        self.schema = "abcdef0123456789"
        self.skill = recipient.packet(self.base, self.schema, [{"on": 1, "off": 2}])

    def choose(self, skill, rows):
        return recipient.run(skill, rows, base_version=self.base, schema=self.schema)

    def test_mask_semantics_and_revocation_on_search_gallery(self):
        # Protocol exercise only. Encode three available observations and
        # a permitted pair without consulting the recorded answer.
        def code(stop):
            return 26 * (ord(stop[0]) - ord("A")) + ord(stop[1]) - ord("A")

        rows = bytearray()
        single = bytearray()
        combined = bytearray()
        for case in load("search.json")["cases"]:
            baseline = case["proposal"]
            other = next((s for s in case["shortlist"] if s != baseline), baseline)
            flags = int(case["remaining"] >= 2) | (case["expanded"] << 1) | (case["ask"] << 63)
            rows.extend(struct.pack("<QHH", flags, code(baseline), code(other)))
            single.append(case["remaining"] >= 2 and not case["expanded"] and baseline != other)
            combined.append(single[-1] or (case["ask"] and baseline != other))
        self.assertTrue(0 < sum(single) < sum(combined))
        both = recipient.packet(self.base, self.schema, self.skill["rules"] + [{"on": 1 << 63, "off": 0}])
        revoked = recipient.packet(self.base, self.schema, [])
        self.assertEqual(self.choose(self.skill, bytes(rows)), single)
        self.assertEqual(self.choose(both, bytes(rows)), combined)
        self.assertEqual(self.choose(revoked, bytes(rows)), bytes(len(single)))
        self.assertEqual(self.choose(self.skill, bytes(rows)), single)

    def test_equal_codes_cannot_switch_even_if_a_rule_matches(self):
        absent = recipient.packet(self.base, self.schema, [{"on": 0, "off": 1 << 63}])
        rows = struct.pack("<QHH", 0, 675, 675) + struct.pack("<QHH", 0, 675, 0)
        self.assertEqual(self.choose(absent, rows), b"\x00\x01")

    def test_packet_is_detached_and_matches_standard_revision(self):
        rules = [{"on": 1, "off": 2}]
        skill = recipient.packet(self.base, self.schema, rules)
        rules[0]["off"] = 0
        self.assertEqual(skill, self.skill)
        self.assertEqual(skill["version"], version(skill))

    def test_reject_invalid_masks_and_noncanonical_rules_even_when_rehashed(self):
        a = {"on": 1, "off": 0}
        b = {"on": 2, "off": 0}
        for rules in (
            None, (), [None], [{}], [{"on": 1}], [dict(a, action="pass")],
            [dict(a, on=0)], [dict(a, off=1)], [dict(a, on=-1)], [dict(a, off=2**64)],
            [dict(a, on=True)], [dict(a, off=False)], [dict(a, on=1.0)], [dict(a, off="1")],
            [a, a], [b, a], [{"on": i, "off": 0} for i in range(1, 66)],
        ):
            with self.subTest(rules=rules), self.assertRaises(ValueError):
                skill = dict(self.skill, rules=rules)
                skill["version"] = version(skill)
                self.choose(skill, b"")

    def test_reject_stale_planner_schema_and_extra_fields(self):
        for change in ({"base_version": "0"*16}, {"schema": "0"*16},
                       {"format": "heirloom.correction/2"}, {"outcome": 0}):
            skill = {**self.skill, **change}
            skill["version"] = version(skill)
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.choose(skill, b"")
        with self.assertRaises(ValueError):
            self.choose(dict(self.skill, rules=[]), b"")
        for bad in (None, 1, "A"*16, "0"*15, "0"*17, "0"*15+"g"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                recipient.packet(bad, self.schema, [])

    def test_reject_invalid_observations(self):
        for rows in (None, bytearray(), b"x", bytes(430_180 * 12),
                     struct.pack("<QHH", 0, 676, 676), struct.pack("<QHH", 0, 0, 65535)):
            with self.assertRaises(ValueError):
                self.choose(self.skill, rows)

    def test_isolated_process_receives_only_validated_packet_and_rows(self):
        with patch.object(subprocess, "run", wraps=subprocess.run) as launch:
            self.assertEqual(self.choose(self.skill, b""), b"")
        args, kwargs = launch.call_args
        self.assertEqual(args[0][0:4], [sys.executable, "-I", "-S", "-B"])
        self.assertEqual(kwargs["env"], {})
        header, rows = kwargs["input"].split(b"\n", 1)
        self.assertEqual(json.loads(header), self.skill)
        self.assertEqual(rows, b"")
