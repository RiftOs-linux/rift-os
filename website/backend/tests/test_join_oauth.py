import http.client
import io
import json
import unittest
import urllib.parse
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

from helpers import Clock, TempDir, make_config
from rift_site import join_oauth, server
from rift_site.store import Store


class FakeOAuthOpener:
    def __init__(self):
        self.requests = []

    def open(self, req, timeout=10):
        url = req.full_url
        body = req.data.decode("utf-8") if req.data else None
        self.requests.append((req.get_method(), url, body, dict(req.header_items())))
        if url == join_oauth.DISCORD_TOKEN:
            return io.BytesIO(json.dumps({"access_token": "discord-tok-1"}).encode())
        if url == join_oauth.DISCORD_ME:
            return io.BytesIO(json.dumps({"id": "554847371561926667", "username": "Alice_Dev"}).encode())
        if url == join_oauth.GITHUB_TOKEN:
            return io.BytesIO(json.dumps({"access_token": "github-tok-1"}).encode())
        if url == join_oauth.GITHUB_ME:
            return io.BytesIO(json.dumps({"id": 424242, "login": "alice-octocat"}).encode())
        raise AssertionError(f"Unexpected URL: {url}")


class JoinOAuthTests(unittest.TestCase):
    def setUp(self):
        self.tmp = self.enterContext(TempDir())
        discord_env = Path(self.tmp) / "discord-oauth.env"
        discord_env.write_text("DISCORD_CLIENT_ID=disc-id\nDISCORD_CLIENT_SECRET=disc-secret\n")
        github_env = Path(self.tmp) / "github-oauth.env"
        github_env.write_text("GITHUB_CLIENT_ID=gh-id\nGITHUB_CLIENT_SECRET=gh-secret\n")
        config = make_config(
            self.tmp,
            discord_oauth_paths=(str(discord_env),),
            github_oauth_paths=(str(github_env),),
            oauth_base_url="https://rift.example",
        )
        self.clock = Clock()
        self.app = server.App(config, Store(config.db_path), None, self.clock)
        self.opener = FakeOAuthOpener()
        self.app.join_oauth.opener = self.opener
        self.app.join.background = False

    def request(self, method, path, body=None, headers=None):
        hdrs = {"Host": "rift.example", "Connection": "close"}
        if headers:
            hdrs.update(headers)
        raw_body = b""
        if body is not None:
            raw_body = json.dumps(body).encode("utf-8")
            hdrs["Content-Type"] = "application/json"
            hdrs["Content-Length"] = str(len(raw_body))
        head = f"{method} {path} HTTP/1.1\r\n" + "".join(
            f"{k}: {v}\r\n" for k, v in hdrs.items()
        ) + "\r\n"
        output = io.BytesIO()
        connection = Mock()
        connection.makefile.return_value = io.BytesIO(head.encode("ascii") + raw_body)
        connection.sendall.side_effect = output.write
        server.Handler(connection, ("127.0.0.1", 1), SimpleNamespace(app=self.app))
        output.seek(0)
        with closing(http.client.HTTPResponse(Mock(**{"makefile.return_value": output}))) as response:
            response.begin()
            return response.status, dict(response.getheaders()), response.read()

    def test_unconfigured_providers_return_503_and_false_status(self):
        cfg = make_config(self.tmp, oauth_base_url="https://rift.example")
        self.app = server.App(cfg, Store(cfg.db_path), None, self.clock)
        status, _, body = self.request("GET", "/api/oauth/status")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body), {
            "providers": {"discord": False, "github": False},
            "connected": {"discord": None, "github": None},
        })
        self.assertEqual(self.request("GET", "/api/oauth/discord/start")[0], 503)
        self.assertEqual(self.request("GET", "/api/oauth/github/start")[0], 503)

    def test_discord_and_github_round_trip_and_authoritative_join(self):
        # 1. Start Discord OAuth with PKCE
        status, headers, _ = self.request(
            "GET", "/api/oauth/discord/start?return=/en/join/developer/"
        )
        self.assertEqual(status, 302)
        cookie = headers["Set-Cookie"].split(";", 1)[0]
        self.assertIn("HttpOnly", headers["Set-Cookie"])
        self.assertIn("SameSite=Lax", headers["Set-Cookie"])
        loc = urllib.parse.urlsplit(headers["Location"])
        qs = urllib.parse.parse_qs(loc.query)
        self.assertEqual(loc.hostname, "discord.com")
        self.assertEqual(qs["scope"], ["identify"])
        self.assertEqual(qs["code_challenge_method"], ["S256"])
        state = qs["state"][0]

        # 2. Callback without matching cookie fails (CSRF protection)
        cb_status, cb_headers, _ = self.request(
            "GET", f"/api/oauth/discord/callback?code=abc&state={state}"
        )
        self.assertEqual(cb_status, 302)
        self.assertEqual(cb_headers["Location"], "/en/join/developer/?oauth_error=discord#apply")

        # 3. Start fresh and complete Discord callback with matching cookie
        _, h2, _ = self.request("GET", "/api/oauth/discord/start?return=/en/join/developer/",
                                headers={"Cookie": cookie})
        state2 = urllib.parse.parse_qs(urllib.parse.urlsplit(h2["Location"]).query)["state"][0]
        cb_status, cb_headers, _ = self.request(
            "GET", f"/api/oauth/discord/callback?code=good-code&state={state2}",
            headers={"Cookie": cookie},
        )
        self.assertEqual(cb_status, 302)
        self.assertEqual(cb_headers["Location"], "/en/join/developer/?oauth=discord#apply")

        # 4. Also connect GitHub on the same session
        _, h3, _ = self.request("GET", "/api/oauth/github/start?return=/en/join/developer/",
                                headers={"Cookie": cookie})
        state3 = urllib.parse.parse_qs(urllib.parse.urlsplit(h3["Location"]).query)["state"][0]
        cb_status, cb_headers, _ = self.request(
            "GET", f"/api/oauth/github/callback?code=gh-code&state={state3}",
            headers={"Cookie": cookie},
        )
        self.assertEqual(cb_status, 302)
        self.assertEqual(cb_headers["Location"], "/en/join/developer/?oauth=github#apply")

        # 5. Status shows both connected
        st_code, _, st_body = self.request("GET", "/api/oauth/status", headers={"Cookie": cookie})
        self.assertEqual(st_code, 200)
        self.assertEqual(json.loads(st_body), {
            "providers": {"discord": True, "github": True},
            "connected": {
                "discord": {"id": "554847371561926667", "username": "alice_dev"},
                "github": {"id": "424242", "username": "alice-octocat"},
            },
        })

        # 6. Submitting /api/join uses the OAuth-verified usernames authoritatively
        j_status, _, j_body = self.request("POST", "/api/join", body={
            "role": "developer",
            "lang": "en",
            "email": "alice@example.com",
            "discord": "spoofed_name",
            "github": "spoofed-gh",
            "why": "I have been writing C++ and QML desktop code for years and want to help.",
            "links": "https://github.com/alice-octocat/plasma-widget",
            "consent": True,
        }, headers={"Cookie": cookie})
        self.assertEqual(j_status, 200)
        ref = json.loads(j_body)["reference"]
        stored = self.app.join.store.get(ref)
        self.assertEqual(stored["discord"], "alice_dev")
        self.assertEqual(stored["github"], "alice-octocat")

        # 7. Session is cleared after submission
        _, _, after = self.request("GET", "/api/oauth/status", headers={"Cookie": cookie})
        self.assertEqual(json.loads(after)["connected"], {"discord": None, "github": None})

    def test_open_redirect_is_rejected_and_disconnect_works(self):
        _, headers, _ = self.request("GET", "/api/oauth/github/start?return=https://evil.example/")
        cookie = headers["Set-Cookie"].split(";", 1)[0]
        state = urllib.parse.parse_qs(urllib.parse.urlsplit(headers["Location"]).query)["state"][0]
        _, cb_headers, _ = self.request(
            "GET", f"/api/oauth/github/callback?code=gh-code&state={state}",
            headers={"Cookie": cookie},
        )
        self.assertEqual(cb_headers["Location"], "/en/join/?oauth=github#apply")

        d_status, _, d_body = self.request(
            "POST", "/api/oauth/disconnect", body={"provider": "github"}, headers={"Cookie": cookie}
        )
        self.assertEqual(d_status, 200)
        self.assertIsNone(json.loads(d_body)["connected"]["github"])
