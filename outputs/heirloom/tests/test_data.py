"""Offline checks against the distributed Amazon extract. No generated routes."""

import hashlib
import json
import unittest
from datetime import date, time
from uuid import UUID

from tools.amazon_import import BASE, FILES, TARGET


class AmazonDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = TARGET.read_bytes()
        cls.data = json.loads(cls.raw)
        cls.routes = cls.data["routes"]

    def test_distributed_snapshot_and_sources(self):
        self.assertEqual(set(self.data), {"source", "sha256", "credit", "routes"})
        self.assertEqual(self.data["source"], BASE)
        self.assertEqual(set(self.data["sha256"]), set(FILES))
        for digest in self.data["sha256"].values():
            self.assertRegex(digest, r"^[a-f0-9]{64}$")
        self.assertIn("CC BY-NC 4.0", self.data["credit"])
        self.assertEqual(hashlib.sha256(self.raw).hexdigest(),
                         "70f59280493d2673680357f39ddf0387eaf9d0888d2a5b7b7d5babee9c938f32")

    def test_local_split_by_whole_route(self):
        ids = [r["id"] for r in self.routes]
        self.assertEqual(len(ids), 13)
        self.assertEqual(ids, sorted(set(ids)))
        for route in self.routes:
            self.assertEqual(set(route), {"id", "date", "station", "departure", "decisions"})
            self.assertEqual(route["id"], "RouteID_" + str(UUID(route["id"].removeprefix("RouteID_"))))
            self.assertEqual(date.fromisoformat(route["date"]).year, 2018)
            self.assertEqual(time.fromisoformat(route["departure"]).isoformat(), route["departure"])
            self.assertRegex(route["station"], r"^[A-Z]{3}[0-9]$")
        for routes, stops, packages, outside in (
            (self.routes[:9], 1451, 2191, 409),
            (self.routes[9:], 587, 938, 152),
        ):
            rows = [d for r in routes for d in r["decisions"]]
            self.assertEqual(len(rows), stops)
            self.assertEqual(sum(d[6] for d in rows), packages)
            self.assertEqual(sum(d[4] not in d[2:4] for d in rows), outside)

    def test_station_to_last_stop_without_repeated_destinations(self):
        for route in self.routes:
            with self.subTest(route=route["id"]):
                rows = route["decisions"]
                self.assertIsNone(rows[0][1])
                seen = {rows[0][0]}
                for i, (current, zone, same, other, actual, service, count) in enumerate(rows):
                    if i:
                        self.assertEqual([current, zone], rows[i - 1][4][:2])
                    self.assertNotIn(actual[0], seen)
                    seen.add(actual[0])
                    self.assertIs(type(service), int)
                    self.assertGreaterEqual(service, 0)
                    self.assertIs(type(count), int)
                    self.assertGreater(count, 0)

    def test_candidates_belong_to_remaining_stops_and_correct_group(self):
        for route in self.routes:
            remaining = {d[4][0]: d[4][1] for d in route["decisions"]}
            for i, (_, zone, same, other, actual, _, _) in enumerate(route["decisions"]):
                with self.subTest(route=route["id"], step=i):
                    inside = {s for s, z in remaining.items() if zone and zone == z}
                    for candidate, group in ((same, inside), (other, remaining.keys() - inside)):
                        self.assertEqual(candidate is None, not group)
                        if group:
                            self.assertIn(candidate[0], group)
                    for choice in (same, other, actual):
                        if choice is None:
                            continue
                        stop, target_zone, travel = choice
                        self.assertEqual(remaining[stop], target_zone)
                        self.assertIs(type(travel), int)
                        self.assertGreaterEqual(travel, 0)
                    # Only the recorded leg remains available as an independent comparison.
                    best = same if actual[0] in inside else other
                    self.assertLessEqual((best[2], best[0]), (actual[2], actual[0]))
                    if best[0] == actual[0]:
                        self.assertEqual(best, actual)
                del remaining[actual[0]]
            self.assertFalse(remaining)

    def test_missing_zones_and_zero_estimates_are_preserved(self):
        outcomes = [row[4] for route in self.routes for row in route["decisions"]]
        self.assertEqual(sum(zone is None for _, zone, _ in outcomes), 16)
        self.assertEqual(sum(travel == 0 for _, _, travel in outcomes), 3)
