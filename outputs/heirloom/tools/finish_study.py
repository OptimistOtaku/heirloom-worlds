"""Compile Amazon route endings, strip outcome order and test a zero-history recipient."""
import argparse
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from math import cos, radians, fsum
import json
from pathlib import Path
import subprocess
import sys

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(PROJECT))
from heirloom import finish
from heirloom.features import ROOT, records
from heirloom.dispatch_rank import rank


def check(ok):
    if not ok:
        raise ValueError('Transfer audit failed')


def eligible(packages, codes):
    return all(packages[c] and all(not any(isinstance(v,str) for v in p['time_window'].values())
                                    for p in packages[c].values()) for c in codes)


def task(times, start, stops):
    nodes = (start,*sorted(stops))
    cells = [[round(times[a][b]*10) for b in nodes] for a in nodes]
    check(all(cells[i][j]/10 == times[a][b] for i,a in enumerate(nodes) for j,b in enumerate(nodes)))
    return dict(matrix=cells,no_windows=True,no_priority=True)


def independently_minimize(m):
    @lru_cache(None)
    def cost(last, left):
        if not left:
            return 0
        return min(m[last][j]+cost(j,left-{j}) for j in left)
    return cost(0,frozenset(range(1,len(m))))


def teach(folder):
    # The narrative question is selected from the training history, never evaluation.
    cases, counts = [], Counter()
    for _, _, seq, packages, matrix in records(ROOT,'train'):
        order=sorted(seq['actual'],key=seq['actual'].get)
        if len(order)<3 or not eligible(packages,order[-2:]):
            continue
        a,b=order[-2:]
        c=order[-3]
        m=task(matrix,c,[a,b])['matrix']
        counts['pairs']+=1
        first=1 if a<b else 2
        short = finish.nearest(m)
        best = min([(1,2),(2,1)],key=lambda p:finish.drive(m,p))
        if m[0][1]==m[0][2] or finish.drive(m,short)==finish.drive(m,best):
            continue
        counts['disagreements']+=1
        counts['history_prefers_finish']+=int(first==best[0])
        if first==best[0]:
            i,j=short
            cases.append((finish.drive(m,short)-finish.drive(m,best),m[0][i],m[i][j],m[0][j],m[j][i]))
    # Median benefit among the training examples where the recorded action supports the lesson.
    example=sorted(cases)[len(cases)//2]
    (folder/'question.json').write_text(json.dumps(dict(counts=counts,example_ticks=example),indent=2))
    print(counts,example,flush=True)


def make_world(route,packages,times,start):
    # Preserve long arcs that cannot be encoded in the small demo archive's uint16.
    raw = route['stops']
    codes = sorted(raw)
    lat = sum(raw[k]['lat'] for k in codes)/len(codes)
    lng = sum(raw[k]['lng'] for k in codes)/len(codes)
    scale = 111195*cos(radians(raw[codes[0]]['lat']))
    check(raw[start]['type']=='Station')
    rows = {}
    for k in codes:
        zone = raw[k].get('zone_id')
        rows[k]=dict(packages=len(packages[k]),zone=zone if isinstance(zone,str) and zone else None,
                     service=fsum(p['planned_service_time_seconds'] for p in packages[k].values()),
                     x=(raw[k]['lng']-lng)*scale,z=(lat-raw[k]['lat'])*111195)
    from array import array
    return dict(stops=rows,depot=start,_index={k:i for i,k in enumerate(codes)},
                _seconds=array('f',(times[a][b] for a in codes for b in codes)))


def assess(folder):
    manifest = json.loads((folder/'skill.json').read_bytes())
    cases,original,greedy,actual=[],[],[],[]
    tasks, proposals = [], []
    reasons=Counter()
    for idx,(_,route,seq,packages,times) in enumerate(records(ROOT,'eval'),1):
        order=sorted(seq['actual'],key=seq['actual'].get)
        if len(order)<7:
            reasons['too_short']+=1
            continue
        left=sorted(order[-5:])
        if not eligible(packages,left):
            reasons['restricted']+=1
            continue
        case=task(times,order[-6],left)
        cases.append(case)
        m=case['matrix']
        greedy.append(finish.drive(m,finish.nearest(m)))
        actual.append(finish.drive(m,tuple(left.index(k)+1 for k in order[-5:])))
        w=make_world(route,packages,times,order[0])
        history=order[:-5]
        latest=rank(w,history)
        candidates=[[left.index(row["code"])+1,row["features"]] for row in latest]
        # Restore the base tie order, without telling the recipient which proposal ranked first.
        candidates.sort(key=lambda row: (row[1][0],row[0]))
        tasks.append(dict(candidates=candidates,task=case))
        proposals.append(left.index(latest[0]["code"])+1)
        for _ in range(5):
            history.append(rank(w,history)[0]['code'])
        original.append(finish.drive(m,tuple(left.index(k)+1 for k in history[-5:])))
        if idx%500==0:
            print('compiled',idx,flush=True)
    # Fresh, standalone process. A portable skill, anonymous matrices and model features.
    result=subprocess.run([sys.executable,'-I','-S','-B',str(PROJECT/'heirloom'/'receive_finish.py')],
                          input=json.dumps([manifest,tasks]),text=True,capture_output=True,
                          check=True,timeout=240)
    paths=json.loads(result.stdout)
    best=[]
    for case,result,prior in zip(cases,paths,proposals,strict=True):
        check(result['before']==prior==result['revoked'])
        path=result['plan']
        check(sorted(path)==[1,2,3,4,5])
        m=case['matrix']
        best.append(finish.drive(m,tuple(path)))
        check(best[-1]==independently_minimize(m))
    check(len(best)+sum(reasons.values())==3052)
    out=dict(routes=3052,excluded=reasons,eligible=len(best),timelines=120*len(best),restored=len(proposals),
             inherited_ticks=sum(best),skill_bytes=len((folder/'skill.json').read_bytes()),
             skill_digest=sha256((folder/'skill.json').read_bytes()).hexdigest())
    for label,vals in [('nearest',greedy),('ranker',original),('history',actual)]:
        check(all(a<=b for a,b in zip(best,vals,strict=True)))
        out[label]=dict(before_ticks=sum(vals),improved=sum(a<b for a,b in zip(best,vals)),
                        same=sum(a==b for a,b in zip(best,vals)),
                        percent_reduction=round(100*(1-sum(best)/sum(vals)),3))
    print(json.dumps(out),flush=True)
    (folder/'fresh.json').write_text(json.dumps(out,indent=2))


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mode',choices=['teach','assess'])
    cli.add_argument('folder',type=Path)
    args=cli.parse_args()
    (teach if args.mode=='teach' else assess)(args.folder)
