"""Trust Score points lost for rules really broken.

RivenBot writes the sanctions of the Rift OS server that a person gave
(warn, timeout, kick, ban by a human moderator; never the bot's own auto-mod
or AI) to SANCTIONS_FILE. The grants worker reads it here: each sanction of a
team member costs PENALTY points once, at most DAY_MAX a day, the rest on the
following days. Only sanctions given after START count."""

import json
import logging
import time
from contextlib import closing

log = logging.getLogger(__name__)

SANCTIONS_FILE = "/var/lib/rift-team-sanctions/sanctions.json"
PENALTY = {"warn": 2, "timeout": 4, "kick": 8, "ban": 15}
DAY_MAX = 10
START = 1796860800      # 2026-12-10 00:00 UTC: nothing before is taken back


def _read(path):
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        items = data.get("sanctions") if isinstance(data, dict) else None
        return items if isinstance(items, list) else []
    except (OSError, ValueError):
        return []


def apply(db_path, path=SANCTIONS_FILE, clock=time.time, since=START):
    """Take the points of the sanctions not counted yet. Returns points taken."""
    from .applications import Store
    from .team import Team

    team = Team(Store(db_path), clock)
    taken = 0
    with closing(team._connect()) as conn:
        members = {r["discord_id"]: r["discord"] for r in conn.execute(
            "SELECT discord, discord_id FROM members WHERE status = 'active' AND discord_id IS NOT NULL")}
    for s in sorted(_read(path), key=lambda s: s.get("at") or 0):
        if not isinstance(s, dict):
            continue
        kind, user, sid, at = s.get("type"), str(s.get("user") or ""), str(s.get("id") or ""), s.get("at")
        name = members.get(user)
        if kind not in PENALTY or not name or not sid or not isinstance(at, int) or at < since:
            continue
        base = "sanction:%s#" % sid[:80]
        with closing(team._connect()) as conn:
            done = conn.execute(
                "SELECT COUNT(*), COALESCE(-SUM(points), 0) FROM member_events WHERE source LIKE ?",
                (base.replace("%", "") + "%",)).fetchone()
            today = -conn.execute(
                "SELECT COALESCE(SUM(points), 0) FROM member_events WHERE discord = ? AND by ="
                " 'moderation' AND at > ?", (name, clock() - 86400)).fetchone()[0]
        # a big sanction is taken in parts, one a day, so the score goes down slowly
        points = min(PENALTY[kind] - done[1], DAY_MAX - today)
        if points <= 0:
            continue
        reason = "Rule broken (%s): %s" % (kind, str(s.get("reason") or "no reason given")[:150])
        if team.add_event(name, -points, reason, "moderation", source=base + str(done[0] + 1)):
            taken += points
    if taken:
        log.info("sanctions: %d points taken", taken)
    return taken
