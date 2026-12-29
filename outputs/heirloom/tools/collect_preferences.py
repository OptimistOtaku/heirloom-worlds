"""Generate training comparisons from actual ALK terminal rewards on discovery routes."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from heirloom.action_policy import ATOMS, candidates
from heirloom.arena import read
from heirloom.learning_cases import sample_split
from heirloom.trials import visible
from tools.learning_reward import open_reward


def failed_patterns():
    # Extract action sequences only. Discard observations, outcomes, exam draws and answers.
    failures = Counter()
    for run in read("trial_actions.json")["agents"]:
        if run["mode"] == "live" and not run["passed"]:
            failures.update(tuple((a["action"], a["mask"]) for a in seq) for seq in run["choices"])
    return failures


def compare(case, score, failed, pairs):
    env, state = case.open()
    prefix, states = [], []
    for offer in state["offers"]:
        states.append(visible(state))
        probe = dict(action="probe", mask=offer["mask"])
        prefix.append(probe)
        state, _, _, _ = env.step(probe)
    states.append(visible(state))
    # Explore all terminal submissions. Learn exclusively from binary outcomes.
    attempts = {}
    for m in range(len(prefix) + 1):
        actions = prefix + [dict(action="submit", mask=m)]
        attempts[m] = score(case, actions)["reward"]
    if sum(attempts.values()) != 1:
        raise ValueError("Expected a single rewarded choice")
    winner = next(m for m, reward in attempts.items() if reward == 1)

    def record(i, loser, count):
        obs = states[i]
        rows = dict(candidates(obs))
        best = ("submit", winner) if i == len(prefix) else ("probe", prefix[i]["mask"])
        if best != loser:
            pairs[tuple(x - y for x, y in zip(rows[best], rows[loser]))] += count

    for m, reward in attempts.items():
        if not reward:
            record(len(prefix), ("submit", m), 1)
    # Restart the models' exact failed moves on *new* practice cases. Some actions
    # that failed before will now be accepted. Never give those a negative label.
    for moves, frequency in failed.items():
        trace = [dict(action=k, mask=m) for k, m in moves]
        if trace[:-1] != prefix[:len(trace)-1]:
            raise ValueError("A failed sequence needs its own observation history")
        if score(case, trace)["reward"] == 0:
            record(len(moves)-1, moves[-1], frequency)
    # Repeated inspections after a full audit are also possible actions.
    if score(case, prefix + [prefix[-1]])["reward"] == 0:
        record(len(prefix), ("probe", prefix[-1]["mask"]), 1)
    # The uninspected submission failure can recur late in the audit, when a
    # partially observed choice already has substantial evidence behind it.
    if len(prefix) > 1:
        for probe in prefix[:-1]:
            early = dict(action="submit", mask=probe["mask"])
            if not score(case, prefix[:-1]+[early])["reward"]:
                record(len(prefix)-1, ("submit", probe["mask"]), 1)


def collect(sdk, count):
    failed = failed_patterns()
    score = open_reward(sdk)
    pairs = Counter()
    for i in range(count):
        for case in sample_split(81000+i, "fit"):
            compare(case, score, failed, pairs)
        if i % 8 == 7:
            print(i+1, "draws,", score.comparisons, "ALK episodes", flush=True)
    result = dict(format="heirloom.preferences/1", atoms=list(ATOMS), split="fit", first=81000,
                  draws=count, episodes=score.comparisons, failed_patterns=len(failed),
                  failed_runs=sum(failed.values()), pairs=[[list(row), n] for row,n in sorted(pairs.items())],
                  source=sha256((ROOT/"data/lesson_discover.bin").read_bytes()).hexdigest())
    if not pairs or any(not any(row) for row in pairs):
        raise ValueError("Empty or contradictory supervision")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sdk", type=Path, required=True)
    parser.add_argument("--draws", type=int, default=96)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    result = collect(args.sdk, args.draws)
    with args.out.open("x", encoding="utf8", newline="\n") as f:
        json.dump(result,f,separators=(",",":"))
        f.write("\n")
    print(len(result["pairs"]), "unique contrasts")
