"""Measure which actual 8B failures the fitted comparisons covered, on discovery cases only."""
from argparse import ArgumentParser
from collections import Counter
from importlib.metadata import version
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from heirloom.action_policy import candidates
from heirloom.arena import read
from heirloom.corrections import require
from heirloom.learning_cases import sample_split
from heirloom.trial_proof import fingerprint
from heirloom.trials import visible
from tools.adapter_artifacts import ADAPTERS, MODELS, load_adapters
from tools.evaluate_adapters import episode, save
from tools.learning_reward import open_reward


def difference(case, earlier, later):
    """Reconstruct both choices at their first divergence, without a reference solver."""
    env, state = case.open()
    for old, new in zip(earlier, later):
        if old != new:
            rows = dict(candidates(visible(state)))
            def row(move):
                return rows[(move["action"], move["mask"])]
            return tuple(a-b for a,b in zip(row(new), row(old), strict=True))
        state = env.step(old)[0]
    raise ValueError("Same action path cannot have a different grade")


def diagnose(policies, score):
    evidence = read("training_preferences.json")
    pairs = {tuple(row) for row, n in evidence["pairs"]}
    stats = {name:Counter(dict(cases=0, before=0, after=0, fixed=0, regressed=0,
                               directly_covered=0)) for name in MODELS}
    first = {}
    for draw in range(evidence["first"], evidence["first"] + evidence["draws"]):
        for index, case in enumerate(sample_split(draw, "fit")):
            for model, counts in stats.items():
                old = episode(case, policies[model+"_before"], score)
                new = episode(case, policies[model+"_after"], score)
                counts["cases"] += 1
                counts["before"] += old["passed"]
                counts["after"] += new["passed"]
                counts["regressed"] += old["passed"] and not new["passed"]
                if not old["passed"]:
                    counts["before_"+old["error"]] += 1
                    if new["passed"]:
                        vector = difference(case, old["actions"], new["actions"])
                        counts["fixed"] += 1
                        counts["directly_covered"] += vector in pairs
                        if model not in first:
                            first[model] = dict(draw=draw, round=index+1, before=old, after=new,
                                                contrast=list(vector), in_training=vector in pairs)
    return dict(models={key:dict(values) for key,values in stats.items()}, first_fix=first)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--sdk", type=Path, required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    path = ADAPTERS / "discovery.json"
    require(path.exists() == args.check, "Use --check for existing evidence")
    policies, hashes = load_adapters()
    score = open_reward(args.sdk.resolve())
    result = diagnose(policies, score)
    report = dict(format="heirloom.discovery/1", artifacts=hashes, sdk=version("agent-learning-kit"),
                  grades=score.comparisons, **result)
    report["version"] = fingerprint(report)
    if args.check:
        require(report == json.loads(path.read_bytes()), "Discovery replay changed")
    else:
        save(path, report)
    print(json.dumps(result["models"], indent=2))
