"""A compatible clean planner. The package is data only and has no executable fields."""
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from finish import choose


def act(skill, case):
    # The optional model sees only the current observation and proposes a first stop.
    # Without a grant, preserve the learned ranking. Never execute an out-of-scope grant.
    if 'candidates' not in case:
        return choose(skill,case)
    from skill import Planner
    if not hasattr(act,'ranker'):
        weights = Path(__file__).resolve().parents[1]/'data'/'skill.json'
        act.ranker = Planner(json.loads(weights.read_bytes()))
    candidates=case['candidates']
    def ranked():
        return max(candidates,key=lambda entry:act.ranker.score(entry[1]))[0]
    original=ranked()
    plan=choose(skill,case['task'])
    restored=ranked()
    return dict(before=original,plan=plan,revoked=restored)


if __name__ == '__main__':
    packet,cases=json.load(sys.stdin)
    print(json.dumps([act(packet,case) for case in cases]))
