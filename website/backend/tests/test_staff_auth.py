"""Signing in to the Rift Team panel with the Rift account (staff_auth.py)."""

import base64
import json
import unittest

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from rift_site import staff_auth as sa

from helpers import Clock


def b64(raw):
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


class Member:
    def __init__(self, found):
        self.found = found

    def by_account(self, account):
        return self.found


class StaffAuthTests(unittest.TestCase):
    def setUp(self):
        self.priv = Ed25519PrivateKey.generate()
        self.clock = Clock()
        self.auth = sa.StaffAuth(self.priv.public_key(), clock=self.clock)
        self.state = "s" * 24
        self.n = 0

    def ticket(self, prefix=sa.PREFIX, **over):
        now = int(self.clock())
        self.n += 1
        p = {"aud": sa.AUDIENCE, "sub": "uuid-1", "name": "Ana", "state": self.state, "iat": now,
             "exp": now + 120, "nonce": "n%d" % self.n, "role": "staff", "badges": []}
        p.update(over)
        body = b64(json.dumps(p).encode())
        return "rc1.%s.%s" % (body, b64(self.priv.sign((prefix + body).encode())))

    def test_a_good_ticket_opens_a_session_once(self):
        t = self.ticket()
        p = self.auth.check(t, self.state)
        self.assertEqual(self.auth.who(p), "staff:Ana")
        self.assertIsNone(self.auth.check(t, self.state))          # replayed
        token = self.auth.open_session("staff:Ana")
        self.assertEqual(self.auth.session(token), "staff:Ana")
        self.clock.advance(sa.SESSION_TTL + 1)
        self.assertIsNone(self.auth.session(token))

    def test_a_session_survives_a_restart_when_kept_in_the_database(self):
        from rift_site.applications import Store
        from helpers import TempDir
        with TempDir() as tmp:
            store = Store(tmp + "/site.db", self.clock)
            store.init()
            token = sa.StaffAuth(None, clock=self.clock, store=store).open_session("staff:Ana")
            again = sa.StaffAuth(None, clock=self.clock, store=store)
            self.assertEqual(again.session(token), "staff:Ana")
            again.close(token)
            self.assertIsNone(again.session(token))

    def test_wrong_audience_state_expiry_or_key_are_refused(self):
        self.assertIsNone(self.auth.check(self.ticket(aud="rift-community"), self.state))
        self.assertIsNone(self.auth.check(self.ticket(), "o" * 24))
        self.assertIsNone(self.auth.check(self.ticket(prefix="rift-community-ticket-v1."), self.state))
        self.assertIsNone(self.auth.check(self.ticket(exp=int(self.clock()) - 1), self.state))
        other = sa.StaffAuth(Ed25519PrivateKey.generate().public_key(), clock=self.clock)
        self.assertIsNone(other.check(self.ticket(), self.state))

    def test_who_may_enter(self):
        self.assertEqual(self.auth.who({"role": "moderator", "name": "Mo", "sub": "u"}), "account:Mo")
        self.assertIsNone(self.auth.who({"role": "member", "name": "Al", "sub": "u"}))
        self.auth.team = Member({"discord": "mod.one", "probation": 0, "roles": ["site:moderator"]})
        self.assertEqual(self.auth.who({"role": "member", "name": "x", "sub": "u"}), "account:mod.one")
        self.auth.team = Member({"discord": "boss", "probation": 0, "roles": ["site:team"]})
        self.assertEqual(self.auth.who({"role": "member", "name": "x", "sub": "u"}), "staff:boss")
        self.auth.team = Member({"discord": "adm", "probation": 0, "roles": ["site:admin"]})
        self.assertEqual(self.auth.who({"role": "member", "name": "x", "sub": "u"}), "account:adm")
        self.auth.team = Member({"discord": "mod.one", "probation": 1, "roles": ["site:moderator"]})
        self.assertIsNone(self.auth.who({"role": "member", "name": "x", "sub": "u"}))


if __name__ == "__main__":
    unittest.main()
