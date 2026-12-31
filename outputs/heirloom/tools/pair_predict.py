"""Local inference for a trusted Heirloom pair pack. One JSON array of feature rows on stdin."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import catboost
import numpy as np
import xgboost


def compare(folder, rows):
    spec = json.loads((folder/'manifest.json').read_bytes())
    if spec['format'] != 'heirloom.pair-benchmark/1':
        raise ValueError('Wrong package')
    for name in ['pair.cbm','pair.ubj']:
        if sha256((folder/name).read_bytes()).hexdigest() != spec['files'][name]:
            raise ValueError('Mismatched model')
    x = np.asarray(rows, dtype=np.float32)
    if x.ndim != 2 or x.shape[1]!=len(spec['features']) or not np.isfinite(x).all():
        raise ValueError('Supply a list of finite 81-feature comparison vectors in manifest order')
    cat=catboost.CatBoostClassifier()
    cat.load_model(str(folder/'pair.cbm'))
    xg=xgboost.XGBClassifier(n_jobs=4)
    xg.load_model(folder/'pair.ubj')
    a=cat.predict_proba(x,thread_count=4)[:,1]
    b=xg.predict_proba(x)[:,1]
    return [dict(catboost=float(v),xgboost=float(w),recommendation='second' if p>.5 else 'first')
            for v,w,p in zip(a,b,(a+b)/2,strict=True)]


if __name__=='__main__':
    folder=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent
    print(json.dumps(compare(folder,json.load(sys.stdin))))
