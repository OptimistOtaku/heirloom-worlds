"""Rebuild each first disagreement for the read-only proxy study from actual planner states."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from heirloom import discovery, dispatch_rank, succession, synthesis
from heirloom.expert_protocol import canonical, facts
from heirloom.dispatch import check

# Public study program, never available as an approval source or live respondent.
RULE = dict(op='then', first=dict(op='prefer',cue='same',sign=-1),
            fallback=dict(op='prefer',cue='twoHop',sign=1))


def fork(route):
    world = dispatch_rank.manifest(route)
    path = [world['depot']]
    while len(path)+1 < len(world['stops']):
        rows = tuple(dispatch_rank.rank(world,path)[:2])
        case = succession.Departure(route,tuple(path),rows)
        if synthesis.vote(RULE, facts(case)) == 1:
            return discovery.present(case)
        path.append(rows[0]['code'])
    raise ValueError('No switch')


def report():
    data = json.loads((ROOT/'web/expert-study.js').read_text().removeprefix('export default '))
    check(data['lesson'] == synthesis.describe(RULE))
    check(data['forecasts'] == discovery.trials(RULE))
    return 'export default '+canonical([fork(r) for r in succession.TRIAL])+'\n'


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check',action='store_true')
    target=ROOT/'web/expert-forks.js'
    content=report()
    if p.parse_args().check:
        check(target.read_text()==content)
    else:
        with target.open('x',encoding='ascii',newline='\n') as f:
            f.write(content)
