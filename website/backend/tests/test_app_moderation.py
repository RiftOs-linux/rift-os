"""Team applications: a linked Discord account is required, and every
application is moderated automatically BEFORE staff sees it. Hate, slurs,
threats, sexual content or spam never reach the "New" list nor the staff
Discord channel: they go to "Blocked" with the reason."""

import http.client
import io
import json
import unittest
import urllib.parse
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace
import unittest.mock
from unittest.mock import Mock

from helpers import Clock, TempDir, make_config
from rift_site import app_moderation, applications, server, staff
from rift_site.store import Store

HATE_WHY = "To burn the Jews and enslave the N. I want power in your server to do that."
GOOD_WHY = "I have moderated two Linux Discord servers for three years and I like helping people."
GOOD_SKILLS = "Calm moderation, two years on a 4000 member server, AutoMod rules."


def good_app(**over):
    app = {"role": "moderator", "lang": "en", "email": "alice@example.com",
           "discord": "alice_dev", "languages": "English", "skills": GOOD_SKILLS,
           "why": GOOD_WHY, "links": "", "github": None}
    app.update(over)
    return app


class FakeDiscordOpener:
    def __init__(self, uid="554847371561926667", username="Alice_Dev"):
        self.uid, self.username = uid, username

    def open(self, req, timeout=10):
        from rift_site import join_oauth
        if req.full_url == join_oauth.DISCORD_TOKEN:
            return io.BytesIO(json.dumps({"access_token": "tok"}).encode())
        if req.full_url == join_oauth.DISCORD_ME:
            return io.BytesIO(json.dumps({"id": self.uid, "username": self.username}).encode())
        raise AssertionError(req.full_url)


class PrecheckTests(unittest.TestCase):
    def test_genocidal_text_is_blocked_by_the_word_list(self):
        verdict, reason = app_moderation.precheck(good_app(why=HATE_WHY))
        self.assertEqual(verdict, "block")
        self.assertTrue(reason)

    def test_hateful_discord_name_is_blocked(self):
        self.assertEqual(app_moderation.precheck(good_app(discord="adolfhitler106"))[0], "block")
        self.assertEqual(app_moderation.precheck(good_app(discord="h1tl3r_fan"))[0], "block")

    def test_slur_spelled_with_digits_is_blocked(self):
        self.assertEqual(app_moderation.precheck(good_app(skills="n1gg3r lol"))[0], "block")

    def test_swearing_is_only_flagged(self):
        self.assertEqual(app_moderation.precheck(
            good_app(why=GOOD_WHY + " Bad moderation is shit for a community."))[0], "flag")

    def test_clean_application_passes_to_the_ai(self):
        self.assertEqual(app_moderation.precheck(good_app()), (None, None))

    def test_ai_answer_is_parsed_and_unknown_verdicts_flag(self):
        class Opener:
            def __init__(self, content):
                self.content = content

            def open(self, req, timeout=0):
                body = json.dumps({"message": {"content": json.dumps(self.content)}})
                return io.BytesIO(body.encode())

        ask = app_moderation.ai_verdict
        self.assertEqual(ask("http://ai", "m", good_app(),
                             opener=Opener({"verdict": "reject", "reason": "hate"}))[0], "reject")
        self.assertEqual(ask("http://ai", "m", good_app(),
                             opener=Opener({"verdict": "maybe", "reason": "?"}))[0], "flag")
        self.assertIsNone(ask(None, "m", good_app()))


class ModeratorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = self.enterContext(TempDir())
        self.clock = Clock()
        cfg = make_config(self.tmp)
        self.app = server.App(cfg, Store(cfg.db_path), None, self.clock)
        self.app.join.background = False
        self.posts = []
        self.app.join.webhook = "https://discord.invalid/hook"
        self.app.join._post = lambda payload: self.posts.append(payload) or True
        self.ai_calls = []
        self.answer = ("approve", "a real moderator")
        self.app.moderator.ai = lambda a: self.ai_calls.append(a) or self.answer

    def submit(self, **over):
        return self.app.join.submit(dict(good_app(**over), account_token=None))

    def mails(self, ref):
        with closing(self.app.join.store._connect()) as conn:
            return [r[0] for r in conn.execute("SELECT kind FROM app_mail WHERE app_id = ?", (ref,))]

    def states(self, state):
        return [a["ref"] for a in self.app.staff.list(state)]

    def test_hateful_application_never_reaches_new_nor_the_staff_channel(self):
        self.answer = ("approve", "looks fine")   # even a fooled AI cannot let it through
        ref = self.submit(why=HATE_WHY, discord="adolfhitler106")
        self.assertNotIn(ref, self.states("new"))
        self.assertNotIn(ref, self.states("declined"))
        self.assertIn(ref, self.states("blocked"))
        row = self.app.join.store.get(ref)
        self.assertEqual(row["status"], "declined")
        self.assertEqual(row["moderation"], "blocked")
        self.assertTrue(row["moderation_reason"])
        self.assertEqual(self.posts, [])
        self.assertNotIn("received", self.mails(ref))
        self.assertNotIn("declined", self.mails(ref))
        self.assertEqual(self.app.staff.counts()["new"], 0)
        self.assertEqual(self.app.staff.counts()["blocked"], 1)
        # staff cannot accept it by mistake
        self.assertIsNone(self.app.staff.act(ref, "accepted", "owner"))

    def test_ai_reject_blocks_with_its_reason(self):
        self.answer = ("reject", "sexual content")
        ref = self.submit()
        self.assertIn(ref, self.states("blocked"))
        self.assertIn("sexual content", self.app.join.store.get(ref)["moderation_reason"])
        self.assertEqual(self.posts, [])

    def test_clean_application_reaches_new_and_the_staff_channel(self):
        ref = self.submit()
        self.assertIn(ref, self.states("new"))
        self.assertEqual(self.app.join.store.get(ref)["moderation"], "clear")
        self.assertEqual(len(self.posts), 1)
        self.assertIn("received", self.mails(ref))

    def test_borderline_is_flagged_in_new(self):
        self.answer = ("flag", "very short and vague")
        ref = self.submit()
        self.assertIn(ref, self.states("new"))
        summary = [a for a in self.app.staff.list("new") if a["ref"] == ref][0]
        self.assertEqual(summary["moderation"], "flagged")
        self.assertIn("vague", summary["flag"])

    def test_ai_unreachable_is_flagged_not_hidden_and_checked_again(self):
        self.answer = None
        ref = self.submit()
        row = self.app.join.store.get(ref)
        self.assertEqual(row["moderation"], "unchecked")
        self.assertIn(ref, self.states("new"))
        self.answer = ("reject", "threats")
        done = self.app.moderator.scan(apply=True)
        self.assertIn((ref, "blocked"), [(r["ref"], r["state"]) for r in done])
        self.assertIn(ref, self.states("blocked"))

    def test_scan_moderates_old_new_and_in_review_applications(self):
        self.app.moderator.ai = None
        store = self.app.join.store
        bad, _ = store.add(good_app(why=HATE_WHY, discord="someone_else"))
        good, _ = store.add(good_app(discord="bob_ok", email="bob@example.com"))
        with closing(store._connect()) as conn, conn:   # rows from before moderation existed
            conn.execute("UPDATE applications SET moderation = NULL")
            conn.execute("UPDATE applications SET in_review_at = 1 WHERE id = ?", (bad,))
        self.app.moderator.ai = lambda a: ("approve", "fine")
        dry = self.app.moderator.scan(apply=False)
        self.assertEqual(store.get(bad)["status"], "pending")       # a dry run changes nothing
        self.assertIn((bad, "blocked"), [(r["ref"], r["state"]) for r in dry])
        self.app.moderator.scan(apply=True)
        self.assertEqual(store.get(bad)["moderation"], "blocked")
        self.assertEqual(store.get(good)["moderation"], "clear")
        self.assertNotIn(bad, self.states("in_review"))
        self.assertIn(good, self.states("new"))

    def test_staff_can_restore_a_false_positive(self):
        self.answer = ("reject", "spam")
        ref = self.submit()
        self.assertEqual(self.app.staff.act(ref, "restore", "owner"), "new")
        row = self.app.join.store.get(ref)
        self.assertEqual(row["status"], "pending")
        self.assertEqual(row["moderation"], "restored")
        self.assertEqual(len(self.posts), 1)
        self.assertIn("received", self.mails(ref))
        self.assertIsNone(self.app.staff.act(ref, "restore", "owner"))   # only from blocked

    def test_detail_shows_the_moderation_and_the_discord_id(self):
        ref = self.submit(discord_id="554847371561926667")
        detail = self.app.staff.detail(ref, "owner")
        self.assertEqual(detail["moderation"], "clear")
        self.assertEqual(detail["discord_id"], "554847371561926667")
        self.app.staff.act(ref, "accepted", "owner")
        self.assertEqual(self.app.team.member("alice_dev")["discord_id"], "554847371561926667")


class JoinFormTests(unittest.TestCase):
    """The /api/join route: Discord must be linked, and the visitor never
    learns more than "could not be accepted"."""

    def setUp(self):
        self.tmp = self.enterContext(TempDir())
        env = Path(self.tmp) / "discord-oauth.env"
        env.write_text("DISCORD_CLIENT_ID=disc-id\nDISCORD_CLIENT_SECRET=disc-secret\n")
        cfg = make_config(self.tmp, discord_oauth_paths=(str(env),),
                          oauth_base_url="https://rift.example")
        self.clock = Clock()
        self.app = server.App(cfg, Store(cfg.db_path), None, self.clock)
        self.app.join.background = False
        self.app.join_oauth.opener = FakeDiscordOpener()
        self.app.moderator.ai = lambda a: ("approve", "fine")

    def request(self, method, path, body=None, headers=None):
        hdrs = {"Host": "rift.example", "Connection": "close"}
        hdrs.update(headers or {})
        raw = b""
        if body is not None:
            raw = json.dumps(body).encode()
            hdrs["Content-Type"] = "application/json"
            hdrs["Content-Length"] = str(len(raw))
        head = f"{method} {path} HTTP/1.1\r\n" + "".join(
            f"{k}: {v}\r\n" for k, v in hdrs.items()) + "\r\n"
        out = io.BytesIO()
        conn = Mock()
        conn.makefile.return_value = io.BytesIO(head.encode() + raw)
        conn.sendall.side_effect = out.write
        server.Handler(conn, ("127.0.0.1", 1), SimpleNamespace(app=self.app))
        out.seek(0)
        with closing(http.client.HTTPResponse(Mock(**{"makefile.return_value": out}))) as r:
            r.begin()
            return r.status, dict(r.getheaders()), r.read()

    def link_discord(self, return_to="/en/join/moderator/"):
        _, h, _ = self.request("GET", "/api/oauth/discord/start?return=" + return_to)
        cookie = h["Set-Cookie"].split(";", 1)[0]
        state = urllib.parse.parse_qs(urllib.parse.urlsplit(h["Location"]).query)["state"][0]
        _, cb, _ = self.request("GET", f"/api/oauth/discord/callback?code=c&state={state}",
                                headers={"Cookie": cookie})
        self.assertIn("oauth=discord", cb["Location"])
        return cookie, cb["Location"]

    def form(self, **over):
        body = {"role": "moderator", "lang": "en", "email": "alice@example.com",
                "discord": "typed_name", "languages": "English", "skills": GOOD_SKILLS,
                "why": GOOD_WHY, "consent": True}
        body.update(over)
        return body

    def test_without_a_linked_discord_the_form_is_refused(self):
        status, _, body = self.request("POST", "/api/join", body=self.form())
        self.assertEqual(status, 400)
        self.assertEqual(json.loads(body)["error"], "discord_link")
        self.assertEqual(self.app.join.store.list(), [])

    def test_linked_discord_id_and_name_are_stored(self):
        cookie, _ = self.link_discord()
        status, _, body = self.request("POST", "/api/join", body=self.form(),
                                       headers={"Cookie": cookie})
        self.assertEqual(status, 200, body)
        row = self.app.join.store.get(json.loads(body)["reference"])
        self.assertEqual(row["discord"], "alice_dev")
        self.assertEqual(row["discord_id"], "554847371561926667")

    def test_new_join_pages_may_be_the_oauth_return(self):
        for page in ("/equipe/", "/en/team/", "/rejoindre/moderation/"):
            _, location = self.link_discord(page)
            self.assertTrue(location.startswith(page + "?"), location)

    def test_word_list_block_answers_only_could_not_be_accepted(self):
        cookie, _ = self.link_discord()
        status, _, body = self.request("POST", "/api/join", body=self.form(why=HATE_WHY),
                                       headers={"Cookie": cookie})
        data = json.loads(body)
        self.assertFalse(data["ok"])
        self.assertEqual(data["error"], "not_accepted")
        self.assertIn("could not be accepted", data["message"])
        self.assertNotIn("hate", data["message"].lower())
        self.assertEqual([r["moderation"] for r in self.app.join.store.list()], ["blocked"])

    def test_a_blocked_discord_account_cannot_apply_again(self):
        cookie, _ = self.link_discord()
        self.request("POST", "/api/join", body=self.form(why=HATE_WHY), headers={"Cookie": cookie})
        cookie, _ = self.link_discord()
        _, _, body = self.request("POST", "/api/join", body=self.form(role="translator",
                                  links="https://example.org/x", github="alice"),
                                  headers={"Cookie": cookie})
        self.assertEqual(json.loads(body)["error"], "not_accepted")
        self.assertEqual(len(self.app.join.store.list()), 1)

    def test_switch_off_keeps_the_typed_name(self):
        self.app.config = self.app.config.__class__(**{**self.app.config.__dict__,
                                                      "join_require_discord": "0"})
        status, _, body = self.request("POST", "/api/join", body=self.form())
        self.assertEqual(status, 200, body)
        self.assertEqual(self.app.join.store.list()[0]["discord"], "typed_name")


class StaffStatesTests(unittest.TestCase):
    def test_blocked_is_its_own_state(self):
        row = {"status": "declined", "in_review_at": None, "moderation": "blocked"}
        self.assertEqual(staff.state_of(row), "blocked")
        self.assertIn("blocked", staff.STATES)
        row = {"status": "pending", "in_review_at": None, "moderation": "checking"}
        self.assertEqual(staff.state_of(row), "checking")
        self.assertIn("moderation", applications.FIELDS)
        self.assertIn("discord_id", applications.FIELDS)


if __name__ == "__main__":
    unittest.main()


class AdminScanTests(unittest.TestCase):
    def test_admin_moderate_is_a_dry_run_unless_apply(self):
        import contextlib
        import os
        from rift_site import admin
        tmp = self.enterContext(TempDir())
        db = os.path.join(tmp, "site.db")
        store = applications.Store(db)
        store.init()
        bad, _ = store.add(good_app(why=HATE_WHY))
        with closing(store._connect()) as conn, conn:
            conn.execute("UPDATE applications SET moderation = NULL")
        env = {k: v for k, v in os.environ.items() if not k.startswith("RIFT_SUPPORT")}
        with unittest.mock.patch.dict(os.environ, env, clear=True):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                admin.main(["--db", db, "applications", "moderate"])
            self.assertIn("dry run: 1 checked, 1 blocked", out.getvalue())
            self.assertNotIn("Jews", out.getvalue())      # the text is never printed
            self.assertEqual(store.get(bad)["status"], "pending")
            with contextlib.redirect_stdout(io.StringIO()):
                admin.main(["--db", db, "applications", "moderate", "--apply"])
        self.assertEqual(store.get(bad)["moderation"], "blocked")


class JoinPagesTests(unittest.TestCase):
    def test_every_join_form_links_discord_with_an_accepted_return(self):
        import glob
        import os
        import re
        from rift_site import join_oauth
        site = os.path.join(os.path.dirname(__file__), "..", "..", "site")
        pages = [p for pat in ("rejoindre/*/index.html", "en/join/*/index.html")
                 for p in glob.glob(os.path.join(site, pat))]
        self.assertGreaterEqual(len(pages), 14)
        for page in pages:
            html = open(page, encoding="utf-8").read()
            with self.subTest(page=page):
                self.assertIn('id="join-form"', html)
                ret = re.search(r'href="/api/oauth/discord/start\?return=([^"]+)"', html)
                self.assertIsNotNone(ret)
                self.assertEqual(join_oauth.safe_return_path(ret.group(1)), ret.group(1))
                self.assertNotRegex(html, r'name="discord" required')


class ReviewFindingsTests(unittest.TestCase):
    def test_ordinary_linux_words_are_not_hate(self):
        for text in ("kill the black screen process", "burn the white ISO to usb",
                     "shoot white balance photos", "I wrote 14 words of docs",
                     "kill the trans compositor bug"):
            with self.subTest(text=text):
                self.assertNotEqual(app_moderation.precheck(good_app(why=text))[0], "block")
        for text in ("kill all the blacks", "gas the jews", "burn white people"):
            with self.subTest(text=text):
                self.assertEqual(app_moderation.precheck(good_app(why=text))[0], "block")

    def test_a_typed_email_cannot_lock_someone_out(self):
        tmp = self.enterContext(TempDir())
        store = applications.Store(tmp + "/site.db")
        store.init()
        ref, _ = store.add(good_app(why=HATE_WHY, email="victim@example.com", discord_id="1"))
        store.block(ref, "test")
        self.assertFalse(store.blocked_person(discord_id="2", discord="x", email="victim@example.com"))
        self.assertTrue(store.blocked_person(discord_id="1"))

    def test_checking_rows_cannot_be_decided_and_clear_fires_once(self):
        tmp = self.enterContext(TempDir())
        cfg = make_config(tmp)
        app = server.App(cfg, Store(cfg.db_path), None, Clock())
        ref, _ = app.join.store.add(good_app(), moderation="checking")
        self.assertIsNone(app.staff.act(ref, "accepted", "owner"))
        fired = []
        app.moderator.on_cleared = fired.append
        app.moderator.ai = lambda a: ("approve", "ok")
        app.moderator.check(ref)
        # a second run that read the row while it was still "checking" must not fire again
        stale = dict(app.join.store.get(ref), moderation="checking")
        with unittest.mock.patch.object(app.join.store, "get", return_value=stale):
            app.moderator.check(ref)
        self.assertEqual(fired, [ref])

    def test_cli_scan_leaves_checking_rows_to_the_server(self):
        tmp = self.enterContext(TempDir())
        store = applications.Store(tmp + "/site.db", Clock())
        store.init()
        store.add(good_app(), moderation="checking")
        store.clock.advance(3600)
        self.assertEqual(len(store.unmoderated()), 1)
        self.assertEqual(store.unmoderated(include_checking=False), [])
