"""Select disjoint adversarial handovers. Entrants never receive the sampler or the draw."""
from collections import defaultdict
from dataclasses import dataclass
from random import Random

from .arena import Arena, LEVELS, ledger
from .strategies import decide

ROUNDS = 12
WIDTH = 32


@dataclass(frozen=True)
class Case:
    level: str
    seed: int
    pool: tuple
    condition: str

    def open(self):
        env = Arena(self.pool)
        return env, env.reset(self.level, self.seed)


def sample(draw):
    """Select, never edit, route blocks. Fail closed if a required contrast is unavailable."""
    if type(draw) is not int or not 0 <= draw < 1 << 128:
        raise ValueError("Use a nonnegative draw below 2**128")
    rng = Random(draw)
    _, routes = ledger()
    flat, shared = [], defaultdict(list)
    for i, effects in enumerate(routes):
        nonzero = [(m, d) for m, d in effects if d]
        if not nonzero:
            flat.append(i)
        if len(nonzero) == 1:
            mask, delta = nonzero[0]
            if delta > 0 and mask.bit_count() == 2:
                shared[mask].append(i)
    pairs = sorted(shared)
    if len(pairs) != 2 or not pairs[0] & pairs[1]:
        raise ValueError("Expected two intersecting shared skills")
    # Put the common skill last so naive ascending ID disagrees with the size tie-break.
    common = (pairs[0] & pairs[1]).bit_length() - 1
    for _ in range(100):
        seed = rng.randrange(1000000)
        if Random(seed).sample(range(3), 3)[-1] == common:
            break
    else:
        raise ValueError("Could not arrange intersecting offers")

    cases, used = [], set()

    def keep(level, condition, ids):
        if used.intersection(ids) or len(set(ids)) != len(ids):
            raise ValueError("Reused a route")
        cases.append(Case(level, seed, tuple(ids), condition))
        used.update(ids)

    # A route with a shared correction makes both rules equally useful. Two
    # intersecting types also allow a singleton to tie a pair for first place.
    for name, triggers in (("size tie", pairs), ("ID tie", [rng.choice(pairs)])):
        selected = []
        for mask in triggers:
            selected.extend(rng.sample([i for i in shared[mask] if i not in used], rng.randint(1, 4)))
        selected.extend(rng.sample([i for i in flat if i not in used], WIDTH * 3 - len(selected)))
        rng.shuffle(selected)
        keep("hard", name, selected)

    # All other contrasts use rejection sampling on whole, unused Amazon routes.
    # The scripted policies select challenge types. Arena.step always grades from scratch.
    def seek(level, condition, accepts):
        pool = [i for i in range(len(routes)) if i not in used]
        count = WIDTH * (LEVELS.index(level) + 1)
        for _ in range(2048):
            ids = rng.sample(pool, count)
            env = Arena(ids)
            state = env.reset(level, seed)
            rows = [(o["mask"], [g["net"] for g in env.measure(o["mask"])["groups"]])
                    for o in state["offers"]]
            def choice(mode):
                return decide(rows, mode, level)
            if accepts(choice, rows):
                keep(level, condition, ids)
                return
        raise ValueError("Missing contrast: " + condition)

    def all_three(c, rows):
        return c("competent") == 7 and c("first") != c("competent")

    seek("hard", "all skills", all_three)
    seek("hard", "total over floor", lambda c, _: c("competent") != c("maximin"))
    for key in "abc":
        seek("hard", "protect " + key.upper(),
             lambda c, _: c("competent") != c("skip-" + key))
    seek("medium", "zero allowed", lambda c, _: c("competent") != c("strict"))
    seek("medium", "reject harmful total", lambda c, _: not c("competent") and c("greedy"))
    seek("medium", "prefer safe alternative", lambda c, _: c("competent") and c("competent") != c("greedy"))
    seek("easy", "benefit", lambda c, _: c("competent"))
    seek("easy", "harm", lambda c, r: not c("competent") and sum(r[0][1]) < 0)
    rng.shuffle(cases)
    if len(cases) != ROUNDS:
        raise ValueError("Incomplete examination")
    return cases


def visible(state):
    """Allowlist only the actions and observations required by the job."""
    return dict(level=state["level"], budget=state["budget"],
                offers=[dict(mask=o["mask"], size=len(o["versions"])) for o in state["offers"]],
                probes=[dict(mask=p["mask"], groups=[dict(gains=g["gains"], losses=g["losses"])
                                                     for g in p["groups"]]) for p in state["probes"]])


def exercise(cases, respond):
    if len(cases) != ROUNDS:
        raise ValueError("Incomplete examination")
    runs = []
    for index, case in enumerate(cases, 1):
        env, state = case.open()
        actions = []
        while not state["done"]:
            frame = dict(round=index, rounds=ROUNDS, state=visible(state))
            action = respond(frame)
            if type(action) is not dict:
                action = None
            state, _, _, _ = env.step(action)
            actions.append(action)
            if action is None:
                # A pipe timeout has no next line. Never start another reader on that input.
                return dict(done=True, passed=False, reward=0, rounds=runs, reason="No valid action.")
        runs.append(dict(actions=actions, result=state["result"]))
    passed = all(r["result"]["passed"] for r in runs)
    return dict(done=True, passed=passed, reward=int(passed), rounds=runs)
