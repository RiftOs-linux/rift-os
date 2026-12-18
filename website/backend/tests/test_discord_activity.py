"""Discord activity raises the Trust Score by itself, once per member and per day,
and the team sees the scores on Discord, highest first."""

import json
import unittest

from rift_site import applications as apps
from rift_site import discord_activity as da
from rift_site import team as tm

from helpers import Clock, TempDir, make_config

DAY = 86400
da.PAUSE = 0


class FakeDiscord:
    guild = "1"

    def __init__(self, counts, status=200):
        self.counts, self.status, self.calls, self.sent = counts, status, [], []

    def call(self, method, path, body=None, reason=None):
        self.calls.append((method, path))
        if "/messages/search" in path:
            user = path.split("author_id=")[1].split("&")[0]
            return self.status, ({"total_results": self.counts.get(user, 0)}
                                 if self.status == 200 else None)
        if method == "POST":
            self.sent.append(body)
            return 200, {"id": "900"}
        if method == "PATCH":
            self.sent.append(body)
            return 200, {"id": "900"}
        return 404, None


class DiscordActivityTests(unittest.TestCase):
    def setUp(self):
        self.tmpctx = TempDir()
        tmp = self.tmpctx.__enter__()
        self.clock = Clock()
        self.db = make_config(tmp).db_path
        self.store = apps.Store(self.db, self.clock)
        self.store.init()
        self.team = tm.Team(self.store, self.clock, ai=lambda a: None)
        self.team.init()
        for name, uid in (("talker", "11"), ("chatty", "22"), ("quiet", "33")):
            self.team.add_member(name, name + "@example.org", "beta", "owner")
            with self.store._connect() as conn:
                conn.execute("UPDATE members SET discord_id = ? WHERE discord = ?", (uid, name))

    def tearDown(self):
        self.tmpctx.__exit__(None, None, None)

    def score(self, name):
        return self.team.member(name)["score"]

    def test_messages_of_the_day_before_count_once(self):
        before = self.score("talker")
        discord = FakeDiscord({"11": 120})
        da.score_yesterday(self.db, discord, self.clock)
        da.score_yesterday(self.db, discord, self.clock)
        self.assertEqual(self.score("talker"), before + 1)
        searches = [p for _, p in discord.calls if "search" in p]
        self.assertEqual(len(searches), 3)   # the second run asks nothing again

    def test_a_busy_day_is_capped(self):
        before = self.score("chatty")
        da.score_yesterday(self.db, FakeDiscord({"22": 900}), self.clock)
        self.assertEqual(self.score("chatty"), before + da.DAY_MAX)

    def test_a_silent_member_gets_nothing_and_no_noise(self):
        before = len(self.team.member("quiet")["events"])
        da.score_yesterday(self.db, FakeDiscord({}), self.clock)
        self.assertEqual(len(self.team.member("quiet")["events"]), before)

    def test_an_index_not_ready_is_retried_later(self):
        before = self.score("talker")
        da.score_yesterday(self.db, FakeDiscord({"11": da.PER_POINT + 10}, status=202), self.clock)
        self.assertEqual(self.score("talker"), before)
        da.score_yesterday(self.db, FakeDiscord({"11": da.PER_POINT + 10}), self.clock)
        self.assertEqual(self.score("talker"), before + 1)

    def test_under_the_threshold_gives_nothing(self):
        before = self.score("talker")
        da.score_yesterday(self.db, FakeDiscord({"11": da.PER_POINT - 1}), self.clock)
        self.assertEqual(self.score("talker"), before)

    def test_the_search_asks_exactly_the_day_before(self):
        discord = FakeDiscord({})
        da.score_yesterday(self.db, discord, self.clock)
        path = [p for _, p in discord.calls if "search" in p][0]
        end = int(self.clock() // DAY * DAY)
        self.assertIn("min_id=%s" % da.snowflake(end - DAY), path)
        self.assertIn("max_id=%s" % da.snowflake(end), path)

    def test_leaderboard_is_highest_first(self):
        self.team.add_event("quiet", 30, "test", "owner")
        self.team.add_event("chatty", 70, "test", "owner")
        text = da.leaderboard_text(self.team.members())
        lines = [l for l in text.splitlines() if l.startswith("`")]
        self.assertIn("chatty", lines[0])
        self.assertIn("quiet", lines[1])

    def test_the_board_is_an_embed_with_arrows_and_search(self):
        for i in range(20):
            self.team.add_member("m%02d" % i, "m%d@example.org" % i, "beta", "owner")
        discord = FakeDiscord({})
        da.post_leaderboard(self.db, discord, "555", self.clock, board_file=self.tmpctx.path + "/board.json")
        body = discord.sent[0]
        self.assertEqual(body["content"], "")
        embed = body["embeds"][0]
        self.assertIn("Trust Score", embed["title"])
        self.assertEqual(embed["description"].count("\n") + 1, da.PER_PAGE)
        ids = [c["custom_id"] for c in body["components"][0]["components"]]
        self.assertEqual(ids, ["trustboard:p:0", "trustboard:p:1", "trustboard:search"])
        self.assertTrue(body["components"][0]["components"][0]["disabled"])
        rows = json.load(open(self.tmpctx.path + "/board.json"))["rows"]
        self.assertEqual(len(rows), 23)
        self.assertEqual(rows, sorted(rows, key=lambda r: (-r["score"], r["name"])))
        self.assertNotIn("email", rows[0])

    def test_leaderboard_edits_one_message(self):
        discord = FakeDiscord({})
        board = self.tmpctx.path + "/board.json"
        da.post_leaderboard(self.db, discord, "555", self.clock, board_file=board)
        self.clock.now += da.BOARD_EVERY + 1
        da.post_leaderboard(self.db, discord, "555", self.clock, board_file=board)
        methods = [m for m, p in discord.calls if "/channels/555/messages" in p]
        self.assertEqual(methods, ["POST", "PATCH"])


if __name__ == "__main__":
    unittest.main()
