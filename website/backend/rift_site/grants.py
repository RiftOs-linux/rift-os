"""Applies the access queued by team.py (table grants) on Discord. It runs as
root from a timer (rift-team-grants.timer), never inside the web server:
the bot token stays out of the site's process.

    /etc/rift-site/team-discord.json   {"guild": "...", "roles": {"beta_tester": "id", ...},
                                        "dm": false}
    /etc/rift-site/discord-bot-token   raw Discord bot token

A member not on the server yet stays pending and is tried again on the next
run. Badge grants wait for the account server's side and are left alone.
With "dm": true, a member who just got their first role gets a short
welcome message (the mail holds the details)."""

import json
import re
import logging
import sqlite3
import time
import urllib.error
import urllib.parse
import urllib.request
from contextlib import closing

from . import discord_activity, discord_good, inactivity, sanctions, team_avatars

log = logging.getLogger("rift-team-grants")

API = "https://discord.com/api/v10"
TOKEN_FILE = "/etc/rift-site/discord-bot-token"
AGENT = "DiscordBot (https://www.rift.example, 1.0)"
MAX_TRIES = 2000          # about four days at one run every three minutes
WELCOME = ("Welcome to the Rift Team! Your role is set. Everything about how the team works, "
           "your Trust Score and how your access grows with your pull requests is in the mail "
           "we sent you. Questions: ask in the team channels.")


class Discord:
    def __init__(self, token, guild, opener=None):
        self.token, self.guild = token, guild
        self.opener = opener or urllib.request.build_opener()

    def call(self, method, path, body=None, reason=None):
        headers = {"Authorization": "Bot " + self.token, "User-Agent": AGENT}
        data = None
        if body is not None:
            headers["Content-Type"] = "application/json"
            data = json.dumps(body).encode()
        if reason:
            headers["X-Audit-Log-Reason"] = urllib.parse.quote(reason)
        req = urllib.request.Request(API + path, data=data, method=method, headers=headers)
        try:
            with self.opener.open(req, timeout=15) as r:
                raw = r.read()
                return r.status, json.loads(raw) if raw else None
        except urllib.error.HTTPError as exc:
            return exc.code, None
        except (OSError, ValueError) as exc:     # timeout, network down, bad JSON
            log.info("Discord not reached (%s)", type(exc).__name__)
            return 0, None

    def find(self, name):
        """The user id of a server member by username, or None."""
        q = urllib.parse.urlencode({"query": name, "limit": 10})
        _, found = self.call("GET", "/guilds/%s/members/search?%s" % (self.guild, q))
        for m in found or []:
            if m.get("user", {}).get("username", "").lower() == name.lower():
                return m["user"]["id"]
        return None

    def member(self, user):
        """(status, username) of a server member by id; username None when gone."""
        status, m = self.call("GET", "/guilds/%s/members/%s" % (self.guild, user))
        return status, (m or {}).get("user", {}).get("username")

    def role(self, user, role_id, add):
        status, _ = self.call("PUT" if add else "DELETE",
                              "/guilds/%s/members/%s/roles/%s" % (self.guild, user, role_id),
                              reason="Rift Team access (rift.example staff panel)")
        return status

    def dm(self, user, text):
        return self.dm_open(user, text) is not None

    def dm_open(self, user, text):
        """(channel id, message id) of the message sent, or None."""
        status, chan = self.call("POST", "/users/@me/channels", {"recipient_id": user})
        if status != 200 or not chan:
            return None
        status, msg = self.call("POST", "/channels/%s/messages" % chan["id"],
                                {"content": text, "allowed_mentions": {"parse": []}})
        return (chan["id"], msg["id"]) if status == 200 and msg else None


def run_once(db_path, conf, discord, clock=time.time):
    """Apply the pending Discord grants. Returns {"done", "waiting", "failed"}."""
    from .applications import Store
    from .team import Team

    out = {"done": 0, "waiting": 0, "failed": 0}
    role_ids = conf["roles"]
    conn = sqlite3.connect(db_path, timeout=15)
    conn.row_factory = sqlite3.Row
    with closing(conn):
        inactivity.ensure_columns(conn)     # before anything writes points (older database)
        follow_names(conn, discord)
        github_replies(conn, db_path, discord, clock)
        missing = Team(Store(db_path), clock).reconcile_senior_roles(conn, role_ids)
        rows = conn.execute("SELECT g.*, m.discord_id FROM grants g LEFT JOIN members m"
                            " ON m.discord = g.discord WHERE g.state = 'pending' AND"
                            " g.kind IN ('discord', 'notice') ORDER BY g.id").fetchall()
        processed = 0
        for g in rows:
            role_id = role_ids.get(g["value"])
            if g["kind"] == "discord" and not role_id:
                missing.add(g["value"])
                continue
            if processed >= 50:
                continue
            processed += 1
            if g["kind"] == "notice":
                out[_notice(conn, db_path, g, discord, clock)] += 1
                continue
            user = g["discord_id"] or discord.find(g["discord"])
            if user is None:
                _mark(conn, g["id"], "pending", "not on the Discord server yet", clock)
                out["waiting"] += 1
                continue
            if not g["discord_id"]:
                with conn:
                    conn.execute("UPDATE members SET discord_id = ? WHERE discord = ?",
                                 (user, g["discord"]))
            status = discord.role(user, role_id, g["op"] == "add")
            if status in (200, 204) or (status == 404 and g["op"] == "remove"):
                first = g["op"] == "add" and not conn.execute(
                    "SELECT 1 FROM grants WHERE discord = ? AND kind = 'discord' AND op = 'add'"
                    " AND state = 'done'", (g["discord"],)).fetchone()
                _mark(conn, g["id"], "done", None, clock)
                out["done"] += 1
                if first and conf.get("dm") and not discord.dm(user, WELCOME):
                    log.info("welcome message not delivered (DMs closed?)")
            else:
                why = "left the server" if status == 404 else "Discord answered %s" % status
                _mark(conn, g["id"], "pending", why, clock)
                out["waiting"] += 1
        for key in sorted(missing):
            log.warning("Discord role %s missing from team-discord.json; grants deferred", key)
    return out


# every table that names a member by their Discord username
NAMED = ("members", "member_events", "grants", "applications")


def follow_names(conn, discord):
    """A member is known by the Discord id, which never changes. Members
    without one get it from an exact username match; members with one
    follow a change of username (renamed everywhere), so a stranger who takes
    an old name never receives anyone's access."""
    rows = conn.execute("SELECT discord, discord_id FROM members WHERE status = 'active'").fetchall()
    for r in rows:
        if not r["discord_id"]:
            user = discord.find(r["discord"])
            if user and not conn.execute("SELECT 1 FROM members WHERE discord_id = ?",
                                         (user,)).fetchone():
                with conn:
                    conn.execute("UPDATE members SET discord_id = ? WHERE discord = ?",
                                 (user, r["discord"]))
            continue
        status, name = discord.member(r["discord_id"])
        if status != 200 or not name or name.lower() == r["discord"].lower():
            continue
        name = name.lower()
        if conn.execute("SELECT 1 FROM members WHERE discord = ?", (name,)).fetchone():
            log.warning("a member's new Discord name is already another member's: left as is")
            continue
        with conn:
            for table in NAMED:
                conn.execute("UPDATE %s SET discord = ? WHERE discord = ?" % table,
                             (name, r["discord"]))
            conn.execute("INSERT INTO member_events (discord, at, points, reason, by)"
                         " VALUES (?, strftime('%s','now'), 0, ?, 'discord')",
                         (name, "Discord name changed from " + r["discord"]))


def _notice(conn, db_path, g, discord, clock):
    """The one Discord message telling a member about the new system. Someone
    not on the server, or with closed messages, is simply skipped."""
    from .applications import Store
    from .team import Team
    from .team_mail import dm_text
    member = Team(Store(db_path)).member(g["discord"])
    user = g["discord_id"] or discord.find(g["discord"])
    if member is None or user is None:
        _mark(conn, g["id"], "done", "not on the Discord server", clock)
        return "done"
    if g["value"].startswith("inactive:"):
        text = inactivity.notice_text(g["value"], member)
        ok = bool(text) and discord.dm(user, text)
        _mark(conn, g["id"], "done", None if ok else "messages closed or unknown notice", clock)
        return "done"
    if g["value"].startswith("task:"):
        from .tasks import Tasks, notice_text
        tasks = Tasks(Team(Store(db_path)))
        offer = tasks.offer_for_notice(g["value"])
        if offer is None:               # answered, withdrawn or taken meanwhile
            _mark(conn, g["id"], "done", "offer no longer open", clock)
            return "done"
        ok = discord.dm(user, notice_text(offer))
        tasks.forget_secret(offer["id"])
        _mark(conn, g["id"], "done", None if ok else "messages closed", clock)
        return "done"
    if g["value"] == "github":
        from .team_mail import github_ask_text
        sent = discord.dm_open(user, github_ask_text(member))
        if sent:
            with conn:
                conn.execute("INSERT OR REPLACE INTO github_asks (discord, channel, after, asked_at)"
                             " VALUES (?,?,?,?)", (g["discord"], sent[0], sent[1], clock()))
        _mark(conn, g["id"], "done", None if sent else "messages closed", clock)
        return "done"
    ok = discord.dm(user, dm_text(member))
    _mark(conn, g["id"], "done", None if ok else "messages closed", clock)
    return "done"


ASK_DAYS = 14
DEADLINE_HOURS = 48       # developers and translators: GitHub account or unranked
URL_LOGIN = re.compile(r"github\.com/([A-Za-z0-9-]{1,39})", re.I)


def reply_login(text):
    """A GitHub username in a reply: a github.com address, an @name, or a
    message that is only the name. Anything else: None (we ask again)."""
    from .applications import github_login
    found = URL_LOGIN.search(text) or re.search(r"(?:^|\s)@([A-Za-z0-9-]{1,39})\b", text)
    words = text.strip().strip(".!`'\"").split()
    raw = found.group(1) if found else (words[0] if len(words) == 1 else "")
    if not found and raw.lower() in COMMON:
        return None
    try:
        return github_login(raw) or None
    except ValueError:
        return None


COMMON = {"sure", "ok", "okay", "yes", "yeah", "yep", "no", "nope", "hi", "hello", "hey", "thanks",
          "thx", "ty", "lol", "idk", "wait", "done", "what", "why", "later", "soon", "github"}


def github_exists(login):
    """True/False from GitHub's public API; None when it cannot be asked now."""
    req = urllib.request.Request("https://api.github.com/users/" + urllib.parse.quote(login),
                                 headers={"User-Agent": AGENT, "Accept": "application/vnd.github+json"})
    try:
        with urllib.request.urlopen(req, timeout=10):
            return True
    except urllib.error.HTTPError as exc:
        return False if exc.code == 404 else None
    except OSError:
        return None


def github_replies(conn, db_path, discord, clock):
    """Reads the answers to the GitHub question (two weeks at most): the first
    reply that holds a username fills the member's record."""
    from .applications import Store, github_login
    from .team import Team
    from .team_mail import GITHUB_AGAIN, GITHUB_THANKS, GITHUB_UNRANKED, needs_github
    asks = conn.execute("SELECT a.*, m.discord_id FROM github_asks a JOIN members m"
                        " ON m.discord = a.discord WHERE a.done_at IS NULL AND a.asked_at > ?",
                        (clock() - ASK_DAYS * 86400,)).fetchall()
    unsure = False
    for a in asks:
        _, msgs = discord.call("GET", "/channels/%s/messages?after=%s&limit=20" % (a["channel"], a["after"]))
        mine = sorted((m for m in msgs or [] if m.get("author", {}).get("id") == a["discord_id"]),
                      key=lambda m: int(m["id"]))
        if not mine:
            continue
        login = None
        for m in mine:
            login = reply_login(m.get("content") or "")
            if login:
                break
        last = mine[-1]["id"]
        real = github_exists(login) if login else False
        if real is None:
            unsure = True                # GitHub not reachable: read the same replies next time
            continue
        login = login if real else None
        if login:
            Team(Store(db_path)).set_github(a["discord"], login, "discord reply")
            discord.dm(a["discord_id"], GITHUB_THANKS.format(login=login))
            with conn:
                conn.execute("UPDATE github_asks SET done_at = ?, after = ? WHERE discord = ?",
                             (clock(), last, a["discord"]))
        else:
            if not a["nudged"]:
                discord.dm(a["discord_id"], GITHUB_AGAIN)
            with conn:
                conn.execute("UPDATE github_asks SET nudged = 1, after = ? WHERE discord = ?",
                             (last, a["discord"]))

    # after reading the replies: an answer sent in time always counts, and
    # nobody is unranked while a reply could not be checked
    if unsure:
        return
    team = Team(Store(db_path))
    late = conn.execute("SELECT a.discord, m.discord_id FROM github_asks a JOIN members m ON"
                        " m.discord = a.discord WHERE a.done_at IS NULL AND a.asked_at < ?"
                        " AND m.status = 'active' AND m.github IS NULL",
                        (clock() - DEADLINE_HOURS * 3600,)).fetchall()
    for a in late:
        member = team.member(a["discord"])
        if member and needs_github(member):
            team.revoke(a["discord"], "no GitHub account within 48 hours", penalty=False)
            discord.dm(a["discord_id"], GITHUB_UNRANKED)
            with conn:
                conn.execute("UPDATE github_asks SET done_at = ? WHERE discord = ?",
                             (clock(), a["discord"]))


def discover(db_path, conf, discord, apply=False, clock=time.time):
    """Server members holding a team role but unknown to the site (accepted
    on Discord before the site). Returns [(name, [role keys])]; with apply
    they become members, their roles recorded as already given."""
    by_id = {v: k for k, v in conf["roles"].items()}
    found, after = [], "0"
    while True:
        _, page = discord.call("GET", "/guilds/%s/members?limit=1000&after=%s"
                               % (discord.guild, after))
        if not page:
            break
        for m in page:
            keys = [by_id[r] for r in m.get("roles", []) if r in by_id]
            if keys and not m["user"].get("bot"):
                found.append((m["user"]["username"], m["user"]["id"], keys))
        if len(page) < 1000:
            break
        after = page[-1]["user"]["id"]
    conn = sqlite3.connect(db_path, timeout=15)
    out = []
    with closing(conn), conn:
        for name, uid, keys in found:
            if conn.execute("SELECT 1 FROM members WHERE discord = ? OR discord_id = ?",
                            (name, uid)).fetchone():
                continue
            out.append((name, keys))
            if apply:
                conn.execute("INSERT INTO members (discord, discord_id, roles, score,"
                             " start_reasons, joined_at) VALUES (?,?,?,?,?,?)",
                             (name, uid, json.dumps(["discord:" + k for k in keys]), 40,
                              json.dumps(["found by their Discord role: start 40 until staff "
                                          "reviews it"]), clock()))
    return out


def after_grants(db_path, conf, make_discord):
    """The other jobs of each run, each on its own: one failing (a locked
    database, Discord down) never stops the next. The board goes last, so it
    shows what this run changed."""
    def roster():
        team_avatars.sync_roster(db_path, make_discord(), conf["roles"])

    def activity():
        given = discord_activity.score_yesterday(db_path, make_discord())
        if given:
            log.info("Discord activity: %d points given", given)

    def good():
        discord = make_discord()
        discord_good.scan(db_path, discord, conf)
        discord_good.award(db_path, discord)

    def board():
        if conf.get("leaderboard_channel"):
            discord_activity.post_leaderboard(db_path, make_discord(), conf["leaderboard_channel"])

    for name, job in (("the Discord roster", roster), ("the Discord activity", activity),
                      ("the sanctions", lambda: sanctions.apply(db_path)),
                      ("the good things on Discord", good),
                      ("the inactivity rules", lambda: inactivity.apply(db_path)),
                      ("the Trust Score board", board)):
        try:
            job()
        except (OSError, ValueError, KeyError, TypeError, sqlite3.Error):
            log.warning("Could not run %s", name)


def _mark(conn, grant_id, state, error, clock):
    with conn:
        if state == "pending":
            conn.execute("UPDATE grants SET tries = tries + 1, error = ?, state = CASE WHEN"
                         " tries + 1 >= ? THEN 'failed' ELSE 'pending' END WHERE id = ?",
                         (error, MAX_TRIES, grant_id))
        else:
            conn.execute("UPDATE grants SET state = ?, error = ?, done_at = ? WHERE id = ?",
                         (state, error, clock(), grant_id))


def main(argv=None):
    import argparse
    p = argparse.ArgumentParser(description="Apply the queued Rift Team access on Discord.")
    p.add_argument("--db", default="/var/lib/rift-site/site.db")
    p.add_argument("--conf", default="/etc/rift-site/team-discord.json")
    p.add_argument("--discover", action="store_true",
                   help="list team members known only on Discord (add them with --apply)")
    p.add_argument("--apply", action="store_true")
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    with open(args.conf, encoding="utf-8") as f:
        conf = json.load(f)
    if "token_file" in conf:
        del conf["token_file"]
        log.warning("Ignoring obsolete token_file in team-discord.json")
    with open(TOKEN_FILE, encoding="utf-8") as f:
        token = f.read().strip()
    if not token:
        p.exit(1, "Discord bot token file is empty\n")
    if args.discover:
        for name, keys in discover(args.db, conf, Discord(token, conf["guild"]), args.apply):
            print("%s\t%s" % (name, ",".join(keys)))
        return 0
    out = run_once(args.db, conf, Discord(token, conf["guild"]))
    after_grants(args.db, conf, lambda: Discord(token, conf["guild"]))
    if any(out.values()):
        log.info("grants: %s", out)
    return 0
