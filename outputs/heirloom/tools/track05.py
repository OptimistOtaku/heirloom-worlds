"""Track 05 strict examiner. External mode uses JSON lines on stdin/stdout."""
import argparse
import json
from pathlib import Path
import secrets
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from heirloom.trials import exercise, sample
from heirloom.strategies import POLICIES, move
from tools.play_arena import read_action


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--draw", type=int, help="Private examiner draw (omit to randomize)")
    parser.add_argument("--timeout", type=int, default=30, help="Seconds per action")
    parser.add_argument("--agent", choices=POLICIES, help="Use this scripted control instead of a pipe")
    args = parser.parse_args()
    if not 1 <= args.timeout <= 300:
        parser.error("Use 1 to 300 seconds per action")
    draw = args.draw if args.draw is not None else secrets.randbits(128)
    try:
        cases = sample(draw)
    except ValueError as exc:
        parser.error(str(exc))

    def respond(frame):
        if args.agent:
            return move(args.agent, frame["state"])
        print(json.dumps(frame, separators=(",", ":")), flush=True)
        return read_action(args.timeout)

    result = exercise(cases, respond)
    # Never echo an arbitrary input frame. All returned fields are examiner-owned.
    result["rounds"] = [r["result"] for r in result["rounds"]]
    print(json.dumps(result, separators=(",", ":")), flush=True)


if __name__ == "__main__":
    main()
