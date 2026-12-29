"""Portable structured decoder. No examiner imports or knowledge of its grading rule."""
from math import fsum, isfinite


ATOMS = (
    "Probe an offer absent from the inspection history.",
    "Probe an offer present in the inspection history.",
    "Submit a choice with unused inspection budget.",
    "Submit a choice with zero remaining inspection budget.",
    "One unit of positive change in a route group.",
    "One unit of negative change in a route group.",
    "One additional skill in the proposed change.",
    "One unit higher bundle identifier.",
)


def candidates(state):
    """All advertised probes, even repeats, and all submissions at every step."""
    tested = {r["mask"]: r["groups"] for r in state["probes"]}
    for o in state["offers"]:
        mask = o["mask"]
        yield ("probe", mask), (int(mask not in tested), int(mask in tested), 0, 0, 0, 0, 0, 0)
    for o in [dict(mask=0, size=0), *state["offers"]]:
        mask = o["mask"]
        # Symmetric two-channel encoding of signed changes. No safety flag, threshold
        # or bundle elimination. Both the magnitude and sign of each price are learned.
        delta = [g["gains"] - g["losses"] for g in tested.get(mask, [])]
        yield ("submit", mask), (0, 0, int(state["budget"] > 0), int(state["budget"] == 0),
                                sum(max(0, n) for n in delta), sum(max(0, -n) for n in delta),
                                o["size"], mask)


def action(weights, state):
    if len(weights) != len(ATOMS) or not all(isfinite(v) for v in weights):
        raise ValueError("Invalid logit vector")
    def utility(row):
        return fsum(a * b for a, b in zip(weights, row[1]))
    (kind, mask), _ = max(candidates(state), key=utility)
    return dict(action=kind, mask=mask)
