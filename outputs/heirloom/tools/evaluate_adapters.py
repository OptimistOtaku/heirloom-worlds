"""Blind, paired evaluation and replay. Run only with the offline Agent Learning Kit."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import secrets
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from heirloom.action_policy import action
from heirloom.arena import DATA, read
from heirloom.corrections import require
from heirloom.learning_cases import sample_split
from heirloom.trial_proof import describe, fingerprint
from heirloom.trials import ROUNDS, visible
from tools.adapter_artifacts import ADAPTERS, load_adapters
from tools.learning_reward import open_reward

DEV = range(82000, 82016)
TEST = 32
LOCK = ADAPTERS / "draws.json"
INPUTS = ("heirloom/action_policy.py", "heirloom/arena.py", "heirloom/learning_cases.py",
          "heirloom/trial_proof.py", "heirloom/trials.py", "heirloom/strategies.py",
          "heirloom/recipient.py", "heirloom/corrections.py", "heirloom/fi_local.py",
          "tools/kaggle_fit.py", "tools/collect_preferences.py", "tools/pack_training.py",
          "tools/evaluate_adapters.py", "tools/adapter_artifacts.py", "tools/learning_reward.py",
          "tools/linear_control.py",
          "tools/audit_trials.py", "tools/audit_arena.py", "tools/audit_search.py",
          "tools/evaluate_local.py", "data/lesson_replay.bin", "data/lesson_discover.bin",
          "data/lesson_validate.bin", "data/lesson_training.json", "data/lesson_skill.json",
          "data/lessons.json", "data/training_preferences.json", "data/trial_actions.json")


def inputs():
    return {p: sha256((ROOT / p).read_bytes()).hexdigest() for p in INPUTS}


def save(path, data):
    with path.open("x", encoding="utf8", newline="\n") as f:
        json.dump(data, f, separators=(",", ":"), allow_nan=False)
        f.write("\n")


def digest(case):
    """Exact public count table after a complete audit in ascending ID order."""
    env, state = case.open()
    for offer in state["offers"]:
        state = env.step(dict(action="probe", mask=offer["mask"]))[0]
    return fingerprint(visible(state))


def episode(case, weights, score):
    env, state = case.open()
    moves = []
    while not state["done"]:
        move = action(weights, visible(state))
        moves.append(move)
        state = env.step(move)[0]
    result = score(case, moves)
    record = describe(case, state)
    require(result["passed"] is record["passed"] and result["chosen"] == record["chosen"]
            and result["correct"] == record["optimal"] and result["reason"] == record["reason"],
            "Replay disagrees with rollout")
    return dict(actions=moves, **record)


def summarize(exams, name):
    attempts = [e["runs"][name] for e in exams]
    episodes = [r for records in attempts for r in records]
    require(all(len(seq) == ROUNDS for seq in attempts), "Incomplete draw")
    return dict(exams=len(exams), passed=sum(all(r["passed"] for r in seq) for seq in attempts),
                rounds=len(episodes), correct=sum(r["passed"] for r in episodes),
                actions=sum(len(r["actions"]) for r in episodes),
                errors=dict(Counter(r["error"] for r in episodes if r["error"])),
                failures=dict(Counter(r["condition"] for r in episodes if not r["passed"])))


def evaluate(phase, draws, policies, hashes, score, dev=None, lock=None):
    evidence = read("training_preferences.json")
    fit = {digest(case) for i in range(evidence["first"], evidence["first"] + evidence["draws"])
           for case in sample_split(i, "fit")}
    validation = {v for exam in dev["exams"] for v in exam["tables"]} if dev else set()
    before = score.comparisons
    exams = []
    for draw in draws:
        cases = sample_split(draw, phase)
        runs = {name: [episode(case, weights, score) for case in cases]
                for name, weights in policies.items()}
        exams.append(dict(draw=str(draw), runs=runs, tables=[digest(case) for case in cases]))
    tables = [v for e in exams for v in e["tables"]]
    grades = score.comparisons - before
    require(grades == len(draws)*ROUNDS*len(policies), "Missing SDK verdict")
    repeat = dict(total=len(tables), distinct=len(set(tables)),
                  seen_in_fit=sum(t in fit for t in tables),
                  seen_in_dev=sum(t in validation for t in tables))
    report = dict(format="heirloom.adapter_exam/1", phase=phase, artifacts=hashes,
                  sources=inputs(), freeze=lock, sdk=version("agent-learning-kit"),
                  grades=grades, observations=repeat, exams=exams,
                  totals={name: summarize(exams, name) for name in policies})
    return dict(report, version=fingerprint(report))


def check_dev(report, hashes):
    require(report["version"] == fingerprint({k:v for k,v in report.items() if k != "version"})
            and report["phase"] == "dev" and report["sources"] == inputs()
            and report["artifacts"] == hashes and report["grades"] == len(DEV) * ROUNDS * 5
            and [e["draw"] for e in report["exams"]] == [str(i) for i in DEV],
            "Dev evidence or frozen inputs changed")


def freeze(dev, hashes):
    """Only start a new exam once. Persist draw IDs before the first action."""
    check_dev(dev, hashes)
    if not LOCK.exists():
        def git(*args):
            return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()
        require(not git("status", "--porcelain"), "Commit dev and evaluation files before drawing")
        git("ls-files", "--error-unmatch", *INPUTS, *[
            "data/adapters/" + f for f in ("llama.json", "llama.safetensors", "qwen.json",
                                          "qwen.safetensors", "linear.json", "dev.json")])
        commit = git("rev-parse", "HEAD")
        require(commit == git("rev-parse", "origin/main"), "Push the freeze first")
        save(LOCK, dict(commit=commit, dev=dev["version"],
                        draws=[str(secrets.randbits(128)) for _ in range(TEST)]))
    lock = json.loads(LOCK.read_bytes())
    draws = [int(s) for s in lock["draws"]]
    require(lock["dev"] == dev["version"] and len(draws) == len(set(draws)) == TEST
            and all(0 <= i < 2**128 and i not in DEV and not 81000 <= i < 81096 for i in draws)
            and int(read("trial_actions.json")["draw"]) not in draws, "Draw binding changed")
    return draws, lock


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--sdk", type=Path, required=True)
    parser.add_argument("--phase", choices=("dev", "test"), required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    output = ADAPTERS / (args.phase + ".json")
    require(output.exists() == args.check, "Use --check only for an existing report")
    policies, hashes = load_adapters()
    draws, dev, lock = DEV, None, None
    if args.phase == "test":
        if args.check:
            require(LOCK.exists(), "A replay cannot reserve new draws")
        dev = json.loads((ADAPTERS / "dev.json").read_bytes())
        draws, lock = freeze(dev, hashes)
    score = open_reward(args.sdk.resolve())
    if dev and not args.check:
        require(dev == evaluate("dev", DEV, policies, hashes, score), "Cannot reproduce development")
    report = evaluate(args.phase, draws, policies, hashes, score, dev, lock)
    if args.check:
        require(report == json.loads(output.read_bytes()), "Reproduction failed")
    else:
        save(output, report)
    print(json.dumps({k:report[k] for k in ("phase","version","grades","observations","totals")}, indent=2))


if __name__ == "__main__":
    main()
