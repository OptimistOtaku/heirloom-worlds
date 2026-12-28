"""Local, version-bound skill transfer and counterfactual replay. No external calls."""
import base64
from collections import OrderedDict
from functools import lru_cache
import hashlib
import secrets
from threading import Lock
import zlib

from .skill import Planner, version
from .world import DATA, load, packet

SKILLS = ("local","boundary")


def require(condition, message="Dream evidence does not match this model revision."):
    if not condition:
        raise ValueError(message)


def unpack(encoded,n):
    raw = zlib.decompress(base64.b64decode(encoded,validate=True))
    result = int.from_bytes(raw,"little")
    require(len(raw)==(n+7)//8 and result.bit_length()<=n)
    return result


def digest(name):
    return hashlib.sha256((DATA/name).read_bytes()).hexdigest()


class Successor:
    """A new recipient sees only the base trees and explicitly enabled rules."""
    def __init__(self,base,skills):
        self.ranker = Planner(base)
        self.rules = {}
        for rule in skills:
            require(rule["base_version"]==base["version"])
            self.rules[rule["id"]] = Planner(rule)

    def choose(self,observation,comparison):
        scores = [self.ranker.score(row) for row in observation]
        indices = sorted(range(len(scores)),key=scores.__getitem__,reverse=True)
        a = indices[0]
        if len(indices)==1:
            return a
        b = indices[1]
        skill = "local" if observation[a][7] and observation[b][7] else "boundary"
        if skill in self.rules:
            # First 4 floats are the learner's scores and gaps. The next 19 are
            # directed context, then both observations in descending rank order.
            require(abs(comparison[0]-scores[a])<1e-5 and abs(comparison[1]-scores[b])<1e-5
                    and comparison[23:47]==observation[a] and comparison[47:71]==observation[b])
            if self.rules[skill].score(comparison)>0:
                return b
        return a


class Study:
    def __init__(self):
        self.base = packet()
        self.bundle = load("dream_skill.json")
        self.study = s = load("dream.json")
        self.atlas = atlas = load("failure_atlas.json")
        self.receipt = r = load("dream_receipt.json")
        original = load("full_report.json")
        archive = load("atlas_masks.json")
        t = s["totals"]
        n = t["decisions"]
        require(self.bundle["format"]=="heirloom.dream/1" and
                self.bundle["version"]==s["version"]==version(self.bundle) and
                tuple(p["id"] for p in self.bundle["skills"])==SKILLS and
                self.base["version"]==s["base_version"]==self.bundle["base_version"]==
                original["version"]==archive["version"]==atlas["version"] and
                original["predictions_sha256"]==s["base_predictions_sha256"]==
                r["base_predictions_sha256"]==archive["predictions_sha256"]==atlas["predictions_sha256"])
        require(r["predictions_sha256"]==s["predictions_sha256"] and
                r["dream_sha256"]==digest("dream.json") and
                r["report_sha256"]==digest("full_report.json") and
                archive["atlas_sha256"]==digest("failure_atlas.json") and
                r["counts"]==t and r["comparisons"]==3*n and r["scope"]=="full_holdout" and
                r["evaluator"]=="fi.alk.evals.Equals" and
                n==original["totals"]["decisions"]==atlas["totals"]["decisions"] and
                t["base"]==t["revoked"]==original["totals"]["inherited"] and
                n-t["base"]==atlas["totals"]["misses"])
        self.masks = masks = {k:unpack(v,n) for k,v in s["masks"].items()}
        self.before,self.after = masks["correct"],masks["alternative_correct"]
        all_changes = masks["local"] | masks["boundary"]
        require(not (masks["local"] & masks["boundary"]) and
                not ((self.before^self.after) & ~all_changes) and
                self.before.bit_count()==t["base"] and self.after.bit_count()==t["inherited"])
        for key,mask in [("all",all_changes),*((k,masks[k]) for k in SKILLS)]:
            expected = t if key=="all" else s["by_skill"][key]
            require(mask.bit_count()==expected["changed"] and
                    (mask & self.before).bit_count()==expected["losses"] and
                    (mask & self.after).bit_count()==expected["gains"] and
                    not (mask & self.before & self.after))
        self.groups = {}
        covered = 0
        for kind in ("patterns","categories"):
            for row in atlas[kind]:
                key = row["id"]
                mask = unpack(archive[kind][key],n)
                require(key not in self.groups)
                if kind=="categories":
                    require(mask.bit_count()==row["count"] and not (mask & (covered | self.before)))
                    covered |= mask
                else:
                    require(mask.bit_count()==row["totals"]["decisions"] and
                            (mask & ~self.before).bit_count()==row["totals"]["misses"])
                self.groups[key] = mask
        require(covered.bit_count()==n-t["base"])
        # Authenticate both plans even if the first visitor only wants the atlas.
        self.replay(SKILLS)
        self.review = self.training_deck()

    def training_deck(self):
        deck = load("review.json")
        require(deck["version"]==self.bundle["version"] and deck["source"]=="train")
        known = {r["id"] for r in load("full_training.json")["routes"]}
        clean = Successor(self.base,[])
        both = Successor(self.base,self.bundle["skills"])
        cards = []
        for c in deck["cards"]:
            require(c["route"] in known)
            for agent,expected in ((clean,"base"),(both,"alternate")):
                choice = agent.choose(c["observation"],c["comparison"])
                require(c["codes"][choice]==c[expected])
            cards.append({k:v for k,v in c.items() if k not in ("codes","observation","comparison","route")})
        require(len(cards)==6 and sum(c["skill"]=="local" for c in cards)==3)
        return cards

    def replay(self,active):
        skills = [p for p in self.bundle["skills"] if p["id"] in active]
        agent = Successor(self.base,skills)
        changes = 0
        for name in active:
            changes |= self.masks[name]
        chosen = (self.before & ~changes) | (self.after & changes)
        cases = []
        for case in self.study["cases"]:
            flag = 1 << case["id"]
            require(self.masks[case["skill"]] & flag)
            i = agent.choose(case["observation"],case["comparison"])
            code = case["codes"][i]
            require(code==(case["alternate"] if flag & changes else case["base"]) and
                    (code==case["actual"])==bool(chosen & flag))
            cases.append(dict(chosen=code,**{k:v for k,v in case.items()
                              if k not in ("codes","observation","comparison")}))
        impact = {}
        for key,mask in self.groups.items():
            impact[key] = dict(decisions=mask.bit_count(),base=(mask & self.before).bit_count(),
                chosen=(mask & chosen).bit_count(),inherited=(mask & self.after).bit_count(),
                gains=(mask & self.after & ~self.before).bit_count(),
                losses=(mask & self.before & ~self.after).bit_count(),
                case_id=next((c["id"] for c in cases if mask & (1<<c["id"])),None))
        return dict(active=list(active),checks=len(cases),cases=cases,matches=chosen.bit_count(),
                    impact=impact,changed=changes.bit_count())

    def public(self):
        return dict(atlas=self.atlas,review=self.review,version=self.bundle["version"],base_version=self.base["version"],
            receipt=self.receipt,study={k:v for k,v in self.study.items() if k not in ("cases","masks")},
            skills=[{k:v for k,v in rule.items() if k not in ("model_text","features")}
                    for rule in self.bundle["skills"]])


@lru_cache(maxsize=1)
def study():
    return Study()


class Lab:
    """Bounded local sessions. Revision checks prevent stale controls undoing a revocation."""
    def __init__(self,capacity=64):
        self.capacity = capacity
        self.sessions = OrderedDict()
        self.lock = Lock()

    def open(self):
        lab = study()
        token = secrets.token_urlsafe(24)
        state = dict(id=token,revision=0,history=[],restored=0,**lab.replay(()))
        with self.lock:
            self.sessions[token] = state
            if len(self.sessions)>self.capacity:
                self.sessions.popitem(last=False)
        return dict(session=state,**lab.public())

    def change(self,request):
        lab = study()
        token,skill,action = [request.get(k) for k in ("id","skill","action")]
        require(isinstance(token,str) and request.get("version")==lab.bundle["version"]
                and skill in (*SKILLS,"all") and action in ("inherit","revoke"),
                "Check the skill, version and requested action.")
        with self.lock:
            state = self.sessions.get(token)
            require(state is not None and type(request.get("revision")) is int
                    and state["revision"]==request["revision"],"Session changed. Reset to start a fresh replay.")
            delta = set(SKILLS) if skill=="all" else {skill}
            old = set(state["active"])
            enabled = old | delta if action=="inherit" else old - delta
            require(old!=enabled,"This change has already been applied.")
            fresh = lab.replay(tuple(k for k in SKILLS if k in enabled))
            revision = state["revision"]+1
            event = dict(revision=revision,action=action,skill=skill,matches=fresh["matches"])
            result = dict(id=token,revision=revision,history=[*state["history"][-63:],event],
                          restored=max(0,state["changed"]-fresh["changed"]),**fresh)
            self.sessions[token] = result
            self.sessions.move_to_end(token)
            return result


lab = Lab()
