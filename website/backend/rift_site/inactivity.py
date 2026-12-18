"""Trust Score lost to inactivity, the minimum score each role needs, and the
slower start of someone who comes back after a removal. Every number of
these rules is here, and only here.

Active means anything that earns points (a merged pull request, a review, a
task done, 50 Discord messages in a day, points from staff), or a Discord day
with ACTIVE_MESSAGES messages, or coming back (accepted again, a role given
back). The clock starts at START at the earliest, and after an absence set
by staff.

    idle  1-7 days   nothing (a Discord message on day WARN_FIRST_DAYS)
    idle  8-14 days  -LOSS_SLOW a day
    idle 15+  days   -LOSS_FAST a day, never under 0
    idle 12+  days   score under ROLE_FLOOR + ROLE_WARN_MARGIN: a message
    idle 14+  days   score under ROLE_FLOOR, warned 2+ days ago: the role,
                     its Discord roles and badge are taken (suspended); it
                     comes back by itself at ROLE_FLOOR + ROLE_MARGIN

A removal (a role lost to inactivity, all access revoked by staff, the last
role taken by staff) makes the next return slower: back from a revoke with
RETURN_START_FACTOR of the new start score (never more than the score at the
removal), and automatic points halved while a role is suspended and for
RETURN_SLOW_DAYS after the return (times the number of removals, at most
RETURN_SLOW_MAX_DAYS). A staff removal whose note starts with BUG_PREFIX
(the panel's "removed because of a bug" box writes it) is the one exception."""

import calendar
import json
import logging
import sqlite3
import time
from contextlib import closing

log = logging.getLogger(__name__)

DAY = 86400
START = 1797465600            # 2026-12-17 00:00 UTC: nobody is idle before this
GRACE_DAYS = 7
FAST_AFTER_DAYS = 14
LOSS_SLOW, LOSS_FAST = 1, 2   # points a day, so never more than 2 a day
WARN_FIRST_DAYS = 5
ACTIVE_MESSAGES = 10          # a Discord day with this many messages counts as active

# site role -> minimum Trust Score; under it (after ROLE_IDLE_DAYS idle) the role goes
ROLE_FLOOR = {"beta": 10, "public-beta": 10, "other": 10, "beta-dev": 15,
              "translator": 15, "developer": 15, "moderator": 25}
EXEMPT_ROLES = ("team", "admin")   # given and taken by the owner only: never touched
ROLE_MARGIN = 5
ROLE_IDLE_DAYS = 14
ROLE_WARN_MARGIN = 6
ROLE_WARN_LEAD_DAYS = 2
AWAY_MAX_DAYS = 90

RETURN_START_FACTOR = 0.5
RETURN_SLOW_DAYS = 60
RETURN_SLOW_MAX_DAYS = 180
SLOW_SOURCES = ("gh-pr:", "gh-review:", "discord:", "task:")
BUG_PREFIX = "BUG:"

MEMBER_COLUMNS = (
    ("away_until", "REAL"), ("away_reason", "TEXT"),
    ("suspended", "TEXT NOT NULL DEFAULT '[]'"),
    ("removals", "INTEGER NOT NULL DEFAULT 0"), ("return_due", "INTEGER NOT NULL DEFAULT 0"),
    ("removed_score", "INTEGER"), ("last_removal", "TEXT"), ("returned_at", "REAL"),
    ("slow_until", "REAL"), ("slow_carry", "INTEGER NOT NULL DEFAULT 0"))


def ensure_columns(conn):
    """The columns these rules keep, added to an older database."""
    have = {r[1] for r in conn.execute("PRAGMA table_info(members)")}
    todo = [("members", n, k) for n, k in MEMBER_COLUMNS if n not in have]
    if "earned" not in {r[1] for r in conn.execute("PRAGMA table_info(member_events)")}:
        todo.append(("member_events", "earned", "INTEGER"))
    for table, name, kind in todo:
        try:
            conn.execute("ALTER TABLE %s ADD COLUMN %s %s" % (table, name, kind))
        except sqlite3.OperationalError as exc:   # the site and the worker started together
            if "duplicate column" not in str(exc):
                raise
    conn.commit()


def is_bug_note(note):
    """The only removal note that spares the return penalty: it starts with
    exactly BUG: (capitals, nothing before it)."""
    return isinstance(note, str) and note.startswith(BUG_PREFIX)


def slow_days(removals):
    return min(RETURN_SLOW_MAX_DAYS, RETURN_SLOW_DAYS * max(1, removals))


def is_slow(row, source, now):
    """Automatic points count half while a role is suspended or after a return."""
    if not source or not source.startswith(SLOW_SOURCES):
        return False
    return bool(json.loads(row["suspended"] or "[]")) or (row["slow_until"] or 0) > now


def _day_end(day):
    return calendar.timegm(time.strptime(day, "%Y-%m-%d")) + DAY


def last_active(conn, m, now, since=START):
    """When the member last did something that counts."""
    times = [m["joined_at"], m["returned_at"] or 0, since]
    if m["away_until"] and m["away_until"] <= now:
        times.append(m["away_until"])
    ev = conn.execute("SELECT MAX(at) FROM member_events WHERE discord = ? AND"
                      " (points > 0 OR earned > 0)", (m["discord"],)).fetchone()[0]
    times.append(ev or 0)
    if m["discord_id"]:
        try:
            day = conn.execute("SELECT MAX(day) FROM discord_activity WHERE discord_id = ? AND"
                               " messages >= ?", (m["discord_id"], ACTIVE_MESSAGES)).fetchone()[0]
        except sqlite3.OperationalError:    # the table comes with the first Discord count
            day = None
        if day:
            times.append(_day_end(day))
    return max(times)


def loss_for(idle):
    if idle <= GRACE_DAYS:
        return 0
    return LOSS_SLOW if idle <= FAST_AFTER_DAYS else LOSS_FAST


def rules():
    """The rules in both languages, for the staff panel."""
    floors = ", ".join("%s %d" % (r, n) for r, n in ROLE_FLOOR.items())
    pct = int(RETURN_START_FACTOR * 100)
    return {
        "en": [
            "Active = any point earned, or a Discord day with %d messages. Nothing is lost for "
            "%d days; then -%d a day until day %d, then -%d a day, never under 0. A message "
            "goes out on day %d." % (ACTIVE_MESSAGES, GRACE_DAYS, LOSS_SLOW, FAST_AFTER_DAYS,
                                     LOSS_FAST, WARN_FIRST_DAYS),
            "Minimum score per role: %s. After %d idle days and a warning %d days before, a "
            "role under its minimum is removed (Discord role, badge, panel access); it comes "
            "back by itself at minimum + %d." % (floors, ROLE_IDLE_DAYS, ROLE_WARN_LEAD_DAYS,
                                                  ROLE_MARGIN),
            "Away: set an absence (up to %d days) and nothing is lost meanwhile." % AWAY_MAX_DAYS,
            "Coming back after a removal: %d%% of the new start score (never more than the score "
            "at the removal), and automatic points count half for %d days per removal (at most "
            "%d)." % (pct, RETURN_SLOW_DAYS, RETURN_SLOW_MAX_DAYS),
            "Removed because of a bug? Tick \"Removed because of a bug\": the note then starts "
            "with %s and there is no return penalty. A note starting exactly with %s is the only "
            "exception; it does not erase a penalty from an earlier removal." % (BUG_PREFIX, BUG_PREFIX)],
        "fr": [
            "Actif = un point gagné, ou une journée Discord avec %d messages. Rien n'est perdu "
            "pendant %d jours ; puis -%d par jour jusqu'au jour %d, ensuite -%d par jour, jamais "
            "sous 0. Un message part au jour %d." % (ACTIVE_MESSAGES, GRACE_DAYS, LOSS_SLOW,
                                                    FAST_AFTER_DAYS, LOSS_FAST, WARN_FIRST_DAYS),
            "Score minimum par rôle : %s. Après %d jours sans activité et un avertissement %d "
            "jours avant, un rôle sous son minimum est retiré (rôle Discord, badge, accès au "
            "panneau) ; il revient tout seul à minimum + %d." % (floors, ROLE_IDLE_DAYS,
                                                                ROLE_WARN_LEAD_DAYS, ROLE_MARGIN),
            "Absence : posez une absence (%d jours au plus), rien n'est perdu pendant ce temps."
            % AWAY_MAX_DAYS,
            "Retour après un retrait : %d %% du nouveau score de départ (jamais plus que le score "
            "au retrait), et les points automatiques comptent à moitié pendant %d jours par "
            "retrait (%d au plus)." % (pct, RETURN_SLOW_DAYS, RETURN_SLOW_MAX_DAYS),
            "Retiré à cause d'un bug ? Cochez « Retrait dû à un bug » : la note commence alors "
            "par %s et il n'y a aucune pénalité de retour. Une note qui commence exactement par %s "
            "est la seule exception ; elle n'efface pas la pénalité d'un retrait plus ancien."
            % (BUG_PREFIX, BUG_PREFIX)]}


TEXTS = {
    "en": {
        "first": ("Hi {name}! We haven't seen any activity from you in the Rift Team for {days} "
                  "days. From day {grace_next} your Trust Score ({score}) goes down by {slow} a "
                  "day, then {fast} a day after day {fast_after}. A merged pull request, a "
                  "review, a task done or a Discord day with {msgs} messages stops it. Away for a "
                  "while? Ask an admin to set an absence for you."),
        "role": ("Hi {name}! Your Trust Score is {score} and your {role} role needs at least "
                 "{floor}. Without any activity, the role and its access will be removed in "
                 "{lead} days or more. Any contribution stops it."),
        "lost": ("Hi {name}, your {role} role was removed: no activity for a long time and a "
                 "Trust Score ({score}) under its minimum of {floor}. It comes back by itself at "
                 "{back}. Points count half for a while after a removal."),
    },
    "fr": {
        "first": ("Bonjour {name} ! Aucune activité de votre part dans la Rift Team depuis {days} "
                  "jours. À partir du jour {grace_next}, votre Trust Score ({score}) baisse de "
                  "{slow} par jour, puis de {fast} par jour après le jour {fast_after}. Une pull "
                  "request fusionnée, une revue, une tâche terminée ou une journée Discord avec "
                  "{msgs} messages l'arrête. Absent un moment ? Demandez à un admin de poser une "
                  "absence."),
        "role": ("Bonjour {name} ! Votre Trust Score est de {score} et votre rôle {role} demande "
                 "au moins {floor}. Sans activité, le rôle et ses accès seront retirés dans {lead} "
                 "jours ou plus. Toute contribution l'arrête."),
        "lost": ("Bonjour {name}, votre rôle {role} a été retiré : aucune activité depuis "
                 "longtemps et un Trust Score ({score}) sous son minimum de {floor}. Il revient "
                 "tout seul à {back}. Après un retrait, les points comptent à moitié pendant un "
                 "temps."),
    },
}


def notice_text(value, member):
    """The Discord message for a notice grant 'inactive:...', or None."""
    parts = value.split(":")
    if parts[0] != "inactive" or len(parts) < 2 or parts[1] not in ("first", "role", "lost"):
        return None
    role = parts[2] if len(parts) > 2 else ""
    if parts[1] != "first" and role not in ROLE_FLOOR:
        return None
    lang = "fr" if member.get("lang") == "fr" else "en"
    floor = ROLE_FLOOR.get(role, 0)
    return TEXTS[lang][parts[1]].format(
        name=member["discord"], days=WARN_FIRST_DAYS, grace_next=GRACE_DAYS + 1,
        score=member.get("score", 0), slow=LOSS_SLOW, fast=LOSS_FAST,
        fast_after=FAST_AFTER_DAYS, msgs=ACTIVE_MESSAGES, role=role, floor=floor,
        lead=ROLE_WARN_LEAD_DAYS, back=floor + ROLE_MARGIN)


def _once(team, conn, name, source, reason, notice):
    """A warning: its 0-point marker event and its Discord message, in one
    transaction (never a marker without the message). True when it is new."""
    with conn:
        n = conn.execute("INSERT OR IGNORE INTO member_events (discord, at, points, reason, by,"
                         " red, source) VALUES (?,?,0,?,'inactivity',0,?)",
                         (name, team.clock(), reason[:300], source)).rowcount
        if n:
            team._queue(conn, name, "notice", notice, "add")
    return n > 0


def _event_at(conn, source):
    row = conn.execute("SELECT at FROM member_events WHERE source = ?", (source,)).fetchone()
    return row[0] if row else None


def apply(db_path, clock=time.time, since=START):
    """One pass over the active members. Returns what was done."""
    from .applications import Store
    from .team import Team

    team = Team(Store(db_path), clock)
    out = {"lost": 0, "warned": 0, "suspended": 0, "restored": 0}
    with closing(team._connect()) as conn:
        ensure_columns(conn)
        names = [r[0] for r in conn.execute("SELECT discord FROM members WHERE status = 'active'")]
        for name in names:
            _member(team, conn, name, since, out)
    if any(out.values()):
        log.info("inactivity: %s", out)
    return out


def _site_roles(m):
    return [x[5:] for x in json.loads(m["roles"]) if x.startswith("site:")]


def _member(team, conn, name, since, out):
    now = team.clock()
    m = conn.execute("SELECT * FROM members WHERE discord = ?", (name,)).fetchone()
    if m is None or set(_site_roles(m)) & set(EXEMPT_ROLES):
        return
    for role in json.loads(m["suspended"] or "[]"):
        if m["score"] >= ROLE_FLOOR.get(role, 0) + ROLE_MARGIN and team.restore_role(name, role):
            out["restored"] += 1
    if (m["away_until"] and m["away_until"] > now) or m["frozen"]:
        return                      # away, or a red flag staff is dealing with
    m = conn.execute("SELECT * FROM members WHERE discord = ?", (name,)).fetchone()
    held = [r for r in _site_roles(m) if r in ROLE_FLOOR]
    if json.loads(m["suspended"] or "[]") and not held:
        return                      # nothing more to lose: the score stays where it is
    last = last_active(conn, m, now, since)
    idle = int((now - last) // DAY)
    key, cycle = m["discord_id"] or name, int(last)
    first = "inactive-warn:first:%s:%d" % (key, cycle)
    if idle >= WARN_FIRST_DAYS and _once(team, conn, name, first,
                                         "warned: no activity for %d days" % idle,
                                         "inactive:first"):
        out["warned"] += 1
    score = m["score"]
    loss = min(loss_for(idle), score)
    if loss and _event_at(conn, first) is not None:
        day = time.strftime("%Y-%m-%d", time.gmtime(now))
        if team.add_event(name, -loss, "Inactive for %d days" % idle, "inactivity",
                          source="inactive:%s:%s" % (day, key)):
            score -= loss
            out["lost"] += loss
    for role in held:
        _role_floor(team, conn, name, role, score, idle, key, cycle, out)


def _role_floor(team, conn, name, role, score, idle, key, cycle, out):
    floor = ROLE_FLOOR[role]
    warn = "inactive-warn:role:%s:%s:%d" % (role, key, cycle)
    if (score < floor + ROLE_WARN_MARGIN and idle >= ROLE_IDLE_DAYS - ROLE_WARN_LEAD_DAYS
            and _once(team, conn, name, warn, "warned: %s role at risk (score %d, minimum %d)"
                      % (role, score, floor), "inactive:role:" + role)):
        out["warned"] += 1
    warned_at = _event_at(conn, warn)
    if (score < floor and idle >= ROLE_IDLE_DAYS and warned_at is not None
            and team.clock() - warned_at >= ROLE_WARN_LEAD_DAYS * DAY
            and team.suspend_role(name, role, score, floor)):
        out["suspended"] += 1
