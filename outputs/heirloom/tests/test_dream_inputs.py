"""Integrity checks on the transfer packet and a real prefix from Amazon training."""
import json
from pathlib import Path
import unittest

from heirloom.skill import Planner, version

DATA = Path(__file__).resolve().parents[1]/"data"


class PacketTests(unittest.TestCase):
    def test_transfer_contains_only_training_skill(self):
        base = json.loads((DATA/"skill.json").read_bytes())
        bundle = json.loads((DATA/"dream_skill.json").read_bytes())
        self.assertEqual(version(bundle),bundle["version"])
        self.assertEqual(bundle["base_version"],base["version"])
        self.assertEqual(bundle["training"],base["support"])
        self.assertNotIn("RouteID_",json.dumps(bundle))
        self.assertEqual([x["id"] for x in bundle["skills"]],["local","boundary"])
        for p in bundle["skills"]:
            self.assertEqual(p["base_version"],base["version"])
            self.assertLess(p["corrections"],p["support"])
            self.assertGreater(p["corrections"],0)
            self.assertEqual(Planner(p).length,len(p["features"]))
            with self.assertRaises(ValueError):
                Planner(dict(p,model_text=""))


class ContextTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            import numpy as np
            from tools.dream_inputs import ROOT, objects, route_context
        except ImportError:
            raise unittest.SkipTest("Requires optional training dependencies")
        inputs = ROOT/"train"
        file = inputs/"choices"/"part-000.npz"
        if not file.exists():
            raise unittest.SkipTest("Requires local training data")
        cls.np,cls.context = np,staticmethod(route_context)
        with np.load(file,allow_pickle=False) as d:
            cls.meta = json.loads(str(d["meta"]))[0]
            cls.opts = d["candidates"][:25,:2]
        _,cls.matrix = next(objects(inputs/"travel_times.json"))

    def test_only_past_and_remaining_set_matter(self):
        m = self.meta
        prefix = dict(m,stops=m["stops"][:25]+[m["stops"][25]])
        changed = dict(prefix,stops=m["stops"][:25]+[m["stops"][-1]])
        a = self.context(prefix,self.matrix,self.opts)
        b = self.context(changed,self.matrix,self.opts)
        self.np.testing.assert_array_equal(a,b)
        for i,(first,second) in enumerate(self.opts):
            c,u,v = [m["codes"][k] for k in (m["stops"][i],first,second)]
            t = self.matrix
            self.assertAlmostEqual(a[i,2],t[c][v]+t[v][u]-t[c][u]-t[u][v],delta=.001)
        bad = self.opts.copy()
        bad[0,0] = m["stops"][0]
        with self.assertRaises(ValueError):
            self.context(prefix,self.matrix,bad)
