"""Fresh recipient evaluation on every recorded prefix. Never optimizes against holdout."""
import argparse
import contextlib
import hashlib
import json
from pathlib import Path
import sys
import time

import lightgbm as lgb
import numpy as np

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))
from heirloom.features import ROOT, FEATURES
from heirloom.skill import Planner

DATA = PROJECT/"data"


def score_batch(booster, x, candidates, mask, target):
    # Future targets are kept separate from model inputs and the baseline choices.
    raw = booster.predict(x.reshape(-1,x.shape[2]),raw_score=True,num_threads=4).reshape(mask.shape)
    raw[~mask] = -np.inf
    ranking = np.argsort(-raw,axis=1,kind="stable")
    rows = np.arange(len(x))
    best = ranking[:,0]
    zone = np.argmax(x[:,:,7]*mask,axis=1)
    # Reproduce the two-option rule of wave one: nearest inside vs nearest outside.
    travel = np.rint(x[:,:,0]*10).astype(np.int64)
    charge = (x[:,0,8]>0) & (x[:,0,7]==0)
    cost = travel[:,0]+3000*charge
    use_zone = (travel[rows,zone] < cost) | ((travel[rows,zone]==cost)&
                                              (candidates[rows,zone]<candidates[:,0]))
    old = np.where(use_zone,zone,0)
    hit = (candidates==target[:,None]) & mask
    b = hit[:,0]
    h = hit[rows,best]
    top = np.take_along_axis(hit,ranking[:,:3],axis=1).any(1)
    metrics = dict(baseline=b, zone_first=hit[rows,zone], wave1=hit[rows,old], inherited=h,
                   top3=top, covered=hit.any(1), gains=h & ~b, losses=b & ~h,
                   changed=best!=0)
    return best, metrics, old, zone


def example(meta, step, x, opts, n, choice, gain):
    def stop(index):
        return [meta["codes"][index],meta["zones"][index]]
    def dest(i):
        return stop(opts[i])+[int(round(x[i,0]*10))]
    recorded = choice if gain else 0
    current, zone = stop(meta["stops"][step])
    def text(i, feature, unit):
        if unit=="yes":
            return "Yes" if x[i,feature] else "No"
        if unit=="angle":
            return f"{x[i,feature]:+.2f}"
        if unit=="s":
            return f"{x[i,feature]:.1f}s"
        return f"{x[i,feature]:.0f}"+unit
    evidence = [dict(label=name,baseline=text(0,idx,unit),inherited=text(choice,idx,unit))
                for idx,name,unit in [(0,"Travel estimate","s"),(4,"Approx. distance"," m"),
                    (6,"Heading alignment","angle"),(7,"Current zone","yes"),
                    (10,"Stops left in zone",""),(13,"Nearest onward","s"),
                    (14,"Stops within 90s",""),(15,"Packages",""),(16,"Planned service","s")]]
    return dict(route=meta["id"],station=meta["station"],date=meta["date"],step=step+1,
                total=len(meta["stops"])-1,current=current,zone=zone,baseline=dest(0),
                inherited=dest(choice),actual=dest(recorded),gain=bool(gain),
                service=int(round(x[recorded,16]*10)),packages=int(x[recorded,15]),
                evidence=evidence,observation=x[:n].tolist(),winner=int(choice))


def evaluate(root, split, packet, follow=False):
    planner = Planner(packet)
    booster = lgb.Booster(model_str=packet["model_text"])
    if packet["features"] != FEATURES:
        raise ValueError("Feature schema changed")
    routes, cases, by_station = [], [], {}
    folder = root/split/"choices"
    index = folder/"index.json"
    num = 48 if split=="train" else 24
    out = root/"predictions.tsv"
    with (out.open("w",encoding="ascii",newline="") if split=="eval" else contextlib.nullcontext()) as stream:
        if stream:
            stream.write("actual\tbaseline\tinherited\twave1\tzone_first\n")
        for part in range(num):
            file = folder/f"part-{part:03d}.npz"
            while follow and not file.exists():
                time.sleep(3)
            with np.load(file,allow_pickle=False) as data:
                x, opts, mask, target = (data[k] for k in ("x","candidates","mask","target"))
                meta = json.loads(str(data["meta"]))
            choice, hits, old, zone = score_batch(booster,x,opts,mask,target)
            start = 0
            for m in meta:
                end = start+len(m["stops"])-1
                counts = {k:int(v[start:end].sum()) for k,v in hits.items()}
                routes.append(dict(id=m["id"],station=m["station"],date=m["date"],
                                   decisions=end-start,**counts))
                if stream:
                    codes = m["codes"]
                    stream.writelines(f"{codes[target[i]]}\t{codes[opts[i,0]]}\t{codes[opts[i,choice[i]]]}\t"
                                      f"{codes[opts[i,old[i]]]}\t{codes[opts[i,zone[i]]]}\n"
                                      for i in range(start,end))
                # Diagnostic gallery, balanced by station and outcome. Always score every decision.
                for key in ("gains","losses"):
                    slot = m["station"],key
                    if by_station.get(slot,0)>=2:
                        continue
                    for i in np.flatnonzero(hits[key][start:end])+start:
                        win = choice[i]
                        if (x[i,win,0] <= x[i,0,0] or x[i,0,0]<1 or not x[i,win,8]
                                or x[i,win,0]>250 or x[i,0,22]<12):
                            continue
                        case = example(m,int(i-start),x[i],opts[i],int(mask[i].sum()),win,key=="gains")
                        if planner.choose(case["observation"]) != win:
                            raise ValueError("Portable and native model disagree")
                        cases.append(case)
                        by_station[slot]=by_station.get(slot,0)+1
                        break
                start=end
            if start != len(x):
                raise ValueError("Incorrect route boundaries")
            print(split, len(routes),"routes scored",flush=True)

    while follow and not index.is_file():
        time.sleep(1)
    source = json.loads(index.read_text())
    totals = {k:sum(r[k] for r in routes) for k in ["decisions",*hits]}
    if (totals["decisions"] != source["decisions"] or source["compiler"]!=packet["compiler"]
            or totals["covered"]!=source["covered"] or len(routes)!=source["routes"]):
        raise ValueError("Incomplete evaluation")
    # TreeSHAP on diagnostic cases explains the model's score gap, never human intent.
    # Pair the winner with the shortest-travel alternative, using identical features.
    pairs = np.array([c["observation"][j] for c in cases for j in (0,c["winner"])],
                     dtype=np.float32)
    contributions = booster.predict(pairs,pred_contrib=True,num_threads=4)
    diffs = contributions[1:,:-1][::2]-contributions[::2,:-1]
    margins = booster.predict(pairs,raw_score=True,num_threads=4)
    np.testing.assert_allclose(diffs.sum(axis=1),margins[1::2]-margins[::2],atol=1e-7)
    for case,values in zip(cases,diffs,strict=True):
        case["score_gap"] = float(values.sum())
        case["contributions"] = values.tolist()
    result = dict(version=packet["version"],totals=totals,routes=routes,cases=cases,source=source)
    if split=="eval":
        with out.open("rb") as handle:
            result["predictions_sha256"] = hashlib.file_digest(handle,"sha256").hexdigest()
    print(split,totals,flush=True)
    return result


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root",type=Path,default=ROOT)
    cli.add_argument("--split",choices=["train","eval","both"],default="both")
    cli.add_argument("--follow",action="store_true")
    args=cli.parse_args()
    packet=json.loads((DATA/"skill.json").read_bytes())
    for split in (["train","eval"] if args.split=="both" else [args.split]):
        result=evaluate(args.root,split,packet,args.follow)
        target=DATA/("full_report.json" if split=="eval" else "full_training.json")
        target.write_text(json.dumps(result,separators=(",",":"),allow_nan=False)+"\n",encoding="utf8",newline="\n")
