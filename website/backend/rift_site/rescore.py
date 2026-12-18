"""The new Trust Score scale (2026-12-11) on the points already given.

plan() is a dry run: for each active member, the score now and the score the
new rules would have given, event by event. Only these change:
  - merged pull requests and reviews: the value rift-forge computes for each
    (`python3 -m github.sync assess --dump prs.json`); a PR or review missing
    from that file keeps its points;
  - Discord message volume: PER_POINT messages for a point, WEEK_MAX a week.
Staff points, sanctions, inactivity, tasks and the start score stay as they are.
apply() (owner's go only) adds one Rebalance line per member, once."""

import re
import time
from contextlib import closing

from . import discord_activity as da

NEW_SCALE_START = "2026-12-11T00:00:00Z"   # rift-forge github/value.py: PRs after it are paid by value already

TAG = "rebalance:2026-12:"
VOLUME = re.compile(r"discord:(\d{4}-\d{2}-\d{2}):")
COUNT = re.compile(r"Discord: (\d+) messages")
DAY = 86400


def _day(day):
    return time.mktime(time.strptime(day, "%Y-%m-%d")) // DAY


def _member_changes(events, github, prs):
    """[(what, old, new)] for one member's events."""
    changes, pr_old, volume = [], {}, []
    reverted = {re.match(r"gh-revert:([\w.-]+#\d+)", e["source"]).group(1) for e in events
                if (e["source"] or "").startswith("gh-revert:")}
    prs = {ref: pr for ref, pr in prs.items()
           if ref not in reverted and (pr.get("merged_at") or "") < NEW_SCALE_START}
    for e in events:
        source = e["source"] or ""
        if source.startswith("gh-pr:"):
            ref = source[len("gh-pr:"):].split("~")[0]
            pr_old[ref] = pr_old.get(ref, 0) + e["points"]
        elif source.startswith("gh-review:"):
            ref, login = source[len("gh-review:"):].rsplit(":", 1)
            if ref in prs:
                new = 0 if prs[ref].get("reverted") else int((prs[ref].get("reviews") or {}).get(login, 0))
                changes.append(("review of " + ref, e["points"], new))
        elif VOLUME.match(source) and COUNT.match(e["reason"]):
            volume.append((VOLUME.match(source).group(1), int(COUNT.match(e["reason"]).group(1)),
                           e["points"]))
    for ref, old in pr_old.items():
        if ref in prs and (prs[ref].get("author") or "").lower() == (github or "").lower():
            new = 0 if prs[ref].get("reverted") else int(prs[ref]["points"])
            changes.append(("PR " + ref, old, new))
    week = []
    for day, count, old in sorted(volume):
        n = _day(day)
        week = [(d, p) for d, p in week if n - d < 7]
        new = max(0, min(da.DAY_MAX, count // da.PER_POINT, da.WEEK_MAX - sum(p for _, p in week)))
        week.append((n, new))
        changes.append(("Discord %s (%d messages)" % (day, count), old, new))
    return [c for c in changes if c[1] != c[2]]


def plan(db_path, prs=None):
    from .applications import Store
    from .team import Team

    prs = prs or {}
    team = Team(Store(db_path))
    out = []
    with closing(team._connect()) as conn:
        for m in conn.execute("SELECT discord, github, score, frozen FROM members"
                              " WHERE status = 'active' ORDER BY discord").fetchall():
            events = conn.execute("SELECT points, reason, source FROM member_events WHERE discord = ?"
                                  " ORDER BY at, id", (m["discord"],)).fetchall()
            done = any((e["source"] or "").startswith(TAG) for e in events)
            changes = [] if done else _member_changes(events, m["github"], prs)
            delta = sum(new - old for _, old, new in changes)
            new = m["score"] if m["frozen"] else max(0, m["score"] + delta)
            out.append({"discord": m["discord"], "old": m["score"], "new": new, "delta": delta,
                        "frozen": bool(m["frozen"]), "done": done, "changes": changes})
    return out


def table(rows):
    lines = ["%-20s %11s  %s" % ("member", "old -> new", "what changes")]
    for r in sorted(rows, key=lambda r: (-r["old"], r["discord"])):
        what = "; ".join("%s %+d -> %+d" % c for c in r["changes"]) or "nothing"
        if r["frozen"]:
            what += " (frozen: not moved)"
        if r["done"]:
            what = "already rebalanced"
        lines.append("%-20s %4d -> %-4d %s" % (r["discord"], r["old"], r["new"], what))
    return "\n".join(lines)


def apply(db_path, rows, clock=time.time):
    """One Rebalance line per member whose score moves. Returns how many."""
    from .applications import Store
    from .team import Team

    team = Team(Store(db_path), clock)
    n = 0
    with closing(team._connect()) as conn, conn:
        for r in rows:
            if r["done"] or r["frozen"] or r["new"] == r["old"]:
                continue
            source = TAG + r["discord"]
            if conn.execute("SELECT 1 FROM member_events WHERE source = ?", (source,)).fetchone():
                continue
            if not conn.execute("UPDATE members SET score = ? WHERE discord = ? AND score = ?",
                                (r["new"], r["discord"], r["old"])).rowcount:
                continue                      # the score moved since the plan: run it again
            n += 1
            team._event(conn, r["discord"], r["new"] - r["old"],
                        "Rebalance to the value scale: %d -> %d (%s)" % (
                            r["old"], r["new"], "; ".join("%s %+d -> %+d" % c for c in r["changes"])),
                        "rebalance", source=source)
    return n
