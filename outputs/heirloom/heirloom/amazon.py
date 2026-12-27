"""Induce a compact next-stop policy from real demonstrations, then test transfer."""
from dataclasses import dataclass
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import json

DATA = Path(__file__).resolve().parents[1] / "data" / "amazon.json"
GRID = (0, 10, 20, 30, 45, 60, 90, 120, 180, 300, 600)
SPLIT = 9


@dataclass(frozen=True)
class Observation:
    # The successor cannot see the actual next action, service, route or sequence.
    zone: str | None
    inside: list | None
    outside: list | None


def predict(obs, penalty):
    """Travel is stored in tenths of a second. Unknown zone means no adjustment."""
    def order(item):
        key, zone, travel = item
        extra = penalty * 10 if (zone and obs.zone and zone != obs.zone) else 0
        return travel + extra, key
    return min((o for o in (obs.inside, obs.outside) if o), key=order)


def infer(row, penalty):
    return predict(Observation(*row[1:4]), penalty)


def fit(routes):
    # This function receives the training partition only.
    records = [row for route in routes for row in route["decisions"]]
    if not records:
        raise ValueError("Training requires observations.")
    scores = [dict(penalty=p, matches=sum(infer(d, p)[0] == d[4][0] for d in records))
              for p in GRID]
    best = max(scores, key=lambda x: (x["matches"], -x["penalty"]))
    packet = dict(format="heirloom.next-stop/1", metric="estimated travel seconds",
                  feature="zone mismatch when both zones are known", add_seconds=best["penalty"],
                  tie_break="ascending anonymized stop code",
                  scope="One-step imitation only. No operational authority.",
                  support=len(records), routes=len(routes))
    packet["version"] = sha256(json.dumps(packet, sort_keys=True).encode()).hexdigest()[:12]
    return packet, scores


class Successor:
    """A fresh ranking process needs the feature contract and one learned weight."""
    def __init__(self, serialized):
        packet = json.loads(serialized)
        if packet["format"] != "heirloom.next-stop/1" or packet["add_seconds"] not in GRID:
            raise ValueError("Unrecognized skill.")
        version = packet.pop("version")
        if version != sha256(json.dumps(packet, sort_keys=True).encode()).hexdigest()[:12]:
            raise ValueError("Changed skill.")
        self.penalty = packet["add_seconds"]

    def choose(self, observation):
        return predict(observation, self.penalty)


def evaluate(routes, packet):
    successor = Successor(json.dumps(packet))
    summary = []
    cases = []
    for route in routes:
        counts = dict(decisions=len(route["decisions"]), baseline=0, inherited=0, gains=0,
                      losses=0, changed=0, zone_first=0)
        for index, row in enumerate(route["decisions"]):
            obs = Observation(*row[1:4])
            near = predict(obs, 0)
            learned = successor.choose(obs)
            always = obs.inside or obs.outside
            actual = row[4]
            b, s = near[0] == actual[0], learned[0] == actual[0]
            counts["baseline"] += int(b)
            counts["inherited"] += int(s)
            counts["zone_first"] += int(always[0] == actual[0])
            counts["gains"] += int(s and not b)
            counts["losses"] += int(b and not s)
            counts["changed"] += int(learned != near)
            # Replay gallery only shows disagreements where one option matches the driver.
            # The score still includes every single decision, including both-wrong examples.
            if b != s:
                cases.append(dict(route=route["id"], station=route["station"], date=route["date"],
                                  step=index+1, total=len(route["decisions"]), current=row[0],
                                  zone=obs.zone, baseline=near, inherited=learned,
                                  actual=actual, service=row[5], packages=row[6], gain=s))
        summary.append(dict(station=route["station"], date=route["date"], id=route["id"], **counts))
    totals = {k:sum(r[k] for r in summary) for k in counts}
    return dict(totals=totals, routes=summary, cases=cases)


@lru_cache(maxsize=1)
def dataset():
    return json.loads(DATA.read_bytes())


@lru_cache(maxsize=1)
def train():
    source = dataset()
    routes = source["routes"][:SPLIT]
    packet, curve = fit(routes)
    return dict(packet=packet, curve=curve, training=evaluate(routes, packet),
                hashes=source["sha256"], credit=source["credit"], holdout=len(source["routes"])-SPLIT)


@lru_cache(maxsize=1)
def _report():
    return evaluate(dataset()["routes"][SPLIT:], train()["packet"])


def transfer(approval):
    if approval != train()["packet"]["version"]:
        raise ValueError("Review and approve the current skill before transfer.")
    return _report()


def trace(report, branch):
    if branch not in ("baseline", "inherited"):
        raise ValueError("Select a trace.")
    def scores(r):
        return dict(decisions=r["decisions"], matches=r[branch])
    weight = train()["packet"]["add_seconds"] if branch == "inherited" else 0
    return dict(branch=branch, metrics=dict(**scores(report["totals"]), zone_penalty_seconds=weight),
                events=[dict(kind="route", **scores(r)) for r in report["routes"]])
