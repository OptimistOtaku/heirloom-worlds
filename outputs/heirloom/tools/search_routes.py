"""Read only planning fields. Encode a set of alternatives with no future-order inputs."""
import argparse
from datetime import datetime
import json

import numpy as np
from search_inputs import ROOT, DATA, FOLDER
from heirloom.features import objects

OUTSIDE = ["Travel","Travel rank","Reverse leg","Return premium","Travel above nearest",
    "Distance","Distance rank","Heading","From previous","From depot","Back to depot",
    "Back to depot rank","Closest departure","Closest entry","Near 90s","Near 180s",
    "Incoming within 180s","Average outward","Average inward","Approach vs alternative entry",
    "Cheapest detour through candidate","Closest to current end of route",
    "Shares zone","Known zone","Zone unvisited","Zone visited","Zone approach rank",
    "Zone geographic rank","Closest in zone","Zone fraction","Largest radial distance",
    "Packages","Service","Window start","Window end","Has window","Window slack proxy",
    "Window closes first","Progress","Remaining","Station departure","Candidate vs incumbent",
    "Incumbent to candidate","Candidate to incumbent","Two-leg advantage","Similar zone to incumbent"]


def properties(route,packages,codes):
    zero = datetime.fromisoformat(route["date_YYYY_MM_DD"]+" "+route["departure_time_utc"])
    stops = route["stops"]
    rows = []
    for code in codes:
        units = list(packages[code].values())
        def offsets(field):
            return [(datetime.fromisoformat(value)-zero).total_seconds()
                    for unit in units if isinstance(value:=unit["time_window"][field],str)]
        start,end = offsets("start_time_utc"),offsets("end_time_utc")
        rows.append([stops[code]["lat"],stops[code]["lng"],len(units),
                     sum(p["planned_service_time_seconds"] for p in units),
                     max(start,default=-86400),min(end,default=86400),bool(start or end)])
    array = np.array(rows,dtype=np.float64)
    lon_scale = np.cos(np.radians(array[0,0]))
    array[:,:2] -= array[:,:2].mean(axis=0)
    array[:,:2] *= [111195,111195*lon_scale]
    return array.astype(np.float32)


def compile_stops(split):
    dest = FOLDER/split
    dest.mkdir(exist_ok=True,parents=True)
    sources = [objects(ROOT/split/(k+".json")) for k in ("route_data","package_data")]
    folder = ROOT/split/"choices"
    for part in range(json.loads((folder/"index.json").read_bytes())["parts"]):
        with np.load(folder/f"part-{part:03d}.npz",allow_pickle=False) as batch:
            meta = json.loads(str(batch["meta"]))
        features = []
        for m in meta:
            (rid,route),(pid,packages) = (next(s) for s in sources)
            if rid!=pid or rid!=m["id"] or sorted(route["stops"])!=m["codes"]:
                raise ValueError("Route metadata changed")
            features.append(properties(route,packages,m["codes"]))
        np.save(dest/f"stops-{part:02d}.npy",np.concatenate(features),allow_pickle=False)
    if any(next(s,None) is not None for s in sources):
        raise ValueError("Unused stop rows")
    print("Prepared planning fields for",split,flush=True)


def ordinal(values):
    return values.argsort(axis=-1,kind="stable").argsort(axis=-1,kind="stable")


class Route:
    def __init__(self,meta,stops,travel):
        self.meta = meta
        self.travel = travel
        self.stops = stops
        self.xy = stops[:,:2]
        self.dist = np.linalg.norm(self.xy[:,None]-self.xy[None,:],axis=2)
        ids = {k:i+1 for i,k in enumerate(sorted({v for v in meta["zones"] if v}))}
        self.zones = np.array([ids.get(k,0) for k in meta["zones"]])
        self.same = (self.zones[:,None]==self.zones[None,:]) & (self.zones[:,None]>0)
        self.n = len(stops)

    def options(self,prefix,shortlist,incumbent):
        """No label or future sequence parameter. Candidate order is anonymous code order."""
        t,xy,z = self.travel,self.xy,self.zones
        cur = prefix[-1]
        prev = prefix[-2] if len(prefix)>1 else cur
        depot = prefix[0]
        available = np.ones(self.n,dtype=bool)
        available[prefix] = False
        left = np.flatnonzero(available)
        if len(left)<=12 or len(set(shortlist))!=12 or not available[shortlist].all() or incumbent not in shortlist:
            raise ValueError("Only a valid full shortlist can be expanded")
        available[shortlist] = False
        outside = np.flatnonzero(available)
        take = np.searchsorted(left,outside)
        leg = t[cur,left]
        outward = t[np.ix_(outside,left)]
        inward = t[np.ix_(left,outside)].T
        j = np.arange(len(outside))
        outward[j,take] = inward[j,take] = np.inf
        nearest = outward.min(1)
        entry = inward.min(1)
        detour = (outward-leg).min(1)+leg[take]
        close90,close180,inc180 = [(a<=lim).sum(1) for a,lim in
                                  ((outward,90),(outward,180),(inward,180))]
        outward[j,take] = inward[j,take] = 0
        inside = self.same[np.ix_(outside,left)]
        same = inside.sum(1)
        geo = self.dist[cur,left]
        radial = self.dist[depot,left]
        v = xy[cur]-xy[prev]
        angle = ((xy[outside]-xy[cur])@v) / np.maximum(1,geo[take]*np.linalg.norm(v))
        at = leg[take]
        rev = t[outside,cur]
        back = t[left,depot]
        estimated = t[prefix[:-1],prefix[1:]].sum()+self.stops[prefix,3].sum()
        count,service,start,end,window = self.stops[outside,2:].T
        first_leg = t[cur,incumbent]
        to_base,from_base = t[outside,incumbent], t[incumbent,outside]
        cols = [at,ordinal(leg)[take],rev,rev-at,at-leg.min(),geo[take],ordinal(geo)[take],angle,
                t[prev,outside],t[depot,outside],back[take],ordinal(back)[take],nearest,entry,
                close90,close180,inc180,outward.sum(1)/(len(left)-1),inward.sum(1)/(len(left)-1),
                at-entry,detour,back[take]-back.min(),self.same[cur,outside],z[outside]>0,same,
                self.same[outside].sum(1)-same,((leg<at[:,None])&inside).sum(1),
                ((geo<geo[take,None])&inside).sum(1),(inside & (outward>0) & (outward<=90)).sum(1),
                same/len(left),radial[take]-radial.max(),count,service,start,end,window,
                end-estimated-at,end==self.stops[left,5].min(),(len(prefix)-1)/(self.n-1),
                len(left),len(prefix)==1,at-first_leg,from_base,to_base,first_leg+from_base-at-to_base,
                self.same[incumbent,outside]]
        result = np.column_stack(np.broadcast_arrays(*cols)).astype(np.float32)
        if result.shape!=(len(outside),len(OUTSIDE)) or not np.isfinite(result).all():
            raise ValueError("Bad outside observations")
        return outside,result


def route_batch(split,part):
    path = FOLDER/split
    with np.load(path/f"{part:02d}.npz",allow_pickle=False) as data:
        batch = {k:data[k] for k in data.files}
    with np.load(ROOT/split/"choices"/f"part-{part:03d}.npz",allow_pickle=False) as data:
        batch.update(opts=data["candidates"],truth=data["target"],meta=json.loads(str(data["meta"])))
    batch["stops"] = np.load(path/f"stops-{part:02d}.npy",allow_pickle=False)
    return batch


def routes(b):
    s = k = i = 0
    for meta in b["meta"]:
        n = len(meta["codes"])
        r = Route(meta,b["stops"][s:s+n],b["travel"][k:k+n*n].reshape(n,n))
        yield i,i+n-1,r
        s += n
        k += n*n
        i += n-1
    if i!=len(b["state"]) or s!=len(b["stops"]) or k!=len(b["travel"]):
        raise ValueError("Inconsistent boundaries")


def alternatives(batch,select):
    indices,rows = [],[]
    for first,end,route in routes(batch):
        steps = np.asarray(route.meta["stops"])
        for i in np.flatnonzero(select[first:end])+first:
            options,x = route.options(steps[:i-first+1],batch["opts"][i],batch["chosen"][i])
            rows.append(x)
            indices.append(options)
    if not indices:
        raise ValueError("No options to evaluate")
    sizes = np.array([len(opts) for opts in indices])
    return np.concatenate(indices),np.concatenate(rows),sizes


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("split",choices=["train","eval"])
    compile_stops(parser.parse_args().split)
