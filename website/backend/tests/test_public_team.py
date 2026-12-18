import http.client
import io
import json
import sqlite3
import unittest
import urllib.error
import urllib.request
import urllib.response
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

from helpers import Clock, TempDir, make_config
from rift_site import server, team_avatars
from rift_site.store import Store


def member(db, name, roles, joined, user=None, probation=0):
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.execute(
            "INSERT INTO members (discord, discord_id, roles, joined_at, probation, email,"
            " account_id, score) VALUES (?, ?, ?, ?, ?, 'private@example.com', 'secret', 12)",
            (name, user, json.dumps(roles), joined, probation))


class PublicTeamTests(unittest.TestCase):
    def setUp(self):
        tmp = self.enterContext(TempDir())
        config = make_config(tmp)
        self.db = config.db_path
        self.clock = Clock()
        self.app = server.App(config, Store(self.db), None, self.clock)
        self.directory = Path(tmp) / "team-avatars"
        self.directory.mkdir()

    def get(self, path):
        request = f"GET {path} HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n"
        output = io.BytesIO()
        connection = Mock()
        connection.makefile.return_value = io.BytesIO(request.encode("ascii"))
        connection.sendall.side_effect = output.write
        server.Handler(connection, ("127.0.0.1", 1), SimpleNamespace(app=self.app))
        output.seek(0)
        with closing(http.client.HTTPResponse(Mock(**{"makefile.return_value": output}))) as response:
            response.begin()
            return response.status, dict(response.getheaders()), response.read()

    def test_group_order_privacy_and_immediate_revocation(self):
        member(self.db, "older", ["site:team", "site:developer"], 10)
        member(self.db, "newer", ["discord:admin", "site:team"], 20, "123")
        member(self.db, "mod", ["moderator", "developer"], 11)
        member(self.db, "probation", ["discord:moderator"], 12, probation=1)
        member(self.db, "dev", ["discord:moderator", "site:beta-dev"], 13, probation=1)
        member(self.db, "translator", ["translator", "other"], 14)
        member(self.db, "tester", ["public-beta"], 15)
        (self.directory / "123.png").write_bytes(team_avatars.PNG)
        expected = {"groups": [
            {"key": "team", "members": [{"name": "newer", "roles": ["team"], "avatar": "/api/team/avatar/123.png"},
                                        {"name": "older", "roles": ["team", "developers"], "avatar": None}]},
            {"key": "moderators", "members": [{"name": "mod", "roles": ["moderators", "developers"], "avatar": None}]},
            {"key": "developers", "members": [{"name": "dev", "roles": ["developers"], "avatar": None}]},
            {"key": "translators", "members": [{"name": "translator", "roles": ["translators", "contributors"], "avatar": None}]},
            {"key": "testers", "members": [{"name": "tester", "roles": ["testers"], "avatar": None}]},
        ]}
        status, headers, body = self.get("/api/team/public")
        self.assertEqual(status, 200)
        self.assertEqual(headers["Cache-Control"], "public, max-age=300")
        self.assertEqual(json.loads(body), expected)
        self.app.team.revoke("newer", "staff")
        expected["groups"][0]["members"].pop(0)
        self.assertEqual(json.loads(self.get("/api/team/public")[2]), expected)
        self.assertEqual(self.get("/api/team/avatar/123.png")[0], 404)

    def test_cache_expires(self):
        member(self.db, "newer", ["admin"], 20, "123")
        path = "/api/team/public"
        original = self.get(path)[2]
        (self.directory / "123.png").write_bytes(team_avatars.PNG)
        self.clock.advance(59)
        self.assertEqual(self.get(path)[2], original)
        self.clock.advance(1)
        self.assertIn(b"/api/team/avatar/123.png", self.get(path)[2])

    def test_avatar_path(self):
        member(self.db, "newer", ["team"], 20, "123")
        (self.directory / "123.png").write_bytes(team_avatars.PNG)
        status, headers, body = self.get("/api/team/avatar/123.png")
        self.assertEqual((status, headers["Content-Type"], headers["Cache-Control"], body),
                         (200, "image/png", "public, max-age=3600", team_avatars.PNG))
        for name in ("", "../123.png", "%31%32%33.png", "123.jpg", "123.png/extra",
                     "123.PNG", "999.png", "%EF%BC%91.png"):
            with self.subTest(name=name):
                self.assertEqual(self.get("/api/team/avatar/" + name)[0], 404)

    def test_avatar_bundle_and_revocation(self):
        member(self.db, "newer", ["team"], 20, "123")
        member(self.db, "other", ["developer"], 21, "456")
        (self.directory / "123.png").write_bytes(team_avatars.PNG)
        status, headers, body = self.get("/api/team/avatars")
        self.assertEqual(status, 200)
        self.assertEqual(headers["Cache-Control"], "public, max-age=300")
        payload = json.loads(body)
        self.assertEqual(list(payload["avatars"].keys()), ["/api/team/avatar/123.png"])
        self.assertTrue(payload["avatars"]["/api/team/avatar/123.png"].startswith("data:image/png;base64,"))
        self.app.team.revoke("newer", "staff")
        self.assertEqual(json.loads(self.get("/api/team/avatars")[2]), {"avatars": {}})


class FakeDiscord:
    guild = "456"

    def __init__(self):
        self.calls = []
        self.members = {
            "123": {"avatar": "a" * 32, "user": {"avatar": "b" * 32}},
            "124": {"user": {"avatar": "b" * 32}},
            "125": {"avatar": "https://example.com/123"},
            "126": {"user": {}},
        }

    def call(self, method, path):
        self.calls.append((method, path))
        return 200, self.members[path.rsplit("/", 1)[1]]


class FakeCDN:
    def __init__(self):
        self.urls = []

    def open(self, request, timeout):
        assert request.get_header("User-agent", "").startswith("DiscordBot ")
        url = request.full_url
        self.urls.append(url)
        if "/avatars/124/" in url:
            return io.BytesIO(team_avatars.PNG + bytes(team_avatars.MAX_BYTES))
        return io.BytesIO(team_avatars.PNG)


class AvatarRefreshTests(unittest.TestCase):
    def test_cdn_size_daily_limit_and_cleanup(self):
        with TempDir() as tmp:
            db = make_config(tmp).db_path
            app = server.App(make_config(tmp), Store(db), None)
            for user in ("123", "124", "125", "126"):
                member(db, user, ["team"], 1, user)
            directory = Path(tmp) / "team-avatars"
            directory.mkdir()
            for file in ("777.png", "777.checked", "126.png"):
                (directory / file).write_bytes(team_avatars.PNG)
            discord, cdn, clock = FakeDiscord(), FakeCDN(), Clock()
            team_avatars.refresh(db, discord, cdn, clock)
            team_avatars.refresh(db, discord, cdn, clock)
            self.assertEqual(len(discord.calls), 4)
            base = "https://cdn.discordapp.com"
            self.assertEqual(cdn.urls, [
                f"{base}/guilds/456/users/123/avatars/{'a' * 32}.png?size=128",
                f"{base}/avatars/124/{'b' * 32}.png?size=128",
            ])
            avatar = directory / "123.png"
            self.assertEqual(avatar.read_bytes(), team_avatars.PNG)
            self.assertEqual(avatar.stat().st_mode & 0o777, 0o644)
            self.assertEqual(sorted(p.name for p in directory.glob("*.png")), ["123.png"])
            self.assertFalse((directory / "777.checked").exists())
            app.team.revoke("123", "staff")
            clock.advance(team_avatars.DAY)
            team_avatars.refresh(db, discord, cdn, clock)
            self.assertFalse(avatar.exists())
            self.assertEqual(len(discord.calls), 7)

    def test_redirect_is_refused(self):
        class RedirectingCDN(urllib.request.HTTPSHandler):
            def https_open(self, request):
                self.url = request.full_url
                response = urllib.response.addinfourl(
                    io.BytesIO(), {"location": "https://example.com/avatar.png"},
                    request.full_url, 302)
                response.msg = "Found"
                return response

        cdn = RedirectingCDN()
        opener = urllib.request.build_opener(cdn, team_avatars.NoRedirect())
        url = "https://cdn.discordapp.com/avatar.png"
        with self.assertRaises(urllib.error.HTTPError) as error:
            opener.open(url)
        self.assertEqual(error.exception.code, 302)
        self.assertEqual(cdn.url, url)


def test_discord_roster_includes_all_team_roles_without_member_only_accounts():
    with TempDir() as tmp:
        config = make_config(tmp)
        app = server.App(config, Store(config.db_path), None)
        class RosterDiscord:
            guild = "789"

            def call(self, method, path):
                assert method == "GET"
                if path.endswith("/roles"):
                    return 200, [
                        {"id": "1", "name": "Member"},
                        {"id": "2", "name": "Beta Tester"},
                        {"id": "3", "name": "Moderator"},
                        {"id": "4", "name": "Contributor"},
                        {"id": "6", "name": "OG Tester"},
                    ]
                assert path.endswith("/members?limit=1000&after=0")
                return 200, [
                    {"user": {"id": "12", "username": "member-only"}, "roles": ["1"]},
                    {"user": {"id": "13", "username": "test-mod"}, "roles": ["1", "2", "3"]},
                    {"user": {"id": "14", "username": "contributor"}, "roles": ["4"]},
                    {"user": {"id": "15", "username": "og"}, "roles": ["6"]},
                    {"user": {"id": "16", "username": "robot", "bot": True}, "roles": ["3"]},
                ]
        team_avatars.sync_roster(config.db_path, RosterDiscord(), {
            "member": "1", "beta_tester": "2", "moderator": "3", "contributor": "4",
        })
        groups = {group["key"]: group["members"] for group in app.public_team()["groups"]}
        assert {member["name"] for member in groups["testers"]} == {"test-mod", "og"}
        assert groups["moderators"] == [
            {"name": "test-mod", "avatar": None, "roles": ["moderators", "testers"],
             "role_names": ["Beta Tester", "Moderator"]},
        ]
        assert [member["name"] for member in groups["contributors"]] == ["contributor"]
        assert next(member for member in groups["testers"] if member["name"] == "og")["role_names"] == ["OG Tester"]
        assert set(groups) == {"testers", "moderators", "contributors"}
