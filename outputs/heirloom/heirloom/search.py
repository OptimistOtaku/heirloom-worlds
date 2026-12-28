"""Portable, outcome-blind policy replay and optional full local review queue."""
import base64
from contextlib import closing
from functools import lru_cache
import hashlib
import json
from math import exp, isclose
import sqlite3
import re
import struct
import zlib

from .skill import Planner, version
from .world import DATA, load


QUEUE = DATA.parents[2]/"work"/"amazon-full"/"review.sqlite"
PAGE = 10
ACCEPTANCE = DATA.parents[2]/"work"/"future-agi"/"search-accepted.json"


def require(value):
    if not value:
        raise ValueError("Search evidence differs from the frozen experiment.")


def probability(score):
    return 1/(1+exp(-score))


class Policy:
    """Only the state, original choice and eligible outside rows are available here."""
    def __init__(self,packet):
        require(packet["format"]=="heirloom.search/1" and packet["version"]==version(packet))
        self.models = {m["id"]:Planner(m) for m in packet["models"]}
        self.cutoff = packet["expand_threshold"]

    def decide(self,base,inputs):
        state = inputs["state"]
        n = int(state[45])
        score = self.models
        omission = probability(score["omission"].score(state)) if n>12 else 0.
        risk = probability(score["error"].score(state)) if n>1 else 0.
        expand = n>12 and omission>=self.cutoff
        proposal,challenger = base,None
        if expand:
            codes = inputs["outside"]
            blob = zlib.decompress(base64.b64decode(inputs["rows"],validate=True))
            matrix = list(struct.iter_unpack(f"<{score['outside'].length}f",blob))
            require(len(matrix)==len(codes)==n-12)
            logits = [score["outside"].score(row) for row in matrix]
            order = sorted(range(len(codes)),key=logits.__getitem__,reverse=True)
            best = order[0]
            challenger = codes[best]
            top = logits[best]
            gap = top-logits[order[1]] if len(order)>1 else 0.
            strength = 1/sum(exp(x-top) for x in logits)
            judge = [*state,omission,risk,top,gap,strength,*matrix[best]]
            if score["switch"].score(judge)>0:
                proposal = challenger
            risk = probability(score["review"].score(judge))
        return dict(expanded=expand,miss_risk=omission,risk=risk,proposal=proposal,challenger=challenger)


def public(c):
    return {k:v for k,v in c.items() if k not in ("inputs","actual","missing","kind")}


def digest(name):
    return hashlib.sha256((DATA/name).read_bytes()).hexdigest()


class Study:
    def __init__(self):
        report = self.report = load("search.json")
        bundle = self.bundle = load("search_skill.json")
        self.receipt = r = load("search_receipt.json")
        self.omissions = o = load("omissions.json")
        prior = load("dream.json")
        t = report["totals"]
        require(r["search_sha256"]==digest("search.json") and r["dream_sha256"]==digest("dream.json")
                and r["predictions_sha256"]==report["predictions_sha256"]
                and r["base_predictions_sha256"]==report["base_predictions_sha256"]==prior["predictions_sha256"]
                and report["base_version"]==bundle["base_version"]==prior["version"]
                and r["evaluator"]=="fi.alk.evals.Equals" and r["comparisons"]==2*t["decisions"]
                and r["scope"]=="full_holdout" and report["version"]==bundle["version"]
                and report["expand_threshold"]==bundle["expand_threshold"]
                and report["default_budget"]==bundle["default_budget"]
                and o["predictions_sha256"]==prior["base_predictions_sha256"]
                and t["missing"]==o["all"]["missing"] and t["base"]==prior["totals"]["inherited"]
                and t["proposal"]==t["base"]+t["gains"]-t["losses"]
                and t["gains"]==t["rescued"]<=t["recovered"]<=t["missing"]
                and t["added"]<=o["all"]["expansion"][-1]["added"])
        require(all(r["counts"][k]==v for k,v in t.items() if k not in ("added","changed")))
        self.budgets = {row["budget"]:row for row in report["budgets"]}
        previous = 0
        for item in bundle["thresholds"]:
            row = self.budgets[item["budget"]]
            require(row["threshold"]==item["threshold"] and previous<=row["asked"]<=t["decisions"]
                    and row["auto_matches"]+row["asked"]-row["asked_errors"]==t["proposal"])
            previous = row["asked"]
        default = self.budgets[report["default_budget"]]
        require(all(default[k]==t[k] for k in ("asked","auto_matches","asked_errors","asked_missing")))
        self.cases = {}
        policy = Policy(bundle)
        for c in report["cases"]:
            choices = {p["code"] for p in c["options"]}
            shortlist = set(c["shortlist"])
            require(len(choices)==c["remaining"]==len(c["options"]) and c["current"] not in choices
                    and c["actual"] in choices and c["base"] in shortlist and shortlist<=choices
                    and c["missing"]==(c["actual"] not in shortlist)
                    and c["ask"]==(c["risk"]>=default["threshold"]))
            if c["expanded"]:
                require(set(c["inputs"]["outside"])==choices-shortlist)
            calculated = policy.decide(c["base"],c["inputs"])
            for k,v in calculated.items():
                require(isclose(v,c[k],abs_tol=1e-9) if isinstance(v,float) else v==c[k])
            require(c["id"] not in self.cases)
            self.cases[c["id"]] = c

    def connect(self):
        db = sqlite3.connect(QUEUE.as_uri()+"?mode=ro",uri=True)
        try:
            require(db.execute("SELECT report,version FROM facts").fetchone()==
                    (self.receipt["search_sha256"],self.report["version"]))
            return db
        except Exception:
            db.close()
            raise

    def accepted_trace(self):
        try:
            record = json.loads(ACCEPTANCE.read_bytes())
            if (record["sent"] is True and record["branch"]=="adaptive_search"
                    and record["report_sha256"]==self.receipt["search_sha256"]
                    and re.fullmatch("[0-9a-f]{32}",record["trace_id"])):
                return record["trace_id"]
        except (OSError,ValueError,TypeError,KeyError):
            pass
        return None

    def results(self):
        ready = False
        if QUEUE.is_file():
            try:
                with closing(self.connect()) as db:
                    ready = all(db.execute("SELECT COUNT(*) FROM queue WHERE risk>=?",
                                (b["threshold"],)).fetchone()[0]==b["asked"] for b in self.budgets.values())
            except (sqlite3.Error,ValueError):
                pass
        return {**self.report,"receipt":self.receipt,"full_queue":ready,"accepted_trace":self.accepted_trace(),
                "omissions":{"all":self.omissions["all"]},
                "cases":[public(c) for c in self.cases.values()]}

    def page(self,budget,offset):
        b = self.budgets[budget]
        require(0<=offset<b["asked"] and offset%PAGE==0)
        with closing(self.connect()) as db:
            rows = db.execute("SELECT content FROM queue WHERE risk>=? ORDER BY risk DESC,id LIMIT ? OFFSET ?",
                              (b["threshold"],PAGE,offset))
            cases = [public(json.loads(zlib.decompress(row[0]))) for row in rows]
        require(len(cases)==min(PAGE,b["asked"]-offset) and all(c["risk"]>=b["threshold"] for c in cases))
        return dict(offset=offset,total=b["asked"],cases=cases,size=PAGE)

    def reveal(self,case_id):
        c = self.cases.get(case_id)
        if c is None:
            with closing(self.connect()) as db:
                row = db.execute("SELECT content FROM queue WHERE id=?",(case_id,)).fetchone()
                require(row is not None)
                c = json.loads(zlib.decompress(row[0]))
        return dict(actual=c["actual"],missing=c["missing"])


@lru_cache(maxsize=1)
def study():
    return Study()
