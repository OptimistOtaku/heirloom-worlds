"""Session-scoped teaching, screened transfer and a separate regression examiner."""
from collections import OrderedDict
from functools import lru_cache
from hashlib import sha256
import json
import secrets
from threading import Lock
from time import monotonic
import zlib

from .corrections import Teacher, condition, require, screen
from .lesson_exam import Exam
from .refusal import shield
from .skill import version
from .world import DATA, load


def checked(name,digest):
    content = (DATA/name).read_bytes()
    require(sha256(content).hexdigest()==digest)
    return content


def release_status(totals):
    return "regressed" if totals["inherited"]<totals["base"] else "unchanged" if (
        totals["inherited"]==totals["base"]) else "research_only"


class Study:
    def __init__(self):
        self.receipt = r = load("lesson_receipt.json")
        search = json.loads(checked("search.json",r["search_sha256"]))
        report = json.loads(checked("lessons.json",r["lessons_sha256"]))
        packet = json.loads(checked("lesson_skill.json",r["skill_sha256"]))
        training = json.loads(checked("lesson_training.json",report["training_sha256"]))
        self.teacher = t = Teacher(training,*(zlib.decompress(checked(f"lesson_{key}.bin",training[key+"_sha256"]))
                                           for key in ("discover","validate")))
        self.exam = Exam(checked("lesson_replay.bin",report["replay_sha256"]),report["lengths"],t.base,t.schema)
        require(r["evaluator"]=="fi.alk.evals.Equals" and r["scope"]=="full_holdout"
                and r["comparisons"]==3*self.exam.n and r["counts"]==report["totals"]
                and r["by_route"]==report["by_route"] and r["predictions_sha256"]==report["predictions_sha256"]
                and r["base_predictions_sha256"]==search["predictions_sha256"]==report["base_predictions_sha256"]
                and search["version"]==t.base==report["base_version"]
                and packet["version"]==training["version"]==report["version"]==version(packet)
                and packet==t.packet(packet["rules"]) and report["rules"]==len(packet["rules"]))
        self.report = {k:report[k] for k in ("version","totals","by_route","rules","single_rules")}
        self.report.update(status=release_status(report["totals"]),probes=len(training["probes"]),
                           approved=training["approved"],validation=training["validation"],splits=training["splits"])
        self.examples = report["examples"]
        for row in self.examples:
            label = self.exam.labels[row["row"]]
            require(row["kind"]==("other","loss","gain")[label] and row["base"]!=row["alternative"]
                    and (row["base"]==row["actual"])==(label==1)
                    and (row["alternative"]==row["actual"])==(label==2))
        self.frozen = packet
        self.gate(packet)
        bank = json.loads(zlib.decompress(checked("lesson_cards.bin",
            "20a1b4d44a52c80b7d96b503f5f13f98fa81981cc387cacab813f4905b292991")))
        self.bank = bank["cards"]
        require(len(self.bank)==10654 and all(c["id"]==i+10000 for i,c in enumerate(self.bank)))
        self.gallery = []
        for card in training["cards"]:
            original = self.bank[bank["mappings"][str(card["id"])]-10000]
            require(all(card[k]==original[k] for k in ("current","station","actual","flags","step","date")))
            self.gallery.append(original)
        self.cue_options = []
        for i,name in enumerate(t.names):
            count = t.discovery.columns[i].bit_count()
            self.cue_options.append((condition(name,True) if count>=100 else None,
                                     condition(name,False) if len(t.discovery.routes)-count>=100 else None))

    def gate(self,packet):
        t = self.teacher
        require(packet==t.packet(packet["rules"]) and 0<len(packet["rules"])<=64)
        sets = [t.discovery,t.validation]
        union = [0,0]
        for rule in packet["rules"]:
            bits = rule["on"]|rule["off"]
            require(bits<1<<len(t.names) and bits.bit_count()<=5)
            rows = [idx.select(rule) for idx in sets]
            require(rows[0].bit_count()>=100 and not screen(*(idx.metrics(m) for idx,m in zip(sets,rows))),
                    "A correction failed the Dream gate.")
            union = [left|right for left,right in zip(union,rows)]
        require(not screen(*(idx.metrics(m) for idx,m in zip(sets,union))),"The bundle failed the Dream gate.")

    def deck(self,page):
        if page==-1:
            return self.gallery
        require(0<=page<self.pages,"Unknown teaching page.")
        return self.bank[page*10:page*10+10]

    @property
    def pages(self):
        return (len(self.bank)+9)//10

    def cues(self,card):
        return [(i,pair[0 if card["flags"]>>i & 1 else 1]) for i,pair in enumerate(self.cue_options)
                if pair[0 if card["flags"]>>i & 1 else 1]]

    def public(self,card):
        return dict(clues=[s for _,s in self.cues(card)],**{k:v for k,v in card.items()
                                                           if k not in ("flags","actual")})

    def teach(self,req,page):
        require(type(req["id"]) is int)
        card = next((c for c in self.deck(page) if c["id"]==req["id"]),None)
        require(card is not None,"Choose a case on the current page.")
        answer = req["choice"]
        base,alt = card["proposal"]["code"],card["alternative"]["code"]
        source = "archive" if answer=="archive" else "defer" if answer=="defer" else "review"
        if source=="review":
            require(req.get("consent") is True and answer in (base,alt),"Consent and a listed stop are required.")
        else:
            require("consent" not in req)
        choice = card["actual"] if source=="archive" else answer
        cue = None
        if "cue" in req:
            cues = self.cues(card)
            require(type(req["cue"]) is int and 0<=req["cue"]<len(cues) and source!="defer")
            cue = cues[req["cue"]][0]
        state = dict(id=card["id"],source=source,choice=choice,actual=card["actual"],lesson=None,trial=None)
        if source=="defer":
            return dict(state,phase="deferred")
        if choice==base:
            return dict(state,phase="confirmed")
        if choice!=alt:
            return dict(state,phase="outside")
        lesson = self.teacher.propose(card["flags"],cue)
        if lesson["passed"]:
            check = shield().filter(self.teacher.packet([lesson["rule"]]))
            lesson["screen"] = check["checks"][0]
        state.update(phase="validated" if lesson["passed"] else "blocked",lesson=lesson)
        return state

    def inherit(self,packet):
        self.gate(packet)
        trial,changes = self.exam.compare(packet)
        examples = {}
        for c in self.examples:
            if changes[c["row"]]:
                examples.setdefault(c["kind"],dict(c,selected=c["alternative"]))
        trial.update(examples=[examples[k] for k in ("gain","loss","other") if k in examples],
                     status=release_status(trial["totals"]),packet=packet)
        return trial

    def protected(self,packet):
        """Select a packet on training evidence only, then run the protected branch."""
        self.gate(packet)
        check = shield().filter(packet)
        trial,changes = self.exam.compare(check["packet"])
        if not check["retained"]:
            require(not any(changes) and trial["totals"]["base"]==trial["totals"]["inherited"])
        return dict(outcome=check["outcome"],reason=check["reason"],retained=check["retained"],
                    totals=trial["totals"],version=check["packet"]["version"])

    def revoke(self,trial):
        result,_ = self.exam.revoke(trial)
        result["examples"] = [dict(e,selected=e["base"]) for e in trial["examples"]]
        return result


@lru_cache(maxsize=1)
def study():
    return Study()


class Lab:
    """Bounded in-memory exercises. No free text, persistent votes or edits to the reference."""
    def __init__(self,capacity=32):
        self.sessions = OrderedDict()
        self.capacity = capacity
        self.lock = Lock()

    def expire(self):
        while self.sessions and next(iter(self.sessions.values()))[0]<monotonic()-1800:
            self.sessions.popitem(last=False)

    def save(self,s,token,revision,page,active):
        self.sessions[token] = (monotonic(),revision,page,active)
        self.sessions.move_to_end(token)
        if len(self.sessions)>self.capacity:
            self.sessions.popitem(last=False)
        return dict(session=token,revision=revision,page=page,pages=s.pages,available=len(s.bank),
                    cards=[s.public(c) for c in s.deck(page)],active=active,report=s.report,receipt=s.receipt)

    def open(self):
        with self.lock:
            self.expire()
            return self.save(study(),secrets.token_urlsafe(24),0,-1,None)

    def change(self,req):
        token,rev,action = req.get("session"),req.get("revision"),req.get("action")
        require(type(token) is str and type(rev) is int and type(action) is str)
        allowed = {"teach":{"choice","id","cue","consent"},"inherit":{"approval"},
                   "protect":{"approval"},"page":{"page"}}
        require(req.keys()<=({"session","revision","action"}|allowed.get(action,set())))
        with self.lock:
            self.expire()
            s = study()
            require(token in self.sessions and self.sessions[token][1]==rev,"Lesson changed or expired. Reset to retry.")
            _,_,page,active = self.sessions[token]
            phase = active and active["phase"]
            if action=="clear":
                active = None
            elif action=="page" and not active:
                page = req["page"]
                require(type(page) is int and -1<=page<s.pages)
            elif action=="teach" and not active:
                active = s.teach(req,page)
            elif action=="discard" and phase in ("validated","blocked"):
                active = dict(active,phase="discarded",lesson=None)
            elif action in ("inherit","protect") and phase=="validated":
                packet = s.teacher.packet([active["lesson"]["rule"]])
                require(packet["version"]==req.get("approval")==active["lesson"]["version"],
                        "Approve this exact lesson first.")
                if action=="protect":
                    active = dict(active,phase="protected",protection=s.protected(packet))
                else:
                    active = dict(active,phase="inherited",trial=s.inherit(packet))
            elif action=="revoke" and phase=="inherited":
                active = dict(active,phase="revoked",trial=s.revoke(active["trial"]))
            else:
                raise ValueError("This lesson cannot make that transition.")
            return self.save(s,token,rev+1,page,active)


lab = Lab()
