"""Trust Score for good things done on Discord, not for message volume.

Signals a person gives on purpose, read by the grants worker with the bot's
REST access, in the channels listed in team-discord.json:

    "good_channels": {"<channel id>": "bugs" | "help" | "tests" | "translations" | "newcomers"}

  - staff confirmed: a moderator, admin or Rift Team member (not in probation)
    puts a check mark on a team member's message: a bug report confirmed, an
    answer, a test report, a translation, help given to a newcomer;
  - solved: in a thread of a help channel, the person who asked puts a check
    mark on a team member's answer.

Against abuse: never one's own message; the asker's account must be at least
ASKER_MIN_DAYS old and the answer must be readable text of SOLVED_MIN_CHARS or
more; a message is read only once it is a day old (one deleted within the day
never counts) and at most a week old; once per message, one solved answer per
thread, and the same asker rewards the same member once a week; DAY_MAX points
a day (the rest waits), the same staff member's marks count PAIR_WEEK_MAX times
a week for the same member; nothing in the week after a sanction; the message
and its mark are checked again just before paying. Points count half after a removal, like the
other automatic points (the source starts with discord:)."""

import json
import logging
import sqlite3
import time
import urllib.parse
from contextlib import closing

log = logging.getLogger(__name__)

DAY = 86400
WEEK = 7 * DAY
DISCORD_EPOCH_MS = 1420070400000
POINTS = {"bugs": 3, "help": 2, "tests": 2, "translations": 1, "newcomers": 1}
SOLVED_POINTS = 2
TEXTS = {"bugs": "bug report confirmed by staff", "help": "help answer approved by staff",
         "tests": "test report approved by staff", "translations": "translation work approved by staff",
         "newcomers": "helped a newcomer, approved by staff",
         "solved": "answer marked solved by the person who asked"}
OK_EMOJI = ("✅", "✔️", "☑️")
STAFF_ROLES = ("site:moderator", "site:team", "site:admin")
MIN_AGE, MAX_AGE = DAY, WEEK
DAY_MAX = 4
PAIR_WEEK_MAX = 3
SOLVED_PAIR_WEEK_MAX = 1   # an asker (possibly a friend's account) rewards a member once a week
ASKER_MIN_DAYS = 30
SOLVED_MIN_CHARS = 40
SANCTION_PAUSE = WEEK
SCAN_EVERY = 3600
PAGES = 10            # 1000 messages a channel and a run at most
EXPIRE = 14 * DAY     # waiting for room under the daily cap this long at most

SCHEMA = """
CREATE TABLE IF NOT EXISTS discord_good (
    message   TEXT PRIMARY KEY,
    channel   TEXT NOT NULL,
    thread    TEXT,
    discord   TEXT NOT NULL,
    kind      TEXT NOT NULL,
    points    INTEGER NOT NULL,
    by_id     TEXT NOT NULL,
    by_name   TEXT,
    at        REAL NOT NULL,
    found_at  REAL NOT NULL,
    state     TEXT NOT NULL DEFAULT 'pending' CHECK (state IN ('pending', 'given', 'dropped')),
    note      TEXT,
    done_at   REAL);
CREATE TABLE IF NOT EXISTS discord_good_scan (id INTEGER PRIMARY KEY CHECK (id = 1), at REAL NOT NULL);
"""


def snowflake(ts):
    return str((int(ts * 1000) - DISCORD_EPOCH_MS) << 22)


def stamp(flake):
    return ((int(flake) >> 22) + DISCORD_EPOCH_MS) / 1000


def _connect(db_path):
    conn = sqlite3.connect(db_path, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def _people(conn, conf):
    """(team members by Discord id, staff Discord ids)."""
    members, staff = {}, set(map(str, conf.get("staff_ids") or []))
    for r in conn.execute("SELECT discord, discord_id, roles, probation FROM members"
                          " WHERE status = 'active' AND discord_id IS NOT NULL"):
        members[r["discord_id"]] = r["discord"]
        if not r["probation"] and set(json.loads(r["roles"])) & set(STAFF_ROLES):
            staff.add(r["discord_id"])
    return members, staff


def _places(discord, channels):
    """[(channel or thread id, kind, thread owner or None)]."""
    places = [(cid, kind, None) for cid, kind in channels.items()]
    threads = []
    status, found = discord.call("GET", "/guilds/%s/threads/active" % discord.guild)
    if status == 200 and isinstance(found, dict):
        threads += found.get("threads") or []
    for cid in channels:
        status, found = discord.call("GET", "/channels/%s/threads/archived/public?limit=50" % cid)
        if status == 200 and isinstance(found, dict):
            threads += found.get("threads") or []
    seen = set()
    for t in threads:
        if t.get("parent_id") in channels and t.get("id") not in seen:
            seen.add(t["id"])
            places.append((t["id"], channels[t["parent_id"]], t.get("owner_id")))
    return places


def _reactors(discord, channel, msg):
    users = set()
    for r in msg.get("reactions") or []:
        name = (r.get("emoji") or {}).get("name")
        if name in OK_EMOJI and r.get("count"):
            status, found = discord.call("GET", "/channels/%s/messages/%s/reactions/%s?limit=100" % (
                channel, msg["id"], urllib.parse.quote(name)))
            if status == 200 and isinstance(found, list):
                users |= {str(u["id"]) for u in found if not u.get("bot")}
    return users


def _judge(conn, msg, kind, owner, reactors, staff, now, name):
    """(points, kind, by) for a message, or None."""
    author = str(msg["author"]["id"])
    reactors = reactors - {author}
    best = None
    by_staff = sorted(reactors & staff)
    if by_staff and kind in POINTS:
        best = (POINTS[kind], kind, by_staff[0])
    content = (msg.get("content") or "").strip()
    # an answer the bot cannot read (no message content access) is never "solved"
    if (kind == "help" and owner and owner in reactors
            and now - stamp(owner) >= ASKER_MIN_DAYS * DAY
            and len(content) >= SOLVED_MIN_CHARS
            and conn.execute("SELECT COUNT(*) FROM discord_good WHERE kind = 'solved' AND by_id = ?"
                             " AND discord = ? AND state != 'dropped' AND found_at > ?",
                             (owner, name, now - WEEK)).fetchone()[0] < SOLVED_PAIR_WEEK_MAX
            and not conn.execute("SELECT 1 FROM discord_good WHERE thread = ? AND kind = 'solved'",
                                 (msg["channel_id"],)).fetchone()
            and (best is None or SOLVED_POINTS > best[0])):
        best = (SOLVED_POINTS, "solved", owner)
    return best


def scan(db_path, discord, conf, clock=time.time, force=False):
    """Find the good things of the last week, once an hour. Returns how many."""
    channels = {str(k): v for k, v in (conf.get("good_channels") or {}).items() if v in POINTS}
    if not channels:
        return 0
    now = clock()
    with closing(_connect(db_path)) as conn, conn:
        last = conn.execute("SELECT at FROM discord_good_scan WHERE id = 1").fetchone()
        if last and not force and now - last["at"] < SCAN_EVERY:
            return 0
        conn.execute("INSERT OR REPLACE INTO discord_good_scan VALUES (1, ?)", (now,))
        members, staff = _people(conn, conf)
    lo, hi = now - MAX_AGE, now - MIN_AGE
    found = 0
    for place, kind, owner in _places(discord, channels):
        before = snowflake(hi)          # newest first: a busy channel never hides recent marks
        for _ in range(PAGES):
            status, msgs = discord.call("GET", "/channels/%s/messages?limit=100&before=%s" % (place, before))
            if status != 200 or not isinstance(msgs, list) or not msgs:
                break
            msgs = sorted(msgs, key=lambda m: int(m["id"]))
            for msg in msgs:
                found += _consider(db_path, discord, msg, (place, kind, owner), members, staff,
                                   (lo, hi, now))
            if len(msgs) < 100 or stamp(msgs[0]["id"]) < lo:
                break
            before = msgs[0]["id"]
    return found


def _consider(db_path, discord, msg, where, members, staff, window):
    place, kind, owner = where
    lo, hi, now = window
    author = msg.get("author") or {}
    name = members.get(str(author.get("id")))
    if author.get("bot") or not name or not lo <= stamp(msg["id"]) <= hi:
        return 0
    msg = dict(msg, channel_id=place)
    with closing(_connect(db_path)) as conn:
        if conn.execute("SELECT 1 FROM discord_good WHERE message = ?", (msg["id"],)).fetchone():
            return 0
    reactors = _reactors(discord, place, msg)
    if not reactors:
        return 0
    with closing(_connect(db_path)) as conn, conn:
        best = _judge(conn, msg, kind, owner and str(owner), reactors, staff, now, name)
        if best is None:
            return 0
        points, what, by = best
        conn.execute("INSERT OR IGNORE INTO discord_good (message, channel, thread, discord, kind,"
                     " points, by_id, by_name, at, found_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
                     (msg["id"], place, place if owner else None, name, what, points, by,
                      members.get(by) if what != "solved" else None, stamp(msg["id"]), now))
    return 1


def _still_there(discord, row):
    """The message still exists and still carries the mark that earned it."""
    status, msg = discord.call("GET", "/channels/%s/messages/%s" % (row["channel"], row["message"]))
    return status == 200 and isinstance(msg, dict) and row["by_id"] in _reactors(discord, row["channel"], msg)


def award(db_path, discord, clock=time.time):
    """Give the points waiting, oldest first, under the caps. Returns points given."""
    from .applications import Store
    from .team import Team

    team = Team(Store(db_path), clock)
    now, given = clock(), 0
    with closing(_connect(db_path)) as conn:
        todo = conn.execute("SELECT * FROM discord_good WHERE state = 'pending' ORDER BY at").fetchall()
    for row in todo:
        state, note = _decide(db_path, row, now)
        if state == "pending":
            continue
        if state == "given" and not _still_there(discord, row):
            state, note = "dropped", "the message or its mark is gone"
        if state == "given":
            reason = "Discord: %s" % TEXTS[row["kind"]]
            if row["by_name"]:
                reason += " (✅ by %s)" % row["by_name"]
            source = "discord:good:%s/%s/%s" % (discord.guild, row["channel"], row["message"])
            if team.add_event(row["discord"], row["points"], reason, "discord", source=source):
                given += row["points"]
            else:
                state, note = "dropped", "not an active member any more"
        with closing(_connect(db_path)) as conn, conn:
            conn.execute("UPDATE discord_good SET state = ?, note = ?, done_at = ? WHERE message = ?",
                         (state, note, now, row["message"]))
    if given:
        log.info("good things on Discord: %d points", given)
    return given


def _decide(db_path, row, now):
    with closing(_connect(db_path)) as conn:
        if conn.execute("SELECT 1 FROM member_events WHERE discord = ? AND source LIKE 'sanction:%'"
                        " AND at > ?", (row["discord"], now - SANCTION_PAUSE)).fetchone():
            return "dropped", "sanction this week"
        pair = conn.execute("SELECT COUNT(*) FROM discord_good WHERE state = 'given' AND discord = ?"
                            " AND by_id = ? AND done_at > ?",
                            (row["discord"], row["by_id"], now - WEEK)).fetchone()[0]
        if pair >= PAIR_WEEK_MAX:
            return "dropped", "the same person marked this member %d times this week" % pair
        today = conn.execute(
            "SELECT COALESCE(SUM(COALESCE(earned, points)), 0) FROM member_events WHERE discord = ?"
            " AND source LIKE 'discord:good:%' AND at > ?", (row["discord"], now - DAY)).fetchone()[0]
    if today + row["points"] <= DAY_MAX:
        return "given", None
    if now - row["found_at"] > EXPIRE:
        return "dropped", "waited too long for room under the daily cap"
    return "pending", None
