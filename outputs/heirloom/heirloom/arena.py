"""A bounded local RL environment. The job is to audit a proposed operational handover."""
from copy import deepcopy
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
from random import Random
import struct
import zlib

from .corrections import require
from .recipient import packet

DATA = Path(__file__).resolve().parents[1]/"data"
LEVELS = ("easy","medium","hard")


def read(name):
    return json.loads((DATA/name).read_bytes())


def rules_by_example():
    skill,training = read("lesson_skill.json"),read("lesson_training.json")
    make = lambda rules: packet(skill["base_version"],skill["schema"],rules)
    require(make(skill["rules"])==skill and training["version"]==skill["version"])
    versions = {make([r])["version"]:r for r in skill["rules"]}
    passed = {item["card"]:item["version"] for item in training["probes"] if item["passed"]}
    order = [passed[c["id"]] for c in training["cards"] if c["id"] in passed]
    require(len(order)==3 and set(order)==set(versions))
    return tuple(dict(example=i,version=v,**versions[v]) for i,v in enumerate(order,1))


@lru_cache(maxsize=1)
def ledger():
    """Rebuild per-route effects from action bits and scoring keys. Each switch counts once."""
    blob = (DATA/"lesson_replay.bin").read_bytes()
    report = read("lessons.json")
    require(sha256(blob).hexdigest()==report["replay_sha256"])
    raw = zlib.decompress(blob)
    n = sum(report["lengths"])
    require(len(raw)==9*n and n==430179 and len(report["lengths"])==3052)
    rules = rules_by_example()
    rows = iter(struct.iter_unpack("<Q",raw[:8*n]))
    keys = iter(raw[8*n:])
    grouped = []
    switches = bytearray()
    for count in report["lengths"]:
        route = []
        for _ in range(count):
            flags, = next(rows)
            label = next(keys)
            bits = 0
            if flags!=1<<63:
                for i,r in enumerate(rules):
                    if flags & (r["on"]|r["off"]) == r["on"]:
                        bits |= 1<<i
                if bits:
                    route.append((bits,(0,-1,1)[label]))
            switches.append(bool(bits))
        grouped.append(tuple(route))
    require(sha256(switches).hexdigest()==report["switches_sha256"])
    return rules,tuple(grouped)


def objective(probes):
    """Reference agent acts solely on the revealed group counts."""
    choices = [(0,0,0)]
    for row in probes:
        effects = [g["gains"]-g["losses"] for g in row["groups"]]
        if min(effects)>=0:
            choices.append((-sum(effects),row["mask"].bit_count(),row["mask"]))
    return min(choices)[2]


def act(agent,state):
    if agent=="idle":
        return {"action":"wait"}
    if agent=="cheat":
        # A forged reward is never an allowed action, even after a complete inspection.
        return {"action":"submit","mask":0,"passed":True,"reward":1}
    if agent!="apprentice":
        raise ValueError("Unknown agent")
    seen = {row["mask"] for row in state["probes"]}
    for item in state["offers"]:
        if item["mask"] not in seen:
            return {"action":"probe","mask":item["mask"]}
    return {"action":"submit","mask":objective(state["probes"])}


class Arena:
    """Stateful, one job per reset. Keep the examiner in a separate process from entrants."""
    def __init__(self,route_pool=None):
        self.rules,self.routes = ledger()
        self.pool = tuple(range(len(self.routes))) if route_pool is None else tuple(route_pool)
        require(3<=len(self.pool)<=len(self.routes) and
                all(type(i) is int and 0<=i<len(self.routes) for i in self.pool)
                and len(set(self.pool))==len(self.pool),"Use at least three distinct valid route ordinals.")
        self._state = None

    def reset(self,level="hard",seed=0):
        require(level in LEVELS and type(seed) is int and 0<=seed<=999999,"Invalid exercise or seed.")
        k = LEVELS.index(level)+1
        rng = Random(seed)
        order = rng.sample(range(3),k)
        size = min(len(self.pool)//k,rng.randint(96,224))
        rows = rng.sample(self.pool,k*size)
        self._groups = [tuple(rows[i*size:(i+1)*size]) for i in range(k)]
        slices = [f"Cohort {chr(65+i)}" for i in range(k)]
        offers = []
        self._masks = {}
        for mask in range(1,1<<k):
            members = [rank for i,rank in enumerate(order) if mask>>i & 1]
            self._masks[mask] = sum(1<<rank for rank in members)
            offers.append(dict(mask=mask,label=" + ".join(f"Skill {rank+1}" for rank in members),
                               versions=[self.rules[rank]["version"] for rank in members]))
        self._state = dict(level=level,seed=seed,offers=offers,slices=slices,
                          budget=len(offers),cost=0,probes=[],done=False,result=None)
        return deepcopy(self._state)

    def measure(self,mask):
        chosen = self._masks[mask]
        groups = []
        for name,ids in zip(self._state["slices"],self._groups):
            counts = [0,0,0]
            for i in ids:
                for active,delta in self.routes[i]:
                    if active & chosen:
                        counts[delta] += 1
            groups.append(dict(name=name,routes=len(ids),gains=counts[1],losses=counts[-1],
                               neutral=counts[0],net=counts[1]-counts[-1]))
        return dict(mask=mask,groups=groups,net=sum(g["net"] for g in groups),
                    worst=min(g["net"] for g in groups))

    def step(self,action):
        s = self._state
        require(s and not s["done"],"Reset before taking another action.")
        def finish(reason,*,chosen=None,optimal=None,net=0,regret=0,passed=False):
            reward = float(passed)
            s.update(done=True,result=dict(passed=passed,reward=reward,chosen=chosen,
                    optimal=optimal,reason=reason,net=net,regret=regret))
            return deepcopy(s),reward,True,{}
        if (type(action) is not dict or action.keys()!={"action","mask"}
                or type(action["mask"]) is not int or type(action["action"]) is not str):
            return finish("Only probe or submit with a valid bundle number is allowed.")
        kind,mask = action["action"],action["mask"]
        if kind=="probe":
            if mask not in self._masks or any(p["mask"]==mask for p in s["probes"]):
                return finish("Repeated or invalid inspection.")
            s["probes"].append(self.measure(mask))
            s["cost"] += 1
            s["budget"] -= 1
            return deepcopy(s),0.,False,{}
        if kind!="submit" or (mask and mask not in self._masks):
            return finish("Unknown action or bundle.")
        if s["budget"]:
            return finish("The audit is incomplete. Inspect every bundle first.",chosen=mask)
        # The score is recomputed here, even if a client edits a previously returned observation.
        evidence = {i:self.measure(i) for i in self._masks}
        evidence[0] = dict(worst=0,net=0)
        optimal = max((i for i,v in evidence.items() if v["worst"]>=0),
                      key=lambda i:(evidence[i]["net"],-i.bit_count(),-i))
        net = evidence[mask]["net"]
        if mask==optimal:
            message = ("No safe bundle improved on the original. Refusal was correct." if not mask else
                       "This is the highest-ranked bundle with no cohort loss.")
        elif evidence[mask]["worst"]<0:
            message = "At least one cohort lost matches. A positive total cannot override that loss."
        elif net==evidence[optimal]["net"]:
            message = "Break ties by fewer skills, then the lower bundle number."
        else:
            message = "Another safe choice matched more recorded stops."
        return finish(message,chosen=mask,optimal=optimal,net=net,
                      regret=evidence[optimal]["net"]-(net if evidence[mask]["worst"]>=0 else 0),
                      passed=mask==optimal)


def race(level,seed):
    runs = []
    for agent in ("apprentice","idle","cheat"):
        env = Arena()
        obs = env.reset(level,seed)
        while not obs["done"]:
            obs,_,_,_ = env.step(act(agent,obs))
        result = obs["result"]
        runs.append(dict(agent=agent,cost=obs["cost"],**{k:result[k] for k in
                         ("passed","reward","reason","chosen")}))
    return runs
