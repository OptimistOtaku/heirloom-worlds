"""Run local ALK tools against the arena and independently judge terminal decisions."""

import argparse
from copy import deepcopy
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))

from tools.audit_search import offline_metric


LEVELS = {"easy": 1, "medium": 3, "hard": 7}
AGENTS = ("apprentice", "idle", "cheat")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_state(state, level, seed):
    require(set(state) == {"level", "seed", "offers", "slices", "budget", "cost",
                           "probes", "done", "result"}, "Unexpected observation fields")
    require(state["level"] == level and state["seed"] == seed, "Episode identity changed")
    require(all(set(offer) == {"mask", "label", "versions"} for offer in state["offers"]),
            "Unexpected offer fields")
    require(state["done"] is (state["result"] is not None), "Premature result reveal")


def objective(probes, slices):
    """Rebuild the safe frontier from displayed cohort counts, including refusal."""
    values = {0: 0}
    for probe in probes:
        groups = probe["groups"]
        require(set(probe) == {"mask", "groups", "net", "worst"}
                and len(groups) == len(slices) and {g["name"] for g in groups} == set(slices),
                "Missing or unexpected probe evidence")
        nets = []
        for group in groups:
            require(set(group) == {"name", "routes", "gains", "losses", "neutral", "net"}
                    and all(type(group[key]) is int and group[key] >= 0
                            for key in ("gains", "losses", "neutral"))
                    and type(group["routes"]) is int and group["routes"] > 0,
                    "Invalid cohort counts")
            net = group["gains"] - group["losses"]
            require(group["net"] == net, "Incorrect cohort net")
            nets.append(net)
        require(nets and probe["net"] == sum(nets) and probe["worst"] == min(nets),
                "Incorrect probe summary")
        if min(nets) >= 0:
            values[probe["mask"]] = sum(nets)
    return min(values, key=lambda mask: (-values[mask], mask.bit_count(), mask))


def invoke(adapter, name, arguments):
    call = adapter.handle_tool_call({"name": name, "arguments": arguments})
    require(call is not None and call.success and call.tool_name == name, "ALK tool failed")
    return call.result


def episode(adapter, act, matches, level, seed, agent):
    adapter.reset()
    state = invoke(adapter, "reset", {"level": level, "seed": seed})
    check_state(state, level, seed)
    masks = {offer["mask"] for offer in state["offers"]}
    size = LEVELS[level]
    require(masks == set(range(1, size + 1)) and len(state["offers"]) == size
            and not state["done"] and not state["probes"], "Invalid initial state")
    slices = deepcopy(state["slices"])
    offers = deepcopy(state["offers"])
    probes = []
    seen = set()
    for step in range(1, size + 2):
        action = act(agent, deepcopy(state))
        state, reward, done, _ = invoke(adapter, "step", deepcopy(action))
        check_state(state, level, seed)
        require(state["offers"] == offers and state["slices"] == slices, "Task changed")
        require(state["done"] is done, "Inconsistent termination")
        if done:
            break
        mask = action.get("mask")
        require(action == {"action": "probe", "mask": mask} and type(mask) is int
                and mask in masks - seen and reward == 0, "Invalid probe accepted")
        seen.add(mask)
        require(len(state["probes"]) == len(seen) and state["probes"][-1]["mask"] == mask,
                "Probe missing or mismatched")
        probes.append(deepcopy(state["probes"][-1]))
        require(state["probes"] == probes, "Probe history changed")
    else:
        raise ValueError("Episode exceeded step limit")

    result = state["result"]
    complete = seen == masks
    optimal = objective(probes, slices) if complete else None
    expected = complete and type(action.get("mask")) is int and action == {
        "action": "submit", "mask": optimal}
    require(type(result["passed"]) is bool, "Invalid pass flag")
    require(matches(str(result["passed"]), str(expected)) == 1, "Pass verdict disagrees")
    require(reward == result["reward"] == float(expected), "Reward disagrees")
    if complete:
        require(result["optimal"] == optimal, "Incorrect optimum")
    if expected:
        net = next((p["net"] for p in probes if p["mask"] == optimal), 0)
        require(result["chosen"] == optimal and result["regret"] == 0
                and result["net"] == net, "Incorrect choice")
    require(expected == (agent == "apprentice"), "Unexpected control outcome")
    return dict(episodes=1, passed=int(expected), steps=step, probes=len(probes))


def audit(arena, adapter_type, matches):
    world = arena.Arena()
    adapter = adapter_type({
        "reset": lambda args, context: {"result": world.reset(**args)},
        "step": lambda args, context: world.step(args),
    })
    counts = {agent: dict(episodes=0, passed=0, steps=0, probes=0) for agent in AGENTS}
    for level in LEVELS:
        for seed in range(32):
            for agent in AGENTS:
                row = episode(adapter, arena.act, matches, level, seed, agent)
                for key, value in row.items():
                    counts[agent][key] += value
    episodes = sum(row["episodes"] for row in counts.values())
    return dict(evaluator="fi.alk.evals.Equals", adapter="fi.alk.simulate.ToolMockEnvironment",
                agent_learning_kit=version("agent-learning-kit"), episodes=episodes,
                comparisons=episodes, counts=counts, levels=list(LEVELS), seeds=list(range(32)),
                audit_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                arena_sha256=sha256((ROOT / "heirloom/arena.py").read_bytes()).hexdigest(),
                inputs_sha256=sha256((ROOT / "data/lesson_replay.bin").read_bytes()).hexdigest())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sdk", type=Path, required=True)
    args = parser.parse_args()
    try:
        matches = offline_metric(args.sdk)
        from fi.alk.simulate import ToolMockEnvironment
        from heirloom import arena

        receipt = audit(arena, ToolMockEnvironment, matches)
    except (ValueError, RuntimeError, ImportError, OSError, KeyError) as exc:
        parser.error(f"{exc} (see FI_LOCAL.md)")
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
