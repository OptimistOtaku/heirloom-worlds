"""Decision and portability checks on the public aggregate training example."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

from heirloom import finish

ROOT=Path(__file__).resolve().parents[1]


class FinishTests(unittest.TestCase):
    def setUp(self):
        # The final two options are anonymous. Return to the depot is outside the job.
        self.case=dict(matrix=[[0,657,691],[None,0,423],[None,304,0]],
                       no_windows=True,no_priority=True)
        self.skill=finish.package('finish')

    def test_preference(self):
        self.assertEqual(finish.choose(self.skill,self.case),(2,1))
        self.assertEqual(finish.choose(finish.package('nearest'),self.case),(1,2))
        self.assertEqual(finish.drive(self.case['matrix'],(2,1)),995)
        self.assertEqual(finish.drive(self.case['matrix'],(1,2)),1080)

    def test_refusal(self):
        for field in ('no_windows','no_priority','matrix'):
            self.assertIsNone(finish.choose(self.skill,{**self.case,field:None}))
        self.assertIsNone(finish.choose(self.skill,{**self.case,'no_priority':False}))
        self.assertIsNone(finish.choose(self.skill,{**self.case,'next':'historical label'}))
        self.case['matrix'][1][2]=None
        self.assertIsNone(finish.choose(self.skill,self.case))

    def test_bounds_and_scope(self):
        for extra in [dict(max_stops=12),dict(objective='unsupported'),dict(program='code')]:
            with self.assertRaises(ValueError):
                finish.choose({**self.skill,**extra},self.case)
        with self.assertRaises(ValueError):
            finish.package('missing')
        self.case['matrix']=[[0]*7 for _ in range(7)]
        self.assertIsNone(finish.choose(self.skill,self.case))

    def test_portable(self):
        payload=json.loads((ROOT/'data/finish_skill.json').read_bytes())
        self.assertEqual(payload,self.skill)
        result=subprocess.run([sys.executable,'-I','-S','-B',str(ROOT/'heirloom/receive_finish.py')],
                              input=json.dumps([payload,[self.case,dict(self.case,no_windows=False)]]),
                              text=True,check=True,capture_output=True)
        self.assertEqual(json.loads(result.stdout),[[2,1],None])
