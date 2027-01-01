"""Regression checks on captured outputs. No invented route outcomes."""
from hashlib import sha256
import json
from pathlib import Path
import unittest

from tools.launch_coverage import workload, LIMITS
from tools.launch_guard import checked_policy, scope
from tools.audit_launch_gpu import table, expected, context
from tools.pack_launch_gpu import build
from tools.launch_gpu import questions

DATA=Path(__file__).resolve().parents[1]/'data'


def read(file):
    return json.loads((DATA/file).read_bytes())


class LaunchChecks(unittest.TestCase):
    def test_digest_and_actions(self):
        raw=read('launch_gpu_actions.json')
        digest=sha256(json.dumps(raw['actions'],sort_keys=True).encode()).hexdigest()
        self.assertEqual(digest,raw['digest'])
        report=read('launch_gpu_receipt.json')
        self.assertEqual(digest,report['digest'])
        for k,text in raw['actions'].items():
            for active,decoded in enumerate(table(text)):
                key='after' if active else 'before'
                rows=[sum(value==expected(active,i) for i,value in enumerate(row)) for row in decoded]
                self.assertEqual(rows,report['models'][k][key]['menu_correct'])
                self.assertEqual(sum(rows),report['models'][k][key]['state_correct'])
                for size in ('all','later'):
                    b=report['models'][k][key][size]
                    self.assertEqual(b['passed'],b.get('completed',0)+b.get('reviewed',0))
                    self.assertEqual(b['routes'],b['passed']+b.get('failed',0))

    def test_invalid_export(self):
        for s in ['A'*119,'B'*121,'X'*120]:
            with self.assertRaises(ValueError):
                table(s)

    def test_guard_does_not_repair_in_scope_mistakes(self):
        raw=read('launch_gpu_actions.json')
        report=read('launch_guard_receipt.json')
        packet=read('finish_skill.json')
        self.assertEqual(report['digest'],raw['digest'])
        for k,text in raw['actions'].items():
            fixed=checked_policy(text,packet)
            for before,after in zip(table(text)[1],fixed,strict=True):
                self.assertEqual(before[2:],after[2:])
                self.assertEqual(after[:2],[0,0])
            correct=sum(value==expected(True,i) for row in fixed for i,value in enumerate(row))
            self.assertEqual(correct,report['results'][k]['states'])
            self.assertEqual(correct-12,report['results'][k]['in_scope'])
        self.assertEqual(scope(None,4,2),0)
        for count in (1,6,150):
            self.assertEqual(scope(packet,count,1),0)
        self.assertEqual(context(2,True),3)
        self.assertEqual(context(5,False),8)
        with self.assertRaises(ValueError):
            context(0,False)

    def test_reports(self):
        score=read('launch_receipt.json')
        four=read('launch_four_receipt.json')
        risk=read('launch_coverage.json')
        for panel in ('all','later'):
            a=score['panels'][panel]
            b=risk[panel]
            self.assertEqual(a['decisions'],b['n'])
            self.assertEqual(a['combined'],b['correct'])
            self.assertEqual(four[panel]['top2'],b['top2'])
            self.assertGreater(four[panel]['top4'],b['top2'])
            self.assertEqual(a['automatic'],b['0.09_accepted'])
            self.assertEqual(a['automated_correct'],b['0.09_correct'])
            self.assertEqual(a['decisions'],a['automatic']+a['deferrals'])
            prev=0
            for limit in LIMITS:
                k=f'{limit:.2f}'
                self.assertLessEqual(prev,b[k+'_accepted'])
                self.assertLessEqual(b[k+'_correct'],b[k+'_accepted'])
                self.assertLessEqual(b[k+'_accepted'],b['n'])
                self.assertEqual(b[k+'_forced'],a['forced'])
                prev=b[k+'_accepted']
        for k,v in risk['all'].items():
            self.assertEqual(v,risk['later'][k]+risk['earlier_or_same'][k])

    def test_fixed_notebook(self):
        skill=(DATA/'finish_skill.json').read_text()
        self.assertEqual(len(set(questions(skill))),120)
        doc=build()
        payload=json.dumps(doc,ensure_ascii=True,indent=1).encode()
        self.assertEqual(sha256(payload).hexdigest(),'15b9f4215a0882ef2a289326baf61af45b24b0a6681348fb1d4efd40de09e20a')
        src=''.join(doc['cells'][1]['source'])
        compile(src,'private-notebook','exec')
        self.assertFalse(any(label in src for label in ('RouteID_','FI_SECRET_KEY','actual_sequences','HF_TOKEN')))
