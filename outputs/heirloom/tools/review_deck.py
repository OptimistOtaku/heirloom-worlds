"""Pick six training disagreements before consulting the recorded stop."""
import json

import lightgbm as lgb
import numpy as np

from dream_inputs import DATA, batches
from heirloom.skill import version
from score_dream import case


def select(batch,bundle):
    """Pair proposals depend only on model disagreement, scope and route context."""
    n = len(batch["scope"])
    route = np.repeat(np.arange(len(batch["meta"])),[len(m["stops"])-1 for m in batch["meta"]])
    features = batch["features"]
    groups = []
    for j,rule in enumerate(bundle["skills"],1):
        model = lgb.Booster(model_str=rule["model_text"])
        raw = model.predict(features,raw_score=True,num_threads=2)
        rows = np.arange(n)
        seconds = batch["x"][rows[:,None],batch["order"][:,:2],0]
        eligible = ((batch["scope"]==j) & (raw>0) & (seconds.min(1)>=1)
                    & (seconds.max(1)<=240) & (batch["lengths"]>=5))
        # Prioritize close base scores where seeing the other option matters.
        ranked = np.argsort(features[:,2],kind="stable")
        group,stations = [],set()
        for i in ranked[eligible[ranked]]:
            m = batch["meta"][route[i]]
            if m["station"] in stations:
                continue
            stations.add(m["station"])
            group.append((i,rule["id"]))
            if len(group)==3:
                break
        if len(group)!=3:
            raise ValueError("Insufficient distinct training stations")
        groups.append(group)
    return [pair for group in zip(*groups,strict=True) for pair in group]


def deck():
    base = json.loads((DATA/"skill.json").read_bytes())
    bundle = json.loads((DATA/"dream_skill.json").read_bytes())
    if version(bundle)!=bundle["version"] or bundle["base_version"]!=base["version"]:
        raise ValueError("Incompatible training packets")
    batch = next(batches("train",base))
    rows = select(batch,bundle)
    edges = np.cumsum([len(m["stops"])-1 for m in batch["meta"]])
    cards = []
    for idx,skill in rows:
        pos = np.searchsorted(edges,idx,side="right")
        start = edges[pos-1] if pos else 0
        m = batch["meta"][pos]
        entry = case(m,idx-start,idx,batch,skill,0)
        entry.pop("gain")  # The recorded action can be neither proposal.
        entry["route"] = m["id"]
        cards.append(entry)
    return dict(version=bundle["version"],source="train",routes_screened=len(batch["meta"]),cards=cards)


if __name__=="__main__":
    result = deck()
    (DATA/"review.json").write_text(json.dumps(result,separators=(",",":"),allow_nan=False)+"\n",
                                    encoding="utf8",newline="\n")
    for c in result["cards"]:
        print(c["station"],c["step"],c["skill"],c["base"],c["alternate"],c["actual"],c["margin"])
