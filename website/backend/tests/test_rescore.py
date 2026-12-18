"""The new scale on the points already given: a dry run that shows old -> new
per member and writes nothing; applying it (only with the owner's go) adds one
clear Rebalance line per member, once."""

import unittest

from rift_site import applications as apps
from rift_site import rescore
from rift_site import team as tm

from helpers import Clock, TempDir, make_config

DAY = 86400


class RescoreTests(unittest.TestCase):
    def setUp(self):
        self.tmpctx = TempDir()
        tmp = self.tmpctx.__enter__()
        self.clock = Clock()
        self.db = make_config(tmp).db_path
        self.store = apps.Store(self.db, self.clock)
        self.store.init()
        self.team = tm.Team(self.store, self.clock, ai=lambda a: None)
        self.team.init()
        for name, gh in (("translator", "tr"), ("coder", "co"), ("talker", None)):
            self.team.add_member(name, name + "@example.org", "developer", "owner")
            with self.store._connect() as conn:
                conn.execute("UPDATE members SET github = ?, score = 40 WHERE discord = ?", (gh, name))
        ev = self.team.add_event
        for n in range(1, 5):                       # four small translation PRs, 2 points each
            ev("translator", 2, "GitHub: Merged GitHub contribution", "github", source="gh-pr:apps#%d" % n)
        ev("coder", 2, "GitHub: Merged GitHub contribution", "github", source="gh-pr:theme#3")
        ev("coder", 1, "GitHub: Approved", "github", source="gh-review:apps#1:co")
        for d in range(4):
            ev("talker", 1, "Discord: %d messages on 2026-12-0%d" % (60 + d, d + 1), "discord",
               source="discord:2026-12-0%d:5" % (d + 1))
        ev("talker", 1, "Discord: 250 messages on 2026-12-05", "discord", source="discord:2026-12-05:5")
        ev("talker", 3, "helped a lot", "staff:owner")
        self.prs = {"apps#%d" % n: {"author": "tr", "points": p, "reviews": {}, "reverted": False}
                    for n, p in ((1, 2), (2, 2), (3, 2), (4, 1))}
        self.prs["apps#1"]["reviews"] = {"co": 0}
        self.prs["theme#3"] = {"author": "co", "points": 6, "reviews": {}, "reverted": False}

    def tearDown(self):
        self.tmpctx.__exit__(None, None, None)

    def rows(self):
        return {r["discord"]: r for r in rescore.plan(self.db, self.prs)}

    def test_dry_run_shows_old_and_new_and_writes_nothing(self):
        with self.store._connect() as conn:
            before = conn.execute("SELECT COUNT(*), SUM(score) FROM member_events, members").fetchone()
        rows = self.rows()
        self.assertEqual((rows["translator"]["old"], rows["translator"]["new"]), (48, 47))
        self.assertEqual((rows["coder"]["old"], rows["coder"]["new"]), (43, 46))
        # 60-63 messages are worth nothing now, 250 messages is 1 point
        self.assertEqual((rows["talker"]["old"], rows["talker"]["new"]), (48, 44))
        with self.store._connect() as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*), SUM(score) FROM member_events, members").fetchone(),
                             before)

    def test_staff_points_and_unknown_prs_are_kept(self):
        rows = rescore.plan(self.db, {})
        self.assertEqual({r["discord"]: r["new"] - r["old"] for r in rows}["translator"], 0)
        changes = {c[0] for c in self.rows()["talker"]["changes"]}
        self.assertNotIn(None, changes)

    def test_volume_week_cap(self):
        ev = self.team.add_event
        for d in range(6, 10):
            ev("talker", 1, "Discord: 300 messages on 2026-12-0%d" % d, "discord", source="discord:2026-12-0%d:5" % d)
        self.assertEqual(self.rows()["talker"]["new"], 44 + 1)   # 5 busy days in a row, 2 a week at most

    def test_frozen_score_is_not_moved(self):
        with self.store._connect() as conn:
            conn.execute("UPDATE members SET frozen = 1 WHERE discord = 'coder'")
        r = self.rows()["coder"]
        self.assertEqual(r["new"], r["old"])
        self.assertTrue(r["frozen"])

    def test_apply_once_with_one_line_per_member(self):
        rows = rescore.plan(self.db, self.prs)
        self.assertEqual(rescore.apply(self.db, rows, self.clock), 3)
        self.assertEqual(rescore.apply(self.db, rescore.plan(self.db, self.prs), self.clock), 0)
        m = self.team.member("coder")
        self.assertEqual(m["score"], 46)
        self.assertEqual(m["events"][0]["kind"], "Rebalance")
        self.assertIn("43 -> 46", m["events"][0]["reason"])

    def test_reverted_and_new_scale_prs_are_left_to_the_worker(self):
        self.team.github_event("co", 0, "x", "gh-revert:theme#3")       # the worker already took it back
        self.prs["apps#2"]["merged_at"] = "2026-12-12T00:00:00Z"         # paid by the new scale already
        self.prs["apps#2"]["points"] = 0
        rows = self.rows()
        self.assertNotIn("PR theme#3", [c[0] for c in rows["coder"]["changes"]])
        self.assertNotIn("PR apps#2", [c[0] for c in rows["translator"]["changes"]])

    def test_report_table(self):
        text = rescore.table(rescore.plan(self.db, self.prs))
        self.assertIn("coder", text)
        self.assertIn("43 -> 46", text)

    def test_admin_command_is_a_dry_run_by_default(self):
        import contextlib, io, json, os
        from rift_site import admin
        prs = os.path.join(os.path.dirname(self.db), "prs.json")
        with open(prs, "w") as f:
            json.dump(self.prs, f)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(admin.main(["--db", self.db, "team", "rescore", "--prs", prs]), 0)
        self.assertIn("43 -> 46", out.getvalue())
        self.assertIn("dry run", out.getvalue())
        self.assertEqual(self.team.member("coder")["score"], 43)


if __name__ == "__main__":
    unittest.main()
