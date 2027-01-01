"""Wider policy experiment with directed pair costs among four frozen finalists."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import numpy as np
import lightgbm as lgb
from dream_inputs import DATA,ROOT
from search_routes import route_batch


def top_four(score,mask,options,x,distances,lengths):
    """Lengths partition the current rows into routes. No outcomes or future order."""
    if len(x)!=sum(n-1 for n in lengths) or len(distances)!=sum(n*n for n in lengths):
        raise ValueError('Route dimensions')
    valid=mask.sum(axis=1)
    if np.any(valid<1):
        raise ValueError('Empty shortlist')
    ranking=np.argsort(-np.where(mask,score,-np.inf),axis=1,kind='stable')[:,:4]
    k=np.arange(4)
    ranking=np.where(k<valid[:,None],ranking,ranking[:,:1])
    r=np.arange(len(x))[:,None]
    ids=options[r,ranking]
    logits=score[r,ranking]
    facts=x[r,ranking]
    cross=np.empty((len(x),4,4),dtype=np.float32)
    first=offset=0
    for n in lengths:
        end=first+n-1
        t=distances[offset:offset+n*n].reshape(n,n)
        z=ids[first:end]
        cross[first:end]=t[z[:,:,None],z[:,None,:]]
        offset+=n*n
        first=end
    i,j=np.triu_indices(4,1)
    cost=facts[:,:,0,None]+cross
    diff=cost[:,i,j]-cost[:,j,i]
    # Exclusion of unavailable choices is repeated at scoring.
    return np.column_stack([logits,logits[:,:1]-logits[:,1:],diff,
        cross[:,i,j],cross[:,j,i],
        facts[:,:,[0,3,4,6,7,9,10,13,14,15,16,19,20,21]].reshape(len(x),-1),
        facts[:,0,[8,11,12,17,18,22,23]]]).astype(np.float32),ids,valid


def generate(split):
    ranker=lgb.Booster(model_str=json.loads((DATA/'skill.json').read_bytes())['model_text'])
    for part in range(48 if split=='train' else 24):
        b=route_batch(split,part)
        with np.load(ROOT/split/'choices'/f'part-{part:03d}.npz',allow_pickle=False) as raw:
            x,mask=raw['x'],raw['mask']
        scores=ranker.predict(x.reshape(-1,24),raw_score=True,num_threads=3).reshape(mask.shape)
        sizes=[len(m['codes']) for m in b['meta']]
        features,ids,valid=top_four(scores,mask,b['opts'],x,b['travel'],sizes)
        yield features,ids,valid,b
        if not (part+1)%8:
            print(split,part+1,flush=True)


def fit(folder):
    # One quarter of each shard, sampled before observing labels, for bounded RAM.
    rng=np.random.default_rng(1701)
    chunks=[]
    for features,ids,valid,b in generate('train'):
        sample=rng.random(len(valid))<.25
        hit=ids==b['truth'][:,None]
        use=sample & (valid>=2) & hit.any(axis=1)
        chunks.append((features[use],np.argmax(hit[use],axis=1)))
    x,y=map(np.concatenate,zip(*chunks))
    del chunks
    params=dict(objective='multiclass',num_class=4,max_bin=63,num_leaves=39,min_data_in_leaf=120,
                learning_rate=.08,lambda_l2=4.,verbosity=-1,force_col_wise=True,seed=1701,
                num_threads=3,deterministic=True,histogram_pool_size=64)
    print('fit rows',len(y),flush=True)
    model=lgb.train(params,lgb.Dataset(x,label=y),num_boost_round=140)
    if (folder/'four.txt').exists():
        raise ValueError('Do not overwrite a trained model')
    model.save_model(str(folder/'four.txt'))
    print('frozen',sha256((folder/'four.txt').read_bytes()).hexdigest(),flush=True)


def score(folder):
    model=lgb.Booster(model_file=str(folder/'four.txt'))
    with (folder/'four.tsv').open('x',encoding='ascii') as f:
        for features,ids,valid,b in generate('eval'):
            prob=model.predict(features,num_threads=3)
            prob[np.arange(4)>=valid[:,None]]=-1
            pick=np.argmax(prob,axis=1)
            idx=0
            for m in b['meta']:
                for _ in range(len(m['codes'])-1):
                    candidates=[m['codes'][v] for v in ids[idx,:valid[idx]]]
                    f.write(candidates[pick[idx]]+'\t'+' '.join(candidates)+'\n')
                    idx+=1
            if idx!=len(pick):
                raise ValueError('Length')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mode',choices=['fit','score'])
    cli.add_argument('folder',type=Path)
    args=cli.parse_args()
    (fit if args.mode=='fit' else score)(args.folder)
