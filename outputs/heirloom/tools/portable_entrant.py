"""Run a frozen Wave 8 readout in a separate process on Track 05 public frames."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))


def worker(policy):
    from heirloom.action_policy import action
    from tools.adapter_artifacts import load_adapters

    weights = load_adapters()[0][policy]
    for line in sys.stdin:
        print(json.dumps(action(weights, json.loads(line))), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("policy", choices=("llama_after", "qwen_after", "linear"))
    parser.add_argument("--draw-file", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("Choose a new private evidence path")

    from tools.live_entrant import run

    draw = int(args.draw_file.read_text(encoding="utf-8-sig"))
    command = [sys.executable, "-I", "-S", "-B", str(Path(__file__).resolve()), "--worker", args.policy]
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as actor:
        def respond(frame):
            actor.stdin.write(json.dumps(frame["state"]) + "\n")
            actor.stdin.flush()
            return json.loads(actor.stdout.readline())

        try:
            result = run(draw, respond)
        finally:
            actor.stdin.close()
        if actor.wait(timeout=10):
            raise RuntimeError("Policy process failed")
    with args.out.open("x", encoding="utf-8") as handle:
        json.dump(dict(policy=args.policy, **result), handle, indent=2)
    print(args.policy, result["correct"], sum(map(len, result["actions"])))


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--worker":
        worker(sys.argv[2])
    else:
        main()
