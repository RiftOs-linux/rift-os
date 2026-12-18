"""Trust Score from Discord activity, and the scores shown on Discord.

Each day the grants worker counts what every member wrote on the Rift server the
day before (UTC), with Discord's message search, and adds a point per PER_POINT
messages, DAY_MAX a day and WEEK_MAX in seven days at most: talking a lot is
worth little, helping is what counts (discord_good.py). A day counts once: the
count is kept per member, and the inactivity rules read it.
It also keeps one message in the team channel with every score, highest first."""

import json
import logging
import os
import sqlite3
import time
from contextlib import closing

log = logging.getLogger(__name__)

DAY = 86400
PER_POINT = 100
DAY_MAX = 1
WEEK_MAX = 2         # message volume gives 2 points a week at most (2026-12-11)
DISCORD_EPOCH_MS = 1420070400000
BOARD_EVERY = 3600
BOARD_MIN_GAP = 300      # a changed score shows within minutes, the board is not edited more often
WEEK = 7 * DAY
PER_PAGE = 15
BOARD_FILE = "/var/lib/rift-team-board/board.json"   # RivenBot reads it for the buttons
COLOR = 0x7C4DFF
PAUSE = 1                 # seconds between two searches (Discord rate limit)

SCHEMA = """
CREATE TABLE IF NOT EXISTS discord_activity (
    discord_id TEXT NOT NULL, day TEXT NOT NULL, messages INTEGER NOT NULL,
    PRIMARY KEY (discord_id, day));
CREATE TABLE IF NOT EXISTS discord_board (
    channel TEXT PRIMARY KEY, message TEXT NOT NULL, at REAL NOT NULL);
"""


def snowflake(ts):
    return str((int(ts * 1000) - DISCORD_EPOCH_MS) << 22)


def _connect(db_path):
    conn = sqlite3.connect(db_path, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def score_yesterday(db_path, discord, clock=time.time):
    """Count the day before for each member not counted yet. Returns points given."""
    from .applications import Store
    from .team import Team

    end = int(clock() // DAY * DAY)
    day = time.strftime("%Y-%m-%d", time.gmtime(end - DAY))
    with closing(_connect(db_path)) as conn:
        todo = conn.execute(
            "SELECT discord, discord_id FROM members WHERE status = 'active'"
            " AND discord_id IS NOT NULL AND discord_id NOT IN"
            " (SELECT discord_id FROM discord_activity WHERE day = ?)", (day,)).fetchall()
    team = Team(Store(db_path), clock)
    given = 0
    for row in todo:
        status, found = discord.call(
            "GET", "/guilds/%s/messages/search?author_id=%s&min_id=%s&max_id=%s"
            % (discord.guild, row["discord_id"], snowflake(end - DAY), snowflake(end)))
        if status == 429:
            break                      # rate limited: the next run goes on
        if status != 200 or not isinstance(found, dict):
            continue                   # 202: Discord is still indexing; retried later
        count = int(found.get("total_results") or 0)
        with closing(_connect(db_path)) as conn, conn:
            conn.execute("INSERT OR IGNORE INTO discord_activity VALUES (?, ?, ?)",
                         (row["discord_id"], day, count))
        points = min(DAY_MAX, count // PER_POINT)
        if points:
            with closing(_connect(db_path)) as conn:
                week = conn.execute(
                    "SELECT COALESCE(SUM(COALESCE(earned, points)), 0) FROM member_events WHERE"
                    " discord = ? AND by = 'discord' AND (points > 0 OR earned > 0) AND source LIKE 'discord:2%'"
                    " AND at > ?", (row["discord"], clock() - WEEK)).fetchone()[0]
            points = max(0, min(points, WEEK_MAX - week))
        if points and team.add_event(row["discord"], points,
                                     "Discord: %d messages on %s" % (count, day), "discord",
                                     source="discord:%s:%s" % (day, row["discord_id"])):
            given += points
        time.sleep(PAUSE)
    return given


def board_rows(members, week=None):
    """week: {name: points of the last 7 days}, shown so a rise is seen."""
    rows = sorted((m for m in members if m.get("status") == "active"),
                  key=lambda m: (-m["score"], m["discord"]))
    return [{"name": m["discord"], "score": m["score"], "level": m.get("level", 0),
             "frozen": bool(m.get("frozen")), "week": int((week or {}).get(m["discord"], 0))}
            for m in rows]


def week_changes(db_path, clock):
    with closing(_connect(db_path)) as conn:
        return {r[0]: r[1] for r in conn.execute(
            "SELECT discord, SUM(points) FROM member_events WHERE at > ? GROUP BY discord",
            (clock() - WEEK,))}


def line(rank, r):
    week = r.get("week") or 0
    return "`%2d.` **%s**  %d%s, level %d%s" % (
        rank, r["name"], r["score"], " (%+d in 7 days)" % week if week else "", r["level"],
        " (frozen)" if r["frozen"] else "")


def leaderboard_text(members):
    lines = [line(i, r) for i, r in enumerate(board_rows(members), 1)]
    return "\n".join(["**Rift Team Trust Score** (highest first)"] + lines)[:1990]


def board_message(rows, now=None):
    """Page 1 for the channel; RivenBot answers the buttons from board.json,
    only to the person who clicks."""
    pages = max(1, -(-len(rows) // PER_PAGE))
    first = "\n".join(line(i, r) for i, r in enumerate(rows[:PER_PAGE], 1))
    return {
        "content": "",
        "embeds": [{"title": "Rift Team Trust Score", "color": COLOR,
                    "description": first or "Nobody yet.",
                    "footer": {"text": "Page 1/%d \u00b7 grows with the value of merged pull requests, "
                                       "reviews and help on Discord \u00b7 updated" % pages},
                    "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(
                        time.time() if now is None else now))}],
        "components": [{"type": 1, "components": [
            {"type": 2, "style": 2, "custom_id": "trustboard:p:0", "emoji": {"name": "\u25c0"},
             "disabled": True},
            {"type": 2, "style": 2, "custom_id": "trustboard:p:1", "emoji": {"name": "\u25b6"},
             "disabled": pages < 2},
            {"type": 2, "style": 1, "custom_id": "trustboard:search", "label": "Search",
             "emoji": {"name": "\U0001f50d"}}]}],
        "allowed_mentions": {"parse": []},
    }


def write_board(rows, path, clock):
    """board.json for RivenBot: names, scores and levels only, replaced in one step."""
    folder = os.path.dirname(path)
    os.makedirs(folder, mode=0o755, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"updated": int(clock()), "per_page": PER_PAGE, "rows": rows}, f)
    os.chmod(tmp, 0o644)
    os.replace(tmp, path)


def _shown(path):
    """The rows the board shows now (board.json), or None."""
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f).get("rows")
    except (OSError, ValueError, AttributeError):
        return None


def post_leaderboard(db_path, discord, channel, clock=time.time, force=False, board_file=BOARD_FILE):
    """Keep one message in the channel with the scores, edited at most once an hour."""
    from .applications import Store
    from .team import Team

    with closing(_connect(db_path)) as conn:
        row = conn.execute("SELECT message, at FROM discord_board WHERE channel = ?",
                           (channel,)).fetchone()
    rows = board_rows(Team(Store(db_path), clock).members(), week_changes(db_path, clock))
    if row and not force and row["at"] > 0:
        age = clock() - row["at"]
        if age < BOARD_MIN_GAP or (age < BOARD_EVERY and rows == _shown(board_file)):
            return False
    try:
        write_board(rows, board_file, clock)
    except OSError as exc:
        log.warning("board.json not written (%s)", type(exc).__name__)
    body = board_message(rows, clock())
    message = None
    if row:
        status, _ = discord.call("PATCH", "/channels/%s/messages/%s" % (channel, row["message"]),
                                 body)
        message = row["message"] if status == 200 else None
    if message is None:
        status, sent = discord.call("POST", "/channels/%s/messages" % channel, body)
        if status != 200 or not sent:
            log.warning("Trust Score board not posted (Discord answered %s)", status)
            return False
        message = sent["id"]
    with closing(_connect(db_path)) as conn, conn:
        conn.execute("INSERT OR REPLACE INTO discord_board VALUES (?, ?, ?)",
                     (channel, message, clock()))
    return True
