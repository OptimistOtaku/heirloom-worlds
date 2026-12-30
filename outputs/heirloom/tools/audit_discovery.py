"""Rebuild Wave 13 recorded choices and autonomous depot runs with offline Equals.

Amazon Last Mile Routing Research Challenge, CC BY-NC 4.0. See DATA.md.
No fitting or selection. The examiner reads historical targets separately
from the policy, which receives only two anonymous observations.
"""
import argparse
from collections import Counter
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __name__ == '__main__':
    sys.path.insert(0, str(ROOT))

from heirloom import city, discovery_data, dispatch, dispatch_rank, induction, succession, synthesis
from heirloom.world import DATA, packet
from tools.audit_dispatch import judge
from tools.audit_search import offline_metric


# Freeze group membership separately from the runtime. A station swap can
# preserve both group sizes and disjointness while changing the experiment.
GROUPS = dict(teach=(1, 653, 661, 792, 881, 1130, 1176),
              screen=(1894, 1915, 2211),
              trial=(262, 927, 1366, 1383, 1415, 1835))


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def facts(row):
    """Independent projection. No codes, positions in the sequence, or model scores."""
    f = row['features']
    return dict(travel=round(f[0], 1), packages=int(f[15]), service=round(f[16], 1),
                onward=round(f[13], 1), neighbors=int(f[14]), distance=round(f[4]),
                same=int(f[7]) if f[8] else None, heading=round(f[6], 2),
                back=round(f[3], 1), zoneLeft=int(f[10]) or None,
                twoHop=round(round(f[0], 1) + round(f[13], 1), 1))


def interpret(program, pair):
    """Evaluate the closed arithmetic grammar separately from synthesis.vote."""
    def difference(cue):
        a, b = (row[cue] for row in pair)
        if a is None or b is None:
            return None
        return round(b * 100) - round(a * 100)

    def value(expr):
        op = expr['op']
        if op == 'prefer':
            delta = difference(expr['cue'])
            return None if delta is None else delta * expr['sign']
        if op == 'then':
            delta = value(expr['first'])
            return value(expr['fallback']) if delta == 0 else delta
        if op == 'if':
            delta = difference(expr['cue'])
            if delta is None:
                return None
            return value(expr['within' if abs(delta) <= round(expr['gap'] * 100) else 'above'])
        if op == 'sum':
            a, b = value(expr['a']), value(expr['b'])
            if a is None or b is None:
                return None
            return a * 1_000_000 + b * round(expr['weight'] * 1_000_000)
        raise ValueError('Unknown expression')

    result = value(program)
    return int(result > 0) if result else None


def choice(program, rows):
    require(len(rows) == 2, 'Expected two finalists')
    pair = [facts(r) for r in rows]
    observed = discovery_data.observations(rows)
    require(json.dumps(pair, sort_keys=True) == json.dumps(observed, sort_keys=True),
            'Unexpected policy observations')
    expected = interpret(program, pair)
    voted = synthesis.vote(program, observed)
    require(type(voted) is type(expected) and voted == expected,
            'Program vote disagrees with arithmetic')
    return int(expected == 1)


def references():
    """Express the Wave 12 controls in the independent examiner's grammar."""
    simple = dict(travel=('travel', -1), load=('packages', 1), service=('service', -1),
                  next=('onward', -1), cluster=('neighbors', 1), near=('distance', -1),
                  zone=('same', 1), heading=('heading', 1))
    rules = {k: dict(op='prefer', cue=cue, sign=sign) for k, (cue, sign) in simple.items()}
    for key, gap in (('load', 30), ('load', 60), ('service', 30), ('zone', 60)):
        tie = dict(op='then', first=rules[key], fallback=rules['travel'])
        rules[key + str(gap)] = dict(op='if', cue='travel', gap=gap,
                                     within=tie, above=rules['travel'])
    require(tuple(rules) == induction.hypotheses(), 'Unexpected reference catalogue')
    return rules


def reference_choices(rules, rows):
    pair = [facts(r) for r in rows]
    for key, rule in rules.items():
        expected = interpret(rule, pair)
        voted = induction.vote(key, rows)
        require(type(voted) is type(expected) and voted == expected,
                'Reference disagrees with arithmetic for ' + key)
        yield key, int(expected == 1)


def partitions():
    groups = dict(teach=succession.TEACH, screen=succession.EXAM, trial=succession.TRIAL)
    require(groups == GROUPS, 'Unexpected partition membership')
    routes = [r for group in groups.values() for r in group]
    require(sorted(routes) == sorted(item['route'] for item in dispatch_rank.catalog()),
            'Repeated or missing route')
    seen = set()
    for group in groups.values():
        stations = {dispatch_rank.manifest(r)['station'] for r in group}
        require(seen.isdisjoint(stations), 'Station shared across partitions')
        seen.update(stations)
    return groups


def check_freeze(program):
    """Refuse to examine a different program from the teaching-only checkpoint."""
    synthesis.validate(program)
    frozen = json.loads((DATA / 'discovery_skill.json').read_bytes())
    raw = json.dumps(program, sort_keys=True, separators=(',', ':'), allow_nan=False)
    identity = sha256(('discover/1\n' + raw).encode()).hexdigest()[:16]
    require(identity == frozen['id'] == '07acb1b7d312c61f' and program == frozen['program']
            and frozen['protocol'] == 'discover/1' and frozen['routes'] == list(GROUPS['teach'])
            and frozen['model'] == packet()['version'] and frozen['manifest'] == dispatch_rank.DIGEST
            and frozen['archive'] == city.catalog()['version'], 'Frozen skill or source changed')
    return frozen


def departures(world):
    """Align each exported decision to the archive and rerank from its true prefix."""
    route = world['route']
    codes = [row[0] for row in city.replay(route - 1)['rows']]
    require(city.catalog()['routes'][route - 1][0] == world['station']
            and codes[0] == world['depot'] and sorted(codes) == sorted(world['stops']),
            'Manifest and historical route disagree')
    exported = discovery_data.recorded((route,))
    for step, (case, actual) in zip(range(1, len(codes) - 1), exported, strict=True):
        prefix = tuple(codes[:step])
        rows = dispatch_rank.rank(world, prefix)[:2]
        require(case.route == route and tuple(case.prefix) == prefix and actual == codes[step]
                and list(case.rows) == rows, 'Recorded decision differs from source')
        yield prefix, rows, actual


def check_rollout(world, program, forecast, equals):
    """Plan from the depot on the policy's own prefixes, including the forced stop."""
    path, changes = [world['depot']], 0
    while len(path) < len(world['stops']):
        rows = dispatch_rank.rank(world, path)[:2]
        index = choice(program, rows) if program and len(rows) == 2 else 0
        changes += index
        path.append(rows[index]['code'])
    require(equals(' '.join(forecast['path']), ' '.join(path[1:])), 'Wrong simulated path')
    require(equals(str(forecast['changes']), str(changes)), 'Wrong switch count')
    return judge(world, forecast, equals)


def trial(route, program, equals):
    world = dispatch_rank.manifest(route)

    def run(rule):
        forecast = dispatch.project(world, dispatch.initial(world), rule)
        return forecast, check_rollout(world, rule, forecast, equals)

    base, before = run(None)
    learned, after = run(program)
    revoked, _ = run(None)
    require(base == revoked, 'Depot plan changed after revocation')
    return dict(route=route, before=before, after=after, delta=round(after - before, 1),
                switches=learned['changes'])


def score_route(world, program, equals, *, detailed=False):
    """Score every non-forced departure, optionally checking controls and rollback."""
    route = world['route']
    count = Counter(dict.fromkeys(('all', 'eligible', 'base', 'learned', 'changed',
                                   'gains', 'losses', 'bothMiss'), 0))
    rules = references() if detailed else {}
    controls = {key: dict(matches=0, differences=0) for key in rules}
    examples = {}
    for prefix, rows, actual in departures(world):
        switch = choice(program, rows)
        original, selected = rows[0]['code'], rows[switch]['code']
        before, after = equals(original, actual), equals(selected, actual)
        count['all'] += 1
        count['eligible'] += actual in (original, rows[1]['code'])
        count['base'] += before
        count['learned'] += after
        count['changed'] += switch
        if switch:
            kind = 'gains' if after else 'losses' if before else 'bothMiss'
            count[kind] += 1
            if detailed:
                examples.setdefault(kind, dict(route=route, step=len(prefix)))
        if not detailed:
            continue
        for key, index in reference_choices(rules, rows):
            controls[key]['matches'] += equals(rows[index]['code'], actual)
            controls[key]['differences'] += index != switch
        lane = dispatch.initial(world)
        lane.update(visited=list(prefix), rule=program)
        applied = dispatch.options(world, lane, None)[0][0]['code']
        require(equals(applied, selected), 'Live recipient chose another stop')
        lane['rule'] = None
        revoked = dispatch.options(world, lane, None)[0][0]['code']
        require(equals(revoked, original), 'Failed to restore a proposal')
        count['restored'] += equals(revoked, actual)
    return dict(route=route, **count), controls, examples


def compare(program, groups, equals):
    controls = {key: dict(matches=0, differences=0) for key in references()}
    examples, results = {}, {}
    for name, routes in groups.items():
        results[name] = []
        for route in routes:
            world = dispatch_rank.manifest(route)
            count, refs, first = score_route(world, program, equals, detailed=name == 'trial')
            results[name].append(count)
            for key, ref in refs.items():
                for field, value in ref.items():
                    controls[key][field] += value
            for kind, location in first.items():
                examples.setdefault(kind, location)
    totals = {key: sum(row[key] for row in results['trial'])
              for key in ('all', 'eligible', 'base', 'learned', 'changed', 'gains', 'losses', 'restored')}
    totals['fit'] = sum(row['eligible'] for row in results['teach'])
    totals['best12'] = max(ref['matches'] for ref in controls.values())
    return dict(evidence=totals, routes=results, controls=controls, firstSwitches=examples)


def check_breakdown(report, results):
    """Verify every displayed historical count and the recorded stop in each example."""
    routes = results['routes']
    examples = []
    for kind in ('gains', 'losses', 'bothMiss'):
        case = results['firstSwitches'][kind]
        # Step is the length of the prefix including the depot. The next
        # historical choice therefore has exactly this zero-based index.
        source = city.replay(case['route'] - 1)['rows']
        examples.append(dict(case, choice=source[case['step']][0]))
    evidence = dict(results['evidence'], routes=routes['trial'], controls=results['controls'],
                    bothMiss=sum(row['bothMiss'] for row in routes['trial']))
    for key, expected in (('screen', routes['screen']), ('evidence', evidence), ('examples', examples)):
        # Python dict equality alone treats zero, 0.0 and False as interchangeable.
        require(json.dumps(report.get(key), sort_keys=True) == json.dumps(expected, sort_keys=True),
                'Incorrect historical ' + key)


def audit(report, metric):
    program = report['program']
    frozen = check_freeze(program)
    groups = partitions()
    comparisons = 0

    def equals(left, right):
        nonlocal comparisons
        comparisons += 1
        match = metric(left, right)
        require(match == (left == right), 'Equals disagrees with exact comparison')
        return int(match)

    results = compare(program, groups, equals)
    require(report.get('id') == frozen['id'], 'Reported skill identifier differs from frozen fit')
    check_breakdown(report, results)
    size = sum(row['all'] for row in results['routes']['teach'])
    require(results['evidence']['fit'] == frozen['pairs'] and size - frozen['pairs'] == frozen['skipped'],
            'Teaching support differs from frozen fit')
    trials = [trial(route, program, equals) for route in groups['trial']]
    for row, claim in zip(trials, report['trials'], strict=True):
        require(all(type(claim.get(k)) in ((int,) if k in ('route', 'switches') else (float, int))
                    and claim[k] == v for k, v in row.items()),
                'Simulated shift differs from reported result')
    return dict(comparisons=comparisons, **results, trials=trials)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sdk', type=Path, required=True)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    metric = offline_metric(args.sdk)
    source = (DATA / 'discovery.json').read_bytes()
    result = audit(json.loads(source), metric)
    receipt = dict(evaluator='fi.alk.evals.Equals', sdk=version('agent-learning-kit'),
                   source=dict(report=sha256(source).hexdigest(), manifest=dispatch_rank.DIGEST,
                               planner=packet()['version'], archive=city.catalog()['version']),
                   historical='Recorded prefixes with at least two stops left, including misses '
                              'outside the finalists. Trial proposals checked after revocation.',
                   simulation='Base, program and revoked depot starts. Path, switches, coverage, '
                              'estimated travel seconds and planned service, no depot return.',
                   **result)
    raw = (json.dumps(receipt, indent=2, allow_nan=False) + '\n').encode('ascii')
    target = DATA / 'discovery_receipt.json'
    if args.check:
        if target.read_bytes() != raw:
            raise SystemExit('Discovery receipt differs')
    else:
        with target.open('xb') as output:
            output.write(raw)
    print(result['comparisons'], 'offline comparisons', sha256(raw).hexdigest())


if __name__ == '__main__':
    main()
