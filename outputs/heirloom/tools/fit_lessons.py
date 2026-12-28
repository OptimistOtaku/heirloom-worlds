"""Learn and freeze correction skills using training-only demonstrations and challenges."""
import json
from hashlib import sha256
import zlib

from lesson_inputs import DATA, PATH, ROOT, NAMES, SCOPE, np, version, route_batch, routes
from heirloom.corrections import Teacher, require, screen


def part_data(split,i):
    with np.load(PATH/split/f"{i:02d}.npz",allow_pickle=False) as bag:
        d = {k:bag[k] for k in bag.files}
    require(str(d["schema"])==version(dict(scope=SCOPE,names=NAMES)))
    require(str(d["revision"])==json.loads((DATA/"search_skill.json").read_bytes())["version"])
    with np.load(ROOT/split/"choices"/f"part-{i:03d}.npz",allow_pickle=False) as bag:
        meta = json.loads(str(bag["meta"]))
        require(np.array_equal(bag["target"],d["actual"]))
    return d,meta


def prepare():
    groups = [set(),set(),set()]
    cards = []
    indexes = [bytearray(),bytearray()]
    count = [0,0,0]
    for i in range(48):
        d,meta = part_data("train",i)
        section = int(i>=4)+int(i>=32)
        group = groups[section]
        group.update(m["id"] for m in meta)
        valid = d["valid"]
        gain = d["actual"]==d["alt"]
        loss = d["actual"]==d["base"]
        count[section] += len(valid)
        if i>=4:
            rows = np.empty(valid.sum(),dtype=[("flags","<u8"),("route","<u2"),("effect","i1")])
            rows["flags"] = d["flags"][valid]
            rid = np.repeat(np.arange(len(meta))+128*i,[len(m["codes"])-1 for m in meta])
            rows["route"] = rid[valid]
            rows["effect"] = gain[valid].astype(int)-loss[valid]
            indexes[section-1].extend(rows.tobytes())
            continue
        b = route_batch("train",i)
        for start,end,r in routes(b):
            m = r.meta
            codes = m["codes"]
            for category in (gain,loss):
                candidates = np.flatnonzero((valid & category)[start:end])+start
                if not len(candidates):
                    continue
                # One high-ambiguity example of each action per route, no exam access.
                j = int(candidates[abs(b["state"][candidates,81]).argmin()])
                cur = m["stops"][j-start]
                def option(k):
                    return dict(code=codes[k],zone=m["zones"][k],packages=int(r.stops[k,2]),
                                seconds=round(float(r.travel[cur,k]),1))
                cards.append(dict(id=len(cards),station=m["station"],date=m["date"],step=j-start+1,
                    current=codes[cur],zone=m["zones"][cur],proposal=option(d["base"][j]),
                    alternative=option(d["alt"][j]),actual=codes[d["actual"][j]],flags=int(d["flags"][j])))
    require(len(set.union(*groups))==6112 and sum(map(len,groups))==6112 and sum(count)==898415)
    study = dict(base_version=json.loads((DATA/"search_skill.json").read_bytes())["version"],
        scope=SCOPE,names=NAMES,schema=version(dict(scope=SCOPE,names=NAMES)),
        splits=[dict(role=name,routes=len(group),decisions=n) for name,group,n in
                zip(("teach","discover","validate"),groups,count)])
    for name,raw in zip(("discover","validate"),indexes):
        content = zlib.compress(raw,9)
        (DATA/f"lesson_{name}.bin").write_bytes(content)
        study[name+"_sha256"] = sha256(content).hexdigest()
    return study,cards,Teacher(study,*indexes)


def fit():
    study,cards,teacher = prepare()
    tests,approved,rejected = [],[],[]
    examples = [c for c in cards if c["actual"]==c["alternative"]["code"]]
    confirmed = [c for c in cards if c["actual"]==c["proposal"]["code"]]
    for i,card in enumerate(examples[:128]):
        result = teacher.propose(card["flags"])
        tests.append(dict(card=card["id"],version=result["version"],passed=result["passed"],
                          discovery=result["discovery"],validation=result["validation"]))
        (approved if result["passed"] else rejected).append((result,card))
        if i%20==0:
            print("Probed",i+1,"passed",len(approved),flush=True)
    def priority(item):
        lesson = item[0]["validation"]
        return lesson["gains"]-lesson["losses"]
    approved.sort(key=priority,reverse=True)
    rejected.sort(key=priority,reverse=True)
    rules = [r["rule"] for r,c in approved[:64]]
    packet = teacher.packet(rules)
    union = []
    for idx in (teacher.discovery,teacher.validation):
        mask = 0
        for r in packet["rules"]:
            mask |= idx.select(r)
        union.append(idx.metrics(mask))
    print("Approved",len(approved),"unique",len(packet["rules"]),union,flush=True)
    print("Best candidates",[(t["card"],t["validation"]) for t in sorted(tests,key=lambda t:
        t["validation"]["gains"]-t["validation"]["losses"],reverse=True)[:3]],flush=True)
    require(bool(rules) and not screen(*union),"No collection cleared the gate.")
    deck,seen = [],set()
    for result,card in [*approved,*rejected[:5]]:
        if result["version"] in seen or len(deck)>=8 and result["passed"]:
            continue
        seen.add(result["version"])
        deck.append(card)
    deck.extend(confirmed[:3])
    study.update(version=packet["version"],probes=tests,approved=len(approved),
                 cards=deck,discovery=union[0],validation=union[1])
    for name,data in (("lesson_training",study),("lesson_skill",packet)):
        (DATA/f"{name}.json").write_text(json.dumps(data,indent=2)+"\n",encoding="utf8",newline="\n")


if __name__=="__main__":
    fit()
