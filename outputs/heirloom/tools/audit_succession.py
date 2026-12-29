"""Audit every transferable preference and control through Future AGI offline."""
import argparse
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __name__ == '__main__':
    sys.path.insert(0, str(ROOT))

from heirloom import dispatch, induction, succession
from heirloom.dispatch_rank import manifest, rank
from tools.audit_dispatch import judge
from tools.audit_search import offline_metric


def verify(world, key, forecast, equals):
    """Rebuild each step directly from decision-time inputs outside dispatch."""
    path = [world['depot']]
    changes = 0
    while len(path) < len(world['stops']):
        rows = rank(world, path)
        index = int(key is not None and induction.vote(key, rows[:2]) == 1)
        changes += index
        path.append(rows[index]['code'])
    if not equals(' '.join(forecast['path']), ' '.join(path[1:])):
        raise ValueError('Dispatch disagrees with independent reranking')
    if not equals(str(forecast['changes']), str(changes)):
        raise ValueError('Unexpected number of changed choices')
    return judge(world, forecast, equals)


def run(equals):
    controls = {}
    for route in succession.TRIAL:
        w = manifest(route)
        base = dispatch.project(w, dispatch.initial(w), None)
        controls[route] = verify(w, None, base, equals)
    results = {}
    for key in induction.hypotheses():
        rows = []
        for route in succession.TRIAL:
            w = manifest(route)
            trial = dispatch.project(w, dispatch.initial(w), 'trial/' + key)
            after = verify(w, key, trial, equals)
            rows.append(dict(route=route, before=controls[route], after=after,
                             switches=trial['changes'], delta=round(after-controls[route], 1)))
        results[key] = rows
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sdk', type=Path, required=True)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    matches = offline_metric(args.sdk)
    count = 0

    def checked(left, right):
        nonlocal count
        count += 1
        return matches(left, right)

    results = run(checked)
    report = dict(source=succession.lineage(), evaluator='fi.alk.evals.Equals',
                  sdk=version('agent-learning-kit'), comparisons=count,
                  checks=['decision path', 'switch count', 'coverage', 'travel', 'service'],
                  scope='simulated travel seconds, depot start, no return, no human labels',
                  results=results)
    raw = (json.dumps(report, indent=2)+'\n').encode('ascii')
    target = ROOT/'data'/'succession_receipt.json'
    if args.check:
        if target.read_bytes() != raw:
            raise SystemExit('Succession receipt differs')
    else:
        with target.open('xb') as output:
            output.write(raw)
    print(count, 'offline comparisons', sha256(raw).hexdigest())
    for key, rows in results.items():
        print(key, [r['delta'] for r in rows], 'switches', sum(r['switches'] for r in rows))


if __name__ == '__main__':
    main()
