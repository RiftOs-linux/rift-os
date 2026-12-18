"""A rule a person really broke (a sanction given by a human moderator, read
from RivenBot's log) costs Trust Score points, slowly and once each."""

import json
import unittest

from rift_site import applications as apps
from rift_site import sanctions as sc
from rift_site import team as tm

from helpers import Clock, TempDir, make_config


class SanctionTests(unittest.TestCase):
    def setUp(self):
        self.tmpctx = TempDir()
        self.tmp = self.tmpctx.__enter__()
        self.clock = Clock()
        self.db = make_config(self.tmp).db_path
        self.store = apps.Store(self.db, self.clock)
        self.store.init()
        self.team = tm.Team(self.store, self.clock, ai=lambda a: None)
        self.team.init()
        self.team.add_member("bad", "bad@example.org", "beta", "owner")
        with self.store._connect() as conn:
            conn.execute("UPDATE members SET discord_id = '11', score = 50 WHERE discord = 'bad'")
        self.file = self.tmp + "/sanctions.json"
        self.since = self.clock() - 10

    def write(self, *items):
        with open(self.file, "w") as f:
            json.dump({"updated": int(self.clock()), "sanctions": list(items)}, f)

    def item(self, id, type, at=None, moderator="99", user="11"):
        return {"id": id, "type": type, "user": user, "moderator": moderator,
                "reason": "spam", "at": int(at or self.clock())}

    def run_once(self):
        return sc.apply(self.db, self.file, self.clock, since=self.since)

    def score(self):
        return self.team.member("bad")["score"]

    def test_a_warn_costs_points_once(self):
        self.write(self.item("w1", "warn"))
        self.run_once()
        self.run_once()
        self.assertEqual(self.score(), 50 - sc.PENALTY["warn"])

    def test_a_day_costs_at_most_the_cap_and_the_rest_comes_later(self):
        self.write(self.item("b1", "ban"), self.item("t1", "timeout"))
        self.run_once()
        self.assertGreaterEqual(self.score(), 50 - sc.DAY_MAX)
        self.clock.advance(86400 + 1)
        self.run_once()
        self.clock.advance(86400 + 1)
        self.run_once()
        self.assertEqual(self.score(), 50 - sc.PENALTY["ban"] - sc.PENALTY["timeout"])

    def test_sanctions_before_the_start_or_unknown_types_do_nothing(self):
        self.write(self.item("old", "warn", at=self.since - 100), self.item("x", "note"))
        self.run_once()
        self.assertEqual(self.score(), 50)

    def test_people_outside_the_team_are_ignored(self):
        self.write(self.item("w2", "warn", user="77"))
        self.assertEqual(self.run_once(), 0)

    def test_a_missing_or_broken_file_changes_nothing(self):
        self.assertEqual(self.run_once(), 0)
        open(self.file, "w").write("{")
        self.assertEqual(self.run_once(), 0)
        self.assertEqual(self.score(), 50)

    def test_the_reason_is_kept_in_the_history(self):
        self.write(self.item("t9", "timeout"))
        self.run_once()
        reason = self.team.member("bad")["events"][0]["reason"]
        self.assertIn("timeout", reason)
        self.assertIn("spam", reason)


if __name__ == "__main__":
    unittest.main()
