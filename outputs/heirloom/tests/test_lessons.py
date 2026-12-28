"""Validate live session behavior using only choices present on real training routes."""
from concurrent.futures import ThreadPoolExecutor
from unittest import TestCase
from unittest.mock import patch

from heirloom import lessons
from heirloom.world import DATA,load
from tools.replay_lesson import replay


class Lessons(TestCase):
    def setUp(self):
        self.lab = lessons.Lab(3)
        self.s = self.lab.open()

    def change(self,action,**kwargs):
        self.s = self.lab.change(dict(session=self.s["session"],revision=self.s["revision"],
                                      action=action,**kwargs))
        return self.s["active"]

    def test_teaching_queue_is_blind_and_separate_from_archive(self):
        self.assertEqual(len(self.s["cards"]),10)
        self.assertEqual(self.s["available"],10654)
        ids = set()
        s = lessons.study()
        for page in range(s.pages):
            for c in s.deck(page):
                pub = s.public(c)
                self.assertNotIn("actual",pub)
                self.assertNotIn("flags",pub)
                self.assertNotEqual(pub["alternative"]["code"],pub["proposal"]["code"])
                ids.add(pub["id"])
        self.assertEqual(len(ids),10654)
        self.change("page",page=self.s["pages"]-1)
        self.assertEqual(len(self.s["cards"]),4)
        with self.assertRaises(ValueError):
            self.change("page",page=True)
        with self.assertRaises(ValueError):
            self.change("page",page=self.s["pages"])
        self.change("page",page=0)
        card = next(c for c in s.deck(0) if c["actual"] not in
                    (c["proposal"]["code"],c["alternative"]["code"]))
        a = self.change("teach",id=card["id"],choice="archive")
        self.assertEqual(a["phase"],"outside")
        self.assertIsNone(a["lesson"])

    def test_review_requires_consent_and_cannot_rewrite_history(self):
        c = self.s["cards"][0]
        for fields in ({},{"consent":1},{"consent":True,"actual":c["proposal"]["code"]}):
            with self.assertRaises(ValueError):
                self.change("teach",id=c["id"],choice=c["proposal"]["code"],**fields)
        a = self.change("teach",id=c["id"],choice=c["proposal"]["code"],consent=True)
        self.assertEqual(a["source"],"review")
        self.assertNotEqual(a["choice"],a["actual"])
        self.assertEqual(a["phase"],"confirmed")
        self.change("clear")
        self.assertIsNone(self.lab.sessions[self.s["session"]][-1])
        a = self.change("teach",id=c["id"],choice="defer")
        self.assertEqual(a["phase"],"deferred")
        self.assertIsNone(a["lesson"])

    def test_review_cue_restricts_learned_rule(self):
        c = self.s["cards"][0]
        for cue in (-1,False,len(c["clues"])):
            with self.assertRaises(ValueError):
                self.change("teach",id=c["id"],choice="archive",cue=cue)
        a = self.change("teach",id=c["id"],choice=c["alternative"]["code"],consent=True,cue=1)
        self.assertIn(c["clues"][1],a["lesson"]["conditions"])
        self.assertEqual(a["source"],"review")
        self.assertNotEqual(a["lesson"]["version"],"a57ba6734591ae60")

    def test_rejection_and_discard_cannot_transfer(self):
        c = self.s["cards"][3]
        a = self.change("teach",id=c["id"],choice="archive")
        self.assertEqual(a["phase"],"blocked")
        self.assertTrue(a["lesson"]["reasons"])
        with self.assertRaises(ValueError):
            self.change("inherit",approval=a["lesson"]["version"])
        with self.assertRaises(ValueError):
            s = lessons.study()
            s.inherit(s.teacher.packet([a["lesson"]["rule"]]))
        self.assertIsNone(self.change("discard")["lesson"])
        with self.assertRaises(ValueError):
            self.change("revoke")

    def test_approval_update_regression_reversal_and_isolation(self):
        other = self.lab.open()
        for c,delta in zip(self.s["cards"],(-68,33,-37)):
            a = self.change("teach",id=c["id"],choice="archive")
            self.assertEqual(a["phase"],"validated")
            with self.assertRaises(ValueError):
                self.change("inherit",approval=self.s["report"]["version"])
            trial = self.change("inherit",approval=a["lesson"]["version"])["trial"]
            self.assertEqual(trial["totals"]["inherited"]-345080,delta)
            self.assertEqual(trial["status"],"regressed" if delta<0 else "research_only")
            self.assertEqual(set(trial["packet"]),{"version","format","schema","base_version","rules"})
            self.assertEqual([e["kind"] for e in trial["examples"]],["gain","loss","other"])
            self.assertTrue(all(e["selected"]==e["alternative"] for e in trial["examples"]))
            result = self.change("revoke")["trial"]
            self.assertTrue(result["restored"])
            self.assertEqual(result["totals"]["restored"],430179)
            self.assertTrue(all(e["selected"]==e["base"] for e in result["examples"]))
            self.change("clear")
        self.assertIsNone(self.lab.sessions[other["session"]][-1])
        self.assertEqual(self.s["report"]["status"],"regressed")

    def test_stale_concurrent_and_expired_controls(self):
        def send(_):
            try:
                self.lab.change(dict(session=self.s["session"],revision=0,action="teach",
                                     id=self.s["cards"][0]["id"],choice="defer"))
                return True
            except ValueError:
                return False
        with ThreadPoolExecutor(2) as pool:
            self.assertEqual(sum(pool.map(send,range(2))),1)
        with patch.object(lessons,"monotonic",return_value=lessons.monotonic()+1801):
            self.lab.open()
            self.assertNotIn(self.s["session"],self.lab.sessions)

    def test_portable_exam_and_receipt_binding(self):
        self.assertEqual(replay(DATA/"lesson_skill.json")["totals"],load("lesson_receipt.json")["counts"])
        with patch.object(lessons,"load",return_value=dict(load("lesson_receipt.json"),lessons_sha256="stale")):
            with self.assertRaises(ValueError):
                lessons.Study()
