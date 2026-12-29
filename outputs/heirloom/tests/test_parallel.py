"""Real-data parity, isolation, stale operations and restore guarantees."""
from hashlib import sha256
from unittest import TestCase
from unittest.mock import patch

from heirloom import city, parallel
from tools.compile_parallel import compile_switches


class ParallelTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.runbook = parallel.experiment()

    def test_reconstruct_sparse_evidence(self):
        source = parallel.DATA.parents[2]/"work"/"amazon-full"/"lessons.tsv"
        if not source.is_file():
            self.skipTest("Optional source audit")
        self.assertEqual(compile_switches(source), (parallel.DATA/"parallel.bin").read_bytes())

    def test_every_switch_and_matched_pair(self):
        union = set()
        for record, mask in zip(self.runbook.catalog, self.runbook.masks, strict=True):
            changed = {row["row"]: row for row in record["rows"]}
            self.assertEqual(set(changed), {i for i, switch in enumerate(mask) if switch})
            union.update(changed)
            gain, loss = (changed[record["pair"][kind]] for kind in ("gain", "loss"))
            self.assertNotEqual(gain["route"], loss["route"])
            self.assertEqual(gain["actual"], gain["alternative"])
            self.assertEqual(loss["actual"], loss["base"])
            self.assertEqual((gain["flags"] ^ loss["flags"]).bit_count(), (0,1,0)[record["skill"]-1])
            for c in changed.values():
                self.assertLess(c["flags"], 1<<52)
                sequence = city.replay(c["route"])["rows"]
                i = c["step"]-1
                self.assertEqual([sequence[i][0],sequence[i][4],sequence[i+1][0]],
                                 [c["current"],c["base"],c["actual"]])
                self.assertIn(c["alternative"], [s[0] for s in sequence[i+1:]])
        self.assertEqual(len(union), 2908)

    def test_modified_destination_fails_closed(self):
        codes = bytearray((parallel.DATA/"parallel.bin").read_bytes())
        codes[:2] = b"00"
        with self.assertRaises(ValueError):
            parallel.index_cases(self.runbook.study,parallel.arena_lab.analysis()[0]["rules"],codes)

    def test_real_inheritance_revoke_and_reuse(self):
        lab = parallel.Sessions()
        for skill in (1,2,3):
            initial = lab.open(skill)
            req = dict(session=initial["session"],revision=0,approval=initial["version"],action="inherit")
            result = lab.change(req)
            self.assertEqual(result["phase"],"inherited")
            trial = result["trial"]
            self.assertEqual(trial["totals"]["changed"],len(initial["rows"]))
            self.assertEqual(trial["switches_sha256"],sha256(self.runbook.masks[skill-1]).hexdigest())
            self.assertEqual(trial["totals"]["inherited"] - trial["totals"]["base"],(-68,33,-37)[skill-1])
            with self.assertRaises(ValueError):
                lab.change(req)
            result = lab.change(dict(req,revision=1,action="revoke"))
            self.assertEqual(result["phase"],"revoked")
            self.assertEqual(result["trial"]["revoked_sha256"],trial["baseline_sha256"])
            self.assertEqual(result["trial"]["totals"]["restored"],430179)
            self.assertEqual(result["trial"]["totals"]["revoked"],345080)
            if skill == 1:
                self.assertEqual(lab.change(dict(req,revision=2))["trial"],trial)

    def test_isolation_and_invalid_requests(self):
        lab = parallel.Sessions(capacity=2)
        for bad in (True,4,0,-1,"2"):
            with self.assertRaises(ValueError):
                lab.open(bad)
        a,b = lab.open(1), lab.open(2)
        req = dict(session=a["session"],revision=0,action="inherit",approval=a["version"])
        for mutation in (dict(revision=False),dict(action="revoke"),dict(session=b["session"]),
                         dict(approval=b["version"]),dict(choices=[]),dict(action="apply")):
            with self.assertRaises(ValueError):
                lab.change({**req,**mutation})
        with patch.object(self.runbook.study.exam,"compare",return_value=({},bytes(430179))):
            with self.assertRaises(ValueError):
                lab.change(req)
        self.assertEqual(lab.sessions[a["session"]][2],0)
        self.assertEqual(lab.sessions[b["session"]][3],"baseline")
        lab.open(3)
        with self.assertRaises(ValueError):
            lab.change(req)
