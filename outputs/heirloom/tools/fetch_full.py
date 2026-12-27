"""Fetch only public Amazon challenge objects. No AWS account or secrets needed."""
import argparse
import concurrent.futures as futures
import hashlib
import json
from pathlib import Path
import time
from urllib.request import Request, urlopen

BASE = "https://amazon-last-mile-challenges.s3.us-west-2.amazonaws.com/almrrc2021/almrrc2021-data-"
FILES = {
    "actual_sequences": (9665078, 4625218),
    "route_data": (78972162, 37777768),
    "package_data": (375437806, 166201035),
    "travel_times": (1817146363, 843104906),
}
ROOT = Path(__file__).resolve().parents[3] / "work" / "amazon-full"


def source(split, key):
    if split == "train":
        return BASE+"training/model_build_inputs/"+key+".json"
    folder = "score" if key=="actual_sequences" else "apply"
    return BASE+f"evaluation/model_{folder}_inputs/eval_{key}.json"


def fetch(url, start, end, size):
    for attempt in range(6):
        try:
            with urlopen(Request(url, headers={"Range": f"bytes={start}-{end}"}), timeout=90) as r:
                if r.status != 206 or r.headers.get("Content-Range") != f"bytes {start}-{end}/{size}":
                    raise ValueError("Unexpected AWS response or changed object")
                data = r.read(end-start+2)
                if len(data) != end-start+1:
                    raise ValueError("Incomplete block")
                return data
        except (OSError, ValueError) as exc:
            if attempt == 5:
                raise
            print("Retry", url.rsplit("/",1)[-1], start, str(exc)[:90], flush=True)
            time.sleep(2**attempt)


def download(pool, dest, url, size):
    dest.parent.mkdir(parents=True, exist_ok=True)
    partial = dest.with_suffix(".part")
    if not dest.exists():
        offset = partial.stat().st_size if partial.exists() else 0
        if offset > size:
            raise ValueError("Oversize partial file")
        step = 8 * 1024 * 1024
        with partial.open("ab") as f:
            for start in range(offset, size, step * 10):
                blocks = [pool.submit(fetch,url,n,min(n+step,size)-1,size)
                          for n in range(start,min(start+step*10,size),step)]
                for block in blocks:
                    f.write(block.result())
                f.flush()
                print(dest.parent.name,dest.name, f"{f.tell()/size:.1%}",flush=True)
        partial.rename(dest)
    if dest.stat().st_size != size:
        raise ValueError(f"Size mismatch {dest}")
    with dest.open("rb") as f:
        return dict(url=url, bytes=size, sha256=hashlib.file_digest(f, "sha256").hexdigest())


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path, default=ROOT)
    args = cli.parse_args()
    checks = {}
    with futures.ThreadPoolExecutor(max_workers=10) as pool:
        for key in ("actual_sequences", "route_data", "package_data", "travel_times"):
            for i, split in enumerate(("train","eval")):
                rel = f"{split}/{key}.json"
                checks[rel] = download(pool,args.root/rel,source(split,key),FILES[key][i])
                (args.root / "download.json").write_text(json.dumps(checks,indent=2), encoding="utf8")


if __name__ == "__main__":
    main()
