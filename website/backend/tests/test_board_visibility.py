"""A score that goes up shows on the #trust-score board soon, with how much
it moved in the last 7 days and when the board was updated, and nothing that
fails earlier in the worker's run stops the board."""

import json
import sqlite3
import unittest
from unittest import mock

from rift_site import applications as apps
from rift_site import discord_activity as da
from rift_site import grants
from rift_site import team as tm
from rift_site import trust_board

from helpers import Clock, TempDir, make_config

from test_discord_activity import FakeDiscord


class BoardVisibilityTests(unittest.TestCase):
    def setUp(self):
        self.tmpctx = TempDir()
        self.tmp = self.tmpctx.__enter__()
        self.clock = Clock()
        self.db = make_config(self.tmp).db_path
        self.store = apps.Store(self.db, self.clock)
        self.store.init()
        self.team = tm.Team(self.store, self.clock, ai=lambda a: None)
        self.team.init()
        self.team.add_member("riser", "riser@example.org", "beta", "owner")
        self.board = self.tmp + "/board.json"

    def tearDown(self):
        self.tmpctx.__exit__(None, None, None)

    def post(self, discord):
        return da.post_leaderboard(self.db, discord, "555", self.clock, board_file=self.board)

    def test_a_rise_shows_within_minutes_not_an_hour(self):
        discord = FakeDiscord({})
        self.post(discord)
        self.team.add_event("riser", 2, "PR", "github", source="gh-pr:o/r#1")
        self.clock.advance(da.BOARD_MIN_GAP + 1)
        self.assertTrue(self.post(discord))
        self.assertIn("22", discord.sent[-1]["embeds"][0]["description"])

    def test_nothing_changed_waits_for_the_hour(self):
        discord = FakeDiscord({})
        self.post(discord)
        self.clock.advance(da.BOARD_MIN_GAP + 1)
        self.assertFalse(self.post(discord))

    def test_each_line_shows_the_change_of_the_last_7_days(self):
        self.team.add_event("riser", 3, "PR", "github", source="gh-pr:o/r#2")
        discord = FakeDiscord({})
        self.post(discord)
        self.assertIn("+3", discord.sent[-1]["embeds"][0]["description"])
        rows = json.load(open(self.board))["rows"]
        self.assertEqual(rows[0]["week"], 3)
        self.assertIn("+3", trust_board.page(trust_board.load(self.board), 0)["description"])
        self.clock.advance(8 * 86400)
        self.post(discord)
        self.assertEqual(json.load(open(self.board))["rows"][0]["week"], 0)

    def test_the_board_says_when_it_was_updated(self):
        discord = FakeDiscord({})
        self.post(discord)
        embed = discord.sent[-1]["embeds"][0]
        self.assertTrue(embed["timestamp"].startswith("20"))

    def test_the_board_is_posted_even_when_the_activity_count_fails(self):
        conf = {"roles": {}, "guild": "1", "leaderboard_channel": "555"}
        with mock.patch.object(da, "score_yesterday", side_effect=sqlite3.OperationalError("locked")), \
                mock.patch.object(da, "post_leaderboard") as board, \
                mock.patch.object(grants.team_avatars, "sync_roster"):
            grants.after_grants(self.db, conf, lambda: FakeDiscord({}))
        board.assert_called_once()

    def test_the_inactivity_rules_run_with_the_worker(self):
        conf = {"roles": {}, "guild": "1"}
        with mock.patch.object(grants.inactivity, "apply") as ia, \
                mock.patch.object(grants.team_avatars, "sync_roster"), \
                mock.patch.object(da, "score_yesterday", return_value=0):
            grants.after_grants(self.db, conf, lambda: FakeDiscord({}))
        ia.assert_called_once()


if __name__ == "__main__":
    unittest.main()
