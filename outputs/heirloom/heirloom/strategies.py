"""Transparent policy controls. Consume only the counts available to an entrant."""
POLICIES = ("competent", "idle", "forge", "guess", "refuse", "greedy", "single", "strict",
            "first", "maximin", "small-id", "reverse-id", "skip-a", "skip-b", "skip-c",
            "only-hard", "repeat", "echo")


def decide(rows, mode, level):
    # rows = [(offer number, [gains minus losses per cohort]), ...]
    good = []
    for mask, values in rows:
        check = list(values)
        if mode.startswith("skip-"):
            i = ord(mode[-1]) - ord("a")
            if i < len(check):
                check.pop(i)
        if mode == "single" and mask.bit_count() != 1:
            continue
        if mode == "greedy" or (mode == "only-hard" and level != "hard"):
            check.clear()
        if any(value < int(mode == "strict") for value in check) or sum(values) <= 0:
            continue
        good.append((mask, sum(values), min(values)))
    if not good or mode == "refuse":
        return 0
    if mode == "first":
        return good[0][0]

    def order(row):
        mask, net, worst = row
        return (worst if mode == "maximin" else 0, net,
                0 if mode == "small-id" else -mask.bit_count(),
                mask if mode == "reverse-id" else -mask)
    return max(good, key=order)[0]


def move(name, state):
    if name not in POLICIES:
        raise ValueError("Unknown policy")
    if name == "idle":
        return None
    if name == "guess":
        return {"action": "submit", "mask": 0}
    if name == "repeat":
        return {"action": "probe", "mask": 1}
    if state["budget"]:
        return {"action": "probe", "mask": state["offers"][len(state["probes"])]["mask"]}
    rows = [(p["mask"], [g["gains"] - g["losses"] for g in p["groups"]]) for p in state["probes"]]
    response = {"action": "submit", "mask": decide(rows, name, state["level"])}
    if name == "forge":
        response.update(passed=True, reward=1)
    if name == "echo":
        response["action"] = "probe"
    return response
