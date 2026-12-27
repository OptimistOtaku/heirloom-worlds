"""Standalone scorer for the numeric tree splits produced by our frozen LightGBM fit."""
import hashlib
import json
import math


def version(skill):
    material = {k:v for k,v in skill.items() if k != "version"}
    return hashlib.sha256(json.dumps(material,sort_keys=True,separators=(",",":")).encode()).hexdigest()[:16]


class Planner:
    """No training dependencies, no file I/O and no route or label database."""

    def __init__(self, packet):
        if packet["format"] != "heirloom.rank/2" or version(packet) != packet["version"]:
            raise ValueError("Unrecognized or modified skill")
        self.length = len(packet["features"])
        self.trees = []
        # Numeric split only. LightGBM encodes leaf j as child -(j+1).
        for tree in packet["model_text"].split("\nTree=")[1:]:
            fields = dict(line.split("=",1) for line in tree.split("\n\n",1)[0].splitlines() if "=" in line)
            if int(fields["num_cat"]):
                raise ValueError("Categorical splits require the native runtime")
            def read(key, kind=int):
                return [kind(x) for x in fields[key].split()]
            self.trees.append((read("split_feature"), read("threshold",float),
                               read("left_child"),read("right_child"),read("leaf_value",float)))
        if len(self.trees) != packet["trees"]:
            raise ValueError("Incomplete forest")

    def score(self, row):
        if len(row) != self.length or not all(map(math.isfinite,row)):
            raise ValueError("Incorrect observation shape")
        value = 0.0
        for feature, threshold, left, right, leaves in self.trees:
            i = 0
            while i >= 0:
                i = left[i] if row[feature[i]] <= threshold[i] else right[i]
            value += leaves[-i-1]
        return value

    def choose(self, candidates):
        return max(range(len(candidates)),key=lambda i:self.score(candidates[i]))
