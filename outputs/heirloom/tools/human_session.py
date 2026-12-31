"""Private, two-stage human interview. No network, approval or live handoff."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import secrets
import sys

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP))
from heirloom import expert, expert_protocol as protocol
from heirloom.dispatch import check

ROOT = APP.parents[1] / 'work' / 'human-sessions'
PROXY_ROOT = ROOT.with_name('proxy-sessions')
ROLES = ('dispatcher', 'driver', 'other', 'undisclosed')
GOALS = ('travel', 'throughput', 'zone', 'other')
SIDES = dict(A='A', B='B', E='either', M='missing')


def write(path, obj):
    # Exclusive creation also prevents concurrent attempts from replacing a freeze.
    with path.open('x', encoding='utf-8') as out:
        out.write(protocol.canonical(obj))


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def folder(key, proxy=False):
    check(bool(re.fullmatch('[a-f0-9]{16}', key)), 'Invalid session key.')
    path = (PROXY_ROOT if proxy else ROOT) / key
    check(path.resolve() == path, 'Use a private local directory without links.')
    return path


def pair(case, flip):
    rows = protocol.facts(case, True)
    return rows[::-1] if flip else rows


def teaching(flips):
    check(all(type(f) is int and f in (0, 1) for f in flips))
    return [pair(c, f) for c, f in zip(protocol.teaching(), flips, strict=True)]


def start(proxy=False):
    key = secrets.token_hex(8)
    path = folder(key, proxy)
    path.mkdir(mode=0o700, parents=True)
    flips = [secrets.randbits(1) for _ in range(protocol.LIMIT)]
    write(path / 'panel.json', dict(flips=flips, panel=teaching(flips)))
    return key


def choices(text, n, stop_on_missing=False):
    letters = ''.join(text.upper().split())
    complete = len(letters) == n or (stop_on_missing and len(letters) < n and letters.endswith('M'))
    check(complete and all(c in SIDES for c in letters),
          f'Enter {n} choices using A, B, E or M.')
    return letters


def teach(key, consent, role, goal, votes, proxy=False):
    if proxy:
        check(consent is None and role is None, 'No human metadata for a proxy.')
        profile = dict(version='proxy/1')
    else:
        check(consent == 'yes', 'Explicit consent required.')
        check(role in ROLES, 'Use a listed role.')
        profile = dict(version='human/1', consent='private local research only',
                       selfReportedRole=role)
    check(goal in GOALS, 'Use a listed goal.')
    path = folder(key, proxy)
    if (path / 'freeze.json').exists():
        raise FileExistsError('Teaching already closed.')
    source = read(path / 'panel.json')
    check(teaching(source['flips']) == source['panel'], 'Teaching panel changed.')
    votes = choices(votes, protocol.LIMIT, stop_on_missing=True)
    run = expert.Test(brief=True)
    for i, side in enumerate(votes):
        run.flip = source['flips'][i]
        run.answer(SIDES[side])
        if run.stage != 'teach':
            break
    record = dict(**profile, goal=goal, teaching=protocol.digest(source),
                  votes=votes[:i+1], stage=run.stage, reason=run.reason,
                  time=datetime.now(timezone.utc).isoformat())
    if run.stage == 'exam':
        panel = [pair(expert.departure(r), r['options'][0] != r['base']) for r in run.frozen]
        record.update(program=run.program, frozen=run.frozen, salt=run.salt, seal=run.seal,
                      panel=panel)
    write(path / 'freeze.json', record)
    return record


def grade(key, commitment, votes, proxy=False):
    path = folder(key, proxy)
    if (path / 'result.json').exists():
        raise FileExistsError('Interview already completed.')
    record = read(path / 'freeze.json')
    check(record['version'] == ('proxy/1' if proxy else 'human/1'), 'Wrong respondent type.')
    check(record['stage'] == 'exam' and protocol.digest(record) == commitment,
          'No eligible exam or incorrect commitment.')
    check(protocol.digest(read(path / 'panel.json')) == record['teaching'],
          'Teaching record changed.')
    run = expert.Test(stage='exam', brief=True, program=record['program'],
                      frozen=tuple(record['frozen']), salt=record['salt'], seal=record['seal'])
    votes = choices(votes, 6)
    for i, side in enumerate(votes):
        check(pair(*run.current()) == record['panel'][i], 'Exam panel changed.')
        run.answer(SIDES[side])
    result = dict(version=record['version'], commitment=commitment,
                  time=datetime.now(timezone.utc).isoformat(),
                  votes=votes, score=run.score, stage=run.stage, reason=run.reason,
                  travelDeltas=[t['delta'] for t in run.trials])
    write(path / 'result.json', result)
    return result


def show(key, proxy=False):
    path = folder(key, proxy)
    check(not (path / 'result.json').exists(), 'Interview already completed.')
    if (path / 'freeze.json').exists():
        record = read(path / 'freeze.json')
        if record['stage'] == 'blocked':
            print('Teaching stopped.', record['reason'])
            return
        print('Retain this commitment privately before asking the exam questions.')
        print(protocol.digest(record))
    else:
        record = read(path / 'panel.json')
        if not proxy:
            print('Ask for consent, role and goal before collecting teaching choices.')
    print('Which stop next? A | B. E = either. M = essential fact missing.')
    print('Drive seconds, parcels, planned service seconds, shortest onward seconds,')
    print('stops within 90 seconds, same zone (1 yes, 0 no, ? unknown). Times are estimates.')
    for i, rows in enumerate(record['panel'], 1):
        print(i, ' | '.join(','.join('?' if r[k] is None else str(r[k])
                                     for k in protocol.BRIEF[:-1]) for r in rows))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--proxy', action='store_true', help='Separate AI simulation only')
    parser.add_argument('action', choices=('start', 'show', 'teach', 'exam'))
    parser.add_argument('key', nargs='?')
    args = parser.parse_args()
    print('AI proxy simulation' if args.proxy else 'Private human interview')
    key = args.key
    if args.action == 'start':
        if key:
            parser.error('Start takes no session key.')
        key = start(args.proxy)
        print('Private session', key)
    elif not key:
        parser.error('Enter the private session key.')
    if args.action == 'teach':
        consent = role = None
        if not args.proxy:
            consent = input('Consent to save role, goal, choices and results locally for private research? ')
            check(consent == 'yes', 'No responses saved.')
            role = input('Self-reported role (' + '/'.join(ROLES) + ')? ')
        goal = input('Goal chosen before teaching (' + '/'.join(GOALS) + ')? ')
        teach(key, consent, role, goal, input('Eight teaching choices, or stop at M? '), args.proxy)
    elif args.action == 'exam':
        witness = input('Original commitment? ').strip()
        result = grade(key, witness, input('Six blind choices? '), args.proxy)
        print(json.dumps({k: result[k] for k in ('stage', 'reason', 'score', 'travelDeltas')},
                         indent=2))
        return
    show(key, args.proxy)


if __name__ == '__main__':
    try:
        main()
    except (ValueError, KeyError, OSError, EOFError) as error:
        sys.exit(f'Interview stopped. {error}')
