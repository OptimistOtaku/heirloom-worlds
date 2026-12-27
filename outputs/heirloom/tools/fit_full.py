"""Fit the apprentice on official training routes only, in bounded-memory batches."""
import argparse
import gc
import json
from pathlib import Path
import sys
import time

import lightgbm as lgb
import numpy as np

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))
from heirloom.features import FEATURES, K, ROOT
from heirloom.skill import Planner, version

PARAMS = dict(objective="binary", learning_rate=0.1, num_leaves=31, min_data_in_leaf=100,
              max_bin=63, num_threads=4, deterministic=True, force_col_wise=True, seed=27,
              feature_fraction=0.92, lambda_l2=1.0, verbosity=-1)
ROUNDS = 12


def rows(folder, index, follow):
    path = folder/f"part-{index:03d}.npz"
    while follow and not path.is_file():
        time.sleep(3)
    with np.load(path, allow_pickle=False) as data:
        chosen = data["target"][:,None] == data["candidates"]
        mask = data["mask"]
        lengths = mask.sum(1)
        # Include even shortlist misses as all-negative examples.
        return data["x"][mask], chosen[mask], len(json.loads(str(data["meta"]))), len(lengths)


def fit(root, follow):
    train = root/"train"/"choices"
    model = None
    support = routes = examples = 0
    for start in range(0,48,4):
        pieces = [rows(train,i,follow) for i in range(start,start+4)]
        routes += sum(t[2] for t in pieces)
        support += sum(t[3] for t in pieces)
        x = np.concatenate([p[0] for p in pieces])
        y = np.concatenate([p[1] for p in pieces])
        del pieces
        examples += len(y)
        data = lgb.Dataset(x,label=y.astype(np.uint8), feature_name=[f"f{i}" for i in range(len(FEATURES))])
        # Update one ensemble sequentially on 12 disjoint route batches. No evaluation data.
        model = lgb.train(PARAMS,data,num_boost_round=ROUNDS,init_model=model)
        print(f"Fitted {model.num_trees()} trees on {routes} routes / {support} decisions",flush=True)
        del data, x, y
        gc.collect()
    index = train/"index.json"
    while follow and not index.exists():
        time.sleep(1)
    stats = json.loads(index.read_text())
    if (routes,support,examples) != (6112,898415,stats["candidates"]):
        raise ValueError("Unexpected training coverage")
    skill = dict(format="heirloom.rank/2",model="LightGBM",routes=routes,support=support,
                 candidates=K, features=FEATURES,trees=model.num_trees(),training_rows=examples,
                 scope="One-step imitation on recorded Amazon prefixes. No dispatch authority.",
                 compiler=stats["compiler"],model_text=model.model_to_string())
    skill["version"] = version(skill)
    planner = Planner(skill)
    sample = rows(train,0,False)[0][:500]
    np.testing.assert_allclose([planner.score(r.tolist()) for r in sample],
                               model.predict(sample,raw_score=True,num_threads=4),rtol=1e-8,atol=1e-8)
    (PROJECT/"data"/"skill.json").write_text(json.dumps(skill,indent=2)+"\n",encoding="utf8")
    print("Frozen", skill["version"], "portable score parity verified.")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,default=ROOT)
    parser.add_argument("--follow",action="store_true")
    args = parser.parse_args()
    fit(args.root,args.follow)
