"""Post-hoc, independently checked replay of a bounded tool router against the GPU answers."""
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from tools.audit_launch_gpu import table,run,expected,ACTION,MODELS
from tools.audit_search import offline_metric


def scope(packet,count,action):
    """Do not dispatch to a learned tool outside the explicit contract."""
    if count<1 or type(count) is not int:
        raise ValueError('No valid workload')
    if not packet or count<2 or count>packet['max_stops']:
        return 0
    return action


def checked_policy(letters,packet):
    # Retain the recorded model decision, including its mistakes, in every eligible case.
    return [[scope(packet,n,action) for n,action in zip(
        [6,1,2,2,3,3,4,4,5,5],row,strict=True)] for row in table(letters)[1]]


def replay(jobs,policy,metric,packet):
    grades=[[metric(ACTION[value],ACTION[expected(True,k)]) for k,value in enumerate(row)]
            for row in policy]
    if any(inferred!=int(value==expected(True,k)) for row,scored in zip(policy,grades,strict=True)
           for k,(value,inferred) in enumerate(zip(row,scored,strict=True))):
        raise ValueError('Inconsistent grades')
    summary=dict(total_states=60,states=sum(map(sum,grades)),
                 in_scope=sum(sum(row[2:]) for row in grades),eligible_states=48)
    for key in ('all','later'):
        summary[key]=Counter(routes=0,completed=0,reviewed=0,failed=0,passed=0)
    for job in jobs:
        result=run(job,policy,True,grades,packet)
        for k in (['all','later'] if job['later'] else ['all']):
            summary[k].update(result)
    return summary


def validate_outcomes(jobs):
    """Independent check of the deterministic optimizer, from the fixed nearest prefix."""
    totals=Counter()
    for job in jobs:
        if any(job['window'][1:]):
            totals.update(restricted=1)
            continue
        m=job['matrix']
        @lru_cache(None)
        def shortest(i,remaining):
            if not remaining:
                return 0
            return min(m[i][j]+shortest(j,remaining-{j}) for j in remaining)
        current=0
        left=set(range(1,len(m)))
        optimal=shortest(0,frozenset(left))
        greedy=0
        while left:
            nxt=min(left,key=lambda j:(m[current][j],j))
            greedy+=m[current][nxt]
            current=nxt
            left.remove(nxt)
        totals.update(unrestricted=1,optimal_ticks=optimal,nearest_ticks=greedy,
                      fixed_prefix_ticks=job['prefix'],shorter=int(optimal<greedy))
    return totals


def audit(sdk,folder):
    raw=json.loads((folder/'gpu.json').read_bytes())
    if set(raw['actions'])!=set(MODELS) or sha256(json.dumps(raw['actions'],sort_keys=True).encode()).hexdigest()!=raw['digest']:
        raise ValueError('Invalid raw GPU answers')
    packet=json.loads((ROOT/'data/finish_skill.json').read_bytes())
    jobs=json.loads((folder/'worlds.json').read_bytes())
    if len(jobs)!=3052 or sum(w['n'] for w in jobs)!=430179:
        raise ValueError('Wrong manifest count')
    metric=offline_metric(sdk)
    results={key:replay(jobs,checked_policy(letters,packet),metric,packet)
             for key,letters in raw['actions'].items()}
    direct=[[expected(True,k) for k in range(10)] for _ in range(6)]
    results['explicit_rule']=replay(jobs,direct,metric,packet)
    totals=validate_outcomes(jobs)
    for key,report in results.items():
        group=report['all']
        if group['passed']+group['failed']!=len(jobs) or group['passed']!=group['completed']+group['reviewed']:
            raise ValueError('Route accounting error')
        if group['passed']==len(jobs) and (group['completed']!=totals['unrestricted'] or
               group['drive_ticks']!=totals['optimal_ticks']+totals['fixed_prefix_ticks']):
            raise ValueError('Distance mismatch')
    return dict(metric='fi.alk.evals.Equals',sdk=version('agent-learning-kit'),
                comparisons=180,scope='post-hoc replay',digest=raw['digest'],
                outcomes=totals,results=results)


if __name__=='__main__':
    print(json.dumps(audit(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve()),indent=2))
