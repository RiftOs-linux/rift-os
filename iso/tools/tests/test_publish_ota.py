# SPDX-License-Identifier: GPL-3.0-or-later
"""publish-ota: the signed GitHub Releases OTA bundle, its checks, and the
gh commands that attach it to a release. Needs gpg, gpgv and dpkg-deb.

    PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tools/tests
"""
import contextlib
import importlib.machinery
import importlib.util
import io
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

TOOLS = pathlib.Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True  # no __pycache__ in the repo
sys.path.insert(0, str(TOOLS))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import rift_publish as rp  # noqa: E402
from testkey import make_test_key  # noqa: E402
from test_publish_repo import make_deb  # noqa: E402

HAVE = all(shutil.which(t) for t in ("gpg", "gpgv", "dpkg-deb"))


def load(name):
    loader = importlib.machinery.SourceFileLoader(name.replace("-", "_"), str(TOOLS / name))
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
    loader.exec_module(module)
    return module


po = load("publish-ota")


class FakeRunner:
    """Stands in for subprocess.run: records gh calls and answers them."""

    def __init__(self, exists=False, fail_on=None, assets=None):
        self.exists = exists
        self.fail_on = fail_on
        self.assets = assets
        self.calls = []

    def __call__(self, cmd, **kwargs):
        cmd = [str(c) for c in cmd]
        self.calls.append(cmd)
        if self.fail_on and self.fail_on(cmd):
            return subprocess.CompletedProcess(cmd, 1, "", "")
        if cmd[:3] == ["gh", "release", "view"]:
            if "--json" in cmd:
                if self.assets is None:
                    return subprocess.CompletedProcess(cmd, 1, "", "no assets")
                payload = {"assets": [{"name": n, "size": s} for n, s in self.assets.items()]}
                return subprocess.CompletedProcess(cmd, 0, json.dumps(payload), "")
            return subprocess.CompletedProcess(cmd, 0 if self.exists else 1, "", "")
        return subprocess.CompletedProcess(cmd, 0, "", "")

    def verbs(self):
        return [c[1:3] for c in self.calls]


@unittest.skipIf(not HAVE, "missing gpg, gpgv or dpkg-deb")
class OtaBundleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = pathlib.Path(tempfile.mkdtemp())
        cls.home, cls.keyring, cls.sub = make_test_key(cls.tmp)
        cls.conf = dict(rp.settings(), GNUPGHOME=str(cls.home), SIGNING_KEY=cls.sub)

    @classmethod
    def tearDownClass(cls):
        subprocess.run(["gpgconf", "--kill", "gpg-agent"],
                       env=dict(os.environ, GNUPGHOME=str(cls.home)))
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def setUp(self):
        self.work = pathlib.Path(tempfile.mkdtemp(dir=self.tmp))
        self.debs = self.work / "debs"
        self.debs.mkdir()
        self.out = self.work / "ota"

    def deb(self, name, version, arch="amd64", payload=None):
        return make_deb(self.debs, name, version, payload or f"{name} {version}", arch=arch)

    def build(self, version="2.0.1", channel="stable", **kwargs):
        kwargs.setdefault("notes", "Kernel 7.4 and a faster shell")
        kwargs.setdefault("published_at", 1793376000)
        kwargs.setdefault("keyring", self.keyring)
        kwargs.setdefault("conf", self.conf)
        return po.build_bundle(version, channel, self.debs, self.out, **kwargs)

    def signed_sums(self, out, sums_text):
        """Replace SHA256SUMS with arbitrary text, signed, as verify_bundle sees it."""
        out = pathlib.Path(out)
        (out / po.CHECKSUMS).write_text(sums_text, encoding="utf-8")
        rp.sign_detached(self.conf, out / po.CHECKSUMS, out / po.SIGNATURE)

    # --- prepare -----------------------------------------------------------

    def test_prepare_writes_a_signed_bundle_the_client_can_verify(self):
        self.deb("rift-system", "2.0.1")
        self.deb("rift-shell", "2.0.1", arch="all")
        self.deb("firefox", "141.0")
        kinds = {"rift-system": "system", "rift-shell": "app", "firefox": "app"}
        manifest = self.build(min_version="1.0", max_version="2.9.0", kind_map=kinds)
        out = self.out
        self.assertFalse(out.with_name(out.name + ".new").exists())
        self.assertEqual(json.loads((out / po.MANIFEST).read_text(encoding="utf-8")), manifest)
        self.assertEqual(manifest["schema"], 1)
        self.assertEqual(manifest["version"], "2.0.1")
        self.assertEqual(manifest["channel"], "stable")
        self.assertEqual(manifest["arch"], "amd64")
        self.assertEqual(manifest["publishedAt"], 1793376000)
        self.assertEqual(manifest["notes"], "Kernel 7.4 and a faster shell")
        self.assertEqual(manifest["minVersion"], "1.0")
        self.assertEqual(manifest["maxVersion"], "2.9.0")
        names = [p["name"] for p in manifest["packages"]]
        self.assertEqual(names, ["firefox", "rift-shell", "rift-system"])
        by_name = {p["name"]: p for p in manifest["packages"]}
        self.assertEqual(by_name["rift-system"]["version"], "2.0.1")
        self.assertEqual(by_name["rift-system"]["file"], "rift-system_2.0.1_amd64.deb")
        self.assertEqual(by_name["rift-system"]["kind"], "system")
        self.assertEqual(by_name["rift-shell"]["file"], "rift-shell_2.0.1_all.deb")
        self.assertEqual(by_name["rift-shell"]["kind"], "app")
        self.assertEqual(by_name["firefox"]["kind"], "app")
        for p in manifest["packages"]:
            path = out / p["file"]
            self.assertTrue(path.is_file())
            self.assertEqual(p["size"], path.stat().st_size)
            self.assertEqual(p["sha256"], rp.sha256(path))
            self.assertEqual((out / p["file"]).read_bytes(), (self.debs / p["file"]).read_bytes())
        sums = (out / po.CHECKSUMS).read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(sums), 4)
        self.assertEqual(sums[0], f"{rp.sha256(out / po.MANIFEST)}  {po.MANIFEST}")
        self.assertEqual(sorted(line.split("  ", 1)[1] for line in sums[1:]),
                         sorted(p["file"] for p in manifest["packages"]))
        self.assertTrue(rp.verify(self.keyring, out / po.SIGNATURE, out / po.CHECKSUMS))
        self.assertEqual(po.verify_bundle(out, self.keyring), manifest)
        got_manifest, assets = po.bundle_assets(out)
        self.assertEqual(got_manifest, manifest)
        self.assertEqual(assets[:3], [out / po.MANIFEST, out / po.CHECKSUMS, out / po.SIGNATURE])
        self.assertEqual(assets[3:], [out / p["file"] for p in manifest["packages"]])

    def test_prepare_skips_live_only_installer_packages(self):
        # The installer removes these from the installed system (see
        # iso/build.sh manifest-remove); an OTA bundle must not ask an
        # installed PC to install them or their installer dependencies.
        self.deb("rift-system", "2.0.1")
        for name in ("casper", "calamares", "calamares-data",
                     "calamares-settings-rift"):
            self.deb(name, "1.0.7+rift1")
        self.deb("libcalamaresui", "3.3.14-0ubuntu1")
        manifest = self.build("2.1.0-beta.3", "beta")
        self.assertEqual([p["name"] for p in manifest["packages"]], ["rift-system"])
        self.assertEqual(sorted(x.name for x in self.out.glob("*.deb")),
                         ["rift-system_2.0.1_amd64.deb"])
        self.assertEqual(po.verify_bundle(self.out, self.keyring), manifest)
        # a folder holding only live-only packages has nothing to ship
        for path in self.debs.iterdir():
            path.unlink()
        shutil.rmtree(self.out)
        self.deb("calamares-settings-rift", "1.0.7+rift1")
        with self.assertRaisesRegex(rp.PublishError, "no .deb packages to ship"):
            self.build("2.1.0-beta.3", "beta")
        self.assertFalse(self.out.exists())
        # the dry run refuses a folder with nothing left to ship too
        buf, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(err):
            self.assertEqual(po.main(["prepare", "--version", "2.1.0-beta.3",
                                      "--channel", "beta", "--deb-dir", str(self.debs),
                                      "--out", str(self.out), "--dry-run"]), 1)
        self.assertIn("no .deb packages to ship", err.getvalue())
        self.assertFalse(self.out.exists())

    def test_prepare_uses_github_safe_asset_names(self):
        # GitHub rewrites "~" and ":" in uploaded asset names to "."; the
        # bundle files, manifest and SHA256SUMS must already use those names
        # while the Debian versions inside the packages stay unchanged.
        self.deb("rift-wine", "11.22-1~rift4")
        self.deb("librift-archive0", "0.5~beta1+rift1")
        self.deb("rift-epoch", "1:2.0-1")
        manifest = self.build("2.1.0-beta.1", "beta")
        by_name = {p["name"]: p for p in manifest["packages"]}
        self.assertEqual(by_name["rift-wine"]["version"], "11.22-1~rift4")
        self.assertEqual(by_name["rift-wine"]["file"], "rift-wine_11.22-1.rift4_amd64.deb")
        self.assertEqual(by_name["librift-archive0"]["version"], "0.5~beta1+rift1")
        self.assertEqual(by_name["librift-archive0"]["file"],
                         "librift-archive0_0.5.beta1+rift1_amd64.deb")
        self.assertEqual(by_name["rift-epoch"]["version"], "1:2.0-1")
        self.assertEqual(by_name["rift-epoch"]["file"], "rift-epoch_1.2.0-1_amd64.deb")
        for p in manifest["packages"]:
            self.assertEqual(po.github_asset_name(p["file"]), p["file"])
            self.assertTrue((self.out / p["file"]).is_file(), p["file"])
            self.assertEqual(rp.sha256(self.out / p["file"]), p["sha256"])
        self.assertEqual(sorted(x.name for x in self.out.glob("*.deb")),
                         sorted(p["file"] for p in manifest["packages"]))
        sums = sorted(line.split("  ", 1)[1]
                      for line in (self.out / po.CHECKSUMS).read_text(encoding="utf-8").splitlines())
        self.assertEqual(sums, sorted([po.MANIFEST] + [p["file"] for p in manifest["packages"]]))
        self.assertEqual(po.verify_bundle(self.out, self.keyring), manifest)
        _, _, upload = po.upload_commands("2.1.0-beta.1", "beta", self.out, keyring=self.keyring)
        self.assertFalse(any("~" in a or ":" in a for a in upload), upload)
        self.assertIn(str(self.out / "rift-wine_11.22-1.rift4_amd64.deb"), upload)
        self.assertEqual(po.github_asset_name("pkg_1..2_amd64.deb"), "pkg_1.2_amd64.deb")

    def test_prepare_rejects_asset_name_collisions(self):
        self.deb("rift-a", "1~1")
        b = self.deb("rift-b", "2.0")
        # Different package metadata, but both file names become
        # rift-a_1.1_amd64.deb once GitHub-safe characters are applied.
        shutil.copy(b, self.debs / "rift-a_1.1_amd64.deb")
        b.unlink()
        with self.assertRaisesRegex(rp.PublishError, "collide"):
            self.build()
        self.assertFalse(self.out.exists())

    def test_unsplit_versions_are_stable_and_prereleases_are_beta(self):
        self.deb("rift-system", "2.0.1")
        self.assertEqual(po.channel_of("v2.0.1", "stable"), ("2.0.1", "stable", "v2.0.1"))
        self.assertEqual(po.channel_of("2.1.0-beta.1", "beta"), ("2.1.0-beta.1", "beta", "v2.1.0-beta.1"))
        for version, channel in (("2.1.0", "beta"), ("2.1.0-beta.1", "stable"),
                                 ("2.1", "stable"), ("2.1.0-beta..1", "beta"),
                                 ("2.1.0", "nightly")):
            with self.subTest(version=version, channel=channel), self.assertRaises(rp.PublishError):
                self.build(version, channel)
        self.assertFalse(self.out.exists())
        # a beta bundle records its channel and the prerelease version
        manifest = self.build("2.1.0-beta.1", "beta", kind_map={})
        self.assertEqual(manifest["channel"], "beta")
        self.assertEqual(manifest["version"], "2.1.0-beta.1")

    def test_published_at_comes_from_epoch_or_the_clock(self):
        self.deb("rift-system", "2.0.1")
        with mock.patch.dict(os.environ, {"SOURCE_DATE_EPOCH": "1700000000"}):
            manifest = self.build(published_at=None)
        self.assertEqual(manifest["publishedAt"], 1700000000)
        self.assertEqual(self.build(published_at="12")["publishedAt"], 12)
        for bad in ("soon", True, 1.5):
            with self.subTest(bad=bad), self.assertRaises(rp.PublishError):
                self.build(published_at=bad)
        with mock.patch.dict(os.environ, {"SOURCE_DATE_EPOCH": "soon"}):
            with self.assertRaises(rp.PublishError):
                self.build(published_at=None)

    def test_prepare_refuses_bad_inputs(self):
        with self.assertRaisesRegex(rp.PublishError, "no .deb"):
            self.build()
        self.deb("rift-system", "2.0.1", arch="all")
        self.deb("firefox", "141.0")
        for kwargs, pattern in (
                ({"max_version": "1.0", "min_version": "2.0"}, "maxVersion is older"),
                ({"min_version": "1.0.0.0"}, "minVersion"),
                ({"max_version": "next"}, "maxVersion"),
                ({"published_at": "soon"}, "publishedAt"),
                ({"notes": 5}, "notes"),
                ({"arch": "arm64"}, "architecture"),
        ):
            with self.subTest(kwargs=kwargs), self.assertRaisesRegex(rp.PublishError, pattern):
                self.build(**kwargs)
        self.assertFalse(self.out.exists())

    def test_prepare_rejects_unsafe_or_duplicate_packages(self):
        a = self.deb("rift-system", "2.0.1")
        self.deb("rift-system", "2.0.2")
        with self.assertRaisesRegex(rp.PublishError, "duplicate package"):
            self.build()
        # a file name the release asset rules do not allow
        saved = self.work / "saved.deb"
        shutil.copy(a, saved)
        for f in self.debs.iterdir():
            f.unlink()
        shutil.copy(saved, self.debs / "bad name.deb")
        with self.assertRaisesRegex(rp.PublishError, "not safe"):
            self.build()
        # --kind is validated before anything is written
        self.assertEqual(po.parse_kinds(["rift-system=kernel"]), {"rift-system": "kernel"})
        for bad in (["rift-system"], ["Bad=name"], ["rift-system=other"], ["=system"]):
            with self.subTest(bad=bad), self.assertRaises(rp.PublishError):
                po.parse_kinds(bad)

    # --- verify_bundle -----------------------------------------------------

    def test_verify_refuses_missing_or_tampered_files(self):
        self.deb("rift-system", "2.0.1")
        def fresh():
            self.build()
            return self.out

        out = fresh()
        with self.assertRaisesRegex(rp.PublishError, "no archive keyring"):
            po.verify_bundle(out, self.work / "missing.gpg")
        with self.assertRaisesRegex(rp.PublishError, "not signed"):
            po.build_bundle("2.0.1", "stable", self.debs, out, signed=False, keyring=self.keyring)
            po.verify_bundle(out, self.keyring)
        with self.assertRaisesRegex(rp.PublishError, "not signed"):
            (out / po.SIGNATURE).write_bytes(b"")
            po.verify_bundle(out, self.keyring)

        out = fresh()
        with open(out / "rift-system_2.0.1_amd64.deb", "ab") as f:
            f.write(b"x")
        with self.assertRaisesRegex(rp.PublishError, "checksum and size"):
            po.verify_bundle(out, self.keyring)

        out = fresh()
        with open(out / po.MANIFEST, "a", encoding="utf-8") as f:
            f.write(" ")
        with self.assertRaisesRegex(rp.PublishError, "does not match"):
            po.verify_bundle(out, self.keyring)

        out = fresh()
        (out / "rift-system_2.0.1_amd64.deb").unlink()
        with self.assertRaisesRegex(rp.PublishError, "missing rift-system_2.0.1_amd64.deb"):
            po.verify_bundle(out, self.keyring)

        out = fresh()
        (out / po.CHECKSUMS).write_text((out / po.CHECKSUMS).read_text() + "0" * 64 + "  extra\n")
        with self.assertRaisesRegex(rp.PublishError, "does not verify"):
            po.verify_bundle(out, self.keyring)

    def test_verify_rejects_an_unsafe_manifest_file_name(self):
        self.deb("rift-system", "2.0.1")
        manifest = self.build()
        out = self.out
        raw = out / "rift-system_2.0.1_amd64.deb"
        unsafe = out / "rift-system_2.0.1~1_amd64.deb"
        raw.rename(unsafe)
        manifest["packages"][0]["file"] = unsafe.name
        (out / po.MANIFEST).write_text(json.dumps(manifest), encoding="utf-8")
        self.signed_sums(out,
                         f"{rp.sha256(out / po.MANIFEST)}  {po.MANIFEST}\n"
                         f"{manifest['packages'][0]['sha256']}  {unsafe.name}\n")
        with self.assertRaisesRegex(rp.PublishError, "not a safe GitHub release asset"):
            po.verify_bundle(out, self.keyring)

    def test_verify_checks_the_manifest_and_its_checksum_lines(self):
        self.deb("rift-system", "2.0.1")
        manifest = self.build()
        out = self.out
        good_sums = (out / po.CHECKSUMS).read_text(encoding="utf-8")
        manifest_digest = rp.sha256(out / po.MANIFEST)
        deb_digest = manifest["packages"][0]["sha256"]
        deb_name = manifest["packages"][0]["file"]

        # SHA256SUMS without the manifest, with an unsafe name, a duplicate
        # and a mismatch to the manifest are all refused
        cases = [
            (f"{deb_digest}  {deb_name}\n", "does not cover rift-ota.json"),
            (f"{manifest_digest}  {po.MANIFEST}\n{deb_digest}  ../{deb_name}\n", "unsafe file name"),
            (f"{manifest_digest}  {po.MANIFEST}\n{deb_digest}  {deb_name}\n{'1' * 64}  {deb_name}\n", "duplicate"),
            (f"{manifest_digest}  {po.MANIFEST}\n{'0' * 64}  {deb_name}\n", "does not match the manifest checksum"),
            ("not a checksum line\n" + good_sums, "malformed"),
        ]
        for sums, pattern in cases:
            with self.subTest(pattern=pattern):
                self.signed_sums(out, sums)
                with self.assertRaisesRegex(rp.PublishError, pattern):
                    po.verify_bundle(out, self.keyring)
        # the restored signed file passes again
        self.signed_sums(out, good_sums)
        self.assertEqual(po.verify_bundle(out, self.keyring)["packages"][0]["file"], deb_name)

    # --- upload ------------------------------------------------------------

    def test_upload_commands_create_a_new_release(self):
        self.deb("rift-system", "2.0.1")
        self.build()
        notes = self.work / "notes.md"
        notes.write_text("## Fixed\n\n- Things\n", encoding="utf-8")
        tag, create, upload = po.upload_commands(
            "2.0.1", "stable", self.out, repo="RiftOs-linux/releases", notes_file=str(notes),
            keyring=self.keyring)
        self.assertEqual(tag, "v2.0.1")
        self.assertEqual(create, ["gh", "release", "create", "v2.0.1", "--repo", "RiftOs-linux/releases",
                                  "--title", "Rift OS 2.0.1", "--notes-file", str(notes)])
        self.assertNotIn("--prerelease", create)
        _, assets = po.bundle_assets(self.out)
        self.assertEqual(upload, ["gh", "release", "upload", "v2.0.1", "--repo", "RiftOs-linux/releases"]
                         + [str(p) for p in assets])
        self.assertNotIn("--clobber", upload)

        # a beta release is marked prerelease and defaults to a short note
        out = self.work / "beta"
        po.build_bundle("2.1.0-beta.1", "beta", self.debs, out, keyring=self.keyring, conf=self.conf)
        tag, create, upload = po.upload_commands("2.1.0-beta.1", "beta", out, keyring=self.keyring)
        self.assertEqual(tag, "v2.1.0-beta.1")
        self.assertIn("--prerelease", create)
        self.assertEqual(create[create.index("--title") + 1], "Rift OS 2.1.0-beta.1")
        self.assertEqual(create[create.index("--notes") + 1], "Rift OS 2.1.0-beta.1")
        self.assertEqual(create[create.index("--repo") + 1], "RiftOs-linux/releases")

        with self.assertRaisesRegex(rp.PublishError, "is for 2.0.1"):
            po.upload_commands("2.0.2", "stable", self.out, keyring=self.keyring)
        with self.assertRaisesRegex(rp.PublishError, "no release notes"):
            po.upload_commands("2.0.1", "stable", self.out, notes_file=str(self.work / "no.md"),
                               keyring=self.keyring)

    def test_run_upload_dry_run_and_failures(self):
        self.deb("rift-system", "2.0.1")
        self.build()

        # dry run on an existing release refuses it before printing anything
        runner = FakeRunner(exists=True)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), \
                self.assertRaisesRegex(rp.PublishError, "already exists"):
            po.run_upload("2.0.1", "stable", self.out, "RiftOs-linux/releases",
                          dry_run=True, runner=runner, keyring=self.keyring)
        self.assertEqual(runner.verbs(), [["release", "view"]])
        self.assertEqual(buf.getvalue(), "")

        # dry run on a new release: create and upload are shown, neither runs
        runner = FakeRunner(exists=False)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            po.run_upload("2.0.1", "stable", self.out, dry_run=True, runner=runner, keyring=self.keyring)
        self.assertEqual(runner.verbs(), [["release", "view"]])
        self.assertIn("gh release create v2.0.1 --repo RiftOs-linux/releases --title Rift OS 2.0.1", buf.getvalue())
        self.assertIn("gh release upload v2.0.1", buf.getvalue())
        self.assertNotIn("--clobber", buf.getvalue())

        # a new release is created, then the files attached without clobber
        _, assets = po.bundle_assets(self.out)
        stored = {p.name: p.stat().st_size for p in assets}
        runner = FakeRunner(exists=False, assets=stored)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.assertEqual(po.run_upload("2.0.1", "stable", self.out, runner=runner,
                                           keyring=self.keyring), 0)
        self.assertEqual(runner.verbs(), [["release", "view"], ["release", "create"],
                                          ["release", "upload"], ["release", "view"]])
        self.assertEqual(runner.calls[2][3], "v2.0.1")
        self.assertNotIn("--clobber", runner.calls[2])
        self.assertEqual(runner.calls[2][6:], [str(p) for p in assets])
        self.assertEqual(runner.calls[3], ["gh", "release", "view", "v2.0.1",
                                           "--repo", "RiftOs-linux/releases",
                                           "--json", "assets"])
        self.assertIn("uploaded 4 files", buf.getvalue())

        # a changed remote size is reported as well
        wrong_size = dict(stored)
        wrong_size["rift-system_2.0.1_amd64.deb"] += 1
        runner = FakeRunner(exists=False, assets=wrong_size)
        with contextlib.redirect_stdout(io.StringIO()), \
                self.assertRaisesRegex(rp.PublishError, "has size"):
            po.run_upload("2.0.1", "stable", self.out, runner=runner, keyring=self.keyring)

        # GitHub rewriting an asset name after upload is reported, not ignored
        old = "rift-system_2.0.1_amd64.deb"
        renamed = dict(stored)
        renamed["rift-system_2.0.1~x_amd64.deb"] = renamed.pop(old)
        runner = FakeRunner(exists=False, assets=renamed)
        with contextlib.redirect_stdout(io.StringIO()), \
                self.assertRaisesRegex(rp.PublishError, "has no asset named rift-system_2.0.1_amd64.deb"):
            po.run_upload("2.0.1", "stable", self.out, runner=runner, keyring=self.keyring)
        self.assertEqual(runner.verbs(), [["release", "view"], ["release", "create"],
                                          ["release", "upload"], ["release", "view"]])

        # an existing release is refused: never overwritten or deleted
        runner = FakeRunner(exists=True)
        with contextlib.redirect_stdout(io.StringIO()), \
                self.assertRaisesRegex(rp.PublishError, "already exists"):
            po.run_upload("2.0.1", "stable", self.out, runner=runner, keyring=self.keyring)
        self.assertEqual(runner.verbs(), [["release", "view"]])

        # a failed gh command stops: create fails, upload never runs
        runner = FakeRunner(exists=False, fail_on=lambda cmd: cmd[1:3] == ["release", "create"])
        with contextlib.redirect_stdout(io.StringIO()), \
                self.assertRaisesRegex(rp.PublishError, "release create failed"):
            po.run_upload("2.0.1", "stable", self.out, runner=runner, keyring=self.keyring)
        self.assertEqual(runner.verbs(), [["release", "view"], ["release", "create"]])

        # upload fails after create: reported, no retry or overwrite
        runner = FakeRunner(exists=False, fail_on=lambda cmd: cmd[1:3] == ["release", "upload"])
        with contextlib.redirect_stdout(io.StringIO()), \
                self.assertRaisesRegex(rp.PublishError, "release upload failed"):
            po.run_upload("2.0.1", "stable", self.out, runner=runner, keyring=self.keyring)
        self.assertEqual(runner.verbs(), [["release", "view"], ["release", "create"], ["release", "upload"]])

    def test_cli_prepare_and_upload(self):
        deb = self.deb("rift-system", "2.0.1")
        empty = self.work / "empty"
        empty.mkdir()
        err = io.StringIO()
        with mock.patch.object(rp, "settings", return_value=self.conf), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            self.assertEqual(po.main(["prepare", "--version", "2.0.1", "--deb-dir", str(self.debs),
                                      "--out", str(self.out), "--notes", "Hello",
                                      "--keyring", str(self.keyring)]), 0)
        self.assertEqual(json.loads((self.out / po.MANIFEST).read_text())["notes"], "Hello")
        self.assertEqual(po.verify_bundle(self.out, self.keyring)["version"], "2.0.1")

        # a dry run writes nothing and names the packages
        out = self.work / "dry"
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.assertEqual(po.main(["prepare", "--version", "2.0.1", "--deb-dir", str(self.debs),
                                      "--out", str(out), "--notes", "Hi", "--dry-run"]), 0)
        self.assertFalse(out.exists())
        self.assertIn(deb.name, buf.getvalue())

        # a refused prepare says why and exits 1
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(po.main(["prepare", "--version", "2.0.1", "--deb-dir", str(empty),
                                      "--out", str(out)]), 1)
        self.assertIn("publish-ota: no .deb packages", err.getvalue())

        # upload forwards every option, including the keyring
        with mock.patch.object(po, "run_upload", return_value=0) as run:
            self.assertEqual(po.main(["upload", "--version", "2.0.1", "--channel", "stable",
                                      "--out", str(self.out), "--repo", "RiftOs-linux/releases",
                                      "--notes-file", "notes.md", "--keyring", str(self.keyring),
                                      "--dry-run"]), 0)
        run.assert_called_once_with("2.0.1", "stable", str(self.out), "RiftOs-linux/releases",
                                    "notes.md", True, keyring=str(self.keyring))


if __name__ == "__main__":
    unittest.main()
