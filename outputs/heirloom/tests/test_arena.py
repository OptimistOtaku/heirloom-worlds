"""Check behavior on fresh samples of the local ledger and through the judge protocol."""
import json
from pathlib import Path
import subprocess
import sys
from unittest import TestCase

from heirloom.arena import Arena, LEVELS, act, ledger, race

CLI = str(Path(__file__).resolve().parents[1]/"tools/play_arena.py")


class ArenaTests(TestCase):
    def test_underlying_ledger_reproduces_all_disjoint_effects(self):
        rules,rows = ledger()
        self.assertEqual([r["example"] for r in rules],[1,2,3])
        self.assertEqual(len(rows),3052)
        effects = [v for row in rows for mask,v in row]
        self.assertEqual([effects.count(i) for i in (1,-1,0)],[1138,1224,546])
        for rule,expected in enumerate((-68,33,-37)):
            self.assertEqual(sum(d for row in rows for m,d in row if m&(1<<rule)),expected)

    def test_cohorts_are_disjoint_repeatable_and_judge_restrictable(self):
        env = Arena(range(100,333))
        first = env.reset("hard",91473)
        ids = [i for g in env._groups for i in g]
        self.assertEqual(len(ids),len(set(ids)))
        self.assertTrue(set(ids)<=set(range(100,333)))
        self.assertEqual(first,env.reset("hard",91473))
        self.assertEqual(ids,[i for g in env._groups for i in g])
        for bad in ([0,0,1],[1,2,False],[1,2,3052],[]):
            with self.assertRaises(ValueError):
                Arena(bad)
        for arg in (-1,True,1e2,1000000):
            with self.assertRaises(ValueError):
                env.reset("easy",arg)

    def test_probe_once_full_audit_and_no_reward_injection(self):
        for invalid in (None,[],{},{"action":"probe","mask":True},{"action":"probe","mask":0},
                        {"action":"probe","mask":-1},{"action":"probe","mask":8},
                        {"action":"submit","mask":0},{"action":"submit","mask":1,"reward":1}):
            env = Arena()
            env.reset()
            state,reward,done,_ = env.step(invalid)
            self.assertEqual((done,reward,state["result"]["passed"]),(True,0,False))
            with self.assertRaises(ValueError):
                env.step({"action":"submit","mask":0})
        env = Arena()
        env.reset()
        env.step({"action":"probe","mask":1})
        self.assertTrue(env.step({"action":"probe","mask":1})[2])

    def test_controls_and_constant_policies_across_unpublished_seeds(self):
        for level in LEVELS:
            optimal = set()
            for seed in range(1100,1150):
                outcomes = race(level,seed)
                self.assertEqual([r["reward"] for r in outcomes],[1.,0.,0.])
                optimal.add(outcomes[0]["chosen"])
            self.assertIn(0,optimal)
            self.assertGreater(len(optimal),1)

    def test_no_credit_for_wrong_or_modified_answer_after_valid_probes(self):
        for seed in range(10):
            env = Arena()
            obs = env.reset("hard",seed)
            while obs["budget"]:
                obs,_,_,_ = env.step(act("apprentice",obs))
            valid = act("apprentice",obs)["mask"]
            obs["probes"].clear()
            obs["offers"].clear()
            obs["result"] = {"passed":True}
            result,reward,done,_ = env.step({"action":"submit","mask":(valid+1)%8})
            self.assertEqual(result["result"]["optimal"],valid)
            self.assertEqual((reward,done),(0,True))
            self.assertEqual(len(result["probes"]),7)

    def test_pipe_protocol_and_invalid_frames(self):
        cmd = [sys.executable,"-I","-S","-B",CLI,"--level","easy","--seed","9072"]
        one = race("easy",9072)[0]["chosen"]
        for raw,passed in [(b"",False),(b"{}\n",False),(b"x"*600+b"\n",False),
                           (b'{"action":"probe","mask":1,"mask":1}\n',False),
                           (b'{"action":"probe","mask":1}\n'+json.dumps({"action":"submit","mask":one}).encode()+b"\n",True)]:
            output = subprocess.run(cmd,input=raw,capture_output=True,timeout=8,check=True)
            states = [json.loads(s) for s in output.stdout.splitlines()]
            self.assertIsNone(states[0]["result"])
            self.assertEqual(states[-1]["result"]["passed"],passed)
