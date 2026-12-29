"""Cross-check live planning against the original batch compiler on real inputs."""
from hashlib import sha256
import json
import unittest

from heirloom.city import replay
from heirloom.dispatch_rank import DATA, DIGEST, catalog, manifest, rank, travel
from heirloom.skill import Planner
from tools.compile_dispatch import ROUTES, encode, sources

ROOT = DATA.parents[2] / "work" / "amazon-full"


class DispatchTests(unittest.TestCase):
    def test_label_free_archive(self):
        blob = (DATA / "dispatch.bin").read_bytes()
        self.assertEqual(sha256(blob).hexdigest(), DIGEST)
        header, payload = blob.split(b"\n", 1)
        worlds = json.loads(header)
        self.assertEqual([w["route"] for w in worlds], list(ROUTES))
        self.assertEqual(len(payload), 2*sum(len(w["stops"])**2 for w in worlds))
        for w, entry in zip(worlds, catalog(), strict=True):
            self.assertEqual(set(w), {"route", "station", "depot", "stops"})
            stops = w["stops"]
            self.assertEqual(entry, dict(route=w["route"], station=w["station"], count=len(stops)))
            self.assertEqual(stops[w["depot"]]["packages"], 0)
            self.assertEqual(list(stops), sorted(stops))
            for c, row in stops.items():
                self.assertRegex(c, r"^[A-Z]{2}$")
                self.assertEqual(set(row), {"packages", "service", "zone", "x", "z"})
            for axis in ("x", "z"):
                self.assertAlmostEqual(sum(s[axis] for s in stops.values()) / len(stops), 0, places=6)
            # Only the test can see the historical archive and check its numbering.
            rows = replay(w["route"] - 1)["rows"]
            self.assertEqual(rows[0][0], w["depot"])
            self.assertEqual({r[0]: r[1] for r in rows}, {c: r["zone"] for c, r in stops.items()})

    def test_validate_and_isolate_histories(self):
        for invalid in (True, 0, 2, "1", None):
            with self.assertRaises(ValueError):
                manifest(invalid)
        world = manifest(661)
        for prefix in ([], ["IO"], ["GP", "GP"], ["GP", "??"]):
            with self.assertRaises(ValueError):
                rank(world, prefix)
        with self.assertRaises(ValueError):
            rank(world, ["GP"], exclude=["GP"])
        first = rank(world, ["GP"])
        self.assertEqual(first[0]["code"], "IO")
        self.assertEqual(first[0]["features"][0], travel(world, "GP", "IO"))
        world["stops"]["IO"]["packages"] += 1
        self.assertEqual(first, rank(manifest(661), ["GP"]))

    def test_branch_and_temporary_hold(self):
        world = manifest(1383)
        prefix = [world["depot"]]
        recorded = replay(1382)["rows"][1][0]
        choices = rank(world, prefix, exclude=[recorded])
        self.assertEqual(len(choices), 12)
        self.assertNotIn(recorded, [r["code"] for r in choices])
        prefix.append(choices[0]["code"])
        while len(prefix) < len(world["stops"]) - 2:
            rows = rank(world, prefix)
            self.assertEqual(len(rows), min(12, len(world["stops"]) - len(prefix)))
            prefix.append(rows[0]["code"])
        a, b = [r["code"] for r in rank(world, prefix)]
        self.assertEqual(rank(world, prefix, exclude=[a, b]), [])
        row, = rank(world, prefix, exclude=[a])
        self.assertEqual(row["code"], b)
        self.assertEqual(row["features"][13], travel(world, b, a))
        self.assertEqual(row["features"][22], 2)
        self.assertEqual(rank(world, prefix + [b])[0]["code"], a)
        self.assertEqual(rank(world, prefix + [b, a]), [])


class DispatchSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not (ROOT / "eval/travel_times.json").is_file():
            raise unittest.SkipTest("Optional Amazon application inputs")
        cls.records = list(sources(ROOT))

    def test_rebuild_and_ignore_outcomes(self):
        self.assertEqual(encode(self.records), (DATA / "dispatch.bin").read_bytes())
        i, route, packages, matrix = self.records[0]
        altered = dict(route, actual={}, route_score="changed",
                       stops=dict(reversed(list(route["stops"].items()))))
        altered_packages = {c: {k: dict(v, scan_status="changed") for k, v in pkg.items()}
                            for c, pkg in packages.items()}
        self.assertEqual(encode([(i, altered, altered_packages, matrix)]), encode(self.records[:1]))

    def test_all_prefixes_against_numpy_including_alternate_history(self):
        try:
            from heirloom.features import compile_route
        except ModuleNotFoundError as exc:
            if exc.name != "numpy":
                raise
            self.skipTest("Optional NumPy reference compiler")
        planner = Planner(json.loads((DATA / "skill.json").read_bytes()))
        decisions = candidates = 0
        for i, route, packages, matrix in self.records:
            w = manifest(i)
            recorded = [row[0] for row in replay(i-1)["rows"]]
            branch = [w["depot"]] + sorted(w["stops"].keys() - {w["depot"]}, reverse=True)
            self.assertNotEqual(recorded, branch)
            for order in (recorded, branch):
                sequence = {"actual": {c: j for j, c in enumerate(order)}}
                x, opts, mask, _, info = compile_route("audit", route, sequence, packages, matrix)
                for j in range(len(order)-1):
                    expected = []
                    for k, row in zip(opts[j][mask[j]], x[j][mask[j]], strict=True):
                        values = row.tolist()
                        expected.append(dict(code=info["codes"][k], score=planner.score(values),
                                             features=values))
                    expected.sort(key=lambda row: -row["score"])
                    self.assertEqual(rank(w, order[:j+1]), expected, (i, j))
                    decisions += 1
                    candidates += len(expected)
        self.assertEqual((decisions, candidates), (2468, 27504))
