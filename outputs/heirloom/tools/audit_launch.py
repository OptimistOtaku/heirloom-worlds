"""Independent next-stop and deferral audit. The SDK runs offline in an isolated interpreter."""
from collections import Counter
from hashlib import sha256
from importlib.metadata import version
from pathlib import Path
import csv
import json
import sys

PROJECT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(PROJECT))
from tools.audit_search import offline_metric,shortlists


def check(ok):
    if not ok:
        raise ValueError('Prediction audit mismatch')


def review(root, output, metric):
    inputs=json.loads((PROJECT/'data/inputs.json').read_bytes())
    def dates(split):
        payload=(root/split/'route_data.json').read_bytes()
        check(sha256(payload).hexdigest()==inputs[split+'/route_data.json']['sha256'])
        return {k:r['date_YYYY_MM_DD'] for k,r in json.loads(payload).items()}
    training,testing=dates('train'),dates('eval')
    check(not (training.keys() & testing.keys()))
    cutoff=max(training.values())
    truth=json.loads((root/'eval/actual_sequences.json').read_bytes())
    times=(testing[rid] for rid,rec in truth.items() for _ in range(len(rec['actual'])-1))
    panels={k:Counter() for k in ('all','later','earlier_or_same')}
    with output.open(encoding='ascii') as f:
        rows=csv.reader(f,delimiter='\t')
        check(next(rows)==['pair','search','combined','auto','date'])
        for row, date, (actual,options,remaining) in zip(rows,times,shortlists(root/'eval'),strict=True):
            pair,search,combined,auto,reported=row
            check(pair in options and search in remaining and combined in remaining and
                  auto in ('0','1') and reported==date and combined in (pair,search))
            a,b,c=(metric(code,actual) for code in (pair,search,combined))
            check((a,b,c)==(int(pair==actual),int(search==actual),int(combined==actual)))
            if auto=='1':
                check(pair==search==combined)
            for panel in (panels['all'],panels['later' if date>cutoff else 'earlier_or_same']):
                panel.update(decisions=1,pair=a,search=b,combined=c,automatic=int(auto),
                             automated_correct=c*int(auto),deferrals=1-int(auto),
                             forced=int(len(remaining)==1))
    p=panels['all']
    check((p['decisions'],p['pair'],p['search'])==(430179,346315,345080))
    return dict(cutoff=cutoff,later_routes=sum(d>cutoff for d in testing.values()),panels=panels,
                comparisons=p['decisions']*3,sha256=sha256(output.read_bytes()).hexdigest())


if __name__=='__main__':
    metric=offline_metric(Path(sys.argv[1]).resolve())
    res=review(Path(sys.argv[2]),Path(sys.argv[3]),metric)
    print(json.dumps(dict(**res,sdk=version('agent-learning-kit'),metric='fi.alk.evals.Equals'),indent=2))
