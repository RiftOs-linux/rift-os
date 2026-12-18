# SPDX-License-Identifier: GPL-3.0-or-later
"""The on-screen keyboard works without a touch screen.

Sign-in screen: SDDM does not pass its InputMethod= to a Wayland greeter,
so the keys of the sign-in keyboard reach no field unless QT_IM_MODULE is
in the greeter's own environment.

Desktop: KWin only lets the keyboard come up after touch or pen input,
unless KWIN_IM_SHOW_ALWAYS is set. It only matters once Settings has
turned the keyboard on (kwinrc [Wayland] InputMethod).

Taskbar: the Rift keyboard button, the one way to open it with a mouse.
"""
import configparser
import json
import unittest
from pathlib import Path

TOP = Path(__file__).resolve().parents[2]
INSTALL = (TOP / "debian/rift-theme.install").read_text()
SHELL_INSTALL = (TOP / "debian/rift-shell.install").read_text()
KWIN_DROPIN = TOP / "config/systemd/user/plasma-kwin_wayland.service.d/rift-on-screen-keyboard.conf"
BUTTON = TOP / "shell/plasmoids/org.rift.touchkeyboard"


def read(path):
    cfg = configparser.ConfigParser(strict=False, interpolation=None)
    cfg.optionxform = str
    cfg.read(path)
    return cfg


class SignIn(unittest.TestCase):
    def test_greeter_types_with_the_on_screen_keys(self):
        env = read(TOP / "config/sddm-rift.conf")["General"]["GreeterEnvironment"].split(",")
        self.assertIn("QT_IM_MODULE=qtvirtualkeyboard", env)


class Desktop(unittest.TestCase):
    def test_kwin_shows_it_without_touch(self):
        cfg = read(KWIN_DROPIN)
        self.assertEqual(cfg["Service"]["Environment"], "KWIN_IM_SHOW_ALWAYS=1")

    def test_dropin_is_installed(self):
        self.assertIn("config/systemd/user/plasma-kwin_wayland.service.d usr/lib/systemd/user", INSTALL)


class TaskbarButton(unittest.TestCase):
    def test_is_a_tray_item(self):
        meta = json.loads((BUTTON / "metadata.json").read_text())
        self.assertEqual(meta["KPlugin"]["Id"], "org.rift.touchkeyboard")
        self.assertEqual(meta["X-Plasma-NotificationArea"], "true")
        self.assertTrue((BUTTON / "contents/ui/main.qml").is_file())

    def test_opens_and_closes_through_kwin(self):
        qml = (BUTTON / "contents/ui/main.qml").read_text()
        self.assertIn("forceActivate()", qml)
        self.assertIn("active = false", qml)

    def test_is_installed(self):
        self.assertIn("usr/share/plasma/plasmoids/org.rift.*", SHELL_INSTALL)


if __name__ == "__main__":
    unittest.main()
