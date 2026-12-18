"""A member who does nothing for a long time loses Trust Score slowly, then
the role whose minimum score they fall under; someone removed comes back
with a lower score and earns it back slower, unless an admin removed them
with the BUG: note."""

import time
import unittest

from rift_site import applications as apps
from rift_site import inactivity as ia
from rift_site import team as tm

from helpers import Clock, TempDir, make_config

DAY = 86400


class InactivityBase(unittest.TestCase):
    def setUp(self):
        self.tmpctx = TempDir()
        self.tmp = self.tmpctx.__enter__()
        self.clock = Clock()
        self.db = make_config(self.tmp).db_path
        self.store = apps.Store(self.db, self.clock)
        self.store.init()
        self.team = tm.Team(self.store, self.clock, ai=lambda a: None)
        self.team.init()
        self.add("idle", "beta", 40, "11")

    def tearDown(self):
        self.tmpctx.__exit__(None, None, None)

    def add(self, name, role, score, uid):
        self.team.add_member(name, name + "@example.org", role, "owner")
        with self.store._connect() as conn:
            conn.execute("UPDATE members SET discord_id = ?, score = ? WHERE discord = ?",
                         (uid, score, name))

    def run_days(self, days):
        for _ in range(days):
            self.clock.advance(DAY)
            ia.apply(self.db, self.clock)

    def m(self, name="idle"):
        return self.team.member(name)

    def score(self, name="idle"):
        return self.m(name)["score"]

    def set_score(self, score, name="idle"):
        with self.store._connect() as conn:
            conn.execute("UPDATE members SET score = ? WHERE discord = ?", (score, name))

    def notices(self, name="idle"):
        with self.store._connect() as conn:
            return [r[0] for r in conn.execute(
                "SELECT value FROM grants WHERE discord = ? AND kind = 'notice' ORDER BY id", (name,))]

    def removed(self, name="idle"):
        with self.store._connect() as conn:
            return [r[0] for r in conn.execute(
                "SELECT value FROM grants WHERE discord = ? AND kind = 'discord' AND op = 'remove'",
                (name,))]


class DecayTests(InactivityBase):
    def test_nothing_is_lost_during_the_grace_week(self):
        self.run_days(ia.GRACE_DAYS)
        self.assertEqual(self.score(), 40)

    def test_the_second_week_costs_one_a_day_then_two(self):
        self.run_days(ia.GRACE_DAYS + 1)
        self.assertEqual(self.score(), 39)
        self.run_days(ia.FAST_AFTER_DAYS - ia.GRACE_DAYS - 1)
        self.assertEqual(self.score(), 40 - (ia.FAST_AFTER_DAYS - ia.GRACE_DAYS))
        before = self.score()
        self.run_days(1)
        self.assertEqual(self.score(), before - ia.LOSS_FAST)

    def test_a_day_is_taken_once_however_often_the_worker_runs(self):
        self.run_days(ia.GRACE_DAYS + 1)
        ia.apply(self.db, self.clock)
        ia.apply(self.db, self.clock)
        self.assertEqual(self.score(), 39)

    def test_the_score_never_goes_under_zero(self):
        self.set_score(1)
        self.run_days(ia.FAST_AFTER_DAYS + 3)
        self.assertEqual(self.score(), 0)
        self.assertEqual(sum(e["points"] for e in self.m()["events"] if e["by"] == "inactivity"), -1)

    def test_any_point_earned_restarts_the_clock(self):
        self.run_days(ia.GRACE_DAYS - 1)
        self.team.add_event("idle", 1, "Discord: 60 messages", "discord", source="discord:x:11")
        self.run_days(ia.GRACE_DAYS)
        self.assertEqual(self.score(), 41)

    def test_a_discord_day_with_some_messages_counts_as_active(self):
        from rift_site import discord_activity as da
        self.run_days(ia.GRACE_DAYS - 1)
        day = time.strftime("%Y-%m-%d", time.gmtime(self.clock() - DAY))
        with da._connect(self.db) as conn:
            conn.execute("INSERT INTO discord_activity VALUES ('11', ?, ?)", (day, ia.ACTIVE_MESSAGES))
        self.run_days(ia.GRACE_DAYS)
        self.assertEqual(self.score(), 40)

    def test_an_absence_stops_everything_and_the_clock_starts_after_it(self):
        self.assertTrue(self.team.set_away("idle", 30, "exams", "owner"))
        self.run_days(30)
        self.assertEqual(self.score(), 40)
        self.run_days(ia.GRACE_DAYS)
        self.assertEqual(self.score(), 40)
        self.run_days(1)
        self.assertEqual(self.score(), 39)

    def test_an_absence_is_capped_and_can_be_ended(self):
        self.team.set_away("idle", 1000, "long trip", "owner")
        self.assertLessEqual(self.m()["away_until"], self.clock() + ia.AWAY_MAX_DAYS * DAY + 1)
        self.team.set_away("idle", 0, "", "owner")
        self.assertIsNone(self.m()["away_until"])

    def test_owner_roles_never_decay(self):
        self.add("boss", "team", 90, "22")
        self.run_days(ia.FAST_AFTER_DAYS + 5)
        self.assertEqual(self.score("boss"), 90)

    def test_a_frozen_score_is_left_alone(self):
        with self.store._connect() as conn:
            conn.execute("UPDATE members SET frozen = 1 WHERE discord = 'idle'")
        self.run_days(ia.FAST_AFTER_DAYS)
        self.assertEqual(self.score(), 40)
        self.assertFalse([e for e in self.m()["events"] if e["by"] == "inactivity"])

    def test_one_warning_before_the_first_loss(self):
        self.run_days(ia.WARN_FIRST_DAYS)
        self.assertEqual(self.notices(), ["inactive:first"])
        self.assertEqual(self.score(), 40)
        self.run_days(ia.GRACE_DAYS)
        self.assertEqual(self.notices(), ["inactive:first"])

    def test_the_panel_shows_the_last_activity(self):
        self.run_days(3)
        m = self.m()
        self.assertEqual(m["idle_days"], 3)
        self.assertIn("last_active", m)


class RoleFloorTests(InactivityBase):
    def setUp(self):
        super().setUp()
        self.floor = ia.ROLE_FLOOR["beta"]
        self.set_score(self.floor + 8)

    def test_the_role_goes_under_its_minimum_after_a_warning(self):
        self.run_days(ia.FAST_AFTER_DAYS + 10)
        m = self.m()
        self.assertNotIn("site:beta", m["roles"])
        self.assertIn("beta", m["suspended"])
        self.assertIn("beta_tester", self.removed())
        self.assertIn("inactive:role:beta", self.notices())
        self.assertIn("inactive:lost:beta", self.notices())
        warned = [e["at"] for e in m["events"] if "warned" in e["reason"]]
        lost = [e["at"] for e in m["events"] if "removed for inactivity" in e["reason"]]
        self.assertTrue(warned and lost)
        self.assertGreaterEqual(min(lost) - max(warned), ia.ROLE_WARN_LEAD_DAYS * DAY)
        self.assertEqual(m["removals"], 1)

    def test_the_role_is_never_lost_before_two_weeks_without_activity(self):
        self.set_score(1)
        self.run_days(ia.ROLE_IDLE_DAYS - 1)
        self.assertIn("site:beta", self.m()["roles"])

    def test_an_absence_keeps_the_role(self):
        self.set_score(1)
        self.team.set_away("idle", 60, "", "owner")
        self.run_days(59)
        self.assertIn("site:beta", self.m()["roles"])

    def test_the_role_comes_back_only_above_the_minimum_plus_the_margin(self):
        self.run_days(ia.FAST_AFTER_DAYS + 10)
        self.set_score(self.floor + ia.ROLE_MARGIN - 1)
        self.clock.advance(60)
        ia.apply(self.db, self.clock)
        self.assertNotIn("site:beta", self.m()["roles"])
        self.set_score(self.floor + ia.ROLE_MARGIN)
        ia.apply(self.db, self.clock)
        m = self.m()
        self.assertIn("site:beta", m["roles"])
        self.assertIn("discord:beta_tester", m["roles"])
        self.assertEqual(m["suspended"], [])
        self.assertGreater(m["slow_until"], self.clock())   # a return: slower gains

    def test_a_suspended_member_earns_half(self):
        self.run_days(ia.FAST_AFTER_DAYS + 10)
        before = self.score()
        for i in range(4):
            self.team.add_event("idle", 1, "Discord", "discord", source="discord:d%d:11" % i)
        self.assertEqual(self.score(), before + 2)

    def test_giving_the_role_back_does_not_lift_a_decayed_score(self):
        self.run_days(ia.FAST_AFTER_DAYS + 10)
        low = self.score()
        self.team.change_role("idle", "beta", True, "owner")
        m = self.m()
        self.assertIn("site:beta", m["roles"])
        self.assertEqual(m["suspended"], [])
        self.assertEqual(m["score"], low)
        self.assertGreater(m["slow_until"], self.clock())

    def test_reapplying_does_not_lift_a_decayed_score(self):
        self.run_days(ia.FAST_AFTER_DAYS + 10)
        low = self.score()
        ref, _ = self.store.add(dict(role="beta", lang="en", email="idle@example.org", discord="idle",
                                  languages="", skills="", why="back", links="", consent=True))
        self.team.accept(self.store.get(ref), "owner")
        self.assertEqual(self.m()["score"], low)
        self.assertEqual(self.m()["suspended"], [])

    def test_a_moderator_loses_the_panel_with_the_role(self):
        self.add("mod", "moderator", ia.ROLE_FLOOR["moderator"] + 4, "33")
        self.team.set_flag("mod", "probation", False, "owner")
        self.run_days(ia.FAST_AFTER_DAYS + 10)
        roles = self.m("mod")["roles"]
        self.assertNotIn("site:moderator", roles)
        self.assertNotIn("discord:moderator", roles)
        self.assertIn("moderator", self.removed("mod"))


class ReturnTests(InactivityBase):
    def readd(self, name="idle"):
        self.clock.advance(DAY)
        self.assertTrue(self.team.add_member(name, name + "@example.org", "beta", "owner"))

    def test_a_revoked_member_comes_back_with_half_the_start_score_and_slow_gains(self):
        self.assertTrue(self.team.revoke("idle", "staff:admin", note="left the project"))
        self.readd()
        m = self.m()
        start = self.store.get(self.team.last_application("idle"))["start_score"]
        self.assertEqual(m["score"], min(40, int(start * ia.RETURN_START_FACTOR)))
        self.assertGreater(m["slow_until"], self.clock() + (ia.RETURN_SLOW_DAYS - 1) * DAY)
        before = m["score"]
        self.team.add_event("idle", 2, "PR", "github", source="gh-pr:o/r#1")
        self.assertEqual(self.score(), before + 1)

    def test_a_bug_removal_has_no_return_penalty(self):
        self.assertTrue(self.team.revoke("idle", "staff:admin", note="role sync broke", bug=True))
        notes = [e["reason"] for e in self.m()["events"] if "revoked" in e["reason"]]
        self.assertTrue(notes[0].startswith(ia.BUG_PREFIX))
        self.readd()
        m = self.m()
        self.assertEqual(m["score"], 40)
        self.assertFalse(m["slow_until"] and m["slow_until"] > self.clock())
        self.team.add_event("idle", 2, "PR", "github", source="gh-pr:o/r#2")
        self.assertEqual(self.score(), 42)

    def test_only_the_exact_bug_note_counts(self):
        for note in ("bug in the bot", "it was a BUG: really", " bug: lower case", None):
            self.assertFalse(ia.is_bug_note(note), note)
        self.assertTrue(ia.is_bug_note("BUG: roles were wiped"))
        self.assertTrue(self.team.revoke("idle", "staff:admin", note="that was a bug"))
        self.readd()
        self.assertGreater(self.m()["slow_until"], self.clock())

    def test_a_second_removal_slows_longer(self):
        self.team.revoke("idle", "staff:admin")
        self.readd()
        self.team.revoke("idle", "staff:admin")
        self.readd()
        self.assertGreater(self.m()["slow_until"], self.clock() + (2 * ia.RETURN_SLOW_DAYS - 1) * DAY)
        self.assertEqual(self.m()["removals"], 2)

    def test_taking_the_last_role_is_a_removal_but_not_a_track_change(self):
        self.team.change_role("idle", "translator", True, "owner")
        self.team.change_role("idle", "beta", False, "owner")
        self.assertEqual(self.m()["removals"], 0)
        self.team.change_role("idle", "translator", False, "owner")
        self.assertEqual(self.m()["removals"], 1)
        self.team.change_role("idle", "beta", True, "owner")
        self.assertGreater(self.m()["slow_until"], self.clock())

    def test_taking_the_last_role_for_a_bug_is_no_removal(self):
        self.team.change_role("idle", "beta", False, "owner", note="BUG: wrong person")
        self.assertEqual(self.m()["removals"], 0)

    def test_the_github_deadline_is_not_a_trust_removal(self):
        self.team.revoke("idle", "no GitHub account within 48 hours", penalty=False)
        self.readd()
        self.assertEqual(self.m()["score"], 40)
        self.assertEqual(self.m()["removals"], 0)

    def test_manual_staff_points_are_not_halved(self):
        self.team.revoke("idle", "staff:admin")
        self.readd()
        before = self.score()
        self.team.add_event("idle", 4, "great review", "staff:owner")
        self.assertEqual(self.score(), before + 4)


class NoticeTextTests(unittest.TestCase):
    def test_every_notice_has_both_languages_and_names_the_numbers(self):
        member = {"discord": "idle", "score": 18, "lang": "fr", "roles": ["site:beta"]}
        fr = ia.notice_text("inactive:role:beta", member)
        en = ia.notice_text("inactive:role:beta", dict(member, lang="en"))
        self.assertIn(str(ia.ROLE_FLOOR["beta"]), fr)
        self.assertIn(str(ia.ROLE_FLOOR["beta"]), en)
        self.assertNotEqual(fr, en)
        for kind in ("inactive:first", "inactive:lost:beta"):
            self.assertTrue(ia.notice_text(kind, member))
        self.assertIsNone(ia.notice_text("inactive:nope", member))

    def test_no_text_says_ai(self):
        member = {"discord": "idle", "score": 18, "lang": "en", "roles": ["site:beta"]}
        for lang in ("en", "fr"):
            for kind in ("inactive:first", "inactive:role:beta", "inactive:lost:beta"):
                text = ia.notice_text(kind, dict(member, lang=lang))
                self.assertNotRegex(text, r"\b(AI|IA)\b")


class WorkerNoticeTests(InactivityBase):
    def test_the_worker_sends_the_warning_in_the_members_language(self):
        from rift_site import grants
        with self.store._connect() as conn:
            conn.execute("UPDATE members SET lang = 'fr' WHERE discord = 'idle'")
        self.run_days(ia.WARN_FIRST_DAYS)
        sent = []

        class Discord:
            guild = "1"

            def find(self, name):
                return "11"

            def member(self, user):
                return 200, "idle"

            def role(self, user, role_id, add):
                return 204

            def dm(self, user, text):
                sent.append(text)
                return True

            def call(self, *a, **k):
                return 404, None

        grants.run_once(self.db, {"roles": {"beta_tester": "5"}}, Discord(), self.clock)
        self.assertEqual(len(sent), 1)
        self.assertIn("jours", sent[0])


if __name__ == "__main__":
    unittest.main()


class PanelRouteTests(InactivityBase):
    def act(self, action, fields, who="staff:owner"):
        from types import SimpleNamespace
        from rift_site import staff_routes
        sf = SimpleNamespace(team=self.team, record=lambda *a: None, on_change=lambda: None)
        return staff_routes._member_action(
            sf, who, "idle", action, fields, lambda payload: ("ok", payload),
            lambda status, code, extra=None: ("fail", status, code))

    def test_the_bug_box_writes_the_note_and_spares_the_penalty(self):
        out = self.act("revoke", {"bug": True, "note": "grants wiped by a sync error"})
        self.assertEqual(out[0], "ok")
        self.assertTrue([e for e in self.m()["events"] if e["reason"].startswith("BUG: grants wiped")])
        self.clock.advance(DAY)
        self.team.add_member("idle", "idle@example.org", "beta", "owner")
        self.assertEqual(self.m()["removals"], 0)

    def test_a_revoke_without_the_box_counts(self):
        self.act("revoke", {"note": "inactive for months"})
        self.assertEqual(self.m()["removals"], 1)

    def test_take_role_takes_the_box_too(self):
        self.act("role", {"role": "beta", "add": False, "bug": True})
        self.assertEqual(self.m()["removals"], 0)
        self.assertNotIn("site:beta", self.m()["roles"])

    def test_staff_sets_and_ends_an_absence(self):
        out = self.act("away", {"days": 14, "reason": "holidays"})
        self.assertEqual(out[0], "ok")
        self.assertGreater(self.m()["away_until"], self.clock())
        self.act("away", {"days": 0})
        self.assertIsNone(self.m()["away_until"])

    def test_a_bad_absence_is_refused(self):
        self.assertEqual(self.act("away", {"days": "lots"})[:2], ("fail", 400))

    def test_the_panel_explains_the_rules_in_both_languages(self):
        from rift_site.staff_panel import JS
        rules = self.m()["inactivity_rules"]
        self.assertEqual(len(rules["en"]), len(rules["fr"]))
        self.assertTrue(any("BUG:" in r for r in rules["en"]))
        self.assertTrue(any("BUG:" in r for r in rules["fr"]))
        self.assertIn("inactivity_rules", JS)
        self.assertIn("Removed because of a bug", JS)
        self.assertIn("Retrait dû à un bug", JS)
        self.assertIn("checkbox", JS)


class BeforeStartTests(InactivityBase):
    def test_before_the_start_date_nobody_is_idle_and_the_panel_says_zero(self):
        self.clock.now = ia.START - 30 * DAY
        self.team.add_member("early", "early@example.org", "beta", "owner")
        self.clock.advance(20 * DAY)
        ia.apply(self.db, self.clock)
        m = self.m("early")
        self.assertEqual(m["idle_days"], 0)
        self.assertLessEqual(m["last_active"], self.clock())
        self.assertFalse(self.notices("early"))


class OldDatabaseTests(unittest.TestCase):
    def test_the_worker_adds_the_new_columns_before_writing_points(self):
        import sqlite3
        from rift_site import grants
        with TempDir() as tmp:
            db = tmp + "/old.db"
            conn = sqlite3.connect(db)
            conn.executescript(tm.SCHEMA)
            conn.execute("INSERT INTO members (discord, joined_at) VALUES ('old', 1)")
            conn.commit()
            conn.close()

            class Discord:
                guild = "1"

                def find(self, name):
                    return None

                def call(self, *a, **k):
                    return 404, None

            grants.run_once(db, {"roles": {}}, Discord(), lambda: 1_800_000_000.0)
            conn = sqlite3.connect(db)
            cols = {r[1] for r in conn.execute("PRAGMA table_info(members)")}
            conn.close()
            self.assertIn("suspended", cols)
            self.assertIn("slow_until", cols)


class RestoreClockTests(RoleFloorTests):
    def test_a_role_back_restarts_the_idle_clock(self):
        self.run_days(ia.FAST_AFTER_DAYS + 10)
        with self.store._connect() as conn:
            conn.execute("UPDATE members SET return_due = 0 WHERE discord = 'idle'")
        self.set_score(self.floor + ia.ROLE_MARGIN)
        ia.apply(self.db, self.clock)
        self.assertEqual(self.m()["idle_days"], 0)


class ReviewFixTests(InactivityBase):
    def test_taking_a_role_the_member_does_not_hold_is_no_removal(self):
        self.team.change_role("idle", "beta", False, "owner", note="BUG: wrong person")
        self.team.change_role("idle", "translator", False, "owner")
        self.assertEqual(self.m()["removals"], 0)

    def test_two_processes_adding_the_columns_at_once_do_not_fail(self):
        import sqlite3
        conn = sqlite3.connect(self.db)
        real = conn.execute

        class Racing:
            def execute(self, sql, *a):
                if sql.startswith("PRAGMA table_info(members)"):
                    return iter([])            # looks old: the other process already added them
                return real(sql, *a)

            def commit(self):
                conn.commit()

        ia.ensure_columns(Racing())
        conn.close()

    def test_the_warning_marker_and_its_message_go_together(self):
        from unittest import mock
        with mock.patch.object(self.team.__class__, "_queue", side_effect=sqlite3_error()):
            for _ in range(ia.WARN_FIRST_DAYS):
                self.clock.advance(DAY)
                try:
                    ia.apply(self.db, self.clock)
                except Exception:
                    pass
        self.assertFalse([e for e in self.m()["events"] if "warned" in e["reason"]])
        ia.apply(self.db, self.clock)
        self.assertEqual(self.notices(), ["inactive:first"])


def sqlite3_error():
    import sqlite3
    return sqlite3.OperationalError("database is locked")
