"""Fit two independent skills on training-only corrections and counterexamples."""
import json

import lightgbm as lgb
import numpy as np

from dream_inputs import DATA, PAIR_FEATURES, batches
from heirloom.skill import Planner, version

SCOPES = [
    ("local","Inside the zone","Compare the two leading stops when both are in the current zone."),
    ("boundary","Beyond the zone","Compare the leading pair when either lies outside the current zone or its zone is unknown.")
]


def fit():
    base = json.loads((DATA/"skill.json").read_bytes())
    Planner(base)
    blocks = {k:[] for k in (1,2)}
    n = routes = 0
    for batch in batches("train",base):
        pair, truth = batch["pair"], batch["target"]
        in_pair = (pair == truth[:,None]).any(1)
        for code in blocks:
            selected = (batch["scope"] == code) & in_pair
            blocks[code].append((batch["features"][selected], pair[selected,1] == truth[selected]))
        n += len(pair)
        routes += len(batch["meta"])
        if routes % 1024 == 0:
            print("Compiled",routes,"training routes",flush=True)
    if (n,routes) != (898415,6112):
        raise ValueError("Incomplete training set")
    result = dict(format="heirloom.dream/1",base_version=base["version"],training=n,routes=routes,
                  scope="Compare the first two ranked stops on recorded Amazon prefixes. No dispatch authority.",
                  skills=[])
    for code,(name,title,description) in enumerate(SCOPES,1):
        x,y = (np.concatenate(column) for column in zip(*blocks.pop(code)))
        model = lgb.train(dict(objective="binary",learning_rate=.075,num_leaves=23,
            min_data_in_leaf=120,max_bin=127,num_threads=4,deterministic=True,force_col_wise=True,
            seed=39,lambda_l2=2.,verbosity=-1),lgb.Dataset(x,label=y.astype(np.uint8)),
            num_boost_round=110)
        rule = dict(format="heirloom.rank/2",features=PAIR_FEATURES,trees=model.num_trees(),
                    model_text=model.model_to_string(),id=name,title=title,description=description,
                    support=len(y),corrections=int(y.sum()),base_version=base["version"])
        rule["version"] = version(rule)
        agent = Planner(rule)
        sample = x[::241]
        np.testing.assert_allclose([agent.score(row.tolist()) for row in sample],
            model.predict(sample,raw_score=True,num_threads=4),atol=1e-8,rtol=1e-8)
        result["skills"].append(rule)
        print(name,len(y),"training pairs,",int(y.sum()),"corrections",flush=True)
    result["version"] = version(result)
    (DATA/"dream_skill.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
    print("Frozen",result["version"],flush=True)


if __name__=="__main__":
    fit()
