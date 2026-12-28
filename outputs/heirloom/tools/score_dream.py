"""Evaluate frozen skills, including an independent post-revocation base replay."""
import base64
import hashlib
import json
import zlib

import lightgbm as lgb
import numpy as np

from dream_inputs import DATA, ROOT, FEATURES, PAIR_FEATURES, batches
from heirloom.skill import Planner, version


def summary(before,after,restored,answer):
    a,b = before==answer,after==answer
    return dict(decisions=len(a),base=int(a.sum()),inherited=int(b.sum()),
        revoked=int((restored==answer).sum()),changed=int((before!=after).sum()),
        gains=int((~a & b).sum()),losses=int((a & ~b).sum()))


def case(m,i,idx,batch,skill,offset):
    codes = m["codes"]
    lead,second = batch["pair"][idx]
    answer = batch["target"][idx]
    a,b = batch["order"][idx,:2]
    x = batch["x"][idx]
    current = m["stops"][i]
    row = batch["features"][idx]
    def seconds(v):
        return f"{v:.1f}s"
    evidence = [
        ("Travel estimate", seconds(x[a,0]),seconds(x[b,0])),
        ("Then visit the other stop",seconds(row[4]),seconds(row[5])),
        ("Both legs",seconds(x[a,0]+row[4]),seconds(x[b,0]+row[5])),
        ("Destination zone",m["zones"][lead] or "Unknown",m["zones"][second] or "Unknown"),
        ("Packages",str(int(x[a,15])),str(int(x[b,15]))),
        ("Planned service",seconds(x[a,16]),seconds(x[b,16]))
    ]
    n = batch["lengths"][idx]
    return dict(id=offset+int(idx),skill=skill,station=m["station"],date=m["date"],
        step=int(i)+1,current=codes[current],zone=m["zones"][current] or "Unknown",
        base=codes[lead],alternate=codes[second],actual=codes[answer],gain=bool(second==answer),
        margin=float(row[2]),evidence=[dict(label=k,base=u,alternate=v) for k,u,v in evidence],
        observation=x[:n].tolist(),codes=[codes[o] for o in batch["opts"][idx,:n]],
        comparison=row.tolist())


def packed(mask):
    # One bit per evaluation departure in the authenticated prediction order.
    return base64.b64encode(zlib.compress(np.packbits(mask,bitorder="little").tobytes(),9)).decode()


def score():
    base = json.loads((DATA/"skill.json").read_bytes())
    bundle = json.loads((DATA/"dream_skill.json").read_bytes())
    previous = json.loads((DATA/"full_report.json").read_bytes())
    if version(bundle)!=bundle["version"] or base["version"]!=bundle["base_version"]:
        raise ValueError("Unexpected skill revision")
    rules = bundle["skills"]
    for rule in rules:
        if rule["features"]!=PAIR_FEATURES or rule["base_version"]!=base["version"]:
            raise ValueError("Incompatible pair skill")
        Planner(rule)
    models = [lgb.Booster(model_str=rule["model_text"]) for rule in rules]
    # A distinct copy contains no pair models. Recompute after disabling the skills.
    clean = lgb.Booster(model_str=base["model_text"])
    out = ROOT/"dream.tsv"
    cases, groups, blocks, seen = [], {}, [], set()
    offset = routes = 0
    wins = ties = losses = 0
    with out.open("w",encoding="ascii",newline="") as stream:
        stream.write("actual\tbase\tinherited\trevoked\n")
        for batch in batches("eval",base):
            x,choices,scope,truth = [batch[k] for k in ("x","pair","scope","target")]
            before = choices[:,0]
            after = before.copy()
            for j,model in enumerate(models,1):
                sel = np.flatnonzero(scope==j)
                score = model.predict(batch["features"][sel],raw_score=True,num_threads=4)
                promote = sel[score>0]
                after[promote] = choices[promote,1]
            raw = clean.predict(x.reshape(-1,len(FEATURES)),raw_score=True,num_threads=4)
            raw = raw.reshape(x.shape[:2])
            raw[np.arange(x.shape[1])[None,:]>=batch["lengths"][:,None]] = -np.inf
            revoked = batch["opts"][np.arange(len(x)),raw.argmax(axis=1)]
            if not np.array_equal(revoked,before):
                raise ValueError("Revocation did not recover original choices")
            blocks.append((before,after,revoked,truth,scope))
            start = 0
            for m in batch["meta"]:
                stop = start+len(m["stops"])-1
                codes = m["codes"]
                stream.writelines(f"{codes[truth[k]]}\t{codes[before[k]]}\t{codes[after[k]]}\t{codes[revoked[k]]}\n"
                                  for k in range(start,stop))
                a,b = before[start:stop]==truth[start:stop],after[start:stop]==truth[start:stop]
                diff = int(b.sum())-int(a.sum())
                wins += int(diff>0)
                losses += int(diff<0)
                ties += int(diff==0)
                for i in np.flatnonzero(a!=b):
                    k = start+i
                    name = rules[scope[k]-1]["id"]
                    key = (name,bool(b[i]))
                    station_key = (*key,m["station"])
                    if groups.get(key,0)>=8 or station_key in seen or not m["zones"][m["stops"][i]]:
                        continue
                    if min(x[k,batch["order"][k,:2],0])<1:
                        continue
                    cases.append(case(m,i,k,batch,name,offset))
                    seen.add(station_key)
                    groups[key] = groups.get(key,0)+1
                start = stop
                routes += 1
            offset += len(x)
            if routes%512==0:
                print(routes,"evaluation routes",flush=True)
    before,after,revoked,truth,scope = [np.concatenate(column) for column in zip(*blocks)]
    totals = summary(before,after,revoked,truth)
    if (routes,offset,totals["base"])!=(3052,430179,previous["totals"]["inherited"]):
        raise ValueError("Incomplete replay")
    by_skill = {}
    masks = {"correct":packed(before==truth),"alternative_correct":packed(after==truth)}
    for j,rule in enumerate(rules,1):
        mask = scope==j
        by_skill[rule["id"]] = summary(before[mask],after[mask],revoked[mask],truth[mask])
        masks[rule["id"]] = packed(mask & (after!=before))
    result = dict(version=bundle["version"],base_version=base["version"],training=bundle["training"],
        routes=routes,route_comparison=dict(wins=wins,ties=ties,losses=losses),
        totals=totals,by_skill=by_skill,forced=int((scope==0).sum()),
        base_predictions_sha256=previous["predictions_sha256"],
        predictions_sha256=hashlib.sha256(out.read_bytes()).hexdigest(),
        cases=sorted(cases,key=lambda c:(not c["gain"],c["id"])),masks=masks)
    (DATA/"dream.json").write_text(json.dumps(result,separators=(",",":"),allow_nan=False)+"\n",
                                  encoding="utf8",newline="\n")
    print(totals,by_skill,result["route_comparison"],groups,flush=True)


if __name__=="__main__":
    score()
