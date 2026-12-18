# SPDX-License-Identifier: GPL-3.0-or-later
"""The move to packages happens once, after an update from a version
without it, never on a new install: postinst, service and sign-in note."""
import configparser
import os
import pathlib
import re
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent


def postinst_block(state):
    text = (ROOT / "debian/rift-store.postinst").read_text()
    block = text[text.index("    state=/var/lib/rift-store"):text.index("\nfi\n#DEBHELPER#")]
    return block.replace("state=/var/lib/rift-store", f"state={state}")


class TestPackaging(unittest.TestCase):
    def run_postinst(self, state, previous):
        script = 'set -e\nif [ "$1" = configure ]; then\n' + postinst_block(state) + "\nfi\n"
        subprocess.run(["sh", "-c", script, "postinst", "configure", previous], check=True)

    def test_an_update_from_before_leaves_the_move_pending(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.run_postinst(tmp, "0.5.9")  # an update from an older release
            self.assertTrue(os.path.exists(os.path.join(tmp, "flatpak-to-apt.pending")))
            self.assertFalse(os.path.exists(os.path.join(tmp, "flatpak-to-apt.json")))
            # once done, a later update does not start it again
            os.unlink(os.path.join(tmp, "flatpak-to-apt.pending"))
            pathlib.Path(tmp, "flatpak-to-apt.json").write_text('{"done": true}')
            self.run_postinst(tmp, "1.0")
            self.assertFalse(os.path.exists(os.path.join(tmp, "flatpak-to-apt.pending")))

    def test_a_new_install_never_moves_anything(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.run_postinst(tmp, "")
            self.assertFalse(os.path.exists(os.path.join(tmp, "flatpak-to-apt.pending")))
            self.assertIn('"done": true', pathlib.Path(tmp, "flatpak-to-apt.json").read_text())

    def test_the_service_runs_only_while_pending(self):
        unit = configparser.ConfigParser(strict=False, interpolation=None)
        unit.optionxform = str
        unit.read(ROOT / "data/rift-store-migrate.service")
        conditions = (ROOT / "data/rift-store-migrate.service").read_text()
        self.assertIn("ConditionPathExists=/var/lib/rift-store/flatpak-to-apt.pending", conditions)
        self.assertIn("ConditionPathExists=!/system-update", conditions)
        self.assertEqual(unit["Service"]["ExecStart"], "/usr/libexec/rift-store-migrate run")
        self.assertEqual(unit["Install"]["WantedBy"], "multi-user.target")

    def test_the_note_is_said_at_sign_in(self):
        entry = configparser.ConfigParser(strict=False, interpolation=None)
        entry.optionxform = str
        entry.read(ROOT / "data/autostart/rift-store-migration-note.desktop")
        self.assertEqual(entry["Desktop Entry"]["Exec"], "/usr/libexec/rift-store-migrate note")
        self.assertTrue(entry["Desktop Entry"]["Name[fr]"])
        self.assertIn("etc/xdg/autostart/rift-store-", (ROOT / "debian/rift-store.install").read_text())


if __name__ == "__main__":
    unittest.main()
