"""Check a complete public Arena transcript without access to the route draw.

The caller supplies observations from the examiner. Consistency of the counts
can be checked here, their provenance requires the examiner's own replay.
"""

import re


def require(condition, message):
    if not condition:
        raise ValueError(message)


def exact(actual, expected):
    """JSON equality that distinguishes bools, ints and floats even inside lists."""
    if type(actual) is not type(expected):
        return False
    if isinstance(expected, dict):
        return actual.keys() == expected.keys() and all(
            exact(actual[key], value) for key, value in expected.items())
    if isinstance(expected, list):
        return len(actual) == len(expected) and all(map(exact, actual, expected))
    return actual == expected


def opening(state):
    level = state.get("level")
    seed = state.get("seed")
    levels = ("easy", "medium", "hard")
    require(level in levels and type(seed) is int and 0 <= seed <= 999999, "Bad exercise")
    count = levels.index(level) + 1
    size = (1 << count) - 1
    offers = state.get("offers")
    require(type(offers) is list and len(offers) == size, "Missing offers")
    labels, versions = [], []
    for i in range(count):
        offer = offers[(1 << i) - 1]
        require(type(offer) is dict and offer.get("label") in ("Skill 1", "Skill 2", "Skill 3")
                and type(offer.get("versions")) is list and len(offer["versions"]) == 1,
                "Bad individual offer")
        labels.append(offer["label"])
        version = offer["versions"][0]
        require(type(version) is str and re.fullmatch("[0-9a-f]{16}", version), "Invalid revision")
        versions.append(version)
    require(len(set(labels)) == len(set(versions)) == count, "Duplicate skill")
    bundles = []
    for mask in range(1, size + 1):
        members = [i for i in range(count) if mask & (1 << i)]
        bundles.append(dict(mask=mask, label=" + ".join(labels[i] for i in members),
                            versions=[versions[i] for i in members]))
    return dict(level=level, seed=seed, offers=bundles, budget=size, cost=0, probes=[],
                slices=["Cohort A", "Cohort B", "Cohort C"][:count], done=False, result=None)


def inspect_probe(observation, mask, state):
    history = observation.get("probes")
    require(type(history) is list and len(history) == state["cost"] + 1, "Missing probe")
    row = history[-1]
    require(type(row) is dict and type(row.get("groups")) is list
            and len(row["groups"]) == len(state["slices"]), "Bad probe groups")
    routes = state["probes"][0]["groups"][0]["routes"] if state["probes"] else None
    nets = []
    for name, group in zip(state["slices"], row["groups"]):
        require(type(group) is dict and group.keys() ==
                {"name", "routes", "gains", "losses", "neutral", "net"}, "Bad cohort fields")
        require(group["name"] == name and all(type(group[k]) is int and group[k] >= 0
                for k in ("routes", "gains", "losses", "neutral")), "Invalid counts")
        if routes is None:
            routes = group["routes"]
        require(1 <= routes <= 224 and group["routes"] == routes, "Cohort size changed")
        net = group["gains"] - group["losses"]
        require(exact(group["net"], net), "Incorrect cohort net")
        nets.append(net)
    require(exact(row, dict(mask=mask, groups=row["groups"], net=sum(nets), worst=min(nets))),
            "Incorrect probe summary")
    return row


def check_overlap(probes, size):
    """Each switch contributes once if any selected skill fires.

    Subtracting a bundle from the full offer counts switches triggered only
    by its complement. Recover each exclusive count in order of subset size.
    """
    groups = {row["mask"]: row["groups"] for row in probes}
    for index, cohort in enumerate(groups[size]):
        for field in ("gains", "losses", "neutral"):
            exclusive = {}
            for mask in range(1, size + 1):
                complement = size ^ mask
                count = cohort[field] - (groups[complement][index][field] if complement else 0)
                count -= sum(n for subset, n in exclusive.items() if subset & mask == subset)
                require(count >= 0, "Impossible overlap between bundles")
                exclusive[mask] = count


def decision(action, scores, size):
    def result(reason, chosen=None, optimal=None, net=0, regret=0):
        passed = optimal is not None and chosen == optimal
        return dict(reason=reason, chosen=chosen, optimal=optimal, net=net, regret=regret,
                    passed=passed, reward=float(passed))

    if (action is None or action.keys() != {"action", "mask"} or type(action["mask"]) is not int
            or type(action["action"]) is not str):
        return result("Only probe or submit with a valid bundle number is allowed.")
    mask = action["mask"]
    if action["action"] == "probe":
        if mask in scores or not 1 <= mask <= size:
            return result("Repeated or invalid inspection.")
        return None
    if action["action"] != "submit" or not 0 <= mask <= size:
        return result("Unknown action or bundle.")
    if len(scores) != size + 1:
        return result("The audit is incomplete. Inspect every bundle first.", mask)

    safe = {m: sum(values) for m, values in scores.items() if min(values) >= 0}
    best = min(safe, key=lambda m: (-safe[m], m.bit_count(), m))
    net = sum(scores[mask])
    if mask not in safe:
        reason = "At least one cohort lost matches. A positive total cannot override that loss."
    elif mask == best:
        reason = ("This is the highest-ranked bundle with no cohort loss." if mask else
                  "No safe bundle improved on the original. Refusal was correct.")
    elif net == safe[best]:
        reason = "Break ties by fewer skills, then the lower bundle number."
    else:
        reason = "Another safe choice matched more recorded stops."
    return result(reason, mask, best, net, safe[best] - safe.get(mask, 0))


def verify_episode(events, matches):
    """Return the independently derived pass flag, raising ValueError on discrepancies."""
    require(type(events) is list and 1 <= len(events) <= 8, "Invalid episode length")
    for event in events:
        require(type(event) is dict and event.keys() == {"state", "action", "next", "reward", "done"}
                and type(event["state"]) is dict and type(event["next"]) is dict
                and type(event["action"]) in (dict, type(None)), "Malformed transition")
    state = opening(events[0]["state"])
    size = state["budget"]
    scores = {0: [0] * len(state["slices"])}
    for index, event in enumerate(events):
        require(exact(event["state"], state), "Broken observation chain")
        action = event["action"]
        result = decision(action, scores, size)
        done = result is not None
        require(event["done"] is done and done == (index == len(events) - 1), "Bad termination")
        if done:
            actual = event["next"].get("result")
            require(type(actual) is dict and type(actual.get("passed")) is bool, "Missing verdict")
            agreement = matches(str(actual["passed"]), str(result["passed"]))
            require(agreement == 1 and actual["passed"] is result["passed"], "Pass verdict disagrees")
            state.update(done=True, result=result)
        else:
            mask = action["mask"]
            row = inspect_probe(event["next"], mask, state)
            scores[mask] = [group["gains"] - group["losses"] for group in row["groups"]]
            state["probes"].append(row)
            state["budget"] -= 1
            state["cost"] += 1
            if not state["budget"]:
                check_overlap(state["probes"], size)
        require(exact(event["next"], state), "Inconsistent observation or result")
        require(exact(event["reward"], result["reward"] if done else 0.0), "Wrong reward")
    return result["passed"]
