"""Learn a joint route-resampling threshold from training only. No exam imports."""
import json
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from heirloom.refusal import DATA, deltas, digest, route_noise, training, require, version, Shield

ROOT = DATA.parents[2]/"work"/"amazon-full"
N = 2016
SEED = 62026
DRAWS = 4096


def shards(parts):
    for i in parts:
        with np.load(ROOT/"train"/"choices"/f"part-{i:03d}.npz",allow_pickle=False) as bag:
            meta = json.loads(str(bag["meta"]))
            truth = bag["target"]
        with np.load(ROOT/"lessons"/"train"/f"{i:02d}.npz",allow_pickle=False) as bag:
            d = {k:bag[k] for k in bag.files}
        with np.load(ROOT/"search"/"train"/f"{i:02d}.npz",allow_pickle=False) as bag:
            margin = bag["state"][:,81]
            require(np.array_equal(d["base"],bag["chosen"]))
        require(np.array_equal(d["actual"],truth))
        j = 0
        for m in meta:
            end = j+len(m["codes"])-1
            yield d,margin,slice(j,end)
            j = end
        require(j==len(truth))


def anchors():
    # Reconstruct fit_lessons.prepare's stable ordering without loading regression rows.
    for d,margin,sl in shards(range(4)):
        idx = np.arange(sl.start,sl.stop)
        for key in ("alt","base"):
            candidates = idx[d["valid"][sl] & (d[key][sl]==d["actual"][sl])]
            if len(candidates):
                pick = candidates[abs(margin[candidates]).argmin()]
                yield key,int(d["flags"][pick])


def control(critical):
    # The earlier pair model can overturn the wave-two first choice when its score is positive.
    # Training-only positive control, outside the correction selection family.
    impact = []
    for d,margin,sl in shards(range(32,48)):
        changed = margin[sl]>0
        after,before = d["base"][sl]==d["actual"][sl],d["alt"][sl]==d["actual"][sl]
        impact.append(int((changed&after).sum()-(changed&before).sum()))
    require(len(impact)==N)
    net = sum(impact)
    bound = critical*route_noise(impact,N)
    return dict(comparison="Wave 3 pair switches vs Wave 2 on training validation",net=net,
                margin=round(bound,3),clears_margin=net>bound)


def fit():
    teacher,meta = training()
    saved = meta["probes"]
    signals = dict(enumerate(anchors()))
    rules = {}
    for entry in saved:
        action,flags = signals[entry["card"]]
        require(action=="alt")
        r = teacher.propose(flags)
        require(all(entry[k]==r[k] for k in ("version","passed","validation","discovery")))
        rules[r["version"]] = r["rule"]
    archive = json.loads((DATA/"lesson_skill.json").read_bytes())
    require(archive==teacher.packet([rules[e["version"]] for e in saved if e["passed"]]))
    idx = teacher.validation
    cols = []
    union = 0
    for rev,rule in sorted(rules.items()):
        m = idx.select(rule)
        if rule in archive["rules"]:
            union |= m
        cols.append(m)
    cols.append(union)
    matrix = np.zeros((N,len(cols)))
    for j,m in enumerate(cols):
        for i,val in deltas(idx,m).items():
            require(4096<=i<4096+N)
            matrix[i-4096,j] = val
    noise = np.std(matrix,axis=0)*np.sqrt(N)
    require((noise>0).all())
    rng = np.random.default_rng(SEED)
    # Each replicate draws the same whole routes for every candidate, preserving correlation.
    worst = []
    for _ in range(DRAWS//64):
        samples = rng.integers(N,size=(64,N))
        weights = np.array([np.bincount(s,minlength=N) for s in samples])
        worst.extend(np.max(((1-weights)@matrix)/noise,axis=1))
    critical = round(float(sorted(worst)[int(np.ceil(.95*DRAWS))-1]),8)
    result = dict(format="heirloom.refusal/1",base_version=teacher.base,schema=teacher.schema,
                  training_sha256=digest("lesson_training.json"),seed=SEED,draws=DRAWS,
                  proposals=len(saved),distinct=len(rules),routes=N,critical=critical,
                  versions=sorted(rules),control=control(critical))
    result["version"] = version(result)
    examiner = Shield(teacher,result)
    print(result["version"],critical,result["control"],flush=True)
    print(examiner.filter(archive),flush=True)
    (DATA/"refusal_fit.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf8",newline="\n")


if __name__=="__main__":
    fit()
