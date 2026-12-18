"""The staff panel: look at the applications to join the team, move them
through new -> in review -> accepted / declined, keep internal notes.

Who may come in:
  * the Rift account (staff_auth.py): a session opened from a signed ticket;
  * a Rift account with the "staff" role, when the account server is online
    (GET /v1/me answers roles: ["staff", ...] and a verified email);
  * until then, the admin token: one long random string in
    /etc/rift-site/staff-token (root, 0600). Who acts must give a name, kept
    in the log.
Nothing is public: every route answers 401 without a good credential, the
same answer for a wrong token and for no token. Wrong tokens are counted per
visitor in memory (5 in 10 minutes, then 429). The token is sent in the
Authorization header, never in a cookie, so a page of another site cannot
make the browser act on its own.

Everything staff does is written to staff_log (who, what, which reference,
when). Opening an application (it shows the email address) is logged too.
The log keeps no address and no text of the applications; the notes die with
their application (deletion, purge)."""

import hmac
import json
import logging
import re
import secrets
import time
from contextlib import closing

from .ratelimit import RateLimiter

log = logging.getLogger(__name__)

TOKEN_MIN = 24
FAILS_PER_10_MIN = 5
NOTE_MAX = 1000
NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 ._-]{1,38}[A-Za-z0-9.]$")
REF_RE = re.compile(r"^[0-9a-f]{16}$")

# what staff sees -> where it lives in the table
# "blocked": declined by the automated moderation (app_moderation.py), shown apart;
# "checking": just sent, being moderated, shown nowhere yet
STATES = ("new", "in_review", "accepted", "declined", "withdrawn", "blocked", "checking")
ACTIONS = ("in_review", "new", "accepted", "declined", "role_given", "restore")
FLAGGED = ("flagged", "unchecked", "blocked")


def state_of(row):
    """The panel's word for an application."""
    if row.get("moderation") == "blocked" and row["status"] == "declined":
        return "blocked"
    if row["status"] == "pending":
        if row.get("moderation") == "checking":
            return "checking"
        return "in_review" if row.get("in_review_at") else "new"
    return {"approved": "accepted"}.get(row["status"], row["status"])


def load_token(paths):
    """The admin token from the first readable file, or None. Too short a
    token switches the panel off rather than protect it with nothing."""
    for path in paths:
        try:
            with open(path, encoding="utf-8") as f:
                value = f.read().strip()
        except (OSError, UnicodeDecodeError):
            continue
        if len(value) >= TOKEN_MIN and value.isprintable() and " " not in value:
            return value
        log.warning("staff token file ignored: too short or not one word")
    return None


class Forbidden(Exception):
    pass


class Staff:
    def __init__(self, store, token_paths=(), accounts=None, clock=time.time, team=None,
                 on_change=None):
        self.store = store
        self.team = team
        self.on_change = on_change or (lambda: None)
        self.token = load_token(token_paths)
        self.accounts = accounts
        self.clock = clock
        self.fails = RateLimiter(FAILS_PER_10_MIN, 600, clock)
        self.auth = None            # staff_auth.StaffAuth: sign in with the Rift account
        self.on_restore = None      # callable(ref): a restored application, as if just cleared

    def enabled(self):
        return (bool(self.token) or bool(self.auth and self.auth.enabled())
                or bool(self.accounts and self.accounts.ready())
)

    # who is asking

    def authenticate(self, ip, bearer, claimed_name, account_token=None):
        """(staff name) or raises Forbidden('limited'|'denied'|'name')."""
        # a panel session ("rss_", 256 random bits) cannot be guessed: an ended
        # one is not a failed try. Only the admin token is limited.
        session = bool(self.auth) and bearer.startswith("rss_")
        if not session and self.fails.over(ip):
            raise Forbidden("limited")
        who = self._who(bearer, claimed_name, account_token)
        if who is None:
            if not session:
                self.fails.hit(ip)
            raise Forbidden("denied")
        if who == "":
            raise Forbidden("name")
        return who

    def _who(self, bearer, claimed_name, account_token=None):
        if not bearer or len(bearer) > 600:
            return None
        if self.auth and bearer.startswith("rss_"):
            return self.auth.session(bearer)
        if self.token and hmac.compare_digest(bearer.encode(), self.token.encode()):
            name = (claimed_name or "").strip()
            return name if NAME_RE.match(name) else ""
        if self.accounts and self.accounts.ready():
            found = self.accounts.check_staff(bearer)
            if found:
                return "account:" + found
        return None

    # the log

    def record(self, staff, action, ref=None, detail=""):
        with closing(self.store._connect()) as conn, conn:
            conn.execute("INSERT INTO staff_log (at, staff, action, app_id, detail)"
                         " VALUES (?,?,?,?,?)",
                         (self.clock(), staff[:80], action, ref, detail[:200]))

    def log_rows(self, limit=100):
        with closing(self.store._connect()) as conn:
            rows = conn.execute("SELECT at, staff, action, app_id, detail FROM staff_log"
                                " ORDER BY id DESC LIMIT ?", (max(1, min(int(limit), 500)),))
            return [{"at": r[0], "staff": r[1], "action": r[2], "ref": r[3], "detail": r[4]}
                    for r in rows.fetchall()]

    # reading

    @staticmethod
    def _summary(row):
        # the list never carries the email, the Discord name stays
        return {"ref": row["id"], "state": state_of(row), "role": row["role"],
                "lang": row["lang"], "discord": row["discord"],
                "created_at": row["created_at"], "decided_at": row["decided_at"],
                "role_given_at": row["role_given_at"], "start_score": row.get("start_score"),
                "moderation": row.get("moderation"),
                "flag": row.get("moderation_reason") if row.get("moderation") in FLAGGED else None}

    def list(self, state=None, role=None):
        if state is not None and state not in STATES:
            raise ValueError("state")
        status = {"accepted": "approved", "new": "pending", "in_review": "pending",
                  "checking": "pending", "blocked": "declined"}.get(state, state)
        rows = self.store.list(status=status, role=role, limit=500)
        out = [self._summary(r) for r in rows]
        if state:
            out = [r for r in out if r["state"] == state]
        return out

    def counts(self):
        out = dict.fromkeys(STATES, 0)
        for row in self.store.list(limit=100000):
            out[state_of(row)] += 1
        return out

    def notes(self, ref):
        with closing(self.store._connect()) as conn:
            rows = conn.execute("SELECT at, staff, text FROM staff_notes WHERE app_id = ?"
                                " ORDER BY id", (ref,))
            return [{"at": r[0], "staff": r[1], "text": r[2]} for r in rows.fetchall()]

    def detail(self, ref, staff):
        row = self.store.get(ref)
        if row is None:
            return None
        self.record(staff, "view", ref)
        data = self._summary(row)
        data.update(email=row["email"], account=bool(row["account_id"]),
                    languages=row["languages"], skills=row["skills"], why=row["why"],
                    decided_by=row["decided_by"], decision_note=row["decision_note"],
                    links=row.get("links") or "", discord_id=row.get("discord_id"),
                    moderation_reason=row.get("moderation_reason"),
                    start_reasons=json.loads(row.get("start_reasons") or "[]"),
                    notes=self.notes(ref))
        return data

    # acting

    def act(self, ref, action, staff, note=""):
        """Move an application. Returns the new state, or None when it
        cannot move that way (or does not exist)."""
        if action not in ACTIONS:
            raise ValueError("action")
        row = self.store.get(ref)
        if row is None:
            return None
        pending = row["status"] == "pending"
        if state_of(row) == "checking" and action != "role_given":
            return None     # still being moderated: nobody decides on it yet
        now = self.clock()
        ok = False
        if action in ("in_review", "new"):
            with closing(self.store._connect()) as conn, conn:
                ok = pending and conn.execute(
                    "UPDATE applications SET in_review_at = ? WHERE id = ? AND status = 'pending'",
                    (now if action == "in_review" else None, ref)).rowcount > 0
        elif action == "accepted":
            ok = self.store.decide(ref, "approved", staff, note)
            if ok and self.team:
                self.team.accept(self.store.get(ref), staff)
        elif action == "declined":
            ok = self.store.decide(ref, "declined", staff, note)
            if ok and self.team:
                self.team.queue_mail(ref, "declined")
        elif action == "role_given":
            ok = self.store.role_given(ref)
        elif action == "restore":
            ok = self.store.restore(ref)
        if not ok:
            return None
        self.record(staff, action, ref)
        if action in ("accepted", "declined"):
            self.on_change()
        if action == "restore" and self.on_restore:
            self.on_restore(ref)
        # a move that is not a decision has no decision note: what came with
        # it is an internal note, not something to drop on the floor
        if action in ("in_review", "new", "role_given", "restore") and isinstance(note, str) \
                and note.strip():
            self.add_note(ref, staff, note[:NOTE_MAX])
        return state_of(self.store.get(ref))

    def add_note(self, ref, staff, text):
        if not isinstance(text, str):
            raise ValueError("note")
        text = text.replace("\r\n", "\n").strip()
        if not text or len(text) > NOTE_MAX:
            raise ValueError("note")
        if self.store.get(ref) is None:
            return False
        with closing(self.store._connect()) as conn, conn:
            conn.execute("INSERT INTO staff_notes (app_id, at, staff, text) VALUES (?,?,?,?)",
                         (ref, self.clock(), staff[:80], text))
        self.record(staff, "note", ref)
        return True


def new_token():
    """A token to put in /etc/rift-site/staff-token."""
    return secrets.token_urlsafe(32)
