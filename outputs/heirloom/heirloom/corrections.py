"""Find a compact, example-consistent correction, then test it on other routes."""
from math import sqrt
from struct import iter_unpack

from . import recipient
from .skill import version


def require(condition, message="Invalid correction evidence."):
    if not condition:
        raise ValueError(message)


def read_index(raw, width):
    """Eight-byte flags, route ordinal, signed comparison. No stop codes or route IDs."""
    flags, routes, diff = zip(*iter_unpack("<QHb", raw))
    n = len(flags)
    require(max(flags)<1<<width and set(diff)<={-1,0,1})
    columns = [bytearray((n+7)//8) for _ in range(width+2)]
    for i,(key,d) in enumerate(zip(flags,diff)):
        pos, bit = divmod(i,8)
        while key:
            cell = key & -key
            columns[cell.bit_length()-1][pos] |= 1<<bit
            key ^= cell
        if d:
            columns[width+int(d<0)][pos] |= 1<<bit
    return Index([int.from_bytes(c,"little") for c in columns],routes)


class Index:
    def __init__(self,columns,routes):
        self.columns, self.gains, self.losses = columns[:-2], columns[-2], columns[-1]
        self.all = (1<<len(routes))-1
        self.routes = routes

    def select(self,rule):
        rows = self.all
        for i,mask in enumerate(self.columns):
            if rule["on"]>>i & 1:
                rows &= mask
            if rule["off"]>>i & 1:
                rows &= ~mask
        return rows

    def metrics(self,rows):
        support = rows.bit_count()
        gains = (self.gains & rows).bit_count()
        losses = (self.losses & rows).bit_count()
        distinct = set()
        for j,b in enumerate(rows.to_bytes((rows.bit_length()+7)//8,"little")):
            while b:
                bit = b & -b
                distinct.add(self.routes[8*j+bit.bit_length()-1])
                b ^= bit
        return dict(support=support,routes=len(distinct),gains=gains,losses=losses,
                    neutral=support-gains-losses)

    def learn(self,flags,cue=None):
        """Beam over conjunctions. Every literal must agree with the corrected observation."""
        choices = [mask if flags>>i & 1 else self.all ^ mask for i,mask in enumerate(self.columns)]
        # The anchor fixes both the target action and the allowed signs of the literals.
        frontier = {0:self.all}
        best = None
        for depth in range(1,6):
            scores = {}
            for path,subset in frontier.items():
                for j,mask in enumerate(choices):
                    if depth==1 and cue is not None and j!=cue:
                        continue
                    extended = path | (1<<j)
                    if path==extended or extended in scores:
                        continue
                    rows = subset & mask
                    n = rows.bit_count()
                    if n<100:
                        continue
                    hits = (self.gains & rows).bit_count()
                    harms = (self.losses & rows).bit_count()
                    score = (hits-harms)/sqrt(hits+harms+25)
                    scores[extended] = (score,rows)
                    rank = (score-.20*depth,n,-extended)
                    if best is None or rank>best[0]:
                        best = (rank,extended)
            # Keep both high-impact triggers and broad promising prefixes.
            frontier = {p:scores[p][1] for p in sorted(scores,key=lambda p:(-scores[p][0],p))[:12]}
            if not frontier:
                break
        require(best is not None,"Too few comparable departures for this condition.")
        return dict(on=best[1]&flags,off=best[1]&~flags)


def screen(discovery,validation):
    reasons = []
    if discovery["gains"]<=discovery["losses"]:
        reasons.append("The candidate did not improve discovery agreement.")
    if validation["routes"]<40:
        reasons.append("Fewer than 40 validation routes matched.")
    g,l = validation["gains"],validation["losses"]
    if g-l<=2*sqrt(g+l):
        reasons.append(f"Validation needs a net gain above {2*sqrt(g+l):.1f}. Observed {g-l:+d}.")
    return reasons


def condition(name,positive):
    if positive:
        return name
    opposites = {
        "The proposal lies close to the direct line to the alternative":
            "The proposal falls outside the direct approach to the alternative",
        "The alternative is nearest geographically":"Another stop is geographically closer",
        "The alternative opens the shorter three-stop path":
            "Visiting the proposal first is as fast or faster over three stops",
        "The alternative is closer to the remaining center":
            "The proposal is at least as close to the center of the remaining stops",
        "The stops are less than 40 m apart":"The stops are at least 40 m apart",
        "The alternative has a costlier alternative entry":
            "Reaching the alternative from a third stop costs no more than reaching the proposal",
        "Taking the alternative first costs less over two legs":
            "Visiting the proposal first is as fast or faster over two legs",
    }
    return opposites.get(name,"Exclude cases where "+name[0].lower()+name[1:])


class Teacher:
    def __init__(self,manifest,discovery,validation):
        self.base = manifest["base_version"]
        self.scope = manifest["scope"]
        self.names = manifest["names"]
        self.schema = version(dict(scope=self.scope,names=self.names))
        require(self.schema==manifest["schema"] and len(self.names)<=53)
        self.discovery = read_index(discovery,len(self.names))
        self.validation = read_index(validation,len(self.names))
        require(not set(self.discovery.routes).intersection(self.validation.routes))

    def packet(self,rules):
        ordered = sorted({(r["on"],r["off"]) for r in rules})
        return recipient.packet(self.base,self.schema,[dict(on=a,off=b) for a,b in ordered])

    def propose(self,flags,cue=None):
        rule = self.discovery.learn(flags,cue)
        a,b = [index.metrics(index.select(rule)) for index in (self.discovery,self.validation)]
        reasons = screen(a,b)
        conditions = [condition(name,rule["on"]>>i & 1)
                      for i,name in enumerate(self.names) if (rule["on"]|rule["off"])>>i & 1]
        return dict(title="Choose the other finalist",scope=self.scope,conditions=conditions,
                    version=self.packet([rule])["version"],discovery=a,validation=b,rule=rule,
                    passed=not reasons,reasons=reasons)
