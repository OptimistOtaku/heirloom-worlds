"""Measure a frozen proposal and independent expert workload on every prefix."""
from collections import Counter
import base64
from hashlib import sha256
import json
import zlib
import numpy as np

from fit_search import DATA,native,decide,route_batch,version
from search_routes import ROOT,routes


def workload(correct,missing,risk,row):
    ask = (risk>=row["threshold"]) & bool(row["budget"])
    return dict(**row,asked=int(ask.sum()),asked_errors=int((ask & ~correct).sum()),
                asked_missing=int((ask & missing).sum()),auto_matches=int((correct & ~ask).sum()))


def example(b,d,route,start,i,offset,j,kind,ask,*,capture=True):
    m = route.meta
    codes = m["codes"]
    step = i-start
    prefix = np.array(m["stops"][:step+1])
    cur = prefix[-1]
    base,proposal = b["chosen"][i],d["proposal"][i]
    left = np.setdiff1d(np.arange(len(codes)),prefix)
    ordered = left[np.argsort(route.travel[cur,left],kind="stable")]
    options = [dict(code=codes[k],zone=m["zones"][k],seconds=round(float(route.travel[cur,k]),1),
                    packages=int(route.stops[k,2])) for k in ordered]
    shortlist = [codes[k] for k in b["opts"][i,:min(12,len(left))]]
    expanded = bool(d["expand"][i])
    challenger = None
    inputs = dict(state=b["state"][i].tolist())
    if expanded:
        challenger = codes[d["challenger"][j]]
        p = d["starts"][j]
        q = p + d["sizes"][j]
        if capture:
            inputs.update(outside=[codes[k] for k in d["options"][p:q]],
                rows=base64.b64encode(zlib.compress(d["features"][p:q].astype("<f4").tobytes(),9)).decode())
    if step==0:
        reason = "This is the first departure. No earlier delivery establishes a direction."
        question = "Which stop would you use to start this route?"
    elif proposal!=base:
        reason = f"The comparison favored {codes[proposal]}, which was outside the original list."
        question = f"Would you leave the shortlist for {codes[proposal]}, keep {codes[base]}, or choose another stop?"
    elif b["state"][i,2]<=.5:
        reason = "The two leading shortlist scores are within 0.5 raw points."
        question = f"Which stop would break this close call from {codes[cur]}?"
    elif m["zones"][cur] and not any(o["zone"]==m["zones"][cur] for o in options):
        reason = "No unvisited stop remains in the current zone."
        question = "Where would you enter the next delivery zone?"
    else:
        reason = ("The best outside option did not displace the original choice." if expanded else
                  "The original ranking remains in effect.")
        question = f"Which remaining stop would you choose from {codes[cur]}?"
    return dict(id=int(offset+i),station=m["station"],date=m["date"],step=int(step+1),
                current=codes[cur],zone=m["zones"][cur],remaining=len(left),shortlist=shortlist,
                options=options,base=codes[base],proposal=codes[proposal],challenger=challenger,
                actual=codes[b["truth"][i]],expanded=expanded,missing=bool(b["missing"][i]),
                ask=bool(ask[i]),risk=float(d["risk"][i]),miss_risk=float(d["miss_risk"][i]),
                reason=reason,question=question,kind=kind,inputs=inputs)


def evaluate():
    packet = json.loads((DATA/"search_skill.json").read_bytes())
    dream = json.loads((DATA/"dream.json").read_bytes())
    if version(packet)!=packet["version"] or packet["base_version"]!=dream["version"]:
        raise ValueError("Model revision mismatch")
    models = native(packet)
    default = next(r for r in packet["thresholds"] if r["budget"]==packet["default_budget"])
    path = ROOT/"search.tsv"
    blocks,case_list,seen = [],[],set()
    counts = Counter()
    per_route = Counter()
    added = changed = offset = 0
    with path.open("w",encoding="ascii",newline="") as stream:
        stream.write("actual\tbase\tproposal\tmissing\texpanded\task\n")
        for part in range(24):
            b = route_batch("eval",part)
            if str(b["revision"])!=packet["base_version"]:
                raise ValueError("Stale derived inputs")
            # Pass only information available at departure.
            public = {k:b[k] for k in ("meta","travel","stops","opts","chosen","state")}
            d = decide(models,packet,public)
            before = b["chosen"]==b["truth"]
            after = d["proposal"]==b["truth"]
            ask = d["risk"]>=default["threshold"]
            missing,expanded = b["missing"],d["expand"]
            override = d["proposal"]!=b["chosen"]
            if (override & ~expanded).any() or (override & after & ~missing).any():
                raise ValueError("Unjustified replacement")
            added += int(d["sizes"].sum())
            changed += int(override.sum())
            position = np.cumsum(expanded)-1
            # Examples are illustrative and never feed back into the decision.
            groups = {
                "rescued":missing & after,
                "regression":before & ~after,
                "review":ask & expanded & ~after & ~missing,
                "miss":missing & ~expanded,
                "direct":~ask & ~expanded & after,
                "uncertain":ask & ~expanded,
                "departure":(b["state"][:,40]==0) & ask & missing & ~after,
            }
            for start,end,r in routes(b):
                codes = r.meta["codes"]
                if not np.array_equal(b["truth"][start:end],r.meta["stops"][1:]):
                    raise ValueError("Recorded target mismatch")
                stream.writelines(f"{codes[b['truth'][i]]}\t{codes[b['chosen'][i]]}\t{codes[d['proposal'][i]]}\t"
                                  f"{int(missing[i])}\t{int(expanded[i])}\t{int(ask[i])}\n" for i in range(start,end))
                delta = int(after[start:end].sum())-int(before[start:end].sum())
                per_route["wins" if delta>0 else "losses" if delta<0 else "ties"] += 1
                for key,mask in groups.items():
                    pair = (key,r.meta["station"])
                    if pair in seen or counts[key]>=4:
                        continue
                    for i in np.flatnonzero(mask[start:end])+start:
                        if offset+i in seen or b["state"][i,45]<14:
                            continue
                        case_list.append(example(b,d,r,start,i,offset,position[i],key,ask))
                        counts[key] += 1
                        seen.update([pair,offset+i])
                        break
            offset += len(before)
            blocks.append((before,after,expanded,missing,d["risk"],d["miss_risk"]))
            print("Evaluated",offset,"decisions",flush=True)
    before,after,expanded,missing,risk,miss_risk = [np.concatenate(a) for a in zip(*blocks)]
    budgets = [workload(after,missing,risk,row) for row in packet["thresholds"]]
    w = next(row for row in budgets if row["budget"]==default["budget"])
    totals = dict(decisions=offset,base=int(before.sum()),proposal=int(after.sum()),added=added,
        missing=int(missing.sum()),expanded=int(expanded.sum()),recovered=int((missing & expanded).sum()),
        rescued=int((missing & after).sum()),gains=int((~before & after).sum()),
        losses=int((before & ~after).sum()),changed=changed,
        **{k:w[k] for k in ("asked","asked_errors","asked_missing","auto_matches")})
    if (offset,totals["base"],totals["missing"])!=(430179,344933,9895):
        raise ValueError("Reference experiment differs")
    def reliability(scores,label):
        bins = []
        for a in range(10):
            subset = (scores>=a/10)&(scores<(a+1)/10)
            if subset.any():
                bins.append(dict(start=a/10,decisions=int(subset.sum()),mean=float(scores[subset].mean()),
                                 observed=float(label[subset].mean())))
        return bins
    order = list(groups)
    case_list.sort(key=lambda c:(order.index(c["kind"]),c["id"]))
    report = dict(version=packet["version"],base_version=dream["version"],totals=totals,
        default_budget=default["budget"],expand_threshold=packet["expand_threshold"],budgets=budgets,
        by_route=dict(per_route),reliability=dict(error=reliability(risk,~after),
        omission=reliability(miss_risk,missing)),cases=case_list,
        base_predictions_sha256=dream["predictions_sha256"],predictions_sha256=sha256(path.read_bytes()).hexdigest())
    (DATA/"search.json").write_text(json.dumps(report,separators=(",",":"),allow_nan=False)+"\n",
                                    encoding="utf8",newline="\n")
    print(totals,per_route,counts,budgets,flush=True)


if __name__=="__main__":
    evaluate()
