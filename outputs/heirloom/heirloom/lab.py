"""A finite hypothesis learner, prompted expert review, and paired evaluations."""
from dataclasses import asdict
import json

from .engine import Shift, choices, decide, fingerprint, simulate, site


HYPOTHESES = {
    "handbook": "Fastest legal route",
    "imitate": "Repeat the demonstrated order",
    "cutoff": "Treat receiving hours as fixed",
    "verify": "Check for a late signer when it matters",
}


def _predict(world, shift, rule):
    if rule == "imitate":
        return world["expert_first"]
    plan, _ = decide(world, shift.start, (shift.site, shift.cutoff),
                     lambda: shift.response, rule)
    return plan["first"] if plan else "escalate"


def _probes(world, lesson):
    """Counterfactuals change a single variable and span the shift boundary."""
    yield "A signer agrees to stay through closing", Shift(
        lesson.start, lesson.site, lesson.cutoff, "confirmed")
    for change in (-30, -15, 15, 30, -60, 60):
        start = lesson.start + change
        if 0 <= start < 1440 and any(x["legal"] for x in choices(world, start)):
            yield f"Departure is {abs(change)} min " + ("earlier" if change < 0 else "later"), Shift(
                start, lesson.site, lesson.cutoff, "unavailable")


def interview(world, lesson, answers):
    """Filter by consistent labels. Split surviving hypotheses as evenly as possible."""
    if lesson.start != world["start"] or lesson.response != "unavailable":
        raise ValueError("Teach from the recorded departure and the no-signer example.")
    if type(answers) is not list or len(answers) > 4:
        raise ValueError("Invalid set of contrast answers.")
    survivors = [rule for rule in HYPOTHESES
                 if _predict(world, lesson, rule) == world["expert_first"]]
    if not any(x["legal"] and x["first"] == world["expert_first"]
               for x in choices(world, lesson.start)):
        raise ValueError("The observed order violates office hours. Review the source conflict.")
    probes = list(_probes(world, lesson))
    evidence = []
    question = None
    for turn in range(len(answers) + 1):
        best, question = 0, None
        for title, shift in probes:
            by_rule = {r: _predict(world, shift, r) for r in survivors}
            labels = list(by_rule.values())
            # Expected elimination under a uniform prior, up to a constant factor.
            score = len(labels)**2 - sum(labels.count(x)**2 for x in set(labels))
            if score > best:
                best = score
                question = dict(title=title, shift=asdict(shift), predictions=by_rule)
        if turn == len(answers):
            break
        if not question or answers[turn] not in ("east", "west", "escalate", "neither"):
            raise ValueError("The question has changed. Restart the interview.")
        evidence.append({"shift": question["shift"], "label": answers[turn]})
        survivors = [r for r in survivors if question["predictions"][r] == answers[turn]]

    policy = survivors[0] if len(survivors) == 1 else None
    candidate = None
    if policy in ("cutoff", "verify"):
        candidate = {
            "format": "heirloom.dispatch/1",
            "policy": policy,
            "title": HYPOTHESES[policy],
            "requires": ["office_hours", "travel", "service", "receiving_cutoff"]
                        + (["desk_lookup"] if policy == "verify" else []),
            "evidence_id": fingerprint([world, asdict(lesson), evidence]),
            "scope": "Two-office delivery shifts. Arrival deadline. One-minute lookup.",
        }
        candidate["id"] = fingerprint(candidate)
    if question:
        # Hide which policy recommends each option until the operator answers.
        question.pop("predictions")
        question["options"] = choices(world, question["shift"]["start"])
    return dict(remaining=[HYPOTHESES[p] for p in survivors], question=question,
                evidence=evidence, candidate=candidate)


def _fresh_successor(world, shift, package):
    """Start from a serialized packet and a clean operational view, without interview data."""
    fresh = json.loads(json.dumps(package))
    key = fresh.pop("id")
    if (key != fingerprint(fresh) or fresh["format"] != "heirloom.dispatch/1"
            or fresh["policy"] not in ("verify", "cutoff")):
        raise ValueError("Unsupported skill package.")
    return simulate(world, shift, {"policy": fresh["policy"], "id": key})


def compare(world, shift, package):
    return {"scenario": asdict(shift), "baseline": simulate(world, shift),
            "inherited": _fresh_successor(world, shift, package)}


def practice(world, lesson, package):
    """Public regression cases, kept separate from the training probes. No sealed benchmark."""
    other = "east" if lesson.site == "west" else "west"
    base = lesson.start
    def bounded(m):
        return max(0, min(1439, m))
    scenarios = [
        ("Shorter receiving shift", Shift(base, lesson.site, bounded(lesson.cutoff-3), "unavailable")),
        ("Late signer", Shift(bounded(base+3), lesson.site, lesson.cutoff, "confirmed")),
        ("Early departure", Shift(bounded(base-42), lesson.site, lesson.cutoff, "unknown")),
        ("No response", Shift(bounded(base+4), lesson.site, lesson.cutoff, "unknown")),
        ("Stale confirmation", Shift(bounded(base+5), lesson.site, lesson.cutoff, "expired")),
        ("Other desk closed", Shift(base, other, bounded(base+3), "unavailable")),
    ]
    return [{"title": title, **compare(world, shift, package)} for title, shift in scenarios]


def exercise(world, data):
    """Recompute the training record on each request. Never trust a client-supplied policy."""
    plans = choices(world, world["start"])
    result = {"world": world, "plans": plans, "world_id": fingerprint(world)}
    if not data.get("lesson"):
        return result
    lesson = Shift(**data["lesson"])
    state = interview(world, lesson, data.get("answers", []))
    result.update(interview=state, demonstration=simulate(world, lesson))
    if data.get("approval"):
        package = state["candidate"]
        if not package or data["approval"] != package["id"]:
            raise ValueError("Approval does not match the current lesson. Review the skill again.")
        shift = Shift(**data["scenario"]) if data.get("scenario") else lesson
        result.update(comparison=compare(world, shift, package),
                      practice=practice(world, lesson, package))
    return result
