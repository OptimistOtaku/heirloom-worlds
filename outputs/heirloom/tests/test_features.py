"""Prefix invariance on actual Amazon inputs. No evaluation data is used in development."""
import unittest

try:
    import numpy as np
    from heirloom.features import ROOT, FEATURES, K, compile_route, records
except ImportError:
    np = None


class ObservationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if np is None or not all((ROOT/"train"/n).is_file() for n in
                             ["route_data.json","actual_sequences.json","package_data.json","travel_times.json"]):
            raise unittest.SkipTest("Requires the optional local training inputs and numpy")
        cls.record = next(records(ROOT,"train"))
        cls.compiled = compile_route(*cls.record)

    def test_future_order_does_not_change_visible_choices(self):
        rid,route,seq,pkgs,times = self.record
        order = seq["actual"]
        # Permuting unknown suffix labels is a leakage test, never training data.
        pivot = 21
        permuted = {k: v if v<=pivot else len(order)+pivot-v for k,v in order.items()}
        changed = compile_route(rid,route,{"actual":permuted},pkgs,times)
        for column in range(3):
            np.testing.assert_array_equal(changed[column][:pivot+1],self.compiled[column][:pivot+1])
        self.assertNotEqual(changed[3][pivot], self.compiled[3][pivot])

    def test_all_shortlists_include_strong_baselines(self):
        _,route,seq,_,times = self.record
        x,opts,mask,_,meta = self.compiled
        self.assertEqual(x.shape,(len(seq["actual"])-1,K,len(FEATURES)))
        order = sorted(seq["actual"],key=seq["actual"].get)
        for step,current in enumerate(order[:-1]):
            codes = [meta["codes"][idx] for idx in opts[step,mask[step]]]
            left = order[step+1:]
            self.assertEqual(len(set(codes)), min(K,len(left)))
            self.assertFalse(set(codes) - set(left))
            self.assertEqual(codes[0], min(left,key=lambda s:(times[current][s],s)))
            z = route["stops"][current]["zone_id"]
            group = [s for s in left if z and route["stops"][s]["zone_id"] == z]
            if group:
                self.assertIn(min(group,key=lambda s:(times[current][s],s)),codes)

    def test_empty_zone_does_not_reserve_an_arbitrary_stop(self):
        x, _, mask, _, _ = self.compiled
        for features, active in zip(x, mask):
            if features[0,12] == 0 and features[0,22] > K:
                # Without a zone candidate only geographic proximity may displace
                # one of the K nearest stops by estimated travel time.
                extras = features[active & (features[:,2]>=K)]
                self.assertLessEqual(len(extras),1)
                self.assertTrue(all(feat[5]==0 for feat in extras))

    def test_training_only_fields_are_ignored(self):
        rid,route,seq,pkgs,times = self.record
        cleaned = {k:{i:{"planned_service_time_seconds":p["planned_service_time_seconds"]}
                      for i,p in records.items()} for k, records in pkgs.items()}
        reduced = compile_route(rid,{"stops":route["stops"],"station_code":route["station_code"],
                                     "date_YYYY_MM_DD":route["date_YYYY_MM_DD"]},seq,cleaned,times)
        np.testing.assert_array_equal(reduced[0],self.compiled[0])
