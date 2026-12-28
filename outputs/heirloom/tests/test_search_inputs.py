"""Verify search uses no outcomes or suffix order to select a decision."""
import json
from pathlib import Path
import sys
import unittest

from heirloom.skill import Planner,version

PROJECT = Path(__file__).resolve().parents[1]
DATA = PROJECT/"data"


class PacketTests(unittest.TestCase):
    def test_frozen_packet(self):
        skill = json.loads((DATA/"search_skill.json").read_bytes())
        self.assertEqual(skill["version"],version(skill))
        self.assertEqual(skill["base_version"],json.loads((DATA/"dream_skill.json").read_bytes())["version"])
        self.assertNotIn("RouteID_",json.dumps(skill))
        self.assertEqual([row["budget"] for row in skill["thresholds"]],[0,1,5,10,20])
        cuts = [row["threshold"] for row in skill["thresholds"]]
        self.assertEqual(cuts,sorted(cuts,reverse=True))
        expected = {"omission","outside","error","review","switch"}
        self.assertEqual({m["id"] for m in skill["models"]},expected)
        for m in skill["models"]:
            self.assertGreater(len(Planner(m).trees),0)
            self.assertLess(m["positives"],m["support"])


class SearchInputTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0,str(PROJECT/"tools"))
        try:
            import numpy as np
            from fit_search import native,decide
            from search_routes import route_batch,routes,FOLDER
        except ImportError:
            raise unittest.SkipTest("Optional training environment unavailable")
        finally:
            sys.path.pop(0)
        if not (FOLDER/"train"/"stops-00.npy").is_file():
            raise unittest.SkipTest("Requires extracted Amazon training data")
        cls.np = np
        cls.b = route_batch("train",0)
        cls.begin,cls.end,cls.route = next(routes(cls.b))
        cls.policy = json.loads((DATA/"search_skill.json").read_bytes())
        cls.models = native(cls.policy)
        cls.decide = staticmethod(decide)

    def test_all_outsiders_and_no_visited_stop(self):
        route,b = self.route,self.b
        past = self.np.array(route.meta["stops"])
        for step in (0,8,25):
            shortlist = b["opts"][step]
            prefix = past[:step+1]
            options,rows = route.options(prefix,shortlist,b["chosen"][step])
            self.assertEqual(set(options),set(range(len(past)))-set(prefix)-set(shortlist))
            self.assertEqual(len(options),len(rows))
            self.np.testing.assert_array_equal(rows[:,0],route.travel[prefix[-1],options])
            self.np.testing.assert_array_equal(rows[:,31],route.stops[options,2])
            bad = shortlist.copy()
            bad[0] = prefix[0]
            with self.assertRaises(ValueError):
                route.options(prefix,bad,b["chosen"][step])

    def test_predict_without_answers_or_error_flags(self):
        b = self.b
        inputs = {k:v for k,v in b.items() if k not in ("truth","error","missing")}
        before = self.decide(self.models,self.policy,inputs)
        self.assertTrue(before["expand"].any())
        self.assertTrue((before["risk"][b["state"][:,45]==1]==0).all())
        self.assertFalse(before["expand"][b["state"][:,45]<=12].any())
        self.assertTrue((before["proposal"][~before["expand"]]==b["chosen"][~before["expand"]]).all())
        self.assertTrue((before["expand"]==(before["miss_risk"]>=self.policy["expand_threshold"])).all())
        # Permute unseen order inside the first route and compare predictions on its fixed prefix.
        stops = b["meta"][0]["stops"]
        alt = {**b["meta"][0],"stops":stops[:18]+stops[18:][::-1]}
        end = self.end
        subset = {k:v[:end] for k,v in inputs.items() if k in ("state","chosen","opts")}
        subset.update(meta=[alt],stops=self.route.stops,travel=self.route.travel.ravel())
        # Only evaluate the fixed prefix. Supply the same complete remaining set
        # but a different future order, with no labels or outcome flags.
        subset["state"] = subset["state"].copy()
        subset["state"][18:,45] = 1  # disable search outside the tested prefix
        self.assertTrue(before["expand"][:18].any())
        after = self.decide(self.models,self.policy,subset)
        for key in ("proposal","risk","miss_risk","expand"):
            self.np.testing.assert_array_equal(before[key][:18],after[key][:18])
        k = int(before["expand"][:18].sum())
        self.np.testing.assert_array_equal(before["judge"][:k],after["judge"][:k])
