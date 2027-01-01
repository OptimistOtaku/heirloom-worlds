"""Rescore authentic wider-model outputs on every departure. No fitting here."""
import csv
import json
import sys
from collections import Counter
from hashlib import sha256
from importlib.metadata import version
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from tools.audit_search import offline_metric,shortlists


def audit(folder, amazon, metric):
    primary=folder/'predictions.tsv'
    record=json.loads((ROOT/'data/launch_receipt.json').read_bytes())
    if sha256(primary.read_bytes()).hexdigest()!=record['sha256']:
        raise ValueError('Wrong panel')
    all_rows=Counter()
    later=Counter()
    with (folder/'four.tsv').open() as f, primary.open() as ref:
        src=csv.DictReader(ref,delimiter='\t')
        for row, anchor, (target,opts,_) in zip(csv.reader(f,delimiter='\t'),src,
                                                shortlists(amazon/'eval'),strict=True):
            pick,choices=row
            ids=choices.split()
            if len(set(ids))!=min(4,len(opts)) or len(ids)!=len(set(ids)) or pick not in ids or not set(ids)<=opts:
                raise ValueError('Invalid slate')
            win=metric(pick,target)
            if win!=int(pick==target):
                raise ValueError('Metric mismatch')
            item=dict(n=1,correct=win,top2=int(target in ids[:2]),top4=int(target in ids),
                      third_or_fourth=int(pick in ids[2:]),extra_hits=int(win and pick in ids[2:]))
            all_rows.update(item)
            if anchor['date']>record['cutoff']:
                later.update(item)
    if (all_rows['n'],all_rows['top2'],later['n'])!=(430179,383556,209442):
        raise ValueError('Denominator or shortlist changed')
    return dict(all=all_rows,later=later,model_sha256=sha256((folder/'four.txt').read_bytes()).hexdigest(),
                decisions_sha256=sha256((folder/'four.tsv').read_bytes()).hexdigest())


if __name__=='__main__':
    stats=audit(Path(sys.argv[2]),Path(sys.argv[3]),offline_metric(Path(sys.argv[1]).resolve()))
    print(json.dumps(dict(**stats,sdk=version('agent-learning-kit'),
                          metric='fi.alk.evals.Equals',comparisons=430179),indent=2))
