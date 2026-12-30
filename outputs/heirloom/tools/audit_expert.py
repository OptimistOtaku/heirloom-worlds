"""Audit the two proxy commitments with local ALK. Export only aggregate results."""
from argparse import ArgumentParser
from contextlib import nullcontext
from importlib.metadata import version
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from heirloom import expert, expert_protocol as p, expert_judge, synthesis
from heirloom.dispatch import check
from tools.audit_search import offline_metric
from tools.contrast_expert import contrasts

FIRST = 'e8f048a5da3faddf602dd9697902bb4fe06511523ab5452b26b5e49a24c4d58a'
SECOND = 'd29cace29b6bccb582736df1edc3793ddf49fc403a4d16fd7aa32084f7d5eb7a'


def audit(folder, metric, *, span=nullcontext):
    def read(name):
        return json.loads((folder/(name+'.json')).read_bytes())
    with span('before.exam'):
        with span('verify.first_seal'):
            packet = read('proxy-freeze')
            packet['frozen'] = tuple(packet['frozen'])
            test = expert.Test(stage='exam', brief=True, **packet)
            check(test.commitment() == test.seal == FIRST)
            first = read('proxy-score')
            answers = tuple(first['answers'])
            score = expert_judge.grade(test.frozen, answers)
            check(score == first['score'] and score['answered'] == 6)
        with span('successor.fresh_process'):
            expected = {(r['route'],r['step']): r for r in expert.recipient(test.program)}
            for row in test.frozen:
                source = expected.pop((row['route'],row['step']))
                check(row == dict(source, options=row['options']) and set(row['options']) == set(source['options']))
            check(not expected)
        with span('alk.equals.exam'):
            for field, name in (('base','base'),('prediction','learned')):
                check(sum(metric(r[field],a) for r,a in zip(test.frozen,answers,strict=True)) == score[name])
    with span('after.travel_veto'):
        with span('simulate.shifts'):
            for row, answer in zip(test.frozen,answers,strict=True):
                test.answer('AB'[row['options'].index(answer)])
        with span('verify.refusal'):
            check(test.stage == 'blocked' and test.reason == 'travel')
        with span('verify.revocation'):
            check(all(row['withdrawn'] is None and row['restored'] == row['base']
                      for row in test.frozen))

    with span('diagnostic.assisted_rule'):
        with span('verify.second_seal'):
            second = read('contrast')
            rows = second['rows']
            check(second['seal'] == SECOND == p.digest(['proxy-contrast/1',second['salt'],rows]))
        with span('rebuild.disagreements'):
            pool = {r['route']:r for r in contrasts(test.program)}
            votes = read('contrast-votes')
            for row, answer in zip(rows,votes,strict=True):
                other = pool.pop(row['route'])
                if other['options'] != row['options']:
                    other['options'].reverse()
                    other['facts'].reverse()
                check(row == other and answer in row['options'])
            check(not pool)
        with span('alk.equals.contrast'):
            contrast = {k:sum(metric(r[k],a) for r,a in zip(rows,votes,strict=True))
                        for k in ('base','shortcut','assisted')}
    deferred = sum(synthesis.vote(test.program,p.facts(expert.departure(r))) is None
                   for r in test.frozen)
    return dict(source='AI proxy',sdk=version('agent-learning-kit'), metric='fi.alk.evals.Equals',
                comparisons=len(answers)*2+len(votes)*3, seals=[FIRST,SECOND],
                lesson=synthesis.describe(test.program), exam=score, deferred=deferred,
                forecasts=test.trials, veto=test.reason, contrast=contrast)


if __name__ == '__main__':
    ap=ArgumentParser(description=__doc__)
    ap.add_argument('--sdk', required=True, type=Path)
    ap.add_argument('--private', required=True, type=Path)
    ap.add_argument('--check', action='store_true')
    args=ap.parse_args()
    report=audit(args.private,offline_metric(args.sdk))
    data='export default '+json.dumps(report,indent=2,allow_nan=False)+'\n'
    path=ROOT/'web'/'expert-study.js'
    if args.check:
        check(path.read_text(encoding='utf8')==data,'Different proxy results')
    else:
        with path.open('x',encoding='utf8',newline='\n') as f:
            f.write(data)
    print(report['sdk'],report['comparisons'],report['veto'],report['contrast'])
