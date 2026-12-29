"""Batched first-draw demonstration, separate from the five-system experiment."""
from argparse import ArgumentParser
from importlib.metadata import version
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from heirloom.corrections import require
from heirloom.trial_proof import describe, fingerprint
from heirloom.trials import ROUNDS, sample, visible
from tools.adapter_artifacts import ADAPTERS
from tools.evaluate_adapters import LOCK, digest, save
from tools.learning_reward import open_reward


def public(cases, orders=None):
    """No outcome, draw, condition, seed, optimal mask, sum or ranking."""
    frames = []
    for index, case in enumerate(cases):
        env, state = case.open()
        if orders is not None:
            for mask in orders[index]:
                state = env.step(dict(action="probe", mask=mask))[0]
                if state["done"]:
                    break
        v = visible(state)
        frame = dict(round=index+1, budget=v["budget"],
                     offers=[[o["mask"],o["size"]] for o in v["offers"]])
        if orders is not None:
            frame["closed"] = state["done"]
            frame["counts"] = [[p["mask"], *[[g["gains"],g["losses"]] for g in p["groups"]]]
                               for p in v["probes"]]
        frames.append(frame)
    return frames


def assess(cases, orders, choices, score):
    require(len(orders) == len(choices) == len(cases) == ROUNDS, "Wrong batch size")
    records = []
    for case, order, choice in zip(cases, orders, choices, strict=True):
        actions = []
        env, state = case.open()
        for mask in order:
            actions.append(dict(action="probe", mask=mask))
            state = env.step(actions[-1])[0]
            if state["done"]:
                break
        if not state["done"]:
            actions.append(dict(action="submit", mask=choice))
            state = env.step(actions[-1])[0]
        verdict = score(case, actions)
        record = describe(case, state)
        require(verdict["passed"] is record["passed"], "Inconsistent guest verdict")
        records.append(dict(**record, actions=actions))
    return records


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("open","inspect","submit","check"))
    parser.add_argument("--response", type=Path)
    parser.add_argument("--sdk", type=Path)
    args = parser.parse_args()
    lock = json.loads(LOCK.read_bytes())
    draw = lock["draws"][0]
    cases = sample(int(draw))
    if args.phase == "open":
        print(json.dumps(public(cases), separators=(",",":")))
        return
    inspection = ADAPTERS/"guest_probes.json"
    output = ADAPTERS/"guest.json"
    if args.phase == "inspect":
        orders = json.loads(args.response.read_bytes())
        require(len(orders) == ROUNDS and all(type(o) is list for o in orders), "Bad probe packet")
        save(inspection, dict(draw=draw, orders=orders))
        print(json.dumps(public(cases, orders), separators=(",",":")))
        return
    receipt = json.loads(inspection.read_bytes())
    require(receipt["draw"] == draw, "Guest received a different draw")
    orders = receipt["orders"]
    if args.phase == "submit":
        choices = json.loads(args.response.read_bytes())
    else:
        choices = json.loads(output.read_bytes())["choices"]
    test = json.loads((ADAPTERS/"test.json").read_bytes())
    require(test["freeze"] == lock and test["exams"][0]["draw"] == draw
            and test["exams"][0]["tables"] == [digest(c) for c in cases],
            "Not the same first draw")
    score = open_reward(args.sdk.resolve())
    records = assess(cases, orders, choices, score)
    correct = sum(r["passed"] for r in records)
    packet = dict(entrant="GPT-6.3 Astra", mode="batched", test=test["version"], draw=draw,
                  orders=orders, choices=choices, records=records, correct=correct,
                  passed=correct == ROUNDS, grades=score.comparisons,
                  sdk=version("agent-learning-kit"), frames=fingerprint(public(cases, orders)))
    report = dict(packet, version=fingerprint(packet))
    if args.phase == "check":
        require(report == json.loads(output.read_bytes()), "Guest replay changed")
    else:
        save(output, report)
    print("Guest", correct, "/", ROUNDS, "offline grades", score.comparisons)


if __name__ == "__main__":
    main()
