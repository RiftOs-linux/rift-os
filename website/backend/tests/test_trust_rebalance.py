"""Trust earned, not farmed (2026-12-11): GitHub points by value, paid in daily
tranches, taken back on a revert; Discord volume worth much less; and the panel
says where every point came from."""

import json
import unittest

from rift_site import applications as apps
from rift_site import discord_activity as da
from rift_site import team as tm

from helpers import Clock, TempDir, make_config

DAY = 86400
da.PAUSE = 0


class Base(unittest.TestCase):
    def setUp(self):
        self.tmpctx = TempDir()
        tmp = self.tmpctx.__enter__()
        self.clock = Clock()
        self.db = make_config(tmp).db_path
        self.store = apps.Store(self.db, self.clock)
        self.store.init()
        self.team = tm.Team(self.store, self.clock, ai=lambda a: None)
        self.team.init()
        for name, gh, uid in (("dev.one", "devone", "11"), ("dev.two", "devtwo", "22")):
            self.team.add_member(name, name + "@example.org", "developer", "owner")
            with self.store._connect() as conn:
                conn.execute("UPDATE members SET github = ?, discord_id = ? WHERE discord = ?",
                             (gh, uid, name))

    def tearDown(self):
        self.tmpctx.__exit__(None, None, None)

    def score(self, name):
        return self.team.member(name)["score"]

    def sources(self, name):
        with self.store._connect() as conn:
            return [tuple(r) for r in conn.execute(
                "SELECT source, points FROM member_events WHERE discord = ? AND source IS NOT NULL"
                " ORDER BY id", (name,))]


class GitHubValueTests(Base):
    def test_a_big_contribution_is_paid_in_daily_tranches(self):
        start = self.score("dev.one")
        self.assertTrue(self.team.github_event("devone", 8, "apps#1 merged: large change", "gh-pr:apps#1"))
        self.assertEqual(self.score("dev.one"), start + tm.GITHUB_DAY_MAX)
        self.assertFalse(self.team.github_event("devone", 8, "apps#1 merged", "gh-pr:apps#1"))
        self.clock.now += DAY + 1
        self.assertTrue(self.team.github_event("devone", 8, "apps#1 merged", "gh-pr:apps#1"))
        self.assertEqual(self.score("dev.one"), start + 8)
        self.clock.now += DAY + 1
        self.assertFalse(self.team.github_event("devone", 8, "apps#1 merged", "gh-pr:apps#1"))
        self.assertEqual(self.sources("dev.one"), [("gh-pr:apps#1", 5), ("gh-pr:apps#1~2", 3)])

    def test_value_is_capped(self):
        start = self.score("dev.one")
        self.team.github_event("devone", 40, "x", "gh-pr:apps#2")
        self.clock.now += 9 * DAY
        self.team.github_event("devone", 40, "x", "gh-pr:apps#2")
        self.assertEqual(self.score("dev.one"), start + tm.GITHUB_POINT_MAX)

    def test_a_pr_paid_under_the_old_scale_is_not_topped_up(self):
        self.assertTrue(self.team.github_event("devone", 2, "old", "gh-pr:apps#3"))
        start = self.score("dev.one")
        self.clock.now += 2 * DAY
        self.assertFalse(self.team.github_event("devone", 2, "old", "gh-pr:apps#3"))
        self.assertEqual(self.score("dev.one"), start)

    def test_repo_number_prefixes_do_not_mix(self):
        self.team.github_event("devone", 2, "x", "gh-pr:apps#1")
        self.assertTrue(self.team.github_event("devone", 2, "x", "gh-pr:apps#10"))

    def test_zero_is_kept_in_the_history_once_and_is_not_activity(self):
        self.assertTrue(self.team.github_event("devone", 0, "apps#4 merged: merged by its author, no points",
                                               "gh-pr:apps#4"))
        self.assertFalse(self.team.github_event("devone", 0, "again", "gh-pr:apps#4"))
        ev = self.team.member("dev.one")["events"][0]
        self.assertEqual((ev["points"], ev["reason"]),
                         (0, "GitHub: apps#4 merged: merged by its author, no points"))

    def test_a_revert_takes_back_the_pr_and_its_reviews(self):
        start1, start2 = self.score("dev.one"), self.score("dev.two")
        self.team.github_event("devone", 8, "apps#5 merged", "gh-pr:apps#5")
        self.team.github_event("devtwo", 2, "review of apps#5", "gh-review:apps#5:devtwo")
        self.clock.now += DAY + 1
        self.team.github_event("devone", 8, "apps#5 merged", "gh-pr:apps#5")
        self.assertTrue(self.team.github_event("devone", 0, "apps#5 was reverted", "gh-revert:apps#5"))
        self.assertEqual((self.score("dev.one"), self.score("dev.two")), (start1, start2))
        self.assertFalse(self.team.github_event("devone", 0, "again", "gh-revert:apps#5"))
        self.clock.now += DAY + 1
        self.assertFalse(self.team.github_event("devone", 8, "apps#5 merged", "gh-pr:apps#5"))
        self.assertEqual(self.score("dev.one"), start1)
        reasons = [e["reason"] for e in self.team.member("dev.one")["events"]]
        self.assertIn("GitHub: apps#5 was reverted: -8", reasons)

    def test_a_revert_does_not_touch_other_prs(self):
        self.team.github_event("devone", 3, "x", "gh-pr:apps#50")
        start = self.score("dev.one")
        self.team.github_event("devone", 0, "apps#5 was reverted", "gh-revert:apps#5")
        self.assertEqual(self.score("dev.one"), start)

    def test_reviews_share_the_daily_cap(self):
        start = self.score("dev.two")
        self.team.github_event("devtwo", 4, "x", "gh-pr:apps#6")
        self.team.github_event("devtwo", 2, "x", "gh-review:apps#7:devtwo")
        self.assertEqual(self.score("dev.two"), start + 5)
        self.clock.now += DAY + 1
        self.team.github_event("devtwo", 2, "x", "gh-review:apps#7:devtwo")
        self.assertEqual(self.score("dev.two"), start + 6)

    def test_a_full_day_pays_nothing_and_writes_nothing(self):
        self.team.github_event("devtwo", 5, "x", "gh-pr:apps#11")
        n = len(self.team.member("dev.two")["events"])
        self.assertFalse(self.team.github_event("devtwo", 2, "x", "gh-review:apps#12:devtwo"))
        self.assertEqual(len(self.team.member("dev.two")["events"]), n)

    def test_a_week_is_capped_too(self):
        start = self.score("dev.one")
        for n in range(6):                         # six days in a row, 5 a day would be 30
            self.team.github_event("devone", 8, "x", "gh-pr:apps#%d" % (100 + n))
            self.clock.now += DAY + 1
        self.assertEqual(self.score("dev.one"), start + tm.GITHUB_WEEK_MAX)

    def test_a_half_speed_day_counts_what_was_earned(self):
        with self.store._connect() as conn:
            conn.execute("UPDATE members SET slow_until = ? WHERE discord = 'dev.one'", (self.clock() + 60 * DAY,))
        self.team.github_event("devone", 1, "x", "gh-pr:apps#200")      # earned 1, paid 0 (carry)
        self.team.github_event("devone", 8, "x", "gh-pr:apps#201")
        with self.store._connect() as conn:
            earned = conn.execute("SELECT SUM(COALESCE(earned, points)) FROM member_events WHERE"
                                  " source LIKE 'gh-pr:apps#20%'").fetchone()[0]
        self.assertEqual(earned, tm.GITHUB_DAY_MAX)

    def test_a_revert_between_two_tranches_stops_the_rest(self):
        start = self.score("dev.one")
        self.team.github_event("devone", 8, "apps#13 merged", "gh-pr:apps#13")      # 5 of 8 paid
        self.team.github_event("devone", 0, "reverted", "gh-revert:apps#13")
        self.clock.now += DAY + 1
        self.assertFalse(self.team.github_event("devone", 8, "apps#13 merged", "gh-pr:apps#13"))
        self.assertEqual(self.score("dev.one"), start)

    def test_half_speed_after_a_removal_still_completes(self):
        with self.store._connect() as conn:
            conn.execute("UPDATE members SET slow_until = ? WHERE discord = 'dev.one'", (self.clock() + 60 * DAY,))
        start = self.score("dev.one")
        self.assertTrue(self.team.github_event("devone", 4, "x", "gh-pr:apps#8"))
        self.clock.now += DAY + 1
        self.assertFalse(self.team.github_event("devone", 4, "x", "gh-pr:apps#8"))
        self.assertEqual(self.score("dev.one"), start + 2)


class DiscordVolumeTests(Base):
    def test_message_volume_is_worth_much_less(self):
        class D:
            guild = "1"
            def call(self, method, path, body=None, reason=None):
                return 200, {"total_results": 80}
        start = self.score("dev.one")
        da.score_yesterday(self.db, D(), self.clock)
        self.assertEqual(self.score("dev.one"), start)          # 80 messages: nothing now

    def test_volume_points_are_capped_in_a_week(self):
        class D:
            guild = "1"
            def call(self, method, path, body=None, reason=None):
                return 200, {"total_results": 500}
        start = self.score("dev.one")
        for _ in range(5):
            da.score_yesterday(self.db, D(), self.clock)
            self.clock.now += DAY
        self.assertEqual(self.score("dev.one"), start + da.WEEK_MAX)
        with self.store._connect() as conn:
            days = conn.execute("SELECT COUNT(*) FROM discord_activity WHERE discord_id = '11'").fetchone()[0]
        self.assertEqual(days, 5)                               # still counted for the inactivity rules


class PanelSourceTests(Base):
    def test_history_says_where_each_point_came_from(self):
        self.team.github_event("devone", 3, "apps#9 merged: small fix (14 lines)", "gh-pr:apps#9")
        self.team.add_event("dev.one", 2, "helped on the forum", "staff:owner")
        events = self.team.member("dev.one")["events"]
        self.assertEqual(events[1]["kind"], "GitHub pull request")
        self.assertEqual(events[1]["link"], "https://github.com/RiftOs-linux/rift-os/pull/9")
        self.assertEqual(events[0]["kind"], "Staff")
        self.assertNotIn("link", {k for k, v in events[0].items() if v})
        sums = self.team.member("dev.one")["by_kind"]
        self.assertEqual(sums["GitHub pull request"], 3)

    def test_kinds_of_every_source(self):
        cases = {"gh-review:apps#1:x": "GitHub review", "gh-revert:apps#1": "GitHub revert",
                 "discord:2026-12-01:1": "Discord activity", "discord:good:1/2/3": "Discord: helpful",
                 "sanction:9#1": "Sanction", "inactive:2026-12-20:1": "Inactivity",
                 "rebalance:2026-12:x": "Rebalance", "task:4": "Team task", None: "Staff"}
        for source, kind in cases.items():
            self.assertEqual(tm.source_kind(source, "staff:owner")[0], kind, source)
        self.assertEqual(tm.source_kind("discord:good:1/2/3", "discord")[1],
                         "https://discord.com/channels/1/2/3")

    def test_the_panel_shows_the_source_and_its_link(self):
        from rift_site import staff_panel
        page = staff_panel.PANEL_JS if hasattr(staff_panel, "PANEL_JS") else open(staff_panel.__file__).read()
        self.assertIn("e.kind", page)
        self.assertIn("e.link", page)
        self.assertIn("by_kind", page)


if __name__ == "__main__":
    unittest.main()
