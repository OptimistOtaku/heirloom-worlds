"""Exercise the supplied templates with in-memory edits."""

import unittest

from heirloom.compiler import compile_world, example_sources


class CompilerTests(unittest.TestCase):
    def setUp(self):
        self.inputs = example_sources()

    def test_example(self):
        world = compile_world(**self.inputs)
        self.assertEqual(world, compile_world(**example_sources()))
        self.assertEqual(world["name"], "Meridian Logistics")
        self.assertEqual((world["start"], world["expert"], world["expert_first"]), (995, "Maya", "west"))
        self.assertEqual([(s["id"], s["close"], s["service"]) for s in world["sites"]],
                         [("depot", 1440, 0), ("east", 1080, 5), ("west", 1080, 5)])
        self.assertEqual(world["travel"]["depot"], {"east": 10, "west": 15})
        self.assertEqual(len(world["sources"]), 14)
        self.assertEqual(len(world["gaps"]), 2)

    def test_edited_sources_keep_physical_line_numbers(self):
        self.inputs["sites_csv"] = self.inputs["sites_csv"].replace("east,East Office", '\neast,"East, Inc."')
        self.inputs["history_csv"] = "sequence,expert,site\n1,Lee,east\n2,Lee,west"
        self.inputs["travel_csv"] = self.inputs["travel_csv"].replace("east,west,15", "east,west,23")
        world = compile_world(**self.inputs)
        self.assertEqual(world["expert_first"], "east")
        self.assertEqual(world["travel"]["east"]["west"], 23)
        self.assertEqual(world["travel"]["west"]["east"], 15)
        refs = {entry["source"]: entry for entry in world["sources"]}
        self.assertIn("East, Inc.", refs["sites.csv:4"]["label"])
        self.assertEqual(refs["history.csv:2"]["value"], "East, Inc.")
        self.assertEqual(refs["travel.csv:5"]["value"], "23 min")

    def test_windows_line_endings_and_utf8_bom(self):
        inputs = {key: "\ufeff" + text.replace("\n", "\r\n") for key, text in self.inputs.items()}
        self.assertEqual(compile_world(**inputs), compile_world(**self.inputs))

    def test_closing_applies_to_arrival_inclusively(self):
        for start, misses in (("17:25", 0), ("17:26", 1)):
            with self.subTest(start=start):
                handbook = self.inputs["handbook"].replace("16:35", start)
                world = compile_world(**(self.inputs | {"handbook": handbook}))
                self.assertEqual(len(world["gaps"]), 2 + misses)
                if misses:
                    self.assertIn("East Office", world["gaps"][-1])

    def test_bad_edits_explain_which_file_to_fix(self):
        cases = (
            ("sites_csv", "west,West", "east,West", "sites.csv:4"),
            ("sites_csv", "18:00", "18:65", "sites.csv:3"),
            ("sites_csv", "5", "-5", "sites.csv:3"),
            ("sites_csv", "East Office", '"East Office', "sites.csv"),
            ("travel_csv", "west,east,15", "", "travel.csv"),
            ("travel_csv", "west,east,15", "west,depot,15", "travel.csv:7"),
            ("travel_csv", "10", "0", "travel.csv:2"),
            ("history_csv", "2,Maya", "2,Lee", "history.csv:3"),
            ("history_csv", "east", "west", "history.csv:3"),
            ("handbook", "16:35", "24:00", "handbook.txt:2"),
            ("handbook", "Arrive", "Depart", "handbook.txt:3"),
            ("handbook", "World:", "World: Other\nWorld:", "handbook.txt:2"),
        )
        for key, original, replacement, ref in cases:
            with self.subTest(key=key, replacement=replacement):
                edited = self.inputs[key].replace(original, replacement)
                with self.assertRaises(ValueError) as error:
                    compile_world(**(self.inputs | {key: edited}))
                self.assertIn(ref, str(error.exception))
