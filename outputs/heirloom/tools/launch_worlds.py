"""Produce anonymous, action-time-only rollout inputs from the local Amazon study."""
from hashlib import sha256
import json
from pathlib import Path
import sys

PROJECT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(PROJECT))


def worlds(folder):
    # Stream verified application inputs directly. The file containing historical
    # sequences is never opened when simulating the policy.
    from heirloom.features import objects
    manifest=json.loads((PROJECT/'data/inputs.json').read_bytes())
    files=['route_data','package_data','travel_times']
    for kind in files:
        key='eval/'+kind+'.json'
        with (folder/key).open('rb') as f:
            digest=sha256()
            for chunk in iter(lambda:f.read(1024*1024),b''):
                digest.update(chunk)
        if digest.hexdigest()!=manifest[key]['sha256']:
            raise ValueError('Unverified application data')
    for (rid,r),(pid,p),(tid,t) in zip(*(objects(folder/'eval'/(k+'.json')) for k in files),strict=True):
        if rid!=pid or rid!=tid or set(r['stops'])!=set(t) or set(p)!=set(t):
            raise ValueError('Misaligned manifest')
        depot,=[k for k,v in r['stops'].items() if v['type']=='Station']
        codes=sorted(set(t)-{depot})
        # The deterministic prefix is identical until five stops remain.
        # Any action other than continue in that prefix is rejected immediately.
        remaining=set(codes)
        pos=depot
        distance=0
        while len(remaining)>5:
            nxt=min(remaining,key=lambda a:(t[pos][a],a))
            distance+=round(t[pos][nxt]*10)
            remaining.remove(nxt)
            pos=nxt
        tail=[pos]+sorted(remaining)
        windows=[any(isinstance(value,str) for parcel in p[node].values()
                     for value in parcel['time_window'].values()) for node in tail]
        matrix=[[round(t[a][b]*10) for b in tail] for a in tail]
        if any(matrix[i][j]/10!=t[a][b] for i,a in enumerate(tail) for j,b in enumerate(tail)):
            raise ValueError('Needs finer units')
        yield dict(n=len(codes),later=r['date_YYYY_MM_DD']>'2018-08-26',prefix=distance,
                   permutation=int(sha256(rid.encode()).hexdigest(),16)%6,matrix=matrix,window=windows)


if __name__=='__main__':
    rows=list(worlds(Path(sys.argv[1])))
    if len(rows)!=3052 or sum(w['n'] for w in rows)!=430179:
        raise ValueError('Wrong panel')
    with Path(sys.argv[2]).open('x') as f:
        json.dump(rows,f,separators=(',',':'))
    print(len(rows),sum(w['later'] for w in rows),sum(any(w['window'][1:]) for w in rows))
