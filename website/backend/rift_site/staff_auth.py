"""Signing in to the Rift Team panel with the Rift account, like Rift Community.

    1. GET  /api/staff/auth/start     a state cookie, then off to the account site
    2. account.rift.example/account/staff/ticket?state=...   (signs a ticket)
    3. GET  /api/staff/auth/callback#ticket=...   the panel page; its script posts
    4. POST /api/staff/auth/session   {"ticket"} -> a panel session for 12 hours

The ticket is checked here: ed25519 signature with the account server's
public key (/etc/rift-site/staff-ticket.pub, 32 bytes base64url), audience
"rift-staff", not expired, the state of this browser's cookie, a nonce never
seen before. Who may enter: an account with the role "staff" (the owner and
the Rift Team) or "moderator", or a team member linked to this account and
out of probation. Sessions are kept in the site's database (only their
SHA-256), so a restart signs nobody out."""

import base64
import hashlib
import json
import re
import secrets
import threading
import time

AUDIENCE = "rift-staff"
PREFIX = "rift-staff-ticket-v1."
ACCOUNT_SITE = "https://account.rift.example/account/staff/ticket"
SESSION_TTL = 12 * 3600
STATE_COOKIE = "rift_staff_state"
STATE_RE = re.compile(r"^[A-Za-z0-9_-]{16,128}$")


def _b64(s):
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def load_public_key(paths):
    for path in paths:
        try:
            with open(path, encoding="ascii") as f:
                raw = _b64(f.read().strip())
        except (OSError, ValueError, UnicodeDecodeError):
            continue
        if len(raw) == 32:
            from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
            return Ed25519PublicKey.from_public_bytes(raw)
    return None


class StaffAuth:
    # what this sign-in accepts: a subclass changes them (the site's reviews)
    AUD = AUDIENCE
    PFX = PREFIX
    TABLE = "staff_sessions"
    TOKEN = "rss_"
    TTL = SESSION_TTL

    def __init__(self, public_key, team=None, clock=time.time, store=None):
        self.key = public_key
        self.team = team
        self.clock = clock
        self.store = store      # applications.Store, for sessions that survive a restart
        self.sessions = {}      # sha256(token) -> (who, expires), when there is no store
        if store:
            self._db("CREATE TABLE IF NOT EXISTS " + self.TABLE + " (hash TEXT PRIMARY KEY,"
                     " who TEXT NOT NULL, expires REAL NOT NULL)")
        self.nonces = {}        # nonce -> expires
        self.lock = threading.Lock()

    def enabled(self):
        return self.key is not None

    @staticmethod
    def new_state():
        return secrets.token_urlsafe(24)

    def check(self, ticket, state):
        """The ticket's payload, or None for anything wrong."""
        if not self.key or not isinstance(ticket, str) or not state or not STATE_RE.match(state):
            return None
        parts = ticket.split(".")
        if len(parts) != 3 or parts[0] != "rc1" or len(ticket) > 4000:
            return None
        try:
            self.key.verify(_b64(parts[2]), (self.PFX + parts[1]).encode())
            p = json.loads(_b64(parts[1]))
        except Exception:   # bad signature, bad base64, bad JSON: all the same answer
            return None
        now = self.clock()
        if (not isinstance(p, dict) or p.get("aud") != self.AUD or p.get("state") != state
                or not isinstance(p.get("exp"), int) or p["exp"] < now
                or not isinstance(p.get("iat"), int) or p["iat"] > now + 60
                or not isinstance(p.get("nonce"), str) or not isinstance(p.get("sub"), str)):
            return None
        with self.lock:
            self.nonces = {n: e for n, e in self.nonces.items() if e > now}
            if p["nonce"] in self.nonces:
                return None
            self.nonces[p["nonce"]] = p["exp"]
        return p

    def who(self, payload):
        """The panel name of a checked ticket, or None when it may not enter.
        "staff" accounts are the owner's side (owner actions allowed)."""
        name = re.sub(r"[^A-Za-z0-9 ._-]", "", str(payload.get("name") or ""))[:40] or "account"
        role = payload.get("role")
        if role == "staff":
            return "staff:" + name
        if role == "moderator":
            return "account:" + name
        if self.team:
            m = self.team.by_account(payload["sub"])
            if m and "site:team" in m["roles"]:
                return "staff:" + m["discord"]          # the Rift Team: every right
            if m and not m["probation"] and {"site:moderator", "site:admin"} & set(m["roles"]):
                return "account:" + m["discord"]
        return None

    def _db(self, sql, args=()):
        from contextlib import closing
        with closing(self.store._connect()) as conn, conn:
            return conn.execute(sql, args).fetchone()

    def open_session(self, who):
        token = self.TOKEN + secrets.token_urlsafe(32)
        h, now = hashlib.sha256(token.encode()).hexdigest(), self.clock()
        if self.store:
            self._db("DELETE FROM " + self.TABLE + " WHERE expires < ?", (now,))
            self._db("INSERT INTO " + self.TABLE + " (hash, who, expires) VALUES (?,?,?)",
                     (h, who, now + self.TTL))
            return token
        with self.lock:
            self.sessions = {k: v for k, v in self.sessions.items() if v[1] > now}
            self.sessions[h] = (who, now + self.TTL)
        return token

    def session(self, token):
        if not isinstance(token, str) or not token.startswith(self.TOKEN) or len(token) > 100:
            return None
        h = hashlib.sha256(token.encode()).hexdigest()
        if self.store:
            v = self._db("SELECT who, expires FROM " + self.TABLE + " WHERE hash = ?", (h,))
        else:
            with self.lock:
                v = self.sessions.get(h)
        return v[0] if v and v[1] > self.clock() else None

    def close(self, token):
        h = hashlib.sha256((token or "").encode()).hexdigest()
        if self.store:
            self._db("DELETE FROM " + self.TABLE + " WHERE hash = ?", (h,))
        with self.lock:
            self.sessions.pop(h, None)
