"""One judge-owned episode as JSON Lines over stdin/stdout, or a local control run."""
import argparse
import json
from pathlib import Path
from queue import Empty, Queue
import secrets
import sys
from threading import Thread

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from heirloom.arena import Arena, LEVELS, act


def unique(fields):
    obj = dict(fields)
    if len(obj)!=len(fields):
        raise ValueError("Duplicate key")
    return obj


def read_action(seconds):
    # A silent peer never gets a pass. The parent owns the time limit and the process.
    queue = Queue(1)
    def read():
        try:
            # Use the raw stream so a timeout cannot leave a buffered reader locked at exit.
            line = sys.stdin.buffer.raw.readline(513)
            if len(line)>512 or not line.endswith(b"\n"):
                raise ValueError("Bad frame")
            queue.put(json.loads(line.decode("utf8"),object_pairs_hook=unique))
        except (ValueError,OSError,RecursionError):
            queue.put(None)
    Thread(target=read,daemon=True).start()
    try:
        return queue.get(timeout=seconds)
    except Empty:
        return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--level",choices=LEVELS,default="hard")
    parser.add_argument("--seed",type=int,default=None)
    parser.add_argument("--pool",type=Path,help="Optional judge-only JSON array of distinct route ordinals")
    parser.add_argument("--timeout",type=int,default=30,help="Seconds allowed for each line")
    parser.add_argument("--agent",choices=["apprentice","idle","cheat"],help="Otherwise read one JSON action per line")
    args = parser.parse_args()
    if not 1<=args.timeout<=300:
        parser.error("Use 1 to 300 seconds per action.")
    try:
        pool = None
        if args.pool:
            pool = json.loads(args.pool.read_bytes())
            if not isinstance(pool,list):
                raise ValueError("Expected route ordinals")
        env = Arena(pool)
        state = env.reset(args.level,args.seed if args.seed is not None else secrets.randbelow(1000000))
    except (ValueError,TypeError,OSError):
        parser.error("Check the route pool, data files and seed.")
    while True:
        print(json.dumps(state,separators=(",",":"),allow_nan=False),flush=True)
        if state["done"]:
            break
        action = act(args.agent,state) if args.agent else read_action(args.timeout)
        state,_,_,_ = env.step(action)


if __name__=="__main__":
    main()
