"""Reproduce wave three and cache action-time features for the search policy."""
import argparse
import json
import time
import lightgbm as lgb
import numpy as np
from dream_inputs import ROOT, DATA, PAIR_FEATURES, batches
from heirloom.skill import version

COLUMNS = [*PAIR_FEATURES,"Pair margin","Override","Inside zone","Stop 12 travel",
           "Shortlist travel spread","Known zones represented","Nearby same zone"]
FOLDER = ROOT/"search"


def extract(split):
    base = json.loads((DATA/"skill.json").read_bytes())
    pair = json.loads((DATA/"dream_skill.json").read_bytes())
    if version(base)!=pair["base_version"] or version(pair)!=pair["version"]:
        raise ValueError("Incompatible base or add-ons")
    models = [lgb.Booster(model_str=p["model_text"]) for p in pair["skills"]]
    dest = FOLDER/split
    dest.mkdir(exist_ok=True,parents=True)
    total = 0
    started = time.monotonic()
    for part, b in enumerate(batches(split,base,with_travel=True)):
        x,scope,features = b["x"],b["scope"],b["features"]
        margin = np.zeros(len(x))
        for j,model in enumerate(models,1):
            active = scope==j
            margin[active] = model.predict(features[active],raw_score=True,num_threads=3)
        rows = np.arange(len(x))
        chosen = b["pair"][rows,(margin>0).astype(int)]
        mask = np.arange(12)[None,:]<b["lengths"][:,None]
        last = x[rows,b["lengths"]-1,0]
        zones = []
        for m in b["meta"]:
            z = np.array(m["zones"],dtype=object)
            for k in range(len(m["stops"])-1):
                row = len(zones)
                zones.append(len({v for v in z[b["opts"][row,:b["lengths"][row]]] if v}))
        state = np.column_stack([features,margin,margin>0,scope==1,last,last-x[:,0,0],
                                 zones,(mask & (x[:,:,7]>0)).sum(1)]).astype(np.float32)
        if state.shape!=(len(x),len(COLUMNS)) or not np.isfinite(state).all():
            raise ValueError("Unexpected search input")
        missing = ~((b["opts"]==b["target"][:,None]) & mask).any(1)
        np.savez(dest/f"{part:02d}.npz",state=state,chosen=chosen,missing=missing,
                 error=chosen!=b["target"],travel=np.concatenate([m.ravel() for m in b["travel"]]),
                 revision=pair["version"])
        total += len(x)
        print(split,part+1,total,"rows",round(time.monotonic()-started,1),"s",flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("split",choices=["train","eval"])
    extract(parser.parse_args().split)
