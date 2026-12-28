"""Score the frozen packet and each rule independently. No fitting or threshold selection."""
from hashlib import sha256
from io import BytesIO
import json
import zlib

from fit_lessons import part_data, DATA, ROOT, require, version, np
from heirloom import recipient
from heirloom.lesson_exam import Exam


def score():
    packet, training, search = [json.loads((DATA/f"{key}.json").read_bytes())
                                for key in ("lesson_skill","lesson_training","search")]
    require(version(packet)==training["version"]==packet["version"])
    require(packet["base_version"]==training["base_version"]==search["version"])
    require(packet["schema"]==training["schema"])
    original = (ROOT/"search.tsv").read_bytes()
    require(sha256(original).hexdigest()==search["predictions_sha256"])
    seq = iter(BytesIO(original))
    next(seq)
    lengths,info,flags,keys = [],[],[],bytearray()
    for part in range(24):
        d,routes = part_data("eval",part)
        flags.append(np.where(d["valid"],d["flags"],np.uint64(1<<63)).astype("<u8"))
        i = 0
        for m in routes:
            codes = m["codes"]
            lengths.append(len(codes)-1)
            for step,cur in enumerate(m["stops"][:-1],1):
                actual,prior,base,_,expanded,_ = next(seq).decode("ascii").strip().split("\t")
                require(prior==codes[d["base"][i]] and actual==codes[d["actual"][i]] and
                        bool(int(expanded))==bool(d["expanded"][i]))
                alternative = codes[d["alt"][i]] if d["valid"][i] else base
                if d["valid"][i]:
                    require(prior==base and alternative!=base and int(expanded)==0)
                keys.append(1 if actual==base else 2 if actual==alternative else 0)
                info.append((m["station"],step,codes[cur],base,alternative,actual))
                i += 1
        require(i==len(d["valid"]))
    require(next(seq,None) is None)
    flags = np.concatenate(flags)
    valid = flags!=1<<63
    content = zlib.compress(flags.tobytes()+keys,9)
    exam = Exam(content,lengths,packet["base_version"],packet["schema"])
    result,changes = exam.compare(packet)
    result,revoked = exam.revoke(result)
    require(result["totals"]["base"]==search["totals"]["proposal"])
    print("Full",result,flush=True)
    examples,ablation,union = {},[],np.zeros(exam.n,dtype=bool)
    for rule in packet["rules"]:
        single = recipient.packet(exam.base,exam.schema,[rule])
        branch,switches = exam.compare(single)
        selected = valid & ((flags & rule["on"])==rule["on"]) & ((flags & rule["off"])==0)
        require(selected.tobytes()==switches)
        union |= selected
        impact = dict(version=single["version"],**branch["totals"],by_route=branch["by_route"])
        for key in ("revoked","restored"):
            del impact[key]
        ablation.append(impact)
        print("Single",impact,flush=True)
    require(union.tobytes()==changes)
    lines = ["actual\tbase\tinherited\trevoked\n"]
    seen = {}
    for i,(station,step,cur,base,alternative,actual) in enumerate(info):
        chosen = alternative if changes[i] else base
        restored = alternative if revoked[i] else base
        lines.append(f"{actual}\t{base}\t{chosen}\t{restored}\n")
        if not valid[i]:
            continue
        kind = ("other","loss","gain")[keys[i]]
        slot = (station,kind,bool(changes[i]))
        if seen.get(slot,0)>=3:
            continue
        seen[slot] = seen.get(slot,0)+1
        examples[i] = dict(row=i,station=station,step=step,current=cur,base=base,
                           alternative=alternative,actual=actual,kind=kind)
    raw = "".join(lines).encode("ascii")
    (ROOT/"lessons.tsv").write_bytes(raw)
    (DATA/"lesson_replay.bin").write_bytes(content)
    report = dict(version=packet["version"],base_version=exam.base,**result,rules=len(packet["rules"]),
        lengths=lengths,eligible=int(valid.sum()),examples=list(examples.values()),single_rules=ablation,
        replay_sha256=sha256(content).hexdigest(),training_sha256=sha256((DATA/"lesson_training.json").read_bytes()).hexdigest(),
        predictions_sha256=sha256(raw).hexdigest(),base_predictions_sha256=search["predictions_sha256"])
    (DATA/"lessons.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf8",newline="\n")


if __name__=="__main__":
    score()
