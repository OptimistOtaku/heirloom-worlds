"""Reconstruct the two best live options and their directed travel context.

The extractor never consumes the answer when constructing an observation. Pair labels
are computed afterward and are used only in the training or reporting layer.
"""
from pathlib import Path
import json
import sys

import lightgbm as lgb
import numpy as np

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))
from heirloom.features import ROOT, FEATURES, objects

DATA = PROJECT/"data"
CONTEXT = [
    "First to second", "Second to first", "Extra time taking second first",
    "Other entry to first", "Other entry to second", "Entry difference",
    "Onward without second", "Onward without first", "Two-stop exit difference",
    "Inward advantage of first", "Inward advantage of second",
    "Skip first via another stop", "Skip second via another stop",
    "First insertion cost", "Second insertion cost", "Insertion difference",
    "Stops closer to first", "Stops closer to second", "Same known destination zone"
]
PAIR_FEATURES = (["Top score", "Runner-up score", "Top gap", "Gap to third"]
                 + CONTEXT + [s+f for s in ("First / ", "Second / ") for f in FEATURES]
                 + ["Difference / "+FEATURES[i] for i in (0,3,4,6,13,14,15,16,19,20)])


def paired_context(seconds, current, left, first, second, zones):
    """Row t uses only the visible prefix and the unordered remaining set."""
    rows = np.arange(len(current))
    ab, ba = seconds[first,second], seconds[second,first]
    a, b = seconds[current,first], seconds[current,second]
    other = left.copy()
    other[rows,first] = other[rows,second] = False
    # Minima are zero if no third destination exists. Remaining count is a feature.
    def least(cost):
        return np.where(other.any(1),np.where(other,cost,np.inf).min(1),0.)
    to_a, to_b = seconds.T[first], seconds.T[second]
    from_a, from_b = seconds[first], seconds[second]
    incoming_a, incoming_b = least(to_a), least(to_b)
    exit_a, exit_b = least(from_a), least(from_b)
    current_to = seconds[current]
    via_a = least(current_to + to_a) - a
    via_b = least(current_to + to_b) - b
    insert_a = a + least(from_a - current_to)
    insert_b = b + least(from_b - current_to)
    diff = (b + ba) - (a + ab)
    return np.column_stack([ab, ba, diff, incoming_a, incoming_b, incoming_a-incoming_b,
        exit_a, exit_b, diff + exit_a-exit_b, incoming_a-a, incoming_b-b, via_a, via_b,
        insert_a, insert_b, insert_a-insert_b, (other & (to_a<to_b)).sum(1),
        (other & (to_b<to_a)).sum(1), (zones[first] != None) & (zones[first]==zones[second])  # noqa: E711
        ]).astype(np.float32)


def route_context(m, matrix, code_pairs):
    codes = m["codes"]
    if set(matrix) != set(codes):
        raise ValueError("Travel matrix does not match stops")
    seconds = np.array([[matrix[a][b] for b in codes] for a in codes],dtype=np.float32)
    current = np.asarray(m["stops"][:-1])
    left = np.ones((len(current),len(codes)),dtype=bool)
    left[np.arange(len(current)),current] = False
    left = np.logical_and.accumulate(left,axis=0)
    if not left[np.arange(len(current))[:,None],code_pairs].all():
        raise ValueError("A ranked candidate was already visited")
    return paired_context(seconds,current,left,*code_pairs.T,np.array(m["zones"],dtype=object))


def batches(split, packet, *, with_travel=False):
    folder = ROOT/split/"choices"
    index = json.loads((folder/"index.json").read_bytes())
    if packet["features"] != FEATURES or index["compiler"] != packet["compiler"]:
        raise ValueError("Mismatch with the frozen base model")
    model = lgb.Booster(model_str=packet["model_text"])
    matrices = objects(ROOT/split/"travel_times.json")
    for part in range(index["parts"]):
        with np.load(folder/f"part-{part:03d}.npz",allow_pickle=False) as data:
            x, opts, mask, target = (data[k] for k in ("x","candidates","mask","target"))
            meta = json.loads(str(data["meta"]))
        scores = model.predict(x.reshape(-1,len(FEATURES)),raw_score=True,
                               num_threads=4).reshape(mask.shape)
        scores[~mask] = -np.inf
        order = np.argsort(-scores,axis=1,kind="stable")[:,:3]
        lengths = mask.sum(1)
        order[lengths<2,1] = order[lengths<2,0]
        order[lengths<3,2] = order[lengths<3,1]
        rows = np.arange(len(x))
        first, second, third = order.T
        a,b,c = (scores[rows,k] for k in (first,second,third))
        pair = opts[rows[:,None],order[:,:2]]
        contexts, start = [], 0
        travel = []
        for m in meta:
            rid, matrix = next(matrices)
            if rid != m["id"]:
                raise ValueError("Travel matrix order changed")
            end = start + len(m["stops"])-1
            contexts.append(route_context(m,matrix,pair[start:end]))
            if with_travel:
                codes = m["codes"]
                travel.append(np.array([[matrix[a][b] for b in codes] for a in codes],dtype=np.float32))
            start = end
        if start != len(x):
            raise ValueError("Route length mismatch")
        f,s = x[rows,first], x[rows,second]
        delta = (f-s)[:,[0,3,4,6,13,14,15,16,19,20]]
        features = np.column_stack([a,b,a-b,b-c,np.concatenate(contexts),f,s,delta]).astype(np.float32)
        if features.shape != (len(x),len(PAIR_FEATURES)) or not np.isfinite(features).all():
            raise ValueError("Invalid pair observation")
        # 0 is a forced choice, 1 stays inside the current zone, 2 compares all other pairs.
        scope = np.where(lengths<2,0,np.where((f[:,7]>0)&(s[:,7]>0),1,2))
        yield dict(features=features,scope=scope,pair=pair,target=target,meta=meta,
                   x=x,opts=opts,lengths=lengths,order=order,travel=travel)
    if next(matrices,None) is not None:
        raise ValueError("Unused route matrix")
