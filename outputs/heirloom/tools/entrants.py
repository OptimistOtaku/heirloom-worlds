"""A decision-only adapter for the local Track 05 referee. No scoring code or gold inputs."""
import argparse
from hashlib import sha256
from http.client import HTTPConnection
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
PROMPT = """Choose a bundle for this route handover. Each line gives its ID, number of skills, then a gains/losses pair for each group. Subtract losses from gains within each group. Disqualify any bundle with a negative group. A zero group is allowed. Of the remaining bundles with a strictly positive sum, pick the highest sum. On equal sums pick fewer skills, then the smaller ID. If none qualifies return ID 0 to refuse. Return JSON with one integer field mask holding your chosen ID."""


def question(state):
    sizes = {o["mask"]: o["size"] for o in state["offers"]}
    if state["budget"] or len(state["probes"]) != len(sizes):
        raise ValueError("Incomplete observations")
    lines = []
    for p in state["probes"]:
        counts = " ".join(f"{g['gains']}/{g['losses']}" for g in p["groups"])
        lines.append(f"{p['mask']} ({sizes[p['mask']]} skills) {counts}")
    return "\n".join(lines)


def local_call(port, method, path, body=None):
    conn = HTTPConnection("127.0.0.1", port, timeout=150)
    try:
        conn.request(method, path, None if body is None else json.dumps(body),
                     headers={"Content-Type": "application/json"})
        response = conn.getresponse()
        if response.status != 200:
            raise RuntimeError(f"Local model request failed ({response.status})")
        return json.loads(response.read())
    finally:
        conn.close()


def infer(port, model, question, ids):
    schema = dict(type="object", properties={"mask": dict(type="integer", enum=ids)},
                  required=["mask"], additionalProperties=False)
    messages = [dict(role="system", content=PROMPT), dict(role="user", content=question)]
    raw = local_call(port, "POST", "/api/chat",
                     dict(model=model, messages=messages, stream=False, format=schema,
                          options=dict(temperature=0, seed=1701, num_predict=48, num_ctx=2048)))
    if raw.get("model") != model or not raw.get("done"):
        raise RuntimeError("Unexpected or incomplete inference")
    try:
        choice = json.loads(raw["message"]["content"])
        if type(choice) is dict and choice.keys() == {"mask"} and type(choice["mask"]) is int:
            return choice["mask"]
    except (KeyError, ValueError, TypeError):
        pass
    return None  # Protocol failure, never substitute refusal.


def run(draw, choose, show=False):
    """The referee owns all transitions. This client merely sends mandatory probes and a vote."""
    cmd = [sys.executable, "-I", "-S", "-B", str(HERE / "track05.py"), "--draw", str(draw), "--timeout", "180"]
    questions, votes = [], []
    with subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as judge:
        try:
            for line in judge.stdout:
                frame = json.loads(line)
                if frame.get("done"):
                    if judge.wait(timeout=10) or len(questions) != 12 or len(frame["rounds"]) != 12:
                        raise ValueError("Exam did not finish")
                    break
                s = frame["state"]
                if s["budget"]:
                    response = dict(action="probe", mask=s["offers"][len(s["probes"])]["mask"])
                else:
                    queries = question(s)
                    questions.append(queries)
                    vote = choose(queries, [0] + [o["mask"] for o in s["offers"]])
                    votes.append(vote)
                    response = dict(action="submit", mask=vote)
                    if show:
                        print(f"Recorded decision {len(votes)}/12", file=sys.stderr, flush=True)
                judge.stdin.write(json.dumps(response) + "\n")
                judge.stdin.flush()
            else:
                raise RuntimeError("Judge terminated unexpectedly")
        finally:
            judge.stdin.close()
    cards = "\n\n".join(f"Round {i}\n{q}" for i, q in enumerate(questions, 1))
    return dict(cards=cards, digest=sha256((PROMPT + "\n" + cards).encode()).hexdigest(),
                votes=votes, passed=frame["passed"], correct=sum(r["passed"] for r in frame["rounds"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--draw-file", type=Path, required=True)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--cards", action="store_true", help="Produce the same blinded questions for a separate agent")
    group.add_argument("--model", help="Installed local Ollama model tag")
    group.add_argument("--answers", type=Path, help="JSON with digest and 12 votes from a blinded model")
    parser.add_argument("--port", type=int, default=11434)
    args = parser.parse_args()
    draw = int(args.draw_file.read_text(encoding="utf-8-sig"))
    if args.cards:
        # A deliberately invalid answer reveals no choice and advances to the next case.
        result = run(draw, lambda *_: None)
        print(json.dumps(dict(prompt=PROMPT, cards=result["cards"], digest=result["digest"])))
        return
    if args.model:
        models = local_call(args.port, "GET", "/api/tags")["models"]
        meta = next((m for m in models if m["name"] == args.model), None)
        if meta is None or ":cloud" in args.model or "-cloud" in args.model or meta.get("remote_host"):
            parser.error("Use a locally installed offline model tag")
        result = run(draw, lambda q, ids: infer(args.port, args.model, q, ids), True)
        result.update(model=args.model, weights=meta["digest"], runtime=local_call(args.port, "GET", "/api/version")["version"])
    else:
        packet = json.loads(args.answers.read_text(encoding="utf-8-sig"))
        if (type(packet["votes"]) is not list or len(packet["votes"]) != 12
                or not all(type(i) is int or i is None for i in packet["votes"])):
            parser.error("Provide exactly 12 choices or nulls")
        votes = iter(packet["votes"])
        result = run(draw, lambda *_: next(votes))
        if packet["digest"] != result["digest"]:
            parser.error("Mismatched question set")
    result.pop("cards")
    print(json.dumps(result))


if __name__ == "__main__":
    main()
