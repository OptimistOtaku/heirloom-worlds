"""Frozen policy for Wave 17. Generate decisions without reading evaluation outcomes."""
import argparse
import json
from pathlib import Path

import numpy as np
import lightgbm as lgb
from dream_inputs import DATA, PAIR_FEATURES, ROOT
from fit_search import native, decide
from search_routes import route_batch
from pair_predict import compare


def apply_gate(pair, dream, outside, risk):
    # An outside override must have passed the existing independent expansion policy.
    prediction = np.where(dream != outside, outside, pair)
    auto = (risk <= .09) & (pair == dream) & (dream == outside)
    return prediction, auto


def main(model_dir, output):
    spec = json.loads((model_dir/'manifest.json').read_bytes())
    saved = json.loads((DATA/'pair_results.json').read_bytes())
    if spec['features'] != PAIR_FEATURES or spec['files'] != saved['digests']:
        raise ValueError('Model identity mismatch')
    base = json.loads((DATA/'skill.json').read_bytes())
    model = lgb.Booster(model_str=base['model_text'])
    search = json.loads((DATA/'search_skill.json').read_bytes())
    models = native(search)
    parts = json.loads((ROOT/'eval/choices/index.json').read_bytes())['parts']
    with output.open('x',encoding='ascii') as dest:
        dest.write('pair\tsearch\tcombined\tauto\tdate\n')
        for part in range(parts):
            b = route_batch('eval',part)
            # No answer, error or omission flags can enter the live search.
            obs = {k:b[k] for k in ['meta','state','chosen','opts','stops','travel']}
            d = decide(models,search,obs)
            with np.load(ROOT/'eval/choices'/f'part-{part:03d}.npz',allow_pickle=False) as raw:
                x,mask = raw['x'],raw['mask']
            score = model.predict(x.reshape(-1,x.shape[-1]), raw_score=True,
                                  num_threads=3).reshape(mask.shape)
            score[~mask]=-np.inf
            order = np.argsort(-score,axis=1,kind='stable')[:,:2]
            order[mask.sum(1)==1,1]=order[mask.sum(1)==1,0]
            r = np.arange(len(x))
            features = b['state'][:,:len(PAIR_FEATURES)]
            np.testing.assert_array_equal(features[:,23:71], x[r[:,None],order].reshape(len(x),48))
            actions = compare(model_dir,features)
            pick = np.array([int(a['recommendation']=='second') for a in actions])
            pair = b['opts'][r,order[r,pick]]
            combined,auto = apply_gate(pair,b['chosen'],d['proposal'],d['risk'])
            pointer = 0
            for meta in b['meta']:
                codes = meta['codes']
                for _ in range(len(meta['stops'])-1):
                    i=pointer
                    dest.write(f"{codes[pair[i]]}\t{codes[d['proposal'][i]]}\t{codes[combined[i]]}\t{int(auto[i])}\t{meta['date']}\n")
                    pointer+=1
            if pointer!=len(pair):
                raise ValueError('Length mismatch')
            print(part+1,'of',parts,flush=True)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('model_dir',type=Path)
    cli.add_argument('output',type=Path)
    args=cli.parse_args()
    main(args.model_dir,args.output)
