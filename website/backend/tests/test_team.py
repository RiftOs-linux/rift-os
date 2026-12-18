"""The team after acceptance: start score, level 0 access, one-click revoke,
staff keys, the mails to applicants and the import of earlier members."""

import os
import unittest

from rift_site import applications as apps
from rift_site import staff as st
from rift_site import team as tm
from rift_site.team_mail import Sender

from helpers import Clock, FakeSMTP, TempDir, make_certs, make_config, write_smtp_env


def application(**over):
    a = {"role": "developer", "lang": "en", "email": "dev@example.org", "discord": "dev.one",
         "languages": "", "skills": "C, Rust, packaging Debian software for five years, and more.",
         "why": "I want to help. " * 20, "links": "https://github.com/someone/project",
         "github": "dev-one", "consent": True}
    a.update(over)
    return a


class FakeDiscord:
    def __init__(self, members, names=None):
        self.members, self.calls, self.dms = members, [], []
        self.names = names or {v: k for k, v in members.items()}

    def find(self, name):
        return self.members.get(name)

    def member(self, user):
        return (200, self.names[user]) if user in self.names else (404, None)

    def role(self, user, role_id, add):
        self.calls.append((user, role_id, add))
        return 204

    def dm(self, user, text):
        self.dms.append(user)
        return True



class TeamTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.certdir = TempDir()
        cls.ca, cls.cert, cls.key = make_certs(cls.certdir.__enter__())

    @classmethod
    def tearDownClass(cls):
        cls.certdir.__exit__(None, None, None)

    def setUp(self):
        self.tmpctx = TempDir()
        self.tmp = self.tmpctx.__enter__()
        self.clock = Clock()
        self.config = make_config(self.tmp, smtp_cafile=self.ca)
        self.store = apps.Store(self.config.db_path, self.clock)
        self.store.init()
        self.team = tm.Team(self.store, self.clock, ai=lambda a: (5, "clear and concrete"))
        self.team.init()
        self.staff = st.Staff(self.store, (), clock=self.clock, team=self.team)

    def tearDown(self):
        self.tmpctx.__exit__(None, None, None)

    def submit(self, **over):
        ref, _ = self.store.add(apps.validate(application(**over)))
        self.team.queue_mail(ref, "received")
        self.team.score_application(ref)
        return ref

    def grants(self, name=None):
        with self.store._connect() as conn:
            if name:
                return [tuple(r) for r in conn.execute(
                    "SELECT kind, value, op FROM grants WHERE discord = ? ORDER BY id", (name,))]
            return [tuple(r) for r in conn.execute("SELECT kind, value, op FROM grants ORDER BY id")]

    def send_all(self):
        with FakeSMTP(self.cert, self.key) as smtp:
            write_smtp_env(os.path.join(self.tmp, "smtp.env"), port=smtp.port)
            out = Sender(self.team, self.store, self.config).process_once()
        return out, [m["msg"] for m in smtp.messages]

    def test_start_score_counts_verifiable_work_and_stays_under_level_2(self):
        score, reasons = tm.start_score(application(), (15, "great"))
        self.assertEqual(score, 50)       # 20 + 10 work + 5 motivation + 15 AI
        self.assertTrue(any("verifiable work" in r for r in reasons))
        self.assertLess(tm.start_score(application(links="", why="short", skills=""))[0], 30)

    def test_work_links_take_https_only_and_three_at_most(self):
        self.assertEqual(apps.work_links("https://a.org/x  https://b.org"),
                         "https://a.org/x\nhttps://b.org")
        for bad in ("http://a.org", "https://a.org https://b.org https://c.org https://d.org",
                    "javascript:x"):
            with self.assertRaises(ValueError):
                apps.work_links(bad)

    def test_accepting_gives_level_0_and_queues_the_onboarding_mail(self):
        ref = self.submit()
        self.assertEqual(self.staff.act(ref, "accepted", "owner"), "accepted")
        m = self.team.member("dev.one")
        self.assertEqual(m["score"], self.store.get(ref)["start_score"])
        self.assertIn("discord:rift_developer", m["roles"])
        self.assertEqual(m["level"], 1)
        self.assertEqual(self.grants(), [("discord", "rift_developer", "add"),
                                         ("badge", "developer", "add")])
        self.assertEqual([j["kind"] for j in self.team.mail_due()], ["received", "accepted"])

    def test_declining_only_mails(self):
        self.staff.act(self.submit(), "declined", "owner")
        self.assertIsNone(self.team.member("dev.one"))
        self.assertEqual(self.grants(), [])
        self.assertIn("declined", [j["kind"] for j in self.team.mail_due()])

    def test_moderators_start_in_probation_without_the_role(self):
        self.staff.act(self.submit(role="moderator", discord="mod.one"), "accepted", "owner")
        self.assertEqual(self.grants(), [])
        self.team.set_flag("mod.one", "probation", False, "owner")
        self.assertEqual(self.grants(), [("discord", "moderator", "add")])

    def test_level_2_needs_70_and_three_days_and_no_red_flag(self):
        self.staff.act(self.submit(), "accepted", "owner")
        self.team.add_event("dev.one", 25, "PR merged", "ci", source="pr:1")
        self.assertFalse(self.team.add_event("dev.one", 25, "PR merged", "ci", source="pr:1"))
        self.team.add_event("dev.one", 25, "PR merged", "ci", source="pr:2")
        self.assertEqual(self.team.member("dev.one")["level"], 1)
        self.clock.advance(3 * 86400)
        self.assertEqual(self.team.member("dev.one")["level"], 2)
        self.team.add_event("dev.one", 0, "curl | sh in a PR", "ci", red=True)
        self.team.add_event("dev.one", 25, "PR merged", "ci", source="pr:3")
        m = self.team.member("dev.one")
        self.assertEqual((m["level"], m["frozen"]), (1, 1))

    def test_revoke_removes_everything_at_once(self):
        self.staff.act(self.submit(), "accepted", "owner")
        self.assertTrue(self.team.revoke("dev.one", "owner"))
        self.assertEqual(self.grants()[-2:], [("discord", "rift_developer", "remove"),
                                              ("badge", "developer", "remove")])
        self.assertEqual(self.team.member("dev.one")["level"], -1)

    def senior_member(self, name="dev.one", role="developer", score=70):
        self.team.import_existing({"members": [
            {"discord": name, "role": role, "start_score": score},
        ]})
        self.clock.advance(3 * 86400)

    def senior_turn(self, discord=None, roles=None):
        from rift_site import grants
        if discord is None:
            discord = FakeDiscord({"dev.one": "900"})
        if roles is None:
            roles = {"senior_developer": "31"}
        return grants.run_once(self.config.db_path, {"roles": roles}, discord, self.clock)

    def test_senior_developer_is_queued_at_70(self):
        self.senior_member(score=69)
        self.senior_turn()
        self.assertEqual(self.grants(), [])
        self.team.add_event("dev.one", 1, "PR merged", "ci")
        self.senior_turn()
        self.assertEqual(self.grants(), [("discord", "senior_developer", "add")])

    def test_every_track_reaches_its_senior_role_at_70(self):
        from rift_site import team as tm
        expected = {"developer": "senior_developer", "translator": "senior_translator",
                    "beta": "senior_tester", "public-beta": "senior_tester",
                    "beta-dev": "senior_tester", "other": "senior_contributor",
                    "moderator": "senior_moderator"}
        for role, key in expected.items():
            self.assertEqual(tm.SENIOR_ROLES.get(role), [key], role)
        name = "t." + "x"
        self.senior_member(name=name, role="beta")
        roles = {k: str(30 + i) for i, k in enumerate(sorted(set(expected.values())))}
        self.senior_turn(FakeDiscord({name: "901"}), roles)
        self.assertIn(("discord", "senior_tester", "add"), self.grants(name))

    def test_a_moderator_in_probation_is_not_senior_yet(self):
        self.senior_member(name="mod.x", role="moderator")
        with self.store._connect() as conn:
            conn.execute("UPDATE members SET probation = 1 WHERE discord = 'mod.x'")
        roles = {"senior_moderator": "41"}
        d = FakeDiscord({"mod.x": "902"})
        self.senior_turn(d, roles)
        self.assertNotIn(("discord", "senior_moderator", "add"), self.grants("mod.x"))
        self.team.set_flag("mod.x", "probation", False, "owner")
        self.senior_turn(d, roles)
        self.assertIn(("discord", "senior_moderator", "add"), self.grants("mod.x"))

    def test_a_second_accepted_role_is_added_and_the_first_kept(self):
        self.staff.act(self.submit(), "accepted", "owner")
        ref = self.submit(role="translator", languages="French, Spanish")
        self.staff.act(ref, "accepted", "owner")
        m = self.team.member("dev.one")
        self.assertTrue({"site:developer", "site:translator"} <= set(m["roles"]))
        keys = [g[1] for g in self.grants() if g[2] == "add"]
        self.assertIn("rift_developer", keys)
        self.assertIn("translator", keys)

    def test_senior_developer_is_removed_below_70(self):
        self.senior_member()
        d = FakeDiscord({"dev.one": "900"})
        self.senior_turn(d)
        self.team.add_event("dev.one", -1, "score correction", "owner")
        self.senior_turn(d)
        self.assertEqual(self.grants()[-1:], [("discord", "senior_developer", "remove")])
        self.assertEqual(d.calls, [("900", "31", True), ("900", "31", False)])

    def test_frozen_senior_developer_loses_the_role_at_80(self):
        self.senior_member(score=80)
        self.senior_turn()
        self.team.set_flag("dev.one", "frozen", True, "owner")
        self.senior_turn()
        self.assertEqual(self.grants()[-1:], [("discord", "senior_developer", "remove")])

    def test_senior_role_requires_the_site_role(self):
        self.senior_member("no.track", role="", score=80)
        self.senior_member(score=80)
        d = FakeDiscord({"no.track": "901", "dev.one": "900"})
        self.senior_turn(d)
        self.assertEqual(self.grants(), [("discord", "senior_developer", "add")])
        self.assertEqual(d.calls, [("900", "31", True)])

    def test_lab_access_does_not_qualify_for_a_senior_role(self):
        self.senior_member("lab.one", score=40)
        self.team.set_flag("lab.one", "level3", True, "owner")
        self.senior_member(score=70)
        d = FakeDiscord({"lab.one": "901", "dev.one": "900"})
        self.senior_turn(d)
        self.assertEqual(self.grants(), [("discord", "senior_developer", "add")])
        self.assertEqual(d.calls, [("900", "31", True)])

    def test_missing_senior_role_is_logged_once_and_other_grants_continue(self):
        self.senior_member()
        self.senior_member("dev.two")
        self.senior_member("translator.one", role="translator")
        d = FakeDiscord({"dev.one": "900", "dev.two": "901", "translator.one": "902"})
        with self.assertLogs("rift-team-grants", level="WARNING") as logs:
            out = self.senior_turn(d, {"senior_translator": "32"})
        self.assertEqual(len(logs.output), 1)
        self.assertIn("senior_developer", logs.output[0])
        self.assertEqual(out["failed"], 0)
        self.assertEqual(d.calls, [("902", "32", True)])
        self.assertEqual(self.grants(), [("discord", "senior_translator", "add")])

    def test_two_turns_do_not_duplicate_a_pending_senior_grant(self):
        self.senior_member()
        d = FakeDiscord({})
        self.assertEqual(self.senior_turn(d)["waiting"], 1)
        self.assertEqual(self.senior_turn(d)["waiting"], 1)
        self.assertEqual(self.grants(), [("discord", "senior_developer", "add")])

    def test_mails_go_out_in_the_applicant_language(self):
        self.staff.act(self.submit(lang="fr"), "accepted", "owner")
        out, msgs = self.send_all()
        self.assertEqual(out["sent"], 2)
        self.assertEqual(msgs[1]["Subject"], "Bienvenue dans la Rift Team")
        self.assertIn("contact@rift.example", msgs[1]["From"])
        self.assertIn("pull request", msgs[1].get_body(("plain",)).get_content())
        self.assertEqual(self.team.mail_due(), [])

    def test_existing_members_are_told_once(self):
        from rift_site import grants
        self.staff.act(self.submit(), "accepted", "owner")
        self.assertEqual(self.team.announce(), [("dev.one", True, True)])
        self.team.announce(send=True)
        self.assertEqual(self.team.announce(send=True), [])
        self.assertIn("system", [j["kind"] for j in self.team.mail_due()])
        d = FakeDiscord({"dev.one": "900"})
        grants.run_once(self.config.db_path, {"roles": {"rift_developer": "11"}}, d, self.clock)
        self.assertEqual(d.dms, ["900"])
        out, msgs = self.send_all()
        self.assertIn("Trust Score", msgs[-1].get_body(("plain",)).get_content())

    def test_a_renamed_member_is_followed_by_id_and_a_stranger_gets_nothing(self):
        from rift_site import grants
        self.staff.act(self.submit(), "accepted", "owner")
        conf = {"roles": {"rift_developer": "11"}}
        grants.run_once(self.config.db_path, conf, FakeDiscord({"dev.one": "900"}), self.clock)
        # dev.one becomes new.name; a stranger takes "dev.one"
        d = FakeDiscord({"dev.one": "666", "new.name": "900"}, names={"900": "new.name"})
        grants.run_once(self.config.db_path, conf, d, self.clock)
        self.assertIsNone(self.team.member("dev.one"))
        self.assertEqual(self.team.member("new.name")["discord_id"], "900")
        self.team.revoke("new.name", "owner")
        grants.run_once(self.config.db_path, conf, d, self.clock)
        self.assertEqual(d.calls, [("900", "11", False)])          # never the stranger 666

    def test_staff_adds_someone_by_hand_and_changes_their_roles(self):
        self.assertEqual(self.team.add_member("new.one", "new@example.org", "beta", "owner"), "new.one")
        self.assertIsNone(self.team.add_member("new.one", "new@example.org", "beta", "owner"))
        self.assertIn("accepted", [j["kind"] for j in self.team.mail_due()])
        self.team.change_role("new.one", "translator", True, "owner")
        self.team.change_role("new.one", "beta", False, "owner")
        m = self.team.member("new.one")
        self.assertEqual(sorted(m["roles"]), ["discord:translator", "site:translator"])
        self.assertIn(("discord", "beta_tester", "remove"), self.grants())
        self.team.change_role("new.one", "moderator", True, "owner")
        self.assertEqual(self.team.member("new.one")["probation"], 1)
        self.assertNotIn(("discord", "moderator", "add"), self.grants())

    def test_a_member_is_linked_to_their_account_by_email(self):
        self.team.add_member("new.one", "new@example.org", "beta", "owner")
        self.assertEqual(self.team.unlinked(), [{"discord": "new.one", "email": "new@example.org"}])
        uid = "0f0e0d0c-0b0a-0908-0706-050403020100"
        self.assertTrue(self.team.link_account("new.one", uid))
        self.assertEqual(self.team.unlinked(), [])
        self.team.set_email("new.one", "other@example.org", "owner")
        self.assertIsNone(self.team.member("new.one")["account_id"])

    def test_badges_owed_come_back_once_the_account_exists(self):
        self.team.add_member("new.one", "new@example.org", "beta", "owner")
        for b in [b for b in self.team.badges_due() if b["kind"] == "badge"] * 20:
            self.team.badge_result(b["id"], False, "no account yet")
        self.assertEqual([b for b in self.team.badges_due() if b["kind"] == "badge"], [])
        self.team.link_account("new.one", "0f0e0d0c-0b0a-0908-0706-050403020100")
        self.assertEqual([b["badge"] for b in self.team.badges_due() if b["kind"] == "badge"],
                         ["beta-tester"])
        self.assertEqual(self.team.resync_badges(send=True), [])

    def test_an_address_without_account_gets_one_invitation_naming_the_inviter(self):
        self.team.add_member("new.one", "new@example.org", "beta", "staff:riftos")
        due = [b for b in self.team.badges_due() if b["kind"] == "invite"]
        self.assertEqual([(b["badge"], b["email"]) for b in due], [("riftos", "new@example.org")])
        self.assertTrue(self.team.badge_result(due[0]["id"], True))
        self.assertEqual([b for b in self.team.badges_due() if b["kind"] == "invite"], [])
        self.team.link_account("new.one", "0f0e0d0c-0b0a-0908-0706-050403020100")
        self.team.set_email("new.one", "new@example.org", "account:mod.one")   # same address: still linked
        self.assertEqual([b for b in self.team.badges_due() if b["kind"] == "invite"], [])

    def test_the_github_account_goes_from_the_form_to_the_member(self):
        self.assertEqual(apps.github_login("https://github.com/Octo-Cat/"), "Octo-Cat")
        self.assertEqual(apps.github_login("@octocat"), "octocat")
        with self.assertRaises(ValueError):   # requis de tout le monde depuis le 2026-12-05
            apps.github_login("")
        for bad in ("two words", "-x", "a" * 40, "https://gitlab.com/x"):
            with self.assertRaises(ValueError):
                apps.github_login(bad)
        ref = self.submit(role="developer", github="octocat")
        self.store.decide(ref, "approved", "Techorift")
        self.team.accept(self.store.get(ref), "owner")
        name = self.store.get(ref)["discord"]
        self.assertEqual(self.team.member(name)["github"], "octocat")
        self.assertEqual([d["github"] for d in self.team.developers()], ["octocat"])
        self.assertTrue(self.team.github_event("OCTOCAT", 5, "PR merged", "gh-pr:files#3"))
        self.assertFalse(self.team.github_event("octocat", 5, "PR merged", "gh-pr:files#3"))
        with self.assertRaises(ValueError):
            self.team.github_event("octocat", 5, "x", "manual:1")
        self.assertFalse(self.team.github_event("nobody", 5, "x", "gh-pr:files#4"))
        # slow: a point value is capped, and so is a day; the rest counts later
        start = self.team.member(name)["score"]
        self.assertFalse(self.team.github_event("octocat", 2, "PR merged", "gh-pr:files#5"))
        self.clock.advance(86400 + 1)
        self.assertTrue(self.team.github_event("octocat", 2, "PR merged", "gh-pr:files#5"))
        self.assertEqual(self.team.member(name)["score"], start + 2)

    def test_members_without_github_are_asked_once_and_their_reply_is_kept(self):
        from rift_site import grants
        self.team.add_member("new.one", "new@example.org", "developer", "owner")
        self.assertEqual(self.team.ask_github(), ["new.one"])
        self.assertEqual(self.team.ask_github(send=True), ["new.one"])
        self.assertEqual(self.team.ask_github(send=True), [])
        sent, replies = [], [{"id": "101", "author": {"id": "77"}, "content": "sure"},
                             {"id": "102", "author": {"id": "77"}, "content": "github.com/octocat"}]

        class FakeDiscord:
            def find(self, name): return "77"
            def member(self, user): return 200, "new.one"
            def dm_open(self, user, text): sent.append(text); return ("c1", "100")
            def dm(self, user, text): sent.append(text); return True
            def call(self, method, path, body=None):
                return 200, [r for r in replies if int(r["id"]) > int(path.split("after=")[1].split("&")[0])]
        conf = {"roles": {}, "guild": "1"}
        self.addCleanup(setattr, grants, "github_exists", grants.github_exists)
        grants.github_exists = lambda login: login == "octocat"
        grants.run_once(self.config.db_path, conf, FakeDiscord(), self.clock)
        self.assertIn("GitHub username", sent[0])
        grants.run_once(self.config.db_path, conf, FakeDiscord(), self.clock)
        self.assertEqual(self.team.member("new.one")["github"], "octocat")
        self.assertIn("octocat", sent[-1])
        n = len(sent)
        grants.run_once(self.config.db_path, conf, FakeDiscord(), self.clock)
        self.assertEqual(len(sent), n)          # answered: never read again
        self.assertEqual(grants.reply_login("it is octocat"), None)

    def test_a_developer_without_github_after_48_hours_is_unranked(self):
        from rift_site import grants
        self.team.add_member("dev.one", "dev@example.org", "developer", "owner")
        self.team.add_member("tester.one", "t@example.org", "beta", "owner")
        self.team.add_member("boss", "b@example.org", "developer", "owner")
        self.team.change_role("boss", "team", True, "owner")
        self.assertNotIn("boss", self.team.ask_github(send=True))
        sent = []

        class FakeDiscord:
            def find(self, name): return {"dev.one": "1", "tester.one": "2"}.get(name, "3")
            def member(self, user): return 200, {"1": "dev.one", "2": "tester.one"}.get(user, "boss")
            def dm_open(self, user, text): sent.append((user, text)); return ("c" + user, "100")
            def dm(self, user, text): sent.append((user, text)); return True
            def call(self, method, path, body=None): return 200, []
        conf = {"roles": {}, "guild": "1"}
        grants.run_once(self.config.db_path, conf, FakeDiscord(), self.clock)
        texts = dict(sent)
        self.assertIn("48 hours", texts["1"])
        self.assertNotIn("48 hours", texts["2"])
        self.clock.advance(47 * 3600)
        grants.run_once(self.config.db_path, conf, FakeDiscord(), self.clock)
        self.assertEqual(self.team.member("dev.one")["status"], "active")
        self.clock.advance(2 * 3600)
        grants.run_once(self.config.db_path, conf, FakeDiscord(), self.clock)
        self.assertEqual(self.team.member("dev.one")["status"], "revoked")
        self.assertEqual(self.team.member("tester.one")["status"], "active")
        self.assertIn("apply again", sent[-1][1])

    def test_import_keeps_what_people_already_have(self):
        ref = self.submit(role="beta", discord="_meexy.")
        self.store.decide(ref, "approved", "Techorift")
        self.store.role_given(ref)
        seed = {"members": [
            {"discord": "_meexy.", "role": "moderator+beta", "start_score": None,
             "granted": ["discord:Moderator", "discord:Beta Tester", "badge beta-tester"]},
            {"discord": "svznify", "discord_id": "1", "role": "developer", "start_score": 78,
             "granted": ["discord:Rift Developer"]}]}
        self.assertEqual(self.team.import_existing(seed), ["_meexy.", "svznify"])
        m = self.team.member("_meexy.")
        for r in ("discord:moderator", "discord:beta_tester", "badge:beta-tester"):
            self.assertIn(r, m["roles"])
        self.assertEqual(self.team.member("svznify")["score"], 78)
        self.assertEqual(self.grants(), [])
        self.assertEqual(self.team.import_existing(seed), [])


    def test_roles_are_applied_and_people_off_the_server_wait(self):
        from rift_site import grants
        self.staff.act(self.submit(), "accepted", "owner")
        self.staff.act(self.submit(role="beta", discord="ghost.one"), "accepted", "owner")
        conf = {"roles": {"rift_developer": "11", "beta_tester": "22"}, "dm": True}
        d = FakeDiscord({"dev.one": "900"})
        out = grants.run_once(self.config.db_path, conf, d, self.clock)
        self.assertEqual((out["done"], out["waiting"]), (1, 1))
        self.assertEqual((d.calls, d.dms), ([("900", "11", True)], ["900"]))
        self.assertEqual(self.team.member("dev.one")["discord_id"], "900")
        self.team.revoke("dev.one", "owner")
        grants.run_once(self.config.db_path, conf, d, self.clock)
        self.assertEqual(d.calls[-1], ("900", "11", False))
        self.assertEqual(d.dms, ["900"])

if __name__ == "__main__":
    unittest.main()
