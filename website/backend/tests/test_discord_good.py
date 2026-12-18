"""Good things on Discord count, not message volume: a staff ✅ on a member's
bug report, answer, test report or translation; a help answer the asker
marks solved. Never for a self-reaction, a fresh account, a message still
young enough to be deleted, too many from the same person, or a member just
sanctioned."""

import unittest

from rift_site import applications as apps
from rift_site import discord_good as dg
from rift_site import team as tm

from helpers import Clock, TempDir, make_config

DAY = 86400
EPOCH = 1420070400000
CONF = {"good_channels": {"500": "bugs", "600": "help", "700": "translations"}}


def sid(ts):
    return str((int(ts * 1000) - EPOCH) << 22)


class FakeDiscord:
    guild = "1"

    def __init__(self):
        self.messages, self.reactions, self.threads, self.archived = {}, {}, [], {}
        self.calls = []

    def post(self, channel, author, at, ok_by=(), content="A long enough answer that explains the fix.", bot=False):
        mid = sid(at) if not self.messages.get(channel) else str(int(sid(at)) + len(self.messages[channel]))
        self.messages.setdefault(channel, []).append(
            {"id": mid, "channel_id": channel, "author": {"id": author, "bot": bot}, "content": content,
             "reactions": [{"emoji": {"name": "✅"}, "count": len(ok_by)}] if ok_by else []})
        self.reactions[mid] = [{"id": u} for u in ok_by]
        return mid

    def call(self, method, path, body=None, reason=None):
        self.calls.append(path)
        if path == "/guilds/1/threads/active":
            return 200, {"threads": self.threads}
        if "/threads/archived/public" in path:
            return 200, {"threads": self.archived.get(path.split("/")[2], []), "has_more": False}
        if "/reactions/" in path:
            return 200, self.reactions.get(path.split("/messages/")[1].split("/")[0], [])
        if "/messages?" in path:
            channel = path.split("/")[2]
            before = int(path.split("before=")[1].split("&")[0])
            older = [m for m in self.messages.get(channel, []) if int(m["id"]) < before]
            return 200, sorted(older, key=lambda m: -int(m["id"]))[:100]
        if "/messages/" in path:
            channel, mid = path.split("/")[2], path.split("/")[4]
            found = [m for m in self.messages.get(channel, []) if m["id"] == mid]
            return (200, found[0]) if found else (404, None)
        return 404, None


class GoodTests(unittest.TestCase):
    def setUp(self):
        self.tmpctx = TempDir()
        tmp = self.tmpctx.__enter__()
        self.clock = Clock()
        self.db = make_config(tmp).db_path
        self.store = apps.Store(self.db, self.clock)
        self.store.init()
        self.team = tm.Team(self.store, self.clock, ai=lambda a: None)
        self.team.init()
        for name, uid, role in (("helper", "11", "beta"), ("other", "22", "translator"),
                                ("mod", "90", "moderator"), ("boss", "91", "team")):
            self.team.add_member(name, name + "@example.org", role, "owner")
            with self.store._connect() as conn:
                conn.execute("UPDATE members SET discord_id = ?, probation = 0 WHERE discord = ?", (uid, name))
        self.discord = FakeDiscord()
        self.old = self.clock() - 2 * DAY
        self.asker = sid(self.clock() - 400 * DAY)          # an account a year old

    def tearDown(self):
        self.tmpctx.__exit__(None, None, None)

    def run_once(self):
        dg.scan(self.db, self.discord, CONF, self.clock, force=True)
        return dg.award(self.db, self.discord, self.clock)

    def score(self, name):
        return self.team.member(name)["score"]

    def test_bug_confirmed_by_staff(self):
        start = self.score("helper")
        mid = self.discord.post("500", "11", self.old, ok_by=["90"])
        self.assertEqual(self.run_once(), dg.POINTS["bugs"])
        self.assertEqual(self.run_once(), 0)                 # once per message
        self.assertEqual(self.score("helper"), start + dg.POINTS["bugs"])
        e = self.team.member("helper")["events"][0]
        self.assertEqual(e["kind"], "Discord: helpful")
        self.assertEqual(e["link"], "https://discord.com/channels/1/500/" + mid)
        self.assertIn("bug report confirmed by staff", e["reason"])
        self.assertIn("mod", e["reason"])

    def test_not_from_a_member_of_the_public_or_a_non_staff_reaction(self):
        self.discord.post("500", "11", self.old, ok_by=["22"])      # a translator is not staff
        self.discord.post("500", "999", self.old, ok_by=["90"])     # not a team member
        self.assertEqual(self.run_once(), 0)

    def test_staff_in_probation_does_not_count(self):
        with self.store._connect() as conn:
            conn.execute("UPDATE members SET probation = 1 WHERE discord = 'mod'")
        self.discord.post("500", "11", self.old, ok_by=["90"])
        self.assertEqual(self.run_once(), 0)

    def test_self_reaction_does_not_count(self):
        self.discord.post("500", "90", self.old, ok_by=["90"])
        self.assertEqual(self.run_once(), 0)

    def test_a_young_message_waits_a_day_so_a_deleted_one_never_counts(self):
        self.discord.post("500", "11", self.clock() - 3600, ok_by=["90"])
        self.assertEqual(self.run_once(), 0)
        self.discord.messages["500"] = []                     # deleted before the day passed
        self.clock.now += DAY
        self.assertEqual(self.run_once(), 0)

    def test_too_old_is_not_scanned(self):
        self.discord.post("500", "11", self.clock() - 9 * DAY, ok_by=["90"])
        self.assertEqual(self.run_once(), 0)

    def test_daily_cap_then_the_rest_the_next_day(self):
        for i in range(3):
            self.discord.post("500", "11", self.old + i, ok_by=["90", "91"][i % 2:i % 2 + 1])
        self.assertEqual(self.run_once(), 3)                  # 3 + 3 would pass DAY_MAX 4
        self.clock.now += DAY + 1
        self.assertEqual(dg.award(self.db, self.discord, self.clock), 3)

    def test_the_same_reactor_counts_three_times_a_week(self):
        for i in range(5):
            self.discord.post("700", "11", self.old + i, ok_by=["90"])
        total = 0
        for _ in range(4):
            total += self.run_once()
            self.clock.now += DAY + 1
        self.assertEqual(total, dg.PAIR_WEEK_MAX * dg.POINTS["translations"])

    def test_no_good_points_right_after_a_sanction(self):
        self.team.add_event("helper", -2, "Rule broken (warn): spam", "moderation", source="sanction:1#1")
        self.discord.post("500", "11", self.old, ok_by=["90"])
        self.assertEqual(self.run_once(), 0)

    def help_thread(self, owner):
        self.discord.threads = [{"id": "650", "parent_id": "600", "owner_id": owner}]

    def test_help_answer_marked_solved_by_the_asker(self):
        self.help_thread(self.asker)
        self.discord.post("650", self.asker, self.old - 60, content="How do I install Steam?")
        self.discord.post("650", "11", self.old, ok_by=[self.asker])
        self.assertEqual(self.run_once(), dg.SOLVED_POINTS)
        self.assertIn("marked solved by the person who asked", self.team.member("helper")["events"][0]["reason"])

    def test_one_solved_answer_per_thread(self):
        self.help_thread(self.asker)
        self.discord.post("650", "11", self.old, ok_by=[self.asker])
        self.discord.post("650", "22", self.old + 5, ok_by=[self.asker])
        self.assertEqual(self.run_once(), dg.SOLVED_POINTS)

    def test_a_fresh_account_cannot_mark_solved(self):
        fresh = sid(self.clock() - 3 * DAY)
        self.help_thread(fresh)
        self.discord.post("650", "11", self.old, ok_by=[fresh])
        self.assertEqual(self.run_once(), 0)

    def test_a_one_word_answer_is_not_help(self):
        self.help_thread(self.asker)
        self.discord.post("650", "11", self.old, ok_by=[self.asker], content="ok")
        self.assertEqual(self.run_once(), 0)

    def test_an_answer_the_bot_cannot_read_is_not_marked_solved(self):
        self.help_thread(self.asker)
        self.discord.post("650", "11", self.old, ok_by=[self.asker], content="")
        self.assertEqual(self.run_once(), 0)

    def test_the_same_asker_rewards_the_same_member_once_a_week(self):
        for n, thread in enumerate(("650", "652")):
            self.discord.threads.append({"id": thread, "parent_id": "600", "owner_id": self.asker})
            self.discord.post(thread, "11", self.old + n, ok_by=[self.asker])
        self.assertEqual(self.run_once(), dg.SOLVED_POINTS)

    def test_a_mark_removed_before_payment_pays_nothing(self):
        for i in range(3):
            self.discord.post("500", "11", self.old + i, ok_by=["90", "91", "90"][i:i + 1])
        self.assertEqual(self.run_once(), 3)              # the second waits for room
        self.discord.reactions = {}                        # the ✅ was taken off
        self.clock.now += DAY + 1
        self.assertEqual(dg.award(self.db, self.discord, self.clock), 0)

    def test_a_busy_channel_is_read_newest_first(self):
        for i in range(250):
            self.discord.post("500", "11", self.clock() - 6 * DAY + i)
        mid = self.discord.post("500", "11", self.old, ok_by=["90"])
        old_pages = dg.PAGES
        dg.PAGES = 1
        try:
            self.assertEqual(self.run_once(), dg.POINTS["bugs"])
        finally:
            dg.PAGES = old_pages

    def test_asker_cannot_reward_their_own_message(self):
        self.help_thread("11")
        self.discord.post("650", "11", self.old, ok_by=["11"])
        self.assertEqual(self.run_once(), 0)

    def test_archived_help_threads_are_read_too(self):
        self.discord.archived["600"] = [{"id": "651", "parent_id": "600", "owner_id": self.asker}]
        self.discord.post("651", "11", self.old, ok_by=[self.asker])
        self.assertEqual(self.run_once(), dg.SOLVED_POINTS)

    def test_scans_once_an_hour_without_force(self):
        dg.scan(self.db, self.discord, CONF, self.clock)
        n = len(self.discord.calls)
        dg.scan(self.db, self.discord, CONF, self.clock)
        self.assertEqual(len(self.discord.calls), n)
        self.clock.now += dg.SCAN_EVERY + 1
        dg.scan(self.db, self.discord, CONF, self.clock)
        self.assertGreater(len(self.discord.calls), n)

    def test_nothing_without_channels(self):
        self.assertEqual(dg.scan(self.db, self.discord, {}, self.clock, force=True), 0)
        self.assertEqual(self.discord.calls, [])

    def test_counts_half_after_a_removal_like_other_automatic_points(self):
        with self.store._connect() as conn:
            conn.execute("UPDATE members SET slow_until = ? WHERE discord = 'helper'", (self.clock() + 60 * DAY,))
        start = self.score("helper")
        self.discord.post("600", "11", self.old, ok_by=["90"])
        self.run_once()
        self.assertEqual(self.score("helper"), start + dg.POINTS["help"] // 2)

    def test_the_worker_runs_it(self):
        from rift_site import grants
        src = open(grants.__file__).read()
        self.assertIn("discord_good.scan", src)
        self.assertIn("discord_good.award", src)


if __name__ == "__main__":
    unittest.main()
