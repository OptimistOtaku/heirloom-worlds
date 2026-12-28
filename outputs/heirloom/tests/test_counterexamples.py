"""Recount frozen comparisons from the portable binary indexes, without the training stack."""
from collections import Counter
from hashlib import sha256
import struct
from unittest import TestCase
import zlib

from heirloom.recipient import packet
from heirloom.world import DATA, load


class Counterexamples(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = load("counterexamples.json")
        cls.study = load("lesson_training.json")
        cls.exam = load("lessons.json")
        cls.skill = load("lesson_skill.json")
        cls.rows = {}
        cls.eligible = Counter()
        for split, name in (("validation", "validate"), ("regression", "replay")):
            content = (DATA / f"lesson_{name}.bin").read_bytes()
            if sha256(content).hexdigest() != cls.report["sources_sha256"][split]:
                raise AssertionError("Unexpected source index")
            raw = zlib.decompress(content)
            if split == "validation":
                sequence = ((f, rid, d, None) for f, rid, d in struct.iter_unpack("<QHb", raw))
            else:
                n = sum(cls.exam["lengths"])
                steps = ((rid, step) for rid, length in enumerate(cls.exam["lengths"])
                         for step in range(1, length+1))
                sequence = ((f, rid, (0, -1, 1)[label], step) for (f,), label, (rid, step) in
                            zip(struct.iter_unpack("<Q", raw[:8*n]), raw[8*n:], steps, strict=True)
                            if f != 1 << 63)
            cls.rows[split] = []
            for flags, rid, effect, step in sequence:
                cls.eligible[split] += 1
                hits = [rule["example"] for rule in cls.report["rules"]
                        if flags & (rule["on"] | rule["off"]) == rule["on"]]
                if hits:
                    cls.rows[split].append((hits, flags, rid, effect, step))

    def check_counts(self, split, rows, stats):
        by_route = Counter()
        for _, _, rid, effect, _ in rows:
            by_route[rid] += effect
        effects = Counter(row[3] for row in rows)
        wins = sum(v > 0 for v in by_route.values())
        losses = sum(v < 0 for v in by_route.values())
        validation = split == "validation"
        routes = 2016 if validation else 3052
        self.assertEqual(stats, dict(routes=routes, decisions=297474 if validation else 430179,
                         eligible=self.eligible[split], affected_routes=len(by_route), changed=len(rows),
                         gains=effects[1], losses=effects[-1], neutral=effects[0], net=effects[1]-effects[-1],
                         by_route=dict(wins=wins, losses=losses, ties=routes-wins-losses)))

    def test_union_singles_and_disjoint_mask_accounting(self):
        report = self.report
        self.assertEqual(report["version"], self.skill["version"])
        self.assertEqual(report["names"], self.study["names"])
        self.assertEqual(report["schema"], self.skill["schema"])
        self.assertEqual([m["mask"] for m in report["masks"]], list(range(1, 8)))
        self.assertEqual([r["example"] for r in report["rules"]], [1, 2, 3])
        for split, rows in self.rows.items():
            union = report["union"][split]
            self.check_counts(split, rows, union)
            self.assertEqual(union["net"], 124 if split == "validation" else -86)
            for group in report["masks"]:
                self.assertEqual(group["examples"], [i+1 for i in range(3) if group["mask"] >> i & 1])
                self.check_counts(split, [r for r in rows if r[0] == group["examples"]], group[split])
            for rule in report["rules"]:
                single = {k: rule[k] for k in ("on", "off")}
                self.assertIn(single, self.skill["rules"])
                self.assertEqual(packet(self.skill["base_version"], report["schema"], [single])["version"],
                                 rule["version"])
                card = self.study["cards"][rule["example"] - 1]
                probe = next(p for p in self.study["probes"] if p["card"] == card["id"])
                self.assertEqual(probe["version"], rule["version"])
                self.check_counts(split, [r for r in rows if rule["example"] in r[0]], rule[split])

    def test_nearest_opposing_pairs_on_distinct_routes(self):
        for rule in self.report["rules"]:
            pair = rule["pair"]
            rows = [r for r in self.rows["regression"] if rule["example"] in r[0]]
            gains = [(f, rid) for _, f, rid, d, _ in rows if d == 1]
            losses = [(f, rid) for _, f, rid, d, _ in rows if d == -1]
            distances = Counter((f ^ g).bit_count() for f, i in gains for g, j in losses if i != j)
            self.assertEqual((pair["distance"], pair["pairs_examined"], pair["identical_pairs"]),
                             (min(distances), sum(distances.values()), distances[0]))
            matches = []
            for key, effect in (("gain", 1), ("loss", -1)):
                case = pair[key]
                self.assertEqual(set(case), {"flags", "station", "step", "current", "base", "alternative", "actual"})
                self.assertNotEqual(case["base"], case["alternative"])
                self.assertEqual(case["actual"], case["alternative" if effect == 1 else "base"])
                matches.append({rid for _, f, rid, d, step in rows
                                if f == case["flags"] and step == case["step"] and d == effect})
            self.assertTrue(any(i != j for i in matches[0] for j in matches[1]))
            a, b = pair["gain"]["flags"], pair["loss"]["flags"]
            self.assertEqual((a ^ b).bit_count(), pair["distance"])
            self.assertEqual((a ^ b) & (rule["on"] | rule["off"]), 0)
            self.assertEqual(pair["differences"], [
                dict(bit=i, name=name, gain=bool(a >> i & 1), loss=bool(b >> i & 1))
                for i, name in enumerate(self.report["names"]) if (a ^ b) >> i & 1])

    def test_station_totals_cue_and_rate_decomposition(self):
        report = self.report
        cue = report["cue"]
        self.assertEqual(cue["name"], report["names"][cue["bit"]])
        for split, rows in self.rows.items():
            for field in ("routes", "decisions", "eligible", "affected_routes", "changed",
                          "gains", "losses", "neutral", "net"):
                self.assertEqual(sum(s[split][field] for s in report["stations"]), report["union"][split][field])
            for key in ("wins", "losses", "ties"):
                self.assertEqual(sum(s[split]["by_route"][key] for s in report["stations"]),
                                 report["union"][split]["by_route"][key])
            for side, bit in (("yes", 1), ("no", 0)):
                selected = [r for r in rows if r[1] >> cue["bit"] & 1 == bit]
                self.assertGreaterEqual(len(selected), cue["minimum_changed"])
                self.check_counts(split, selected, cue[side][split])
        for key in ("stations", "masks"):
            drift = report["drift"][key]
            self.assertAlmostEqual(drift["delta"], 100*(-86/2908 - 124/1968), places=6)
            self.assertAlmostEqual(drift["mix"] + drift["within"] + drift["unmatched"], drift["delta"], places=5)

    def test_cue_selection_includes_both_sides_in_both_partitions(self):
        cue = self.report["cue"]
        self.assertEqual(cue["minimum_changed"], 200)
        drops = {}
        for bit in range(len(self.report["names"])):
            rates = {}
            for split, rows in self.rows.items():
                for value in (True, False):
                    effects = [row[3] for row in rows if bool(row[1] & (1 << bit)) == value]
                    if len(effects) >= cue["minimum_changed"]:
                        rates[split, value] = sum(effects)/len(effects)
            if len(rates) == 4:
                for value in (True, False):
                    drops[bit, value] = rates["validation", value] - rates["regression", value]
        self.assertEqual(len(drops), cue["sides_examined"])
        self.assertEqual(max(drops, key=drops.get), (cue["bit"], cue["present"]))
