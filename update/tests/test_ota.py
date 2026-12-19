# SPDX-License-Identifier: GPL-3.0-or-later
"""GitHub Releases OTA (docs/ota.md): signed manifest verification, release
selection, resumable downloads, staging, the install at start-up, rollback
safety, and the channel / automatic-check switches."""
import builtins
import datetime
import errno
import hashlib
import http.server
import json
import os
import re
import subprocess
import threading
import time
import urllib.parse

import pytest

from conftest import ru
from test_apt import FakeTools

GOOD_ASSETS = ("rift-ota.json", "SHA256SUMS", "SHA256SUMS.asc")


def sha256(data):
    return hashlib.sha256(data).hexdigest()


# --- an ephemeral signing key and a fake GitHub Releases server -------------

@pytest.fixture(scope="session")
def signing(tmp_path_factory):
    home = tmp_path_factory.mktemp("gnupg-ota")
    os.chmod(home, 0o700)
    env = {**os.environ, "GNUPGHOME": str(home)}

    def gpg(*args, **kw):
        p = subprocess.run(
            ["gpg", "--batch", "--yes", "--pinentry-mode", "loopback", "--passphrase", "",
             *args], env=env, capture_output=True, check=True, **kw)
        return p.stdout

    gpg("--quick-generate-key", "Rift OTA Test <ota@example.invalid>", "ed25519", "sign", "never")
    cols = gpg("--with-colons", "--list-keys").decode()
    fpr = next(line.split(":")[9] for line in cols.splitlines() if line.startswith("fpr:"))
    keyring = tmp_path_factory.mktemp("keyring-ota") / "rift-archive-keyring.gpg"
    keyring.write_bytes(gpg("--export", fpr))
    return {"home": str(home), "env": env, "fpr": fpr, "keyring": str(keyring)}


def sign_bytes(signing, data):
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "SHA256SUMS")
        sig = path + ".asc"
        with open(path, "wb") as f:
            f.write(data)
        subprocess.run(
            ["gpg", "--batch", "--yes", "--pinentry-mode", "loopback", "--passphrase", "",
             "--armor", "--detach-sign", "--output", sig, path],
            env=signing["env"], capture_output=True, check=True)
        with open(sig, "rb") as f:
            return f.read()


def payload_for(name, version, size=4096):
    unit = f"rift-ota-{name}-{version}|".encode()
    return (unit * (size // len(unit) + 1))[:size]


class _Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        self.server.state.handle(self)


class FakeGitHub:
    """Public GitHub Releases API plus release asset downloads over HTTP on
    127.0.0.1 (tests allow plain HTTP; production requires HTTPS)."""

    def __init__(self, signing):
        self.signing = signing
        self.releases = []
        self.assets = {}                # (tag, name) -> bytes
        self.api_calls = []
        self.api_answers = []
        self.asset_calls = []
        self.api_mode = "ok"            # ok | error500 | rate403 | rate429 | badjson
        self.etag = '"list-0"'
        self.etag_enabled = True
        self.rate_reset = 500
        self.retry_after = 120
        self.truncate_once = {}         # "tag/name" -> bytes to send once
        self.force_416 = set()          # "tag/name" answers 416 to Range
        self.ignore_range = set()       # "tag/name" sends 200 to Range
        self.asset_status = {}          # "tag/name" -> HTTP status
        self.release_seq = 0
        self.lock = threading.Lock()
        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        self.server.state = self
        self.base = f"http://127.0.0.1:{self.server.server_address[1]}"
        self.thread = threading.Thread(
            target=self.server.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True)
        self.thread.start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)

    def add_release(self, tag, packages=(("rift-desktop", None, "system"),), channel=None,
                    prerelease=None, arch=None, notes="Release notes", body="",
                    published_at="2026-12-18T00:00:00Z", manifest=None, manifest_bytes=None,
                    sums_bytes=None, sums_mutator=None, sig_bytes=None, payload_size=4096,
                    assets_present=None, draft=False):
        version = tag[1:] if tag.startswith("v") else tag
        if prerelease is None:
            prerelease = "-" in version
        if channel is None:
            channel = "beta" if prerelease else "stable"
        arch = arch or ru.NATIVE_ARCH
        debs, entries = {}, []
        for spec in packages:
            name, pver, kind = spec
            pver = pver or version
            filename = f"{name}_{pver}_{arch}.deb"
            data = payload_for(name, pver, payload_size)
            debs[filename] = data
            entries.append({"name": name, "version": pver, "file": filename,
                            "sha256": sha256(data), "size": len(data), "kind": kind})
        if manifest is None:
            manifest = {
                "schema": 1, "version": version, "channel": channel,
                "arch": [arch], "minVersion": "1.0", "maxVersion": "99.0",
                "notes": notes,
                "publishedAt": datetime.datetime.fromisoformat(
                    published_at.replace("Z", "+00:00")).timestamp(),
                "packages": entries,
            }
        if manifest_bytes is None:
            manifest_bytes = json.dumps(manifest).encode("utf-8")
        files = {"rift-ota.json": manifest_bytes}
        files.update(debs)
        if sums_bytes is None:
            sums_bytes = b"".join(
                f"{sha256(data)}  {name}\n".encode() for name, data in files.items())
        if sums_mutator is not None:
            sums_bytes = sums_mutator(files, sums_bytes)
        if sig_bytes is None:
            sig_bytes = sign_bytes(self.signing, sums_bytes)
        files["SHA256SUMS"] = sums_bytes
        files["SHA256SUMS.asc"] = sig_bytes
        for name, data in files.items():
            self.assets[(tag, name)] = data
        assets = []
        present = set(assets_present) if assets_present is not None else set(files)
        for name in files:
            if name in present:
                assets.append({"name": name, "size": len(files[name]),
                               "browser_download_url": f"{self.base}/assets/{tag}/{name}"})
        release = {
            "tag_name": tag, "name": f"Rift OS {version}", "draft": bool(draft),
            "prerelease": bool(prerelease), "html_url":
                f"https://github.com/RiftOs-linux/releases/releases/tag/{tag}",
            "published_at": published_at, "body": body, "assets": assets,
        }
        with self.lock:
            self.releases.append(release)
            self.release_seq += 1
            self.etag = f'"list-{self.release_seq}"'
        return {"tag": tag, "version": version, "manifest": manifest,
                "debs": debs, "files": files, "release": release}

    def handle(self, handler):
        parts = urllib.parse.urlsplit(handler.path)
        headers = {k.lower(): v for k, v in handler.headers.items()}
        if parts.path == "/repos/RiftOs-linux/releases/releases":
            self.api_calls.append({"headers": headers, "path": handler.path})
            mode = self.api_mode
            if mode == "rate403":
                body = b'{"message": "API rate limit exceeded"}'
                handler._send(403, body, {
                    "Content-Type": "application/json",
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Reset": str(int(time.time()) + self.rate_reset)})
                return
            if mode == "rate429":
                handler._send(429, b"slow down", {"Retry-After": str(self.retry_after)})
                return
            if mode == "error500":
                handler._send(500, b"boom")
                return
            if mode == "badjson":
                handler._send(200, b"not json", {"Content-Type": "application/json"})
                return
            if self.etag_enabled and headers.get("if-none-match") == self.etag:
                self.api_answers.append(304)
                handler._send(304, b"", {"ETag": self.etag})
                return
            self.api_answers.append(200)
            handler._send(200, json.dumps(self.releases).encode("utf-8"),
                          {"Content-Type": "application/json", "ETag": self.etag})
            return
        if parts.path.startswith("/assets/"):
            rest = parts.path[len("/assets/"):]
            tag, _, name = urllib.parse.unquote(rest).partition("/")
            key = f"{tag}/{name}"
            rng = handler.headers.get("Range")
            self.asset_calls.append({"tag": tag, "name": name, "range": rng})
            if key in self.asset_status:
                handler._send(self.asset_status[key], b"asset error")
                return
            data = self.assets.get((tag, name))
            if data is None:
                handler._send(404, b"not found")
                return
            if rng and key in self.ignore_range:
                self._send_body(handler, key, 200, data, {"Accept-Ranges": "bytes"})
                return
            if rng:
                if key in self.force_416:
                    handler._send(416, b"", {"Content-Range": f"bytes */{len(data)}"})
                    return
                m = re.fullmatch(r"bytes=(\d+)-", rng)
                if not m:
                    handler._send(400, b"bad range")
                    return
                start = int(m.group(1))
                if start >= len(data):
                    handler._send(416, b"", {"Content-Range": f"bytes */{len(data)}"})
                    return
                self._send_body(handler, key, 206, data[start:], {
                    "Content-Range": f"bytes {start}-{len(data) - 1}/{len(data)}",
                    "Accept-Ranges": "bytes"}, total_len=len(data))
                return
            self._send_body(handler, key, 200, data, {"Accept-Ranges": "bytes"})
            return
        handler._send(404, b"unknown path")

    def _send_body(self, handler, key, code, body, headers, total_len=None):
        n = self.truncate_once.pop(key, None)
        full = len(body) if total_len is None else total_len
        handler.send_response(code)
        for k, v in headers.items():
            handler.send_header(k, v)
        handler.send_header("Content-Length", str(full))
        handler.end_headers()
        try:
            if n is not None and n < len(body):
                handler.wfile.write(body[:n])
                handler.wfile.flush()
                handler.close_connection = True
            else:
                handler.wfile.write(body)
        except OSError:
            pass


class _SendMixin:
    def _send(self, code, body=b"", headers=None):
        self.send_response(code)
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if body:
            try:
                self.wfile.write(body)
            except OSError:
                pass


_Handler._send = _SendMixin._send


@pytest.fixture
def github(signing):
    g = FakeGitHub(signing)
    try:
        yield g
    finally:
        g.close()


# --- state and helpers --------------------------------------------------------

def write_os_release(path, version="2.0"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(f'ID=rift\nVERSION_ID="{version}"\n')


def write_dpkg_status(path, installed):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    paragraphs = []
    for name, version in sorted((installed or {}).items()):
        paragraphs.append(f"Package: {name}\nStatus: install ok installed\n"
                          f"Version: {version}\nArchitecture: {ru.NATIVE_ARCH}\n")
    with open(path, "w") as f:
        f.write("\n".join(paragraphs))


@pytest.fixture
def ota(paths, github, signing, monkeypatch):
    """Switch the OTA path on against the fake GitHub server, with a plugged
    in, unmetered test machine and fake apt lists that have nothing to do."""
    monkeypatch.setattr(ru, "OTA_API", github.base)
    monkeypatch.setattr(ru, "OTA_REPO", "RiftOs-linux/releases")
    monkeypatch.setattr(ru, "OTA_ALLOW_HTTP", True)
    monkeypatch.setattr(ru, "OTA_KEYRING", signing["keyring"])
    monkeypatch.setattr(ru, "OTA_FINGERPRINTS", (signing["fpr"],))
    monkeypatch.setattr(ru, "OTA_DIR", paths["ota"])
    monkeypatch.setattr(ru, "OTA_OS_RELEASE", paths["os_release"])
    write_os_release(paths["os_release"], "2.0")
    paths["dpkg"] = os.path.join(os.path.dirname(paths["state"]), "dpkg-status")
    monkeypatch.setattr(ru, "DPKG_STATUS", paths["dpkg"])
    write_dpkg_status(paths["dpkg"], {"rift-desktop": "2.0.0", "rift-settings": "2.0.0"})
    monkeypatch.setattr(ru, "battery_level", lambda: (True, None))
    monkeypatch.setattr(ru, "is_metered", lambda: False)
    monkeypatch.setattr(ru, "is_gaming", lambda: False)
    monkeypatch.setattr(ru, "free_bytes", lambda p: 50 << 30)
    monkeypatch.setattr(ru, "fetch", lambda url, dest: False)
    tools = FakeTools(simulate="apt-simulate-none.txt", uris=None)
    monkeypatch.setattr(ru, "run", tools.run)
    paths["apt"] = tools
    return {"paths": paths, "github": github, "signing": signing, "monkeypatch": monkeypatch}


def release_pending(state):
    return {p["name"]: p for p in ru.ota_entries(state.pending)}


# --- state file schema --------------------------------------------------------

def test_ota_state_defaults_keep_old_files_byte_for_byte(paths):
    st = ru.State()
    d = ru.to_json(st)
    assert "otaChannel" not in d and "autoCheck" not in d and "ota" not in d
    assert ru.validate(d) == [] and ru.from_json(d) == st
    assert ru.checked_everything(st)


def test_ota_state_fields_roundtrip_and_validate(paths):
    meta = {
        "channel": "beta", "currentVersion": "2.0", "latestVersion": "2.1.0-beta.1",
        "tag": "v2.1.0-beta.1", "releaseUrl": "https://github.com/RiftOs-linux/releases/releases/tag/v2.1.0-beta.1",
        "notes": "Faster desktop", "publishedAt": 100, "available": True, "packages": 2,
        "checkedAt": 200.5, "etag": '"abc"', "error": "", "detail": "", "rateLimitUntil": 0,
    }
    st = ru.State(otaChannel="beta", autoCheck=False, ota=meta)
    d = ru.to_json(st)
    assert d["otaChannel"] == "beta" and d["autoCheck"] is False and d["ota"]["tag"] == "v2.1.0-beta.1"
    assert ru.validate(d) == []
    assert ru.from_json(d) == st
    ru.save(st)
    assert ru.load() == st
    # checkedEverything is false whenever the last OTA look recorded an error
    bad = ru.State(ota={"error": "offline"})
    assert ru.checked_everything(bad) is False
    assert ru.to_json(bad)["checkedEverything"] is False


@pytest.mark.parametrize("change,problem", [
    ({"otaChannel": "nightly"}, "otaChannel: unknown"),
    ({"autoCheck": "yes"}, "autoCheck: wrong type"),
    ({"ota": [1]}, "ota: wrong type"),
    ({"ota": {"latestVersion": 1}}, "ota: bad latestVersion"),
    ({"ota": {"available": "yes"}}, "ota: bad available"),
    ({"ota": {"packages": "1"}}, "ota: bad packages"),
    ({"ota": {"checkedAt": "now"}}, "ota: bad checkedAt"),
])
def test_ota_state_validation_names_problems(change, problem):
    d = ru.to_json(ru.State())
    d.update(change)
    assert problem in ru.validate(d)


def test_ota_error_codes_are_valid_state_errors():
    for code in ("ota-invalid", "ota-rate-limit"):
        st = ru.State()
        ru.set_error(st, code, "detail")
        assert st.error == {"code": code, "detail": "detail"}
        assert ru.validate(ru.to_json(st)) == []
    assert ru.ota_state_error("offline", "x") == ("no-internet", "x")
    assert ru.ota_state_error("rate-limit", "x") == ("ota-rate-limit", "x")
    assert ru.ota_state_error("signature", "x") == ("ota-invalid", "x")
    assert ru.ota_state_error("invalid", "x") == ("ota-invalid", "x")
    assert ru.ota_state_error("incompatible", "x") == ("ota-invalid", "x")
    assert ru.ota_state_error("no-space", "x") == ("no-space", "x")
    assert ru.ota_state_error("server", "x") == ("server", "x")


# --- signatures, URLs and manifest parsing -----------------------------------

def test_ota_signature_must_be_made_by_a_pinned_key(signing, tmp_path, monkeypatch):
    data = b"abc  file.deb\n"
    data_path = tmp_path / "SHA256SUMS"
    sig_path = tmp_path / "SHA256SUMS.asc"
    data_path.write_bytes(data)
    sig_path.write_bytes(sign_bytes(signing, data))
    monkeypatch.setattr(ru, "OTA_KEYRING", signing["keyring"])
    monkeypatch.setattr(ru, "OTA_FINGERPRINTS", (signing["fpr"],))
    assert ru._ota_verify_signature(str(sig_path), str(data_path)) is True
    # changed data: signature no longer matches
    data_path.write_bytes(data + b"x")
    with pytest.raises(ru.OtaError) as exc:
        ru._ota_verify_signature(str(sig_path), str(data_path))
    assert exc.value.code == "signature"
    data_path.write_bytes(data)
    # a key that is not pinned is refused
    monkeypatch.setattr(ru, "OTA_FINGERPRINTS", ("0" * 40,))
    with pytest.raises(ru.OtaError) as exc:
        ru._ota_verify_signature(str(sig_path), str(data_path))
    assert exc.value.code == "signature"
    # nothing pinned, or no keyring: refused
    monkeypatch.setattr(ru, "OTA_FINGERPRINTS", ())
    with pytest.raises(ru.OtaError) as exc:
        ru._ota_verify_signature(str(sig_path), str(data_path))
    assert exc.value.code == "signature"
    monkeypatch.setattr(ru, "OTA_FINGERPRINTS", (signing["fpr"],))
    monkeypatch.setattr(ru, "OTA_KEYRING", str(tmp_path / "missing.gpg"))
    with pytest.raises(ru.OtaError) as exc:
        ru._ota_verify_signature(str(sig_path), str(data_path))
    assert exc.value.code == "signature"


def test_ota_urls_are_https_only(monkeypatch):
    monkeypatch.setattr(ru, "OTA_ALLOW_HTTP", False)
    assert ru._ota_allowed_url("https://github.com/RiftOs-linux/releases/x") is True
    for bad in ("http://github.com/x", "file:///etc/passwd", "ftp://x/y",
                "https://", "//github.com/x", "/local/file", "", None):
        assert ru._ota_allowed_url(bad) is False
    monkeypatch.setattr(ru, "OTA_ALLOW_HTTP", True)
    assert ru._ota_allowed_url("http://127.0.0.1:1234/assets/x") is True
    assert ru._ota_allowed_url("file:///etc/passwd") is False
    monkeypatch.setattr(ru, "OTA_ALLOW_HTTP", False)
    with pytest.raises(ru.OtaError) as exc:
        ru._ota_request("http://127.0.0.1:9/x")
    assert exc.value.code == "invalid"


def test_ota_semver_ordering_and_equality():
    newer = ru._ota_version_newer
    assert newer("2.0.1", "2.0")
    assert newer("2.1.0", "2.0.9")
    assert newer("2.0.1", "2.0.1-beta.1")
    assert newer("2.0.0-beta.2", "2.0.0-beta.1")
    assert not newer("2.0.0", "2.0.0")
    assert not newer("2.0.0-beta.1", "2.0.0")
    assert not newer("1.9.9", "2.0")
    assert not newer("nonsense", "2.0")
    assert ru._ota_semver_tuple("v1.2.3", strict=True) is not None
    assert ru._ota_semver_tuple("1.2.3", strict=True) is None
    assert ru._ota_semver_tuple("v1.2", strict=True) is None
    assert ru._ota_semver_tuple("2.0") is not None


def manifest(version, **kw):
    name = kw.pop("name", "rift-desktop")
    pver = kw.pop("pver", version)
    data = payload_for(name, pver)
    pkg = {"name": name, "version": pver, "file": f"{name}_{pver}_amd64.deb",
           "sha256": sha256(data), "size": len(data), "kind": "system"}
    extra = kw.pop("packages", None)
    if extra is not None:
        pkgs = extra
    else:
        pkgs = [pkg]
    out = {"schema": 1, "version": version, "channel": "stable",
           "arch": [ru.NATIVE_ARCH], "minVersion": "1.0", "maxVersion": "99.0",
           "notes": "Notes", "packages": pkgs}
    out.update(kw)
    return out


def release(tag="v2.0.1", **kw):
    d = {"tag_name": tag, "prerelease": False, "draft": False, "body": "Body",
         "html_url": "https://github.com/RiftOs-linux/releases/releases/tag/" + tag,
         "assets": [{"name": n, "browser_download_url": "https://example.invalid/" + n}
                    for n in GOOD_ASSETS]}
    d.update(kw)
    return d


def test_ota_manifest_parses_and_marks_pending_entries():
    data = manifest("2.0.1", notes="Faster")
    meta, pending = ru._ota_parse_manifest(
        data, release("v2.0.1"), "stable", "2.0",
        {"rift-desktop": ("2.0.0", "rift-desktop", "2.0.0")})
    assert meta["latestVersion"] == "2.0.1" and meta["available"] is True
    assert meta["packages"] == 1 and meta["notes"] == "Faster"
    assert pending == [{
        "name": "rift-desktop", "from": "2.0.0", "to": "2.0.1", "origin": "Rift OTA",
        "kind": "system", "restart": True, "ota": True,
        "file": "rift-desktop_2.0.1_amd64.deb",
        "sha256": data["packages"][0]["sha256"],
        "size": data["packages"][0]["size"], "tag": "v2.0.1",
    }]
    assert ru.ready_key(pending, []) != ru.ready_key(
        [{**pending[0], "sha256": "0" * 64}], [])


def test_ota_manifest_never_downgrades_and_skips_current_packages():
    data = manifest("2.0.0")
    meta, pending = ru._ota_parse_manifest(
        data, release("v2.0.0"), "stable", "2.0",
        {"rift-desktop": ("2.0.0", "rift-desktop", "2.0.0")})
    assert pending == [] and meta["available"] is False and meta["latestVersion"] == "2.0.0"
    meta, pending = ru._ota_parse_manifest(
        manifest("1.9.0"), release("v1.9.0"), "stable", "2.0", {})
    assert pending == [] and meta["available"] is False
    # an already-installed newer version is not replaced either
    meta, pending = ru._ota_parse_manifest(
        manifest("2.0.1"), release("v2.0.1"), "stable", "2.0",
        {"rift-desktop": ("2.0.2", "rift-desktop", "2.0.2")})
    assert pending == [] and meta["available"] is False and meta["packages"] == 0


def test_ota_manifest_notes_and_body_fallback():
    data = manifest("2.0.1", notes="")
    meta, _ = ru._ota_parse_manifest(data, release("v2.0.1", body="From the release body"),
                                     "stable", "2.0", {})
    assert meta["notes"] == "From the release body"
    data = manifest("2.0.1", notes=["one", "two"])
    meta, _ = ru._ota_parse_manifest(data, release("v2.0.1"), "stable", "2.0", {})
    assert meta["notes"] == "one\ntwo"


@pytest.mark.parametrize("data,tag,channel,current,installed,code", [
    (manifest("2.0.1"), "v2.0.2", "stable", "2.0", {}, "invalid"),                 # tag vs manifest
    (manifest("2.0.1"), "2.0.1", "stable", "2.0", {}, "invalid"),                  # tag not vX.Y.Z
    (manifest("2.0.1", schema=2), "v2.0.1", "stable", "2.0", {}, "invalid"),
    (manifest("two"), "v2.0.1", "stable", "2.0", {}, "invalid"),
    (manifest("2.0.1", channel="beta"), "v2.0.1", "stable", "2.0", {}, "invalid"),
    (manifest("2.0.1", channel="nightly"), "v2.0.1", "stable", "2.0", {}, "invalid"),
    (manifest("2.0.1", channel="stable"), "v2.0.1", "beta", "2.0", {}, "invalid")
    if False else (manifest("2.0.1", channel="stable"), "v2.0.1", "stable", "2.0", {}, None),
    (manifest("2.0.1", arch=["not-" + ru.NATIVE_ARCH]), "v2.0.1", "stable", "2.0", {}, "incompatible"),
    (manifest("2.0.1", arch=[]), "v2.0.1", "stable", "2.0", {}, "incompatible"),
    (manifest("2.0.1", minVersion="2.1"), "v2.0.1", "stable", "2.0", {}, "incompatible"),
    (manifest("2.0.1", maxVersion="1.9"), "v2.0.1", "stable", "2.0", {}, "incompatible"),
    (manifest("2.0.1", minVersion="abc"), "v2.0.1", "stable", "2.0", {}, "invalid"),
    (manifest("2.0.1", maxVersion=2), "v2.0.1", "stable", "2.0", {}, "invalid"),
    (manifest("2.0.1", packages=[]), "v2.0.1", "stable", "2.0", {}, "invalid"),
    (manifest("2.0.1", packages="no"), "v2.0.1", "stable", "2.0", {}, "invalid"),
    (manifest("2.0.1", packages=[{"name": "Bad Name", "version": "2.0.1",
                                  "file": "a.deb", "sha256": "0" * 64, "size": 1, "kind": "system"}]),
     "v2.0.1", "stable", "2.0", {}, "invalid"),
    (manifest("2.0.1", packages=[{"name": "rift-desktop", "version": "",
                                  "file": "a.deb", "sha256": "0" * 64, "size": 1, "kind": "system"}]),
     "v2.0.1", "stable", "2.0", {}, "invalid"),
    (manifest("2.0.1", packages=[{"name": "rift-desktop", "version": "2.0.1",
                                  "file": "../a.deb", "sha256": "0" * 64, "size": 1, "kind": "system"}]),
     "v2.0.1", "stable", "2.0", {}, "invalid"),
    (manifest("2.0.1", packages=[{"name": "rift-desktop", "version": "2.0.1",
                                  "file": "a.rpm", "sha256": "0" * 64, "size": 1, "kind": "system"}]),
     "v2.0.1", "stable", "2.0", {}, "invalid"),
    (manifest("2.0.1", packages=[{"name": "rift-desktop", "version": "2.0.1",
                                  "file": "a_2.0.1~1_amd64.deb", "sha256": "0" * 64, "size": 1, "kind": "system"}]),
     "v2.0.1", "stable", "2.0", {}, "invalid"),
    (manifest("2.0.1", packages=[{"name": "rift-desktop", "version": "2.0.1",
                                  "file": "a_2.0.1:1_amd64.deb", "sha256": "0" * 64, "size": 1, "kind": "system"}]),
     "v2.0.1", "stable", "2.0", {}, "invalid"),
    (manifest("2.0.1", packages=[{"name": "rift-desktop", "version": "2.0.1",
                                  "file": "a.deb", "sha256": "zz", "size": 1, "kind": "system"}]),
     "v2.0.1", "stable", "2.0", {}, "invalid"),
    (manifest("2.0.1", packages=[{"name": "rift-desktop", "version": "2.0.1",
                                  "file": "a.deb", "sha256": "0" * 64, "size": 0, "kind": "system"}]),
     "v2.0.1", "stable", "2.0", {}, "invalid"),
    (manifest("2.0.1", packages=[{"name": "rift-desktop", "version": "2.0.1",
                                  "file": "a.deb", "sha256": "0" * 64,
                                  "size": ru.OTA_MAX_PACKAGE + 1, "kind": "system"}]),
     "v2.0.1", "stable", "2.0", {}, "invalid"),
    (manifest("2.0.1", packages=[{"name": "rift-desktop", "version": "2.0.1",
                                  "file": "a.deb", "sha256": "0" * 64, "size": 1, "kind": "toy"}]),
     "v2.0.1", "stable", "2.0", {}, "invalid"),
    (manifest("2.0.1", notes=7), "v2.0.1", "stable", "2.0", {}, "invalid"),
])
def test_ota_manifest_rejects_bad_releases(data, tag, channel, current, installed, code):
    prerelease = "-" in tag[1:]
    rel = release(tag, prerelease=prerelease, html_url="https://example.invalid/r")
    if code is None:
        meta, pending = ru._ota_parse_manifest(data, rel, channel, current, installed)
        assert meta["latestVersion"] == "2.0.1" and pending
        return
    with pytest.raises(ru.OtaError) as exc:
        ru._ota_parse_manifest(data, rel, channel, current, installed)
    assert exc.value.code == code


def test_ota_manifest_duplicate_packages_are_refused():
    data = manifest("2.0.1")
    pkg = data["packages"][0]
    data["packages"] = [pkg, dict(pkg)]
    with pytest.raises(ru.OtaError) as exc:
        ru._ota_parse_manifest(data, release("v2.0.1"), "stable", "2.0", {})
    assert exc.value.code == "invalid"
    data["packages"] = [pkg, {**pkg, "name": "rift-settings"}]
    with pytest.raises(ru.OtaError) as exc:
        ru._ota_parse_manifest(data, release("v2.0.1"), "stable", "2.0", {})
    assert exc.value.code == "invalid"


def test_ota_release_selection_skips_drafts_prereleases_and_incomplete_assets():
    rels = [
        release("v1.0.0"),
        release("v1.5.0"),
        release("v2.0.0-beta.1", prerelease=True),
        release("v9.0.0", draft=True),
        release("v8.0.0", assets=[{"name": "rift-ota.json"}]),
        release("nightly"),
        release("v7.0.0", assets=[{"name": n} for n in GOOD_ASSETS]),
    ]
    assert ru._ota_select_release(rels, "stable")["tag_name"] == "v1.5.0"
    assert ru._ota_select_release(rels, "beta")["tag_name"] == "v2.0.0-beta.1"
    assert ru._ota_select_release(rels[:1], "stable")["tag_name"] == "v1.0.0"
    assert ru._ota_select_release([], "stable") is None


# --- check against the fake GitHub server ------------------------------------

def test_check_reads_the_signed_github_release(ota):
    github = ota["github"]
    rel = github.add_release(
        "v2.0.1", packages=[("rift-desktop", None, "system"),
                            ("rift-settings", None, "app")],
        notes="Faster desktop and a smoother Settings page.",
        body="Release body")
    st = ru.check(ru.State(), now=1000.0)
    assert st.phase == "idle" and st.count == 2 and st.error is None
    pending = release_pending(st)
    assert set(pending) == {"rift-desktop", "rift-settings"}
    for name, entry in pending.items():
        assert entry["ota"] is True and entry["origin"] == "Rift OTA"
        assert entry["restart"] is True and entry["to"] == "2.0.1"
        assert entry["tag"] == "v2.0.1" and entry["from"] == "2.0.0"
        filename = f"{name}_2.0.1_{ru.NATIVE_ARCH}.deb"
        assert entry["file"] == filename
        assert entry["sha256"] == sha256(rel["debs"][filename])
        assert entry["size"] == len(rel["debs"][filename])
        assert entry["url"] == f"{github.base}/assets/v2.0.1/{filename}"
    assert st.totalBytes == sum(e["size"] for e in pending.values())
    assert st.downloadedBytes == 0
    assert st.kernelChange is False
    meta = st.ota
    assert meta["channel"] == "stable" and meta["currentVersion"] == "2.0"
    assert meta["latestVersion"] == "2.0.1" and meta["tag"] == "v2.0.1"
    assert meta["notes"] == "Faster desktop and a smoother Settings page."
    assert meta["available"] is True and meta["packages"] == 2
    assert meta["checkedAt"] == 1000.0 and meta["error"] == ""
    assert meta["detail"] == "" and meta["rateLimitUntil"] == 0
    assert meta["etag"] == github.etag
    assert meta["releaseUrl"].endswith("/releases/tag/v2.0.1")
    assert ru.validate(ru.to_json(st)) == []
    assert ru.checked_everything(st)
    # the state file keeps the OTA entries and metadata
    st2 = ru.from_json(ru.to_json(st))
    assert st2.pending == st.pending and st2.ota == st.ota


def test_check_uses_etag_and_the_verified_cache_on_304(ota):
    github = ota["github"]
    github.add_release("v2.0.1")
    st = ru.check(ru.State(), now=1000.0)
    first_assets = len(github.asset_calls)
    assert st.count == 1 and first_assets == 3
    # same answer: GitHub says 304 Not Modified
    st = ru.check(st, now=1001.0)
    assert github.api_answers[-1] == 304
    assert github.api_calls[-1]["headers"].get("if-none-match") == github.etag
    assert st.count == 1 and st.error is None
    assert st.ota["latestVersion"] == "2.0.1" and st.ota["error"] == ""
    assert st.ota["checkedAt"] == 1001.0
    assert st.ota["etag"] == github.etag
    assert len(github.asset_calls) == first_assets + 3


def test_rate_limit_falls_back_to_the_verified_cache_and_expires(ota):
    github = ota["github"]
    github.add_release("v2.0.1")
    t0 = time.time()
    st = ru.check(ru.State(), now=t0)
    assert st.count == 1 and st.ota["error"] == ""
    # GitHub's API is now rate limited, but the manifest and signature are cached
    github.api_mode = "rate403"
    calls = len(github.api_calls)
    st = ru.check(st, now=t0 + 1)
    meta = st.ota
    assert meta["error"] == "rate-limit" and meta["detail"]
    assert meta["rateLimitUntil"] >= int(t0) + 100
    assert release_pending(st).keys() == {"rift-desktop"}
    assert st.phase == "idle" and st.error is None
    assert ru.checked_everything(st) is False
    assert len(github.api_calls) == calls + 1
    # before the reset time GitHub is not asked again
    st = ru.check(st, now=t0 + 2)
    assert len(github.api_calls) == calls + 1
    assert release_pending(st).keys() == {"rift-desktop"}
    assert st.ota["error"] == "rate-limit"
    # after the reset time the API is asked again and the error clears
    github.api_mode = "ok"
    st = ru.check(st, now=meta["rateLimitUntil"] + 1)
    assert len(github.api_calls) == calls + 2
    assert st.ota["error"] == "" and st.ota["rateLimitUntil"] == 0
    assert st.ota["available"] is True and ru.checked_everything(st)


def test_rate_limit_with_nothing_cached_is_an_error_state(ota):
    github = ota["github"]
    github.api_mode = "rate429"
    t0 = time.time()
    st = ru.check(ru.State(), now=t0)
    assert st.phase == "error" and st.error["code"] == "ota-rate-limit"
    assert st.pending == [] and st.count == 0
    assert st.ota["error"] == "rate-limit" and st.ota["rateLimitUntil"] >= int(t0) + 60
    assert ru.checked_everything(st) is False
    assert ru.validate(ru.to_json(st)) == []
    # the wait is respected: no API call while the limit holds
    calls = len(github.api_calls)
    st = ru.check(st, now=t0 + 5)
    assert len(github.api_calls) == calls
    assert st.phase == "error" and st.error["code"] == "ota-rate-limit"


def test_network_failure_keeps_the_prepared_release_and_staged_files(ota):
    github = ota["github"]
    github.add_release("v2.0.1")
    t0 = time.time()
    st = ru.check(ru.State(), now=t0)
    st = ru.download(st)
    assert st.phase == "ready"
    entry = release_pending(st)["rift-desktop"]
    path = ru.ota_entry_path(entry)
    assert ru.ota_entry_ready(entry)
    ready = st.readyId
    # GitHub API gives 500: the cached release list + verified manifest are used
    github.api_mode = "error500"
    st = ru.check(st, now=t0 + 1)
    assert release_pending(st).keys() == {"rift-desktop"}
    assert st.phase == "ready" and st.readyId == ready
    assert st.ota["error"] == "server" and st.ota["available"] is True
    assert st.ota["latestVersion"] == "2.0.1" and st.ota["tag"] == "v2.0.1"
    assert ru.checked_everything(st) is False
    assert os.path.exists(path) and ru.ota_entry_ready(entry)
    # even the cached release list is gone: the state's verified set stays
    os.unlink(ru._ota_releases_cache_path())
    st = ru.check(st, now=t0 + 2)
    assert release_pending(st).keys() == {"rift-desktop"}
    assert st.phase == "ready" and st.readyId == ready
    assert st.ota["error"] == "server" and st.ota["available"] is True
    assert os.path.exists(path)


def test_a_release_is_refused_when_any_listed_package_asset_is_missing(ota):
    github = ota["github"]
    # rift-desktop 2.0.0 is already installed, so it is not pending; its
    # asset must still be present because the manifest entry lists it.
    rel = github.add_release("v2.0.1", packages=[
        ("rift-desktop", "2.0.0", "system"), ("rift-settings", None, "app")])
    rel["release"]["assets"] = [a for a in rel["release"]["assets"]
                                if a["name"] != "rift-desktop_2.0.0_amd64.deb"]
    st = ru.check(ru.State(), now=1000.0)
    assert st.ota["error"] == "invalid"
    assert "release is missing rift-desktop_2.0.0_amd64.deb" in st.ota["detail"]
    assert st.pending == [] and st.phase == "error"
    assert st.error["code"] == "ota-invalid"


def test_a_release_is_refused_when_any_listed_package_disagrees_with_sums(ota):
    github = ota["github"]
    # The non-pending package's SHA256SUMS line is signed, but differs from
    # the manifest's sha256: the bundle as a whole is inconsistent.
    def break_desktop(files, text):
        old = sha256(files["rift-desktop_2.0.0_amd64.deb"]).encode()
        return text.replace(old, b"0" * 64)
    github.add_release("v2.0.1", packages=[
        ("rift-desktop", "2.0.0", "system"), ("rift-settings", None, "app")],
        sums_mutator=break_desktop)
    st = ru.check(ru.State(), now=1000.0)
    assert st.ota["error"] == "invalid"
    assert "rift-desktop_2.0.0_amd64.deb does not match SHA256SUMS" in st.ota["detail"]
    assert st.pending == [] and st.phase == "error"
    assert st.error["code"] == "ota-invalid"


def test_a_tampered_release_is_refused_and_drops_the_pending_set(ota):
    github = ota["github"]
    github.add_release("v2.0.1")
    st = ru.check(ru.State(), now=1000.0)
    assert st.count == 1
    # a newer release appears whose checksums are signed but do not match
    # the manifest: the signature is valid, the manifest hash is not
    github.add_release("v2.0.2", sums_mutator=lambda files, text: text.replace(
        sha256(files["rift-ota.json"]).encode(), b"0" * 64))
    st = ru.check(st, now=1001.0)
    assert st.ota["error"] == "invalid"
    assert "does not match SHA256SUMS" in st.ota["detail"]
    assert st.pending == [] and st.count == 0
    assert st.phase == "error" and st.error["code"] == "ota-invalid"
    assert ru.checked_everything(st) is False


def test_a_release_with_a_bad_signature_is_refused(ota):
    github = ota["github"]
    github.add_release("v2.0.1", sig_bytes=b"-----BEGIN PGP SIGNATURE-----\nbad\n"
                     b"-----END PGP SIGNATURE-----\n")
    st = ru.check(ru.State(), now=1000.0)
    assert st.ota["error"] == "signature"
    assert st.pending == [] and st.phase == "error"
    assert st.error["code"] == "ota-invalid"


def test_a_release_for_another_architecture_is_incompatible(ota):
    github = ota["github"]
    github.add_release("v2.0.1", arch="not-" + ru.NATIVE_ARCH)
    st = ru.check(ru.State(), now=1000.0)
    assert st.ota["error"] == "incompatible"
    assert st.phase == "error" and st.error["code"] == "ota-invalid"


def test_an_up_to_date_check_cleans_stale_staged_files(ota):
    github = ota["github"]
    github.add_release("v2.0.0")        # same as current VERSION_ID 2.0
    stale = ota["paths"]["ota"] and os.path.join(ota["paths"]["ota"], "v1.9.0", "old.deb")
    os.makedirs(os.path.dirname(stale), exist_ok=True)
    with open(stale, "wb") as f:
        f.write(b"old")
    st = ru.check(ru.State(), now=1000.0)
    assert st.pending == [] and st.count == 0 and st.phase == "idle"
    assert st.ota["latestVersion"] == "2.0.0" and st.ota["available"] is False
    assert st.ota["error"] == "" and st.ota["notes"]
    assert not os.path.exists(os.path.dirname(stale))
    assert ru.checked_everything(st)


def test_switching_channel_selects_beta_prerelease(ota):
    github = ota["github"]
    github.add_release("v2.0.1", channel="stable")
    github.add_release("v2.1.0-beta.1", channel="beta", prerelease=True)
    st = ru.check(ru.State(), now=1000.0)
    assert st.ota["latestVersion"] == "2.0.1"
    st.otaChannel = "beta"
    ru.save(st)
    st = ru.check(st, now=1001.0)
    assert st.ota["channel"] == "beta"
    assert st.ota["latestVersion"] == "2.1.0-beta.1"
    assert st.ota["tag"] == "v2.1.0-beta.1"
    assert release_pending(st)["rift-desktop"]["to"] == "2.1.0-beta.1"
    # a stable check of a prerelease release is not selected
    st.otaChannel = "stable"
    ru.save(st)
    st = ru.check(st, now=1002.0)
    assert st.ota["latestVersion"] == "2.0.1"


def test_check_ignores_github_when_the_channel_is_unknown(ota):
    github = ota["github"]
    github.add_release("v2.0.1")
    st = ru.check(ru.State(otaChannel="nightly"), now=1000.0)
    assert st.ota["channel"] == "stable" and st.ota["latestVersion"] == "2.0.1"


def test_download_access_error_is_a_server_error(ota):
    github = ota["github"]
    github.add_release("v2.0.1")
    st = ru.check(ru.State(), now=1000.0)
    github.asset_status["v2.0.1/rift-ota.json"] = 404
    # even if the manifest is cached on disk, an expired/changed release is refused
    st = ru.check(st, now=1001.0)
    assert st.ota["error"] == "not-found"
    assert st.ota["detail"].startswith("HTTP 404")
    assert st.pending == [] and st.phase == "error" and st.error["code"] == "server"


# --- downloads: staging, checksums, resume ----------------------------------

def test_download_stages_verified_packages_atomically(ota):
    github = ota["github"]
    rel = github.add_release("v2.0.1", packages=[("rift-desktop", None, "system"),
                                                ("rift-settings", None, "app")])
    st = ru.check(ru.State(), now=1000.0)
    total = st.totalBytes
    st = ru.download(st)
    assert st.phase == "ready" and st.error is None
    assert st.totalBytes == total and st.downloadedBytes == total
    assert st.readyId == ru.ready_key(st.pending, st.firmware)
    pending = release_pending(st)
    for name, entry in pending.items():
        path = ru.ota_entry_path(entry)
        assert ru.ota_entry_ready(entry)
        assert path == os.path.join(ota["paths"]["ota"], "v2.0.1", entry["file"])
        with open(path, "rb") as f:
            assert f.read() == rel["debs"][entry["file"]]
        with open(path + ".ok") as f:
            assert f.read().strip() == entry["sha256"]
        assert not os.path.exists(path + ".part")
        assert path.endswith(".deb")
    assert ru.ota_bytes_needed(st.pending) == 0
    assert ru.ota_progress_bytes(st.pending) == total
    assert github.asset_calls[-2:]
    # a second download has nothing to fetch
    calls = len(github.asset_calls)
    st = ru.download(st)
    assert st.phase == "ready" and len(github.asset_calls) == calls


def test_download_resumes_an_interrupted_file_with_range(ota):
    github = ota["github"]
    filename = f"rift-desktop_2.0.1_{ru.NATIVE_ARCH}.deb"
    rel = github.add_release("v2.0.1", packages=[("rift-desktop", None, "system")],
                             payload_size=300000)
    payload = rel["debs"][filename]
    st = ru.check(ru.State(), now=1000.0)
    github.truncate_once[f"v2.0.1/{filename}"] = 120000
    st = ru.download(st)
    entry = release_pending(st)["rift-desktop"]
    path = ru.ota_entry_path(entry)
    part = path + ".part"
    assert st.phase == "error" and st.error["code"] == "no-internet"
    assert st.readyId == ""
    assert not os.path.exists(path) and not os.path.exists(path + ".ok")
    assert os.path.exists(part)
    got = os.path.getsize(part)
    assert 0 < got < len(payload)
    # the next download resumes from the partial file with a Range request
    st = ru.download(st)
    assert st.phase == "ready" and st.error is None
    ranges = [c["range"] for c in github.asset_calls if c["name"] == filename]
    assert ranges[-1] == f"bytes={got}-"
    assert ru.ota_entry_ready(entry)
    with open(path, "rb") as f:
        assert f.read() == payload
    assert not os.path.exists(part)


def test_download_restarts_when_the_server_ignores_range(ota):
    github = ota["github"]
    filename = f"rift-desktop_2.0.1_{ru.NATIVE_ARCH}.deb"
    rel = github.add_release("v2.0.1", payload_size=200000)
    st = ru.check(ru.State(), now=1000.0)
    entry = release_pending(st)["rift-desktop"]
    path = ru.ota_entry_path(entry)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".part", "wb") as f:
        f.write(b"old partial bytes")
    github.ignore_range.add(f"v2.0.1/{filename}")
    st = ru.download(st)
    assert st.phase == "ready" and st.error is None
    assert any(c["name"] == filename and c["range"] for c in github.asset_calls)
    with open(path, "rb") as f:
        assert f.read() == rel["debs"][filename]
    assert not os.path.exists(path + ".part")


def test_download_retries_without_range_after_416(ota):
    github = ota["github"]
    filename = f"rift-desktop_2.0.1_{ru.NATIVE_ARCH}.deb"
    rel = github.add_release("v2.0.1", payload_size=120000)
    st = ru.check(ru.State(), now=1000.0)
    entry = release_pending(st)["rift-desktop"]
    path = ru.ota_entry_path(entry)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".part", "wb") as f:
        f.write(rel["debs"][filename][:1000])
    github.force_416.add(f"v2.0.1/{filename}")
    st = ru.download(st)
    assert st.phase == "ready" and st.error is None
    calls = [c for c in github.asset_calls if c["name"] == filename]
    assert calls[0]["range"] is not None and calls[-1]["range"] is None
    assert ru.ota_entry_ready(release_pending(st)["rift-desktop"])
    with open(path, "rb") as f:
        assert f.read() == rel["debs"][filename]


def test_download_removes_a_complete_part_with_the_wrong_hash(ota):
    github = ota["github"]
    filename = f"rift-desktop_2.0.1_{ru.NATIVE_ARCH}.deb"
    rel = github.add_release("v2.0.1", payload_size=8000)
    st = ru.check(ru.State(), now=1000.0)
    entry = release_pending(st)["rift-desktop"]
    path = ru.ota_entry_path(entry)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bad = b"x" * len(rel["debs"][filename])
    with open(path + ".part", "wb") as f:
        f.write(bad)
    st = ru.download(st)
    # the bad complete partial is discarded and the file fetched again
    assert st.phase == "ready" and st.error is None
    with open(path, "rb") as f:
        assert f.read() == rel["debs"][filename]


def test_download_checksum_mismatch_is_ota_invalid_and_never_staged(ota):
    github = ota["github"]
    filename = f"rift-desktop_2.0.1_{ru.NATIVE_ARCH}.deb"
    github.add_release("v2.0.1")
    st = ru.check(ru.State(), now=1000.0)
    entry = release_pending(st)["rift-desktop"]
    path = ru.ota_entry_path(entry)
    good = github.assets[("v2.0.1", filename)]
    github.assets[("v2.0.1", filename)] = (b"X" * len(good))
    st = ru.download(st)
    assert st.phase == "error" and st.error["code"] == "ota-invalid"
    assert "checksum mismatch" in st.error["detail"]
    assert st.readyId == ""
    assert not ru.ota_entry_ready(entry)
    assert not os.path.exists(path) and not os.path.exists(path + ".part")
    assert not os.path.exists(path + ".ok")
    # restoring the good asset lets a retry succeed
    github.assets[("v2.0.1", filename)] = good
    st = ru.download(st)
    assert st.phase == "ready" and ru.ota_entry_ready(entry)


def test_download_refuses_without_room_before_touching_the_network(ota, monkeypatch):
    github = ota["github"]
    github.add_release("v2.0.1")
    st = ru.check(ru.State(), now=1000.0)
    assets = len(github.asset_calls)
    monkeypatch.setattr(ru, "free_bytes", lambda p: 1024)
    st = ru.download(st)
    assert st.phase == "error" and st.error["code"] == "no-space"
    assert len(github.asset_calls) == assets
    assert st.readyId == ""


def test_download_write_full_is_reported_as_no_space(ota, monkeypatch):
    github = ota["github"]
    filename = f"rift-desktop_2.0.1_{ru.NATIVE_ARCH}.deb"
    github.add_release("v2.0.1")
    st = ru.check(ru.State(), now=1000.0)
    entry = release_pending(st)["rift-desktop"]
    path = ru.ota_entry_path(entry)
    real_open = builtins.open

    def failing_open(file, mode="r", *args, **kwargs):
        if isinstance(file, str) and file == path + ".part" and "b" in mode:
            raise OSError(errno.ENOSPC, "No space left on device", file)
        return real_open(file, mode, *args, **kwargs)

    monkeypatch.setattr(builtins, "open", failing_open)
    st = ru.download(st)
    monkeypatch.setattr(builtins, "open", real_open)
    assert st.phase == "error" and st.error["code"] == "no-space"
    assert "could not save" in st.error["detail"]
    assert not ru.ota_entry_ready(entry)


def test_download_asset_http_error_is_a_server_error(ota):
    github = ota["github"]
    filename = f"rift-desktop_2.0.1_{ru.NATIVE_ARCH}.deb"
    github.add_release("v2.0.1")
    st = ru.check(ru.State(), now=1000.0)
    github.asset_status[f"v2.0.1/{filename}"] = 404
    st = ru.download(st)
    assert st.phase == "error" and st.error["code"] == "server"
    assert "HTTP 404" in st.error["detail"]
    assert st.readyId == ""


def test_download_combines_ota_and_apt_bytes_and_progress(ota, monkeypatch):
    github = ota["github"]
    tools = FakeTools(simulate="apt-simulate.txt", uris="apt-print-uris.txt")
    monkeypatch.setattr(ru, "run", tools.run)
    github.add_release("v2.0.1", packages=[("rift-desktop", None, "system")],
                       payload_size=200000)
    st = ru.check(ru.State(), now=1000.0)
    assert st.count == 8                       # 7 apt + 1 OTA
    ota_size = release_pending(st)["rift-desktop"]["size"]
    apt_size = 3260116 + 15728640 + 72351744
    assert st.totalBytes == ota_size + apt_size
    seen = []

    def fake_stream(cmd, on_status):
        assert "-d" in cmd
        for line in open(os.path.join(os.path.dirname(__file__), "fixtures",
                                      "apt-status-download.txt")).read().splitlines():
            on_status(*ru.parse_status(line))
            seen.append(ru.load().downloadedBytes)
        return 0, ""

    monkeypatch.setattr(ru, "run_with_status", fake_stream)
    st = ru.download(st)
    assert st.phase == "ready" and st.error is None
    assert st.totalBytes == ota_size + apt_size
    assert st.downloadedBytes == ota_size + apt_size
    assert st.readyId == ru.ready_key(st.pending, st.firmware)
    assert seen == sorted(seen) and seen[-1] == ota_size + apt_size
    assert seen[0] >= ota_size
    assert ru.ota_entry_ready(release_pending(st)["rift-desktop"])


# --- pending-set helpers -------------------------------------------------------

def entry(name, version, ota=False):
    e = {"name": name, "from": "1.0", "to": version, "origin": "Rift OTA" if ota else "Ubuntu",
         "kind": "system"}
    if ota:
        e.update({"ota": True, "file": f"{name}_{version}.deb", "sha256": "a" * 64,
                  "size": 10, "tag": "v" + version, "url": "https://example.invalid/x.deb"})
    return e


def test_merge_pending_prefers_the_newer_and_keeps_the_ota_on_equal():
    apt = [entry("a", "1.0"), entry("b", "2.0"), entry("c", "1.0")]
    ota_entries = [entry("a", "1.1", True), entry("b", "1.9", True), entry("d", "1.0", True)]
    merged = {p["name"]: p for p in ru.merge_pending(apt, ota_entries)}
    assert [p["name"] for p in ru.merge_pending(apt, ota_entries)] == ["a", "b", "c", "d"]
    assert merged["a"]["ota"] is True and merged["a"]["to"] == "1.1"
    assert merged["b"].get("ota") is None and merged["b"]["to"] == "2.0"
    assert merged["c"].get("ota") is None and merged["d"]["ota"] is True
    equal = [entry("a", "1.1"), entry("x", "1.0")]
    merged = {p["name"]: p for p in ru.merge_pending(equal, [entry("a", "1.1", True)])}
    assert merged["a"]["ota"] is True


def test_ota_entries_are_always_offline_and_never_live(monkeypatch):
    ota_e = entry("firefox", "2.0", True)
    monkeypatch.setattr(ru, "run", lambda *a, **k: (_ for _ in ()).throw(AssertionError()))
    assert ru.offline_names([ota_e]) == {"firefox"}
    assert ru.live_set([ota_e]) == set()
    ready = dict(ota_e)
    monkeypatch.setattr(ru, "ota_entry_ready", lambda p: True)
    assert ru.cached_set([ready]) == [ready]
    # not ready: no run needed either because there are no apt entries
    monkeypatch.setattr(ru, "ota_entry_ready", lambda p: False)
    assert ru.cached_set([ready]) == []


def test_set_bytes_to_download_adds_ota_and_apt(monkeypatch):
    ota_e = entry("rift-desktop", "2.0.1", True)
    apt_e = entry("firefox", "141")
    monkeypatch.setattr(ru, "bytes_to_download", lambda: 5000)
    monkeypatch.setattr(ru, "ota_entry_ready", lambda p: False)
    assert ru.set_bytes_to_download([ota_e]) == 10          # apt not asked
    assert ru.set_bytes_to_download([ota_e, apt_e]) == 5010
    monkeypatch.setattr(ru, "ota_entry_ready", lambda p: True)
    assert ru.set_bytes_to_download([ota_e, apt_e]) == 5000
    assert ru.ota_bytes_needed([ota_e]) == 0


def test_ready_key_includes_ota_digest_and_not_apt():
    a = entry("x", "1.0", True)
    b = dict(a, sha256="b" * 64)
    assert ru.ready_key([a], []) != ru.ready_key([b], [])
    apt = entry("y", "1.0")
    assert ru.ready_key([apt], []) == ru.ready_key([dict(apt, sha256="c" * 64)], [])


def test_still_pending_checks_ota_against_dpkg(paths, ota):
    ota_e = entry("rift-desktop", "2.0.1", True)
    write_dpkg_status(ota["paths"]["dpkg"], {"rift-desktop": "2.0.0"})
    assert ru.still_pending([ota_e]) == [ota_e]
    write_dpkg_status(ota["paths"]["dpkg"], {"rift-desktop": "2.0.1"})
    assert ru.still_pending([ota_e]) == []
    write_dpkg_status(ota["paths"]["dpkg"], {"rift-desktop": "2.0.2"})
    assert ru.still_pending([ota_e]) == []
    write_dpkg_status(ota["paths"]["dpkg"], {})
    assert ru.still_pending([ota_e]) == [ota_e]


# --- install at start-up ------------------------------------------------------

def stage_one(ota, tag="v2.0.1", package="linux-image-7.1.0-rift", kind="kernel",
              installed=None):
    github = ota["github"]
    if installed is not None:
        write_dpkg_status(ota["paths"]["dpkg"], installed)
    rel = github.add_release(tag, packages=[(package, None, kind)])
    st = ru.check(ru.State(), now=1000.0)
    st = ru.download(st)
    assert st.phase == "ready", st.error
    return st, rel["debs"][f"{package}_{tag[1:]}_{ru.NATIVE_ARCH}.deb"]


def test_ota_archive_name_uses_the_name_apt_expects():
    assert ru.ota_archive_name(
        {"name": "konsole", "to": "4:25.12.3-0ubuntu1+rift10"},
        "/stage/konsole_25.12.3-0ubuntu1+rift10_amd64.deb",
    ) == "konsole_4%3a25.12.3-0ubuntu1+rift10_amd64.deb"
    assert ru.ota_archive_name(
        {"name": "rift-wine", "to": "11.22-1~rift4"},
        "/stage/rift-wine_11.22-1.rift4_amd64.deb",
    ) == "rift-wine_11.22-1~rift4_amd64.deb"
    assert ru.ota_archive_name(
        {"name": "rift-settings", "to": "2.0.0+rift2"},
        "/stage/rift-settings_2.0.0+rift2_amd64.deb",
    ) == "rift-settings_2.0.0+rift2_amd64.deb"


def test_install_ota_packages_installs_staged_local_debs_without_network(ota, monkeypatch):
    st, payload = stage_one(ota, installed={"linux-image-7.1.0-rift": "1.0"})
    pending = st.pending
    seen = {"cmds": [], "items": [], "percents": [], "env": []}
    archive = os.path.join(os.path.dirname(ru.ota_entry_path(pending[0])), ".apt-cache")

    def fake_status(cmd, on_status, **kw):
        seen["cmds"].append(cmd)
        seen["env"].append(ru.APT_ENV.get("DISABLE_APT_SNAPSHOT"))
        seen["cache"] = sorted(os.listdir(archive))
        on_status("pmstatus", "linux-image-7.1.0-rift", 40.0, "Unpacking")
        on_status("pmstatus", "linux-image-7.1.0-rift", 50.0, "Unpacking")
        on_status("pmstatus", "linux-image-7.1.0-rift", 100.0, "Installed")
        write_dpkg_status(ota["paths"]["dpkg"], {"linux-image-7.1.0-rift": "2.0.1"})
        return 0, "ok"

    monkeypatch.setattr(ru, "run_with_status", fake_status)
    monkeypatch.setattr(ru, "run", lambda *a, **k: (0, "", ""))
    ok, out = ru.install_ota_packages(
        pending, lambda pct: seen["percents"].append(pct),
        on_item=lambda item: seen["items"].append(item))
    assert ok is True and out == "ok"
    assert len(seen["cmds"]) == 1
    cmd = seen["cmds"][0]
    path = ru.ota_entry_path(pending[0])
    assert cmd == ["apt-get", *ru.APT_OPTS, "-o", f"Dir::Cache::archives={archive}",
                   "-y", *ru.FROM_CACHE, "install", path]
    assert seen["cache"] == [os.path.basename(path)]
    assert not os.path.exists(archive)
    assert path.startswith(ota["paths"]["ota"])
    assert "--no-download" in cmd and "--fix-missing" in cmd
    assert seen["items"] == ["linux-image-7.1.0-rift"]
    assert seen["percents"] == [40, 50, 100]
    assert ru.still_pending(pending) == []


def test_install_ota_packages_skips_missing_tampered_and_newer_packages(ota, monkeypatch):
    st, payload = stage_one(ota, installed={"linux-image-7.1.0-rift": "1.0"})
    entry = st.pending[0]
    path = ru.ota_entry_path(entry)
    calls = []
    monkeypatch.setattr(ru, "run", lambda *a, **k: (0, "", ""))
    monkeypatch.setattr(ru, "run_with_status",
                        lambda *a, **k: calls.append(a) or (0, "ok"))
    # tampered after verification: never handed to apt, mark removed for refetch
    with open(path, "r+b") as f:
        f.seek(0)
        f.write(b"ZZZZ")
    ok, out = ru.install_ota_packages(st.pending, lambda pct: None)
    assert (ok, out) == (True, "")
    assert calls == []
    assert not os.path.exists(path) and not os.path.exists(path + ".ok")
    # missing file with a leftover mark: skipped, no apt run
    monkeypatch.setattr(ru, "ota_entry_ready", lambda p: True)
    ok, out = ru.install_ota_packages(st.pending, lambda pct: None)
    assert (ok, out) == (True, "") and calls == []
    # already installed at a newer version: never a downgrade
    file_path = ru.ota_entry_path(entry)
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    with open(file_path, "wb") as f:
        f.write(payload)
    with open(file_path + ".ok", "w") as f:
        f.write(entry["sha256"] + "\n")
    write_dpkg_status(ota["paths"]["dpkg"], {"linux-image-7.1.0-rift": "2.0.2"})
    ok, out = ru.install_ota_packages(st.pending, lambda pct: None)
    assert (ok, out) == (True, "") and calls == []
    assert os.path.exists(file_path)


def test_install_ota_packages_retries_and_reports_failure(ota, monkeypatch):
    st, _ = stage_one(ota, installed={"linux-image-7.1.0-rift": "1.0"})
    results = [(100, "E: dpkg was interrupted"), (0, "ok second time")]
    seen = []
    monkeypatch.setattr(ru, "run", lambda *a, **k: seen.append(a[0]) or (0, "", ""))
    monkeypatch.setattr(ru, "run_with_status",
                        lambda *a, **k: seen.append("status") or results.pop(0))
    ok, out = ru.install_ota_packages(st.pending, lambda pct: None)
    assert ok is True and out == "ok second time"
    assert "status" in seen and any(isinstance(c, list) and c[:2] == ["dpkg", "--configure"]
                                    for c in seen)
    # both attempts fail
    st, _ = stage_one(ota, tag="v2.0.2", installed={"linux-image-7.1.0-rift": "1.0"})
    seen.clear()
    calls = [0]

    def always_fail(*a, **k):
        calls[0] += 1
        return 100, f"E: failure {calls[0]}"
    monkeypatch.setattr(ru, "run_with_status", always_fail)
    ok, out = ru.install_ota_packages(st.pending, lambda pct: None)
    assert ok is False and calls[0] == 2
    assert "failure 1" in out and "failure 2" in out


def test_install_offline_installs_ota_between_the_restore_points(ota, monkeypatch):
    paths = ota["paths"]
    st, payload = stage_one(ota, package="linux-image-7.1.0-rift", kind="kernel",
                            installed={"linux-image-7.1.0-rift": "1.0"})
    assert ru.arm(st, "restart", 0, 1000.0) == 0
    ru.save(st)
    # snapper is configured: create pre and post snapshots around the install
    with open(ru.SNAPPER_CONFIG, "w") as f:
        f.write("")
    order = []
    snapper = [0]
    monkeypatch.setattr(ru, "plymouth", lambda *a: None)
    monkeypatch.setattr(ru, "plymouth_running", lambda: True)

    def fake_install(on_percent, followups=None, on_item=None):
        order.append(("apt-upgrade", ru.APT_ENV.get("DISABLE_APT_SNAPSHOT")))
        return True, ""

    monkeypatch.setattr(ru, "install_packages", fake_install)
    monkeypatch.setattr(ru, "remove_obsolete", lambda: order.append(("obsolete", None)) or False)

    def fake_run(cmd, timeout=3600):
        if cmd[:2] == ru.SNAPPER[:2]:
            if "create" in cmd and "pre" in cmd:
                order.append(("snapper-pre", cmd[-1]))
                return 0, "42\n", ""
            if "create" in cmd and "post" in cmd:
                order.append(("snapper-post", cmd[-1]))
                return 0, "43\n", ""
        if cmd[:2] == ["dpkg", "--audit"]:
            return 0, "", ""
        return 0, "", ""

    monkeypatch.setattr(ru, "run", fake_run)

    def fake_status(cmd, on_status, **kw):
        order.append(("ota-install", cmd[-1], ru.APT_ENV.get("DISABLE_APT_SNAPSHOT")))
        on_status("pmstatus", "linux-image-7.1.0-rift", 100.0, "Installed")
        write_dpkg_status(paths["dpkg"], {"linux-image-7.1.0-rift": "2.0.1"})
        return 0, ""

    monkeypatch.setattr(ru, "run_with_status", fake_status)
    action = ru.install_offline(ru.load(), now=777.0)
    # a kernel package means the boot has to restart after the install
    assert action == "restart"
    names = [o[0] for o in order]
    assert names == ["snapper-pre", "apt-upgrade", "ota-install", "obsolete", "snapper-post"]
    assert order[1][1] == "yes" and order[2][2] == "yes"
    assert "DISABLE_APT_SNAPSHOT" not in ru.APT_ENV
    st = ru.load()
    assert st.lastInstall == {"time": 777.0, "count": 1, "firmware": 0, "ok": True}
    assert (st.phase, st.count, st.pending, st.readyId, st.needsRestart, st.armed) == \
        ("idle", 0, [], "", False, None)
    assert not os.path.lexists(paths["link"])
    # staged OTA files are cleaned after a successful install, the cache stays
    tag_dir = os.path.join(paths["ota"], "v2.0.1")
    assert not os.path.exists(tag_dir)
    assert os.path.isdir(os.path.join(paths["ota"], "cache"))
    assert ru.validate(ru.to_json(st)) == []


def test_install_offline_failure_keeps_the_staged_packages(ota, monkeypatch):
    paths = ota["paths"]
    st, _ = stage_one(ota, package="rift-desktop", kind="system",
                      installed={"rift-desktop": "2.0.0"})
    entry = release_pending(st)["rift-desktop"]
    staged = ru.ota_entry_path(entry)
    assert ru.arm(st, "shutdown", 0, 1000.0) == 0
    ru.save(st)
    monkeypatch.setattr(ru, "plymouth", lambda *a: None)
    monkeypatch.setattr(ru, "plymouth_running", lambda: True)
    monkeypatch.setattr(ru, "install_packages", lambda on_percent, **kw: (True, ""))
    monkeypatch.setattr(ru, "dpkg_half_configured", lambda: False)
    monkeypatch.setattr(ru, "run", lambda cmd, timeout=3600: (0, "", ""))
    monkeypatch.setattr(ru, "run_with_status", lambda *a, **k: (100, "E: boom"))
    action = ru.install_offline(ru.load(), now=778.0)
    assert action == "shutdown"
    st = ru.load()
    assert st.error["code"] == "install-failed" and "boom" in st.error["detail"]
    assert st.lastInstall["ok"] is False
    assert st.pending and st.pending[0]["name"] == "rift-desktop"
    assert not os.path.lexists(paths["link"])
    assert os.path.exists(staged) and ru.ota_entry_ready(entry)


# --- automatic checking and the channel switches ------------------------------

def test_ota_preferences_commands(paths, monkeypatch, capsys):
    monkeypatch.setattr(ru.os, "geteuid", lambda: 1000)
    ru.save(ru.State(otaChannel="beta", autoCheck=False))
    assert ru.main(["rift-update", "ota-channel", "status"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data == {"channel": "beta", "channels": ["stable", "beta"]}
    assert ru.main(["rift-update", "ota-channel"]) == 0
    assert json.loads(capsys.readouterr().out)["channel"] == "beta"
    assert ru.main(["rift-update", "auto-check", "status"]) == 0
    assert json.loads(capsys.readouterr().out) == {"autoCheck": False}
    # changing needs root
    assert ru.main(["rift-update", "ota-channel", "stable"]) == 1
    assert ru.main(["rift-update", "auto-check", "on"]) == 1
    # the saved file is unchanged
    assert (ru.load().otaChannel, ru.load().autoCheck) == ("beta", False)
    monkeypatch.setattr(ru.os, "geteuid", lambda: 0)
    assert ru.main(["rift-update", "ota-channel", "stable"]) == 0
    assert ru.load().otaChannel == "stable"
    assert ru.main(["rift-update", "auto-check", "on"]) == 0
    assert ru.load().autoCheck is True
    assert ru.main(["rift-update", "ota-channel", "nightly"]) == 2
    assert ru.main(["rift-update", "auto-check", "maybe"]) == 2
    # both survive a long run that saves owner keys from disk
    ru.save(ru.State(otaChannel="beta", autoCheck=False))
    ru.save_run(ru.State(otaChannel="stable", autoCheck=True))
    st = ru.load()
    assert (st.otaChannel, st.autoCheck) == ("beta", False)


def test_auto_check_off_skips_the_periodic_check_but_a_person_can_ask(paths, monkeypatch):
    monkeypatch.setattr(ru, "CHECK_ASKED", os.path.join(os.path.dirname(paths["state"]),
                                                        "check-asked"))
    monkeypatch.setattr(ru, "live_running", lambda: True)
    calls = []

    def fake_check(state, now=None, **kw):
        calls.append((now, kw))
        return state

    monkeypatch.setattr(ru, "check", fake_check)
    st = ru.State(autoCheck=False)
    ru.save(st)
    assert ru.run_auto(st, "auto", 1000.0) == 0
    assert calls == []
    assert ru.load().autoCheck is False
    assert ru.load().phase == "idle"
    # "Check for updates" sets the mark; that check runs even with auto off
    os.makedirs(os.path.dirname(ru.CHECK_ASKED), exist_ok=True)
    with open(ru.CHECK_ASKED, "w") as f:
        f.write("1000\n")
    assert ru.run_auto(st, "auto", 1000.0) == 0
    assert len(calls) == 1 and calls[0][1].get("asked") is True
    assert not os.path.exists(ru.CHECK_ASKED)


def test_auto_check_off_does_not_refresh_an_armed_set(paths, monkeypatch):
    monkeypatch.setattr(ru, "CHECK_ASKED", os.path.join(os.path.dirname(paths["state"]),
                                                        "check-asked"))
    seen = []
    monkeypatch.setattr(ru, "refresh_armed",
                        lambda state, now, **kw: seen.append(kw) or state)
    st = ru.State(phase="armed", autoCheck=False, readyId="r", armed={"then": "restart", "at": 0})
    assert ru.run_auto(st, "auto", 1000.0) == 0
    assert seen == []
    os.makedirs(os.path.dirname(ru.CHECK_ASKED), exist_ok=True)
    with open(ru.CHECK_ASKED, "w") as f:
        f.write("1000\n")
    assert ru.run_auto(st, "auto", 1000.0) == 0
    assert seen == [{"asked": True}]
