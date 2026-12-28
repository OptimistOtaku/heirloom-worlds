"""Check a downloaded lesson in a clean checkout. This tool cannot install a policy."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from heirloom.lessons import study


def replay(path):
    with path.open("rb") as stream:
        data = stream.read(8193)
    if len(data)>8192:
        raise ValueError("Packet too large")
    packet = json.loads(data)
    s = study()
    trial = s.revoke(s.inherit(packet))
    return {k:v for k,v in trial.items() if k not in ("packet","examples")} | {"version":packet["version"]}


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("packet",type=Path)
    try:
        print(json.dumps(replay(parser.parse_args().packet),indent=2))
    except (OSError,KeyError,TypeError,ValueError,RecursionError,AttributeError) as exc:
        parser.error(f"Cannot validate lesson file ({type(exc).__name__}).")
