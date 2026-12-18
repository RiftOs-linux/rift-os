"""HTTP side of the staff panel (see staff.py for the rules).

    GET  /api/staff/panel | panel.js | panel.css | panel.svg   the page itself, no data
    GET  /api/staff/me                              who am I, how many of each
    GET  /api/staff/applications[?state=&role=]     the list (no email)
    GET  /api/staff/applications/<ref>              one application, logged
    POST /api/staff/applications/<ref>/state        {"action": in_review|new|accepted|declined|role_given, "note"}
    POST /api/staff/applications/<ref>/note         {"text"}
    GET  /api/staff/log                             what staff did
    GET  /api/staff/members                         the team, with level and score
    GET  /api/staff/members/<discord>               one member: score history, access
    POST /api/staff/members/<discord>/event         {"points", "reason", "red"}
    POST /api/staff/members/<discord>/flag          {"field": probation|frozen|level3, "value"}
    POST /api/staff/members/<discord>/revoke        {"note", "bug"}: every access removed at once
                                                    (bug: the note starts with BUG:, no return penalty)
    POST /api/staff/members/<discord>/away          {"days" 0-90, "reason"}: absence, no inactivity loss
    POST /api/staff/members/<discord>/github        {"login"}
    POST /api/staff/members/<discord>/role          {"role", "add": true|false, "note", "bug"}
    POST /api/staff/members/<discord>/email         {"email"} (links the Rift account by it)
    POST /api/staff/members                         {"discord", "email", "role", "lang"}: add by hand

Level 3 is for the owner only (the admin token or a "staff" Rift account).

The credential goes in `Authorization: Bearer ...`; with the admin token the
caller also gives `X-Staff-Name`."""

import logging
import re
from http import HTTPStatus

from . import applications as apps
from . import staff as st
from . import tasks as tasks_mod
from .staff_panel import CSS, HTML, ICON, JS

log = logging.getLogger(__name__)

PANEL_CSP = ("default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; "
             "img-src 'self'; form-action 'none'; base-uri 'none'; frame-ancestors 'none'")
NOINDEX = {"X-Robots-Tag": "noindex, nofollow, noarchive"}
REVIEW_ACCOUNT_RE = re.compile(r"^[A-Za-z0-9-]{1,64}$")


def handle(h, method, path, query):
    app = h.app
    tasks = getattr(app, "tasks", None)
    tail = path[len("/api/staff/"):]
    # the page and its two files hold no data: anyone may fetch them,
    # nothing in them works without the token
    if method == "GET" and tail == "auth/callback":
        tail = "panel"          # the panel page, whose script takes the ticket
    if method == "GET" and tail in ("panel", "panel.js", "panel.css", "panel.svg"):
        kind = {"panel": ("text/html; charset=utf-8", HTML),
                "panel.js": ("text/javascript; charset=utf-8", JS),
                "panel.css": ("text/css; charset=utf-8", CSS),
                "panel.svg": ("image/svg+xml", ICON)}[tail]
        extra = dict(NOINDEX)
        if tail == "panel":
            extra["Content-Security-Policy"] = PANEL_CSP
        return h._send(200, kind[1].encode("utf-8"), kind[0], extra)

    def fail(status, code, extra=None):
        h.close_connection = True
        h._json(status, {"ok": False, "error": code}, {**NOINDEX, **(extra or {})})

    sf = app.staff
    if tail.startswith("auth/"):
        return _auth(h, method, tail[5:], sf, fail)
    if not sf.enabled():
        return fail(503, "staff_off")
    bearer = h.headers.get("Authorization", "")
    bearer = bearer[7:].strip() if bearer[:7].lower() == "bearer " else ""
    try:
        who = sf.authenticate(h._ip(), bearer, h.headers.get("X-Staff-Name"),
                              h.headers.get("X-Rift-Account"))
    except st.Forbidden as exc:
        code = str(exc)
        if code == "limited":
            return fail(429, "limited", {"Retry-After": "600"})
        if code == "name":
            return fail(400, "name")
        return fail(401, "denied")

    def ok(payload, status=200):
        h._json(status, dict(payload, ok=True), NOINDEX)

    parts = tail.split("/")
    if method == "GET":
        if tail == "me":
            return ok({"staff": who, "owner": _owner(who), "counts": sf.counts(),
                       "roles": apps.ROLE_NAMES})
        if tail == "applications":
            try:
                return ok({"applications": sf.list(query.get("state"), query.get("role"))})
            except ValueError:
                return fail(400, "bad_request")
        if len(parts) == 2 and parts[0] == "applications" and st.REF_RE.match(parts[1]):
            data = sf.detail(parts[1], who)
            return ok({"application": data}) if data else fail(404, "not_found")
        if tail == "log":
            return ok({"log": sf.log_rows()})
        if tail == "members" and sf.team:
            return ok({"members": sf.team.members()})
        if tail == "tasks" and tasks:
            return ok({"tasks": tasks.list(), "skills": list(tasks_mod.SKILLS)})
        if tail == "reviews" and getattr(app, "reviews", None):
            try:
                return ok({"reviews": app.reviews.list(query.get("state") or None)})
            except ValueError:
                return fail(400, "bad_request")
        if len(parts) == 2 and parts[0] == "members" and sf.team:
            m = apps.discord_name(parts[1]) and sf.team.member(apps.discord_name(parts[1]))
            if m:
                sf.record(who, "view member", None, m["discord"])
                return ok({"member": m})
            return fail(404, "not_found")
        return fail(404, "not_found")

    # POST: only JSON, so no form on another site can send it
    if h.headers.get("Content-Type", "").split(";")[0].strip().lower() != "application/json":
        return fail(415, "bad_request")
    try:
        kind, fields = h._read_body(4096)
    except Exception as exc:  # BadRequest, kept generic here
        status = getattr(exc, "status", HTTPStatus.BAD_REQUEST)
        return fail(status.value, "bad_request")
    if len(parts) == 3 and parts[0] == "applications" and st.REF_RE.match(parts[1]):
        ref = parts[1]
        if parts[2] == "state":
            note = fields.get("note") if isinstance(fields.get("note"), str) else ""
            try:
                new = sf.act(ref, fields.get("action"), who, note)
            except ValueError:
                return fail(400, "bad_request")
            if new is None:
                return fail(409, "cannot")
            return ok({"state": new})
        if parts[2] == "note":
            try:
                found = sf.add_note(ref, who, fields.get("text"))
            except ValueError:
                return fail(400, "note")
            return ok({"notes": sf.notes(ref)}) if found else fail(404, "not_found")
    if (len(parts) == 3 and parts[0] == "reviews" and REVIEW_ACCOUNT_RE.match(parts[1])
            and getattr(app, "reviews", None)):
        try:
            done = app.reviews.moderate(parts[1], parts[2], who)
        except ValueError:
            return fail(400, "bad_request")
        if not done:
            return fail(404, "not_found")
        sf.record(who, "review " + parts[2], None, parts[1])
        return ok({})
    if tail == "tasks" and tasks:
        try:
            tid = tasks.create(fields.get("title"), fields.get("details"), fields.get("skill"),
                                   fields.get("points", 5), who)
        except (ValueError, TypeError):
            return fail(400, "bad_request")
        sf.record(who, "task created", None, str(tid))
        return ok({"task": tasks.get(tid)})
    if len(parts) == 3 and parts[0] == "tasks" and parts[1].isdigit() and tasks:
        tid = int(parts[1])
        if parts[2] == "offer":
            names = tasks.offer(tid, who)
            sf.record(who, "task offered", None, "%d: %d people" % (tid, len(names)))
            sf.on_change()
            return ok({"offered": names, "task": tasks.get(tid)})
        if parts[2] == "state" and fields.get("state") in ("done", "closed"):
            if not tasks.set_state(tid, fields["state"], who):
                return fail(409, "cannot")
            sf.record(who, "task " + fields["state"], None, str(tid))
            sf.on_change()
            return ok({"task": tasks.get(tid)})
        return fail(404, "not_found")
    if tail == "members" and sf.team:
        role = fields.get("role")
        if role in st_staff_roles() and not _owner(who):
            return fail(403, "owner_only")
        name = apps.discord_name(fields.get("discord"))
        added = name and sf.team.add_member(name, fields.get("email"), role, who,
                                            fields.get("lang") or "en")
        if not added:
            return fail(409, "cannot")
        sf.record(who, "member added", None, added)
        sf.on_change()
        return ok({"member": sf.team.member(added)})
    if len(parts) == 3 and parts[0] == "members" and sf.team and apps.discord_name(parts[1]):
        return _member_action(sf, who, apps.discord_name(parts[1]), parts[2], fields, ok, fail)
    return fail(404, "not_found")


def st_staff_roles():
    from .team import OWNER_ROLES
    return OWNER_ROLES


def _owner(who):
    # the admin token and "staff" accounts are the owner's side
    return not who.startswith("account:")


def _note(fields):
    note = fields.get("note")
    return note.strip()[:200] if isinstance(note, str) else ""


def _bug_note(note):
    from .inactivity import BUG_PREFIX, is_bug_note
    return note if is_bug_note(note) else BUG_PREFIX + " " + (note or "removed because of a bug")


def _member_action(sf, who, name, action, fields, ok, fail):
    team = sf.team
    try:
        if action == "event":
            done = team.add_event(name, int(fields.get("points", 0)), fields.get("reason"), who,
                                  red=fields.get("red") is True)
        elif action == "flag":
            field = fields.get("field")
            if field == "level3" and not _owner(who):
                return fail(403, "owner_only")
            done = team.set_flag(name, field, fields.get("value") is True, who)
        elif action == "revoke":
            target = team.member(name) or {}
            if not _owner(who) and target.get("level3"):
                return fail(403, "owner_only")
            done = team.revoke(name, who, note=_note(fields), bug=fields.get("bug") is True)
        elif action == "role":
            role = fields.get("role")
            if role in st_staff_roles() and not _owner(who):
                return fail(403, "owner_only")
            note = _note(fields)
            if fields.get("bug") is True and fields.get("add") is not True:
                note = _bug_note(note)
            done = team.change_role(name, role, fields.get("add") is True, who, note=note)
        elif action == "away":
            days = fields.get("days")
            if isinstance(days, bool) or not isinstance(days, (int, str)) or not str(days).isdigit():
                return fail(400, "bad_request")
            done = team.set_away(name, int(days), str(fields.get("reason") or ""), who)
        elif action == "email":
            done = team.set_email(name, fields.get("email"), who)
        elif action == "github":
            done = team.set_github(name, (fields.get("login") or "").strip(), who)
        else:
            return fail(404, "not_found")
    except (ValueError, TypeError):
        return fail(400, "bad_request")
    if not done:
        return fail(409, "cannot")
    sf.record(who, "member " + action, None, name)
    sf.on_change()
    return ok({"member": team.member(name)})


def _auth(h, method, step, sf, fail):
    """Sign in with the Rift account (staff_auth.py)."""
    from . import staff_auth as sa
    auth = sf.auth
    if not auth or not auth.enabled():
        return fail(503, "staff_off")
    if method == "GET" and step == "start":
        state = auth.new_state()
        cookie = ("%s=%s; Path=/api/staff/; Max-Age=600; HttpOnly; Secure; SameSite=Lax"
                  % (sa.STATE_COOKIE, state))
        return h._send(302, b"", "text/plain; charset=utf-8",
                       {**NOINDEX, "Location": sa.ACCOUNT_SITE + "?state=" + state,
                        "Set-Cookie": cookie, "Referrer-Policy": "no-referrer"})
    if method != "POST" or h.headers.get("Content-Type", "").split(";")[0].strip() != "application/json":
        return fail(404, "not_found")
    try:
        _, fields = h._read_body(8192)
    except Exception:
        return fail(400, "bad_request")
    if step == "signout":
        auth.close(fields.get("token"))
        return h._json(200, {"ok": True}, NOINDEX)
    if step != "session":
        return fail(404, "not_found")
    cookies = dict(c.strip().split("=", 1) for c in h.headers.get("Cookie", "").split(";")
                   if "=" in c)
    payload = auth.check(fields.get("ticket"), cookies.get(sa.STATE_COOKIE))
    if payload is None:
        return fail(401, "denied")
    who = auth.who(payload)
    if who is None:
        return fail(403, "not_staff")
    sf.record(who, "sign in")
    clear = "%s=; Path=/api/staff/; Max-Age=0; HttpOnly; Secure; SameSite=Lax" % sa.STATE_COOKIE
    return h._json(200, {"ok": True, "token": auth.open_session(who)},
                   {**NOINDEX, "Set-Cookie": clear})
