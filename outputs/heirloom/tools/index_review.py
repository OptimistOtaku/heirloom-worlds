"""Optional read-only worklist for all flagged decisions. Never writes reviewer choices."""
import json
import sqlite3
import zlib
from hashlib import sha256

import numpy as np

from fit_search import DATA,native,decide,route_batch,version
from search_routes import ROOT,routes
from score_search import example


def create(db):
    report = json.loads((DATA/"search.json").read_bytes())
    packet = json.loads((DATA/"search_skill.json").read_bytes())
    if version(packet)!=report["version"]:
        raise ValueError("Search revision changed")
    path = ROOT/"search.tsv"
    if sha256(path.read_bytes()).hexdigest()!=report["predictions_sha256"]:
        raise ValueError("Run the frozen proposal audit first")
    limit = min(r["threshold"] for r in report["budgets"])
    default = next(r["threshold"] for r in report["budgets"] if r["budget"]==report["default_budget"])
    db.execute("CREATE TABLE facts (report TEXT, version TEXT)")
    db.execute("INSERT INTO facts VALUES (?,?)",(sha256((DATA/"search.json").read_bytes()).hexdigest(),report["version"]))
    db.execute("CREATE TABLE queue(id INTEGER PRIMARY KEY,risk REAL,content BLOB)")
    models = native(packet)
    offset = 0
    with path.open("r",encoding="ascii") as rows:
        next(rows)
        for part in range(24):
            b = route_batch("eval",part)
            d = decide(models,packet,{k:b[k] for k in ("meta","travel","stops","opts","chosen","state")})
            ask = d["risk"]>=default
            pos = np.cumsum(d["expand"])-1
            for start,end,route in routes(b):
                codes = route.meta["codes"]
                for i in range(start,end):
                    expected = [codes[b["truth"][i]],codes[b["chosen"][i]],codes[d["proposal"][i]],
                        str(int(b["missing"][i])),str(int(d["expand"][i])),str(int(ask[i]))]
                    if expected!=next(rows).split():
                        raise ValueError("Index differs from audited decision")
                    if d["risk"][i]<limit:
                        continue
                    c = example(b,d,route,start,i,offset,pos[i],"queue",ask,capture=False)
                    del c["inputs"]
                    blob = zlib.compress(json.dumps(c,separators=(",",":"),allow_nan=False).encode(),1)
                    db.execute("INSERT INTO queue VALUES (?,?,?)",(c["id"],c["risk"],blob))
            offset += len(ask)
            print("Indexed through decision",offset,flush=True)
        if next(rows,None) is not None:
            raise ValueError("Incomplete replay")
    db.execute("CREATE INDEX queue_risk ON queue(risk DESC,id)")
    for row in report["budgets"]:
        total = db.execute("SELECT COUNT(*) FROM queue WHERE risk>=?",(row["threshold"],)).fetchone()[0]
        if total!=row["asked"]:
            raise ValueError("Question count mismatch")
    return db.execute("SELECT COUNT(*) FROM queue").fetchone()[0]


if __name__=="__main__":
    out = ROOT/"review.sqlite"
    build = out.with_suffix(".building")
    if build.exists():
        raise SystemExit("A prior build is present. Inspect before replacing it.")
    db = sqlite3.connect(build)
    try:
        with db:
            count = create(db)
    finally:
        db.close()
    build.replace(out)
    print(count,"local review cases verified")
