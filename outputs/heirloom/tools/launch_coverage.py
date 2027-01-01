"""Measure referral workload and structural shortlist limits with no threshold selection."""
import argparse
from collections import Counter
import csv
from hashlib import sha256
import json
from pathlib import Path

LIMITS=(.09,.20,.30,.40)


def workload(rows):
    totals={k:Counter() for k in ('all','later','earlier_or_same')}
    for later, ceiling, same, correct, risk, forced in rows:
        if not (0<=risk<=1) or (forced and not (ceiling and correct)):
            raise ValueError('Invalid observation')
        for key in ('all','later' if later else 'earlier_or_same'):
            d=totals[key]
            d['n']+=1
            d['top2']+=int(ceiling)
            d['correct']+=int(correct)
            for v in LIMITS:
                k=f'{v:.2f}'
                accept=same and risk<=v
                d[k+'_accepted']+=int(accept)
                d[k+'_correct']+=int(accept and correct)
                d[k+'_forced']+=int(accept and forced)
    return totals


def observations(path):
    import numpy as np
    import lightgbm as lgb
    from fit_search import native,decide
    from search_routes import route_batch
    from dream_inputs import DATA, ROOT
    search=json.loads((DATA/'search_skill.json').read_bytes())
    receipt=json.loads((DATA/'launch_receipt.json').read_bytes())
    if sha256(path.read_bytes()).hexdigest()!=receipt['sha256']:
        raise ValueError('Require original graded predictions')
    ranker=lgb.Booster(model_str=json.loads((DATA/'skill.json').read_bytes())['model_text'])
    models=native(search)
    with path.open(encoding='ascii') as f:
        rows=csv.DictReader(f,delimiter='\t')
        for part in range(24):
            b=route_batch('eval',part)
            obs={k:b[k] for k in ['meta','state','chosen','opts','stops','travel']}
            d=decide(models,search,obs)
            with np.load(ROOT/'eval/choices'/f'part-{part:03d}.npz',allow_pickle=False) as raw:
                x,mask=raw['x'],raw['mask']
            scores=ranker.predict(x.reshape(-1,x.shape[2]),raw_score=True,
                                  num_threads=3).reshape(mask.shape)
            scores[~mask]=-np.inf
            order=np.argsort(-scores,axis=1,kind='stable')[:,:2]
            order[mask.sum(1)==1,1]=order[mask.sum(1)==1,0]
            pair=b['opts'][np.arange(len(x))[:,None],order]
            i=0
            for meta in b['meta']:
                codes=meta['codes']
                for j in range(len(codes)-1):
                    r=next(rows)
                    same=r['pair']==r['search']==codes[b['chosen'][i]]
                    risk=float(d['risk'][i])
                    if (int(r['auto'])!=int(same and risk<=.09) or
                        r['search']!=codes[d['proposal'][i]] or r['date']!=meta['date']):
                        raise ValueError('Decision identity')
                    yield (r['date']>receipt['cutoff'],b['truth'][i] in pair[i],same,
                           r['combined']==codes[b['truth'][i]],risk,j==len(codes)-2)
                    i+=1
            if i!=len(x):
                raise ValueError('Rows')
    # The digest and exact denominator are also verified by audit_launch.py.


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('input',type=Path)
    args=cli.parse_args()
    report=workload(observations(args.input))
    if report['all']['n']!=430179 or report['all']['correct']!=346453:
        raise ValueError('Control mismatch')
    print(json.dumps(report,indent=2))
