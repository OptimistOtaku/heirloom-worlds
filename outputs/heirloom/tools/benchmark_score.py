"""Separate scoring pass for fixed autonomous plans. See BENCHMARK.md."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
from statistics import mean, pstdev
from struct import unpack
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.benchmark_paths import records, PANEL, SEED
from heirloom.dispatch_rank import DATA


def optimize(codes, depot, ticks):
    from ortools.constraint_solver import pywrapcp, routing_enums_pb2 as enums
    n, home = len(codes), codes.index(depot)
    manager = pywrapcp.RoutingIndexManager(n, 1, home)
    solver = pywrapcp.RoutingModel(manager)
    # The only inbound arc to the depot is the end. Set it free for an open tour.
    costs = [[ticks[i*n+j] if j != home else 0 for j in range(n)] for i in range(n)]
    solver.SetArcCostEvaluatorOfAllVehicles(solver.RegisterTransitMatrix(costs))
    opts = pywrapcp.DefaultRoutingSearchParameters()
    opts.first_solution_strategy = enums.FirstSolutionStrategy.PATH_CHEAPEST_ARC
    opts.local_search_metaheuristic = enums.LocalSearchMetaheuristic.GREEDY_DESCENT
    solution = solver.SolveWithParameters(opts)
    if not solution:
        raise ValueError('Missing OR-Tools solution')
    idx, route = solver.Start(0), []
    while not solver.IsEnd(idx):
        route.append(manager.IndexToNode(idx))
        idx = solution.Value(solver.NextVar(idx))
    if sum(ticks[i*n+j] for i,j in zip(route, route[1:])) != solution.ObjectiveValue():
        raise ValueError('Wrong travel objective')
    return [codes[i] for i in route]


def erp(a, b, normalized):
    """Suffix dynamic program. Edit cost, then count along minimum-cost path."""
    m = len(b)
    tail = [(1000*(m-j), m-j) for j in range(m+1)]
    for i in reversed(range(len(a))):
        row = [None]*m + [(1000*(len(a)-i),len(a)-i)]
        for j in reversed(range(m)):
            replace = tail[j+1][0] + normalized[a[i]][b[j]]
            delete, insert = tail[j][0]+1000, row[j+1][0]+1000
            if replace <= min(delete, insert):
                row[j] = replace, tail[j+1][1]+(a[i] != b[j])
            elif delete <= insert:
                row[j] = delete, tail[j][1]+1
            else:
                row[j] = insert, row[j+1][1]+1
        tail = row
    cost, edits = tail[0]
    return cost / edits if edits else 0


def evaluate(actual, path, matrix, norm):
    if len(actual)!=len(path) or set(actual)!=set(path) or path[0]!=actual[0] or len(path)!=len(set(path)):
        raise ValueError('Not a complete depot start')
    positions = {code:i for i,code in enumerate(actual)}
    order = [positions[c] for c in path[1:]]
    n = len(order)
    sd = 2*sum(abs(p-q)-1 for p,q in zip(order,order[1:])) / (n*(n-1))
    unit = erp(actual+actual[:1], path+path[:1], norm)
    seconds = sum(matrix[i][j] for i,j in zip(path,path[1:]))/10
    legs = len(set(zip(actual,actual[1:])) & set(zip(path,path[1:])))
    inversions = sum(x>y for i,x in enumerate(order) for y in order[i+1:])
    return dict(score=round(sd*unit,9), sd=round(sd,9), erp=round(unit,9),
                seconds=seconds, legs=legs, tau=round(1-4*inversions/(n*(n-1)),9))


def main(folder, paths):
    import ortools
    if ortools.__version__ != '9.14.6206':
        raise RuntimeError('Use ortools==9.14.6206')
    plans = [json.loads(line) for line in paths.read_bytes().splitlines()]
    if tuple(p['route'] for p in plans) != PANEL:
        raise ValueError('Different benchmark panel')
    raw = (folder/'eval/actual_sequences.json').read_bytes()
    if sha256(raw).hexdigest() != json.loads((DATA/'inputs.json').read_bytes())['eval/actual_sequences.json']['sha256']:
        raise ValueError('Sequence digest mismatch')
    history = json.loads(raw)
    keys = json.loads((folder/'eval/route_data.json').read_bytes())
    results = []
    for (w, payload), item in zip(records(folder), plans, strict=True):
        rid = list(keys)[w['route']-1]
        codes = list(w['stops'])
        n = len(codes)
        ticks = unpack(f'<{n*n}H', payload)
        matrix = {c:dict(zip(codes,ticks[i*n:(i+1)*n])) for i,c in enumerate(codes)}
        low, scale = min(ticks), pstdev(ticks)
        norm = {a:{b:(v-low)/scale for b,v in row.items()} for a,row in matrix.items()}
        choices = item['plans']
        if set(choices) != {'nearest','base','dream'} or item['route']!=w['route']:
            raise ValueError('Incomplete plans')
        choices['ortools'] = optimize(codes,w['depot'],ticks)
        seq = history[rid]['actual']
        actual = sorted(seq, key=seq.get)
        if set(actual)!=set(codes) or actual[0]!=w['depot']:
            raise ValueError('Route mismatch')
        ref = evaluate(actual,actual,matrix,norm)
        if ref['score'] or ref['legs']!=n-1:
            raise ValueError('Identity failed')
        rows = {k:evaluate(actual,p,matrix,norm) for k,p in choices.items()}
        results.append(dict(route=w['route'], stops=n-1, recorded=ref['seconds'], results=rows))
    summary = {}
    for key in rows:
        sample = [r['results'][key] for r in results]
        summary[key] = {name:round(mean(r[name] for r in sample),8) for name in ('score','seconds','tau','sd')}
        summary[key]['legs'] = sum(r['legs'] for r in sample)
        summary[key]['beatNearest'] = sum(row['results'][key]['score'] < row['results']['nearest']['score'] for row in results)
    return dict(seed=SEED, ortools=ortools.__version__, count=len(PANEL), stops=sum(r['stops'] for r in results),
                summary=summary, panel=results)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder', type=Path)
    p.add_argument('paths', type=Path)
    p.add_argument('--check', action='store_true')
    args = p.parse_args()
    report = main(args.folder,args.paths)
    target = DATA/'benchmark_routes.json'
    if args.check:
        if json.loads(target.read_bytes()) != report:
            raise SystemExit('Different route results')
    else:
        with target.open('x', encoding='ascii', newline='\n') as out:
            json.dump(report,out,indent=2)
            out.write('\n')
    print(report['count'],report['stops'],report['summary'])
