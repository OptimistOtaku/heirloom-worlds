"""External interactive client. Every action comes from the participant or local model."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from tools.entrants import local_call

RULES = """Act as the agent reviewing a dispatch handover. You may probe or submit.
Probe each offered mask exactly once. An early submit, duplicate probe or invalid action fails.
When budget reaches zero, choose one mask to submit. For each group calculate gains minus losses.
Never choose a bundle that loses in any group. Zero in one group is allowed.
Maximize the sum among eligible bundles. Ties prefer fewer skills (size), then the lower mask.
If no eligible bundle improves on zero, submit mask 0. Respond with one JSON action."""


def predict(args, obs):
    schema = dict(type="object", properties={
        "action": {"type": "string", "enum": ["probe", "submit"]},
        "mask": {"type": "integer", "enum": list(range(8))}},
        required=["action", "mask"], additionalProperties=False)
    reply = local_call(args.port, "POST", "/api/chat",
        dict(model=args.model, messages=[dict(role="system", content=RULES),
             dict(role="user", content=json.dumps(obs, separators=(",", ":")))],
             stream=False, format=schema, options=dict(temperature=0, seed=1701, num_predict=48, num_ctx=2048)))
    if reply.get("model") != args.model or not reply.get("done"):
        raise RuntimeError("Model did not finish")
    try:
        return json.loads(reply["message"]["content"])
    except (ValueError, KeyError, TypeError):
        return {}


def run(draw, respond):
    command = [sys.executable, "-I", "-S", "-B", str(HERE / "track05.py"), "--draw", str(draw), "--timeout", "240"]
    rounds = []
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as judge:
        try:
            for line in judge.stdout:
                frame = json.loads(line)
                if frame.get("done"):
                    if judge.wait(timeout=10) or len(frame["rounds"]) != 12:
                        raise ValueError("Incomplete run")
                    return dict(actions=rounds, correct=sum(r["passed"] for r in frame["rounds"]), passed=frame["passed"])
                if frame["round"] > len(rounds):
                    rounds.append([])
                action = respond(frame)
                rounds[-1].append(action)
                judge.stdin.write(json.dumps(action) + "\n")
                judge.stdin.flush()
        finally:
            judge.stdin.close()
    raise ValueError("Judge did not report a verdict")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--draw-file", required=True, type=Path)
    parser.add_argument("--out", type=Path, required=True, help="New private file for the action record")
    parser.add_argument("--model", help="Installed local Ollama tag. Omit to type JSON actions.")
    parser.add_argument("--port", type=int, default=11434)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("Choose a new evidence path")
    meta = {}
    if args.model:
        tags = local_call(args.port, "GET", "/api/tags")["models"]
        tag = next((t for t in tags if t["name"] == args.model), None)
        if not tag or "cloud" in args.model or tag.get("remote_host"):
            parser.error("Use a locally installed offline model tag")
        meta = dict(model=args.model, weights=tag["digest"], runtime=local_call(args.port, "GET", "/api/version")["version"])
    else:
        print(RULES, flush=True)

    def respond(frame):
        if args.model:
            return predict(args, frame["state"])
        print(json.dumps(frame, separators=(",", ":")), flush=True)
        return json.loads(input())

    result = run(int(args.draw_file.read_text(encoding="utf-8-sig")), respond)
    with args.out.open("x", encoding="utf-8") as handle:
        json.dump(dict(**meta, **result), handle, indent=2)
    print(json.dumps(dict(correct=result["correct"], passed=result["passed"], moves=sum(map(len, result["actions"])))))


if __name__ == "__main__":
    main()
