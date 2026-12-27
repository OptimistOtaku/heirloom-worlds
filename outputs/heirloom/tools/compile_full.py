"""Build reusable local training shards. Only aggregates and reviewed examples go to Git."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from heirloom.features import ROOT, K, FEATURES, compile_route, records


def save(folder, index, batch):
    x, candidates, mask, target, meta = zip(*batch)
    path = folder / f"part-{index:03d}.npz"
    with path.with_suffix(".writing").open("wb") as f:
        np.savez(f, x=np.concatenate(x), candidates=np.concatenate(candidates).astype(np.int16),
                 mask=np.concatenate(mask), target=np.concatenate(target).astype(np.int16),
                 meta=json.dumps(meta,separators=(",",":")))
    path.with_suffix(".writing").replace(path)


def compile_split(root, name, follow=False):
    folder = root/name/"choices"
    folder.mkdir(exist_ok=True, parents=True)
    part = 0
    batch = []
    totals = dict(routes=0, decisions=0, covered=0, candidates=0, packages=0)
    for entry in records(root, name, follow):
        data = compile_route(*entry)
        x, opts, mask, target, meta = data
        if x.shape != (len(target), K, len(FEATURES)):
            raise ValueError("Unexpected choice shape")
        totals["routes"] += 1
        totals["decisions"] += len(target)
        totals["covered"] += int(((opts==target[:,None]) & mask).sum())
        totals["candidates"] += int(mask.sum())
        totals["packages"] += meta["packages"]
        batch.append(data)
        if len(batch)==128:
            save(folder, part, batch)
            print(name, totals, flush=True)
            batch.clear()
            part += 1
    if batch:
        save(folder, part, batch)
        part += 1
    totals["parts"] = part
    totals["compiler"] = sha256((Path(__file__).resolve().parents[1]/"heirloom/features.py").read_bytes()).hexdigest()
    (folder/"index.json").write_text(json.dumps(totals,indent=2),encoding="utf8")
    print(name, totals,flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,default=ROOT)
    parser.add_argument("--split",choices=["train","eval","both"],default="both")
    parser.add_argument("--follow",action="store_true",help="Wait for a concurrently running fetch_full.py")
    args = parser.parse_args()
    for split in (["train","eval"] if args.split=="both" else [args.split]):
        compile_split(args.root, split, args.follow)
