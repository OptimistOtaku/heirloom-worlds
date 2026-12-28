"""Replay the Wave six exam unchanged against policies that omit one part of the job."""
from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from heirloom.strategies import POLICIES, move
from tools.examine_arena import challenge


def review():
    passes = Counter()
    for seed in range(32):
        cases = challenge(seed, 60000 + seed)
        for name in POLICIES:
            correct = 0
            for env, start in cases:
                state = env.reset(start["level"], start["seed"])
                while not state["done"]:
                    state, _, _, _ = env.step(move(name, state))
                correct += state["result"]["passed"]
            passes[name] += int(correct == len(cases))
    return dict(passes)


if __name__ == "__main__":
    print(review())
