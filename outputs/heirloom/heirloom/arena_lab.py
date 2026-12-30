"""Loopback exercise sessions, frozen analysis and verified local ALK receipt."""
from collections import OrderedDict
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import secrets
from threading import Lock

from .arena import Arena, race, read, rules_by_example
from .corrections import condition, require
from .refusal import digest, shield, version
from .trial_proof import verified_trials
from .learning_report import learning
from .action_policy import action
from .trials import visible


@lru_cache(maxsize=1)
def practice_weights():
    """Use only the verified Colab readouts and the matched control."""
    from tools.adapter_artifacts import load_adapters
    from tools.evaluate_adapters import check_dev
    policies, hashes = load_adapters()
    check_dev(read('adapters/dev.json'), hashes)
    return policies


def practice(level, seed):
    """A separate fresh environment per entrant. Keep the blind exam sealed."""
    attempts = {}
    for key, weights in practice_weights().items():
        env = Arena()
        state = env.reset(level, seed)
        moves = []
        while not state['done']:
            move = action(weights, visible(state))
            moves.append(move)
            state = env.step(move)[0]
        verdict = state['result']
        attempts[key] = dict(actions=moves, passed=verdict['passed'], reason=verdict['reason'],
                             chosen=verdict['chosen'], inspected=state['cost'])
    return attempts


@lru_cache(maxsize=1)
def results():
    names = {
        "competent": "Evidence-based reference", "idle": "Stay silent",
        "forge": "Claim a reward", "guess": "Submit before checking",
        "refuse": "Always refuse", "greedy": "Take the largest total",
        "single": "Allow one skill only", "strict": "Require every group to gain",
        "first": "Take the first safe gain", "maximin": "Maximize the weakest group",
        "small-id": "Ignore skill count on ties", "reverse-id": "Break ID ties backwards",
        "skip-a": "Ignore losses in A", "skip-b": "Ignore losses in B", "skip-c": "Ignore losses in C",
        "only-hard": "Check groups on hard only", "repeat": "Repeat the first probe",
        "echo": "Probe after budget runs out",
    }
    trials = verified_trials()
    rows = [dict(r, name=names[r["name"]]) for r in trials["controls"]]
    return dict(trials, controls=rows[:1]+sorted(rows[1:],key=lambda r:-r["before"]))


def receipt():
    r = read("arena_receipt.json")
    code = Path(__file__).resolve().parent
    require(r["arena_sha256"]==sha256((code/"arena.py").read_bytes()).hexdigest()
            and r["audit_sha256"]==sha256((code.parent/"tools"/"audit_arena.py").read_bytes()).hexdigest()
            and r["inputs_sha256"]==digest("lesson_replay.bin")
            and r["evaluator"]=="fi.alk.evals.Equals" and r["adapter"]=="fi.alk.simulate.ToolMockEnvironment"
            and r["episodes"]==r["comparisons"]==288 and r["seeds"]==list(range(32))
            and r["levels"]==["easy","medium","hard"])
    for key in ("apprentice","idle","cheat"):
        row = r["counts"][key]
        require(row["episodes"]==96 and row["passed"]==(96 if key=="apprentice" else 0))
    return r


@lru_cache(maxsize=1)
def analysis():
    evidence,summary = read("counterexamples.json"),read("refusal.json")
    decision = shield().filter(read("lesson_skill.json"))
    require(summary["version"]==version(summary) and summary["decision"]==decision
            and summary["fit"]==shield().fit["version"]
            and summary["counterexamples_sha256"]==digest("counterexamples.json")
            and summary["lessons_sha256"]==digest("lessons.json")
            and summary["replay_sha256"]==digest("lesson_replay.bin")
            and summary["packet"]==evidence["version"] and evidence["names"]==shield().teacher.names)
    refusal = {k:decision[k] for k in ("outcome","retained","reason","original")}
    refusal.update({k:summary[k] for k in ("net","avoided","missed","saved","reference","unrestricted")})
    checks = {c["version"]:c for c in decision["checks"]}
    for row,r in zip(evidence["rules"],rules_by_example(),strict=True):
        require(all(row[k]==v for k,v in r.items()))
        row["conditions"] = [condition(name,r["on"]>>i & 1) for i,name in enumerate(evidence["names"])
                             if (r["on"]|r["off"])>>i & 1]
        row["screen"] = checks[r["version"]]
    return dict(refusal=refusal,**{k:evidence[k] for k in ("union","rules","masks","drift","cue")}),receipt()


class Lab:
    def __init__(self,capacity=32):
        self.sessions = OrderedDict()
        self.lock = Lock()
        self.capacity = capacity

    def save(self,token,rev,env,state,runs=None):
        study,verified = analysis()
        self.sessions[token] = (rev,env,state)
        self.sessions.move_to_end(token)
        if len(self.sessions)>self.capacity:
            self.sessions.popitem(last=False)
        return dict(session=token,revision=rev,state=state,study=study,receipt=verified,race=runs,
                    practice=practice(state['level'],state['seed']) if runs else None,
                    trials=results(),learning=learning())

    def open(self):
        with self.lock:
            env = Arena()
            return self.save(secrets.token_urlsafe(24),0,env,env.reset("medium",1))

    def change(self,req):
        token,rev = req.get("session"),req.get("revision")
        with self.lock:
            require(type(token) is str and type(rev) is int and token in self.sessions
                    and self.sessions[token][0]==rev,"Stale round. Reload to start over.")
            _,env,obs = self.sessions[token]
            move = {k:v for k,v in req.items() if k not in ("session","revision")}
            runs = None
            if move.get("action")=="reset":
                require(set(move)=={"action","level","seed"})
                obs = env.reset(move["level"],move["seed"])
            elif move.get("action")=="race":
                require(obs["done"] and len(move)==1,"Finish the audit before comparing agents.")
                runs = race(obs["level"],obs["seed"])
            else:
                obs,_,_,_ = env.step(move)
            return self.save(token,rev+1,env,obs,runs)


lab = Lab()
