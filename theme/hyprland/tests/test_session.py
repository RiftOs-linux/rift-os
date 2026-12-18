"""The Rift Hyprland session: its settings parse in the Hyprland of the
build, every Windows key is bound, and the session script writes what
Hyprland and the lock screen read."""

import os
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

import pytest

TOP = Path(__file__).resolve().parent.parent
CONF = TOP / "config" / "hyprland.conf"
SESSION = TOP / "session" / "rift-hyprland-session"
START = TOP / "session" / "rift-hyprland-start"
DESKTOP = TOP / "session" / "rift-hyprland.desktop"
CONFIG_TOOL = TOP / "tools" / "rift-hyprland-config"


def verify(path):
    hyprland = shutil.which("Hyprland")
    if not hyprland:
        pytest.skip("Hyprland is not installed")
    args = [hyprland, "--verify-config", "-c", str(path)]
    if os.geteuid() == 0:
        args.insert(1, "--i-am-really-stupid")
    with tempfile.TemporaryDirectory() as runtime:
        os.chmod(runtime, 0o700)
        env = dict(os.environ, XDG_RUNTIME_DIR=runtime)
        run = subprocess.run(args, capture_output=True, text=True, env=env, timeout=60)
    return run.returncode, run.stdout + run.stderr


def test_config_parses():
    code, out = verify(CONF)
    assert code == 0 and "config ok" in out, out


def test_a_wrong_line_is_caught():
    # the check itself: an unknown dispatcher must fail
    with tempfile.NamedTemporaryFile("w", suffix=".conf", delete=False) as f:
        f.write(CONF.read_text() + "\nbind = SUPER, F12, notadispatcher,\n")
    try:
        code, out = verify(f.name)
    finally:
        os.unlink(f.name)
    assert code != 0, out


def test_shell_dispatchers_exist():
    # what rift-hypr-shell sends over the socket, checked as binds
    lines = ["fullscreenstate, 1 -1", "alterzorder, top", "movewindowpixel, exact 1 2",
             "resizewindowpixel, exact 1 2", "setfloating,", "focuswindow, address:0x1",
             "movetoworkspacesilent, special:rift-minimized", "closewindow, address:0x1",
             "workspace, 1"]
    with tempfile.NamedTemporaryFile("w", suffix=".conf", delete=False) as f:
        for i, line in enumerate(lines):
            f.write(f"bind = SUPER CTRL ALT, F{i + 1}, {line}\n")
    try:
        code, out = verify(f.name)
    finally:
        os.unlink(f.name)
    assert code == 0 and "config ok" in out, out


def binds():
    out = {}
    for line in CONF.read_text().splitlines():
        m = re.match(r"\s*bind[a-z]*\s*=\s*([^,]*),\s*([^,]*),\s*(.*)$", line)
        if m:
            out.setdefault((m.group(1).strip(), m.group(2).strip()), []).append(m.group(3).strip())
    return out


@pytest.mark.parametrize("mods,key,wanted", [
    ("SUPER", "SUPER_L", "--toggle start"),
    ("SUPER", "E", "--launch org.kde.dolphin.desktop"),
    ("SUPER", "D", "--desktop"),
    ("SUPER", "L", "lock-session"),
    ("ALT", "Tab", "cyclenext"),
    ("SUPER", "left", "--snap left"),
    ("SUPER", "right", "--snap right"),
    ("SUPER", "up", "--snap up"),
    ("SUPER", "down", "--snap down"),
    ("SUPER SHIFT", "S", "rift-hypr-screenshot region"),
    ("SUPER", "A", "--toggle quick"),
    ("SUPER", "S", "--toggle search"),
    ("SUPER", "I", "org.rift.settings.desktop"),
    ("ALT", "F4", "killactive"),
    ("SUPER", "1", "--task 1"),
])
def test_windows_keys(mods, key, wanted):
    got = binds().get((mods, key), [])
    assert any(wanted in b for b in got), (mods, key, got)


def window_rules():
    return re.findall(r"windowrule \{[^}]*\}", CONF.read_text(), re.S)


def test_windows_tile_and_fill_the_screen():
    """Owner's Dell, 2026-11-21: Settings floated in the middle of the
    screen, not filling it, while Settings calls Hyprland the desktop where
    "windows line up side by side on their own". No rule floats every
    window any more, and tiled windows leave a small gap."""
    for rule in window_rules():
        if "float = yes" in rule:
            m = re.search(r"match:class\s*=\s*(.*)", rule)
            assert not m or m.group(1).strip() not in (".*", "^.*$", "^(.*)$"), rule
            assert "match:class" in rule or "match:title" in rule, rule
    general = re.search(r"general \{[^}]*\}", CONF.read_text(), re.S).group(0)
    assert re.search(r"layout\s*=\s*dwindle", general)
    gaps_in = int(re.search(r"gaps_in\s*=\s*(\d+)", general).group(1))
    gaps_out = int(re.search(r"gaps_out\s*=\s*(\d+)", general).group(1))
    assert 0 < gaps_in <= gaps_out <= 16


def test_windows_are_not_blurred():
    """Owner's Dell, 2026-11-21: Files and the Rift apps lagged on Hyprland.
    Hyprland blurs what is behind every window that has see-through
    pixels (the round corners of every Rift window), on every frame the
    window draws: measured in VM 130, a blinking text cursor in Settings
    cost a third more of the compositor's time with it. Plasma blurs only
    what asks for it; here only the shell's acrylic surfaces are blurred."""
    rules = window_rules()
    every = [r for r in rules if re.search(r"match:class\s*=\s*\.\*\s*$", r, re.M)]
    assert any(re.search(r"no_blur\s*=\s*on", r) for r in every), rules
    layer = re.search(r"layerrule \{[^}]*rift-acrylic[^}]*\}", CONF.read_text(), re.S).group(0)
    assert re.search(r"blur\s*=\s*on", layer)
    blur = re.search(r"blur \{[^}]*\}", CONF.read_text(), re.S).group(0)
    assert re.search(r"enabled\s*=\s*true", blur)


def test_dialogs_and_pickers_float_in_the_middle():
    rules = window_rules()
    centred = [r for r in rules if "match:float = true" in r]
    assert centred and "center = yes" in centred[0]
    pickers = [r for r in rules if "rift-pickers-float" in r][0]
    assert "Save As" in pickers and "float = yes" in pickers


def test_desktop_file():
    text = DESKTOP.read_text()
    assert "Exec=/usr/bin/rift-hyprland-session" in text
    assert "Name[fr]=" in text and "Comment[fr]=" in text
    assert "Hyprland" in re.search(r"DesktopNames=(.*)", text).group(1)


def run_session(home, lang="en_US.UTF-8", keyboard=None):
    env = dict(os.environ, HOME=str(home), XDG_CONFIG_HOME=str(home / ".config"),
               RIFT_HYPRLAND_DATA=str(TOP / "config"), RIFT_HYPRLAND_KEYBOARD=str(START),
               RIFT_HYPRLAND_CONFIG_TOOL=str(CONFIG_TOOL),
               RIFT_HYPRLAND_DRY_RUN="1", LANG=lang, LANGUAGE="", LC_ALL="", LC_MESSAGES="")
    if keyboard:
        env["RIFT_KEYBOARD_FILE"] = str(keyboard)
    subprocess.run(["sh", str(SESSION)], check=True, env=env, timeout=30)
    return home / ".config" / "rift-hyprland"


def test_session_writes_its_files(tmp_path):
    kb = tmp_path / "keyboard"
    kb.write_text('XKBMODEL="pc105"\nXKBLAYOUT="ca,us"\nXKBVARIANT="fr,"\nXKBOPTIONS="grp:alt_shift_toggle"\n')
    conf = run_session(tmp_path, keyboard=kb)
    main = (conf / "hyprland.conf").read_text()
    lines = [l for l in main.splitlines() if l.startswith("source")]
    assert lines[0].endswith("config/hyprland.conf")
    assert lines[-1].endswith("user.conf")
    keyboard = (conf / "keyboard.conf").read_text()
    assert "kb_layout = ca,us" in keyboard
    assert "kb_variant = fr," in keyboard
    assert "kb_options = grp:alt_shift_toggle" in keyboard
    assert "PIN or password" in (conf / "hyprlock.conf").read_text()


def test_session_keeps_the_users_file(tmp_path):
    conf = run_session(tmp_path)
    (conf / "user.conf").write_text("general { border_size = 3 }\n")
    (conf / "hyprland.conf").write_text("# mine\n")
    run_session(tmp_path)
    assert (conf / "user.conf").read_text() == "general { border_size = 3 }\n"
    assert (conf / "hyprland.conf").read_text() == "# mine\n"


def config_tool(home, *args, path_dir=None):
    """rift-hyprland-config with stand-ins for xdg-open and hyprctl that
    write down how they were called."""
    bin_dir = home / "bin"
    bin_dir.mkdir(exist_ok=True)
    for name in ("xdg-open", "hyprctl"):
        tool = bin_dir / name
        tool.write_text('#!/bin/sh\necho "$(basename "$0") $*" >> "$HOME/calls"\n')
        tool.chmod(0o755)
    env = dict(os.environ, HOME=str(home), XDG_CONFIG_HOME=str(home / ".config"),
               PATH=f"{bin_dir}:/usr/bin:/bin", HYPRLAND_INSTANCE_SIGNATURE="x")
    run = subprocess.run(["sh", str(CONFIG_TOOL), *args], env=env, capture_output=True, text=True, timeout=30)
    calls = (home / "calls").read_text().splitlines() if (home / "calls").exists() else []
    return run, calls


def test_my_settings_file_explains_itself(tmp_path):
    """166: a simple way to change Hyprland. The file of one's own says
    what it is for, that a change applies when it is saved, and how to go
    back to Rift's settings."""
    conf = run_session(tmp_path)
    text = (conf / "user.conf").read_text()
    assert "never changes this file" in text
    assert "as soon as you save" in text
    assert "rift-hyprland-config reset" in text
    # examples only: nothing in it changes Rift's settings until the person writes it
    assert all(l.startswith("#") or not l.strip() for l in text.splitlines())


def test_open_my_settings_makes_and_opens_the_file(tmp_path):
    run, calls = config_tool(tmp_path, "open")
    assert run.returncode == 0, run.stderr
    user = tmp_path / ".config" / "rift-hyprland" / "user.conf"
    assert "never changes this file" in user.read_text()
    assert calls == [f"xdg-open {user}"]
    # an existing file is opened as it is
    user.write_text("general { border_size = 3 }\n")
    run, calls = config_tool(tmp_path, "open")
    assert user.read_text() == "general { border_size = 3 }\n"


def test_back_to_rift_settings_keeps_a_copy_and_reloads(tmp_path):
    user = tmp_path / ".config" / "rift-hyprland" / "user.conf"
    user.parent.mkdir(parents=True)
    user.write_text("general { border_size = 3 }\n")
    run, calls = config_tool(tmp_path, "reset")
    assert run.returncode == 0, run.stderr
    assert "never changes this file" in user.read_text()
    copies = list(user.parent.glob("user.conf.*.bak"))
    assert len(copies) == 1 and copies[0].read_text() == "general { border_size = 3 }\n"
    assert "hyprctl reload" in calls


def test_reload_asks_hyprland(tmp_path):
    run, calls = config_tool(tmp_path, "reload")
    assert run.returncode == 0 and calls == ["hyprctl reload"]


def test_config_tool_is_installed():
    cm = (TOP / "CMakeLists.txt").read_text()
    assert "tools/rift-hyprland-config" in cm
    assert "usr/bin/rift-hyprland-config" in (TOP.parent / "debian" / "rift-hyprland.install").read_text()


def test_session_uses_the_rift_menu():
    assert "export XDG_MENU_PREFIX=rift-" in SESSION.read_text()


def test_lock_screen_in_french(tmp_path):
    conf = run_session(tmp_path, lang="fr_CA.UTF-8")
    text = (conf / "hyprlock.conf").read_text()
    assert "Code PIN ou mot de passe" in text
    assert "PIN or password" not in text


def test_keyboard_without_file_is_us(tmp_path):
    out = subprocess.run(["sh", str(START), "--keyboard", str(tmp_path / "none")],
                         capture_output=True, text=True, check=True).stdout
    assert "kb_layout = us" in out


def test_keyboard_line_cannot_inject(tmp_path):
    kb = tmp_path / "keyboard"
    kb.write_text('XKBLAYOUT="us\nexec-once = rm -rf ~"\nXKBOPTIONS="a;b}"\n')
    out = subprocess.run(["sh", str(START), "--keyboard", str(kb)],
                         capture_output=True, text=True, check=True).stdout
    assert "exec" not in out and ";" not in out and out.count("}") == 1


def test_whole_session_config_parses(tmp_path):
    conf = run_session(tmp_path)
    code, out = verify(conf / "hyprland.conf")
    assert code == 0 and "config ok" in out, out


def env_lines():
    out = {}
    for line in CONF.read_text().splitlines():
        m = re.match(r"\s*env\s*=\s*([A-Z_]+)\s*,\s*(.*)$", line)
        if m:
            out[m.group(1)] = m.group(2).strip()
    return out


def test_qt_apps_draw_rift_title_bars():
    env = env_lines()
    assert env.get("QT_WAYLAND_DECORATION") == "rift"
    # Hyprland answers "server side" and draws nothing: Qt must not ask
    hidden = env.get("QT_WAYLAND_DISABLED_INTERFACES", "").split(",")
    assert "zxdg_decoration_manager_v1" in hidden
    assert "org_kde_kwin_server_decoration_manager" in hidden


def test_maximize_button_is_not_suppressed():
    # suppress_event = maximize would make the title bar's Maximize do nothing
    assert not re.search(r"suppress_event\s*=.*maximize", CONF.read_text())


# --- the stock Hyprland sign-in entries ------------------------------------

DEBIAN = TOP.parent / "debian"


@pytest.fixture
def divert_root(tmp_path):
    """A fake system with dpkg-divert pointed at it."""
    if not shutil.which("dpkg-divert"):
        pytest.skip("dpkg-divert is not installed")
    root = tmp_path / "root"
    admin = tmp_path / "admin"
    sessions = root / "usr/share/wayland-sessions"
    sessions.mkdir(parents=True)
    admin.mkdir()
    (admin / "diversions").write_text("")
    for name in ("hyprland.desktop", "hyprland-uwsm.desktop", "rift-hyprland.desktop", "sway.desktop"):
        (sessions / name).write_text("[Desktop Entry]\nName=" + name + "\n")
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    real = shutil.which("dpkg-divert")
    wrapper = bin_dir / "dpkg-divert"
    wrapper.write_text(f'#!/bin/sh\nexec {real} --instdir "{root}" --admindir "{admin}" "$@"\n')
    wrapper.chmod(0o755)
    env = dict(os.environ, PATH=f"{bin_dir}:{os.environ['PATH']}")
    return root, sessions, env


def maintainer(script, arg, env):
    return subprocess.run(["sh", str(DEBIAN / script), arg], capture_output=True, text=True, env=env)


def test_install_hides_the_stock_sessions(divert_root):
    root, sessions, env = divert_root
    r = maintainer("rift-hyprland.preinst", "install", env)
    assert r.returncode == 0, r.stderr
    left = sorted(p.name for p in sessions.glob("*.desktop"))
    assert left == ["rift-hyprland.desktop", "sway.desktop"]
    assert (sessions / "hyprland.desktop.stock").exists()
    # an upgrade leaves things as they are
    assert maintainer("rift-hyprland.preinst", "upgrade", env).returncode == 0
    assert sorted(p.name for p in sessions.glob("*.desktop")) == left


def test_remove_gives_them_back(divert_root):
    root, sessions, env = divert_root
    assert maintainer("rift-hyprland.preinst", "install", env).returncode == 0
    r = maintainer("rift-hyprland.postrm", "remove", env)
    assert r.returncode == 0, r.stderr
    assert sorted(p.name for p in sessions.glob("*.desktop")) == [
        "hyprland-uwsm.desktop", "hyprland.desktop", "rift-hyprland.desktop", "sway.desktop"]
    assert not list(sessions.glob("*.stock"))
    # a second remove (purge after remove) finds nothing to do
    assert maintainer("rift-hyprland.postrm", "purge", env).returncode == 0


def test_postrm_leaves_other_packages_diversions(divert_root):
    root, sessions, env = divert_root
    subprocess.run(["dpkg-divert", "--package", "someone-else", "--add", "--rename", "--divert",
                    "/usr/share/wayland-sessions/hyprland.desktop.other",
                    "/usr/share/wayland-sessions/hyprland.desktop"], env=env, check=True,
                   capture_output=True)
    r = maintainer("rift-hyprland.postrm", "remove", env)
    assert r.returncode == 0, r.stderr
    assert (sessions / "hyprland.desktop.other").exists()


# --- XDG autostart on Hyprland (2026-11-20, Beta 2 ISO test on VM 130) ---
# rift-hyprland-start asked systemd for xdg-desktop-autostart.target
# directly. That target says RefuseManualStart=yes, so systemd refused
# ("may be requested by dependency only"), the error went to /dev/null and
# no autostart app ever ran on Hyprland: not Settings' desktop-restore (the
# apps of a Plasma -> Hyprland switch did not come back), not the polkit or
# geoclue helpers. A target of our own pulls it in as a dependency, and the
# session takes it down when Hyprland ends.
TARGET = TOP / "session" / "rift-hyprland-session.target"


def test_autostart_comes_through_a_target_of_our_own():
    text = TARGET.read_text()
    assert re.search(r"^Wants=.*\bxdg-desktop-autostart\.target\b", text, re.M)
    assert re.search(r"^BindsTo=.*\bgraphical-session\.target\b", text, re.M)
    assert not re.search(r"^RefuseManualStart=yes", text, re.M)
    code = [l for l in START.read_text().splitlines() if not l.lstrip().startswith("#")]
    assert any("start rift-hyprland-session.target" in l for l in code)
    # systemd refuses this one; asking for it is the defect
    assert not any("start xdg-desktop-autostart.target" in l for l in code)


def test_target_is_installed_as_a_user_unit():
    cmake = (TOP / "CMakeLists.txt").read_text()
    assert re.search(r"session/rift-hyprland-session\.target[^)]*SYSTEMDUSERUNITDIR", cmake)
    install = (TOP.parent / "debian" / "rift-hyprland.install").read_text()
    assert "usr/lib/systemd/user/rift-hyprland-session.target" in install


def test_session_takes_the_target_down_when_hyprland_ends(tmp_path):
    bindir = tmp_path / "bin"
    bindir.mkdir()
    log = tmp_path / "calls"
    for name, rc in (("start-hyprland", 3), ("systemctl", 0)):
        p = bindir / name
        p.write_text("#!/bin/sh\necho \"%s $*\" >> %s\nexit %d\n" % (name, log, rc))
        p.chmod(0o755)
    env = dict(os.environ, HOME=str(tmp_path), XDG_CONFIG_HOME=str(tmp_path / ".config"),
               RIFT_HYPRLAND_DATA=str(TOP / "config"), RIFT_HYPRLAND_KEYBOARD=str(START),
               PATH="%s:%s" % (bindir, os.environ["PATH"]), LANG="en_US.UTF-8")
    run = subprocess.run(["sh", str(SESSION)], env=env, timeout=30)
    calls = log.read_text().splitlines()
    first = [i for i, c in enumerate(calls) if c.startswith("start-hyprland ")]
    assert len(first) == 1
    assert "systemctl --user stop rift-hyprland-session.target" in calls[first[0] + 1:]
    assert run.returncode == 3      # Hyprland's own exit status is kept


def fake_session_tools(tmp_path, other_sessions=""):
    """start-hyprland, systemctl and loginctl that only write down what
    they are asked; loginctl answers with other_sessions (lines of
    "id State=.. Type=.. Desktop=..")."""
    bindir = tmp_path / "bin"
    bindir.mkdir()
    log = tmp_path / "calls"
    for name in ("start-hyprland", "systemctl"):
        p = bindir / name
        p.write_text("#!/bin/sh\necho \"%s $*\" >> %s\nexit 0\n" % (name, log))
        p.chmod(0o755)
    table = tmp_path / "sessions"
    table.write_text(other_sessions)
    loginctl = bindir / "loginctl"
    loginctl.write_text("""#!/bin/sh
case "$1" in
show-user) echo "7 $(cut -d' ' -f1 %s | tr '\\n' ' ')" ;;
show-session) grep "^$2 " %s | cut -d' ' -f2- | tr ' ' '\\n' ;;
esac
""" % (table, table))
    loginctl.chmod(0o755)
    env = dict(os.environ, HOME=str(tmp_path), XDG_CONFIG_HOME=str(tmp_path / ".config"),
               RIFT_HYPRLAND_DATA=str(TOP / "config"), RIFT_HYPRLAND_KEYBOARD=str(START),
               PATH="%s:%s" % (bindir, os.environ["PATH"]), LANG="en_US.UTF-8",
               XDG_SESSION_ID="7")
    return env, log


def test_plasma_left_over_from_a_switch_is_stopped_first(tmp_path):
    """Owner's Dell, 2026-11-21, right after Settings switched it from
    Plasma: two Rift taskbars stacked at the bottom. The account's service
    manager outlives the switch, and plasmashell restarts by itself; on
    Hyprland it drew Plasma's taskbar next to Rift's."""
    env, log = fake_session_tools(tmp_path, "3 State=closing Type=wayland Desktop=KDE\n")
    subprocess.run(["sh", str(SESSION)], env=env, timeout=30, check=True)
    calls = log.read_text().splitlines()
    start = [i for i, c in enumerate(calls) if c.startswith("start-hyprland ")][0]
    before = calls[:start]
    assert any("stop" in c and "plasma-workspace.target" in c for c in before), calls
    assert any("stop plasma-*.service" in c for c in before), calls


def test_a_plasma_session_open_elsewhere_is_left_alone(tmp_path):
    env, log = fake_session_tools(tmp_path, "3 State=active Type=wayland Desktop=KDE\n")
    subprocess.run(["sh", str(SESSION)], env=env, timeout=30, check=True)
    calls = log.read_text().splitlines()
    assert not any("plasma-" in c for c in calls), calls


# --- the views the shell borrows from rift-shell's applets ------------------

SHELL_QML = TOP / "shell" / "qml"
PLASMOIDS = TOP.parent / "shell" / "plasmoids"


def views_installed():
    """The applets whose views rift-hyprland copies to rift/hyprland/views."""
    cmake = (TOP / "CMakeLists.txt").read_text()
    found = re.search(r"set\(RIFT_HYPR_VIEWS ([^)]*)\)", cmake)
    return set(found.group(1).split()) if found else set()


def test_every_view_of_a_compiled_applet_is_installed():
    """A compiled applet (shell/plasmoids/<id>/CMakeLists.txt) keeps its QML
    in its plugin, so Views.url finds nothing under plasma/plasmoids. Until
    2026-11-20 org.rift.clock was one: the Hyprland taskbar had no clock,
    and its centre and toasts never loaded either."""
    asked = set()
    for qml in SHELL_QML.glob("*.qml"):
        asked |= set(re.findall(r'Views\.url\("([^"]+)",\s*"([^"]+)"\)', qml.read_text()))
    assert ("org.rift.clock", "ClockButton.qml") in asked
    copied = views_installed()
    for applet, file in sorted(asked):
        assert (PLASMOIDS / applet / "contents" / "ui" / file).is_file(), (applet, file)
        if (PLASMOIDS / applet / "CMakeLists.txt").exists():
            assert applet in copied, (
                f"{applet} is compiled: {file} is not on disk unless rift-hyprland copies its views")


def test_views_are_installed_where_views_url_looks():
    cmake = (TOP / "CMakeLists.txt").read_text()
    assert re.search(r"DESTINATION \$\{KDE_INSTALL_DATADIR\}/rift/hyprland/views/\$\{_view\}/contents/ui", cmake)
    assert 'QStringLiteral("rift/hyprland/views/")' in (TOP / "shell" / "src" / "views.cpp").read_text()
    install = (TOP.parent / "debian" / "rift-hyprland.install").read_text()
    assert "usr/share/rift/hyprland/*" in install


# --- hyprland-guiutils ----------------------------------------------------

def test_no_banner_for_a_helper_ubuntu_does_not_ship():
    """Hyprland 0.53 shows "hyprland-guiutils not installed" at every start
    when the helper is missing, and Ubuntu has no such package. The check is
    turned off with Hyprland's own option, unless the package is depended on."""
    control = (TOP.parent / "debian" / "control").read_text()
    stanza = control.split("Package: rift-hyprland\n", 1)[1].split("\n\n", 1)[0]
    if "hyprland-guiutils" in stanza:
        return
    misc = re.search(r"^misc \{(.*?)^\}", CONF.read_text(), re.S | re.M).group(1)
    assert re.search(r"^\s*disable_hyprland_guiutils_check\s*=\s*true\s*$", misc, re.M), misc


def test_a_misspelt_option_is_caught():
    """The option name is checked by the Hyprland of the build: an option it
    does not know fails --verify-config, so the line above cannot be a typo
    that does nothing."""
    assert "disable_hyprland_guiutils_check" in CONF.read_text()
    with tempfile.NamedTemporaryFile("w", suffix=".conf", delete=False) as f:
        f.write(CONF.read_text().replace("disable_hyprland_guiutils_check", "disable_hyprland_guiutil_check"))
    try:
        code, out = verify(f.name)
    finally:
        os.unlink(f.name)
    assert code != 0 or "does not exist" in out, out


# --- the language and formats the user picked in Settings -----------------

def run_with_env_dump(tmp_path, localerc=None, lang="en_US.UTF-8"):
    bindir = tmp_path / "bin"
    bindir.mkdir(exist_ok=True)
    dump = tmp_path / "env"
    (bindir / "start-hyprland").write_text("#!/bin/sh\nenv > %s\n" % dump)
    (bindir / "systemctl").write_text("#!/bin/sh\nexit 0\n")
    for p in bindir.iterdir():
        p.chmod(0o755)
    config = tmp_path / ".config"
    config.mkdir(exist_ok=True)
    if localerc is not None:
        (config / "plasma-localerc").write_text(localerc)
    env = {k: v for k, v in os.environ.items() if not k.startswith("LC_")}
    env.update(HOME=str(tmp_path), XDG_CONFIG_HOME=str(config), RIFT_HYPRLAND_DATA=str(TOP / "config"),
               RIFT_HYPRLAND_KEYBOARD=str(START), PATH="%s:%s" % (bindir, os.environ["PATH"]),
               LANG=lang, LANGUAGE="")
    subprocess.run(["sh", str(SESSION)], env=env, timeout=30, check=True)
    return dict(l.split("=", 1) for l in dump.read_text().splitlines() if "=" in l)


def test_formats_picked_in_settings_reach_hyprland(tmp_path):
    """Rift Settings writes the region to plasma-localerc, which the Plasma
    session exports; the Hyprland session reads it the same way, so the
    clock is 12 or 24 hours as the user's region writes it."""
    env = run_with_env_dump(tmp_path, "[Formats]\nLANG=en_US.UTF-8\nLC_TIME=de_DE.UTF-8\n"
                                      "LC_NUMERIC=fr_CA.UTF-8\n\n[Translations]\nLANGUAGE=fr:en_US\n")
    assert env["LC_TIME"] == "de_DE.UTF-8"
    assert env["LC_NUMERIC"] == "fr_CA.UTF-8"
    assert env["LANG"] == "en_US.UTF-8"
    assert env["LANGUAGE"] == "fr:en_US"


def test_without_localerc_the_system_locale_stays(tmp_path):
    env = run_with_env_dump(tmp_path, None, lang="en_GB.UTF-8")
    assert env["LANG"] == "en_GB.UTF-8"
    assert "LC_TIME" not in env


def test_localerc_cannot_inject(tmp_path):
    env = run_with_env_dump(tmp_path, "[Formats]\nLC_TIME=de_DE.UTF-8; touch /tmp/x\n"
                                      "LD_PRELOAD=/tmp/evil.so\n[Other]\nLC_NUMERIC=xx_XX\n")
    assert "LC_TIME" not in env
    assert "LD_PRELOAD" not in env
    assert "LC_NUMERIC" not in env


# --- screen sizes follow Plasma's ---------------------------------------------

def kwin_outputs(tmp_path, outputs):
    f = tmp_path / "kwinoutputconfig.json"
    import json
    f.write_text(json.dumps([{"name": "outputs", "data": outputs},
                             {"name": "setups", "data": []}]))
    return f


def monitors(path):
    return subprocess.run(["sh", str(START), "--monitors", str(path)],
                          capture_output=True, text=True, check=True).stdout


def test_screen_scale_follows_plasma(tmp_path):
    """Hyprland picked its own scale on the owner's 1920x1080 Dell: the
    taskbar and the windows were not the size Plasma shows them."""
    f = kwin_outputs(tmp_path, [
        {"connectorName": "eDP-1", "scale": 1.25, "mode": {"width": 1920, "height": 1080}},
        {"connectorName": "HDMI-A-1", "scale": 1, "mode": {"width": 2560, "height": 1440}},
    ])
    lines = [l for l in monitors(f).splitlines() if l.startswith("monitor")]
    assert lines == ["monitor = eDP-1, preferred, auto, 1.25",
                     "monitor = HDMI-A-1, preferred, auto, 1"]


def test_a_scale_hyprland_cannot_use_is_moved_to_a_clean_one(tmp_path):
    f = kwin_outputs(tmp_path, [{"connectorName": "eDP-1", "scale": 1.15,
                                 "mode": {"width": 1920, "height": 1080}}])
    line = [l for l in monitors(f).splitlines() if l.startswith("monitor")][0]
    s = float(line.rsplit(",", 1)[1])
    assert abs(s - 1.15) <= 0.1
    assert abs(1920 / s - round(1920 / s)) < 0.001 and abs(1080 / s - round(1080 / s)) < 0.001


def test_screen_file_cannot_inject(tmp_path):
    f = kwin_outputs(tmp_path, [
        {"connectorName": "eDP-1\nexec-once = rm -rf ~", "scale": 1, "mode": {"width": 1920, "height": 1080}},
        {"connectorName": "DP-1", "scale": "2\nexec-once = x", "mode": {"width": 1920, "height": 1080}},
        {"connectorName": "DP-2", "scale": 99, "mode": {"width": 1920, "height": 1080}},
    ])
    out = monitors(f)
    assert "exec" not in out and "monitor" not in out
    bad = tmp_path / "bad.json"
    bad.write_text("{not json")
    assert "monitor" not in monitors(bad)
    assert "monitor" not in monitors(tmp_path / "none.json")


def test_rift_main_file_is_brought_up_to_date(tmp_path):
    """Accounts made before monitors.conf existed get it on their next start;
    a main file the user wrote stays untouched (test above)."""
    conf = tmp_path / ".config" / "rift-hyprland"
    conf.mkdir(parents=True)
    (conf / "hyprland.conf").write_text("# Made once by Rift. Put your own settings in user.conf: x\n"
                                        "source = /old/hyprland.conf\n")
    run_session(tmp_path)
    text = (conf / "hyprland.conf").read_text()
    assert "monitors.conf" in text and "/old/" not in text
    assert (conf / "monitors.conf").exists()
    lines = [l for l in text.splitlines() if l.startswith("source")]
    assert lines[-1].endswith("user.conf")


# --- the saved passwords (KDE wallet) ---------------------------------------
#
# Owner's Dell, Beta 2: on Hyprland, KDE's raw "KDE Wallet Service - enter
# the password for kdewallet" window. A password sign-in leaves the
# wallet's key with the wallet service (pam_kwallet), which opens it only
# once the session hands it its environment: Plasma does it with
# plasma-kwallet-pam.service, the autostart file of pam_kwallet_init says
# X-systemd-skip=true, so on Hyprland nobody did.

def run_start(tmp_path, extra_env):
    bindir = tmp_path / "bin"
    bindir.mkdir()
    log = tmp_path / "calls"
    for name in ("systemctl", "rift-hypr-shell", "hypridle"):
        p = bindir / name
        p.write_text("#!/bin/sh\necho \"%s $*\" >> %s\nexit 0\n" % (name, log))
        p.chmod(0o755)
    init = tmp_path / "pam_kwallet_init"
    init.write_text("#!/bin/sh\necho \"pam_kwallet_init $PAM_KWALLET5_LOGIN\" >> %s\n" % log)
    init.chmod(0o755)
    env = dict(os.environ, HOME=str(tmp_path), RIFT_PAM_KWALLET_INIT=str(init),
               PATH="%s:%s" % (bindir, os.environ["PATH"]))
    env.pop("PAM_KWALLET5_LOGIN", None)
    env.update(extra_env)
    subprocess.run(["sh", str(START)], env=env, timeout=30, check=True)
    return log.read_text().splitlines() if log.exists() else []


def test_a_password_sign_in_opens_the_wallet(tmp_path):
    calls = run_start(tmp_path, {"PAM_KWALLET5_LOGIN": "/run/user/7/kwallet5.socket"})
    assert "pam_kwallet_init /run/user/7/kwallet5.socket" in calls, calls
    target = [i for i, c in enumerate(calls) if "start rift-hyprland-session.target" in c]
    assert target, calls
    # before the session's apps, so they find the wallet open
    assert calls.index("pam_kwallet_init /run/user/7/kwallet5.socket") < target[0]


def test_no_wallet_step_without_a_password_sign_in(tmp_path):
    calls = run_start(tmp_path, {})
    assert not any(c.startswith("pam_kwallet_init") for c in calls), calls


def test_hyprland_display_is_not_left_to_the_next_desktop(tmp_path):
    """After Settings switches back to Plasma, the account's service manager
    is the same one: the apps D-Bus and systemd start for Plasma must not
    get Hyprland's display and socket, gone with it."""
    env, log = fake_session_tools(tmp_path)
    subprocess.run(["sh", str(SESSION)], env=env, timeout=30, check=True)
    calls = log.read_text().splitlines()
    start = [i for i, c in enumerate(calls) if c.startswith("start-hyprland ")][0]
    after = calls[start + 1:]
    unset = [c for c in after if "unset-environment" in c]
    assert unset and "HYPRLAND_INSTANCE_SIGNATURE" in unset[0] and "WAYLAND_DISPLAY" in unset[0], calls


def test_layer_surfaces_follow_their_own_screen():
    # each taskbar and wallpaper is made for one screen; without the layer
    # screen set, both taskbars showed on the first screen and none on the second
    import pathlib
    qml = pathlib.Path(__file__).resolve().parent.parent / "shell" / "qml"
    for name in ("Panel.qml", "Wallpaper.qml"):
        text = qml.joinpath(name).read_text()
        assert "x: screen ? screen.virtualX : 0" in text, name
        assert "y: screen ? screen.virtualY : 0" in text, name
        assert "LayerShell.Window.screen:" not in text, name


# --- the switch from Settings (V1, measured in VM 130 on 2026-11-25) -------
# Hyprland 0.53 crashes on its way out (a static destructor of its DRM
# backend logs through a logger already gone): every exit, so every switch
# from Hyprland to Plasma, wrote a 6 MB core dump first, and the screen
# stayed black that much longer (0.8 s of the 2.2 s between the switch
# picture and Plasma). The session starts Hyprland without core dumps.

def test_hyprland_leaves_without_writing_a_core_dump(tmp_path):
    env, log = fake_session_tools(tmp_path)
    (tmp_path / "bin" / "start-hyprland").write_text(
        "#!/bin/sh\necho \"start-hyprland core=$(ulimit -c)\" >> %s\nexit 0\n" % log)
    # a PC where core dumps are on
    subprocess.run(["sh", "-c", 'ulimit -c unlimited && exec sh "$0"', str(SESSION)], env=env, timeout=30, check=True)
    calls = log.read_text().splitlines()
    assert "start-hyprland core=0" in calls, calls


# hypridle's own user unit starts with every Wayland desktop and, with no
# ~/.config/hypr/hypridle.conf, throws and is restarted: five crashes and
# five core dumps at each sign-in, Plasma's too (VM 130: 47 dumps). Rift
# starts hypridle itself, with its own settings, in the Hyprland session.
HYPRIDLE_DROPIN = TOP / "session" / "hypridle.service.d" / "rift.conf"


def test_hypridle_unit_waits_for_a_file_of_ones_own():
    text = HYPRIDLE_DROPIN.read_text()
    assert re.search(r"^\[Unit\]", text, re.M)
    assert "ConditionPathExists=%h/.config/hypr/hypridle.conf" in text
    cm = (TOP / "CMakeLists.txt").read_text()
    assert "session/hypridle.service.d/rift.conf" in cm
    assert "hypridle.service.d" in (DEBIAN / "rift-hyprland.install").read_text()


def test_start_runs_hypridle_with_rift_settings_unless_the_account_has_its_own(tmp_path):
    calls = run_start(tmp_path, {})
    assert any(c.startswith("hypridle -c ") for c in calls), calls
    own = tmp_path / ".config" / "hypr"
    own.mkdir(parents=True)
    (own / "hypridle.conf").write_text("general {}\n")
    (tmp_path / "calls").unlink()
    (tmp_path / "bin").rename(tmp_path / "bin.old")
    calls = run_start(tmp_path, {})
    assert not any(c.startswith("hypridle") for c in calls), calls


def test_apps_get_their_crash_reports_back(tmp_path):
    bindir = tmp_path / "bin"
    bindir.mkdir()
    log = tmp_path / "calls"
    for name in ("systemctl", "hypridle"):
        (bindir / name).write_text("#!/bin/sh\nexit 0\n")
        (bindir / name).chmod(0o755)
    (bindir / "rift-hypr-shell").write_text("#!/bin/sh\necho \"shell core=$(ulimit -c)\" >> %s\n" % log)
    (bindir / "rift-hypr-shell").chmod(0o755)
    env = dict(os.environ, HOME=str(tmp_path), PATH="%s:%s" % (bindir, os.environ["PATH"]))
    env.pop("PAM_KWALLET5_LOGIN", None)
    # what the session leaves: no soft limit, the hard one as the PC has it
    subprocess.run(["sh", "-c", 'ulimit -H -c unlimited && ulimit -S -c 0 && exec sh "$0"', str(START)],
                   env=env, timeout=30, check=True)
    assert log.read_text().splitlines() == ["shell core=unlimited"]


# hypridle 0.1.7 looks for its file in HOME, XDG_CONFIG_HOME,
# XDG_CONFIG_DIRS and /etc/hypr before it reads -c, and gives up ("Could
# not find config") when none is there: Rift's hypridle never ran, so
# Hyprland never turned the screen off nor locked it when left alone
# (VM 130, 2026-11-25). Rift's file is linked where it looks.
def test_hypridle_finds_rift_settings():
    links = (DEBIAN / "rift-hyprland.links").read_text().split()
    assert "usr/share/rift/hyprland/hypridle.conf" in links
    i = links.index("usr/share/rift/hyprland/hypridle.conf")
    assert links[i + 1] == "etc/xdg/hypr/hypridle.conf"


DMS_CONF = TOP / "config" / "dms.conf"

def shell_tool(home, *args, dms=True, live=True):
    bin_dir = home / "bin"
    bin_dir.mkdir(exist_ok=True)
    names = ["hyprctl", "systemctl", "pkill"] + (["dms"] if dms else [])
    for name in names:
        tool = bin_dir / name
        tool.write_text('#!/bin/sh\necho "$(basename "$0") $*" >> "$HOME/calls"\n')
        tool.chmod(0o755)
    if not dms and (bin_dir / "dms").exists():
        (bin_dir / "dms").unlink()
    (bin_dir / "pgrep").write_text("#!/bin/sh\nexit 1\n")
    (bin_dir / "pgrep").chmod(0o755)
    env = dict(os.environ, HOME=str(home), XDG_CONFIG_HOME=str(home / ".config"),
               RIFT_HYPRLAND_DATA=str(TOP / "config"), PATH=f"{bin_dir}:/usr/bin:/bin")
    env.pop("HYPRLAND_INSTANCE_SIGNATURE", None)
    if live:
        env["HYPRLAND_INSTANCE_SIGNATURE"] = "x"
    (home / "calls").unlink(missing_ok=True)
    run = subprocess.run(["sh", str(CONFIG_TOOL), "shell", *args], env=env, capture_output=True, text=True, timeout=30)
    calls = (home / "calls").read_text().splitlines() if (home / "calls").exists() else []
    return run, calls

def test_the_rift_shell_is_the_default(tmp_path):
    run, calls = shell_tool(tmp_path)
    assert run.returncode == 0 and run.stdout.strip() == "rift"
    assert calls == []
    keys, _ = shell_tool(tmp_path, "--keys")
    assert "source" not in keys.stdout

def test_dms_is_used_now_and_at_the_next_sign_in(tmp_path):
    run, calls = shell_tool(tmp_path, "dms")
    assert run.returncode == 0, run.stderr
    assert calls[:2] == ["pkill -x rift-hypr-shell", "systemctl --user start dms.service"], calls
    assert "hyprctl reload" in calls
    assert shell_tool(tmp_path)[0].stdout.strip() == "dms"
    conf = tmp_path / ".config" / "rift-hyprland"
    assert (conf / "shell.conf").read_text().splitlines()[-1] == f"source = {DMS_CONF}"
    run_session(tmp_path)
    main = [l for l in (conf / "hyprland.conf").read_text().splitlines() if l.startswith("source")]
    assert main[-2].endswith("shell.conf") and main[-1].endswith("user.conf")

def test_back_to_the_rift_shell(tmp_path):
    shell_tool(tmp_path, "dms")
    run, calls = shell_tool(tmp_path, "rift")
    assert run.returncode == 0, run.stderr
    assert calls[:2] == ["systemctl --user stop dms.service", "hyprctl dispatch exec rift-hypr-shell"], calls
    assert shell_tool(tmp_path)[0].stdout.strip() == "rift"
    assert "source" not in (tmp_path / ".config/rift-hyprland/shell.conf").read_text()

def test_dms_cannot_be_chosen_when_it_is_not_installed(tmp_path):
    run, calls = shell_tool(tmp_path, "dms", dms=False)
    assert run.returncode != 0 and "not installed" in run.stderr
    assert calls == []
    assert shell_tool(tmp_path, dms=False)[0].stdout.strip() == "rift"

def test_an_account_that_chose_dms_keeps_a_taskbar_when_the_package_goes(tmp_path):
    shell_tool(tmp_path, "dms")
    assert shell_tool(tmp_path, dms=False)[0].stdout.strip() == "rift"
    assert "source" not in shell_tool(tmp_path, "--keys", dms=False)[0].stdout

def test_outside_hyprland_only_the_next_sign_in_changes(tmp_path):
    run, calls = shell_tool(tmp_path, "dms", live=False)
    assert run.returncode == 0 and calls == []
    assert shell_tool(tmp_path, live=False)[0].stdout.strip() == "dms"

def start_with_shell(tmp_path, choice, dms_starts=True):
    bindir = tmp_path / "bin"
    bindir.mkdir()
    log = tmp_path / "calls"
    for name in ("rift-hypr-shell", "hypridle", "dms"):
        (bindir / name).write_text("#!/bin/sh\necho \"%s $*\" >> %s\n" % (name, log))
        (bindir / name).chmod(0o755)
    code = 0 if dms_starts else 1
    (bindir / "systemctl").write_text(
        "#!/bin/sh\necho \"systemctl $*\" >> %s\ncase \"$*\" in *dms.service*) exit %d ;; esac\nexit 0\n" % (log, code))
    (bindir / "systemctl").chmod(0o755)
    conf = tmp_path / ".config" / "rift-hyprland"
    conf.mkdir(parents=True)
    if choice:
        (conf / "shell").write_text(choice + "\n")
    env = dict(os.environ, HOME=str(tmp_path), XDG_CONFIG_HOME=str(tmp_path / ".config"),
               RIFT_HYPRLAND_CONFIG_TOOL=str(CONFIG_TOOL), PATH="%s:%s" % (bindir, os.environ["PATH"]))
    env.pop("PAM_KWALLET5_LOGIN", None)
    env.pop("HYPRLAND_INSTANCE_SIGNATURE", None)
    subprocess.run(["sh", str(START)], env=env, timeout=30, check=True)
    return log.read_text().splitlines()

def test_the_session_starts_the_rift_shell_by_default(tmp_path):
    calls = start_with_shell(tmp_path, None)
    assert "rift-hypr-shell " in calls and not any("dms.service" in c for c in calls), calls

def test_the_session_starts_dms_instead_of_the_rift_shell(tmp_path):
    calls = start_with_shell(tmp_path, "dms")
    assert "rift-hypr-shell " not in calls, calls
    assert calls.index("systemctl --user start dms.service") > calls.index("systemctl --user start rift-hyprland-session.target")

def test_never_a_session_without_a_taskbar(tmp_path):
    calls = start_with_shell(tmp_path, "dms", dms_starts=False)
    assert "rift-hypr-shell " in calls, calls

def test_dms_keys_parse_after_rifts(tmp_path):
    both = tmp_path / "both.conf"
    both.write_text(f"source = {CONF}\nsource = {DMS_CONF}\n")
    code, out = verify(both)
    assert code == 0 and "config ok" in out, out

def test_dms_keys_take_over_every_key_of_the_rift_shell():
    def key(line):
        mods, name = [p.strip() for p in line.split("=", 1)[1].split(",")[:2]]
        return mods, name
    rift = CONF.read_text().splitlines()
    needs_shell = {key(l) for l in rift if re.match(r"bind\w*\s*=", l) and "$shell --" in l and "--launch" not in l}
    unbound = {key(l) for l in DMS_CONF.read_text().splitlines() if l.startswith("unbind")}
    assert needs_shell and needs_shell <= unbound, needs_shell - unbound

# --- dots: someone else's Hyprland setup, tried with a way back -------------

def make_dots_repo(tmp_path, installer="install.sh", body=None):
    repo = tmp_path / "fake-dots"
    repo.mkdir()
    if installer:
        (repo / installer).write_text(body if body is not None else
            '#!/bin/sh\nmkdir -p "$HOME/.config/hypr"\necho "# their config" > "$HOME/.config/hypr/hyprland.conf"\n'
            'echo ran >> "$HOME/ran"\n')
    (repo / "README.md").write_text("dots\n")
    env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t",
               GIT_COMMITTER_EMAIL="t@t")
    subprocess.run(["git", "init", "-q", str(repo)], check=True, env=env)
    subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True, env=env)
    subprocess.run(["git", "-C", str(repo), "commit", "-qm", "x"], check=True, env=env)
    return repo


def dots_tool(home, *args, stdin=""):
    env = dict(os.environ, HOME=str(home), XDG_CONFIG_HOME=str(home / ".config"),
               XDG_DATA_HOME=str(home / ".local" / "share"), PATH="/usr/bin:/bin")
    env.pop("HYPRLAND_INSTANCE_SIGNATURE", None)
    return subprocess.run(["sh", str(CONFIG_TOOL), "dots", *args], env=env, input=stdin,
                          capture_output=True, text=True, timeout=60)


def my_old_setup(home):
    hypr = home / ".config" / "hypr"
    hypr.mkdir(parents=True)
    (hypr / "hyprland.conf").write_text("# my old setup\n")
    (home / ".config" / "waybar").mkdir()
    (home / ".config" / "waybar" / "style.css").write_text("old")


def test_dots_install_saves_runs_and_restore_puts_everything_back(tmp_path):
    my_old_setup(tmp_path)
    repo = make_dots_repo(tmp_path)
    run = dots_tool(tmp_path, "install", str(repo), "--yes")
    assert run.returncode == 0, run.stderr + run.stdout
    assert "someone else's code" in run.stdout
    assert (tmp_path / "ran").exists()
    assert (tmp_path / ".config/hypr/hyprland.conf").read_text() == "# their config\n"
    assert (tmp_path / ".config/rift-hyprland/dots-active").exists()
    archives = list((tmp_path / ".local/share/rift-hyprland/backups").glob("dots-*.tar.gz"))
    assert len(archives) == 1
    # their script also wrote into a dir you did not have; restore removes what was not there
    (tmp_path / ".config/kitty").mkdir()
    (tmp_path / ".config/kitty/kitty.conf").write_text("theirs")
    back = dots_tool(tmp_path, "restore")
    assert back.returncode == 0, back.stderr
    assert (tmp_path / ".config/hypr/hyprland.conf").read_text() == "# my old setup\n"
    assert (tmp_path / ".config/waybar/style.css").read_text() == "old"
    assert not (tmp_path / ".config/kitty").exists()
    assert not (tmp_path / ".config/rift-hyprland/dots-active").exists()


def test_dots_install_asks_first_and_changes_nothing_on_no(tmp_path):
    my_old_setup(tmp_path)
    repo = make_dots_repo(tmp_path)
    run = dots_tool(tmp_path, "install", str(repo), stdin="no\n")
    assert run.returncode != 0
    assert not (tmp_path / "ran").exists()
    assert (tmp_path / ".config/hypr/hyprland.conf").read_text() == "# my old setup\n"
    assert not list((tmp_path / ".local/share/rift-hyprland").glob("backups/*"))
    # no answer at all (no terminal) is a no too
    assert dots_tool(tmp_path, "install", str(repo)).returncode != 0
    assert not (tmp_path / "ran").exists()


def test_dots_install_shows_what_the_script_touches(tmp_path):
    repo = make_dots_repo(tmp_path, body="#!/bin/sh\nsudo pacman -S foo\n")
    run = dots_tool(tmp_path, "install", str(repo), stdin="no\n")
    assert "sudo pacman -S foo" in run.stdout


# Most setups ship a bash install.sh (#!/usr/bin/env bash, set -o pipefail,
# [[ ]]); run with sh it stops on its first line on Rift, where sh is dash
# (cxOrz/dotfiles-hyprland, 2026-11-25). The script runs with what its
# first line names.
def test_dots_install_runs_a_bash_script_with_bash(tmp_path):
    body = ('#!/usr/bin/env bash\nset -euo pipefail\n[[ -n "$HOME" ]]\n'
            'mkdir -p "$HOME/.config/hypr"\necho "# their config" > "$HOME/.config/hypr/hyprland.conf"\n'
            'echo ran >> "$HOME/ran"\n')
    my_old_setup(tmp_path)
    repo = make_dots_repo(tmp_path, body=body)
    run = dots_tool(tmp_path, "install", str(repo), "--yes")
    assert run.returncode == 0, run.stderr + run.stdout
    assert (tmp_path / "ran").exists()


# Setups link their folders in place (cxOrz/dotfiles-hyprland: ~/.config/dunst
# pointing at a folder it does not ship, ~/.config/yazi and fcitx5, which no
# list names, ~/.local/bin/hypr-vnc). `dots restore` left all of those
# (VM 130, 2026-11-25): a link into the downloaded setup is put aside too,
# broken or not, wherever it is in ~/.config, ~/.local/bin and ~/.local/share.
def test_dots_restore_puts_aside_every_link_into_the_setup(tmp_path):
    my_old_setup(tmp_path)
    body = ('#!/bin/sh\nset -e\nhere=$(pwd)\nmkdir -p "$HOME/.local/bin" "$HOME/.local/share"\n'
            'ln -s "$here/nothing-here" "$HOME/.config/dunst"\n'
            'mkdir -p "$here/yazi" && ln -s "$here/yazi" "$HOME/.config/yazi"\n'
            'touch "$here/tool" && ln -s "$here/tool" "$HOME/.local/bin/tool"\n'
            'mkdir -p "$here/fcitx5" && ln -s "$here/fcitx5" "$HOME/.local/share/fcitx5"\n')
    repo = make_dots_repo(tmp_path, body=body)
    run = dots_tool(tmp_path, "install", str(repo), "--yes")
    assert run.returncode == 0, run.stderr + run.stdout
    back = dots_tool(tmp_path, "restore")
    assert back.returncode == 0, back.stderr
    for left in (".config/dunst", ".config/yazi", ".local/bin/tool", ".local/share/fcitx5"):
        assert not os.path.lexists(tmp_path / left), left
    assert (tmp_path / ".config/hypr/hyprland.conf").read_text() == "# my old setup\n"


def test_dots_without_an_install_script_runs_nothing(tmp_path):
    repo = make_dots_repo(tmp_path, installer=None)
    run = dots_tool(tmp_path, "install", str(repo), "--yes")
    assert run.returncode != 0 and "no install script" in run.stdout


def test_dots_failed_install_points_to_restore(tmp_path):
    my_old_setup(tmp_path)
    repo = make_dots_repo(tmp_path, body="#!/bin/sh\nexit 4\n")
    run = dots_tool(tmp_path, "install", str(repo), "--yes")
    assert run.returncode == 4 and "dots restore" in run.stdout
    assert not (tmp_path / ".config/rift-hyprland/dots-active").exists()


def test_dots_refuse_an_option_as_address(tmp_path):
    assert dots_tool(tmp_path, "install", "--upload-pack=x").returncode != 0


def test_reset_also_leaves_the_dots(tmp_path):
    marker = tmp_path / ".config/rift-hyprland/dots-active"
    marker.parent.mkdir(parents=True)
    marker.write_text("")
    run, _ = config_tool(tmp_path, "reset")
    assert run.returncode == 0 and not marker.exists()


def test_session_uses_the_dots_and_falls_back_when_they_die_at_once(tmp_path):
    env, log = fake_session_tools(tmp_path)
    conf = tmp_path / ".config" / "rift-hyprland"
    conf.mkdir(parents=True)
    (conf / "dots-active").write_text("")
    (tmp_path / ".config/hypr").mkdir()
    (tmp_path / ".config/hypr/hyprland.conf").write_text("# theirs\n")
    bad = tmp_path / "bin" / "start-hyprland"
    bad.write_text('#!/bin/sh\necho "start-hyprland $*" >> %s\nexit 1\n' % log)
    subprocess.run(["sh", str(SESSION)], env=env, timeout=30)
    assert f"--config {tmp_path}/.config/hypr/hyprland.conf" in log.read_text()
    assert not (conf / "dots-active").exists() and (conf / "dots-active.failed").exists()
    assert "dots restore" in (conf / "dots-failed.txt").read_text()
    # next sign-in: Rift's own file
    subprocess.run(["sh", str(SESSION)], env=env, timeout=30)
    starts = [l for l in log.read_text().splitlines() if l.startswith("start-hyprland ")]
    assert f"--config {conf}/hyprland.conf" in starts[-1]


# --- the on-screen display ---------------------------------------------------

@pytest.mark.parametrize("key,what", [
    ("XF86AudioRaiseVolume", "volume"),
    ("XF86AudioLowerVolume", "volume"),
    ("XF86AudioMute", "volume"),
    ("XF86AudioMicMute", "microphone"),
    ("XF86MonBrightnessUp", "brightness"),
    ("XF86MonBrightnessDown", "brightness"),
])
def test_volume_and_brightness_keys_show_the_display(key, what):
    """Until 2026-12-10 these keys changed the level and showed nothing."""
    got = binds().get(("", key), [])
    assert len(got) == 1, (key, got)
    # after the change, so the display shows the new level
    change, show = got[0].split("&&")
    assert "wpctl" in change or "brightnessctl" in change, got
    assert "/Shell org.rift.HyprShell.Osd string:" + what in show, got


def test_the_display_is_a_layer_against_the_bar():
    osd = (SHELL_QML / "OsdPopup.qml").read_text()
    # above everything, fullscreen games included, and no keyboard
    assert "LayerShell.Window.LayerOverlay" in osd
    assert "KeyboardInteractivityNone" in osd
    # 0, not -1: the compositor keeps it off the taskbar's own zone
    assert "LayerShell.Window.exclusionZone: 0" in osd
    assert "Logic.osdLayer(ShellTokens.barEdge" in osd
    # the same pill as on Plasma
    assert 'Views.osd("OsdItem.qml")' in osd
    # a copy without the qmldir of /usr/share/rift/shell/osd, which names
    # plasmashell's plugin and made the view fail to load on Hyprland
    assert 'QStringLiteral("rift/hyprland/views/osd/")' in (TOP / "shell" / "src" / "views.cpp").read_text()
    assert re.search(r"install\(FILES \$\{CMAKE_CURRENT_SOURCE_DIR\}/\.\./shell/osd/OsdItem\.qml\s+DESTINATION \$\{KDE_INSTALL_DATADIR\}/rift/hyprland/views/osd\)",
                     (TOP / "CMakeLists.txt").read_text())
    shell = (SHELL_QML / "Shell.qml").read_text()
    assert re.search(r"function onOsd\(what\)", shell)
    assert "void Osd(const QString &what)" in (TOP / "shell" / "src" / "shellbus.h").read_text()
    assert "OsdPopup.qml" in (TOP / "CMakeLists.txt").read_text()


# --- the on-screen keyboard (Settings > Personalization > Text input) ---
KEYBOARD = TOP / "tools/rift-hypr-keyboard"


def run_keyboard(tmp_path, running):
    """rift-hypr-keyboard toggle with stand-ins for pgrep, pkill and wvkbd"""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    log = tmp_path / "log"
    for name, code in (("pgrep", 0 if running else 1), ("pkill", 0), ("wvkbd-mobintl", 0), ("setsid", None)):
        body = 'exec "$@"' if code is None else f'echo "{name} $*" >> "{log}"\nexit {code}'
        (bin_dir / name).write_text(f"#!/bin/sh\n{body}\n")
        (bin_dir / name).chmod(0o755)
    runtime = tmp_path / "run"
    runtime.mkdir(exist_ok=True)
    env = dict(os.environ, PATH=f"{bin_dir}:/usr/bin:/bin", XDG_RUNTIME_DIR=str(runtime))
    subprocess.run(["sh", str(KEYBOARD), "toggle"], env=env, check=True, timeout=10)
    return log.read_text().splitlines() if log.exists() else []


def test_keyboard_starts_when_not_running(tmp_path):
    calls = run_keyboard(tmp_path, running=False)
    # the script starts the keyboard in the background and returns at once:
    # on a busy machine its stand-in writes after the script has ended
    log = tmp_path / "log"
    deadline = time.monotonic() + 5
    while not any(c.startswith("wvkbd-mobintl") for c in calls) and time.monotonic() < deadline:
        time.sleep(0.05)
        calls = log.read_text().splitlines() if log.exists() else []
    assert any(c.startswith("wvkbd-mobintl") for c in calls), calls


# wvkbd 0.15 ignores SIGRTMIN: the script keeps whether it is shown and
# sends USR1 (hide) or USR2 (show)
def test_keyboard_hides_then_shows_when_running(tmp_path):
    (tmp_path / "run").mkdir()
    (tmp_path / "run/rift-hypr-keyboard").write_text("shown\n")
    calls = run_keyboard(tmp_path, running=True)
    assert any(c.startswith("pkill") and "-USR1" in c for c in calls), calls
    assert not any(c.startswith("wvkbd-mobintl") for c in calls), calls
    (tmp_path / "log").unlink()
    calls = run_keyboard_again(tmp_path)
    assert any(c.startswith("pkill") and "-USR2" in c for c in calls), calls


def run_keyboard_again(tmp_path):
    env = dict(os.environ, PATH=f"{tmp_path / 'bin'}:/usr/bin:/bin", XDG_RUNTIME_DIR=str(tmp_path / "run"))
    subprocess.run(["sh", str(KEYBOARD), "toggle"], env=env, check=True, timeout=10)
    return (tmp_path / "log").read_text().splitlines()


def test_keyboard_button_in_the_bar():
    panel = (TOP / "shell/qml/Panel.qml").read_text()
    assert 'objectName: "keyboardButton"' in panel
    assert "ShellSettings.onScreenKeyboard" in panel
    assert "rift-hypr-keyboard toggle" in panel


def test_keyboard_is_installed_and_wvkbd_comes_with_it():
    assert "tools/rift-hypr-keyboard" in (TOP / "CMakeLists.txt").read_text()
    assert "usr/bin/rift-hypr-keyboard" in (TOP.parent / "debian/rift-hyprland.install").read_text()
    control = (TOP.parent / "debian/control").read_text()
    hypr = control.split("Package: rift-hyprland", 1)[1].split("\nPackage:", 1)[0]
    assert "wvkbd" in hypr
