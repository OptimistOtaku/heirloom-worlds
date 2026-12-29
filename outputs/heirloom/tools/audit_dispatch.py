"""Test complete AI shifts against manifest constraints, without a historical target."""
import argparse
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __name__ == '__main__':
    sys.path.insert(0, str(ROOT))

from heirloom import dispatch
from heirloom.dispatch_rank import catalog, manifest, travel, DIGEST
from heirloom.world import load, packet
from tools.audit_search import offline_metric


def judge(world, forecast, equals):
    """Recompute the cost as integer tenths, independent of the live clock."""
    path = forecast['path']
    deliveries = sorted(set(world['stops']) - {world['depot']})
    expected = ' '.join(deliveries)
    if not equals(' '.join(sorted(path)), expected):
        raise ValueError('Missing, repeated or unexpected destination')
    clock = sum(round(10*travel(world, a, b)) for a,b in zip([world['depot']]+path, path))
    if not equals(str(round(10*forecast['travel'])), str(clock)):
        raise ValueError('Travel estimate disagrees with the directed matrix')
    service = round(10*sum(world['stops'][c]['service'] for c in deliveries))
    if not equals(str(round(10*forecast['service'])), str(service)):
        raise ValueError('Workload differs')
    return clock / 10


def run(equals):
    rows = []
    for item in catalog():
        w = manifest(item['route'])
        lane = dispatch.initial(w)
        row = dict(route=item['route'], stops=item['count']-1)
        for profile in ('base','shorter','dream'):
            lane['skills'] = profile == 'dream'
            forecast = dispatch.project(w,lane,'travel' if profile=='shorter' else None)
            row[profile] = judge(w,forecast,equals)
            if profile=='shorter':
                row['switches'] = forecast['changes']
        rows.append(row)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sdk',type=Path,required=True)
    parser.add_argument('--check',action='store_true')
    args = parser.parse_args()
    matches = offline_metric(args.sdk)
    rows = run(matches)
    result = dict(scope='simulated depot starts, estimated travel seconds, no depot return',
                  evaluator='fi.alk.evals.Equals',sdk=version('agent-learning-kit'),
                  checks=['destinations','travel estimate','planned service'],
                  profiles=['base','shorter','dream'],comparisons=9*len(rows),
                  manifest=DIGEST,base_version=packet()['version'],
                  dream_version=load('dream_skill.json')['version'],routes=rows)
    raw = (json.dumps(result,indent=2)+'\n').encode('ascii')
    target = ROOT/'data'/'dispatch_receipt.json'
    if args.check:
        if target.read_bytes()!=raw:
            raise SystemExit('Dispatch receipt differs')
    else:
        with target.open('xb') as output:
            output.write(raw)
    print(result['comparisons'],'offline comparisons',sha256(raw).hexdigest())
    for k in ['shorter','dream']:
        delta = [round(r[k]-r['base'],1) for r in rows]
        print(k, 'less',sum(t<0 for t in delta),'equal',delta.count(0),'more',sum(t>0 for t in delta),
              'total change',round(sum(delta),1),'seconds')


if __name__ == '__main__':
    main()
