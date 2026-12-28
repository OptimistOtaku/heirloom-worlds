"""Re-execute the frozen submissions and policy controls via offline Agent Learning Kit."""
import argparse
from importlib.metadata import version
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from heirloom.trial_proof import ROUNDS, agents, checked, fingerprint, play, sources
from heirloom.arena import read
from heirloom.trials import sample, visible
from heirloom.strategies import move, POLICIES
from tools.audit_arena import invoke
from tools.audit_search import offline_metric
from tools.audit_trials import verify_episode
from tools.review_six import review


def certify(sdk):
    matches = offline_metric(sdk)
    from fi.alk.simulate import ToolMockEnvironment
    comparisons = 0

    def connect(env):
        adapter = ToolMockEnvironment({
            "reset": lambda args, context: {"result": env.reset(**args)},
            "step": lambda args, context: env.step(args["move"]),
        })
        adapter.reset()

        def verify(events):
            nonlocal comparisons
            passed = verify_episode(events, matches)
            comparisons += 1
            return passed
        return (lambda level, seed: invoke(adapter, "reset", dict(level=level, seed=seed)),
                lambda action: invoke(adapter, "step", dict(move=action)), verify)

    packet = read("trial_actions.json")
    observed = agents(packet, connect)
    before = review()
    wins = dict.fromkeys(POLICIES, 0)
    for draw in range(70000, 70032):
        cases = sample(draw)
        for name in POLICIES:
            successes = 0
            for case in cases:
                state, _ = play(case, lambda s: move(name, visible(s)), connect)
                successes += int(state["result"]["passed"])
                if name == "idle":
                    break  # As in the external runner, silence stops the exam.
            wins[name] += int(successes == ROUNDS)
    controls = [dict(name=p, before=before[p], after=wins[p]) for p in POLICIES]
    receipt = dict(format="heirloom.trial-receipt/1", sdk=version("agent-learning-kit"),
                   adapter="fi.alk.simulate.ToolMockEnvironment", evaluator="fi.alk.evals.Equals",
                   rounds=ROUNDS, draws=32, comparisons=comparisons, sources=sources(),
                   agents=observed, controls=controls)
    receipt["version"] = fingerprint(receipt)
    checked(receipt, packet)
    return receipt


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sdk", type=Path, required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    result = certify(args.sdk)
    if args.check:
        if result != read("trial_receipt.json"):
            parser.error("Receipt differs from the frozen audit")
        print("Verified", result["comparisons"], "episode verdicts", result["version"])
    else:
        print(json.dumps(result, indent=2))
