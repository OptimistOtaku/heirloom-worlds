"""Offline facilitator demo. One anonymized Amazon training contrast. No answer storage."""
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from heirloom.finish import package, nearest, drive


def demo(answer, no_priority):
    delta,a,ab,b,ba=json.loads((ROOT/'data/finish_question.json').read_bytes())['example_ticks']
    m=[[0,a,b],[None,0,ab],[None,ba,0]]
    before=nearest(m)
    packet=package(answer)
    case=dict(matrix=m,no_priority=no_priority,no_windows=True)
    process=subprocess.run([sys.executable,'-I','-S','-B',str(ROOT/'heirloom/receive_finish.py')],
                           input=json.dumps([packet,[case]]),text=True,capture_output=True,
                           check=True,timeout=10)
    plan=json.loads(process.stdout)[0]
    if plan is None:
        return 'Ask dispatch. This rule does not cover priority deliveries.'
    return dict(package=packet, first='AB'[plan[0]-1], seconds=drive(m,tuple(plan))/10,
                nearest_first_seconds=drive(m,before)/10, seconds_saved=(drive(m,before)-drive(m,tuple(plan)))/10)


if __name__=='__main__':
    print('A is 65.7 seconds away. B takes 69.1. The recorded order started with B.')
    answer=input('Which matters, reaching the nearest stop or finishing both sooner? [nearest/finish] ').strip()
    if answer not in ('nearest','finish'):
        sys.exit('No lesson created. Ask the dispatcher.')
    flag=input('Can you confirm there is no priority delivery? [yes/no] ').strip()
    print(json.dumps(demo(answer,flag=='yes'), indent=2))
