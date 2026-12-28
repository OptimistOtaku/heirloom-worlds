"""Fit-independent runtime. No evaluation data, outcomes or rule-specific exceptions."""
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from math import sqrt, isfinite
from pathlib import Path
import json
import zlib

from .corrections import Teacher, require, screen
from .skill import version

DATA = Path(__file__).resolve().parents[1]/"data"


def digest(name):
    return sha256((DATA/name).read_bytes()).hexdigest()


def training():
    meta = json.loads((DATA/"lesson_training.json").read_bytes())
    indexes = []
    for name in ("discover","validate"):
        data = (DATA/f"lesson_{name}.bin").read_bytes()
        require(sha256(data).hexdigest()==meta[name+"_sha256"])
        indexes.append(zlib.decompress(data))
    return Teacher(meta,*indexes),meta


def deltas(index,subset):
    impact = Counter()
    for label,sign in ((index.gains,1),(index.losses,-1)):
        masked = subset & label
        for j,b in enumerate(masked.to_bytes((masked.bit_length()+7)//8,"little")):
            while b:
                bit = b & -b
                impact[index.routes[8*j+bit.bit_length()-1]] += sign
                b ^= bit
    return impact


def route_noise(changes,n):
    """Std. dev. of a total when n independent route blocks are redrawn with replacement."""
    return sqrt(max(0.,sum(x*x for x in changes)-sum(changes)**2/n))


class Shield:
    def __init__(self,teacher,fit):
        self.teacher,self.fit = teacher,fit
        require(fit["format"]=="heirloom.refusal/1" and fit["version"]==version(fit)
                and fit["base_version"]==teacher.base and fit["schema"]==teacher.schema
                and fit["training_sha256"]==digest("lesson_training.json")
                and 0<fit["critical"]<100 and isfinite(fit["critical"]) and fit["routes"]==2016
                and fit["draws"]==4096 and fit["proposals"]==128,"Stale refusal model.")

    def inspect(self,rules):
        require(bool(rules),"Expected a candidate.")
        idx = self.teacher.validation
        masks = []
        for source in (self.teacher.discovery,idx):
            rows = 0
            for r in rules:
                require((r["on"]|r["off"])<1<<len(self.teacher.names) and
                        1<=(r["on"]|r["off"]).bit_count()<=5)
                rows |= source.select(r)
            masks.append(rows)
        a,b = self.teacher.discovery.metrics(masks[0]),idx.metrics(masks[1])
        reasons = screen(a,b)
        if a["support"]<100:
            reasons.append("Discovery has fewer than 100 matching decisions.")
        net = b["gains"]-b["losses"]
        impacts = deltas(idx,masks[1])
        require(sum(impacts.values())==net)
        noise = route_noise(list(impacts.values()),self.fit["routes"])
        buffer = noise*self.fit["critical"]
        if noise==0 or net<=buffer:
            reasons.append(f"Net {net:+d} does not clear the route uncertainty margin of {buffer:.1f}." if noise
                           else "No variation to estimate a route margin.")
        return dict(outcome="refuse" if reasons else "trial",reason=" ".join(reasons) or
                    f"Net {net:+d} clears the route margin of {buffer:.1f}. Test in isolation.",
                    observed=net,margin=round(buffer,3),lower=round(net-buffer,3),
                    routes=b["routes"],gains=b["gains"],losses=b["losses"])

    def filter(self,packet):
        t = self.teacher
        require(packet==t.packet(packet["rules"]) and 0<len(packet["rules"])<=64,"Invalid inheritance request.")
        checks,keep = [],[]
        for r in packet["rules"]:
            result = self.inspect([r])
            checks.append(dict(version=t.packet([r])["version"],**result))
            if result["outcome"]=="trial":
                keep.append(r)
        original = self.inspect(packet["rules"])
        combined = self.inspect(keep) if keep else None
        if combined and combined["outcome"]=="refuse":
            keep = []
        if not keep:
            reason = ("No individual skill cleared the screen. " if not combined else "The surviving bundle failed. ")
            reason += (combined or original)["reason"]
        else:
            reason = combined["reason"]
        return dict(outcome="trial" if keep else "refuse",retained=len(keep),reason=reason,
                    checks=checks,original=original,combined=combined,packet=t.packet(keep))


@lru_cache(maxsize=1)
def shield():
    teacher,_ = training()
    return Shield(teacher,json.loads((DATA/"refusal_fit.json").read_bytes()))
