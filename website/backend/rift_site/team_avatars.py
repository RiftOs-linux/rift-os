"""Refresh the local Discord avatars from the privileged grants worker."""

import json
import logging
import os
import re
import sqlite3
import tempfile
import time
import urllib.request
from contextlib import closing
from pathlib import Path

FILENAME = r"[0-9]{1,20}\.png"
MAX_BYTES = 512 * 1024
DAY = 24 * 60 * 60
CDN = "https://cdn.discordapp.com"
USER_AGENT = "DiscordBot (https://www.rift.example, 1.0)"
ROSTER_FILE = "discord-roster.json"
DISCORD_GROUPS = {
    "admin": ("team",),
    "team": ("team",),
    "moderator": ("moderators",),
    "senior_moderator": ("moderators",),
    "rift_developer": ("developers",),
    "senior_developer": ("developers",),
    "translator": ("translators",),
    "senior_translator": ("translators",),
    "contributor": ("contributors",),
    "beta_tester": ("testers",),
    "public_beta_tester": ("testers",),
    "beta_tester_dev": ("developers", "testers"),
    "senior_tester": ("testers",),
    "og_tester": ("testers",),
}
PNG = b"\x89PNG\r\n\x1a\n"
log = logging.getLogger(__name__)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _refresh_one(discord, opener, user_id, target, member=None):
    if member is None:
        status, member = discord.call("GET", f"/guilds/{discord.guild}/members/{user_id}")
        if status == 404:
            target.unlink(missing_ok=True)
        if status != 200:
            return

    guild_avatar = member.get("avatar")
    avatar = guild_avatar or member.get("user", {}).get("avatar")
    if not avatar:
        target.unlink(missing_ok=True)
        return
    if not re.fullmatch(r"(?:a_)?[0-9a-f]{32}", avatar):
        return
    path = (f"guilds/{discord.guild}/users/{user_id}/avatars" if guild_avatar
            else f"avatars/{user_id}")
    request = urllib.request.Request(
        f"{CDN}/{path}/{avatar}.png?size=128", headers={"User-Agent": USER_AGENT},
    )
    with opener.open(request, timeout=15) as response:
        body = response.read(MAX_BYTES + 1)
    if len(body) > MAX_BYTES or not body.startswith(PNG):
        return
    _write(target, body, 0o644)


def _write(target, body, mode, timestamp=None):
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as temporary:
        staged = Path(temporary.name)
        try:
            temporary.write(body)
            temporary.flush()
            os.fchmod(temporary.fileno(), mode)
            if timestamp is not None:
                os.utime(temporary.fileno(), (timestamp, timestamp))
            staged.replace(target)
        finally:
            staged.unlink(missing_ok=True)


def sync_roster(db_path, discord, configured_roles):
    """Publish a complete Discord roster only after every page of members succeeds."""
    allowed = {
        str(role_id): DISCORD_GROUPS[key]
        for key, role_id in configured_roles.items() if key in DISCORD_GROUPS
    }
    status, roles = discord.call("GET", f"/guilds/{discord.guild}/roles")
    if status != 200:
        log.warning("Discord team roles unavailable")
        return
    for role in roles:
        if role["name"].casefold() == "og tester":
            allowed.setdefault(role["id"], ("testers",))
    role_names = {
        role["id"]: role["name"]
        for role in sorted(roles, key=lambda role: -role.get("position", 0))
        if role["id"] in allowed and role["name"].casefold() not in {"member", "@everyone"}
    }
    if not role_names:
        log.warning("No public Discord role IDs configured")
        return

    roster = []
    members = {}
    after = "0"
    while True:
        status, page = discord.call(
            "GET", f"/guilds/{discord.guild}/members?limit=1000&after={after}",
        )
        if status != 200:
            log.warning("Discord team members unavailable")
            return
        for member in page:
            user = member["user"]
            uid = user["id"]
            if user.get("bot") or not re.fullmatch(r"[0-9]{1,20}", uid):
                continue
            assigned = set(member["roles"])
            matched = [role for role in role_names if role in assigned]
            if matched:
                members[uid] = member
                groups = sorted({group for role in matched for group in allowed[role]})
                roster.append((user["username"], uid, groups, [role_names[role] for role in matched]))
        if len(page) < 1000:
            break
        after = page[-1]["user"]["id"]

    directory = Path(db_path).parent / "team-avatars"
    directory.mkdir(mode=0o755, exist_ok=True)
    if directory.is_symlink():
        return
    roster.sort(key=lambda row: (row[0].casefold(), row[1]))
    _write(directory / ROSTER_FILE, json.dumps(roster).encode(), 0o644)
    refresh(db_path, discord, members=members)


def refresh(db_path, discord, opener=None, clock=time.time, members=None):
    try:
        if members is None:
            with closing(sqlite3.connect(db_path, timeout=15)) as conn:
                active = {row[0] for row in conn.execute(
                    "SELECT discord_id FROM members WHERE status = 'active'"
                    " AND discord_id IS NOT NULL") if re.fullmatch(r"[0-9]+", row[0])}
        else:
            active = members.keys()
        directory = Path(db_path).parent / "team-avatars"
        directory.mkdir(mode=0o755, exist_ok=True)
        if directory.is_symlink():
            return
        for file in directory.iterdir():
            match = re.fullmatch(r"([0-9]+)\.(?:png|checked)", file.name)
            if match and match[1] not in active:
                file.unlink(missing_ok=True)
        if not re.fullmatch(r"[0-9]+", discord.guild):
            return
        opener = opener or urllib.request.build_opener(NoRedirect())
        for user_id in sorted(active):
            try:
                stamp = directory / f"{user_id}.checked"
                now = clock()
                if stamp.exists() and now - stamp.stat().st_mtime < DAY:
                    continue
                _write(stamp, b"", 0o600, timestamp=now)
                _refresh_one(discord, opener, user_id, directory / f"{user_id}.png",
                             None if members is None else members[user_id])
            except Exception:
                log.warning("Could not refresh a team avatar")
    except Exception:
        log.warning("Could not update team avatars")
