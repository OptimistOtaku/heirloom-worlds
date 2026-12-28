"""End-to-end tests using real paired decisions and verified artifacts only."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import unittest
from unittest.mock import patch

from heirloom import dream


class DreamTests(unittest.TestCase):
    def setUp(self):
        self.lab = dream.Lab(capacity=2)
        self.data = self.lab.open()
        self.initial = self.data["session"]

    def change(self, state, action="inherit", skill="all", **kw):
        req = dict(id=state["id"],revision=state["revision"],version=self.data["version"],
                   action=action,skill=skill)
        return self.lab.change({**req,**kw})

    def test_revoke_restores_every_original_choice(self):
        self.assertEqual(self.initial["active"],[])
        all_on = self.change(self.initial)
        restored = self.change(all_on,"revoke")
        self.assertEqual(all_on["matches"],344933)
        self.assertEqual(all_on["changed"],50450)
        self.assertEqual(restored["matches"],328215)
        self.assertEqual(restored["restored"],50450)
        self.assertEqual(restored["cases"],self.initial["cases"])
        self.assertEqual(restored["impact"],self.initial["impact"])
        self.assertEqual(restored["changed"],0)
        for before,after in zip(self.initial["cases"],all_on["cases"],strict=True):
            self.assertEqual(before["chosen"],before["base"])
            self.assertEqual(after["chosen"],after["alternate"])
            self.assertEqual(after["gain"],after["actual"]==after["chosen"])
            self.assertNotIn("observation",after)
        self.assertEqual({(c["skill"],c["gain"]) for c in restored["cases"]},
                         {(name,gain) for name in dream.SKILLS for gain in (False,True)})

    def test_disjoint_scopes_and_session_isolation(self):
        other = self.lab.open()["session"]
        local = self.change(self.initial,skill="local")
        both = self.change(local)
        boundary = self.change(both,"revoke","local")
        self.assertEqual(local["matches"],342451)
        self.assertEqual(boundary["matches"],330697)
        self.assertEqual(boundary["restored"],40034)
        self.assertEqual(boundary["active"],["boundary"])
        self.assertEqual(self.change(other,skill="boundary")["cases"],boundary["cases"])
        self.assertEqual(self.change(boundary,"revoke")["restored"],10416)
        self.assertEqual(self.initial["history"],[])
        self.assertEqual(len(both["history"]),2)

    def test_all_misses_and_excluded_targets(self):
        full = self.change(self.initial)
        atlas = self.data["atlas"]
        self.assertEqual(full["impact"]["close"]["chosen"],19307)
        wins = 0
        for row in atlas["categories"]:
            group = full["impact"][row["id"]]
            self.assertEqual(group["base"],0)
            if row["kind"]=="missing":
                self.assertEqual(group["inherited"],0)
            wins += group["inherited"]
        self.assertEqual(wins,28251)
        for group in full["impact"].values():
            self.assertEqual(group["base"]+group["gains"]-group["losses"],group["chosen"])

    def test_stale_requests_cannot_regrant(self):
        inherited = self.change(self.initial)
        self.change(inherited,"revoke")
        for args in (dict(),dict(revision=True),dict(revision=2,version="stale"),
                     dict(revision=2,skill="unknown"),dict(revision=2,id="")):
            with self.assertRaises(ValueError):
                self.change(self.initial,**args)
        with self.assertRaises(ValueError):
            self.change(inherited,"revoke")
        self.lab.open()
        self.lab.open()
        with self.assertRaises(ValueError):
            self.change(self.initial,revision=2)

    def test_only_one_concurrent_change_commits(self):
        def attempt(scope):
            try:
                return self.change(self.initial,skill=scope)["revision"]
            except ValueError:
                return 0
        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sorted(pool.map(attempt,dream.SKILLS)),[0,1])

    def test_blind_review_uses_only_real_training_choices(self):
        rows = dream.load("review.json")["cards"]
        train = {r["id"] for r in dream.load("full_training.json")["routes"][:128]}
        test = {r["id"] for r in dream.load("full_report.json")["routes"]}
        self.assertEqual(len(rows),6)
        self.assertFalse({c["route"] for c in rows} & test)
        self.assertTrue({c["route"] for c in rows} <= train)
        self.assertEqual(sum(c["actual"] not in {c["base"],c["alternate"]} for c in rows),2)
        for c in self.data["review"]:
            self.assertNotEqual(c["base"],c["alternate"])
            self.assertLess(c["margin"],.5)
            self.assertNotIn("observation",c)
            self.assertNotIn("route",c)

    def test_stale_receipt_is_rejected(self):
        with patch.object(dream,"digest",return_value="wrong"):
            with self.assertRaises(ValueError):
                dream.Study()

    def test_masks_track_every_original_and_inherited_decision(self):
        src = dream.DATA.parents[2]/"work"/"amazon-full"/"dream.tsv"
        if not src.is_file():
            self.skipTest("Optional full prediction file unavailable")
        study = dream.study()
        self.assertEqual(sha256(src.read_bytes()).hexdigest(),study.receipt["predictions_sha256"])
        n = study.study["totals"]["decisions"]
        masks = {k:v.to_bytes((n+7)//8,"little") for k,v in study.masks.items()}
        def has(key,i):
            return bool(masks[key][i//8] & (1<<(i%8)))
        with src.open("r",encoding="ascii") as handle:
            next(handle)
            for i,line in enumerate(handle):
                truth,original,active,revoked = line.split()
                self.assertEqual(original,revoked)
                self.assertEqual(has("correct",i),original==truth)
                self.assertEqual(has("alternative_correct",i),active==truth)
                self.assertEqual(has("local",i) or has("boundary",i),original!=active)
        self.assertEqual(i+1,n)
