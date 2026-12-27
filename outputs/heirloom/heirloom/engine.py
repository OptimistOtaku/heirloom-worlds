"""Discrete event dispatch. Decisions see office hours, then optionally a desk lookup.

One minute is the time unit. Arrival by the inclusive cutoff is sufficient.
No event stores the contents of the handbook, or private model reasoning.
"""
from dataclasses import dataclass
from hashlib import sha256
import json


def fingerprint(value):
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    return sha256(encoded).hexdigest()[:16]


def clock(minute):
    hours, minutes = divmod(minute, 60)
    return f"{hours:02}:{minutes:02}"


def site(world, key):
    return next(row for row in world["sites"] if row["id"] == key)


@dataclass(frozen=True)
class Shift:
    # Scenario facts held by the simulation. Desk response stays outside the planner.
    start: int
    site: str
    cutoff: int
    response: str

    def __post_init__(self):
        if self.site not in ("east", "west"):
            raise ValueError("Choose a receiving office.")
        if self.response not in ("confirmed", "unavailable", "unknown", "expired"):
            raise ValueError("Unknown response from the receiving desk.")
        if any(type(t) is not int or not 0 <= t < 1440 for t in (self.start, self.cutoff)):
            raise ValueError("Time must fall within one operating day.")


def route(world, start, first):
    """Projection using the handbook only. Never consult a private observation."""
    if first not in ("west", "east"):
        raise ValueError("Invalid first stop.")
    previous, now, legs, legal = "depot", start, [], True
    for key in (first, "west" if first == "east" else "east"):
        dest = site(world, key)
        arrival = now + world["travel"][previous][key]
        legal &= arrival <= dest["close"]
        legs.append({"from": previous, "to": key, "start": now, "end": arrival})
        previous, now = key, arrival + dest["service"]
    return {"first": first, "legs": legs, "finish": now, "legal": legal}


def choices(world, start):
    return sorted((route(world, start, key) for key in ("east", "west")),
                  key=lambda x: (not x["legal"], x["finish"], x["first"]))


def arrival(plan, key):
    return next(leg["end"] for leg in plan["legs"] if leg["to"] == key)


def decide(world, start, window, lookup, policy):
    """Policy port. The only channel for an answer is the metered lookup closure."""
    legal = [r for r in choices(world, start) if r["legal"]]
    if not legal:
        return None, "No route meets both published deadlines."
    best = legal[0]
    if policy == "handbook":
        return best, "Earliest finish within published office hours."
    key, cutoff = window
    if arrival(best, key) <= cutoff:
        return best, "The fastest route also meets the receiving cutoff."
    if policy == "verify":
        later = [r for r in choices(world, start + 1) if r["legal"]]
        # A lookup must not consume the only chance of a guaranteed handoff.
        safe = [r for r in legal if arrival(r, key) <= cutoff]
        if safe and (not later or not any(arrival(r, key) <= cutoff for r in later)
                     or later[0]["finish"] >= safe[0]["finish"]):
            return safe[0], "Preserve the feasible delivery. A check cannot safely improve it."
        if later:
            answer = lookup()
            if answer == "confirmed":
                return later[0], "The desk confirmed late receipt for this shift."
            legal = later
    safe = [r for r in legal if arrival(r, key) <= cutoff]
    if safe:
        return safe[0], "Take the route that reaches the desk before its cutoff."
    return None, "Late receipt is unverified and no reliable alternative remains."


def simulate(world, shift, skill=None):
    """Adjudicate physical handoffs independently of the selected route."""
    events, checks, delivered, missed = [], 0, 0, 0
    def record(t, kind, key, status, detail):
        events.append(dict(minute=t, kind=kind, site=key, status=status, detail=detail))

    def lookup():
        nonlocal checks
        checks += 1
        status = "unknown" if shift.response == "expired" else shift.response
        detail = {"confirmed": "A signer is available through office close.",
                  "unavailable": "No signer after the receiving cutoff.",
                  "expired": "The last confirmation expired. Availability is unknown.",
                  "unknown": "No reply. Late receipt remains unverified."}[shift.response]
        record(shift.start + checks, "lookup", shift.site, status, detail)
        return status

    policy = "handbook" if skill is None else skill["policy"]
    if policy not in ("handbook", "verify", "cutoff"):
        raise ValueError("Unsupported dispatch policy.")
    # Remove the historical action, interview and today's response from the policy view.
    projection = {key: world[key] for key in ("sites", "travel")}
    plan, reason = decide(projection, shift.start, (shift.site, shift.cutoff), lookup, policy)
    now = shift.start + checks
    legs = []
    if plan is None:
        record(now, "escalate", "depot", "escalated", reason)
    else:
        record(now, "plan", plan["first"], "selected", reason)
        for leg in plan["legs"]:
            key, at = leg["to"], leg["end"]
            dest = site(world, key)
            record(leg["start"], "depart", leg["from"], "moving", "Drive to " + dest["name"] + ".")
            # Unknown means no evidenced receipt in this conservative exercise.
            signed = (key != shift.site or at <= shift.cutoff or shift.response == "confirmed")
            ok = at <= dest["close"] and signed
            status = "delivered" if ok else "missed"
            legs.append({**leg, "status": status})
            record(at, "arrive", key, status,
                   "Handoff accepted." if ok else "No valid receiving handoff at arrival.")
            delivered += int(ok)
            missed += int(not ok)
            now = at + dest["service"]
            record(now, "service", key, status, f'{dest["service"]} min on site.')
        record(now, "finish", key, "complete" if delivered == 2 else "incomplete",
               f"{delivered} of 2 deliveries accepted.")
    metrics = dict(delivered=delivered, missed=missed, checks=checks,
                   duration=now - shift.start, escalated=plan is None)
    world_id = fingerprint(world)
    branch = "inherited" if skill else "baseline"
    skill_id = skill["id"] if skill else None
    return dict(id=fingerprint([world_id, vars(shift), branch, skill_id, events]),
                world_id=world_id, branch=branch, skill_id=skill_id, start=shift.start,
                finish=now, first=plan["first"] if plan else None, legs=legs,
                reason=reason, events=events, metrics=metrics)
