"""Optional OAuth 2.0 ("Connect with Discord" / "Connect with GitHub") for the
"Join the team" forms.

Secrets live only in root-owned env files (/etc/rift-site/discord-oauth.env and
/etc/rift-site/github-oauth.env, or systemd credentials). Access tokens are
exchanged server-side, used once to read the user's verified identity, and
immediately discarded. Only the verified id and username are held in a short-
lived HttpOnly session cookie until the application is submitted or expires."""

import base64
import hashlib
import json
import logging
import os
import re
import secrets
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass

from .applications import discord_name, github_login

log = logging.getLogger(__name__)

COOKIE_NAME = "rift_join_oauth"
PROVIDERS = ("discord", "github")
STATE_TTL = 600          # 10 minutes for an in-flight OAuth round-trip
SESSION_TTL = 1800       # 30 minutes to finish filling out the application form
MAX_SESSIONS = 2000
MAX_STATES = 2000
TIMEOUT = 10
USER_AGENT = "RiftLinuxSite/1.0 (+https://rift.example)"

# Only redirect back to one of the "Join the team" pages on this site
# (the role pages, or the Team pages of the new site).
SAFE_RETURN = re.compile(r"^/(?:(?:en/join|rejoindre)(?:/[a-z0-9-]+)?|equipe|en/team)/$")
SESSION_ID = re.compile(r"^[A-Za-z0-9_-]{24,96}$")

DISCORD_AUTHORIZE = "https://discord.com/oauth2/authorize"
DISCORD_TOKEN = "https://discord.com/api/v10/oauth2/token"
DISCORD_ME = "https://discord.com/api/v10/users/@me"

GITHUB_AUTHORIZE = "https://github.com/login/oauth/authorize"
GITHUB_TOKEN = "https://github.com/login/oauth/access_token"
GITHUB_ME = "https://api.github.com/user"


@dataclass(frozen=True)
class ProviderCreds:
    client_id: str
    client_secret: str


def _parse_env(path: str) -> dict[str, str]:
    values: dict[str, str] = {}
    with open(path, encoding="utf-8") as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, val = line.partition("=")
            key = key.strip()
            val = val.strip()
            if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
                val = val[1:-1]
            values[key] = val
    return values


def load_provider(paths, id_key: str, secret_key: str) -> ProviderCreds | None:
    for path in paths or ():
        if not path or not os.path.isfile(path):
            continue
        try:
            env = _parse_env(path)
        except OSError:
            continue
        cid = (env.get(id_key) or "").strip()
        secret = (env.get(secret_key) or "").strip()
        if cid and secret:
            return ProviderCreds(cid, secret)
    return None


def safe_return_path(raw: str | None) -> str:
    if isinstance(raw, str) and SAFE_RETURN.fullmatch(raw):
        return raw
    return "/en/join/"


def _pkce_challenge(verifier: str) -> str:
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")


def parse_cookie(header: str | None) -> str | None:
    if not header:
        return None
    for part in header.split(";"):
        name, sep, value = part.strip().partition("=")
        if sep and name == COOKIE_NAME and SESSION_ID.fullmatch(value):
            return value
    return None


class JoinOAuth:
    """In-memory ephemeral OAuth state and verified identity store."""

    def __init__(self, base_url: str, discord_paths=(), github_paths=(),
                 clock=time.time, opener=None):
        self.base_url = base_url.rstrip("/")
        self.providers: dict[str, ProviderCreds] = {}
        discord = load_provider(discord_paths, "DISCORD_CLIENT_ID", "DISCORD_CLIENT_SECRET")
        if discord:
            self.providers["discord"] = discord
        github = load_provider(github_paths, "GITHUB_CLIENT_ID", "GITHUB_CLIENT_SECRET")
        if github:
            self.providers["github"] = github
        self.clock = clock
        self.opener = opener or urllib.request.build_opener()
        self._lock = threading.Lock()
        self._sessions: dict[str, dict] = {}
        self._states: dict[str, dict] = {}

    def available(self) -> dict[str, bool]:
        return {p: p in self.providers for p in PROVIDERS}

    def callback_url(self, provider: str) -> str:
        return f"{self.base_url}/api/oauth/{provider}/callback"

    def _prune(self, now: float) -> None:
        self._sessions = {k: v for k, v in self._sessions.items() if v["exp"] > now}
        self._states = {k: v for k, v in self._states.items() if v["exp"] > now}

    def _ensure_session(self, sid: str | None, now: float) -> tuple[str, dict]:
        if sid and sid in self._sessions and self._sessions[sid]["exp"] > now:
            sess = self._sessions[sid]
            sess["exp"] = now + SESSION_TTL
            return sid, sess
        if len(self._sessions) >= MAX_SESSIONS:
            oldest = min(self._sessions, key=lambda k: self._sessions[k]["exp"])
            self._sessions.pop(oldest, None)
        new_sid = secrets.token_urlsafe(32)
        sess = {"exp": now + SESSION_TTL, "discord": None, "github": None}
        self._sessions[new_sid] = sess
        return new_sid, sess

    def status(self, sid: str | None) -> dict:
        now = self.clock()
        with self._lock:
            self._prune(now)
            sess = self._sessions.get(sid) if sid else None
            connected = {
                "discord": dict(sess["discord"]) if sess and sess.get("discord") else None,
                "github": dict(sess["github"]) if sess and sess.get("github") else None,
            }
        return {"providers": self.available(), "connected": connected}

    def connected(self, sid: str | None) -> dict[str, dict | None]:
        return self.status(sid)["connected"]

    def disconnect(self, sid: str | None, provider: str) -> bool:
        if provider not in PROVIDERS or not sid:
            return False
        now = self.clock()
        with self._lock:
            self._prune(now)
            sess = self._sessions.get(sid)
            if not sess:
                return False
            sess[provider] = None
            return True

    def clear(self, sid: str | None) -> None:
        if not sid:
            return
        with self._lock:
            self._sessions.pop(sid, None)

    def start(self, provider: str, sid: str | None, return_to: str | None) -> tuple[str, str] | None:
        """Return (session_id, authorize_url) or None when provider is not configured."""
        creds = self.providers.get(provider)
        if creds is None:
            return None
        now = self.clock()
        ret = safe_return_path(return_to)
        state = secrets.token_urlsafe(32)
        verifier = secrets.token_urlsafe(48) if provider == "discord" else None
        with self._lock:
            self._prune(now)
            sid, _ = self._ensure_session(sid, now)
            if len(self._states) >= MAX_STATES:
                oldest = min(self._states, key=lambda k: self._states[k]["exp"])
                self._states.pop(oldest, None)
            self._states[state] = {
                "provider": provider,
                "sid": sid,
                "return": ret,
                "verifier": verifier,
                "exp": now + STATE_TTL,
            }
        if provider == "discord":
            params = {
                "client_id": creds.client_id,
                "redirect_uri": self.callback_url("discord"),
                "response_type": "code",
                "scope": "identify",
                "state": state,
                "code_challenge": _pkce_challenge(verifier),
                "code_challenge_method": "S256",
            }
            return sid, DISCORD_AUTHORIZE + "?" + urllib.parse.urlencode(params)
        params = {
            "client_id": creds.client_id,
            "redirect_uri": self.callback_url("github"),
            "scope": "read:user",
            "state": state,
        }
        return sid, GITHUB_AUTHORIZE + "?" + urllib.parse.urlencode(params)

    def finish(self, provider: str, sid: str | None, code: str | None,
               state: str | None) -> tuple[str, bool]:
        """Consume OAuth state, verify identity with provider, return (redirect_path, ok)."""
        creds = self.providers.get(provider)
        now = self.clock()
        with self._lock:
            self._prune(now)
            entry = self._states.pop(state, None) if state else None
        if not entry:
            return "/en/join/", False
        ret = entry["return"]
        if (creds is None or not sid or entry["sid"] != sid
                or entry["provider"] != provider or not code or len(code) > 512):
            return ret, False
        try:
            identity = (self._exchange_discord(creds, code, entry["verifier"])
                        if provider == "discord"
                        else self._exchange_github(creds, code))
        except Exception as exc:
            log.warning("%s OAuth callback failed (%s)", provider, type(exc).__name__)
            return ret, False
        if not identity:
            return ret, False
        with self._lock:
            self._prune(now)
            _, sess = self._ensure_session(sid, now)
            sess[provider] = identity
        return ret, True

    def _post_form(self, url: str, fields: dict[str, str], accept_json: bool = True) -> dict:
        headers = {
            "Content-Type": "application/x-www-form-urlencoded",
            "User-Agent": USER_AGENT,
        }
        if accept_json:
            headers["Accept"] = "application/json"
        req = urllib.request.Request(
            url, data=urllib.parse.urlencode(fields).encode("utf-8"),
            method="POST", headers=headers,
        )
        with self.opener.open(req, timeout=TIMEOUT) as r:
            return json.loads(r.read(65536))

    def _get_json(self, url: str, token: str, scheme: str = "Bearer") -> dict:
        req = urllib.request.Request(url, headers={
            "Authorization": f"{scheme} {token}",
            "Accept": "application/json",
            "User-Agent": USER_AGENT,
        })
        with self.opener.open(req, timeout=TIMEOUT) as r:
            return json.loads(r.read(65536))

    def _exchange_discord(self, creds: ProviderCreds, code: str, verifier: str) -> dict | None:
        tok = self._post_form(DISCORD_TOKEN, {
            "client_id": creds.client_id,
            "client_secret": creds.client_secret,
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": self.callback_url("discord"),
            "code_verifier": verifier,
        })
        access = tok.get("access_token")
        if not isinstance(access, str) or not access:
            return None
        user = self._get_json(DISCORD_ME, access, "Bearer")
        uid = str(user.get("id") or "")
        if not re.fullmatch(r"[0-9]{1,20}", uid):
            return None
        username = discord_name(user.get("username"))
        if not username:
            return None
        return {"id": uid, "username": username}

    def _exchange_github(self, creds: ProviderCreds, code: str) -> dict | None:
        tok = self._post_form(GITHUB_TOKEN, {
            "client_id": creds.client_id,
            "client_secret": creds.client_secret,
            "code": code,
            "redirect_uri": self.callback_url("github"),
        })
        access = tok.get("access_token")
        if not isinstance(access, str) or not access:
            return None
        user = self._get_json(GITHUB_ME, access, "Bearer")
        uid = str(user.get("id") or "")
        if not re.fullmatch(r"[0-9]{1,20}", uid):
            return None
        login = github_login(user.get("login"))
        if not login:
            return None
        return {"id": uid, "username": login}
