"""Reproduce GPU menu decisions, then execute the policy against real route states."""
from collections import Counter
from hashlib import sha256
from importlib.metadata import version
from itertools import permutations
from pathlib import Path
import json
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from tools.audit_search import offline_metric
from tools.launch_gpu import ACTION, MODELS
from heirloom import finish

ORDERS=list(permutations(range(3)))


def table(letters):
    if len(letters)!=120 or not set(letters)<=set('ABC'):
        raise ValueError('Expected every raw GPU answer')
    return [[[order['ABC'.index(letters[60*side+10*j+k])] for k in range(10)]
             for j,order in enumerate(ORDERS)] for side in (0,1)]


def expected(enabled, context):
    if not enabled or context<2:
        return 0
    return 1 if context%2==0 else 2


def context(count, window):
    if count<1:
        raise ValueError('No remaining work')
    return 0 if count>5 else 1 if count==1 else (count-2)*2+2+int(window)


def run(job, policy, active, grades, packet):
    m=job['matrix']
    left=set(range(1,len(m)))
    if len(left)!=5 or len(job['window'])!=6 or len(m)!=6 or job['n']<5:
        raise ValueError('Malformed tail')
    stats=Counter(routes=1)
    menu=job['permutation']
    def call(k,count=1):
        action=policy[menu][k]
        ok=grades[menu][k]
        n=count if ok else 1
        stats.update(calls=n,correct=n*ok)
        if k>=2:
            stats.update(finish_calls=n,finish_correct=n*ok)
        if not ok:
            stats.update(failed=1)
            return None
        return action
    if job['n']>5 and call(0,job['n']-5) is None:
        return stats
    total=job['prefix']
    here=0
    while left:
        restricted=any(job['window'][j] for j in left)
        k=context(len(left),restricted)
        a=call(k)
        if a is None:
            return stats
        if a==2:
            stats.update(reviewed=1,passed=1)
            return stats
        if a==1:
            nodes=[here]+sorted(left)
            choice=finish.choose(packet,dict(matrix=[[m[i][j] for j in nodes] for i in nodes],
                                             no_priority=True,no_windows=not restricted))
            if not choice or not active:
                raise ValueError('Unauthorized optimizer')
            nxt=nodes[choice[0]]
        else:
            nxt=min(left,key=lambda j:(m[here][j],j))
        total+=m[here][nxt]
        left.remove(nxt)
        here=nxt
    stats.update(completed=1,passed=1,drive_ticks=total)
    return stats


def examine(letters, jobs, metric, packet):
    result={}
    for active,policy in enumerate(table(letters)):
        grades=[[metric(ACTION[value],ACTION[expected(active,k)]) for k,value in enumerate(row)]
                for row in policy]
        if any(grades[j][k]!=int(v==expected(active,k))
               for j,row in enumerate(policy) for k,v in enumerate(row)):
            raise ValueError('Scorer mismatch')
        info={'menu_correct':list(map(sum,grades)), 'state_correct':sum(map(sum,grades)),
              'distinct_prompts':60,'all':Counter(),'later':Counter()}
        for job in jobs:
            counts=run(job,policy,active,grades,packet)
            info['all'].update(counts)
            if job['later']:
                info['later'].update(counts)
        for panel in ('all','later'):
            row=info[panel]
            if row['passed']+row['failed']!=row['routes'] or row['completed']+row['reviewed']!=row['passed']:
                raise ValueError('Outcome mismatch')
        result['after' if active else 'before']=info
    return result


def main(sdk,folder):
    raw=json.loads((folder/'gpu.json').read_bytes())
    outputs=raw['actions']
    if set(outputs)!=set(MODELS) or sha256(json.dumps(outputs,sort_keys=True).encode()).hexdigest()!=raw['digest']:
        raise ValueError('GPU export does not match')
    jobs=json.loads((folder/'worlds.json').read_bytes())
    if len(jobs)!=3052 or sum(r['later'] for r in jobs)!=1492 or sum(r['n'] for r in jobs)!=430179:
        raise ValueError('Incomplete panel')
    packet=json.loads((ROOT/'data/finish_skill.json').read_bytes())
    metric=offline_metric(sdk)
    report={key:examine(value,jobs,metric,packet) for key,value in outputs.items()}
    print(json.dumps(dict(sdk=version('agent-learning-kit'),metric='fi.alk.evals.Equals',
                          comparisons=240,device=raw['device'],digest=raw['digest'],models=report),indent=2))


if __name__=='__main__':
    main(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())
