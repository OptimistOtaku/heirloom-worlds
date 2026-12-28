"""Expose all in-scope training departures for local teaching without filtering on outcomes."""
from hashlib import sha256
import json
import zlib

from fit_lessons import part_data, DATA, route_batch, routes, np, require


def build():
    cards = []
    for part in range(4):
        d,meta = part_data("train",part)
        b = route_batch("train",part)
        for start,end,r in routes(b):
            m = r.meta
            codes = m["codes"]
            for j in np.flatnonzero(d["valid"][start:end])+start:
                cur = m["stops"][j-start]
                def option(k):
                    v = r.xy[k]-r.xy[cur]
                    return dict(code=codes[k],zone=m["zones"][k],packages=int(r.stops[k,2]),
                        seconds=round(float(r.travel[cur,k]),1),service=round(float(r.stops[k,3]),1),
                        north=round(float(v[0]),1),east=round(float(v[1]),1))
                cards.append(dict(id=len(cards)+10000,station=m["station"],date=m["date"],step=int(j-start+1),
                    current=codes[cur],zone=m["zones"][cur],proposal=option(d["base"][j]),
                    alternative=option(d["alt"][j]),actual=codes[d["actual"][j]],flags=int(d["flags"][j])))
    manifest = json.loads((DATA/"lesson_training.json").read_bytes())
    join = {identity(c):c["id"] for c in cards}
    mappings = {c["id"]:join[identity(c)] for c in manifest["cards"]}
    require(len(set(mappings.values()))==len(mappings))
    raw = json.dumps(dict(cards=cards,mappings=mappings),separators=(",",":"),allow_nan=False).encode()
    content = zlib.compress(raw,9)
    (DATA/"lesson_cards.bin").write_bytes(content)
    print(len(cards),sha256(content).hexdigest())


def identity(c):
    return tuple(c[k] for k in ("station","date","step","current","flags","actual"))+(
        c["proposal"]["code"],c["alternative"]["code"])


if __name__=="__main__":
    build()
