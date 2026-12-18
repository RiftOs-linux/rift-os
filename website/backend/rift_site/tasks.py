"""Tasks offered to team members by skill.

The staff writes a task and offers it: every active member whose role fits
gets a Discord message with a link of their own. The link opens a page with
Accept and Decline (opening it changes nothing: Discord fetches links to
preview them). The first member who accepts takes the task and the other
offers close. A task marked done adds its points to the member's score, once.

Only the SHA-256 of each link token is kept for good; the raw token waits
in `secret` until the message is sent, then it is dropped."""

from contextlib import closing

from . import team as tm
from . import tokens

SCHEMA = """
CREATE TABLE IF NOT EXISTS tasks (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    title       TEXT NOT NULL,
    details     TEXT NOT NULL DEFAULT '',
    skill       TEXT NOT NULL,
    points      INTEGER NOT NULL,
    state       TEXT NOT NULL DEFAULT 'open' CHECK (state IN ('open', 'taken', 'done', 'closed')),
    assignee    TEXT,
    created_by  TEXT NOT NULL,
    created_at  REAL NOT NULL,
    taken_at    REAL,
    done_at     REAL
);
CREATE TABLE IF NOT EXISTS task_offers (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id     INTEGER NOT NULL,
    discord     TEXT NOT NULL,
    token_hash  TEXT NOT NULL UNIQUE,
    secret      TEXT,
    state       TEXT NOT NULL DEFAULT 'offered'
                CHECK (state IN ('offered', 'accepted', 'declined', 'closed')),
    at          REAL NOT NULL,
    answered_at REAL,
    UNIQUE (task_id, discord)
);
"""

# the skills a task can ask for: the roles of the join form
SKILLS = ("developer", "translator", "other", "moderator", "beta", "public-beta", "beta-dev")
TITLE_MIN, TITLE_MAX, DETAILS_MAX = 4, 120, 1500
LINK = "https://www.rift.example/api/team/task?t="


class Tasks:
    def __init__(self, team):
        self.team = team
        self.clock = team.clock

    def _connect(self):
        return self.team._connect()

    def init(self):
        with closing(self._connect()) as conn:
            conn.executescript(SCHEMA)

    # the staff side

    def create(self, title, details, skill, points, by):
        title = (title or "").strip() if isinstance(title, str) else ""
        details = (details or "").strip() if isinstance(details, str) else ""
        if not TITLE_MIN <= len(title) <= TITLE_MAX or len(details) > DETAILS_MAX:
            raise ValueError("text")
        if skill not in SKILLS:
            raise ValueError("skill")
        points = int(points)
        if not 1 <= points <= tm.EVENT_MAX:
            raise ValueError("points")
        with closing(self._connect()) as conn, conn:
            cur = conn.execute(
                "INSERT INTO tasks (title, details, skill, points, created_by, created_at)"
                " VALUES (?,?,?,?,?,?)", (title, details, skill, points, by[:80], self.clock()))
        return cur.lastrowid

    def get(self, task_id):
        with closing(self._connect()) as conn:
            row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
        return dict(row) if row else None

    def offers(self, task_id):
        with closing(self._connect()) as conn:
            return [dict(r) for r in conn.execute(
                "SELECT id, discord, state, at, answered_at FROM task_offers"
                " WHERE task_id = ? ORDER BY id", (task_id,))]

    def list(self):
        with closing(self._connect()) as conn:
            rows = [dict(r) for r in conn.execute("SELECT * FROM tasks ORDER BY id DESC LIMIT 200")]
        for t in rows:
            t["offers"] = self.offers(t["id"])
        return rows

    def offer(self, task_id, by):
        """Offer an open task to every fitting member not asked yet.
        Returns the names it was offered to."""
        task = self.get(task_id)
        if not task or task["state"] != "open":
            return []
        role = "site:" + task["skill"]
        names = []
        with closing(self._connect()) as conn, conn:
            asked = {r[0] for r in conn.execute(
                "SELECT discord FROM task_offers WHERE task_id = ?", (task_id,))}
            for m in conn.execute("SELECT discord, roles FROM members WHERE status = 'active'"
                                  " ORDER BY score DESC, joined_at"):
                if m["discord"] in asked or role not in tm.json.loads(m["roles"]):
                    continue
                raw = tokens.new_token()
                cur = conn.execute(
                    "INSERT INTO task_offers (task_id, discord, token_hash, secret, at)"
                    " VALUES (?,?,?,?,?)",
                    (task_id, m["discord"], tokens.hash_token(raw), raw, self.clock()))
                self.team._queue(conn, m["discord"], "notice", "task:%d" % cur.lastrowid, "add")
                names.append(m["discord"])
        return names

    def set_state(self, task_id, state, by):
        """done (gives the points once) or closed (withdrawn)."""
        task = self.get(task_id)
        if not task or state not in ("done", "closed") or task["state"] in ("done", "closed"):
            return False
        if state == "done" and not task["assignee"]:
            return False
        with closing(self._connect()) as conn, conn:
            n = conn.execute("UPDATE tasks SET state = ?, done_at = ? WHERE id = ? AND state = ?",
                             (state, self.clock(), task_id, task["state"])).rowcount
            conn.execute("UPDATE task_offers SET state = 'closed', secret = NULL"
                         " WHERE task_id = ? AND state = 'offered'", (task_id,))
        if n and state == "done":
            self.team.add_event(task["assignee"], task["points"], "Task done: " + task["title"],
                                by, source="task:%d" % task_id)
        return n > 0

    # the member side, through the link

    def _offer(self, conn, raw):
        if not tokens.well_formed(raw):
            return None
        return conn.execute("SELECT * FROM task_offers WHERE token_hash = ?",
                            (tokens.hash_token(raw),)).fetchone()

    def check(self, raw):
        """(state, task, lang) for the page; reading changes nothing."""
        with closing(self._connect()) as conn:
            offer = self._offer(conn, raw)
            if offer is None:
                return "invalid", None, None
            task = dict(conn.execute("SELECT * FROM tasks WHERE id = ?",
                                     (offer["task_id"],)).fetchone())
            lang = conn.execute("SELECT lang FROM members WHERE discord = ?",
                                (offer["discord"],)).fetchone()
        state = offer["state"]
        if state == "offered" and task["state"] != "open":
            state = "closed"
        return _shown(state, task), task, lang[0] if lang else None

    def answer(self, raw, accept):
        """accepted, declined, taken (someone else was first), or invalid."""
        with closing(self._connect()) as conn, conn:
            conn.execute("BEGIN IMMEDIATE")
            offer = self._offer(conn, raw)
            if offer is None:
                return "invalid", None, None
            task = dict(conn.execute("SELECT * FROM tasks WHERE id = ?",
                                     (offer["task_id"],)).fetchone())
            row = conn.execute("SELECT lang FROM members WHERE discord = ?",
                               (offer["discord"],)).fetchone()
            lang = row[0] if row else None
            if offer["state"] != "offered":
                return _shown(offer["state"], task), task, lang
            now = self.clock()
            if not accept:
                conn.execute("UPDATE task_offers SET state = 'declined', answered_at = ?"
                             " WHERE id = ?", (now, offer["id"]))
                return "declined", task, lang
            if task["state"] != "open":
                return "taken", task, lang
            conn.execute("UPDATE tasks SET state = 'taken', assignee = ?, taken_at = ?"
                         " WHERE id = ?", (offer["discord"], now, task["id"]))
            conn.execute("UPDATE task_offers SET state = 'accepted', answered_at = ? WHERE id = ?",
                         (now, offer["id"]))
            conn.execute("UPDATE task_offers SET state = 'closed', secret = NULL"
                         " WHERE task_id = ? AND state = 'offered'", (task["id"],))
            task.update(state="taken", assignee=offer["discord"])
            return "accepted", task, lang

    # the Discord message (grants.py)

    def offer_for_notice(self, value):
        """The offer behind a notice grant 'task:<id>', with its link, or None
        when there is nothing left to send (answered, closed, already sent)."""
        try:
            offer_id = int(value.split(":", 1)[1])
        except (IndexError, ValueError):
            return None
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT o.id, o.discord, o.secret, o.state, t.title, t.details, t.skill, t.points,"
                " t.state AS task_state FROM task_offers o JOIN tasks t ON t.id = o.task_id"
                " WHERE o.id = ?", (offer_id,)).fetchone()
        if not row or not row["secret"] or row["state"] != "offered" or row["task_state"] != "open":
            return None
        out = dict(row)
        out["link"] = LINK + out.pop("secret")
        return out

    def forget_secret(self, offer_id):
        with closing(self._connect()) as conn, conn:
            conn.execute("UPDATE task_offers SET secret = NULL WHERE id = ?", (offer_id,))


def notice_text(offer):
    """The Discord message of an offer, in English like the other notices."""
    details = offer["details"].strip()
    if len(details) > 600:
        details = details[:600].rsplit(" ", 1)[0] + "…"
    lines = ["New task for you in the Rift Team: **%s** (%d points)." % (offer["title"],
                                                                        offer["points"])]
    if details:
        lines.append(details)
    lines.append("Accept or decline it here (the first person who accepts takes it): "
                 + offer["link"])
    return "\n\n".join(lines)


def _shown(state, task):
    """What the member reads: an offer closed because someone else took the
    task says so; one closed because the staff withdrew the task says closed."""
    if state == "closed" and task["state"] in ("taken", "done"):
        return "taken"
    return state
