"""Input-time checks on a real teaching shard. Optional after recompiling the source."""
from pathlib import Path
import sys
import unittest

from heirloom.world import load


class LessonInputs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
        try:
            from lesson_inputs import PATH, encode, pairs, routes, route_batch, np
        except ImportError:
            raise unittest.SkipTest("Optional training environment unavailable")
        finally:
            sys.path.pop(0)
        if not (PATH/"train"/"00.npz").exists():
            raise unittest.SkipTest("Requires training observations")
        cls.np = np
        cls.batch = route_batch("train",0)
        cls.encode = staticmethod(encode)
        with np.load(PATH/"train"/"00.npz",allow_pickle=False) as d:
            cls.rows = {k:d[k] for k in d.files}
        cls.pairs = staticmethod(pairs)
        _,cls.n,cls.route = next(routes(cls.batch))

    def test_pair_and_scope_without_labels(self):
        d = self.rows
        b = {k:self.batch[k] for k in ("state","opts","chosen")}
        self.np.testing.assert_array_equal(self.pairs("train",0,b),d["alt"])
        valid = ~d["expanded"] & (d["base"]!=d["alt"]) & (abs(b["state"][:,81])<=1.)
        self.np.testing.assert_array_equal(d["valid"],valid)
        self.assertEqual(d["schema"],load("lesson_skill.json")["schema"])

    def test_truncating_history_at_the_decision_changes_no_flags(self):
        d = self.rows
        a,b = d["base"],d["alt"]
        r = self.route
        history = self.np.asarray(r.meta["stops"][:-1])
        for k in (1,5,27,self.n):
            flags = self.encode(r,history[:k],a[:k],b[:k],self.batch["state"][:k])
            self.np.testing.assert_array_equal(flags,d["flags"][:k])

    def test_visited_stop_rejected(self):
        cur = self.np.array(self.route.meta["stops"][:1])
        with self.assertRaisesRegex(ValueError,"Previously visited"):
            self.encode(self.route,cur,cur,self.rows["alt"][:1],self.batch["state"][:1])
