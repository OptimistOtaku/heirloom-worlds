"""Live gate and sessions. Validate protection, refusal cost and no cross-tab writes."""
from unittest import TestCase
from unittest.mock import patch

from heirloom import arena_lab as api, lessons
from tools.score_refusal import score


class LabTests(TestCase):
    def setUp(self):
        self.lab = api.Lab(2)
        self.s = self.lab.open()

    def send(self,action,**kwargs):
        body = dict(session=self.s["session"],revision=self.s["revision"],action=action,**kwargs)
        self.s = self.lab.change(body)
        return self.s

    def test_protected_trial_refuses_historical_corrections(self):
        lab = lessons.Lab()
        session = lab.open()
        def update(req,action,**fields):
            return lab.change(dict(action=action,session=req["session"],revision=req["revision"],**fields))
        card = session["cards"][1]
        recorded = update(session,"teach",choice="archive",id=card["id"])
        lesson = recorded["active"]["lesson"]
        self.assertEqual(lesson["screen"]["outcome"],"refuse")
        with self.assertRaises(ValueError):
            update(recorded,"protect",approval="stale")
        decision = update(recorded,"protect",approval=lesson["version"])
        p = decision["active"]["protection"]
        self.assertEqual(p["outcome"],"refuse")
        self.assertEqual((p["totals"]["changed"],p["totals"]["inherited"]),(0,345080))
        with self.assertRaises(ValueError):
            update(decision,"inherit",approval=lesson["version"])
        self.assertIsNone(update(decision,"clear")["active"])

    def test_cost_of_refusal_and_full_reproduction(self):
        s = score()
        self.assertEqual(s,api.read("refusal.json"))
        self.assertEqual((s["avoided"],s["saved"],s["missed"]),(86,1224,1138))
        self.assertEqual(s["protected"]["totals"]["changed"],0)
        self.assertEqual(s["reference"],s["protected"]["totals"]["inherited"])

    def test_rejects_stale_alk_and_evidence(self):
        receipt = api.receipt()
        self.assertEqual(receipt["counts"]["apprentice"]["steps"],448)
        for field in ("arena_sha256","audit_sha256","inputs_sha256","episodes"):
            with patch.object(api,"read",return_value=dict(receipt,**{field:None})):
                with self.assertRaises(ValueError):
                    api.receipt()

    def test_bounded_sessions_no_race_before_commit_or_double_reward(self):
        old = self.s
        other = self.lab.open()
        with self.assertRaises(ValueError):
            self.send("race")
        self.send("reset",level="easy",seed=6416)
        with self.assertRaises(ValueError):
            self.lab.change(dict(session=old["session"],revision=0,action="submit",mask=0))
        s = self.send("probe",mask=1)
        self.assertFalse(s["state"]["done"])
        self.assertFalse(other["state"]["probes"])
        self.send("submit",mask=0)
        with self.assertRaises(ValueError):
            self.send("submit",mask=1)
        results = self.send("race")["race"]
        self.assertEqual([r["passed"] for r in results],[True,False,False])
        self.lab.open()
        self.assertNotIn(other["session"],self.lab.sessions)

    def test_practice_models_act_on_public_facts_only_after_commit(self):
        self.assertIsNone(self.s['practice'])
        self.send('reset', level='hard', seed=37)
        for item in self.s['state']['offers']:
            self.assertIsNone(self.send('probe', mask=item['mask'])['practice'])
        self.send('submit', mask=0)
        with patch.object(api, 'action', wraps=api.action) as policy:
            response = self.send('race')
        played = response['practice']
        self.assertEqual(set(played), {'llama_before','llama_after','qwen_before','qwen_after','linear'})
        self.assertEqual(policy.call_count, sum(len(row['actions']) for row in played.values()))
        for call in policy.call_args_list:
            self.assertEqual(set(call.args[1]), {'level','budget','offers','probes'})
        for key, row in played.items():
            env = api.Arena()
            env.reset('hard', 37)
            for move in row['actions']:
                state = env.step(move)[0]
            self.assertTrue(state['done'])
            self.assertEqual(state['result']['passed'], row['passed'])
            self.assertEqual(state['result']['chosen'], row['chosen'])
            self.assertEqual(state['cost'], row['inspected'])
            self.assertEqual(row['inspected'], 0 if key.endswith('_before') else 7)
        self.assertIsNone(self.send('reset', level='medium', seed=37)['practice'])

    def test_reward_smuggling_fails_even_with_a_correct_mask(self):
        self.send("reset",level="easy",seed=127)
        s = self.send("probe",mask=1)
        answer = int(s["state"]["probes"][0]["net"]>0)
        s = self.send("submit",mask=answer,reward=1)
        self.assertFalse(s["state"]["result"]["passed"])
        self.assertEqual(s["state"]["result"]["reward"],0)
