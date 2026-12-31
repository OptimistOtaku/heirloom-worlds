"""Compare two new portable second-choice models on the frozen Amazon panel.

Fit uses only the training split. The evaluation is a previously inspected regression set.
Outputs go to the caller's private directory. Do not deploy automatically.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
import lightgbm as lgb
import xgboost as xgb
import catboost as cb

from dream_inputs import PAIR_FEATURES, ROOT, DATA
from heirloom.skill import version


def check(condition, note):
    if not condition:
        raise ValueError(note)


def panel(split):
    """Recover candidate indices independently and check alignment before using labels."""
    packet = json.loads((DATA / 'skill.json').read_bytes())
    dream = json.loads((DATA / 'dream_skill.json').read_bytes())
    check(version(packet) == dream['base_version'] and version(dream) == dream['version'], 'Model mismatch')
    ranker = lgb.Booster(model_str=packet['model_text'])
    folder = ROOT / split / 'choices'
    blocks = []
    for i in range(json.loads((folder/'index.json').read_bytes())['parts']):
        with np.load(folder/f'part-{i:03d}.npz', allow_pickle=False) as raw, np.load(
                ROOT/'search'/split/f'{i:02d}.npz', allow_pickle=False) as saved:
            x, opts, mask = raw['x'], raw['candidates'], raw['mask']
            check(str(saved['revision']) == dream['version'], 'Cache revision')
            features = saved['state'][:, :len(PAIR_FEATURES)].copy()
            scores = ranker.predict(x.reshape(-1,x.shape[2]), raw_score=True,
                                    num_threads=4).reshape(mask.shape)
            scores[~mask] = -np.inf
            order = np.argsort(-scores, axis=1, kind='stable')[:, :2]
            order[mask.sum(1) == 1, 1] = order[mask.sum(1) == 1, 0]
            r = np.arange(len(x))[:, None]
            pair = opts[r,order]
            np.testing.assert_allclose(features[:,:2], scores[r,order], rtol=1e-6)
            np.testing.assert_array_equal(features[:,23:71], x[r,order].reshape(len(x),48))
            # Compare only after constructing the input. No target or cached override in features.
            target = raw['target']
            labels = np.where(pair[:,0] == target, 0, np.where(pair[:,1] == target, 1, 2))
            both = pair[:,0] != pair[:,1]
            blocks.append((features,labels,both))
        if (i+1)%8 == 0:
            print(split, i+1, flush=True)
    return [np.concatenate(col) for col in zip(*blocks)]


def train(out):
    a, b, eligible = panel('train')
    check(len(a)==898415, 'Training length')
    use = eligible & (b != 2)
    x, y = a[use], b[use]
    print('training', len(y), 'pairs', flush=True)
    model = cb.CatBoostClassifier(iterations=300, learning_rate=.09, depth=8, l2_leaf_reg=4.,
                                  random_seed=1606, thread_count=4, verbose=75,
                                  allow_writing_files=False, loss_function='Logloss')
    model.fit(x, y)
    model.save_model(str(out/'pair.cbm'))
    print('saved CatBoost', flush=True)
    second = xgb.XGBClassifier(n_estimators=220, learning_rate=.075, max_depth=7, min_child_weight=70,
                               max_bin=128, reg_lambda=5, n_jobs=4, tree_method='hist', random_state=1606)
    second.fit(x, y)
    second.save_model(out/'pair.ubj')
    print('saved XGBoost', flush=True)
    payload = dict(format='heirloom.pair-benchmark/1', training=int(len(y)), features=PAIR_FEATURES,
                   versions=[cb.__version__,xgb.__version__],
                   files={f:sha256((out/f).read_bytes()).hexdigest() for f in ('pair.cbm','pair.ubj')})
    (out/'manifest.json').write_text(json.dumps(payload,indent=2))


def score(out):
    spec = json.loads((out/'manifest.json').read_bytes())
    check(spec['features']==PAIR_FEATURES and set(spec['files'])=={'pair.cbm','pair.ubj'},'Contract')
    for name,digest in spec['files'].items():
        check(sha256((out/name).read_bytes()).hexdigest()==digest, 'Changed packet')
    cat = cb.CatBoostClassifier()
    cat.load_model(str(out/'pair.cbm'))
    xg = xgb.XGBClassifier(n_jobs=4)
    xg.load_model(out/'pair.ubj')
    x,y,valid = panel('eval')
    check(len(y)==430179 and (y==0).sum()==328215,'Evaluation denominator')
    # Fixed score threshold, no tuning or filtering after seeing the evaluation.
    a = cat.predict_proba(x,thread_count=4)[:,1]
    b = xg.predict_proba(x)[:,1]
    report = dict(decisions=len(y),base=int((y==0).sum()),training=spec['training'],
                  versions=spec['versions'],digests=spec['files'],results={})
    for name,prob in [('catboost',a),('xgboost',b),('mean_probability',(a+b)/2)]:
        switch = valid & (prob>.5)
        gains, losses = (int((switch & (y==j)).sum()) for j in (1,0))
        matched = int(np.sum(switch.astype(int)==y))
        check(matched == report['base']+gains-losses,'Accounting')
        report['results'][name] = dict(correct=matched,gains=gains,losses=losses,
                                       changed=int(switch.sum()),agreement=round(100*matched/len(y),4))
    (out/'results.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report))


if __name__ == '__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mode',choices=['train','score'])
    cli.add_argument('out',type=Path)
    args=cli.parse_args()
    if args.mode=='train':
        args.out.mkdir(parents=True,exist_ok=False)
        train(args.out)
    else:
        score(args.out)
