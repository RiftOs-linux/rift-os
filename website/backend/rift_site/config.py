"""Settings, read once from the environment the systemd unit gives us."""

import ipaddress
import os
from dataclasses import dataclass, field

DEFAULT_SMTP_ENV = "/etc/rift-site/smtp.env"
DEFAULT_TLS_NAME = "mail.example.org"
DEFAULT_SENDER = "Rift OS <bonjour@rift.example>"
DEFAULT_BUG_WEBHOOK = "/etc/rift-site/bug-webhook"
DEFAULT_BUG_REVIEW_WEBHOOK = "/etc/rift-site/bug-review-webhook"
# the Discord webhook of the private staff channel told about each application
DEFAULT_JOIN_WEBHOOK = "/etc/rift-site/join-webhook"
# the staff panel's admin token (a secret), used until staff accounts exist
DEFAULT_STAFF_TOKEN = "/etc/rift-site/staff-token"
DEFAULT_DISCORD_OAUTH_ENV = "/etc/rift-site/discord-oauth.env"
DEFAULT_GITHUB_OAUTH_ENV = "/etc/rift-site/github-oauth.env"
DEFAULT_DISCORD_INVITE = "rift"


@dataclass(frozen=True)
class SmtpSettings:
    host: str
    port: int
    user: str
    password: str = field(repr=False)
    sender: str = DEFAULT_SENDER


@dataclass(frozen=True)
class Config:
    db_path: str
    site_url: str = "https://www.rift.example"
    listen_host: str = "127.0.0.1"
    listen_port: int = 8081
    smtp_env_paths: tuple = (DEFAULT_SMTP_ENV,)
    smtp_tls_name: str = DEFAULT_TLS_NAME
    smtp_cafile: str | None = None
    trusted_proxies: tuple = ("127.0.0.1", "::1")
    # the help bubble: an Ollama server; unset, the bubble answers 503
    support_ollama_url: str | None = None
    support_model: str = "TechoriftAI:latest"
    # the Discord webhook of the #bugs forum (a secret, never logged)
    bug_webhook_paths: tuple = ()
    bug_review_paths: tuple = ()
    # the #bugs topics, read from the Discord bot's API
    bugs_api_url: str | None = None
    bugs_guild: str | None = None
    # "Join the team": the staff channel webhook (a secret, never logged)
    join_webhook_paths: tuple = ()
    staff_token_paths: tuple = ()
    # other lab machines (the account server applies Rift account badges)
    team_internal_token_paths: tuple = ()
    team_internal_ips: tuple = ("192.168.8.219",)
    team_github_ips: tuple = ("192.168.8.213",)       # the GitHub tool on VM 114
    # public half of the account server's key for Rift Team panel sign-in tickets
    staff_ticket_key_paths: tuple = ("/etc/rift-site/staff-ticket.pub",)
    site_ticket_key_paths: tuple = ("/etc/rift-site/site-ticket.pub",)
    # the Rift account server, to sign an application with an account;
    # unset while accounts are not online, and the form asks for an email
    account_api_url: str | None = None
    # the invite code whose public numbers the Community page shows
    discord_invite: str | None = None
    # Rift Community (Matrix) stats URL; replaces Discord invite counts once live
    community_stats_url: str | None = None
    # optional OAuth credentials for "Connect with Discord" / "Connect with GitHub" on Join forms
    discord_oauth_paths: tuple = ()
    github_oauth_paths: tuple = ()
    oauth_base_url: str | None = None
    # "Join the team" needs a linked Discord account: "auto" = when the Discord
    # OAuth client is configured, "1" = always, "0" = never (the typed name is kept)
    join_require_discord: str = "auto"

    @classmethod
    def from_env(cls, env=None) -> "Config":
        env = os.environ if env is None else env
        state = env.get("STATE_DIRECTORY", "/var/lib/rift-site").split(":")[0]
        db = env.get("RIFT_SITE_DB") or os.path.join(state, "site.db")

        url = env.get("RIFT_SITE_URL", "https://www.rift.example").rstrip("/")
        if not url.startswith("https://"):
            raise ValueError("RIFT_SITE_URL must be https")

        host = env.get("RIFT_SITE_HOST", "127.0.0.1")
        if not ipaddress.ip_address(host).is_loopback:
            raise ValueError("the backend only listens on loopback")
        port = int(env.get("RIFT_SITE_PORT", "8081"))

        # systemd copies /etc/rift-site/ into the credentials directory;
        # a directory credential "smtp" gives one file per entry, smtp_<name>
        paths = []
        creds = env.get("CREDENTIALS_DIRECTORY")
        if creds:
            paths += [os.path.join(creds, "smtp_smtp.env"), os.path.join(creds, "smtp")]
        paths.append(env.get("RIFT_SITE_SMTP_ENV", DEFAULT_SMTP_ENV))
        bug_paths = [os.path.join(creds, "smtp_bug-webhook")] if creds else []
        bug_paths.append(env.get("RIFT_SITE_BUG_WEBHOOK", DEFAULT_BUG_WEBHOOK))
        review_paths = [os.path.join(creds, "smtp_bug-review-webhook")] if creds else []
        review_paths.append(env.get("RIFT_SITE_BUG_REVIEW_WEBHOOK", DEFAULT_BUG_REVIEW_WEBHOOK))
        join_paths = [os.path.join(creds, "smtp_join-webhook")] if creds else []
        join_paths.append(env.get("RIFT_SITE_JOIN_WEBHOOK", DEFAULT_JOIN_WEBHOOK))
        staff_paths = [os.path.join(creds, "smtp_staff-token")] if creds else []
        staff_paths.append(env.get("RIFT_SITE_STAFF_TOKEN", DEFAULT_STAFF_TOKEN))
        discord_oauth_paths = [os.path.join(creds, "smtp_discord-oauth.env")] if creds else []
        discord_oauth_paths.append(env.get("RIFT_DISCORD_OAUTH_ENV", DEFAULT_DISCORD_OAUTH_ENV))
        github_oauth_paths = [os.path.join(creds, "smtp_github-oauth.env")] if creds else []
        github_oauth_paths.append(env.get("RIFT_GITHUB_OAUTH_ENV", DEFAULT_GITHUB_OAUTH_ENV))
        oauth_base = (env.get("RIFT_OAUTH_BASE_URL") or "").strip().rstrip("/") or None
        if oauth_base and not oauth_base.startswith("https://"):
            raise ValueError("RIFT_OAUTH_BASE_URL must be https")

        return cls(
            db_path=db,
            site_url=url,
            listen_host=host,
            listen_port=port,
            smtp_env_paths=tuple(paths),
            smtp_tls_name=env.get("SMTP_TLS_NAME", DEFAULT_TLS_NAME),
            smtp_cafile=env.get("RIFT_SITE_SMTP_CAFILE") or None,
            support_ollama_url=support_url(env.get("RIFT_SUPPORT_OLLAMA_URL")),
            support_model=env.get("RIFT_SUPPORT_MODEL") or "TechoriftAI:latest",
            bug_webhook_paths=tuple(bug_paths),
            bug_review_paths=tuple(review_paths),
            bugs_api_url=support_url(env.get("RIFT_BUGS_API_URL")),
            bugs_guild=env.get("RIFT_BUGS_GUILD") if (env.get("RIFT_BUGS_GUILD") or "").isdigit() else None,
            join_webhook_paths=tuple(join_paths),
            staff_token_paths=tuple(staff_paths),
            staff_ticket_key_paths=tuple(
                ([os.path.join(creds, "smtp_staff-ticket.pub")] if creds else [])
                + [env.get("RIFT_SITE_STAFF_TICKET_KEY", "/etc/rift-site/staff-ticket.pub")]),
            site_ticket_key_paths=tuple(
                ([os.path.join(creds, "smtp_site-ticket.pub")] if creds else [])
                + [env.get("RIFT_SITE_SITE_TICKET_KEY", "/etc/rift-site/site-ticket.pub")]),
            team_internal_token_paths=tuple(
                ([os.path.join(creds, "smtp_team-internal-token")] if creds else [])
                + [env.get("RIFT_SITE_TEAM_INTERNAL_TOKEN", "/etc/rift-site/team-internal-token")]),
            account_api_url=account_url(env.get("RIFT_ACCOUNT_API_URL")),
            discord_invite=env.get("RIFT_DISCORD_INVITE", DEFAULT_DISCORD_INVITE) or None,
            community_stats_url=env.get("RIFT_COMMUNITY_STATS_URL", "https://community.rift.example/api/stats") or None,
            discord_oauth_paths=tuple(discord_oauth_paths),
            github_oauth_paths=tuple(github_oauth_paths),
            oauth_base_url=oauth_base,
            join_require_discord=(env.get("RIFT_JOIN_REQUIRE_DISCORD") or "auto").strip().lower(),
        )


def support_url(value):
    """The Ollama address, plain http on the local network only: the
    questions must never leave our own servers."""
    if not value:
        return None
    from urllib.parse import urlsplit
    parts = urlsplit(value)
    if parts.scheme != "http" or not parts.hostname:
        raise ValueError("RIFT_SUPPORT_OLLAMA_URL must be http://<local address>:<port>")
    ip = ipaddress.ip_address(parts.hostname)
    if not (ip.is_private or ip.is_loopback):
        raise ValueError("RIFT_SUPPORT_OLLAMA_URL must be on the local network")
    return value.rstrip("/")


def account_url(value):
    """The account server: https, or plain http on loopback (same machine)."""
    if not value:
        return None
    from urllib.parse import urlsplit
    parts = urlsplit(value)
    if not parts.hostname:
        raise ValueError("RIFT_ACCOUNT_API_URL must be https://<host>")
    if parts.scheme != "https":
        try:
            loopback = ipaddress.ip_address(parts.hostname).is_loopback
        except ValueError:
            loopback = False
        if parts.scheme != "http" or not loopback:
            raise ValueError("RIFT_ACCOUNT_API_URL must be https (or http on loopback)")
    return value.rstrip("/")


@dataclass(frozen=True)
class DiscordAIConfig:
    ollama_url: str
    model: str
    help_channels: frozenset[int]
    owner_id: int

    @classmethod
    def from_env(cls, env=None):
        from .support import DEFAULT_MODEL

        env = os.environ if env is None else env
        url = support_url(env.get("RIFT_AI_OLLAMA_URL", "http://127.0.0.1:11434"))
        model = env.get("RIFT_AI_OLLAMA_MODEL", DEFAULT_MODEL).strip()
        channels = frozenset(int(value) for value in env.get(
            "RIFT_AI_HELP_CHANNELS", "1570839286687727711,1570841908136120407,1570839287728050206"
        ).split(","))
        owner = int(env.get("RIFT_AI_OWNER_ID", "1404671427960897609"))

        if not url or not model or min(channels) <= 0 or owner <= 0:
            raise ValueError("Invalid Discord AI settings")
        return cls(url, model, channels, owner)
