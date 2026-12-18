"""Tasks offered to team members by skill: the staff writes a task, it is
offered to the members whose role fits, the first one who accepts takes it,
and a task marked done adds its points to the Trust Score."""

import unittest

from rift_site import applications as apps
from rift_site import tasks as tk
from rift_site import team as tm

from helpers import Clock, TempDir, make_config


class TaskTests(unittest.TestCase):
    def setUp(self):
        self.tmpctx = TempDir()
        self.tmp = self.tmpctx.__enter__()
        self.clock = Clock()
        config = make_config(self.tmp)
        self.store = apps.Store(config.db_path, self.clock)
        self.store.init()
        self.team = tm.Team(self.store, self.clock, ai=lambda a: None)
        self.team.init()
        self.tasks = tk.Tasks(self.team)
        self.tasks.init()
        for name, role in (("dev.one", "developer"), ("dev.two", "developer"),
                           ("tr.one", "translator")):
            self.assertTrue(self.team.add_member(name, name.replace(".", "") + "@example.org",
                                                 role, "owner"))

    def tearDown(self):
        self.tmpctx.__exit__(None, None, None)

    def offer_tokens(self, task_id):
        """the raw tokens, as the Discord message would carry them"""
        with self.store._connect() as conn:
            return {r["discord"]: r["secret"] for r in conn.execute(
                "SELECT discord, secret FROM task_offers WHERE task_id = ?", (task_id,))}

    def task(self, **over):
        fields = {"title": "Translate the Store page", "details": "About 40 strings.",
                  "skill": "developer", "points": 5}
        fields.update(over)
        return self.tasks.create(by="owner", **fields)

    def test_bad_tasks_are_refused(self):
        for over in ({"title": "x"}, {"skill": "pilot"}, {"points": 0}, {"points": 999},
                     {"details": "y" * 3000}):
            with self.subTest(over), self.assertRaises(ValueError):
                self.task(**over)

    def test_offer_goes_to_the_members_with_the_skill_only(self):
        tid = self.task()
        self.assertEqual(sorted(self.tasks.offer(tid, "owner")), ["dev.one", "dev.two"])
        with self.store._connect() as conn:
            notices = [tuple(r) for r in conn.execute(
                "SELECT discord, value FROM grants WHERE kind = 'notice' AND value LIKE 'task:%'")]
        self.assertEqual(sorted(n[0] for n in notices), ["dev.one", "dev.two"])
        # offering again adds nobody twice
        self.assertEqual(self.tasks.offer(tid, "owner"), [])

    def test_opening_the_link_changes_nothing(self):
        tid = self.task()
        self.tasks.offer(tid, "owner")
        token = self.offer_tokens(tid)["dev.one"]
        state, task, _ = self.tasks.check(token)
        self.assertEqual(state, "offered")
        self.assertEqual(task["title"], "Translate the Store page")
        self.assertEqual(self.tasks.get(tid)["state"], "open")

    def test_first_accept_takes_the_task_and_closes_the_other_offers(self):
        tid = self.task()
        self.tasks.offer(tid, "owner")
        tokens = self.offer_tokens(tid)
        self.assertEqual(self.tasks.answer(tokens["dev.two"], True)[0], "accepted")
        t = self.tasks.get(tid)
        self.assertEqual((t["state"], t["assignee"]), ("taken", "dev.two"))
        self.assertEqual(self.tasks.answer(tokens["dev.one"], True)[0], "taken")
        self.assertEqual(self.tasks.get(tid)["assignee"], "dev.two")

    def test_decline_keeps_the_task_open_and_is_final(self):
        tid = self.task()
        self.tasks.offer(tid, "owner")
        token = self.offer_tokens(tid)["dev.one"]
        self.assertEqual(self.tasks.answer(token, False)[0], "declined")
        self.assertEqual(self.tasks.get(tid)["state"], "open")
        self.assertEqual(self.tasks.answer(token, True)[0], "declined")

    def test_unknown_or_malformed_tokens(self):
        for bad in (None, "", "short", "A" * 43):
            self.assertEqual(self.tasks.check(bad)[0], "invalid")
            self.assertEqual(self.tasks.answer(bad, True)[0], "invalid")

    def test_done_adds_the_points_once(self):
        tid = self.task(points=7)
        self.tasks.offer(tid, "owner")
        self.tasks.answer(self.offer_tokens(tid)["dev.one"], True)
        before = self.team.member("dev.one")["score"]
        self.assertTrue(self.tasks.set_state(tid, "done", "owner"))
        self.assertEqual(self.team.member("dev.one")["score"], before + 7)
        self.assertFalse(self.tasks.set_state(tid, "done", "owner"))
        self.assertEqual(self.team.member("dev.one")["score"], before + 7)

    def test_done_needs_someone_who_took_it(self):
        tid = self.task()
        self.assertFalse(self.tasks.set_state(tid, "done", "owner"))
        self.assertTrue(self.tasks.set_state(tid, "closed", "owner"))
        self.tasks.offer(tid, "owner")
        self.assertEqual(self.offer_tokens(tid), {})

    def test_revoked_members_get_no_offer(self):
        self.team.revoke("dev.two", "owner")
        tid = self.task()
        self.assertEqual(self.tasks.offer(tid, "owner"), ["dev.one"])

    def test_the_raw_token_is_dropped_once_sent(self):
        tid = self.task()
        self.tasks.offer(tid, "owner")
        offer = self.tasks.offer_for_notice("task:%d" % self.tasks.offers(tid)[0]["id"])
        self.assertTrue(offer["link"].startswith("https://www.rift.example/api/team/task?t="))
        self.tasks.forget_secret(offer["id"])
        with self.store._connect() as conn:
            self.assertIsNone(conn.execute("SELECT secret FROM task_offers WHERE id = ?",
                                           (offer["id"],)).fetchone()[0])


if __name__ == "__main__":
    unittest.main()
