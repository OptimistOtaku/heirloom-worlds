"""Replay the frozen Wave 13 program on recorded prefixes and fresh depot starts.

Amazon Last Mile Routing Research Challenge, CC BY-NC 4.0. See DATA.md.
"""
import argparse
import json
from pathlib import Path
import sys

if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from heirloom import city, dispatch, dispatch_rank, induction, succession, synthesis
from heirloom.discovery_data import identity, observations, recorded
from heirloom.world import DATA, packet


OUTCOMES = ('gains', 'losses', 'bothMiss')
COUNTS = ('all', 'eligible', 'base', 'learned', 'changed', *OUTCOMES)


def frozen_skill():
    skill = json.loads((DATA / 'discovery_skill.json').read_bytes())
    if not (skill['protocol'] == 'discover/1'
            and identity(skill['program']) == skill['id'] == '07acb1b7d312c61f'
            and skill['routes'] == list(succession.TEACH)
            and skill['manifest'] == dispatch_rank.DIGEST
            and skill['archive'] == city.catalog()['version']
            and skill['model'] == packet()['version']):
        raise ValueError('Frozen discovery skill or inputs changed')
    return skill


def score(route, program, *, controls=None, examples=None):
    """Count every departure with two finalists, including off-list targets."""
    world = dispatch_rank.manifest(route)
    counts = dict(route=route, **dict.fromkeys(COUNTS, 0))
    if controls is not None:
        counts['restored'] = 0
    for case, actual in recorded((route,)):
        rows = case.rows
        first, second = (r['code'] for r in rows)
        switch = synthesis.vote(program, observations(rows)) == 1
        selected = second if switch else first
        counts['all'] += 1
        counts['eligible'] += actual in (first, second)
        counts['base'] += first == actual
        counts['learned'] += selected == actual
        if switch:
            counts['changed'] += 1
            kind = 'gains' if second == actual else 'losses' if first == actual else 'bothMiss'
            counts[kind] += 1
            if examples is not None:
                examples.setdefault(kind, dict(route=route, step=len(case.prefix), choice=actual))
        if controls is None:
            continue
        for key, result in controls.items():
            other = induction.vote(key, rows) == 1
            result['matches'] += (second if other else first) == actual
            result['differences'] += other != switch

        # Check the recipient's actual decision and exact recovery, even on a miss.
        lane = dispatch.initial(world)
        lane.update(visited=list(case.prefix), rule=program)
        proposal = dispatch.options(world, lane, None)[0][0]['code']
        lane['rule'] = None
        revoked = dispatch.options(world, lane, None)[0][0]['code']
        if (proposal, revoked) != (selected, first):
            raise ValueError(f'Recipient mismatch at {route} step {len(case.prefix)}')
        counts['restored'] += revoked == actual
    if counts['all'] != len(world['stops']) - 2:
        raise ValueError(f'Incomplete historical replay for route {route}')
    return counts


def build():
    from heirloom.discovery import trials

    skill = frozen_skill()
    program = skill['program']
    screen = [score(r, program) for r in succession.EXAM]
    controls = {key: dict(matches=0, differences=0) for key in induction.hypotheses()}
    first = {}
    routes = [score(r, program, controls=controls, examples=first) for r in succession.TRIAL]
    evidence = {k: sum(row[k] for row in routes) for k in (*COUNTS, 'restored')}
    evidence.update(fit=skill['pairs'], best12=max(c['matches'] for c in controls.values()),
                    controls=controls, routes=routes)
    return dict(program=program, id=skill['id'], screen=screen, evidence=evidence,
                trials=trials(program), examples=[first[k] for k in OUTCOMES])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    report = build()
    raw = (json.dumps(report, indent=2, allow_nan=False) + '\n').encode('ascii')
    target = DATA / 'discovery.json'
    if args.check:
        if target.read_bytes() != raw:
            raise SystemExit('Discovery report differs')
    else:
        with target.open('xb') as output:
            output.write(raw)
    print(report['id'], {k: v for k, v in report['evidence'].items() if isinstance(v, int)})


if __name__ == '__main__':
    main()
