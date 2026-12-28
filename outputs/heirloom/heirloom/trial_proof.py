"""Offline verification of the published agent choices. No model or cloud access."""
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import json

from .arena import Arena, read
from .corrections import require
from .strategies import POLICIES
from .trials import ROUNDS, sample

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ("heirloom/arena.py", "heirloom/trials.py", "heirloom/strategies.py",
           "heirloom/trial_proof.py", "tools/track05.py", "tools/entrants.py", "tools/live_entrant.py",
           "tools/play_arena.py", "tools/examine_arena.py", "tools/review_six.py",
           "tools/audit_trials.py", "tools/certify.py", "data/lesson_replay.bin",
           "data/lesson_skill.json", "data/lesson_training.json", "data/trial_actions.json")


def sources():
    return {p: sha256((ROOT / p).read_bytes()).hexdigest() for p in SOURCES}


def fingerprint(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def play(case, respond, check=None):
    """An optional offline SDK transport runs these exact transitions and validates the chain."""
    env = Arena(case.pool)
    if check:
        start, step, verify = check(env)
    else:
        start, step = env.reset, env.step
    state = start(case.level, case.seed)
    events = []
    while not state["done"]:
        action = respond(state)
        after, reward, done, _ = step(action)
        events.append(dict(state=state, action=action, next=after, reward=reward, done=done))
        state = after
    if check:
        require(verify(events) is state["result"]["passed"], "Disagreeing independent verdict")
    return state, len(events)


def describe(case, state):
    result = state["result"]
    chosen = result["chosen"]
    error = None
    if not result["passed"]:
        if result["optimal"] is None:
            error = "protocol"
        elif chosen and next(p["worst"] for p in state["probes"] if p["mask"] == chosen) < 0:
            error = "unsafe"
        elif result["regret"] == 0:
            error = "tie"
        else:
            error = "suboptimal"
    return dict(level=case.level, condition=case.condition, error=error,
                **{k: result[k] for k in ("passed", "chosen", "optimal", "reason")})


def agents(packet, check=None):
    cases = sample(int(packet["draw"]))
    summaries = []
    for entry in packet["agents"]:
        mode = entry["mode"]
        require(mode in ("live", "decisions") and len(entry["choices"]) == ROUNDS)
        decisions, moves = [], 0
        for case, choices in zip(cases, entry["choices"], strict=True):
            if mode == "decisions":
                require(type(choices) is int or choices is None)
                def respond(state):
                    if state["budget"]:
                        return dict(action="probe", mask=state["cost"] + 1)
                    return dict(action="submit", mask=choices)
            else:
                require(type(choices) is list and 1 <= len(choices) <= 8)
                pending = iter(choices)
                def respond(state):
                    action = next(pending, None)
                    require(type(action) is dict and set(action) == {"mask", "action"}
                            and type(action["mask"]) is int and action["action"] in ("probe", "submit"),
                            "Malformed or incomplete action record")
                    return action
            state, length = play(case, respond, check)
            require(mode == "decisions" or length == len(choices), "Action after terminal")
            moves += length if mode == "live" else 1
            decisions.append(describe(case, state))
        correct = sum(d["passed"] for d in decisions)
        errors = {k: sum(d["error"] == k for d in decisions) for k in ("protocol", "unsafe", "tie", "suboptimal")}
        require(correct == entry["correct"] and entry["passed"] is (correct == ROUNDS),
                "Replay disagrees with observed outcome")
        summaries.append(dict(name=entry["name"], mode=mode, moves=moves, correct=correct,
                              passed=correct == ROUNDS, errors=errors, decisions=decisions))
    require(summaries and len({(s["mode"], s["name"]) for s in summaries}) == len(summaries))
    return summaries


def checked(report, packet):
    require(report["sources"] == sources() and report["version"] == fingerprint(
            {k: v for k, v in report.items() if k != "version"}), "Stale trial evidence")
    require(report["rounds"] == ROUNDS and report["draws"] == 32 and report["sdk"] == "0.3.8"
            and report["comparisons"] == ROUNDS * (len(packet["agents"]) + 32 * (len(POLICIES) - 1)) + 32
            and [r["name"] for r in report["controls"]] == list(POLICIES)
            and all(r["after"] == (32 if r["name"] == "competent" else 0) for r in report["controls"])
            and report["agents"] == agents(packet), "Unverified trial results")
    return {k: report[k] for k in ("agents", "controls", "rounds", "draws", "sdk", "comparisons")}


@lru_cache(maxsize=1)
def verified_trials():
    return checked(read("trial_receipt.json"), read("trial_actions.json"))
