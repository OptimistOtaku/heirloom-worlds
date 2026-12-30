"""Recheck exact choices, slice review coverage and bootstrap complete routes."""
import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
import numpy as np

DATA = Path(__file__).resolve().parents[1]/'data'


def interval(values):
    return [round(float(v),4) for v in np.quantile(values, [.025,.975])]


def report(folder):
    def read(name):
        return json.loads((DATA/name).read_bytes())
    def evidence(name, receipt):
        path = folder/name
        if sha256(path.read_bytes()).hexdigest() != read(receipt)['predictions_sha256']:
            raise ValueError('Different policy outputs')
        with path.open(encoding='utf8', newline='') as file:
            yield from csv.DictReader(file,delimiter='\t')
    pairs = zip(evidence('predictions.tsv','fi_receipt.json'),
                evidence('search.tsv','search_receipt.json'),strict=True)
    rows, stations = [], {}
    for route in read('full_report.json')['routes']:
        size = route['decisions']
        nearest = base = full = asked = errors = 0
        for _ in range(size):
            before, after = next(pairs)
            label = after['actual']
            if label!=before['actual']:
                raise ValueError('Mismatched recorded choices')
            nearest += before['baseline']==label
            base += before['inherited']==label
            full += after['proposal']==label
            asked += int(after['ask'])
            errors += int(after['ask']) * (after['proposal'] != label)
        if (nearest,base)!=(route['baseline'],route['inherited']):
            raise ValueError('Mismatched route boundaries')
        row = np.array([size,nearest,base,full,asked,errors])
        rows.append(row)
        stations.setdefault(route['station'],np.zeros(6,dtype=int))[:] += row
    if next(pairs,None) is not None:
        raise ValueError('Extra decisions')
    table = np.array(rows)
    n, near, base, full, asked, errors = map(int,table.sum(axis=0))
    r = read('search_receipt.json')['counts']
    if [n,full,asked,errors] != [r[k] for k in ('decisions','proposal','asked','asked_errors')]:
        raise ValueError('Totals do not match')
    rng = np.random.default_rng(1305)
    draws = np.concatenate([table[rng.integers(len(rows),size=(100,len(rows)))].sum(axis=1)
                            for _ in range(50)])
    rate = lambda a: 100*a/draws[:,0]
    station = np.array(list(stations.values()))
    by_station = 100*station[:,3]/station[:,0]
    return dict(routes=len(rows), decisions=n, full=full, nearest=near, base=base,
                absoluteGains=full-near, accuracy=100*full/n,
                accuracyCI=interval(rate(draws[:,3])),
                pairedGainCI=interval(rate(draws[:,3]-draws[:,1])),
                pairedVsRankerCI=interval(rate(draws[:,3]-draws[:,2])),
                routesBetter=int(sum(table[:,3]>table[:,1])),
                routesWorse=int(sum(table[:,3]<table[:,1])),
                routeMean=100*float(np.mean(table[:,3]/table[:,0])),
                stations=len(stations), stationRange=[float(min(by_station)),float(max(by_station))],
                stationWins=int(sum(station[:,3]>station[:,1])),
                reviewed=asked, reviewedErrors=errors, reviewPrecision=100*errors/asked,
                errorRecall=100*errors/(n-full), autoCoverage=100*(n-asked)/n,
                autoMatch=100*(full-asked+errors)/(n-asked),
                errorReduction=100*(full-near)/(n-near))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('--check',action='store_true')
    args = parser.parse_args()
    result = report(args.folder)
    path = DATA/'benchmark_accuracy.json'
    if args.check:
        if json.loads(path.read_bytes())!=result:
            raise SystemExit('Different exact-match results')
    else:
        with path.open('x',encoding='ascii',newline='\n') as f:
            json.dump(result,f,indent=2)
            f.write('\n')
    print(result)
