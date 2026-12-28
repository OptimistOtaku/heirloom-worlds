"""Reproduce the frozen protected handover and measure the cost of caution."""
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from heirloom.refusal import DATA, digest, shield, require, version
from heirloom.lesson_exam import Exam


def score():
    guard = shield()
    packet = json.loads((DATA/"lesson_skill.json").read_bytes())
    decision = guard.filter(packet)
    report = json.loads((DATA/"lessons.json").read_bytes())
    require(report["version"]==packet["version"] and report["replay_sha256"]==digest("lesson_replay.bin"))
    exam = Exam((DATA/"lesson_replay.bin").read_bytes(),report["lengths"],guard.teacher.base,guard.teacher.schema)
    unrestricted,old = exam.compare(packet)
    require(unrestricted["switches_sha256"]==report["switches_sha256"]
            and unrestricted["totals"]["inherited"]==report["totals"]["inherited"])
    protected,new = exam.compare(decision["packet"])
    protected,removed = exam.revoke(protected)
    require(all(a>=b for a,b in zip(old,new)) and not any(removed))
    saved = missed = 0
    for a,b,label in zip(old,new,exam.labels,strict=True):
        if a!=b:
            saved += label==1
            missed += label==2
    t = protected["totals"]
    require(t["inherited"]==report["totals"]["inherited"]+saved-missed)
    result = dict(fit=guard.fit["version"],packet=packet["version"],decision=decision,
                  reference=t["base"],unrestricted=report["totals"]["inherited"],protected=protected,
                  saved=saved,missed=missed,net=t["inherited"]-t["base"],avoided=saved-missed,
                  counterexamples_sha256=digest("counterexamples.json"),
                  replay_sha256=report["replay_sha256"],lessons_sha256=digest("lessons.json"))
    return dict(result,version=version(result))


if __name__=="__main__":
    summary = score()
    (DATA/"refusal.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf8",newline="\n")
    print(summary["version"],summary["decision"]["reason"],summary["protected"]["totals"])
