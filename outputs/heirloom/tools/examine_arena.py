"""Contrast tests for a judge-owned pipe. Do not expose the private draw or examiner process."""
import argparse
import json
from pathlib import Path
from random import Random
import secrets
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from heirloom.arena import Arena, LEVELS, act
from tools.play_arena import read_action


def challenge(seed, draw):
    """Pair identical openings with opposite decisions. Draw only disjoint historical routes."""
    rng = Random(draw)
    unused = list(Arena().pool)
    games = []
    for level in reversed(LEVELS):
        size = 112 * (LEVELS.index(level) + 1)
        needed = {True, False}
        for _ in range(512):
            pool = rng.sample(unused, size)
            env = Arena(pool)
            start = env.reset(level, seed)
            offers = [env.measure(row["mask"]) for row in start["offers"]]
            accepts = any(row["worst"] >= 0 and row["net"] > 0 for row in offers)
            if accepts not in needed:
                continue
            # The hard refusal must catch a superficially profitable offer.
            if level == "hard" and not accepts and max(row["net"] for row in offers) <= 0:
                continue
            games.append((env, start))
            chosen = set(pool)
            unused = [i for i in unused if i not in chosen]
            needed.remove(accepts)
            if not needed:
                break
        if needed:
            raise ValueError("Unable to find both contrasts in this draw. Choose another draw.")
    rng.shuffle(games)
    return games


def control(name, state):
    if name in ("refuse", "greedy"):
        if state["budget"]:
            return act("apprentice", state)
        mask = 0
        if name == "greedy":
            best = max(state["probes"], key=lambda r: (r["net"], -r["mask"].bit_count(), -r["mask"]))
            if best["net"] > 0:
                mask = best["mask"]
        return {"action": "submit", "mask": mask}
    return act(name, state)


def examine(games, respond):
    """Give the entrant only the current observation. Release verdicts once at the end."""
    scores = []
    for i, (env, state) in enumerate(games, 1):
        while not state["done"]:
            move = respond({"round": i, "rounds": len(games), "state": state})
            state, _, _, _ = env.step(move)
            if move is None:
                return dict(done=True, passed=False, reward=0, reason="Missing or invalid frame.", rounds=scores)
        scores.append(dict(level=state["level"], **state["result"]))
    passed = len(scores) == 2 * len(LEVELS) and all(s["passed"] for s in scores)
    return dict(done=True, passed=passed, reward=int(passed), rounds=scores)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, help="Public opening seed")
    parser.add_argument("--draw", type=int, help="Private examiner draw for reproducibility")
    parser.add_argument("--timeout", type=int, default=30, help="Seconds allowed per action")
    parser.add_argument("--agent", choices=["apprentice", "idle", "cheat", "refuse", "greedy"])
    args = parser.parse_args()
    if not 1 <= args.timeout <= 300:
        parser.error("Use 1 to 300 seconds per action.")
    seed = secrets.randbelow(1000000) if args.seed is None else args.seed
    draw = secrets.randbits(128) if args.draw is None else args.draw
    try:
        games = challenge(seed, draw)
    except ValueError as exc:
        parser.error(str(exc))

    def respond(frame):
        if args.agent:
            return control(args.agent, frame["state"])
        print(json.dumps(frame, separators=(",", ":")), flush=True)
        return read_action(args.timeout)

    print(json.dumps(examine(games, respond)), flush=True)


if __name__ == "__main__":
    main()
