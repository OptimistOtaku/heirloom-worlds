"""Train the search and escalation policy entirely on Amazon training routes."""
import gc
import json
import lightgbm as lgb
import numpy as np

from search_inputs import COLUMNS,FOLDER,DATA
from search_routes import OUTSIDE,alternatives,route_batch
from heirloom.skill import Planner,version

BUDGETS = (0,1,5,10,20)
JUDGE = [*COLUMNS,"Omission risk","Incumbent error risk","Outside score","Gap to next outside",
         "Relative outside support",*OUTSIDE]
PARAMS = dict(objective="binary",learning_rate=.078,num_leaves=23,min_data_in_leaf=100,
              max_bin=95,num_threads=4,deterministic=True,force_col_wise=True,
              seed=47,lambda_l2=3.,verbosity=-1)


def train(name,names,x,y,rounds=88,**changes):
    params = {**PARAMS,**changes}
    model = lgb.train(params,lgb.Dataset(x,label=y.astype(np.uint8)),num_boost_round=rounds)
    p = dict(id=name,features=names,format="heirloom.rank/2",support=len(y),positives=int(y.sum()),
             trees=model.num_trees(),model_text=model.model_to_string())
    p["version"] = version(p)
    check = Planner(p)
    sample = x[::max(1,len(x)//200)]
    np.testing.assert_allclose([check.score(row.tolist()) for row in sample],
        model.predict(sample,raw_score=True,num_threads=3),atol=1e-8,rtol=1e-8)
    print(name,"positives / rows",p["positives"],len(y),flush=True)
    return p


def collect(parts,keys):
    data = {k:[] for k in keys}
    for part in parts:
        with np.load(FOLDER/"train"/f"{part:02d}.npz",allow_pickle=False) as src:
            for k in keys:
                data[k].append(src[k])
    return [np.concatenate(v) for v in data.values()]


def outside_fit():
    xs,ys = [],[]
    for part in range(32):
        b = route_batch("train",part)
        use = b["missing"]
        opts,x,sizes = alternatives(b,use)
        y = opts==np.repeat(b["truth"][use],sizes)
        if y.sum()!=use.sum():
            raise ValueError("Target absent from expanded set")
        xs.append(x)
        ys.append(y)
    x,y = np.concatenate(xs),np.concatenate(ys)
    del xs,ys,b
    return train("outside",OUTSIDE,x,y,112,min_data_in_leaf=160)


def native(packet):
    return {s["id"]:lgb.Booster(model_str=s["model_text"]) for s in packet["models"]}


def predict(models,k,x,raw=False):
    return models[k].predict(x,raw_score=raw,num_threads=4)


def compare(models,packet,b):
    """The policy reads visible state and available stops only, never error flags or targets."""
    x = b["state"]
    missing_risk = predict(models,"omission",x)
    risk = predict(models,"error",x)
    count = x[:,23+22]
    missing_risk[count<=12] = 0.
    risk[count==1] = 0.
    expand = (count>12) & (missing_risk>=packet["expand_threshold"])
    options,rows,sizes = alternatives(b,expand)
    logits = predict(models,"outside",rows,True)
    starts = np.r_[0,sizes.cumsum()[:-1]]
    top = np.maximum.reduceat(logits,starts)
    offset = np.arange(len(logits))
    best = np.minimum.reduceat(np.where(logits==np.repeat(top,sizes),offset,len(logits)),starts)
    # Score differences, not the numeric level of the conditional model, convey ambiguity.
    strength = 1 / np.add.reduceat(np.exp(logits-np.repeat(top,sizes)),starts)
    logits[best] = -np.inf
    gap = np.where(sizes>1,top-np.maximum.reduceat(logits,starts),0.)
    adjudicate = np.column_stack([x[expand],missing_risk[expand],risk[expand],top,gap,strength,rows[best]])
    return dict(miss_risk=missing_risk,risk=risk,expand=expand,options=options,features=rows,
                sizes=sizes,starts=starts,best=best,challenger=options[best],judge=adjudicate)


def decide(models,packet,b):
    d = compare(models,packet,b)
    use = np.flatnonzero(d["expand"])
    override = predict(models,"switch",d["judge"],True)>0
    proposal = b["chosen"].copy()
    proposal[use[override]] = d["challenger"][override]
    # For reconsidered rows, estimate residual error with extra search context.
    d["risk"][use] = predict(models,"review",d["judge"])
    d.update(proposal=proposal,override=override)
    return d


def fit():
    source = json.loads((DATA/"dream_skill.json").read_bytes())
    packet = dict(format="heirloom.search/1",base_version=version(source),models=[],
                  default_budget=5,scope="Historical stop review only. No dispatch authority.")
    if source["version"]!=packet["base_version"]:
        raise ValueError("Stale reference")
    x,m,e = collect(range(32),["state","missing","error"])
    packet["models"].append(train("omission",COLUMNS,x,m))
    packet["models"].append(train("error",COLUMNS,x,e))
    del x,m,e
    gc.collect()
    packet["models"].append(outside_fit())
    models = native(packet)
    xs, = collect(range(32,34),["state"])
    rates = predict(models,"omission",xs)
    rates[xs[:,45]<=12] = 0
    packet["expand_threshold"] = float(np.quantile(rates,.88))
    print("Expand above",packet["expand_threshold"],flush=True)
    inputs,answers = [],[]
    for part in range(34,42):
        b = route_batch("train",part)
        d = compare(models,packet,b)
        selected = d["expand"]
        truth = b["truth"][selected]
        answers.append(np.column_stack([b["chosen"][selected]==truth,d["challenger"]==truth]))
        inputs.append(d["judge"])
    j = np.concatenate(inputs)
    a,h = np.concatenate(answers).T
    packet["models"].append(train("switch",JUDGE,j[a|h],h[a|h],65,num_leaves=9,min_data_in_leaf=60))
    models = native(packet)
    switched = predict(models,"switch",j,True)>0
    packet["models"].append(train("review",JUDGE,j,~np.where(switched,h,a),68,num_leaves=13))
    print("Switch training",int(switched.sum()),"changes",flush=True)
    models = native(packet)
    calibration = []
    for part in range(42,48):
        b = route_batch("train",part)
        calibration.append(decide(models,packet,b)["risk"])
    risks = np.concatenate(calibration)
    packet["calibration_size"] = len(risks)
    packet["thresholds"] = [dict(budget=p,threshold=float(np.quantile(risks,1-p/100)) if p else 1.)
                            for p in BUDGETS]
    packet["version"] = version(packet)
    (DATA/"search_skill.json").write_text(json.dumps(packet,indent=2,allow_nan=False)+"\n",
                                        encoding="utf8",newline="\n")
    print("Frozen",packet["version"],packet["thresholds"],flush=True)


if __name__=="__main__":
    fit()
