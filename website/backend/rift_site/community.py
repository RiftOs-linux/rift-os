"""Live member counters for the Community page.

Prefers Rift Community (Matrix) via `stats_url` (e.g.
https://community.rift.example/api/stats) and falls back to Discord's public
invite endpoint when only a Discord invite is configured. The browser never
talks directly to Discord."""

import json
import re
import threading
import time
import urllib.error
import urllib.request

TTL = 600
TIMEOUT = 8
CODE = re.compile(r"^[A-Za-z0-9-]{2,32}$")


class Community:
    def __init__(self, invite, clock=time.time, opener=None, stats_url=None):
        self.invite = invite if isinstance(invite, str) and CODE.match(invite) else None
        self.stats_url = (
            stats_url.strip()
            if isinstance(stats_url, str) and stats_url.strip().startswith(("https://", "http://127.0.0.1:", "http://localhost:"))
            else None
        )
        self.clock = clock
        self.opener = opener or urllib.request.build_opener()
        self.cached = None          # (time, payload)
        self.lock = threading.Lock()

    def _fetch_matrix(self):
        req = urllib.request.Request(self.stats_url, headers={"Accept": "application/json",
                                                              "User-Agent": "rift.example"})
        try:
            with self.opener.open(req, timeout=TIMEOUT) as r:
                data = json.loads(r.read(100_000))
        except (urllib.error.HTTPError, OSError, ValueError):
            return None
        if not isinstance(data, dict) or not data.get("ok"):
            return None
        members = data.get("members")
        if not isinstance(members, int) or not (0 <= members < 10_000_000):
            return None
        name = data.get("name") if isinstance(data.get("name"), str) else "Rift OS"
        url = data.get("url") if isinstance(data.get("url"), str) and data["url"].startswith("https://") else "https://community.rift.example"
        return {"ok": True, "name": name[:100], "members": members, "online": data.get("online", 0),
                "invite": url}

    def _fetch_discord(self):
        url = "https://discord.com/api/v10/invites/%s?with_counts=true" % self.invite
        req = urllib.request.Request(url, headers={"Accept": "application/json",
                                                   "User-Agent": "rift.example"})
        try:
            with self.opener.open(req, timeout=TIMEOUT) as r:
                data = json.loads(r.read(200_000))
        except (urllib.error.HTTPError, OSError, ValueError):
            return None
        if not isinstance(data, dict):
            return None
        guild = data.get("guild") if isinstance(data.get("guild"), dict) else {}
        members, online = data.get("approximate_member_count"), data.get("approximate_presence_count")
        if not all(isinstance(n, int) and 0 <= n < 10_000_000 for n in (members, online)):
            return None
        name = guild.get("name") if isinstance(guild.get("name"), str) else ""
        return {"ok": True, "name": name[:100], "members": members, "online": online,
                "invite": "https://discord.gg/" + self.invite}

    def _fetch(self):
        if self.stats_url:
            res = self._fetch_matrix()
            if res:
                return res
        if self.invite:
            return self._fetch_discord()
        return None

    def status(self):
        """(http status, payload)."""
        if not self.stats_url and not self.invite:
            return 503, {"ok": False, "error": "not_configured"}
        now = self.clock()
        with self.lock:
            if self.cached and now - self.cached[0] < TTL:
                return 200, self.cached[1]
        fresh = self._fetch()
        with self.lock:
            if fresh:
                self.cached = (now, fresh)
                return 200, fresh
            if self.cached:
                return 200, self.cached[1]     # an older number beats an error
        return 502, {"ok": False, "error": "unavailable"}
