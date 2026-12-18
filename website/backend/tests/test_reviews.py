"""Reviews of Rift OS on rift.example: a Rift account is required, the
local AI moderates, and only a review it approved (or a person did) shows."""

import base64
import http.client
import json
import threading
import unittest

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from rift_site import applications as apps
from rift_site import reviews as rv
from rift_site import server as srv
from rift_site import staff_auth as sa
from rift_site.store import Store

from helpers import Clock, TempDir, make_config


def b64(raw):
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def make_ticket(priv, clock, n, prefix=rv.PREFIX, aud=rv.AUDIENCE, state="s" * 24, **over):
    now = int(clock())
    p = {"aud": aud, "sub": "acct-%d" % n, "name": "Ana", "state": state, "iat": now,
         "exp": now + 120, "nonce": "n%d" % n, "role": "member", "badges": []}
    p.update(over)
    body = b64(json.dumps(p).encode())
    return "rc1.%s.%s" % (body, b64(priv.sign((prefix + body).encode())))


class ReviewStoreTests(unittest.TestCase):
    def setUp(self):
        self.tmpctx = TempDir()
        tmp = self.tmpctx.__enter__()
        self.clock = Clock()
        self.store = apps.Store(make_config(tmp).db_path, self.clock)
        self.store.init()
        self.verdict = ("approve", "fine")
        self.reviews = rv.Reviews(self.store, self.clock, ai=lambda text: self.verdict)
        self.reviews.background = False
        self.reviews.init()

    def tearDown(self):
        self.tmpctx.__exit__(None, None, None)

    def test_an_approved_review_is_public_with_the_average(self):
        self.reviews.submit("a1", "Ana", 5, "Gaming runs great on my laptop, very smooth install.")
        self.reviews.submit("a2", "Bo", 3, "Works well but I miss a few Windows programs still.")
        page = self.reviews.public()
        self.assertEqual(page["count"], 2)
        self.assertEqual(page["average"], 4.0)
        self.assertEqual({r["name"] for r in page["reviews"]}, {"Ana", "Bo"})
        self.assertNotIn("account", page["reviews"][0])

    def test_unsure_or_unreachable_ai_waits_for_a_person(self):
        for verdict in (("hold", "not sure"), None):
            self.verdict = verdict
            self.reviews.submit("a-%s" % bool(verdict), "Ana", 4,
                                "Nice system, the store is easy to use for my family.")
        self.assertEqual(self.reviews.public()["count"], 0)
        self.assertEqual(len(self.reviews.list("pending")), 2)

    def test_abuse_is_refused_without_asking_the_ai(self):
        asked = []
        self.reviews.ai = lambda text: asked.append(text) or ("approve", "")
        self.reviews.submit("a1", "Ana", 1, "this distro is made by a retard, do not install it")
        self.assertEqual(asked, [])
        self.assertEqual(self.reviews.list("rejected")[0]["account"], "a1")

    def test_a_link_is_held_for_a_person(self):
        self.reviews.submit("a1", "Ana", 5, "Best distro ever, also visit cheap-games.xyz for deals")
        self.assertEqual(self.reviews.list("pending")[0]["account"], "a1")

    def test_one_review_per_account_and_an_edit_is_moderated_again(self):
        self.reviews.submit("a1", "Ana", 5, "Really good for games and for school work too.")
        self.verdict = ("hold", "")
        self.reviews.submit("a1", "Ana", 2, "Changed my mind, my printer stopped working here.")
        self.assertEqual(self.reviews.public()["count"], 0)
        mine = self.reviews.mine("a1")
        self.assertEqual((mine["stars"], mine["state"]), (2, "pending"))

    def test_bad_stars_or_text_are_refused(self):
        for stars, text in ((0, "x" * 30), (6, "x" * 30), ("5", "x" * 30), (5, "short"),
                            (5, "x" * (rv.TEXT_MAX + 1)), (True, "x" * 30)):
            with self.assertRaises(ValueError):
                self.reviews.submit("a1", "Ana", stars, text)

    def test_staff_publishes_rejects_and_deletes(self):
        self.verdict = ("hold", "")
        self.reviews.submit("a1", "Ana", 4, "Solid daily driver, updates are quick and calm.")
        self.assertTrue(self.reviews.moderate("a1", "publish", "staff:x"))
        self.assertEqual(self.reviews.public()["count"], 1)
        self.assertTrue(self.reviews.moderate("a1", "reject", "staff:x"))
        self.assertEqual(self.reviews.public()["count"], 0)
        self.assertTrue(self.reviews.moderate("a1", "delete", "staff:x"))
        self.assertIsNone(self.reviews.mine("a1"))


class SiteAuthTests(unittest.TestCase):
    def test_only_a_site_ticket_signs_in(self):
        priv, clock = Ed25519PrivateKey.generate(), Clock()
        auth = rv.SiteAuth(priv.public_key(), clock=clock)
        self.assertIsNotNone(auth.check(make_ticket(priv, clock, 1), "s" * 24))
        staff = make_ticket(priv, clock, 2, prefix=sa.PREFIX, aud=sa.AUDIENCE)
        self.assertIsNone(auth.check(staff, "s" * 24))
        token = auth.open_session("acct-1\nAna")
        self.assertTrue(token.startswith(rv.SiteAuth.TOKEN))
        self.assertIsNone(sa.StaffAuth(priv.public_key(), clock=clock).session(token))


class ReviewHttpTests(unittest.TestCase):
    def setUp(self):
        self.tmpctx = TempDir()
        self.tmp = self.tmpctx.__enter__()
        self.clock = Clock()
        self.priv = Ed25519PrivateKey.generate()
        key = self.tmp + "/site-ticket.pub"
        from cryptography.hazmat.primitives import serialization
        raw = self.priv.public_key().public_bytes(serialization.Encoding.Raw,
                                                  serialization.PublicFormat.Raw)
        open(key, "w").write(b64(raw))
        self.config = make_config(self.tmp, site_ticket_key_paths=(key,), staff_ticket_key_paths=(key,))
        store = Store(self.config.db_path, clock=self.clock)
        store.init()

        class W:
            def wake(inner):
                pass

        self.httpd = srv.make_server(self.config, store, W(), clock=self.clock)
        self.httpd.app.reviews.ai = lambda text: ("approve", "ok")
        self.httpd.app.reviews.background = False
        self.port = self.httpd.server_address[1]
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def tearDown(self):
        self.httpd.shutdown()
        self.httpd.server_close()
        self.tmpctx.__exit__(None, None, None)

    def request(self, method, path, body=None, headers=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        conn.request(method, path, body=body, headers=headers or {})
        r = conn.getresponse()
        data = r.read()
        conn.close()
        return r, data

    def sign_in(self, back="/en/reviews/", expect="/en/reviews/"):
        r, _ = self.request("GET", "/api/site/auth/start?return=" + back)
        self.assertEqual(r.status, 302)
        self.assertIn("account.rift.example/account/site/ticket?state=", r.getheader("Location"))
        state = r.getheader("Location").split("state=")[1]
        cookies = "; ".join(c.split(";")[0] for c in r.headers.get_all("Set-Cookie"))
        r, data = self.request("POST", "/api/site/auth/session",
                               json.dumps({"ticket": make_ticket(self.priv, self.clock, 9, state=state)}),
                               {"Content-Type": "application/json", "Cookie": cookies})
        self.assertEqual(r.status, 200, data)
        self.assertEqual(json.loads(data)["return"], expect)
        return r.getheader("Set-Cookie").split(";")[0]

    def post_review(self, cookie, **over):
        headers = {"Content-Type": "application/json", "Origin": "https://rift.example"}
        if cookie:
            headers["Cookie"] = cookie
        headers.update(over)
        return self.request("POST", "/api/reviews", json.dumps(
            {"stars": 5, "text": "Great system for gaming and everyday work."}), headers)

    def test_a_signed_in_account_reviews_and_it_shows(self):
        cookie = self.sign_in()
        r, data = self.request("GET", "/api/site/me", headers={"Cookie": cookie})
        self.assertEqual(json.loads(data)["name"], "Ana")
        r, data = self.post_review(cookie)
        self.assertEqual(r.status, 200, data)
        r, data = self.request("GET", "/api/reviews")
        self.assertEqual(json.loads(data)["count"], 1)

    def test_no_account_no_review(self):
        r, _ = self.post_review(None)
        self.assertEqual(r.status, 401)

    def test_another_site_cannot_post(self):
        cookie = self.sign_in()
        r, _ = self.post_review(cookie, Origin="https://evil.example")
        self.assertEqual(r.status, 403)
        r, _ = self.post_review(cookie, **{"Content-Type": "text/plain"})
        self.assertEqual(r.status, 415)

    def test_a_return_address_elsewhere_is_ignored(self):
        self.sign_in(back="//evil.example/", expect="/")

    def test_staff_sees_and_publishes_a_held_review(self):
        self.httpd.app.reviews.ai = lambda text: None
        cookie = self.sign_in()
        self.post_review(cookie)
        app = self.httpd.app
        token = app.staff.auth.open_session("staff:owner")
        head = {"Authorization": "Bearer " + token}
        r, data = self.request("GET", "/api/staff/reviews?state=pending", headers=head)
        self.assertEqual(r.status, 200, data)
        account = json.loads(data)["reviews"][0]["account"]
        r, data = self.request("POST", "/api/staff/reviews/%s/publish" % account, "{}",
                               {**head, "Content-Type": "application/json"})
        self.assertEqual(r.status, 200, data)
        self.assertEqual(app.reviews.public()["count"], 1)


if __name__ == "__main__":
    unittest.main()
