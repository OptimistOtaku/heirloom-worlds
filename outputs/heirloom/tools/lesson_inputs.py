"""Compile comparable pairs without using the next stop, only then attach scoring keys."""
import argparse
import json
import numpy as np

from fit_search import DATA, FOLDER, native, predict, route_batch
from search_routes import ROOT, routes
from heirloom.skill import version

PATH = ROOT / "lessons"
# The schema includes scope. Ineligible rows copy the incumbent into both slots.
SCOPE = "No expansion, two distinct candidates, absolute Dream pair margin at most 1.0."
NAMES = [
    "The pair margin is at most 0.2", "The pair margin is at most 0.5",
    "The original top two are within 0.5 points", "The original runner-up leads after Dream",
    "Both stops are in the current zone", "Both stops share a known zone",
    "Only the alternative is in the current zone", "The current zone is exhausted",
    "The alternative is in a previously visited zone", "The alternative has more stops left in its zone",
    "The alternative is quicker to reach", "The alternative adds over 30 seconds",
    "The alternative is geographically closer", "The alternative is at least 50 m closer",
    "The alternative continues the previous heading more closely", "The alternative is on the right of the approach",
    "The proposal is on the right of the approach", "The alternative is clockwise from the proposal",
    "The stops are less than 40 m apart", "The stops are less than 100 m apart",
    "The two bearings differ by under 30 degrees", "The two bearings differ by over 90 degrees",
    "The alternative lies close to the direct line to the proposal",
    "The proposal lies close to the direct line to the alternative",
    "The alternative was nearer to the previous stop", "The alternative is nearer to the depot",
    "The alternative has a closing window", "The proposal has a closing window",
    "The alternative closes earlier", "The alternative has a tighter estimated deadline",
    "The alternative has more packages", "The alternative has longer planned service",
    "The alternative has a quicker return leg", "The alternative has a higher return premium",
    "Taking the alternative first costs less over two legs", "The alternative has a quicker onward leg",
    "The alternative has fewer neighbors within 90 seconds", "The alternative has a costlier alternative entry",
    "The alternative is harder to insert later", "More remaining stops are closer by travel to the alternative",
    "At most 20 stops remain", "The route is in its first half",
    "The alternative is the nearest by travel", "The alternative is nearest geographically",
    "The alternative would continue a small turn", "The proposal would continue a small turn",
    "The two stops have similar travel estimates within 10 seconds",
    "The alternative has more nearby stops within 75 m",
    "The alternative opens the shorter three-stop path", "The alternative is closer to the remaining center",
    "The alternative is the last stop in its zone", "The proposal is the last stop in its zone",
]


def direction(u, v):
    # Coordinates are north, east. Positive cross product means a clockwise rotation.
    return u[:, 0]*v[:, 1] - u[:, 1]*v[:, 0]


def length(v):
    return np.linalg.norm(v, axis=1)


def encode(r, current, a, b, s):
    """Build bits on a route timeline. All reductions over stops exclude the prefix."""
    rows = np.arange(len(current))
    xy, t, p = r.xy, r.travel, r.stops
    prev = np.r_[current[0],current[:-1]]
    approach = xy[current]-xy[prev]
    x, y = xy[a]-xy[current], xy[b]-xy[current]
    dx, dy, dist = length(x), length(y), length(x-y)
    cos = (x*y).sum(1)/np.maximum(dx*dy,1e-8)
    left = np.ones((len(rows),r.n),bool)
    left[rows,current] = False
    left = np.logical_and.accumulate(left,axis=0)
    if not (left[rows,a] & left[rows,b]).all():
        raise ValueError("Previously visited stop in comparison")
    center = (left.astype(np.float32)@xy)/left.sum(1)[:,None]
    near = ((r.dist<75) & ~np.eye(r.n,dtype=bool))
    more = (near[b]&left).sum(1)>(near[a]&left).sum(1)
    other = left.copy()
    other[rows,a] = other[rows,b] = False
    def third(cost):
        return np.where(other.any(1),np.where(other,cost,np.inf).min(1),0.)
    ab, ba = t[current,a]+t[a,b], t[current,b]+t[b,a]
    # The state orders candidates by wave-two score. Orient it to the Dream proposal.
    swapped = s[:,82]>0
    u, v = s[:,23:47], s[:,47:71]
    f,g = np.where(swapped[:,None],v,u), np.where(swapped[:,None],u,v)
    def alt_high(i,j):
        return np.where(swapped,s[:,i]>s[:,j],s[:,j]>s[:,i])
    margin = abs(s[:,81])
    angular = (dx>0)&(dy>0)
    bits = [
        margin<=.2, margin<=.5, s[:,2]<=.5, swapped,
        s[:,83]>0,s[:,22]>0,(g[:,7]>0)&(f[:,7]==0),f[:,12]==0,
        g[:,11]>0,g[:,10]>f[:,10],g[:,0]<f[:,0],g[:,0]>f[:,0]+30,dy<dx,dy+50<=dx,
        g[:,6]>f[:,6],direction(approach,y)>0,direction(approach,x)>0,direction(x,y)>0,
        dist<40,dist<100,angular&(cos>np.sqrt(.75)),angular&(cos<0),
        (dy<dx)&(dy+dist<=dx+10),(dx<dy)&(dx+dist<=dy+10),
        length(xy[b]-xy[prev])<length(xy[a]-xy[prev]),r.dist[current[0],b]<r.dist[current[0],a],
        p[b,5]<86400,p[a,5]<86400,p[b,5]<p[a,5],p[b,5]-g[:,0]<p[a,5]-f[:,0],
        g[:,15]>f[:,15],g[:,16]>f[:,16],g[:,3]<f[:,3],g[:,20]>f[:,20],
        ba<ab,g[:,13]<f[:,13],g[:,14]<f[:,14],alt_high(7,8),alt_high(17,18),alt_high(20,21),
        f[:,22]<=20,f[:,17]<.5,g[:,2]==0,g[:,5]==0,g[:,6]>.8660254,f[:,6]>.8660254,
        abs(g[:,0]-f[:,0])<=10,more,ba+third(t[a])<ab+third(t[b]),
        length(xy[b]-center)<length(xy[a]-center),g[:,10]==1,f[:,10]==1]
    if len(bits)!=len(NAMES) or len(bits)>53:
        raise ValueError("Check flag vocabulary and browser integer range")
    return (np.array(bits,dtype=np.uint64).T << np.arange(len(bits),dtype=np.uint64)).sum(1)


def pairs(split, part, b):
    # Recover the other member of the original leading pair by exact feature agreement.
    with np.load(ROOT/split/"choices"/f"part-{part:03d}.npz",allow_pickle=False) as src:
        x, mask = src["x"],src["mask"]
    s = b["state"]
    other = np.where((s[:,82]>0)[:,None],s[:,23:47],s[:,47:71])
    match = (x==other[:,None,:]).all(2) & mask & (b["opts"]!=b["chosen"][:,None])
    if not np.array_equal(match.any(1),s[:,45]>1):
        raise ValueError("Lost the other member of the pair")
    return np.where(s[:,45]>1,b["opts"][np.arange(len(s)),match.argmax(1)],b["chosen"])


def compile_split(split):
    skill = json.loads((DATA/"search_skill.json").read_bytes())
    if version(skill)!=skill["version"]:
        raise ValueError("Stale search packet")
    models = native(skill)
    PATH.mkdir(exist_ok=True)
    target = PATH/split
    target.mkdir(exist_ok=True)
    for part in range(48 if split=="train" else 24):
        b = route_batch(split,part)
        s = b["state"]
        if str(b["revision"])!=skill["base_version"]:
            raise ValueError("Incompatible Dream revision")
        expanded = (s[:,45]>12) & (predict(models,"omission",s)>=skill["expand_threshold"])
        valid = ~expanded & (s[:,45]>1) & (abs(s[:,81])<=1.)
        base, alt = b["chosen"], pairs(split,part,b)
        flags = np.zeros(len(s),dtype=np.uint64)
        for start,end,r in routes(b):
            rows = slice(start,end)
            flags[rows] = encode(r,np.array(r.meta["stops"][:-1]),base[rows],alt[rows],s[rows])
        np.savez(target/f"{part:02d}.npz",flags=flags,base=base,alt=alt,valid=valid,expanded=expanded,
                 actual=b["truth"],revision=skill["version"],schema=version(dict(scope=SCOPE,names=NAMES)))
        if part%5==0:
            print(split,part,int(valid.sum()),"eligible",flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("split",choices=["train","eval"])
    compile_split(parser.parse_args().split)
