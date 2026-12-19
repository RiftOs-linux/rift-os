#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Rift Update: system updates in the background, installed on restart.

    rift-update status                 print the current state
    rift-update auto                   check, and download if now is a good moment
    rift-update check                  only look for updates
    rift-update pause N                no checking or downloading for N weeks (1 to 5)
    rift-update resume                 end a pause now
    rift-update arm --then restart|shutdown [--at TIME] [--now]
                                       install the downloaded set at the next start-up
    rift-update disarm                 undo arm
    rift-update active-hours START END hours (0-23) when the PC never restarts on its own
    rift-update auto-restart on|off    restart on its own outside active hours
    rift-update restart-due            what rift-update-restart.timer runs
    rift-update install-offline        what rift-update-install.service runs at start-up
    rift-update install-live auto|now  what rift-update-live@.service runs
    rift-update live-ended             what it runs once stopped, killed or not
    rift-update progress               taskbar progress while downloading (user side)
    rift-update archive-check          is Rift's own archive wired up coherently?
                                       (no root; RIFT_RELEASE makes it strict)

Updates are downloaded and prepared, never armed: nothing installs until
someone picks "Update and restart" (Start, the Ctrl+Alt+Del screen,
notification or Rift Settings), which runs `arm`. A crash or a reboot from the power
button therefore never starts an install. The install runs at the next
start-up, before anyone signs in, with Plymouth showing the progress; apt
takes a snapshot right before it.

A pause stops this tool only. Security fixes keep coming through
unattended-upgrades, the way Windows keeps its malware definitions
coming while updates are paused.

The state lives in /var/lib/rift-update/state.json, readable by everyone.
docs/state.md describes every key.
"""

import contextlib
import datetime
import hashlib
import http.client
import fcntl
import glob
import json
import os
import re
import socket
import ssl
import subprocess
import sys
import tempfile
import shutil
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass, field, fields

STATE = "/var/lib/rift-update/state.json"
OFFLINE_LINK = "/system-update"
OFFLINE_TARGET = "/var/lib/rift-update/offline"
GAME_FLAG = "/run/rift/game-active"
# Game mode's "on now" file, one per sign-in (rift-game-start in rift-base)
GAME_SESSIONS = "/run/user/*/rift-game-mode/active"
# the regular look waits for a game to end: asks every minute, at most 90 min
GAME_WAIT_STEP = 60
GAME_WAIT_MAX = 90 * 60
ARCHIVES = "/var/cache/apt/archives"
FIRMWARE_CACHE = "/var/cache/rift-update/firmware"
RIFT_TPM = "/usr/libexec/rift-tpm"   # not in PATH
SNAPPER_CONFIG = "/etc/snapper/configs/root"
# number of the "before" restore point of the install under way
RESTORE_POINT = "/var/lib/rift-update/restore-point"
SNAPPER = ["snapper", "--no-dbus", "-c", "root"]
# what changes PCR 7 when it installs: the signed boot loaders, and
# secureboot-db, whose postinst writes the dbx into the firmware right away
# (rift-tpm-watch.path is not running in system-update.target). Ubuntu's
# kernels are checked with the same key every time, so they leave it alone.
BOOT_CHAIN = re.compile(r"^(shim-signed|grub-efi-(amd64|arm64)-signed|secureboot-db)$")
# Packages that need a real restart after the install at start-up, not
# just going on to the desktop: a new kernel or its modules, the boot
# loaders, and drivers whose kernel module is already loaded (the new
# libraries would not match it).
RESTART_PACKAGES = re.compile(r"^(linux-(image|modules|signed)|rift-kernel|shim-signed|"
                              r"grub-efi-(amd64|arm64)|nvidia-|libnvidia-|.*-dkms$)")
# What never installs while the PC is in use, only at the next start-up:
# what runs now would keep the old copy, or load a mix of old and new.
# The kernel, its modules and the boot loaders; drivers whose module is
# loaded and microcode; libc (old processes load new NSS modules), pid 1
# and the bus a session cannot outlive; and the desktop itself: Qt, KDE
# Frameworks, Plasma and KWin load plugins long after they started, and
# the compositor keeps the graphics driver it started with. Not on it: a GRUB
# theme (read at the next start only), Rift's own QML modules (loaded by
# apps, never by the shell) and the admin prompt (a user service, started
# again after its update, see USER_UNITS).
OFFLINE_PACKAGES = re.compile(
    r"^(linux-(image|modules|signed|generic|lowlatency|virtual|firmware)|shim-|grub-(?!theme-)|grub2-|"
    r"nvidia-|libnvidia-|.*-dkms$|intel-microcode$|amd64-microcode$|firmware-|"
    r"libc6(-i386)?$|libc-bin$|systemd$|systemd-sysv$|libsystemd0$|libsystemd-shared$|"
    r"udev$|libudev1$|dbus|libdbus-1|"
    r"libqt6|qt6-|qml6-module-(?!org-rift-)|libkf6|kf6-|kio6?$|kded6|kglobalacceld|kactivitymanagerd|"
    r"plasma-|libplasma|kwin|libkwin|kscreen|libkscreen|kscreenlocker|libkdecorations|"
    r"layer-shell-qt|powerdevil|polkit-kde|xdg-desktop-portal-kde|kde-style-|breeze$|sddm|"
    r"mesa-|libgl1-mesa|libegl-mesa|libglx-mesa|libgbm1|libgallium|libdrm|xwayland$|"
    r"libtaskmanager|libnotificationmanager|libkworkspace|libklookandfeel|libkmpris|"
    r"libbatterycontrol|libklipper|libkpipewire|liblayershellqt|libkwayland|libpowerdevil|"
    r"libkglobalacceld|libksysguard|libksgrd|libprocess(core|ui)|milou$|libinput10$|"
    r"rift-theme$|rift-shell$|rift-style$|xdg-desktop-portal-rift$)")
# The same, by source package: a library Ubuntu splits out of Plasma or
# KWin next year has a name nobody listed above, and the session loads it
# all the same.
OFFLINE_SOURCES = re.compile(
    r"^(glibc|systemd|dbus|mesa|libdrm|libinput|qt6-.*|kf6-.*|plasma-.*|libplasma|kwin|"
    r"kpipewire|layer-shell-qt|kwayland|powerdevil|libksysguard|milou|kglobalacceld|"
    r"kdecoration|kscreenlocker|kscreen|libkscreen|kactivitymanagerd|breeze|polkit-kde-agent-1|"
    r"xdg-desktop-portal-kde)$")
# the pins of each install in use, and of each simulation of one, go to a
# file of their own in here; apt reads it as its preferences
PINS_DIR = "/run/rift-update"
# "Check for updates" was pressed: the check that runs next is a person's
CHECK_ASKED = "/run/rift-update/check-asked"
# how long a person's check waits for an apt lock another install holds
ASKED_LOCK_WAIT = 600
ASKED_LOCK_NAP = 10
LIVE_LOCK = "/run/rift-update/live.lock"
BOOT_DIR = "/boot"
MAX_FIRMWARE_BYTES = 256 << 20
SETTINGS_APP = "application://org.rift.settings.desktop"

MIN_BATTERY = 40
WEEK = 7 * 24 * 3600
MAX_PAUSE_WEEKS = 5
MAX_ACTIVE_SPAN = 18          # hours, as on Windows
MAX_SCHEDULE = 7 * 24 * 3600  # a picked restart time is at most a week ahead
MAX_ATTEMPTS = 3              # boots that may try to finish one install
SPARE_BYTES = 1 << 30         # free space kept on top of what apt needs

# --- GitHub Releases OTA (docs/ota.md) --------------------------------------
# Public releases only: no GitHub login is ever used or needed.
OTA_API = "https://api.github.com"
OTA_REPO = "RiftOs-linux/releases"
OTA_DIR = "/var/lib/rift-update/ota"
OTA_OS_RELEASE = "/etc/os-release"
OTA_KEYRING = "/usr/share/keyrings/rift-archive-keyring.gpg"
# The archive's primary key and its signing subkey, pinned here separately
# from ARCHIVE_FINGERPRINTS (which stays empty for the provisional archive
# check). Only a SHA256SUMS.asc signed by one of these is accepted.
OTA_FINGERPRINTS = (
    "EEEE6CBE611955B6632D3D3335EE701EE5FF4598",
    "2AAD1A3DB8D6B66D06887165C7173415BDE2E855",
)
OTA_CHANNELS = ("stable", "beta")
OTA_MANIFEST = "rift-ota.json"
OTA_CHECKSUMS = "SHA256SUMS"
OTA_SIGNATURE = "SHA256SUMS.asc"
OTA_MAX_MANIFEST = 1 << 20
OTA_MAX_CHECKSUMS = 4 << 20
OTA_MAX_SIGNATURE = 64 << 10
OTA_MAX_PACKAGE = 2 << 30
OTA_TIMEOUT = 30
OTA_ALLOW_HTTP = False          # tests only; production releases are HTTPS
OTA_SEMVER = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)(?:-([0-9A-Za-z.-]+))?(?:\+[0-9A-Za-z.-]+)?$")

PHASES = ("idle", "checking", "waiting", "downloading", "ready", "armed",
          "installing", "paused", "error")
WAIT_REASONS = ("", "game", "metered", "battery", "busy")
NATIVE_ARCH = {"x86_64": "amd64", "aarch64": "arm64"}.get(os.uname().machine, os.uname().machine)
# where one update is while updates install in use
PACKAGE_STATES = ("queued", "installing", "installed", "failed")
KINDS = ("kernel", "driver", "security", "app", "system")
ERROR_CODES = ("no-internet", "server", "no-space", "broken", "install-failed",
               "firmware-failed", "unknown", "ota-invalid", "ota-rate-limit")

# why one repository could not be read, while the others still could
SOURCE_PROBLEMS = ("offline", "missing", "unsigned", "invalid", "unknown")

APT_ENV = {"DEBIAN_FRONTEND": "noninteractive", "APT_LISTCHANGES_FRONTEND": "none",
           "NEEDRESTART_SUSPEND": "1", "LC_ALL": "C.UTF-8"}
# Ubuntu hands a phased update to a share of the machines, more each day,
# and draws each source package on its own: a Plasma point release would
# land a few packages at a time over a week. Rift takes it once Ubuntu gives
# it to everyone, all of it at once.
PHASING = ["-o", "APT::Get::Never-Include-Phased-Updates=true"]
APT_OPTS = ["-q", "-o", "DPkg::Lock::Timeout=120",
            "-o", "Dpkg::Options::=--force-confdef",
            "-o", "Dpkg::Options::=--force-confold", *PHASING]
# installs only take what is downloaded: a package that turned up since, or
# whose file is missing, waits for the next round instead of failing them
FROM_CACHE = ["--no-download", "--fix-missing"]
# never removes a package: new dependencies (a new kernel ABI) come in,
# anything that would need a removal waits for a person to decide
UPGRADE = ["upgrade", "--with-new-pkgs"]
# Each Rift kernel version is a package of its own (linux-image-7.0.15-rift)
# that no meta package points at, so a plain upgrade never sees it: on a PC
# that has one, the newest is named with the upgrade. Off in the tests.
FOLLOW_RIFT_KERNEL = True
_RIFT_IMAGE = re.compile(r"^linux-image-(\d+(?:\.\d+)*)(?:-[\w.]+)?-rift$")
# The one exception: packages an earlier Rift installed itself and a later
# one replaced. They go at the start-up install, or at the next check when
# that install had nothing to put in their place, once what replaces them
# is in, and only when apt would remove nothing else. Kept short and checked
# by hand: each line is a package Rift put there, never one a person chose.
OBSOLETE = (
    # 0.3 ran Windows programs on WineHQ's build; rift-wine took over in 0.5
    {"needs": "rift-wine", "add": ("rift-wine-compat",),
     "remove": ("winehq-stable", "wine-stable", "wine-stable-amd64", "wine-stable-i386")},
    # the 1.0 Beta image brought Synaptic; the Store does its work since
    # Beta 2. "image_only": a copy a person installed (apt's history names
    # it) stays.
    {"needs": "rift-desktop", "add": (), "remove": ("synaptic",), "image_only": True},
    # Rift Synth (Beta 2) brought fluidsynth, which recommends Qsynth: an
    # upgrade put it in too. Rift Synth needs no window, and Qsynth's own
    # starts on JACK, which Rift does not run. "rift_brought": it goes only
    # when apt's history shows Rift Update put it there, never when a person
    # installed it or something that brought it.
    {"needs": "rift-desktop", "add": (), "remove": ("qsynth",), "rift_brought": True},
)
# apt's own record of what was installed and by which command; an image
# ships it empty, so a package named in it was put there after the install
APT_HISTORY = "/var/log/apt"
_HISTORY_LINE = re.compile(r"^(Install|Reinstall): (.*)$")


@dataclass
class State:
    version: int = 2
    phase: str = "idle"
    waitReason: str = ""
    pending: list = field(default_factory=list)
    count: int = 0
    downloadedBytes: int = 0
    totalBytes: int = 0
    needsRestart: bool = False
    readyId: str = ""
    pausedUntil: float = 0
    activeHours: dict = field(default_factory=lambda: {"start": 8, "end": 17})
    autoRestart: bool = False
    armed: object = None          # {"then": "restart"|"shutdown", "at": time}
    lastCheck: float = 0
    lastInstall: object = None    # {"time", "count", "firmware", "ok"}
    kernelChange: bool = False
    firmware: list = field(default_factory=list)
    error: object = None          # {"code", "detail"}
    installAttempts: int = 0
    brokenSources: list = field(default_factory=list)   # [{"uri", "problem"}]
    installPercent: int = 0       # while updates install in use
    checkPercent: int = 0         # while the lists of updates are read
    bytesPerSecond: int = 0       # while downloading
    secondsLeft: int = 0          # while downloading, 0 when it cannot be told
    otaChannel: str = "stable"    # stable | beta (owner setting)
    autoCheck: bool = True        # automatic checking (owner setting)
    ota: object = None            # last GitHub Releases result / cache metadata


# --- the state file ---------------------------------------------------------

def checked_everything(state):
    """True only when the last check read every repository apt is configured with.

    🚨 A reader must not say "you are up to date" while this is false. With
    the Rift archive unreadable and Ubuntu having nothing to offer, `phase`
    is `idle` and `count` is 0 -- byte for byte what a machine that really is
    up to date looks like. "Nothing to install" would then be a statement
    about what we managed to see, dressed up as a statement about the PC.

    It is derived, not stored: one `not` away from `brokenSources`. It is
    written into the file anyway because four reader repositories would
    otherwise each derive it on their own, and the day one of them forgets
    the `phase == "error"` half, nothing says so.
    """
    return not state.brokenSources and state.phase != "error" \
        and not (isinstance(state.ota, dict) and state.ota.get("error"))


def to_json(state):
    """The file contents: version 2 keys plus the old keys of version 1."""
    d = asdict(state)
    d["checkedEverything"] = checked_everything(state)
    legacy = state.phase
    if legacy in ("armed", "installing"):
        legacy = "ready"
    if state.phase in ("ready", "installing") and not state.needsRestart and not state.armed:
        # old readers offer a restart for "ready": these install in use
        legacy = "idle"
    if state.phase == "waiting" or (state.phase == "ready" and state.waitReason):
        reason = state.waitReason
    elif state.phase == "error" and state.error:
        reason = state.error.get("detail", "") or state.error.get("code", "")
    else:
        reason = ""
    d.update({"state": legacy, "updates": state.count,
              "packages": [p.get("name", "") for p in state.pending],
              "reason": reason, "checked": state.lastCheck,
              "ready_id": state.readyId, "paused_until": state.pausedUntil})
    # Keep old state files byte-for-byte round-trippable: keys that did not
    # exist before OTA are only written when they differ from their default.
    if state.otaChannel == "stable":
        d.pop("otaChannel", None)
    if state.autoCheck is True:
        d.pop("autoCheck", None)
    if state.ota is None:
        d.pop("ota", None)
    return d


def from_json(d):
    """A State from the file contents, version 1 or 2; unknown keys ignored."""
    if not isinstance(d, dict):
        return State()
    if d.get("version", 1) < 2:
        # version 1 prepared its downloads through PackageKit: download again
        paused = float(d.get("paused_until", 0) or 0)
        return State(phase="paused" if paused else "idle",
                     pending=[{"name": n, "from": "", "to": "", "origin": "", "kind": "system"}
                              for n in d.get("packages", []) if isinstance(n, str)],
                     count=int(d.get("updates", 0) or 0),
                     lastCheck=float(d.get("checked", 0) or 0),
                     pausedUntil=paused)
    known = {f.name for f in fields(State)}
    state = State(**{k: v for k, v in d.items() if k in known})
    state.version = 2
    if validate(to_json(state)):
        return State(pausedUntil=_num(d.get("pausedUntil")),
                     activeHours=_hours_or_default(d.get("activeHours")),
                     autoRestart=d.get("autoRestart") is True,
                     lastInstall=d.get("lastInstall") if isinstance(d.get("lastInstall"), dict) else None,
                     otaChannel=d.get("otaChannel") if d.get("otaChannel") in OTA_CHANNELS else "stable",
                     autoCheck=d.get("autoCheck") is not False)
    return state


def _num(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else 0


def _hours_or_default(h):
    if isinstance(h, dict) and valid_active_hours(h.get("start"), h.get("end")):
        return {"start": h["start"], "end": h["end"]}
    return {"start": 8, "end": 17}


def _is(v, kind):
    if isinstance(v, bool):
        return kind is bool
    if kind == "number":
        return isinstance(v, (int, float))
    return kind is not bool and isinstance(v, kind)


def validate(d):
    """Problems of a version 2 state dict, as a list of strings (empty: valid)."""
    bad = []

    def want(key, kind):
        if key not in d:
            bad.append(f"{key}: missing")
            return False
        if not _is(d[key], kind):
            bad.append(f"{key}: wrong type")
            return False
        return True

    if not isinstance(d, dict):
        return ["not an object"]
    if want("version", int) and d["version"] != 2:
        bad.append("version: not 2")
    if want("phase", str) and d["phase"] not in PHASES:
        bad.append("phase: unknown")
    if want("waitReason", str) and d["waitReason"] not in WAIT_REASONS:
        bad.append("waitReason: unknown")
    if want("pending", list):
        for p in d["pending"]:
            if not isinstance(p, dict) or not all(_is(p.get(k), str) for k in
                                                  ("name", "from", "to", "origin", "kind")):
                bad.append("pending: bad entry")
            elif p["kind"] not in KINDS:
                bad.append("pending: unknown kind")
            elif "restart" in p and not _is(p["restart"], bool):
                bad.append("pending: bad restart")
            elif "state" in p and p["state"] not in PACKAGE_STATES:
                bad.append("pending: unknown state")
    for key in ("count", "downloadedBytes", "totalBytes", "installAttempts"):
        if want(key, int) and d[key] < 0:
            bad.append(f"{key}: negative")
    for key in ("needsRestart", "autoRestart", "kernelChange"):
        want(key, bool)
    want("readyId", str)
    for key in ("pausedUntil", "lastCheck"):
        want(key, "number")
    if want("activeHours", dict) and not valid_active_hours(d["activeHours"].get("start"),
                                                            d["activeHours"].get("end")):
        bad.append("activeHours: out of range")
    if "armed" not in d:
        bad.append("armed: missing")
    elif d["armed"] is not None:
        a = d["armed"]
        if not isinstance(a, dict) or a.get("then") not in ("restart", "shutdown") \
                or not _is(a.get("at"), "number"):
            bad.append("armed: bad value")
    if "lastInstall" not in d:
        bad.append("lastInstall: missing")
    elif d["lastInstall"] is not None:
        li = d["lastInstall"]
        if not isinstance(li, dict) or not _is(li.get("ok"), bool) \
                or not all(_is(li.get(k), "number") for k in ("time", "count", "firmware")):
            bad.append("lastInstall: bad value")
    if want("firmware", list):
        for f in d["firmware"]:
            if not isinstance(f, dict) or not all(_is(f.get(k), str) for k in
                                                  ("device", "deviceId", "from", "to", "summary")) \
                    or not _is(f.get("size"), int) \
                    or not all(_is(f.get(k, ""), str) for k in ("sha256", "location")) \
                    or not _is(f.get("needsPower", False), bool):
                bad.append("firmware: bad entry")
    # added after the first version 2 files were written: a file without it
    # means "none known", never a reason to throw the whole file away (a
    # ready, downloaded set would be forgotten and fetched all over again)
    if "brokenSources" in d and _is(d["brokenSources"], list):
        for s in d["brokenSources"]:
            if not isinstance(s, dict) or not _is(s.get("uri"), str) or not s.get("uri"):
                bad.append("brokenSources: bad entry")
            elif s.get("problem") not in SOURCE_PROBLEMS:
                bad.append("brokenSources: unknown problem")
    elif "brokenSources" in d:
        bad.append("brokenSources: wrong type")
    # derived, and added with brokenSources: a file without it was written by
    # a client that only ever had the all-clear case, so its absence means
    # "everything was checked" and must not throw the file away
    if "installPercent" in d and (not _is(d["installPercent"], int)
                                  or not 0 <= d["installPercent"] <= 100):
        bad.append("installPercent: bad value")
    # progress keys, added in 0.6: optional
    if "checkPercent" in d and (not _is(d["checkPercent"], int) or not 0 <= d["checkPercent"] <= 100):
        bad.append("checkPercent: bad value")
    for key in ("bytesPerSecond", "secondsLeft"):
        if key in d and (not _is(d[key], int) or d[key] < 0):
            bad.append(f"{key}: bad value")
    if "checkedEverything" in d and not _is(d["checkedEverything"], bool):
        bad.append("checkedEverything: wrong type")
    if "otaChannel" in d and d["otaChannel"] not in OTA_CHANNELS:
        bad.append("otaChannel: unknown")
    if "autoCheck" in d and not _is(d["autoCheck"], bool):
        bad.append("autoCheck: wrong type")
    if "ota" in d and d["ota"] is not None:
        o = d["ota"]
        if not isinstance(o, dict):
            bad.append("ota: wrong type")
        else:
            for key in ("channel", "latestVersion", "currentVersion", "tag",
                        "releaseUrl", "notes", "etag", "error", "detail"):
                if key in o and not _is(o[key], str):
                    bad.append(f"ota: bad {key}")
            for key in ("publishedAt", "checkedAt", "rateLimitUntil"):
                if key in o and not _is(o[key], "number"):
                    bad.append(f"ota: bad {key}")
            for key in ("available",):
                if key in o and not _is(o[key], bool):
                    bad.append(f"ota: bad {key}")
            if "packages" in o and not _is(o["packages"], int):
                bad.append("ota: bad packages")
    if "error" not in d:
        bad.append("error: missing")
    elif d["error"] is not None:
        e = d["error"]
        if not isinstance(e, dict) or e.get("code") not in ERROR_CODES \
                or not _is(e.get("detail", ""), str):
            bad.append("error: bad value")
    return bad


def save(state, path=None):
    path = path or STATE
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".state-")
    try:
        with os.fdopen(fd, "w") as f:
            json.dump(to_json(state), f)
        os.chmod(tmp, 0o644)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


@contextlib.contextmanager
def locked(wait=True):
    """Held while a command changes the file, so two writers never cross.
    wait=False: yields False at once when someone else holds it."""
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    fd = os.open(os.path.join(os.path.dirname(STATE), ".lock"), os.O_RDWR | os.O_CREAT, 0o600)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX if wait else fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            if wait:
                raise
            yield False
            return
        yield True
    finally:
        os.close(fd)


OWNER_KEYS = ("armed", "pausedUntil", "activeHours", "autoRestart",
              "otaChannel", "autoCheck")


def save_run(state):
    """Save from a long run (check, download): the keys a person sets
    (arm, pause, active hours) may have changed meanwhile, the file wins."""
    with locked():
        disk = load()
        for key in OWNER_KEYS:
            setattr(state, key, getattr(disk, key))
        if state.pausedUntil and not is_paused(state):
            state.pausedUntil = 0          # the pause is over
        if disk.armed and disk.phase == "armed":
            state.phase = "armed"
        elif is_paused(state) and state.phase not in ("error",):
            state.phase = "paused"
        save(state)


def load(path=None):
    path = path or STATE
    try:
        with open(path) as f:
            return from_json(json.load(f))
    except (OSError, ValueError, TypeError):
        return State()


def set_error(state, code, detail=""):
    state.phase = "error"
    state.waitReason = ""
    state.error = {"code": code if code in ERROR_CODES else "unknown",
                   "detail": (detail or "")[-300:]}


# --- reading apt ------------------------------------------------------------

_INST = re.compile(r"^Inst (\S+)(?: \[([^\]]*)\])? \((\S+) (.*?)(?: \[[^\]]*\])?\)")


def classify(name, origins):
    """kernel, driver, security, app or system, for the history and Settings."""
    base = name.split(":", 1)[0]
    # rift-kernel only points at a kernel: counted once, with that kernel
    if re.match(r"^linux-(image|modules|headers|generic|signed|rift)", base):
        return "kernel"
    if re.match(r"^(nvidia-|libnvidia-|linux-firmware|firmware-|intel-microcode|amd64-microcode)", base):
        return "driver"
    if any(o.endswith("-security") for o in origins):
        return "security"
    if origins and not any(o.split(":", 1)[0] in ("Ubuntu", "Rift") for o in origins):
        return "app"
    return "system"


def _kernel_key(name):
    m = _RIFT_IMAGE.match(name)
    return tuple(int(n) for n in re.findall(r"\d+", name[len("linux-image-"):])) if m else None


def kernel_followups(images, headers, available):
    """The newer Rift kernel to install with the upgrade: [] when this PC
    has none, or already has the newest. Its headers come too when the
    ones of the kernel in use are there (DKMS builds against them)."""
    mine = [n for n in images if _kernel_key(n)]
    if not mine:
        return []
    newest = max(_kernel_key(n) for n in mine)
    newer = [n for n in available if _kernel_key(n) and _kernel_key(n) > newest and n not in images]
    if not newer:
        return []
    image = max(newer, key=_kernel_key)
    out = [image]
    header = "linux-headers-" + image[len("linux-image-"):]
    if any(h.startswith("linux-headers-") and h.endswith("-rift") for h in headers) and header in available:
        out.append(header)
    return out


def _installed(pattern):
    rc, out, _ = run(["dpkg-query", "-W", "-f", "${Package} ${Status}\n", pattern])
    if rc != 0:
        return []
    return [line.split()[0] for line in out.splitlines() if line.endswith(" installed")]


def rift_kernel_followups():
    """kernel_followups() for this PC, from dpkg and the apt indexes."""
    if not FOLLOW_RIFT_KERNEL:
        return []
    # once linux-rift is published, kernel updates come through it, and
    # rift-kernel-setup installs it only after the key that signs it is in:
    # by name, the kernel of the 1.0 release would go in on a PC of the
    # beta, signed with a key it does not have yet
    if run(["apt-cache", "show", "linux-rift"])[0] == 0:
        return []
    images = _installed("linux-image-*-rift")
    if not images:
        return []
    available = []
    for prefix in ("linux-image-", "linux-headers-"):
        rc, out, _ = run(["apt-cache", "pkgnames", prefix])
        if rc == 0:
            available += [n for n in out.split() if n.endswith("-rift")]
    followups = kernel_followups(images, _installed("linux-headers-*-rift"), available)
    # one that cannot install (not all published yet) would fail the whole
    # upgrade: it waits for the next check instead
    if followups and run(["apt-get", "-s", *APT_OPTS, "install", *followups])[0] != 0:
        log(f"rift-update: {' '.join(followups)} cannot install yet, it waits")
        return []
    return followups


def upgrade_args(extra=None):
    """`upgrade --with-new-pkgs`, and the newer Rift kernel when there is one."""
    return [*UPGRADE, *(rift_kernel_followups() if extra is None else extra)]


def settle_rift_kernels(followups):
    """A kernel named on the command line is marked as asked for, and would
    never be removed. Marked automatic, the Rift kernels follow apt's kernel
    rule (the one in use and the newest two stay) and unattended-upgrades
    takes the older ones away."""
    if not followups:
        return
    mine = _installed("linux-image-*-rift") + _installed("linux-headers-*-rift")
    if mine:
        run(["apt-mark", "auto", *mine])


def parse_simulation(output):
    """Pending packages from `apt-get -s upgrade` ("Inst name [old] (new origins [arch])")."""
    pending = []
    for line in output.splitlines():
        m = _INST.match(line)
        if not m:
            continue
        name, old, new, origin_text = m.group(1), m.group(2) or "", m.group(3), m.group(4)
        origins = [o.strip() for o in origin_text.split(",") if o.strip()]
        security = [o for o in origins if o.endswith("-security")]
        pending.append({"name": name, "from": old, "to": new,
                        "origin": (security or origins or [""])[0],
                        "kind": classify(name, origins)})
    return pending


def parse_print_uris(output):
    """Bytes still to download, from `apt-get --print-uris -qq`."""
    total = 0
    for line in output.splitlines():
        parts = line.split()
        if len(parts) >= 3 and parts[0].startswith("'"):
            try:
                total += int(parts[2])
            except ValueError:
                pass
    return total


_STATUS = re.compile(r"^(dlstatus|pmstatus|pmerror|pmconffile|media-change):(.*?):(\d+(?:\.\d+)?):(.*)$")


def parse_status(line):
    """(kind, item, percent, message) of an APT::Status-Fd line, or None."""
    m = _STATUS.match(line.rstrip("\n"))
    if not m:
        return None
    return m.group(1), m.group(2), float(m.group(3)), m.group(4)


def classify_error(text):
    """A plain-words code for what apt printed when it failed."""
    t = text or ""
    if re.search(r"No space left on device|don't have enough free space", t):
        return "no-space"
    if re.search(r"Temporary failure resolving|Could not resolve|Network is unreachable|"
                 r"Could not connect|Connection timed out|No route to host", t):
        return "no-internet"
    if re.search(r"Failed to fetch|Hash Sum mismatch|404\s+Not Found|50\d |"
                 r"Some index files failed|Release file .* is not valid|"
                 r"is not signed|GPG error|NO_PUBKEY|"
                 # any of apt's five "The repository '...'" refusals: the
                 # servers did not give us something we could use, which is
                 # what "server" says. "Something went wrong" says nothing.
                 r"The repository '", t):
        return "server"
    if re.search(r"unmet dependencies|held broken packages|Unable to correct problems", t):
        return "broken"
    return "unknown"


# Which repositories apt has, and which ones it could not read.
#
# Measured on apt 3.0.3: a name that does not resolve is a W: and apt exits 0,
# while a 404 or a signature that does not check is an E: and apt exits 100.
# So the exit code alone cannot tell "our archive is down, Ubuntu is fine"
# from "this machine reached nothing at all" -- and those two need opposite
# answers. apt does name every repository it failed on, so we read that.
_FETCH_FAILED = re.compile(r"^[WE]: (?:Failed to fetch|GPG error:)\s+(\S+)(.*)$", re.M)
# EVERY "The repository '...'" message, not only the one about a missing
# signature. apt 3.0.3 has five, and reading only "is not signed" left four
# of them nameless -- which made the whole check an error and threw away the
# Ubuntu security updates apt HAD read. The list and the one-line command
# that re-derives it from libapt are in tests/test_sources.py#REPO_MESSAGES.
_REPO_REFUSED = re.compile(r"^[WE]: The repository '(\S+)[^']*'\s+(.*)$", re.M)
_RELEASE_BAD = re.compile(r"^[WE]: Release file for (\S+) (is not valid.*|is expired.*)$", re.M)
_REPO_PATTERNS = (_FETCH_FAILED, _REPO_REFUSED, _RELEASE_BAD)


def source_problem(reason):
    """A plain-words code for why apt could not read one repository."""
    r = reason or ""
    if re.search(r"Could not resolve|Temporary failure resolving|Could not connect|"
                 r"Network is unreachable|Connection (?:timed out|failed|refused)|"
                 r"No route to host|Unable to connect", r):
        return "offline"
    # "does not have a Release file" is the server answering with nothing at
    # all -- the unpublished archive every beta tester meets. It has to be
    # caught HERE: the "invalid" test below looks for "Release file" and would
    # otherwise swallow it and call a missing archive a damaged one.
    if re.search(r"40[34]\b|Not Found|File not found|"
                 r"(?:does not have|no longer has) a Release file", r):
        return "missing"
    # a repository that STOPS being signed is the shape of a downgrade attack,
    # and an index that offers only weak checksums was refused by apt for
    # security reasons: both are "what it served could not be trusted"
    if re.search(r"is not signed|no longer signed|weak security information|"
                 r"NO_PUBKEY|EXPKEYSIG|KEYEXPIRED|public key is not available|"
                 r"signature|keyring", r):
        return "unsigned"
    if re.search(r"Hash Sum mismatch|Size mismatch|is not valid|isn't valid|"
                 r"is expired|Release file", r):
        return "invalid"
    return "unknown"


def configured_sources():
    """The repository URIs apt is configured with, asked of apt itself.

    Never read from sources.list by hand: deb822 .sources files, per-entry
    options and mirror+file: each have their own spelling, and apt already
    knows them all. It answers from the configuration alone, so it still
    answers when every download has just failed.
    """
    rc, out, _ = run(["apt-get", "indextargets", "--no-release-info"], timeout=120)
    if rc != 0:
        return []
    uris = []
    for line in out.splitlines():
        if line.startswith("Repo-URI:"):
            uri = line.split(":", 1)[1].strip().rstrip("/")
            if uri and uri not in uris:
                uris.append(uri)
    return uris


def any_source_failed(text):
    """True when apt named a repository it could not read, whichever it was.

    Needed when apt could not tell us which repositories it has: we cannot
    count them then, but we can still tell "something failed" apart from
    "everything was read".
    """
    return any(p.search(text or "") for p in _REPO_PATTERNS)


def parse_failed_sources(text, configured):
    """[{"uri", "problem"}] for each configured repository apt could not read.

    Only the W:/E: lines are read, never the `Err:` lines of the progress:
    with mirror+file: those name the mirror apt happened to pick
    (https://dl.rift.example/apt), which is not a configured repository,
    while the W: line names the one that is
    (mirror+file:/etc/apt/mirrors/rift.list). Reading the Err: lines would
    match nothing at all, for ever, without a word.
    """
    found = {}
    for pattern in _REPO_PATTERNS:
        for uri, reason in pattern.findall(text or ""):
            # the longest configured URI that this failure belongs to
            owner = max((c for c in configured if uri == c or uri.startswith(c + "/")),
                        key=len, default=None)
            if owner is None:
                continue
            problem = source_problem(reason)
            if owner not in found or (found[owner] == "unknown" and problem != "unknown"):
                found[owner] = problem
    return [{"uri": c, "problem": found[c]} for c in configured if c in found]


# --- the Rift archive: is its address and its key coherent? -----------------
#
# Neither the address nor the key is chosen here. The source file and the
# keyring ship with rift-archive-keyring, and the signing key belongs to the
# owner. What this client owns is the one question it is placed to ask, four
# times a day, on every PC: does the installed configuration hang together?
#
# It matters because the three ways of getting it wrong -- an address with no
# key, a key with no address, a key the archive is not signed with -- all end
# as one quiet "unsigned" line and a beta that never receives a fix. Measured
# on apt 3.0.3: all three print "The repository '...' is not signed", exit
# 100, and nothing else.
ARCHIVE_SOURCE = "/etc/apt/sources.list.d/rift.sources"
ARCHIVE_MIRRORS = "/etc/apt/mirrors/rift.list"

# ⏳ PROVISIONAL, and empty on purpose: the key that will sign the archive
# does not exist yet -- the owner makes it and keeps it. The day it does,
# its 40-hex fingerprint goes HERE, on this one line, and nothing else in
# this repository has to change: archive_problems() then refuses any keyring
# that does not carry it. While it is empty nothing is pinned, so a swapped
# keyring is invisible -- which is why release mode refuses an empty pin and
# no image can ship without this line filled in.
ARCHIVE_FINGERPRINTS = ()

ARCHIVE_PROBLEMS = ("no-source", "no-address", "insecure-address", "no-key",
                    "key-missing", "key-unreadable", "bad-fingerprint",
                    "wrong-key", "key-not-pinned", "provisional-address")

# Hosts that only ever stand in for the real one. A beta that updates from
# any of these updates from nowhere, and says nothing.
_PROVISIONAL_HOST = re.compile(
    r"^(?:localhost$|[\d.]+$|\[?[0-9a-fA-F:]+\]?$)|"
    r"\.(?:example|invalid|test|localhost|local)$", re.I)


def parse_deb822(text):
    """{field: value} of a one-stanza deb822 file, field names lowercased."""
    out = {}
    for line in (text or "").splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if ":" not in line:
            continue
        name, value = line.split(":", 1)
        out[name.strip().lower()] = value.strip()
    return out


def archive_config(source=None, mirrors=None):
    """What is installed for the Rift archive, read and nothing more.

    `mirrors` overrides where the mirror list is read from; left out, it is
    the path inside the `mirror+file:` URI, which is what apt itself uses.
    """
    source = source or ARCHIVE_SOURCE
    try:
        with open(source) as f:
            fields = parse_deb822(f.read())
    except OSError:
        return {"source": source, "exists": False, "uris": [], "keyring": "", "mirrors": []}
    uris = fields.get("uris", "").split()
    keyring = fields.get("signed-by", "").strip()
    through_list = [u for u in uris if u.startswith("mirror+file:")]
    found = []
    if through_list or mirrors:
        path = mirrors or through_list[0].split(":", 1)[1]
        try:
            with open(path) as f:
                for line in f:
                    line = line.split("#", 1)[0].strip()
                    if line:
                        found.append(line.split()[0])
        except OSError:
            found = []
    else:
        found = list(uris)
    return {"source": source, "exists": True, "uris": uris,
            "keyring": keyring, "mirrors": found}


def well_formed_fingerprint(value):
    """A full 40-hex OpenPGP v4 fingerprint, spaces as gpg prints them allowed.

    Nothing shorter: a short key id can be collided on, and apt pins by the
    keyring file anyway -- this pin exists to notice a keyring that was
    swapped, so half of one would notice half a swap.
    """
    if not isinstance(value, str):
        return False
    return bool(re.fullmatch(r"[0-9a-fA-F]{40}", value.replace(" ", "")))


def keyring_fingerprints(path):
    """The fingerprints of the PRIMARY keys a keyring holds.

    All of them, not the first: a key rotation puts the old key and the new
    one in one keyring so that neither the PCs that have updated nor the ones
    that have not are locked out. Reading only the first would report
    "wrong-key" against a perfectly good keyring the day the pin moves.

    Subkeys are skipped: an `fpr:` record belongs to the `pub:` or `sub:`
    above it, and a subkey is not what the archive is pinned to.

    [] when the file holds no key -- which includes a file that is not there
    at all -- and None when the question could not be ASKED. None is never a
    pass: archive_notes() says so.

    🚨 `rc != 0` used to mean [], and that broke the distinction this very
    docstring draws. gpg exits 2 both for "that file holds no key" and for
    "I could not start", so a gpg that never ran was reported as a keyring
    that holds no key -- and "no key" is an ANSWER about the archive, while
    "could not ask" is not. Measured 2026-11-07, and it is easy to reach:
    with GNUPGHOME naming a directory that does not exist, gpg refuses even
    `--show-keys`, which reads nothing but the file it is handed:

        gpg: Fatal: /nope: directory does not exist!      rc=2, no output

    So the two failures are told apart by what gpg blames, and the split is
    a whitelist: a message about the FILE gives [], anything else gives None.
    Anything unrecognised is therefore "could not ask", which is the safe
    side -- the opposite default is what made this lie.
    """
    if not shutil.which("gpg"):
        return None
    rc, out, err = run(["gpg", "--batch", "--with-colons", "--show-keys", path], timeout=30)
    if rc != 0:
        # measured messages: "no valid OpenPGP data found." for an empty or
        # malformed file, "can't open '<path>': No such file or directory"
        # for one that is not there. Both are answers about the file.
        if "no valid OpenPGP data" in err or "can't open" in err:
            return []
        last = err.strip().splitlines()[-1] if err.strip() else "(gpg said nothing)"
        log(f"rift-update: gpg could not read the keyring {path}: rc={rc} {last}")
        return None
    found, primary = [], False
    for line in out.splitlines():
        if line.startswith(("pub:", "sub:")):
            primary = line.startswith("pub:")
        elif line.startswith("fpr:") and primary:
            parts = line.split(":")
            if len(parts) > 9 and parts[9]:
                found.append(parts[9])
    return found


def _archive_findings(cfg, pinned=None, release=False):
    """(problems, notes). A note is something that could not be checked."""
    pinned = ARCHIVE_FINGERPRINTS if pinned is None else pinned
    problems, notes = [], []
    if not cfg.get("exists"):
        return ["no-source"], notes
    if not cfg.get("uris") or not cfg.get("mirrors"):
        problems.append("no-address")
    for m in cfg.get("mirrors") or []:
        # anything but https is refused, not only http: an unknown scheme
        # passing in silence is how every other hole in this file got in
        if not re.match(r"(?:\w+\+)?https://", m):
            problems.append("insecure-address")
        host = re.sub(r"^\w+(?:\+\w+)?://", "", m).split("/")[0].split("@")[-1]
        if _PROVISIONAL_HOST.search(host.rsplit(":", 1)[0] if host.count(":") == 1 else host):
            (problems if release else notes).append("provisional-address")
    keyring = cfg.get("keyring") or ""
    if not keyring:
        problems.append("no-key")
    elif not os.path.exists(keyring):
        problems.append("key-missing")
    elif not os.path.getsize(keyring):
        problems.append("key-unreadable")
    bad_pin = [f for f in pinned if not well_formed_fingerprint(f)]
    if bad_pin:
        problems.append("bad-fingerprint")
    elif not pinned:
        # nothing is pinned, so nothing here can notice a swapped keyring
        (problems if release else notes).append("key-not-pinned")
    elif keyring and os.path.exists(keyring) and os.path.getsize(keyring):
        held = keyring_fingerprints(keyring)
        if held is None:
            notes.append("key-not-read")
            if release:
                problems.append("key-not-pinned")
        elif not held:
            problems.append("key-unreadable")
        elif not any(h.replace(" ", "").lower() in
                     {f.replace(" ", "").lower() for f in pinned} for h in held):
            problems.append("wrong-key")
    seen = []
    for p in problems:
        if p not in seen:
            seen.append(p)
    return seen, sorted(set(notes))


def archive_problems(cfg, pinned=None, release=False):
    """Why the installed archive configuration cannot work; [] when it can."""
    return _archive_findings(cfg, pinned, release)[0]


def archive_notes(cfg, pinned=None, release=False):
    """What could NOT be checked. Never counted as a pass, never a failure
    on a PC -- apt verifies the signature itself whatever we managed to ask."""
    return _archive_findings(cfg, pinned, release)[1]


# Rift Insider: the update channel. Stable is the archive's own suite in
# rift.sources, a conffile of rift-archive-keyring that this file never
# writes. Each Insider channel includes its own suite and all less experimental
# Insider suites, using the same mirrors and key. apt then takes the newest
# version of each package across those suites and Stable, so leaving a channel
# never downgrades anything: what came from it stays until Stable catches up.
INSIDER_SOURCE = "/etc/apt/sources.list.d/rift-insider.sources"
CHANNELS = ("stable", "public-beta", "beta", "dev")
CHANNEL_SUITES = {"public-beta": "resolute-public-beta",
                  "beta": "resolute-beta", "dev": "resolute-dev"}
_INSIDER_HEADER = "# Rift Insider channel, written by Rift Update. Change it in\n"
# a test tree may stand in for the mirrors (root only, never a setting):
# https, or a local folder given by its absolute path
_INSIDER_URI = re.compile(r"^(?:(?:mirror\+file|file):/[^\s]*|https://[^\s/]+(?:/[^\s]*)?)$")


class InsiderError(Exception):
    pass


def current_channel(source=None):
    """The channel this PC is on: stable without our file, unknown when the
    file names a suite that is not one of ours."""
    try:
        with open(source or INSIDER_SOURCE) as f:
            return _channel_from_source(f.read())
    except OSError:
        return "stable"


def _channel_from_source(text):
    suites = parse_deb822(text).get("suites", "").split()
    for channel, name in CHANNEL_SUITES.items():
        if suites and suites[0] == name:
            return channel
    return "unknown"


def insider_source_text(channel, cfg=None):
    """The apt source of a channel: its suites on the archive's mirrors."""
    if channel not in CHANNEL_SUITES:
        raise ValueError(channel)
    cfg = cfg or archive_config()
    if not cfg.get("exists") or not cfg.get("uris") or not cfg.get("keyring"):
        raise InsiderError(f"no Rift archive source in {cfg.get('source')}")
    uris, keyring = " ".join(cfg["uris"]), cfg["keyring"]
    test_uris = os.environ.get("RIFT_INSIDER_URIS")
    if test_uris is not None:
        if not _INSIDER_URI.match(test_uris):
            raise InsiderError(f"a test tree is https or an absolute folder: {test_uris!r}")
        test_key = os.environ.get("RIFT_INSIDER_KEYRING", "")
        if not (test_key.startswith("/") and os.path.isfile(test_key)
                and not re.search(r"\s", test_key)):
            raise InsiderError("a test tree needs RIFT_INSIDER_KEYRING, an existing keyring")
        uris, keyring = test_uris, test_key
    suites = " ".join(CHANNEL_SUITES[name]
                      for name in reversed(CHANNELS[1:CHANNELS.index(channel) + 1]))
    return (_INSIDER_HEADER +
            "# Settings > Rift Update > Rift Insider (or: rift-update channel set stable).\n"
            f"Types: deb\nURIs: {uris}\nSuites: {suites}\n"
            "Components: main\nArchitectures: amd64\n"
            f"Signed-By: {keyring}\n")


def set_channel(channel, source=None):
    """Moves this PC to `channel`; returns the one it was on."""
    if channel not in CHANNELS:
        raise ValueError(channel)
    path = source or INSIDER_SOURCE
    before = current_channel(path)
    if channel == "stable":
        try:
            os.unlink(path)
        except FileNotFoundError:
            pass
        return before
    _write_insider_source(path, insider_source_text(channel))
    return before


def _write_insider_source(path, text):
    directory = os.path.dirname(path)
    fd, tmp = tempfile.mkstemp(dir=directory, prefix=".rift-insider-")
    try:
        with os.fdopen(fd, "w") as f:
            f.write(text)
        os.chmod(tmp, 0o644)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _refresh_insider_source():
    path = INSIDER_SOURCE
    try:
        if os.path.islink(path):
            return
        try:
            with open(path) as f:
                existing = f.read()
        except FileNotFoundError:
            return
        if not existing.startswith(_INSIDER_HEADER):
            return
        channel = _channel_from_source(existing)
        if channel in CHANNEL_SUITES:
            text = insider_source_text(channel)
            if existing != text:
                _write_insider_source(path, text)
    except (OSError, UnicodeError, InsiderError) as exc:
        log(f"rift-update: could not refresh {path}: {exc}")


LEAVE_NOTE = ("Back on Stable. Nothing is downgraded: the newer versions you got stay "
              "until Stable catches up, and they keep getting their fixes from Stable then.")


def channel_command(args):
    """`rift-update channel [status]` for anyone, `channel set NAME` as root."""
    if args in ([], ["status"]):
        channel = current_channel()
        print(json.dumps({"channel": channel, "suite": CHANNEL_SUITES.get(channel, ""),
                          "channels": list(CHANNELS), "source": INSIDER_SOURCE}, indent=2))
        return 0
    if len(args) not in (2, 3) or args[0] != "set" or args[1] not in CHANNELS \
            or args[2:] not in ([], ["--no-check"]):
        print("rift-update: channel [status] | channel set "
              + "|".join(CHANNELS) + " [--no-check]", file=sys.stderr)
        return 2
    if os.geteuid() != 0:
        print("rift-update: needs root", file=sys.stderr)
        return 1
    try:
        before = set_channel(args[1])
    except InsiderError as e:
        print(f"rift-update: {e}", file=sys.stderr)
        return 1
    log(f"rift-update: update channel {before} -> {args[1]}")
    if args[1] == "stable" and before != "stable":
        print(LEAVE_NOTE)
    if args[2:] != ["--no-check"]:
        # a new channel is a new set of updates: look for them now, as a
        # person asked (check-now)
        try:
            os.makedirs(os.path.dirname(CHECK_ASKED), exist_ok=True)
            with open(CHECK_ASKED, "w") as f:
                f.write(f"{time.time():.0f}\n")
        except OSError:
            pass
        run(["systemctl", "start", "--no-block", "rift-update.service"], timeout=60)
    return 0


def is_lock_error(text):
    return bool(re.search(r"Could not get lock|Unable to acquire the dpkg frontend lock|"
                          r"is held by process", text or ""))


def ready_key(pending, firmware):
    """Changes whenever the set of updates changes."""
    items = sorted(f"{p['name']}={p['to']}" +
                   (f"@{p.get('sha256', '')[:16]}" if p.get("ota") else "")
                   for p in pending)
    items += sorted(f"fw:{f['deviceId']}={f['to']}" for f in firmware)
    return hashlib.sha1("\n".join(items).encode()).hexdigest()[:12] if items else ""


# --- the machine ------------------------------------------------------------

def battery_level(root="/sys/class/power_supply"):
    """(on_ac, lowest battery percent or None) from sysfs."""
    on_ac, levels = False, []
    try:
        entries = os.listdir(root)
    except OSError:
        return True, None
    for name in entries:
        base = os.path.join(root, name)
        try:
            kind = open(os.path.join(base, "type")).read().strip()
        except OSError:
            continue
        if kind == "Mains":
            try:
                on_ac = on_ac or open(os.path.join(base, "online")).read().strip() == "1"
            except OSError:
                pass
        elif kind == "Battery":
            # a wireless mouse, keyboard, headset or controller reports its own
            # battery (scope "Device"): only the PC's battery counts, or a
            # desktop with a low mouse waited for a charger it does not have
            try:
                if open(os.path.join(base, "scope")).read().strip().lower() == "device":
                    continue
            except OSError:
                pass
            try:
                levels.append(int(open(os.path.join(base, "capacity")).read().strip()))
            except (OSError, ValueError):
                pass
    if not levels:
        return True, None          # a desktop: always on mains
    return on_ac, min(levels)


def why_wait(on_ac, battery, metered, gaming):
    """The reason not to download now, or "" when it is a good moment."""
    if gaming:
        return "game"
    if metered:
        return "metered"
    if not on_ac and battery is not None and battery < MIN_BATTERY:
        return "battery"
    return ""


def is_metered():
    try:
        out = subprocess.run(["nmcli", "-t", "-f", "GENERAL.METERED", "device", "show"],
                             capture_output=True, text=True, timeout=10).stdout
    except (OSError, subprocess.TimeoutExpired):
        return False
    return any(line.split(":", 1)[-1].startswith("yes") for line in out.splitlines())


def is_gaming(flag=None, sessions=None):
    """A game is running if Game mode is on in someone's sign-in, or GameMode
    says so. This runs as root: gamemoded -s here only sees root's bus."""
    if os.path.exists(flag or GAME_FLAG) or glob.glob(sessions or GAME_SESSIONS):
        return True
    try:
        out = subprocess.run(["gamemoded", "-s"], capture_output=True, text=True,
                             timeout=5).stdout
    except (OSError, subprocess.TimeoutExpired):
        return False
    return "is active" in out


def wait_out_game(sleep=time.sleep):
    """The timer's regular look waits while a game runs: reading the lists
    takes seconds of processor and disk, a run of stutters in a game.
    False when the game is still on after GAME_WAIT_MAX (the next look
    comes with the timer). "Check for updates" pressed meanwhile ends the
    wait: a person is watching."""
    waited = 0
    while is_gaming() and not os.path.exists(CHECK_ASKED):
        if waited >= GAME_WAIT_MAX:
            return False
        sleep(GAME_WAIT_STEP)
        waited += GAME_WAIT_STEP
    return True


def free_bytes(path):
    try:
        st = os.statvfs(path)
    except OSError:
        return None
    return st.f_bavail * st.f_frsize


# --- running tools ----------------------------------------------------------

def run(cmd, timeout=3600):
    """(returncode, stdout, stderr) of a command; 127 when it is missing."""
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                           env={**os.environ, **APT_ENV})
    except FileNotFoundError as e:
        return 127, "", str(e)
    except subprocess.TimeoutExpired:
        return 124, "", "timed out"
    return p.returncode, p.stdout, p.stderr


def run_with_status(cmd, on_status, timeout=7200, keep=40):
    """Run an apt command with APT::Status-Fd on a pipe; on_status(kind, item, percent, msg)
    for every status line. Returns (returncode, the last `keep` lines of output,
    all of it with keep=None)."""
    r, w = os.pipe()
    full = cmd[:1] + ["-o", f"APT::Status-Fd={w}"] + cmd[1:]
    try:
        p = subprocess.Popen(full, pass_fds=(w,), stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                             env={**os.environ, **APT_ENV})
    except OSError as e:
        os.close(r)
        os.close(w)
        return 127, str(e)
    os.close(w)
    tail = []
    # held while a line is handed over; once apt is done nothing more is:
    # a late line put an old percentage back on the boot screen
    handing, done = threading.Lock(), []

    def drain():
        for raw in p.stdout:
            tail.append(raw.decode(errors="replace"))
            if keep:
                del tail[:-keep]

    def follow():
        # a daemon started by a maintainer script may keep the pipe open,
        # so the end of the process decides, not the end of the pipe
        with os.fdopen(r, errors="replace") as status:
            for line in status:
                parsed = parse_status(line)
                with handing:
                    if done:
                        return
                    if parsed:
                        on_status(*parsed)
    out_thread = threading.Thread(target=drain, daemon=True)
    status_thread = threading.Thread(target=follow, daemon=True)
    out_thread.start()
    status_thread.start()
    try:
        rc = p.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        p.kill()
        rc = p.wait()
    # what apt wrote before it ended still counts, if it is read in time
    status_thread.join(2)
    with handing:
        done.append(True)
    out_thread.join(5)
    return rc, "".join(tail)


def plymouth(*args):
    try:
        subprocess.run(["plymouth", *args], capture_output=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        pass


def plymouth_running():
    """The boot screen is up. Not on level 1 of the graphics ladder
    (plymouth.enable=0), nor when plymouthd died."""
    try:
        return subprocess.run(["plymouth", "--ping"], capture_output=True,
                              timeout=10).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


# Steps that hold apt's number for minutes: the start-up image rebuilt for
# each kernel, a driver built for it, the boot menu written again.
_SLOW_ITEM = re.compile(r"^(initramfs-tools|linux-(image|headers|modules|signed)|rift-kernel|"
                        r"[\w.+-]*dkms|grub|shim-signed|rift-system)")


def slow_item(item):
    return bool(_SLOW_ITEM.match((item or "").split(":", 1)[0]))


# the console of the start-up, when there is no boot screen to draw on
TEXT_TTY = "/dev/tty1"
LOCALE_FILES = ("/etc/default/locale", "/etc/locale.conf")
TEXT_WORDS = {
    "en": {"updates": "Working on updates  {n}%", "note": "Don't turn off your PC",
           "slow": "Preparing the new version of the system. This can take a few minutes."},
    "fr": {"updates": "Mise à jour en cours  {n}%", "note": "N'éteignez pas votre PC",
           "slow": "Préparation de la nouvelle version du système. "
                   "Cela peut prendre quelques minutes."},
    "es": {"updates": "Trabajando en las actualizaciones  {n}%", "note": "No apagues el PC",
           "slow": "Preparando la nueva versión del sistema. Esto puede tardar unos minutos."},
    "de": {"updates": "Updates werden bearbeitet  {n}%", "note": "Schalten Sie den PC nicht aus",
           "slow": "Die neue Version des Systems wird vorbereitet. Dies kann einige Minuten dauern."},
    "pt": {"updates": "Trabalhando nas atualizações  {n}%", "note": "Não desligue o PC",
           "slow": "Preparando a nova versão do sistema. Isso pode levar alguns minutos."},
    "it": {"updates": "Aggiornamenti in corso  {n}%", "note": "Non spegnere il PC",
           "slow": "Preparazione della nuova versione del sistema. Può richiedere qualche minuto."},
}


def system_language(files=None):
    for path in files or LOCALE_FILES:
        try:
            with open(path) as f:
                for line in f:
                    m = re.match(r'\s*LANG\s*=\s*"?([a-z]{2})', line)
                    if m:
                        return m.group(1) if m.group(1) in TEXT_WORDS else "en"
        except OSError:
            continue
    return "en"


class OfflineScreen:
    """What the install at start-up shows: the boot screen's words through
    plymouth, or the same words on the console when there is no boot screen
    (level 1 of the graphics ladder): a quiet start with the cursor off left
    the console blank for the whole install."""

    def __init__(self):
        self.text = not plymouth_running()
        self.words = TEXT_WORDS[system_language()] if self.text else None
        self.percent = 0
        self.slow = False

    def progress(self, pct):
        self.percent = int(pct)
        plymouth("system-update", f"--progress={self.percent}")
        self.draw()

    def item(self, item):
        self.set_slow(slow_item(item))

    def set_slow(self, on):
        if on == self.slow:
            return
        self.slow = on
        plymouth("display-message", "--text=rift:slow-step" if on else "--text=rift:slow-step-done")
        self.draw()

    def draw(self):
        if not self.text:
            return
        w = self.words
        body = "\033[H\033[2J\n\n    " + w["updates"].format(n=self.percent) + "\n\n    " \
            + (w["slow"] if self.slow else w["note"]) + "\n"
        try:
            with open(TEXT_TTY, "a") as f:     # a tty: "a" or "w" alike
                f.write(body)
        except OSError:
            pass                    # never in the way of the install


# --- the switch to the Rift kernel (Rift OS 1.0) ---------------------------

KERNEL_SETUP = "/usr/libexec/rift-kernel-setup"
# starts that tried the switch: three, then it is left to Settings
KERNEL_SWITCH_TRIES = "/var/lib/rift-update/kernel-switch-tries"
MAX_KERNEL_SWITCH_TRIES = 3
# how long the code stays up for a key before the start goes on
KERNEL_KEY_WAIT = 120
KERNEL_WORDS = {
    "en": {
        "code": "\n\n    Rift OS 1.0: one last step, the Rift kernel\n\n"
                "    Your code:   {code}\n\n"
                "    After the restart, a blue screen shows for 10 seconds:\n"
                "      1. Press any key.\n"
                "      2. Choose \"Enroll MOK\", then \"Continue\", then \"Yes\".\n"
                "      3. Type the code above and press Enter.\n"
                "      4. Choose \"Reboot\".\n\n"
                "    If you miss it, nothing breaks: Rift starts as usual.\n\n"
                "    Press any key to restart now.\n"
                "    Without a key, Rift goes on in {minutes} minutes and asks again at the next start.\n",
        "installed": "\n\n    Rift OS 1.0: switching to the Rift kernel.\n\n    Restarting...\n",
    },
    "fr": {
        "code": "\n\n    Rift OS 1.0 : une dernière étape, le noyau Rift\n\n"
                "    Votre code :   {code}\n\n"
                "    Après le redémarrage, un écran bleu s'affiche 10 secondes :\n"
                "      1. Appuyez sur une touche.\n"
                "      2. Choisissez « Enroll MOK », puis « Continue », puis « Yes ».\n"
                "      3. Tapez le code ci-dessus et appuyez sur Entrée.\n"
                "      4. Choisissez « Reboot ».\n\n"
                "    Si vous le manquez, rien ne casse : Rift démarre normalement.\n\n"
                "    Appuyez sur une touche pour redémarrer maintenant.\n"
                "    Sans touche, Rift continue dans {minutes} minutes et vous le redemandera au prochain démarrage.\n",
        "installed": "\n\n    Rift OS 1.0 : passage au noyau Rift.\n\n    Redémarrage...\n",
    },
    "es": {
        "code": "\n\n    Rift OS 1.0: un último paso, el kernel de Rift\n\n"
                "    Tu código:   {code}\n\n"
                "    Después del reinicio, se muestra una pantalla azul durante 10 segundos:\n"
                "      1. Presiona cualquier tecla.\n"
                "      2. Elige \"Enroll MOK\", luego \"Continue\" y luego \"Yes\".\n"
                "      3. Escribe el código de arriba y presiona Entrar.\n"
                "      4. Elige \"Reboot\".\n\n"
                "    Si te lo pierdes, no se rompe nada: Rift se inicia como siempre.\n\n"
                "    Presiona cualquier tecla para reiniciar ahora.\n"
                "    Sin tecla, Rift continúa en {minutes} minutos y te lo vuelve a pedir en el próximo inicio.\n",
        "installed": "\n\n    Rift OS 1.0: cambiando al kernel de Rift.\n\n    Reiniciando...\n",
    },
    "de": {
        "code": "\n\n    Rift OS 1.0: ein letzter Schritt, der Rift-Kernel\n\n"
                "    Ihr Code:   {code}\n\n"
                "    Nach dem Neustart wird 10 Sekunden lang ein blauer Bildschirm angezeigt:\n"
                "      1. Drücken Sie eine beliebige Taste.\n"
                "      2. Wählen Sie \"Enroll MOK\", dann \"Continue\", dann \"Yes\".\n"
                "      3. Geben Sie den Code oben ein, und drücken Sie die Eingabetaste.\n"
                "      4. Wählen Sie \"Reboot\".\n\n"
                "    Wenn Sie ihn verpassen, geht nichts kaputt: Rift startet wie gewohnt.\n\n"
                "    Drücken Sie eine beliebige Taste, um jetzt neu zu starten.\n"
                "    Ohne Taste fährt Rift in {minutes} Minuten fort und fragt beim nächsten Start erneut.\n",
        "installed": "\n\n    Rift OS 1.0: Wechsel zum Rift-Kernel.\n\n    Neustart...\n",
    },
    "pt": {
        "code": "\n\n    Rift OS 1.0: uma última etapa, o kernel do Rift\n\n"
                "    Seu código:   {code}\n\n"
                "    Depois da reinicialização, uma tela azul aparece por 10 segundos:\n"
                "      1. Pressione qualquer tecla.\n"
                "      2. Escolha \"Enroll MOK\", depois \"Continue\" e depois \"Yes\".\n"
                "      3. Digite o código acima e pressione Enter.\n"
                "      4. Escolha \"Reboot\".\n\n"
                "    Se você perder, nada quebra: o Rift inicia como de costume.\n\n"
                "    Pressione qualquer tecla para reiniciar agora.\n"
                "    Sem tecla, o Rift continua em {minutes} minutos e pergunta de novo na próxima inicialização.\n",
        "installed": "\n\n    Rift OS 1.0: mudando para o kernel do Rift.\n\n    Reiniciando...\n",
    },
    "it": {
        "code": "\n\n    Rift OS 1.0: un ultimo passaggio, il kernel di Rift\n\n"
                "    Il tuo codice:   {code}\n\n"
                "    Dopo il riavvio, viene mostrata una schermata blu per 10 secondi:\n"
                "      1. Premi un tasto qualsiasi.\n"
                "      2. Scegli \"Enroll MOK\", poi \"Continue\", poi \"Yes\".\n"
                "      3. Digita il codice qui sopra e premi Invio.\n"
                "      4. Scegli \"Reboot\".\n\n"
                "    Se lo perdi, non si rompe nulla: Rift si avvia come al solito.\n\n"
                "    Premi un tasto qualsiasi per riavviare ora.\n"
                "    Senza tasto, Rift prosegue tra {minutes} minuti e lo chiede di nuovo al prossimo avvio.\n",
        "installed": "\n\n    Rift OS 1.0: passaggio al kernel di Rift.\n\n    Riavvio in corso...\n",
    },
}


def show_on_console(text):
    """The words on the start-up console, the boot screen gone."""
    run(["chvt", "1"], timeout=10)
    try:
        with open(TEXT_TTY, "a") as f:
            f.write("\033[H\033[2J" + text)
    except OSError:
        pass


def wait_for_key(seconds):
    """True when a key is pressed on the console within `seconds`."""
    import select
    import termios
    import tty
    try:
        fd = os.open(TEXT_TTY, os.O_RDWR | os.O_NOCTTY)
    except OSError:
        return False
    try:
        old = termios.tcgetattr(fd)
    except termios.error:
        os.close(fd)
        return False
    try:
        tty.setcbreak(fd)
        termios.tcflush(fd, termios.TCIFLUSH)       # a key pressed earlier is not an answer
        ready, _, _ = select.select([fd], [], [], seconds)
        return bool(ready)
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)
        os.close(fd)


def _kernel_switch_tries():
    try:
        with open(KERNEL_SWITCH_TRIES) as f:
            return int(f.read().strip() or 0)
    except (OSError, ValueError):
        return 0


def _count_kernel_switch_try(n):
    try:
        os.makedirs(os.path.dirname(KERNEL_SWITCH_TRIES), exist_ok=True)
        with open(KERNEL_SWITCH_TRIES, "w") as f:
            f.write(f"{n}\n")
    except OSError:
        pass


def show_kernel_installed():
    if plymouth_running():
        plymouth("display-message", "--text=rift:kernel-installed")
    else:
        plymouth("quit")
        show_on_console(KERNEL_WORDS[system_language()]["installed"])


def kernel_switch():
    """At start-up, before the sign-in screen: switch this PC to the Rift
    kernel when rift-kernel-setup says it is due. With Secure Boot on, the
    key is queued and the boot screen shows the code for the blue screen of the
    restart; a key restarts, no key withdraws the request and the start goes
    on (never a loop of restarts nobody sees). Without Secure Boot the kernel
    goes in at once and the PC restarts into its trial boot. Returns what
    happened: not-due, trial, given-up, offline, failed, code, left,
    installed."""
    if not os.path.exists(KERNEL_SETUP):
        return "not-due"
    rc, out, _ = run([KERNEL_SETUP, "switch-due"], timeout=120)
    if rc == 2 and out.strip() == "restart":
        # the kernel went in on this start (after the blue screen): its
        # trial boot is the next one, restart into it now
        show_kernel_installed()
        power("restart")
        return "trial"
    if rc != 0 or out.strip() != "yes":
        return "not-due"
    tries = _kernel_switch_tries()
    if tries >= MAX_KERNEL_SWITCH_TRIES:
        return "given-up"
    _, status, _ = run([KERNEL_SETUP, "status"], timeout=120)
    if status.strip() == "no-secure-boot" and run(["nm-online", "-q", "-t", "60"], timeout=90)[0] != 0:
        # the kernel may have to be downloaded: the next start, not a try
        log("rift-update: no network for the Rift kernel, next start")
        return "offline"
    _count_kernel_switch_try(tries + 1)
    rc, out, err = run([KERNEL_SETUP, "enroll"], timeout=1800)
    if rc != 0:
        log(f"rift-update: the switch to the Rift kernel did not start: {(out + err)[-300:]}")
        return "failed"
    code = out.strip()
    if re.fullmatch(r"[0-9]{6}", code):
        minutes = KERNEL_KEY_WAIT // 60
        splash = plymouth_running()
        if splash:
            message = f"--text=rift:kernel-code:{code}:{minutes}"
            plymouth("display-message", message)
            pressed = run(["plymouth", "watch-keystroke"], timeout=KERNEL_KEY_WAIT)[0] == 0
        else:
            plymouth("quit")
            words = KERNEL_WORDS[system_language()]
            show_on_console(words["code"].format(code=" ".join(code), minutes=minutes))
            pressed = wait_for_key(KERNEL_KEY_WAIT)
        if pressed:
            power("restart")
            return "code"
        # nobody there: no blue screen at a restart nobody watches
        run(["mokutil", "--revoke-import"], timeout=60)
        if splash:
            plymouth("hide-message", message)
            plymouth("display-message", "--text=rift:clear")
        log("rift-update: nobody pressed a key for the Rift key code, asked again next start")
        return "left"
    show_kernel_installed()
    power("restart")
    return "installed"


def power(then):
    """Restart or turn off the machine. --no-block: the reboot stops the unit
    that called it, which must be allowed to end first. False when systemd
    refused (an inhibitor, such as the one apt holds while dpkg works): the
    refusal goes to the journal instead of being lost."""
    r = subprocess.run(["systemctl", "--no-block", "poweroff" if then == "shutdown" else "reboot"],
                       capture_output=True, text=True)
    if r is not None and getattr(r, "returncode", 0) != 0:
        log(f"rift-update: the restart was refused: {(r.stderr or r.stdout or '').strip()[-300:]}")
        return False
    return True


# --- check and download -----------------------------------------------------

def update_lists(on_percent=None, timeout=3600):
    """apt-get update: (returncode, stdout, stderr). With on_percent, the
    percentage apt reports goes to it as the lists come in."""
    cmd = ["apt-get", "update", *APT_OPTS]
    if on_percent is None:
        return run(cmd, timeout=timeout)
    done = [0]

    def on_status(kind, item, percent, msg):
        # apt counts files it learns about as it goes: never go back
        if kind == "dlstatus" and int(percent) > done[0]:
            done[0] = min(100, int(percent))
            on_percent(done[0])
    rc, out = run_with_status(cmd, on_status, timeout=timeout, keep=None)
    return rc, out, ""


def list_updates(on_percent=None, timeout=3600):
    """(pending, broken sources, error text or "").

    `pending` is None when nothing could be worked out; `broken` is None when
    the question was never reached (so what we already knew is kept).

    One repository that cannot be read no longer stops the others: apt keeps
    and uses the indexes it does have, so Ubuntu's security updates still
    come through while our own archive is down. The authority on "can we
    work out the list" is therefore the simulation, not the index refresh.

    The one case we refuse to answer is the opposite one: when EVERY
    repository failed we know nothing, and saying "up to date" to a machine
    that reached nothing is worse than saying nothing at all.
    """
    rc, out, err = update_lists(on_percent, timeout)
    text = (out or "") + "\n" + (err or "")
    if rc != 0 and is_lock_error(text):
        return None, None, err or out        # another install: simply come back later
    configured = configured_sources()
    broken = parse_failed_sources(text, configured)
    if configured and len(broken) >= len(configured):
        return None, broken, err or out
    if rc != 0 and not broken:
        # no repository explains this: let it be seen rather than waved
        # through because the simulation happens to answer
        return None, broken, err or out
    rc, out, err = run(["apt-get", "-s", *APT_OPTS, *upgrade_args()])
    if rc != 0:
        return None, broken, err or out
    pending = parse_simulation(out)
    if not configured and not pending and any_source_failed(text):
        # apt could not even say which repositories it has, so the count
        # above could not run: finding nothing may simply mean that nothing
        # was read, and that must not come out as "up to date"
        return None, broken, text
    return pending, broken, ""


def installed_packages(names):
    """The names among `names` dpkg has installed."""
    if not names:
        return set()
    _, out, _ = run(["dpkg-query", "-W", "-f=${Package} ${db:Status-Abbrev}\n", *sorted(names)],
                    timeout=120)
    found = set()
    for line in (out or "").splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[1].startswith("ii"):
            found.add(parts[0].split(":", 1)[0])
    return found


def obsolete_plan(coming=()):
    """apt install arguments that swap out what Rift no longer uses, [] when
    there is nothing to do. `coming`: names the pending set brings in."""
    args = []
    for entry in OBSOLETE:
        have = installed_packages({entry["needs"], *entry["add"], *entry["remove"]})
        if entry["needs"] not in have and entry["needs"] not in coming:
            continue
        gone = [n for n in entry["remove"] if n in have]
        if gone and entry.get("image_only"):
            chosen = installed_by_a_person(gone)
            gone = [n for n in gone if n not in chosen]
        if gone and entry.get("rift_brought"):
            brought = brought_by_rift(gone)
            gone = [n for n in gone if n in brought]
        if gone:
            args += [n for n in entry["add"] if n not in have] + [n + "-" for n in gone]
    return args


def installed_by_a_person(names):
    """The names among `names` that apt's history shows installed or put
    back after the system was installed. A history that cannot be read
    counts as naming them all: in doubt, nothing is removed."""
    import gzip
    found = set()
    try:
        files = sorted(f for f in os.listdir(APT_HISTORY) if f.startswith("history.log"))
    except OSError:
        return set(names)
    for name in files:
        path = os.path.join(APT_HISTORY, name)
        try:
            opener = gzip.open if name.endswith(".gz") else open
            with opener(path, "rt", encoding="utf-8", errors="replace") as f:
                lines = f.read().splitlines()
        except (OSError, EOFError, ValueError):
            return set(names)
        for line in lines:
            m = _HISTORY_LINE.match(line)
            if not m:
                continue
            # "synaptic:amd64 (0.91.3), libept1.7:amd64 (1.2.2, automatic)"
            for item in re.split(r"\),\s*", m.group(2)):
                pkg = item.strip().split(" ", 1)[0].split(":", 1)[0]
                if pkg in names:
                    found.add(pkg)
    return found


def brought_by_rift(names):
    """The names among `names` that apt's history shows only coming in as
    a dependency (", automatic") of an install no person asked for (no
    Requested-By line: Rift Update runs as root on its own). One record of
    a person's install, or a history that cannot be read, keeps a name out:
    in doubt, nothing is removed."""
    import gzip
    rift, person = set(), set()
    try:
        files = sorted(f for f in os.listdir(APT_HISTORY) if f.startswith("history.log"))
    except OSError:
        return set()
    for name in files:
        path = os.path.join(APT_HISTORY, name)
        try:
            opener = gzip.open if name.endswith(".gz") else open
            with opener(path, "rt", encoding="utf-8", errors="replace") as f:
                text = f.read()
        except (OSError, EOFError, ValueError):
            return set()
        for block in re.split(r"\n\s*\n", text):
            asked = re.search(r"^Requested-By:", block, re.M) is not None
            for line in block.splitlines():
                m = _HISTORY_LINE.match(line)
                if not m:
                    continue
                for item in re.split(r"\),\s*", m.group(2)):
                    pkg = item.strip().split(" ", 1)[0].split(":", 1)[0]
                    if pkg not in names:
                        continue
                    if asked or "automatic" not in item or m.group(1) == "Reinstall":
                        person.add(pkg)
                    else:
                        rift.add(pkg)
    return rift - person


def parse_removals(output):
    """Names `apt-get -s` would remove ("Remv name [version]")."""
    return [line.split()[1].split(":", 1)[0] for line in output.splitlines()
            if line.startswith("Remv ") and len(line.split()) > 1]


def remove_obsolete():
    """Swaps out what OBSOLETE names, after the upgrade. True when there
    was something to do and it went in."""
    args = obsolete_plan()
    if not args:
        return False
    allowed = {n for e in OBSOLETE for n in e["remove"]}
    rc, out, err = run(["apt-get", "-s", *APT_OPTS, "--no-download", "install", *args])
    removals = parse_removals(out or "")
    if rc != 0 or not set(removals) <= allowed:
        log("rift-update: left the old packages alone, apt would remove more: %s"
            % " ".join(sorted(set(removals) - allowed) or [(err or out or "")[-200:]]))
        return False
    rc, out, err = run(["apt-get", *APT_OPTS, "-y", "--no-download", "install", *args])
    if rc != 0:
        log("rift-update: could not remove the old packages: %s" % (out + err)[-400:])
        return False
    return True


def clean_downloads(keep=(), archives=None):
    """Delete the downloaded packages once they are installed, the way
    apt-get clean would, but leave the ones named in `keep`: updates still
    waiting for the next start-up need their files then (--no-download).
    Under apt's own lock on the cache, so a download running in another
    apt is never touched. Returns how many files went."""
    archives = archives or ARCHIVES
    keep = {n.split(":", 1)[0] for n in keep}
    try:
        lock = open(os.path.join(archives, "lock"), "a")
    except OSError:
        return 0
    removed = 0
    with lock:
        try:
            fcntl.lockf(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            log("rift-update: the package cache is in use, it is cleaned next time")
            return 0
        for name in os.listdir(archives):
            if not name.endswith(".deb") or name.split("_", 1)[0] in keep:
                continue
            try:
                os.unlink(os.path.join(archives, name))
                removed += 1
            except OSError:
                pass
    return removed


PROC = "/proc"
OLD_WINE = "/opt/wine-stable/"


def old_wine_running():
    for pid in os.listdir(PROC):
        try:
            if pid.isdigit() and os.readlink(f"{PROC}/{pid}/exe").startswith(OLD_WINE):
                return True
        except OSError:
            pass
    return False


def swap_left_over(swap=True):
    """The swap a start-up install could not do. The 0.3 release downloaded
    the set that brought rift-wine in and knew nothing of rift-wine-compat,
    so the 0.5 install found it missing. Fetch it now; swap in use unless
    a restart is due anyway or a program of the old build still runs."""
    args = obsolete_plan()
    if not args:
        return False
    run(["apt-get", *APT_OPTS, "-y", "-d", "install", *args])
    if not swap or old_wine_running():
        return False
    return remove_obsolete()


def bytes_to_download():
    # the same options as the simulation: a phased update counted here and
    # left out there would be "still to download" forever
    rc, out, _ = run(["apt-get", "--print-uris", *APT_OPTS, "-qq", *upgrade_args()])
    return parse_print_uris(out) if rc == 0 else 0


def cached_set_plan():
    """What apt would install at start-up from what is downloaded. The
    lists may have been read again since the pending set was saved."""
    rc, out, _ = run(["apt-get", "-s", *APT_OPTS, *FROM_CACHE, *upgrade_args()])
    return parse_simulation(out) if rc == 0 else []


def cached_set(pending):
    """The entries of `pending` apt can install from what is downloaded
    (OTA entries whose staged files verified count as downloaded), None
    when apt cannot say."""
    apt = [p for p in pending if p.get("ota") is not True]
    ota = [p for p in pending if p.get("ota") is True]
    if apt or not ota:
        rc, out, _ = run(["apt-get", "-s", *APT_OPTS, *FROM_CACHE, *upgrade_args()])
        if rc != 0:
            return None
        have = {(p["name"], p["to"]) for p in parse_simulation(out)}
    else:
        have = set()
    for p in ota:
        if ota_entry_ready(p):
            have.add((p["name"], p["to"]))
    return [p for p in pending if (p["name"], p["to"]) in have]


clock = time.monotonic


class SpeedMeter:
    """Download speed and time left, written into the state as it goes.
    Averaged, so one slow second does not make the time left jump."""

    WINDOW = 1.0

    def __init__(self, state):
        self.state = state
        self.mark = None        # (time, bytes) of the last measure
        self.speed = 0.0

    def update(self, done):
        now = clock()
        if self.mark is None:
            self.mark = (now, done)
            return
        elapsed = now - self.mark[0]
        if elapsed < self.WINDOW:
            return
        rate = max(0, done - self.mark[1]) / elapsed
        self.speed = rate if not self.speed else 0.5 * self.speed + 0.5 * rate
        self.mark = (now, done)
        left = max(0, self.state.totalBytes - done)
        self.state.bytesPerSecond = int(self.speed)
        # a stalled download has no honest time left
        self.state.secondsLeft = int(round(left / self.speed)) if self.speed >= 1 else 0

    def stop(self):
        self.state.bytesPerSecond = self.state.secondsLeft = 0


def parse_fwupd(text):
    """Firmware updates from `fwupdmgr get-updates --json`."""
    try:
        data = json.loads(text)
    except ValueError:
        return []
    found = []
    for dev in data.get("Devices", []) if isinstance(data, dict) else []:
        if not isinstance(dev, dict):
            continue
        releases = dev.get("Releases") or []
        if not isinstance(releases, list) or not releases or not isinstance(releases[0], dict):
            continue
        rel = releases[0]          # fwupd lists the newest first
        size = rel.get("Size", 0)
        sums = rel.get("Checksum") or []
        sha256 = next((c.lower() for c in sums if isinstance(c, str)
                       and re.fullmatch(r"[0-9a-fA-F]{64}", c)), "")
        urls = [u for u in rel.get("Locations") or [] if isinstance(u, str)
                and u.startswith("https://")]
        flags = [f for f in (dev.get("Flags") or []) + (dev.get("Problems") or []) if isinstance(f, str)]
        found.append({"device": str(dev.get("Name", "")), "deviceId": str(dev.get("DeviceId", "")),
                      "from": str(dev.get("Version", "")), "to": str(rel.get("Version", "")),
                      "summary": str(rel.get("Summary", "")),
                      "size": size if isinstance(size, int) and not isinstance(size, bool) else 0,
                      "sha256": sha256, "location": urls[0] if urls else "",
                      "needsPower": any(f.startswith("require-ac") for f in flags)})
    return [f for f in found if f["deviceId"] and f["to"] and not firmware_current(f["from"], f["to"])]


def firmware_current(have, offered):
    """The device already runs the offered version or a newer one. fwupd
    still lists the dbx it just wrote when it cannot read its version back."""
    if have == offered:
        return True
    a, b = re.findall(r"\d+", have), re.findall(r"\d+", offered)
    if not a or not b or re.sub(r"\d+", "", have) != re.sub(r"\d+", "", offered):
        return False
    return [int(x) for x in a] >= [int(x) for x in b]


def firmware_file(fw, cache=None):
    """Where the cabinet of a firmware update is kept once downloaded."""
    return os.path.join(cache or FIRMWARE_CACHE, fw.get("sha256", "") + ".cab")


def sha256_of(path):
    h = hashlib.sha256()
    try:
        with open(path, "rb") as f:
            for block in iter(lambda: f.read(1 << 20), b""):
                h.update(block)
    except OSError:
        return ""
    return h.hexdigest()


def firmware_ready(fw, cache=None):
    """The cabinet is on disk and matches the checksum from the metadata."""
    return bool(fw.get("sha256")) and sha256_of(firmware_file(fw, cache)) == fw["sha256"]


def fetch(url, dest, limit=MAX_FIRMWARE_BYTES):
    """Download url to dest with fwupd's own downloader (the LVFS only
    serves fwupd); False on any failure."""
    work = dest + ".part"
    shutil.rmtree(work, ignore_errors=True)
    try:
        os.makedirs(work)
        try:
            p = subprocess.run(["fwupdmgr", "download", url], cwd=work, capture_output=True,
                               text=True, timeout=600)
        except (OSError, subprocess.TimeoutExpired):
            return False
        got = [os.path.join(work, f) for f in os.listdir(work)]
        if p.returncode != 0 or len(got) != 1 or os.path.getsize(got[0]) > limit:
            return False
        os.replace(got[0], dest)
        return True
    except OSError:
        return False
    finally:
        shutil.rmtree(work, ignore_errors=True)


def download_firmware(firmware, cache=None, get=None):
    """Fetch the cabinets now: the install at start-up has no network.
    Returns True when every cabinet is on disk and checked."""
    cache, get = cache or FIRMWARE_CACHE, get or fetch
    os.makedirs(cache, mode=0o755, exist_ok=True)
    keep = {os.path.basename(firmware_file(f, cache)) for f in firmware}
    for name in os.listdir(cache):
        if name not in keep:
            with contextlib.suppress(OSError):
                os.unlink(os.path.join(cache, name))
    ok = True
    for fw in firmware:
        if firmware_ready(fw, cache):
            continue
        dest = firmware_file(fw, cache)
        if not fw.get("sha256") or not fw.get("location") or not get(fw["location"], dest) \
                or not firmware_ready(fw, cache):
            with contextlib.suppress(OSError):
                os.unlink(dest)
            ok = False
    return ok


def list_firmware():
    """Firmware updates, [] when fwupd is missing, has none, or fails."""
    run(["fwupdmgr", "refresh", "--no-metadata-check"], timeout=300)
    rc, out, _ = run(["fwupdmgr", "get-updates", "--json"], timeout=300)
    return parse_fwupd(out) if rc == 0 else []   # 2: nothing to do


def settle(state, pending, firmware, cached=False):
    """Mark which updates wait for the restart. An install in use that
    already failed on this very set leaves all of it for the restart: no new
    try, and no new pair of restore points. Returns the key of the set."""
    mark_restart(pending, cached)
    key = ready_key(pending, firmware)
    if key and key == (state.lastInstall or {}).get("restartSet"):
        for p in pending:
            p["restart"] = True
    return key


# --- GitHub Releases OTA -----------------------------------------------------
# The release bundle is signed by the pinned archive key. The manifest, the
# checksum list and every .deb are verified before they are staged; a bundle
# that fails any check is refused and never touches the installed system.

OTA_MAX_API = 8 << 20


class OtaError(Exception):
    def __init__(self, code, detail="", until=0):
        super().__init__(detail or code)
        self.code = code
        self.detail = detail or ""
        self.until = int(until or 0)


def _ota_allowed_url(url):
    try:
        parts = urllib.parse.urlsplit(url)
    except (ValueError, TypeError):
        return False
    if parts.scheme == "https" and parts.netloc:
        return True
    return bool(OTA_ALLOW_HTTP and parts.scheme == "http" and parts.netloc)


def _ota_http_error(exc):
    code = getattr(exc, "code", 0)
    headers = getattr(exc, "headers", None) or {}
    try:
        body = exc.read(8192).decode("utf-8", "replace")
    except Exception:
        body = ""
    if code in (403, 429):
        retry = headers.get("Retry-After") or headers.get("retry-after")
        remaining = headers.get("X-RateLimit-Remaining") or headers.get("x-ratelimit-remaining")
        reset = headers.get("X-RateLimit-Reset") or headers.get("x-ratelimit-reset")
        limited = code == 429 or str(remaining) == "0" or "rate limit" in body.lower()
        if limited:
            now = time.time()
            until = 0
            try:
                if retry:
                    until = now + int(str(retry).strip())
                elif reset:
                    until = int(str(reset).strip())
            except ValueError:
                until = 0
            if until <= now:
                until = int(now) + 3600
            return OtaError("rate-limit", (body[:200] or "GitHub API rate limit"), until)
    if code == 404:
        return OtaError("not-found", (f"HTTP 404 {body[:200]}".strip()))
    return OtaError("server", f"HTTP {code} {body[:200]}".strip())


def _ota_request(url, headers=None, timeout=None):
    if not _ota_allowed_url(url):
        raise OtaError("invalid", f"unsafe or insecure URL: {url}")
    hdrs = {"User-Agent": "rift-update/2 (Rift OS)"}
    hdrs.update(headers or {})
    req = urllib.request.Request(url, headers=hdrs)
    context = ssl.create_default_context() if url.lower().startswith("https://") else None
    try:
        return urllib.request.urlopen(req, timeout=timeout or OTA_TIMEOUT, context=context)
    except urllib.error.HTTPError as exc:
        if exc.code == 304:
            raise OtaError("not-modified", "")
        if exc.code == 416:
            # a Range answer: let the resumable download decide whether to
            # drop the partial file and start over
            return exc
        raise _ota_http_error(exc)
    except (urllib.error.URLError, socket.timeout, TimeoutError, ssl.SSLError,
            OSError, http.client.HTTPException) as exc:
        reason = getattr(exc, "reason", exc)
        raise OtaError("offline", str(reason)[:240])


def _ota_read_response(response, limit):
    out = bytearray()
    while True:
        block = response.read(min(65536, limit + 1 - len(out)))
        if not block:
            break
        out.extend(block)
        if len(out) > limit:
            raise OtaError("invalid", "release asset is larger than allowed")
    return bytes(out)


def _ota_small_fetch(url, limit, headers=None, timeout=None):
    try:
        response = _ota_request(url, headers=headers, timeout=timeout)
    except OtaError as exc:
        if exc.code == "not-modified":
            return 304, {}, b""
        raise
    with response:
        status = getattr(response, "status", 200)
        try:
            body = _ota_read_response(response, limit)
        except (socket.timeout, TimeoutError, ssl.SSLError, OSError,
                http.client.HTTPException) as exc:
            raise OtaError("offline", f"download interrupted: {exc}")
        return status, response.headers, body


def _ota_atomic_write(path, data):
    directory = os.path.dirname(path)
    os.makedirs(directory, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=directory, prefix=".ota-")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.chmod(tmp, 0o644)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _ota_cache_dir(tag):
    return os.path.join(OTA_DIR, "cache", tag)


def _ota_releases_cache_path():
    return os.path.join(OTA_DIR, "cache", "releases.json")


def _ota_read_cached_releases():
    try:
        with open(_ota_releases_cache_path()) as f:
            data = json.load(f)
        return data if isinstance(data, list) else None
    except (OSError, ValueError, TypeError):
        return None


def _ota_semver_tuple(value, strict=False):
    text = str(value or "").strip()
    if strict and not text.startswith("v"):
        return None
    m = OTA_SEMVER.match(text)
    if not m:
        if strict:
            return None
        # VERSION_ID of a Rift release is "2.0": treat as 2.0.0
        m2 = re.match(r"^v?(\d+)\.(\d+)$", text)
        if not m2:
            return None
        major, minor, patch, pre = int(m2.group(1)), int(m2.group(2)), 0, None
    else:
        major, minor, patch, pre = int(m.group(1)), int(m.group(2)), int(m.group(3)), m.group(4)
    tokens = ()
    if pre:
        parts = []
        for part in pre.split("."):
            if not part:
                return None
            parts.append((0, int(part)) if part.isdigit() else (1, part))
        tokens = tuple(parts)
    return (major, minor, patch, 0 if pre else 1, tokens)


def _ota_version_newer(a, b):
    av, bv = _ota_semver_tuple(a), _ota_semver_tuple(b)
    if av is None or bv is None:
        return False
    return av > bv


def _ota_current_version(path=None):
    """VERSION_ID from os-release (honouring its KEY=value syntax and quotes)."""
    for candidate in (path or OTA_OS_RELEASE, "/usr/lib/os-release"):
        try:
            with open(candidate) as f:
                text = f.read()
        except OSError:
            continue
        fields = {}
        for line in text.splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            fields[key.strip().lower()] = value.strip().strip('"\'')
        value = fields.get("version_id", "")
        if value:
            return value
    return ""


def _ota_parse_checksums(text):
    sums = {}
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        m = re.match(r"^([0-9a-fA-F]{64})\s+\*?(\S.*)$", line)
        if not m:
            raise OtaError("invalid", "malformed SHA256SUMS line")
        name = m.group(2).strip()
        if not name or "/" in name or "\\" in name or name in (".", ".."):
            raise OtaError("invalid", f"unsafe file name in SHA256SUMS: {name!r}")
        digest = m.group(1).lower()
        if name in sums and sums[name] != digest:
            raise OtaError("invalid", f"duplicate SHA256SUMS entry for {name}")
        sums[name] = digest
    return sums


def _ota_sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _ota_sha256_or_none(path):
    try:
        return _ota_sha256_file(path)
    except OSError:
        return None


def _ota_verify_signature(sig_path, data_path):
    pinned = {f.replace(" ", "").upper() for f in OTA_FINGERPRINTS
              if well_formed_fingerprint(f)}
    if not pinned:
        raise OtaError("signature", "no OTA signing key is pinned")
    gpgv = shutil.which("gpgv")
    if not gpgv:
        raise OtaError("signature", "gpgv is not installed")
    if not os.path.isfile(OTA_KEYRING) or not os.path.getsize(OTA_KEYRING):
        raise OtaError("signature", "the Rift archive keyring is missing")
    try:
        result = subprocess.run(
            [gpgv, "--status-fd=1", "--keyring", OTA_KEYRING, sig_path, data_path],
            capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError) as exc:
        raise OtaError("signature", f"could not run gpgv: {exc}")
    rc, out, err = result.returncode, result.stdout, result.stderr
    if rc != 0:
        raise OtaError("signature", (err or out or "bad signature")[-240:])
    good = False
    fingerprints = set()
    for line in (out or "").splitlines():
        if line.startswith("[GNUPG:] VALIDSIG "):
            good = True
            tokens = line.split()[2:]
            for token in tokens:
                clean = token.upper()
                if re.fullmatch(r"[0-9A-F]{40}", clean):
                    fingerprints.add(clean)
        elif line.startswith("[GNUPG:] BADSIG ") or line.startswith("[GNUPG:] ERRSIG "):
            good = False
    if not good or not (fingerprints & pinned):
        raise OtaError("signature", "signed by a key that is not pinned for Rift updates")
    return True


def _ota_release_assets(release):
    assets = release.get("assets") if isinstance(release, dict) else None
    found = {}
    for asset in assets if isinstance(assets, list) else []:
        if not isinstance(asset, dict):
            continue
        name = asset.get("name")
        url = asset.get("browser_download_url")
        if isinstance(name, str) and isinstance(url, str) and name and url:
            found[name] = asset
    return found


def _ota_valid_tag(release):
    if not isinstance(release, dict) or release.get("draft") is True:
        return None
    tag = release.get("tag_name")
    if not isinstance(tag, str):
        return None
    return tag if _ota_semver_tuple(tag, strict=True) is not None else None


def _ota_select_release(releases, channel):
    best = None
    best_key = None
    for release in releases if isinstance(releases, list) else []:
        tag = _ota_valid_tag(release)
        if not tag:
            continue
        assets = _ota_release_assets(release)
        if not all(n in assets for n in (OTA_MANIFEST, OTA_CHECKSUMS, OTA_SIGNATURE)):
            continue
        key = _ota_semver_tuple(tag, strict=True)
        prerelease = bool(release.get("prerelease")) or key[3] == 0
        if channel == "stable" and prerelease:
            continue
        if channel not in OTA_CHANNELS:
            continue
        if best_key is None or key > best_key:
            best, best_key = release, key
    return best


def _ota_parse_manifest(data, release, channel, current, installed):
    tag = _ota_valid_tag(release)
    if not tag:
        raise OtaError("invalid", "release tag is not vMAJOR.MINOR.PATCH")
    if not isinstance(data, dict):
        raise OtaError("invalid", "manifest is not an object")
    if "schema" in data and data.get("schema") != 1:
        raise OtaError("invalid", "unsupported manifest schema")
    version = data.get("version")
    if not isinstance(version, str) or _ota_semver_tuple(version) is None:
        raise OtaError("invalid", "manifest version is missing or invalid")
    if tag[1:] != version:
        raise OtaError("invalid", "release tag does not match the manifest version")
    pre_release = (bool(release.get("prerelease"))
                   or _ota_semver_tuple(tag, strict=True)[3] == 0)
    expected_channel = "beta" if pre_release else "stable"
    if data.get("channel") not in OTA_CHANNELS:
        raise OtaError("invalid", "manifest channel is missing or invalid")
    if data.get("channel") != expected_channel:
        raise OtaError("invalid", "manifest channel does not match its release")
    arch = data.get("arch", data.get("architectures"))
    arches = [arch] if isinstance(arch, str) else arch
    if not isinstance(arches, list) or NATIVE_ARCH not in arches:
        raise OtaError("incompatible", f"release does not support {NATIVE_ARCH}")
    minimum = data.get("minVersion", "")
    if minimum not in ("", None):
        if not isinstance(minimum, str) or _ota_semver_tuple(minimum) is None:
            raise OtaError("invalid", "manifest minVersion is invalid")
        if current and _ota_semver_tuple(current) is not None \
                and _ota_semver_tuple(current) < _ota_semver_tuple(minimum):
            raise OtaError("incompatible", f"needs Rift OS {minimum} or newer")
    maximum = data.get("maxVersion", "")
    if maximum not in ("", None):
        if not isinstance(maximum, str) or _ota_semver_tuple(maximum) is None:
            raise OtaError("invalid", "manifest maxVersion is invalid")
        if current and _ota_semver_tuple(current) is not None \
                and _ota_semver_tuple(current) > _ota_semver_tuple(maximum):
            raise OtaError("incompatible", f"supports up to Rift OS {maximum}")
    packages = data.get("packages")
    if not isinstance(packages, list) or not packages:
        raise OtaError("invalid", "manifest has no packages")
    if len(packages) > 200:
        raise OtaError("invalid", "manifest has too many packages")
    seen_names, seen_files = set(), set()
    clean = []
    for p in packages:
        if not isinstance(p, dict):
            raise OtaError("invalid", "bad manifest package entry")
        name, pver, filename = p.get("name"), p.get("version"), p.get("file")
        digest, size = p.get("sha256"), p.get("size")
        if not isinstance(name, str) or not re.fullmatch(r"[a-z0-9][a-z0-9+.-]*", name):
            raise OtaError("invalid", f"bad package name: {name!r}")
        if not isinstance(pver, str) or not pver:
            raise OtaError("invalid", f"bad version for {name}")
        if not isinstance(filename, str) or os.path.basename(filename) != filename \
                or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.+_-]*\.deb", filename):
            raise OtaError("invalid", f"bad package file name: {filename!r}")
        if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", digest):
            raise OtaError("invalid", f"bad sha256 for {name}")
        if not isinstance(size, int) or isinstance(size, bool) or not 0 < size <= OTA_MAX_PACKAGE:
            raise OtaError("invalid", f"bad size for {name}")
        kind = p.get("kind", "system")
        if kind not in KINDS:
            raise OtaError("invalid", f"bad kind for {name}")
        if name in seen_names or filename in seen_files:
            raise OtaError("invalid", f"duplicate package {name}")
        seen_names.add(name)
        seen_files.add(filename)
        clean.append({"name": name, "version": pver, "file": filename,
                      "sha256": digest.lower(), "size": size, "kind": kind})
    notes = data.get("notes", data.get("changelog", ""))
    if isinstance(notes, list):
        notes = "\n".join(str(n) for n in notes if isinstance(n, str))
    if not isinstance(notes, str):
        raise OtaError("invalid", "manifest notes must be text")
    if not notes and isinstance(release.get("body"), str):
        notes = release["body"]
    published = data.get("publishedAt", 0)
    if isinstance(published, str):
        try:
            published = int(datetime.datetime.fromisoformat(
                published.replace("Z", "+00:00")).timestamp())
        except ValueError:
            published = 0
    if not isinstance(published, (int, float)) or isinstance(published, bool):
        published = 0
    if not published and isinstance(release.get("published_at"), str):
        try:
            published = int(datetime.datetime.fromisoformat(
                release["published_at"].replace("Z", "+00:00")).timestamp())
        except ValueError:
            published = 0
    # Compatibility with the installed OS version: never downgrade.
    current_is_valid = current and _ota_semver_tuple(current) is not None
    if current_is_valid and not _ota_version_newer(version, current):
        return {
            "latestVersion": version, "tag": tag,
            "releaseUrl": str(release.get("html_url") or data.get("releaseUrl") or ""),
            "notes": notes[:65536], "publishedAt": int(published or 0),
            "available": False, "packages": 0,
        }, []
    pending = []
    for p in clean:
        have = installed.get(p["name"], ("", "", ""))[0] if installed else ""
        if have and not version_newer(p["version"], have):
            continue
        pending.append({
            "name": p["name"], "from": have, "to": p["version"],
            "origin": "Rift OTA", "kind": p["kind"], "restart": True,
            "ota": True, "file": p["file"], "sha256": p["sha256"],
            "size": p["size"], "tag": tag,
        })
    return {
        "latestVersion": version, "tag": tag,
        "releaseUrl": str(release.get("html_url") or data.get("releaseUrl") or ""),
        "notes": notes[:65536], "publishedAt": int(published or 0),
        "available": bool(pending), "packages": len(pending),
    }, pending


def _ota_read_bundle(directory, tag, release, channel, current, assets, cached=False):
    """Verify a directory holding rift-ota.json, SHA256SUMS and its signature,
    then work out the pending OTA entries. `cached`: the reason a missing
    file is an offline error rather than an invalid release."""
    wanted = ((OTA_MANIFEST, OTA_MAX_MANIFEST),
              (OTA_CHECKSUMS, OTA_MAX_CHECKSUMS),
              (OTA_SIGNATURE, OTA_MAX_SIGNATURE))
    paths = {name: os.path.join(directory, name) for name, _ in wanted}
    for name, limit in wanted:
        path = paths[name]
        problem = (f"{name} is not cached for {tag}" if cached
                   else f"{name} is missing from release {tag}")
        try:
            if not os.path.isfile(path) or os.path.getsize(path) > limit:
                raise OtaError("offline" if cached else "invalid", problem)
        except OSError:
            raise OtaError("offline" if cached else "invalid", problem)
    _ota_verify_signature(paths[OTA_SIGNATURE], paths[OTA_CHECKSUMS])
    try:
        with open(paths[OTA_CHECKSUMS], encoding="utf-8") as f:
            sums = _ota_parse_checksums(f.read())
        with open(paths[OTA_MANIFEST], "rb") as f:
            manifest_bytes = f.read()
        manifest_data = json.loads(manifest_bytes.decode("utf-8"))
    except OSError as exc:
        raise OtaError("offline" if cached else "invalid",
                       f"manifest could not be read: {exc}")
    except (UnicodeError, ValueError) as exc:
        raise OtaError("invalid", f"manifest could not be read: {exc}")
    if sums.get(OTA_MANIFEST) != hashlib.sha256(manifest_bytes).hexdigest():
        raise OtaError("invalid", "rift-ota.json does not match SHA256SUMS")
    installed = dpkg_installed()
    meta, pending = _ota_parse_manifest(manifest_data, release, channel, current, installed)
    # Validate every package the signed manifest lists, not only the ones
    # pending on this machine, so an incomplete or inconsistent release is
    # refused as a whole (a package may be pending on another installed set).
    for package in manifest_data["packages"]:
        filename = package["file"]
        asset = assets.get(filename)
        if not asset:
            raise OtaError("invalid", f"release is missing {filename}")
        if sums.get(filename) != package["sha256"].lower():
            raise OtaError("invalid", f"{filename} does not match SHA256SUMS")
        if not _ota_allowed_url(asset.get("browser_download_url")):
            raise OtaError("invalid", f"unsafe download URL for {filename}")
    for entry in pending:
        entry["url"] = assets[entry["file"]]["browser_download_url"]
    return meta, pending


def _ota_load_cached(release, channel, current, fetch=False):
    """Load the signed manifest of a release. With `fetch`, the three small
    release assets are downloaded into a new directory, verified there and
    only then swapped in for the cached copies, so a failed fetch or a bad
    signature never corrupts a previously verified cache."""
    tag = _ota_valid_tag(release)
    if not tag:
        raise OtaError("invalid", "bad release")
    assets = _ota_release_assets(release)
    cache = _ota_cache_dir(tag)
    if not fetch:
        return _ota_read_bundle(cache, tag, release, channel, current, assets, cached=True)
    os.makedirs(os.path.dirname(cache), mode=0o700, exist_ok=True)
    wanted = ((OTA_MANIFEST, OTA_MAX_MANIFEST),
              (OTA_CHECKSUMS, OTA_MAX_CHECKSUMS),
              (OTA_SIGNATURE, OTA_MAX_SIGNATURE))
    for name, _limit in wanted:
        asset = assets.get(name)
        if not asset:
            raise OtaError("invalid", f"release is missing {name}")
        if not _ota_allowed_url(asset.get("browser_download_url")):
            raise OtaError("invalid", f"unsafe URL for {name}")
    temp = cache + ".new-" + str(os.getpid())
    shutil.rmtree(temp, ignore_errors=True)
    try:
        os.makedirs(temp, mode=0o700, exist_ok=True)
        for name, limit in wanted:
            url = assets[name].get("browser_download_url")
            status, _, body = _ota_small_fetch(url, limit)
            if status != 200:
                raise OtaError("server", f"HTTP {status} downloading {name}")
            _ota_atomic_write(os.path.join(temp, name), body)
        result = _ota_read_bundle(temp, tag, release, channel, current, assets)
    except BaseException:
        shutil.rmtree(temp, ignore_errors=True)
        raise
    old = cache + ".old-" + str(os.getpid())
    shutil.rmtree(old, ignore_errors=True)
    moved_old = False
    if os.path.exists(cache):
        try:
            os.replace(cache, old)
            moved_old = True
        except OSError as exc:
            log(f"rift-update: could not replace the cached OTA manifest: {exc}")
            shutil.rmtree(temp, ignore_errors=True)
            raise OtaError("offline", f"could not cache the OTA manifest: {exc}")
    try:
        os.replace(temp, cache)
    except OSError as exc:
        if moved_old:
            try:
                os.replace(old, cache)
            except OSError:
                pass
        shutil.rmtree(temp, ignore_errors=True)
        raise OtaError("offline", f"could not cache the OTA manifest: {exc}")
    if moved_old:
        shutil.rmtree(old, ignore_errors=True)
    return result


def _ota_meta_base(now, current, channel, previous):
    previous = previous if isinstance(previous, dict) else {}
    return {
        "channel": channel, "currentVersion": current, "latestVersion": "",
        "tag": "", "releaseUrl": "", "notes": "", "publishedAt": 0,
        "available": False, "packages": 0, "checkedAt": now,
        "etag": previous.get("etag", "") if isinstance(previous.get("etag"), str) else "",
        "error": "", "detail": "", "rateLimitUntil": 0,
    }


def _ota_get_releases(etag):
    url = f"{OTA_API.rstrip('/')}/repos/{OTA_REPO}/releases?per_page=30"
    headers = {"Accept": "application/vnd.github+json",
               "X-GitHub-Api-Version": "2022-11-28"}
    cached = _ota_read_cached_releases()
    if etag and cached is not None:
        headers["If-None-Match"] = etag
    status, response_headers, body = _ota_small_fetch(url, OTA_MAX_API, headers=headers)
    if status == 304:
        if cached is None:
            return _ota_get_releases("")
        return cached, etag, True
    if status != 200:
        raise OtaError("server", f"HTTP {status} from GitHub Releases")
    try:
        data = json.loads(body.decode("utf-8"))
    except (UnicodeError, ValueError) as exc:
        raise OtaError("invalid", f"GitHub Releases sent invalid JSON: {exc}")
    if not isinstance(data, list):
        raise OtaError("invalid", "GitHub Releases answer is not a list")
    new_etag = (response_headers.get("ETag") or response_headers.get("etag") or "")
    try:
        _ota_atomic_write(_ota_releases_cache_path(),
                          json.dumps(data).encode("utf-8"))
    except OSError as exc:
        log(f"rift-update: could not cache the release list: {exc}")
    return data, new_etag, False


def check_ota(state, now=None):
    """Find the newest compatible release on the selected channel.
    Returns (ota_pending, meta); never raises."""
    if not OTA_API:
        return [], None
    now = time.time() if now is None else now
    current = _ota_current_version()
    channel = state.otaChannel if state.otaChannel in OTA_CHANNELS else "stable"
    previous = state.ota if isinstance(state.ota, dict) else {}
    old_ota = ota_entries(state.pending)
    meta = _ota_meta_base(now, current, channel, previous)
    releases = None
    api_error = None
    remaining = previous.get("rateLimitUntil", 0)
    if isinstance(remaining, (int, float)) and remaining > now:
        api_error = OtaError("rate-limit", "GitHub API rate limit is active", remaining)
        releases = _ota_read_cached_releases()
    else:
        try:
            releases, etag, _not_modified = _ota_get_releases(meta.get("etag", ""))
            meta["etag"] = etag
        except OtaError as exc:
            api_error = exc
            releases = _ota_read_cached_releases()
    if api_error is not None:
        meta["error"], meta["detail"] = api_error.code, api_error.detail
        if api_error.code == "rate-limit":
            meta["rateLimitUntil"] = api_error.until

    def fallback(error_code, detail, until=0):
        """GitHub could not be reached: keep the update already prepared
        (its signed payload and staged files are still the ones verified
        earlier). An unsigned, invalid or incompatible answer still drops it."""
        keep = bool(old_ota) and previous.get("channel") == channel \
            and error_code in ("offline", "server", "rate-limit")
        latest = previous.get("latestVersion", "") \
            if isinstance(previous.get("latestVersion"), str) else ""
        meta.update({
            "latestVersion": latest or current,
            "tag": previous.get("tag", "") if isinstance(previous.get("tag"), str) else "",
            "releaseUrl": previous.get("releaseUrl", "") if isinstance(previous.get("releaseUrl"), str) else "",
            "notes": previous.get("notes", "") if isinstance(previous.get("notes"), str) else "",
            "publishedAt": int(previous.get("publishedAt") or 0)
            if isinstance(previous.get("publishedAt"), (int, float))
            and not isinstance(previous.get("publishedAt"), bool) else 0,
            "available": False, "packages": 0,
            "error": error_code, "detail": detail,
        })
        if until and error_code == "rate-limit":
            meta["rateLimitUntil"] = int(until)
        if keep:
            meta["available"], meta["packages"] = True, len(old_ota)
            log(f"rift-update: GitHub Releases is unavailable ({error_code}), "
                "the prepared Rift OS update stays")
            return old_ota, meta
        log(f"rift-update: GitHub Releases update refused ({error_code}): {detail}")
        return [], meta

    if not isinstance(releases, list):
        code = api_error.code if api_error is not None else "server"
        detail = api_error.detail if api_error is not None else "no release list"
        until = api_error.until if api_error is not None and api_error.code == "rate-limit" else 0
        return fallback(code, detail, until)
    release = _ota_select_release(releases, channel)
    if release is None:
        meta["latestVersion"] = current
        if api_error is not None:
            meta["error"], meta["detail"] = api_error.code, api_error.detail
            if api_error.code == "rate-limit":
                meta["rateLimitUntil"] = api_error.until
        return [], meta
    tag = _ota_valid_tag(release)
    try:
        if api_error is None:
            try:
                result, pending = _ota_load_cached(release, channel, current, fetch=True)
            except OtaError as exc:
                if exc.code in ("offline", "server", "rate-limit"):
                    # network failed while fetching the manifest/checksums/
                    # signature: use the verified copy cached earlier, if any
                    try:
                        result, pending = _ota_load_cached(release, channel, current, fetch=False)
                    except OtaError:
                        raise exc
                    result["error"], result["detail"] = exc.code, exc.detail
                    if exc.code == "rate-limit":
                        result["rateLimitUntil"] = exc.until
                else:
                    raise
        else:
            result, pending = _ota_load_cached(release, channel, current, fetch=False)
            result["error"], result["detail"] = api_error.code, api_error.detail
            if api_error.code == "rate-limit":
                result["rateLimitUntil"] = api_error.until
    except OtaError as exc:
        if api_error is not None and exc.code == "offline":
            return fallback(api_error.code, api_error.detail,
                            api_error.until if api_error.code == "rate-limit" else 0)
        return fallback(exc.code, exc.detail, exc.until)
    meta.update(result)
    meta["checkedAt"] = now
    if api_error is not None and not meta.get("error"):
        meta["error"], meta["detail"] = api_error.code, api_error.detail
        if api_error.code == "rate-limit":
            meta["rateLimitUntil"] = api_error.until
    # keep the ETag from the API answer (304 keeps it, 200 sets it)
    if not meta.get("etag"):
        meta["etag"] = previous.get("etag", "") if isinstance(previous.get("etag"), str) else ""
    return pending, meta


def ota_entries(pending):
    return [p for p in (pending or []) if p.get("ota") is True]


def apt_entries(pending):
    return [p for p in (pending or []) if p.get("ota") is not True]


def merge_pending(apt_pending, ota_pending):
    """Join apt's set with the OTA release. When both name a package, the
    newer version wins and an equal one comes from the signed OTA bundle."""
    ota = {p["name"]: p for p in (ota_pending or [])}
    chosen = {}
    for p in apt_pending or []:
        o = ota.get(p["name"])
        if o is not None and version_newer(p.get("to", ""), o.get("to", "")):
            chosen[p["name"]] = p
        elif o is not None:
            chosen[p["name"]] = o
        else:
            chosen[p["name"]] = p
    for name, o in ota.items():
        chosen.setdefault(name, o)
    return [chosen[name] for name in sorted(chosen)]


def ota_entry_path(entry):
    tag = entry.get("tag", "")
    filename = entry.get("file", "")
    return os.path.join(OTA_DIR, tag, filename)


def ota_entry_ready(entry):
    path = ota_entry_path(entry)
    try:
        if os.path.getsize(path) != entry.get("size"):
            return False
        with open(path + ".ok") as f:
            return f.read().strip().lower() == str(entry.get("sha256", "")).lower()
    except OSError:
        return False


def ota_archive_name(entry, path):
    """The file name apt's own archive cache uses for a verified staged file.

    apt builds it from the Debian version, not from the GitHub-safe asset
    name: epochs become %3a and a renamed ~ stays ~. With --no-download apt
    installs only from its archive cache, so the staged files are hard-linked
    under this name in a private cache folder next to them."""
    suffix = os.path.basename(path).rsplit("_", 1)[-1]
    version = str(entry.get("to", "")).replace(":", "%3a")
    return f"{entry['name']}_{version}_{suffix}"


def ota_bytes_needed(pending):
    return sum(int(p.get("size", 0)) for p in ota_entries(pending)
               if not ota_entry_ready(p))


def set_bytes_to_download(pending):
    """Bytes to fetch for a whole set: apt's files plus staged OTA files
    that are not verified on disk yet."""
    total = bytes_to_download() if apt_entries(pending) else 0
    return total + ota_bytes_needed(pending)


def ota_state_error(code, detail=""):
    """Map an OTA failure to the state file's error codes."""
    mapping = {"offline": "no-internet", "no-space": "no-space",
               "rate-limit": "ota-rate-limit", "signature": "ota-invalid",
               "invalid": "ota-invalid", "incompatible": "ota-invalid",
               "not-found": "server", "server": "server"}
    return mapping.get(code, "unknown"), detail or str(code)


def ota_progress_bytes(pending):
    """Bytes of staged or partially downloaded OTA entries (for display)."""
    total = 0
    for p in ota_entries(pending):
        size = int(p.get("size", 0))
        if ota_entry_ready(p):
            total += size
            continue
        for candidate in (ota_entry_path(p) + ".part", ota_entry_path(p)):
            try:
                total += min(size, os.path.getsize(candidate))
                break
            except OSError:
                continue
    return total


def _ota_mark_ready(path, digest):
    _ota_atomic_write(path + ".ok", (digest + "\n").encode("ascii"))


def download_ota(state, pending, timeout=None):
    """Download verified OTA packages into OTA_DIR, resuming .part files.
    Returns the bytes of the not-yet-staged files; raises OtaError. A file
    is marked ready only after its SHA-256 matched and it was renamed into
    place, so an interrupted download is resumed from its .part file."""
    todo = [p for p in ota_entries(pending) if not ota_entry_ready(p)]
    wanted = sum(int(p.get("size", 0)) for p in todo)
    if not todo:
        state.downloadedBytes = 0
        return 0
    try:
        os.makedirs(OTA_DIR, mode=0o700, exist_ok=True)
    except OSError as exc:
        raise OtaError("no-space" if getattr(exc, "errno", None) == 28 else "server",
                       f"could not create the OTA staging folder: {exc}")
    meter = SpeedMeter(state)
    prior = 0
    last_save = [0.0]
    state.downloadedBytes = 0

    def save_progress(force=False):
        meter.update(state.downloadedBytes)
        now = time.monotonic()
        if force or now - last_save[0] >= 0.5:
            last_save[0] = now
            save_run(state)

    def discard(path):
        try:
            os.unlink(path)
        except OSError:
            pass

    def finish_file(part, path, digest, entry, expected):
        """Verify and atomically stage a complete .part file."""
        if _ota_sha256_or_none(part) != digest:
            discard(part)
            raise OtaError("invalid", f"checksum mismatch for {entry['file']}")
        try:
            os.replace(part, path)
            _ota_mark_ready(path, digest)
        except OSError as exc:
            raise OtaError("no-space" if getattr(exc, "errno", None) == 28 else "server",
                           f"could not stage {entry['file']}: {exc}")

    try:
        for entry in todo:
            path = ota_entry_path(entry)
            part = path + ".part"
            try:
                os.makedirs(os.path.dirname(path), mode=0o700, exist_ok=True)
            except OSError as exc:
                raise OtaError("no-space" if getattr(exc, "errno", None) == 28 else "server",
                               f"could not create the staging folder: {exc}")
            expected = int(entry["size"])
            digest = str(entry["sha256"]).lower()
            if os.path.exists(path):
                try:
                    if os.path.getsize(path) == expected and _ota_sha256_file(path) == digest:
                        _ota_mark_ready(path, digest)
                        prior += expected
                        state.downloadedBytes = prior
                        save_progress(True)
                        continue
                except OSError:
                    pass
                discard(path)
            existing = 0
            try:
                existing = os.path.getsize(part)
            except OSError:
                existing = 0
            if existing > expected:
                discard(part)
                existing = 0
            if existing == expected:
                if _ota_sha256_or_none(part) == digest:
                    try:
                        os.replace(part, path)
                        _ota_mark_ready(path, digest)
                    except OSError as exc:
                        raise OtaError("no-space" if getattr(exc, "errno", None) == 28 else "server",
                                       f"could not stage {entry['file']}: {exc}")
                    prior += expected
                    state.downloadedBytes = prior
                    save_progress(True)
                    continue
                discard(part)
                existing = 0
            state.downloadedBytes = prior + existing
            save_progress(True)
            headers = {}
            if existing:
                headers["Range"] = f"bytes={existing}-"
            response = None
            for attempt in (0, 1):
                response = _ota_request(entry["url"], headers=headers,
                                        timeout=timeout or OTA_TIMEOUT)
                status = getattr(response, "status", 200)
                if status == 416 and existing:
                    response.close()
                    discard(part)
                    existing = 0
                    headers.pop("Range", None)
                    state.downloadedBytes = prior
                    if attempt == 0:
                        continue
                    raise OtaError("server", f"range refused for {entry['file']}")
                if status == 200 and existing:
                    # the server ignored Range and sends the whole file again
                    existing = 0
                    headers.pop("Range", None)
                    state.downloadedBytes = prior
                elif status == 200 and not existing:
                    pass
                elif status == 206:
                    rng = response.headers.get("Content-Range", "")
                    if not rng.startswith(f"bytes {existing}-"):
                        response.close()
                        raise OtaError("server", f"bad Content-Range for {entry['file']}")
                else:
                    response.close()
                    raise OtaError("server", f"HTTP {status} downloading {entry['file']}")
                if status != 206:
                    # open("wb") below truncates an earlier partial file
                    discard(part)
                break
            try:
                f = open(part, "ab" if existing else "wb")
            except OSError as exc:
                if response is not None:
                    try:
                        response.close()
                    except OSError:
                        pass
                raise OtaError("no-space" if getattr(exc, "errno", None) == 28 else "server",
                               f"could not save {entry['file']}: {exc}")
            try:
                with response:
                    with f:
                        state.downloadedBytes = prior + existing
                        while True:
                            try:
                                block = response.read(65536)
                            except (socket.timeout, TimeoutError, ssl.SSLError, OSError,
                                    http.client.HTTPException) as exc:
                                raise OtaError("offline", f"download interrupted: {exc}")
                            if not block:
                                break
                            if existing + len(block) > expected:
                                discard(part)
                                raise OtaError("invalid", f"{entry['file']} is larger than declared")
                            try:
                                f.write(block)
                            except OSError as exc:
                                raise OtaError(
                                    "no-space" if getattr(exc, "errno", None) == 28 else "server",
                                    f"could not save {entry['file']}: {exc}")
                            existing += len(block)
                            state.downloadedBytes = prior + existing
                            save_progress()
                        try:
                            f.flush()
                            os.fsync(f.fileno())
                        except OSError as exc:
                            raise OtaError(
                                "no-space" if getattr(exc, "errno", None) == 28 else "server",
                                f"could not save {entry['file']}: {exc}")
            finally:
                if response is not None:
                    try:
                        response.close()
                    except OSError:
                        pass
            if existing != expected:
                # keep the .part file: the next download resumes from it
                raise OtaError("offline", f"{entry['file']} stopped after {existing} of {expected} bytes")
            finish_file(part, path, digest, entry, expected)
            prior += expected
            state.downloadedBytes = prior
            save_progress(True)
    finally:
        meter.stop()
        save_run(state)
    return wanted


def clean_ota_staging(pending=()):
    """Remove staged OTA files that no pending OTA entry still names."""
    keep_tags = {p.get("tag") for p in ota_entries(pending) if p.get("tag")}
    try:
        names = os.listdir(OTA_DIR)
    except OSError:
        return
    for name in names:
        if name == "cache" or name in keep_tags:
            continue
        path = os.path.join(OTA_DIR, name)
        if os.path.isdir(path) and not os.path.islink(path):
            shutil.rmtree(path, ignore_errors=True)
        else:
            try:
                os.unlink(path)
            except OSError:
                pass


# the check says how far it got while it reads the lists (off in the tests,
# where apt is a fake that knows nothing of a status pipe)
CHECK_PROGRESS = True


def nap(seconds):
    time.sleep(seconds)


def take_check_asked(now=None):
    """True once after "Check for updates" was pressed (check-now): the mark
    is used up. A mark older than a person would wait is not trusted."""
    try:
        age = (time.time() if now is None else now) - os.stat(CHECK_ASKED).st_mtime
        os.unlink(CHECK_ASKED)
    except OSError:
        return False
    return age < ASKED_LOCK_WAIT + 3600


def check(state, now=None, lists_timeout=3600, firmware=True, asked=False):
    """Read the lists and work out the pending set. firmware=False keeps the
    firmware already known (a look right before an install or a restart:
    fwupd can take minutes and has nothing to do with apt's versions).
    asked: a person pressed "Check for updates" and watches the page: an apt
    lock another install holds (a fresh system's first start) is waited for,
    still "Checking", instead of "Waiting" until the timer comes back."""
    state.phase, state.waitReason, state.error = "checking", "", None
    state.checkPercent = 0
    save_run(state)
    def show(pct):
        state.checkPercent = pct
        save_run(state)
    _refresh_insider_source()
    try:
        pending, broken, err = list_updates(show if CHECK_PROGRESS else None, lists_timeout)
        waited = 0
        while asked and pending is None and is_lock_error(err) and waited < ASKED_LOCK_WAIT:
            nap(ASKED_LOCK_NAP)
            waited += ASKED_LOCK_NAP
            pending, broken, err = list_updates(show if CHECK_PROGRESS else None, lists_timeout)
    finally:
        state.checkPercent = 0
    if pending is None and not is_lock_error(err) and dpkg_half_configured():
        # an install cut short (power loss): finish it, then ask apt again
        repair_dpkg()
        pending, broken, err = list_updates()
    if broken is not None:
        if broken != state.brokenSources:
            # the timer checks four times a day: say it when it changes, so
            # the line that matters is not buried under identical ones
            for s in broken:
                log(f"rift-update: {s['uri']} could not be read ({s['problem']})")
            for s in state.brokenSources:
                if not any(b["uri"] == s["uri"] for b in broken):
                    log(f"rift-update: {s['uri']} can be read again")
        state.brokenSources = broken
    if pending is None:
        if is_lock_error(err):
            state.phase, state.waitReason = "waiting", "busy"
        else:
            set_error(state, classify_error(err), err)
        return state
    now = now if now is not None else time.time()
    firmware = list_firmware() if firmware else state.firmware
    ota_failed = None
    if OTA_API:
        ota_pending, ota_meta = check_ota(state, now)
        state.ota = ota_meta
        pending = merge_pending(pending, ota_pending)
        if isinstance(ota_meta, dict) and ota_meta.get("error"):
            ota_failed = ota_meta
        # Only an authoritative answer (or a preserved pending set) says
        # which staged OTA files are still wanted.
        if not ota_failed or ota_pending:
            # Keep the previous OTA tag staged while a newer release is
            # being fetched; it is removed after the new files verified.
            keep = list(pending)
            if ota_pending:
                keep += [p for p in state.pending if p.get("ota") is True]
            clean_ota_staging(keep)
    key = settle(state, pending, firmware)
    if not key:
        state.totalBytes = state.downloadedBytes = 0
    if key != state.readyId:
        state.readyId, state.needsRestart = "", False
        state.downloadedBytes = 0
        # the size is known before anything downloads, so a set that waits
        # (metered network, battery) can already say how big it is
        state.totalBytes = set_bytes_to_download(pending) if pending else 0
    state.pending, state.count, state.firmware = pending, len(pending), firmware
    if state.readyId:
        state.needsRestart = restart_left(state)
    state.kernelChange = any(p["kind"] == "kernel" for p in pending)
    state.lastCheck = now
    if ota_failed is not None and not pending and not firmware:
        code, detail = ota_state_error(ota_failed.get("error", ""),
                                       ota_failed.get("detail", ""))
        set_error(state, code, detail)
    else:
        state.phase = "ready" if state.readyId else "idle"
    return state


def _free_bytes_for(path):
    """Free bytes on the filesystem that holds `path` (or its nearest
    existing parent before the folder is created)."""
    probe = path
    while probe:
        value = free_bytes(probe)
        if value is not None:
            return value
        parent = os.path.dirname(probe)
        if not parent or parent == probe:
            break
        probe = parent
    return None


def download(state, gaming=None, asked=False, timeout=None):
    """Download the pending set if now is a good moment; ready when done.
    asked: a person is waiting for it (Install now, Restart now), so a game
    or a metered network does not make it wait; a low battery still does."""
    key = ready_key(state.pending, state.firmware)
    if not key:
        state.phase, state.readyId, state.needsRestart = "idle", "", False
        state.totalBytes = state.downloadedBytes = 0
        return state
    on_ac, battery = battery_level()
    reason = why_wait(on_ac, battery, False if asked else is_metered(),
                      False if asked else (is_gaming() if gaming is None else gaming))
    if reason:
        state.phase, state.waitReason = "waiting", reason
        return state
    attempt = 0
    while True:
        pending = state.pending
        apt_total = bytes_to_download() if apt_entries(pending) else 0
        ota_total = ota_bytes_needed(pending)
        total = apt_total + ota_total
        if attempt == 0:
            free = []
            if total:
                if apt_total:
                    free.append(_free_bytes_for(ARCHIVES))
                if ota_total:
                    free.append(_free_bytes_for(OTA_DIR))
                free = [f for f in free if f is not None]
            room = min(free) if free else None
            if room is not None and total and room < total + SPARE_BYTES:
                set_error(state, "no-space", f"{total} bytes needed, {room} free")
                save_run(state)
                return state
        state.totalBytes, state.downloadedBytes = total, 0
        if ota_total:
            state.phase, state.waitReason = "downloading", ""
            save_run(state)
            try:
                download_ota(state, pending, timeout=timeout)
            except OtaError as exc:
                code, detail = ota_state_error(exc.code, exc.detail)
                log(f"rift-update: Rift OS update download failed ({exc.code}): {exc.detail}")
                set_error(state, code, detail)
                save_run(state)
                return state
            state.downloadedBytes = ota_total
        rc, out = 0, ""
        if apt_total:
            rc, out = _fetch(state, apt_total, timeout, base=ota_total)
            if attempt == 0 and rc != 0 and not is_lock_error(out) \
                    and classify_error(out) != "no-space" \
                    and newer_since_the_check(state, timeout or 3600):
                # a file the archive replaced since the lists were read (a
                # newer version came out, the old one left): read the lists
                # again and take the newest, once
                log("rift-update: a newer version came out during the download, it is taken instead")
                attempt += 1
                continue
            if rc != 0 and not keep_what_arrived(state, out):
                return state
            if rc != 0:
                total = state.totalBytes = set_bytes_to_download(state.pending)
        state.downloadedBytes = total
        break
    swap = obsolete_plan({p["name"].split(":", 1)[0] for p in state.pending})
    if swap:
        # what replaces the old packages, ready for the offline install
        run(["apt-get", *APT_OPTS, "-y", "-d", "install", *swap])
    if state.firmware and not download_firmware(state.firmware):
        # the packages are ready; the firmware is tried again at the next check
        log("rift-update: a firmware update could not be downloaded")
    state.phase, state.waitReason, state.error = "ready", "", None
    state.readyId = ready_key(state.pending, state.firmware)
    state.needsRestart = restart_left(state)
    if OTA_API:
        clean_ota_staging(state.pending)
    return state


def _fetch(state, total, timeout, base=0):
    """apt-get -d of the upgrade, its progress in the state. (rc, output).
    base: bytes of the whole set already downloaded before this apt part."""
    state.phase, state.waitReason = "downloading", ""
    state.downloadedBytes = base
    save_run(state)
    last = [0.0, 0.0]
    meter = SpeedMeter(state)

    def on_status(kind, item, percent, msg):
        if kind != "dlstatus":
            return
        state.downloadedBytes = base + min(total, int(total * percent / 100))
        meter.update(state.downloadedBytes)
        now = clock()
        if percent - last[0] >= 2 or now - last[1] >= 2:   # do not flood the readers
            last[0], last[1] = percent, now
            save_run(state)
    try:
        cmd = ["apt-get", *APT_OPTS, "-y", "-d", *upgrade_args()]
        # a time limit only for a look right before a restart
        return run_with_status(cmd, on_status, timeout=timeout) if timeout else \
            run_with_status(cmd, on_status)
    finally:
        meter.stop()


def newer_since_the_check(state, timeout=3600):
    """After a download that failed: read the lists again. True when they
    now name other versions than the pending set (which then becomes the
    new one); False when nothing changed, or they could not be read."""
    pending, _broken, _err = list_updates(timeout=timeout)
    if pending is None:
        return False
    old_ota = ota_entries(state.pending)
    ota = old_ota
    if OTA_API:
        ota, meta = check_ota(state, time.time())
        state.ota = meta
    if ota:
        pending = merge_pending(pending, ota)
    if {(p["name"], p["to"], p.get("sha256", "")) for p in pending} == \
            {(p["name"], p["to"], p.get("sha256", "")) for p in state.pending}:
        return False
    state.pending, state.count = pending, len(pending)
    state.readyId = ""
    settle(state, pending, state.firmware)
    state.kernelChange = any(p["kind"] == "kernel" for p in pending)
    return True


def keep_what_arrived(state, out):
    """After a download that failed: True when what did arrive makes a set
    to install, which then becomes the pending set. A file the mirror does not
    have yet (a 404 while it syncs, a version replaced since the lists were
    read) must not keep back everything else, nor show an error. The rest is
    found again at the next check. False when the state now says why not."""
    if is_lock_error(out):
        state.phase, state.waitReason = "waiting", "busy"
        return False
    code = classify_error(out)
    have = None if code == "no-space" else cached_set(state.pending)
    if not have:
        set_error(state, code, out)
        return False
    missed = [p["name"] for p in state.pending if p not in have]
    log(f"rift-update: {len(missed)} updates did not download, they are tried again later: "
        + ", ".join(missed[:12]) + (f" ({out.strip().splitlines()[-1][-200:]})" if out.strip() else ""))
    state.pending, state.count = have, len(have)
    settle(state, have, state.firmware, cached=True)
    state.kernelChange = any(p["kind"] == "kernel" for p in have)
    return True


# --- installing while the PC is in use ----------------------------------------

def restart_left(state):
    """Something in the set only installs at the next start-up. Entries
    without the key come from before it existed, when everything did."""
    return bool(state.firmware) or any(p.get("restart", True) for p in state.pending)


def package_sources(names):
    """Source package of each name, as apt's candidate has it. Names apt
    does not know are left out."""
    if not names:
        return {}
    # the options after the names: the same apt the simulations ask
    _, out, _ = run(["apt-cache", "show", "--no-all-versions", *sorted(names), *APT_OPTS],
                    timeout=120)
    sources = {}
    for para in (out or "").split("\n\n"):
        name = source = ""
        for line in para.splitlines():
            if line.startswith("Package: "):
                name = line.split()[1]
            elif line.startswith("Source: "):
                source = line.split()[1]
        if name:
            sources.setdefault(name, source or name)
    return sources


def offline_names(pending):
    """The names in the set that only install at the next start-up."""
    def base(name):
        return name.split(":", 1)[0]
    # Rift OTA packages always install through the start-up transaction, even
    # one whose name looks like it could be installed in use.
    offline = {p["name"] for p in pending
               if p.get("ota") is True or OFFLINE_PACKAGES.match(base(p["name"]))}
    apt = [p for p in pending if p.get("ota") is not True]
    sources = package_sources({base(p["name"]) for p in apt if p["name"] not in offline})
    offline |= {p["name"] for p in apt
                if OFFLINE_SOURCES.match(sources.get(base(p["name"]), ""))}
    return offline


DPKG_STATUS = "/var/lib/dpkg/status"


def is_rift(p):
    """An update from the Rift archive."""
    return p.get("origin", "").startswith("Rift:")


def _base(name):
    return name.split(":", 1)[0]


def kept_back(output):
    """Names apt keeps back, from the text of an upgrade simulation."""
    names, inside = [], False
    for line in output.splitlines():
        if line.startswith("The following packages have been kept back"):
            inside = True
            continue
        if inside:
            if line.startswith(" "):
                names += line.split()
            else:
                inside = False
    return names


def whole_rift_sources(pending, offline, cached=False, extra=()):
    """`offline`, and with it every other update of the Rift archive built
    from the same source as one that cannot install now (it needs a
    restart, or apt keeps it back). Rift's binary packages of one source
    are made to work together: rift-desktop 1.0 named a helper that only
    rift-system 1.0 has, and taking the first without the second left a
    PC without a sign-in screen (2026-11-19). Ubuntu's packages are left
    as they are, phasing and all. `extra`: what the upgrade also names (the
    newer Rift kernel), so it is seen as part of the plan."""
    offline = set(offline)
    rift = {_base(p["name"]) for p in pending if is_rift(p)}
    if not rift:
        return offline
    sources = package_sources(rift)
    for _ in range(4):
        waiting = {sources[_base(p["name"])] for p in pending
                   if p["name"] in offline and _base(p["name"]) in sources}
        try:
            with pins_file(pending, offline) as pins:
                rc, out, _ = run(["apt-get", "-s", *APT_OPTS, *pins,
                                  *(FROM_CACHE if cached else ()), *UPGRADE, *extra])
        except OSError:
            return offline
        if rc != 0:
            return offline          # live_set finds nothing either
        moving = {p["name"] for p in parse_simulation(out)}
        waiting |= {sources[_base(p["name"])] for p in pending
                    if p["name"] not in moving and _base(p["name"]) in sources}
        back = [n for n in kept_back(out) if _base(n) not in sources]
        if back:
            waiting |= {s for s in package_sources({_base(n) for n in back}).values()
                        if s in sources.values()}
        more = {p["name"] for p in pending
                if sources.get(_base(p["name"])) in waiting} - offline
        if not more:
            return offline
        offline |= more
    return offline


def dpkg_installed(path=None):
    """name -> (version, source, source version) of what dpkg has installed."""
    try:
        with open(path or DPKG_STATUS) as f:
            text = f.read()
    except OSError:
        return {}
    found = {}
    for para in text.split("\n\n"):
        fields = {}
        for line in para.splitlines():
            if line and not line[0].isspace() and ":" in line:
                key, _, value = line.partition(":")
                fields[key] = value.strip()
        name, status = fields.get("Package"), fields.get("Status", "")
        if not name or not status.endswith(" installed") or name in found:
            continue
        version = fields.get("Version", "")
        source, _, rest = fields.get("Source", name).partition(" ")
        source_version = rest.strip("() ") or version
        found[name] = (version, source, source_version)
    return found


def split_rift_sources(pending, installed=None):
    """Rift sources installed at two versions at once: one of their
    packages newer than another one that waits for a restart. Only an
    install in use that took part of a source does that (the Rift Update of
    0.5 did, on the way to 1.0 Beta). A package an older version left
    behind (older than the rest) does not count."""
    installed = dpkg_installed() if installed is None else installed
    split = set()
    for p in pending:
        if not is_rift(p) or not p.get("restart", True):
            continue
        mine = installed.get(_base(p["name"]))
        if not mine:
            continue
        for name, (_version, source, source_version) in installed.items():
            if source == mine[1] and name != _base(p["name"]) \
                    and version_newer(source_version, mine[2]):
                split.add(source)
    return split


# Rift releases known to break a PC (1.0.1: the taskbar froze some desktops,
# mouse and keyboard included). When one is installed and a newer version
# waits, nobody can be asked to click: the fix is armed at once and the PC
# restarts on its own a few minutes later to install it.
BROKEN_RELEASES = {"rift-shell": ("1.0.1",)}
BROKEN_RESTART_DELAY = 300


def broken_installed(pending, installed=None):
    """Names of the Rift packages installed at a release known to break a
    PC, for which a newer version waits in `pending`."""
    installed = dpkg_installed() if installed is None else installed
    out = set()
    for p in pending:
        if not is_rift(p):
            continue
        name = _base(p["name"])
        bad = BROKEN_RELEASES.get(name, ())
        mine = installed.get(name)
        if mine and mine[0] in bad and version_newer(p.get("to", ""), mine[0]):
            out.add(name)
    return out


def arm_broken(state, now, link=None, target=None):
    """Arm the set with a restart in BROKEN_RESTART_DELAY seconds when a
    broken release is installed and its fix is downloaded. True when armed."""
    broken = broken_installed(state.pending)
    if not broken or not state.readyId or state.armed:
        return False
    if arm(state, "restart", now + BROKEN_RESTART_DELAY, now, link, target) != 0:
        return False
    log("rift-update: " + ", ".join(sorted(broken))
        + " is a release that breaks some PCs: its fix installs at a restart in a few minutes")
    return True


def version_newer(a, b):
    """True when Debian version a is newer than b (dpkg's own comparison)."""
    if a == b:
        return False
    try:
        return subprocess.run(["dpkg", "--compare-versions", a, "gt", b],
                              stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL, timeout=30).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def live_pins(pending, base="/etc/apt/preferences", offline=None):
    """apt preferences that keep every update that needs a restart where it
    is, so a plain upgrade takes the rest, and holds back whatever would
    drag one of them in."""
    if offline is None:
        offline = offline_names(pending)
    try:
        with open(base) as f:
            text = f.read().rstrip("\n") + "\n\n"
    except OSError:
        text = ""
    for p in pending:
        if p["name"] not in offline:
            continue
        if p["from"]:
            text += f"Package: {p['name']}\nPin: version {p['from']}\nPin-Priority: 1001\n\n"
        else:
            text += f"Package: {p['name']}\nPin: version *\nPin-Priority: -1\n\n"
    return text


@contextlib.contextmanager
def pins_file(pending, offline):
    """apt options for a preferences file nobody else writes; removed after.
    A check and an install in use can run at the same time."""
    os.makedirs(PINS_DIR, mode=0o755, exist_ok=True)
    fd, path = tempfile.mkstemp(dir=PINS_DIR, prefix="pins-")
    try:
        with os.fdopen(fd, "w") as f:
            f.write(live_pins(pending, offline=offline))
        yield ["-o", f"Dir::Etc::Preferences={path}"]
    finally:
        try:
            os.unlink(path)
        except OSError:
            pass


def live_set(pending, pins=None, offline=None, cached=False):
    """Names of the pending updates that can install now, without a
    restart: what apt upgrades once everything that needs one is pinned.
    Empty when that cannot be worked out. `cached`: only from what is
    downloaded, as the install itself does; a check plans with everything."""
    if offline is None:
        offline = whole_rift_sources(pending, offline_names(pending), cached)
    if all(p["name"] in offline for p in pending):
        return set()
    if pins is None:
        try:
            with pins_file(pending, offline) as own:
                return live_set(pending, own, offline, cached)
        except OSError:
            return set()
    rc, out, _ = run(["apt-get", "-s", *APT_OPTS, *pins, *(FROM_CACHE if cached else ()), *UPGRADE])
    if rc != 0 or re.search(r"^Remv ", out, re.M):
        return set()
    sim = parse_simulation(out)
    wanted = {(p["name"], p["to"]) for p in pending}
    # a pin that did not hold, or something that was not in the set: the
    # whole set waits for the restart rather than guess
    if any(p["name"] in offline or (p["name"], p["to"]) not in wanted for p in sim):
        return set()
    return {p["name"] for p in sim}


def mark_restart(pending, cached=False):
    live = live_set(pending, cached=cached)
    for p in pending:
        p["restart"] = p["name"] not in live
    return pending


def live_waiting(state):
    """Downloaded updates that can install now, without a restart."""
    return bool(state.readyId) and not state.armed and state.phase == "ready" \
        and any(not p.get("restart", True) for p in state.pending)


@contextlib.contextmanager
def live_lock(path=None):
    """Held for the whole install in use; None when another one holds it."""
    path = path or LIVE_LOCK
    os.makedirs(os.path.dirname(path), mode=0o755, exist_ok=True)
    fd = os.open(path, os.O_RDWR | os.O_CREAT, 0o600)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            yield None
            return
        yield fd
    finally:
        os.close(fd)


def live_running(path=None):
    with live_lock(path) as held:
        return held is None


def repair_dpkg():
    run(["dpkg", "--configure", "-a", "--force-confdef", "--force-confold"])


def install_live(state, asked=False, gaming=None, now=None):
    """Install, while the PC is in use, the downloaded updates that need no
    restart; the rest stays ready for the next start-up. A person asking
    (the Install button) skips the wait for a game or a metered network,
    never the one for a low battery."""
    if not live_waiting(state):
        return state
    on_ac, battery = battery_level()
    reason = why_wait(on_ac, battery, False if asked else is_metered(),
                      False if asked else (is_gaming() if gaming is None else gaming))
    if reason:
        log(f"rift-update: updates that need no restart wait ({reason})")
        # kept with phase ready: readers say why Install now did nothing
        state.waitReason = reason
        return state
    state.waitReason = ""
    if dpkg_half_configured():
        # an install cut short: apt cannot work anything out before this
        repair_dpkg()
    if not catch_up_live(state, asked, gaming, now):
        return state
    if not live_waiting(state):
        return state
    offline = whole_rift_sources(state.pending, offline_names(state.pending), cached=True)
    with pins_file(state.pending, offline) as pins:
        # the install reads the very file its simulation read
        return _install_live(state, pins, offline, now)


# A check this recent is the one that started the install: not read again.
CATCH_UP_FRESH = 300


def _copy(state):
    return from_json(to_json(state))


def _restore(state, saved):
    for key, value in vars(saved).items():
        setattr(state, key, value)


def catch_up_live(state, asked=False, gaming=None, now=None):
    """Right before an install in use: read the lists again and download
    what came out since the download, so the install takes the newest
    version and never one it knows is old. False when another apt is
    reading the lists (the install waits for its own turn).

    The install only takes what is downloaded AND what the lists name
    (--no-download): a newer version that could not be downloaded leaves
    that package for later, never its older file in its place."""
    now = time.time() if now is None else now
    if now - (state.lastCheck or 0) < CATCH_UP_FRESH:
        return True
    saved = _copy(state)
    check(state, now, firmware=False)
    if state.phase == "waiting":
        _restore(state, saved)
        state.waitReason = "busy"
        return False
    if state.phase == "error":
        # apt keeps the lists it had: the download is the newest it knows
        log("rift-update: the lists could not be read again, the downloaded set installs")
        _restore(state, saved)
        return True
    if state.pending and (not state.readyId or set_bytes_to_download(state.pending)):
        download(state, gaming=gaming, asked=asked)
        if state.phase == "error":
            cur = [(p["name"], p["to"], p.get("sha256")) for p in ota_entries(state.pending)]
            old = [(p["name"], p["to"], p.get("sha256")) for p in ota_entries(saved.pending)]
            if old != cur or any(not ota_entry_ready(p) for p in ota_entries(state.pending)):
                _restore(state, saved)
                state.waitReason = ""
        if state.phase == "waiting":
            # a newer version cannot be downloaded now: what is here and
            # still the newest installs, the rest waits for its download
            have = cached_set(state.pending) or []
            state.pending, state.count = have, len(have)
            settle(state, have, state.firmware, cached=True)
            state.kernelChange = any(p["kind"] == "kernel" for p in have)
            state.readyId = ready_key(have, state.firmware)
            state.phase = "ready" if state.readyId else "idle"
            state.needsRestart = restart_left(state)
    return True


def clear_marks(state):
    """The per-update steps belong to one install in use, never to a set at rest."""
    for p in state.pending:
        p.pop("state", None)


def _entry_of(pending, item):
    """The pending entry apt names in a status line. apt adds the native
    architecture ("firefox:amd64") where the simulation did not ("firefox");
    a foreign one is named the same way in both ("libgl1:i386")."""
    base, _, arch = item.partition(":")
    exact = [p for p in pending if p["name"] == item]
    native = [p for p in pending if p["name"] == base] if arch in ("", NATIVE_ARCH) else []
    return (exact or native or [None])[0]


def _install_live(state, pins, offline, now):
    live = live_set(state.pending, pins, offline, cached=True)
    if not live:
        mark_restart(state.pending, cached=True)
        state.needsRestart = restart_left(state)
        return state
    state.phase, state.installPercent = "installing", 0
    for p in state.pending:
        if p["name"] in live:
            p["state"] = "queued"
    save_run(state)
    point = restore_point_before(now)
    last = [0, 0.0]

    def on_status(kind, item, percent, msg):
        entry = _entry_of(state.pending, item) if kind in ("pmstatus", "pmerror") else None
        moved = False
        if entry is not None and "state" in entry:
            new = "failed" if kind == "pmerror" else \
                "installed" if msg.startswith("Installed ") else "installing"
            if entry["state"] != new and entry["state"] not in ("installed", "failed"):
                entry["state"], moved = new, True
        if kind == "pmstatus":
            state.installPercent = max(state.installPercent, min(100, int(percent)))
        # do not flood the readers; a package that is done is always told
        done = moved and entry["state"] in ("installed", "failed")
        if done or ((moved or state.installPercent - last[0] >= 2) and clock() - last[1] >= 0.1):
            last[0], last[1] = state.installPercent, clock()
            save_run(state)
    if point:
        APT_ENV["DISABLE_APT_SNAPSHOT"] = "yes"
    try:
        rc, out = run_with_status(["apt-get", *APT_OPTS, *pins, "-y", *FROM_CACHE,
                                   *UPGRADE], on_status)
    finally:
        APT_ENV.pop("DISABLE_APT_SNAPSHOT", None)
    if rc != 0 and is_lock_error(out):
        # another install holds dpkg: nothing changed, try again next time
        restore_point_after(point)
        clear_marks(state)
        state.phase, state.installPercent = "ready", 0
        return state
    if rc != 0:
        log(f"rift-update: updates could not install in use, they wait for a restart: {out[-400:]}")
        repair_dpkg()
    restore_point_after(point)
    clear_marks(state)
    # what the cache can still install: the restart takes it. What turned up
    # since the download is not part of it; the next check finds it.
    rc_sim, sim, _ = run(["apt-get", "-s", *APT_OPTS, *FROM_CACHE, *upgrade_args()])
    if rc_sim == 0:
        apt_left = {(p["name"], p["to"]) for p in parse_simulation(sim)}
        left = [p for p in state.pending
                if p.get("ota") is True or (p["name"], p["to"]) in apt_left]
    else:
        left = [p for p in state.pending if p["name"] not in live]
    for p in left:
        p["restart"] = True     # the next start-up installs all of it
    done = max(0, state.count - len(left))
    state.pending, state.count = left, len(left)
    state.kernelChange = any(p["kind"] == "kernel" for p in left)
    state.installPercent = 0
    gone = sorted(n for n in live if n not in {p["name"] for p in left})
    state.lastInstall = {"time": now if now is not None else time.time(), "count": done,
                         "firmware": 0, "ok": rc == 0, "packages": gone}
    if rc == 0:
        installed = {n.split(":", 1)[0] for n in gone}
        try:
            relaunch_updated_apps(installed)
        except Exception as e:     # never let this fail the install
            log(f"rift-update: apps were not opened again: {e}")
        try:
            restart_user_units(installed)
        except Exception as e:
            log(f"rift-update: services were not started again: {e}")
        waiting = {p["name"].split(":", 1)[0] for p in left}
        if waiting:
            # what swaps out old packages is downloaded with them for the restart
            waiting |= {a for a in obsolete_plan(waiting) if not a.endswith("-")}
        clean_downloads(keep=waiting)
    if left or state.firmware:
        state.phase, state.readyId = "ready", ready_key(left, state.firmware)
        state.needsRestart = True
        if rc != 0:
            state.lastInstall["restartSet"] = state.readyId
    else:
        state.phase, state.readyId, state.needsRestart = "idle", "", False
        state.totalBytes = state.downloadedBytes = 0
    return state


# Rift's own apps that keep nothing unsaved: once updated in use, an open one
# is closed and opened again, so the new version works at once instead of
# after the next sign-in. Apps where a person writes (Notepad...) are never
# closed: they could lose work.
RELAUNCH = {
    "rift-files": ("dolphin",),
    "rift-settings": ("rift-settings", "systemsettings"),
    # the account pages of Settings import it
    "qml6-module-org-rift-account": ("rift-settings", "systemsettings"),
    "rift-store": ("rift-store", "plasma-discover"),
    "rift-taskmanager": ("rift-taskmanager",),
}

# what an app opens on when it comes back: Settings was closed while the
# person watched Rift Update, so it reopens there
RELAUNCH_ARGS = {"rift-settings": ("--page", "update")}


def relaunch_command(program):
    return [f"/usr/bin/{program}", *RELAUNCH_ARGS.get(program, ())]


def running_apps(updated, proc="/proc"):
    """{(uid, program)} of the apps of RELAUNCH open in a person's session
    whose package was just updated, with the pids to close."""
    wanted = {exe for name in updated for exe in RELAUNCH.get(name.split(":", 1)[0], ())}
    found = {}
    if not wanted:
        return found
    try:
        pids = [d for d in os.listdir(proc) if d.isdigit()]
    except OSError:
        return found
    for pid in pids:
        try:
            uid = os.stat(os.path.join(proc, pid)).st_uid
            exe = os.readlink(os.path.join(proc, pid, "exe"))
        except OSError:
            continue
        # an updated binary still running reads "(deleted)" after its path
        program = os.path.basename(exe.removesuffix(" (deleted)"))
        if uid >= 1000 and program in wanted:
            found.setdefault((uid, program), []).append(int(pid))
    return found


def relaunch_updated_apps(updated, proc="/proc", kill=os.kill, runner=None,
                          alive=None, sleep=time.sleep, user_of=None):
    """Close the updated Rift apps that are open and open them again in the
    same session. Returns what was opened again, as (user, program)."""
    runner = runner or run
    alive = alive or (lambda pid: os.path.exists(os.path.join(proc, str(pid))))
    if user_of is None:
        import pwd
        user_of = lambda uid: pwd.getpwuid(uid).pw_name
    done = []
    for (uid, program), pids in sorted(running_apps(updated, proc).items()):
        for pid in pids:
            try:
                kill(pid, 15)
            except OSError:
                pass
        for _ in range(50):
            if not any(alive(pid) for pid in pids):
                break
            sleep(0.1)
        try:
            user = user_of(uid)
        except KeyError:
            continue
        rc, _, err = runner(["systemd-run", f"--machine={user}@.host", "--user", "--collect",
                             "--quiet", "--", *relaunch_command(program)], timeout=30)
        if rc == 0:
            done.append((user, program))
        else:
            log(f"rift-update: could not open {program} again for {user}: {err[-200:]}")
    return done


# user services started again once their package installed in use: the old
# copy keeps running otherwise until the next sign-in
USER_UNITS = {
    "rift-polkit-agent": ("rift-polkit-agent.service",),
    "rift-account": ("rift-accountd.service",),
}


def session_users(run_dir="/run/user", name_of=None):
    """Names of the people signed in (they have a /run/user/<uid>)."""
    if name_of is None:
        import pwd
        name_of = lambda uid: pwd.getpwuid(uid).pw_name
    names = []
    for entry in sorted(_listdir(run_dir)):
        if entry.isdigit() and int(entry) >= 1000:
            try:
                names.append(name_of(int(entry)))
            except KeyError:
                pass
    return names


def restart_user_units(updated, runner=None, users=None):
    """try-restart, in each session, the user services of the packages just
    updated (only the ones running). Returns the users it asked."""
    units = sorted({u for n in updated for u in USER_UNITS.get(n.split(":", 1)[0], ())})
    if not units:
        return []
    runner = runner or run
    users = session_users() if users is None else users
    for user in users:
        rc, _, err = runner(["systemctl", f"--machine={user}@.host", "--user", "try-restart",
                             *units], timeout=60)
        if rc != 0:
            log(f"rift-update: could not start {' '.join(units)} again for {user}: {err[-200:]}")
    return list(users)


def start_live(asked=False):
    """In a unit of its own: an upgrade of this package must not stop it."""
    unit = "rift-update-live@now.service" if asked else "rift-update-live@auto.service"
    run(["systemctl", "start", "--no-block", unit], timeout=60)


# --- pause, active hours, restarts -------------------------------------------

def pause(state, weeks, now=None):
    """Pause for 1 to MAX_PAUSE_WEEKS weeks; False if out of range."""
    if not isinstance(weeks, int) or isinstance(weeks, bool) or not 1 <= weeks <= MAX_PAUSE_WEEKS:
        return False
    state.pausedUntil = (now if now is not None else time.time()) + weeks * WEEK
    if state.phase != "armed":
        state.phase, state.waitReason = "paused", ""
    return True


def resume(state):
    state.pausedUntil = 0
    if state.phase == "paused":
        state.phase = "ready" if state.readyId else "idle"


def is_paused(state, now=None):
    return state.pausedUntil > (now if now is not None else time.time())


def valid_active_hours(start, end):
    if not all(isinstance(h, int) and not isinstance(h, bool) and 0 <= h <= 23 for h in (start, end)):
        return False
    return start != end and (end - start) % 24 <= MAX_ACTIVE_SPAN


def in_active_hours(hour, start, end):
    """True when the local hour is inside [start, end), the span may cross midnight."""
    if start < end:
        return start <= hour < end
    return hour >= start or hour < end


def restart_decision(state, now, hour, gaming, on_ac=True):
    """Why the machine should restart now on its own ("scheduled", "auto"), or None.

    Never during a game; a picked time wins over active hours (someone chose
    it); the automatic restart needs the owner's consent, a downloaded set,
    a time outside active hours and mains power."""
    if gaming:
        return None
    if state.armed and state.armed.get("at") and state.armed["at"] <= now:
        return "scheduled"
    if state.autoRestart and state.phase in ("ready", "armed") and state.readyId \
            and on_ac and not in_active_hours(hour, state.activeHours["start"], state.activeHours["end"]):
        return "auto"
    return None


# --- arming the install at start-up -----------------------------------------

def offline_owner(link=None, target=None):
    """'rift' when /system-update is ours, 'other' when another tool armed it, None."""
    link, target = link or OFFLINE_LINK, target or OFFLINE_TARGET
    if not os.path.lexists(link):
        return None
    try:
        return "rift" if os.readlink(link) == target else "other"
    except OSError:
        return "other"


def arm(state, then, at=0, now=None, link=None, target=None):
    """Arm the downloaded set. 0 done, 3 nothing downloaded, 4 another tool armed."""
    link, target = link or OFFLINE_LINK, target or OFFLINE_TARGET
    # an install in use may be running: what it does not get to, the
    # start-up installs, so "Restart now" during it is fine
    in_use = state.phase == "installing" and not state.armed
    if not state.readyId or not (state.phase in ("ready", "armed", "paused") or in_use):
        return 3
    if offline_owner(link, target) == "other":
        return 4
    os.makedirs(os.path.dirname(target), exist_ok=True)
    with open(target, "w") as f:
        f.write(state.readyId + "\n")
    tmp = link + ".rift-update"
    if os.path.lexists(tmp):
        os.unlink(tmp)
    os.symlink(target, tmp)
    os.replace(tmp, link)
    state.armed = {"then": then, "at": at}
    state.phase, state.installAttempts = "armed", 0
    return 0


def disarm(state, link=None, target=None):
    link, target = link or OFFLINE_LINK, target or OFFLINE_TARGET
    if offline_owner(link, target) == "rift":
        os.unlink(link)
    try:
        os.unlink(target)
    except OSError:
        pass
    state.armed = None
    if state.phase == "armed":
        state.phase = "paused" if is_paused(state) else ("ready" if state.readyId else "idle")


# --- the install at start-up ------------------------------------------------

def dpkg_half_configured():
    rc, out, _ = run(["dpkg", "--audit"], timeout=120)
    return bool(out.strip())


def still_pending(pending):
    """The entries of `pending` that were not installed. apt entries: what
    apt would still upgrade to the same version. OTA entries: what dpkg
    does not have at that version or newer yet (a staged file that was
    missing or skipped)."""
    apt = [p for p in pending if p.get("ota") is not True]
    left = set()
    if apt:
        rc, out, _ = run(["apt-get", "-s", *APT_OPTS, *upgrade_args()])
        if rc != 0:
            return []
        left = {(p["name"], p["to"]) for p in parse_simulation(out)}
    installed = dpkg_installed() if any(p.get("ota") is True for p in pending) else {}
    out_left = []
    for p in pending:
        if p.get("ota") is True:
            have = installed.get(p["name"].split(":", 1)[0], ("", "", ""))[0]
            if not have or not (have == p["to"] or version_newer(have, p["to"])):
                out_left.append(p)
        elif (p["name"], p["to"]) in left:
            out_left.append(p)
    return out_left


def install_packages(on_percent, followups=None, on_item=None):
    """Install the downloaded set. (ok, output tail). on_item gets the
    package (or trigger) apt works on, each time it changes."""
    last = []
    current = [None]

    # apt says the same whole number many times; each one costs a call to
    # plymouth, and they pile up behind a slow screen
    def on_status(kind, item, percent, msg):
        if kind == "pmstatus" and on_item is not None and item != current[0]:
            current[0] = item
            on_item(item)
        if kind == "pmstatus" and int(percent) not in last[-1:]:
            last.append(int(percent))
            on_percent(int(percent))
    run(["dpkg", "--configure", "-a", "--force-confdef", "--force-confold"])
    # what is downloaded: a package that turned up after the download (a
    # phase that reached this PC, a newer version) waits for next time
    # instead of failing the whole install with "unable to fetch". apt only
    # ever takes the version its lists name: an older file in the cache is
    # never installed in place of a newer one it could not download.
    followups = rift_kernel_followups() if followups is None else followups
    plan, held = start_up_holds(followups)
    with contextlib.ExitStack() as stack:
        pins = stack.enter_context(pins_file(plan, held)) if held else []
        cmd = ["apt-get", *APT_OPTS, *pins, "-y", *FROM_CACHE, *upgrade_args(followups)]
        rc, out = run_with_status(cmd, on_status)
        if rc != 0:
            # apt's own recovery, then one more try
            run(["dpkg", "--configure", "-a", "--force-confdef", "--force-confold"])
            run(["apt-get", *APT_OPTS, *pins, "-y", *FROM_CACHE, "-f", "install"])
            rc, out = run_with_status(cmd, on_status)
    if rc == 0:
        settle_rift_kernels(followups)
    return rc == 0, out


def install_ota_packages(pending, on_percent, on_item=None):
    """Install the verified OTA packages staged under OTA_DIR with the same
    dpkg/apt transaction as the start-up install (no network). (ok, output).
    A package that is already installed at that version or newer is left
    alone (never a downgrade); a file that is missing or fails its checksum
    is skipped so the next check downloads it again."""
    entries = ota_entries(pending)
    if not entries:
        return True, ""
    installed = dpkg_installed()
    staged = []
    for p in entries:
        name, to = p["name"], p.get("to", "")
        have = installed.get(_base(name), ("", "", ""))[0]
        if have and (have == to or version_newer(have, to)):
            log(f"rift-update: {name} is already at {have}, the staged {to} is not used")
            continue
        path = ota_entry_path(p)
        digest = str(p.get("sha256", "")).lower()
        try:
            size = os.path.getsize(path)
        except OSError:
            size = -1
        if size != p.get("size") or not ota_entry_ready(p):
            log(f"rift-update: {name} is not staged for installing, it is tried again later")
            continue
        if _ota_sha256_or_none(path) != digest:
            # tampered or corrupted after it was downloaded: never install it;
            # removing the mark makes the next check fetch it again
            for bad in (path, path + ".ok"):
                try:
                    os.unlink(bad)
                except OSError:
                    pass
            log(f"rift-update: staged {name} failed its checksum, it is downloaded again")
            continue
        staged.append((p, path))
    if not staged:
        return True, ""
    paths = [path for _p, path in staged]
    stage_dirs = {os.path.dirname(path) for path in paths}
    if len(stage_dirs) != 1:
        return False, "OTA packages from more than one staged release cannot be installed together"
    archive = os.path.join(stage_dirs.pop(), ".apt-cache")
    # With --no-download apt only takes archives already in its cache, under
    # the name it derives from the Debian version. Hard-link the verified
    # files there so apt never needs the network and every file it can use
    # passed the manifest checksum check above.
    try:
        shutil.rmtree(archive, ignore_errors=True)
        os.makedirs(archive, mode=0o700)
        for p, path in staged:
            os.link(path, os.path.join(archive, ota_archive_name(p, path)))
    except OSError as exc:
        shutil.rmtree(archive, ignore_errors=True)
        return False, f"could not prepare the local apt archive: {exc}"
    last = []
    current = [None]

    def on_status(kind, item, percent, msg):
        if kind == "pmstatus" and on_item is not None and item != current[0]:
            current[0] = item
            on_item(item)
        if kind == "pmstatus" and int(percent) not in last[-1:]:
            last.append(int(percent))
            on_percent(int(percent))

    cmd = ["apt-get", *APT_OPTS, "-o", f"Dir::Cache::archives={archive}",
           "-y", *FROM_CACHE, "install", *paths]
    try:
        rc, out = run_with_status(cmd, on_status)
        if rc != 0:
            run(["dpkg", "--configure", "-a", "--force-confdef", "--force-confold"])
            rc2, out2 = run_with_status(cmd, on_status)
            if rc2 == 0:
                return True, out2
            out = (out + "\n" + out2)[-4000:]
        return rc == 0, out
    finally:
        shutil.rmtree(archive, ignore_errors=True)


def start_up_holds(followups=()):
    """(plan, names held) for the install at start-up. The lists may be
    newer than the download (read again, then the PC stopped before the
    download ended): a Rift source of which only part of the newest version
    is downloaded waits whole, never installed in part (the rule of
    whole_rift_sources, at start-up too). Nothing held when nothing needs it."""
    rc, out, _ = run(["apt-get", "-s", *APT_OPTS, *upgrade_args(followups)])
    plan = parse_simulation(out) if rc == 0 else []
    if not any(is_rift(p) for p in plan):
        return plan, set()
    held = whole_rift_sources(plan, set(), cached=True, extra=followups)
    if held:
        log("rift-update: waits until all of it is downloaded: " + ", ".join(sorted(held)))
    return plan, held


def install_firmware(firmware, cache=None):
    """Install firmware updates from the cabinets downloaded beforehand
    (there is no network at start-up). False when one was skipped or failed."""
    if not firmware:
        return True
    on_ac, _ = battery_level()
    ready = [f for f in firmware if firmware_ready(f, cache) and (on_ac or not f.get("needsPower"))]
    for f in firmware:
        if f not in ready:
            why = "not downloaded" if not firmware_ready(f, cache) else "the charger is not plugged in"
            log(f"rift-update: skipping firmware for {f['device']}: {why}")
    if not ready:
        return False
    # 0 bound for the new firmware, 3 no disk bound to the TPM here, 127 not
    # installed; anything else and the disk would ask for its password
    rc, out, err = run([RIFT_TPM, "prepare-firmware"], timeout=600)
    if rc not in (0, 3, 127):
        # the disk would ask for its password at the next start
        log(f"rift-update: skipping firmware, the TPM could not be prepared: {(out + err)[-400:]}")
        return False
    ok = len(ready) == len(firmware)
    for i, f in enumerate(ready, 1):
        if len(ready) > 1:
            plymouth("display-message", f"--text=rift:firmware-step:{i}:{len(ready)}")
        rc, out, err = run(["fwupdmgr", "local-install", firmware_file(f, cache), f["deviceId"],
                            "--assume-yes", "--no-reboot-check", "--no-unreported-check",
                            "--no-metadata-check"], timeout=3600)
        if rc != 0:
            log(f"rift-update: firmware for {f['device']} failed ({rc}): {(out + err)[-400:]}")
            ok = False
    # fwupd writes db/dbx as it installs: bind the disk to what they are now.
    # If this fails, the TPM protection suspended above covers the next start.
    rc, out, err = run([RIFT_TPM, "prepare-firmware"], timeout=600)
    if rc not in (0, 3, 127):
        log(f"rift-update: the TPM opens the next start through its suspension: {(out + err)[-400:]}")
    return ok


def log(text):
    # the journal only: Plymouth owns the screen during the install
    print(text, file=sys.stderr, flush=True)


def boot_files():
    """{path: (size, mtime)} of what the next start reads: the kernels, the
    initramfs images and every file on the ESP."""
    found = {}
    paths = [os.path.join(BOOT_DIR, n) for n in _listdir(BOOT_DIR)
             if n.startswith(("vmlinuz", "initrd.img"))]
    for top, _dirs, files in os.walk(os.path.join(BOOT_DIR, "efi", "EFI")):
        paths += [os.path.join(top, n) for n in files]
    for path in paths:
        try:
            st = os.stat(path)
        except OSError:
            continue
        found[path] = (st.st_size, st.st_mtime_ns)
    return found


def _listdir(path):
    try:
        return os.listdir(path)
    except OSError:
        return []


def restart_reasons(state, before, after):
    """Why the install needs a real restart rather than going on to the
    desktop; empty when it does not."""
    why = [p["name"] for p in state.pending if RESTART_PACKAGES.match(p["name"].split(":", 1)[0])]
    if before != after:
        why.append("/boot changed")
    if state.firmware:
        why.append("firmware")
    return why


def after_install(state, then, before):
    """The power action once the install is over: off when asked, a restart
    when the next start has to read something new, else go on."""
    if then == "shutdown":
        return "shutdown"
    if restart_reasons(state, before, boot_files()):
        return "restart"
    plymouth("display-message", "--text=rift:mode:boot")
    return "continue"


def shutdown_screen(link=None, target=None):
    """On the way down to a restart that installs updates: say so right
    away rather than "Restarting", since the update screen only comes once
    the PC has started again and the disk is open.

    PackageKit removes /system-update each time apt tells it the lists or
    the packages changed (20packagekit), whoever made the link: a look at
    the lists while an update waits for the restart, ours or anyone's, left
    the state armed and the next start without its install. Here, once
    PackageKit is down (the unit is ordered after it), an install the state
    still holds armed is set again. Another tool's link is never touched."""
    if offline_owner(link, target) is None:
        try:
            state = load()
        except Exception:           # never in the way of the restart
            state = None
        if state is not None and state.armed and state.phase == "armed" and state.readyId:
            armed = state.armed
            if arm(state, armed.get("then", "restart"), armed.get("at", 0),
                   link=link, target=target) == 0:
                save(state)
                log("rift-update: the update waiting for the next start had been"
                    " disarmed by another tool, it is set again")
    if offline_owner(link, target) == "rift":
        plymouth("display-message", "--text=rift:mode:prepare")
    return 0


def restart_after_install():
    """Restart with the ring still turning: the screen says "Restarting"
    instead of plymouth quitting and the reboot one starting from frame 0."""
    plymouth("display-message", "--text=rift:mode:reboot")
    power("restart")


def continue_boot():
    """Go on to the sign-in screen instead of starting again. /system-update
    is gone, so once systemd has read its units again default.target is the
    desktop one, not system-update.target. False when that did not work: the
    caller then restarts."""
    rc, _, err = run(["systemctl", "daemon-reload"], timeout=120)
    if rc != 0:
        log(f"rift-update: reload failed, restarting instead: {err[-300:]}")
        return False
    rc, out, _ = run(["systemctl", "show", "--property=Id", "--value", "default.target"], timeout=30)
    target = out.strip()
    if rc != 0 or not target or target == "system-update.target":
        log(f"rift-update: the start-up still goes to {target or 'nothing'}, restarting instead")
        return False
    # plymouth-quit.service hands the screen over once the sign-in screen
    # starts; quitting here froze the ring for the whole desktop start
    # start, not isolate: isolate would stop what udev started for the
    # hardware (the guest agent, Bluetooth), which nothing would start again
    rc, _, err = run(["systemctl", "--no-block", "start", "default.target"], timeout=60)
    if rc != 0:
        log(f"rift-update: could not go on to {target}, restarting instead: {err[-300:]}")
        return False
    return True


def restore_point_before(now=None):
    """Make the "Before updates" restore point once per install; a start
    that finishes an interrupted install keeps the first one. Its number,
    0 without snapper."""
    if not os.path.exists(SNAPPER_CONFIG):
        return 0
    try:
        with open(RESTORE_POINT) as f:
            return int(f.read().strip())
    except (OSError, ValueError):
        pass
    day = time.strftime("%Y-%m-%d", time.localtime(now))
    rc, out, err = run([*SNAPPER, "create", "-t", "pre", "-p", "-c", "number",
                        "-d", f"Before updates of {day}", "-u", "important=yes,rift=update"],
                       timeout=600)
    number = out.strip()
    if rc != 0 or not number.isdigit():
        log(f"rift-update: no restore point before the updates: {(out + err)[-400:]}")
        return 0
    os.makedirs(os.path.dirname(RESTORE_POINT), exist_ok=True)
    with open(RESTORE_POINT, "w") as f:
        f.write(number + "\n")
    return int(number)


def restore_point_after(number):
    if number:
        rc, out, err = run([*SNAPPER, "create", "-t", "post", "--pre-number", str(number),
                            "-c", "number", "-d", "After updates",
                            "-u", "important=yes,rift=update"], timeout=600)
        if rc != 0:
            log(f"rift-update: no restore point after the updates: {(out + err)[-400:]}")
    try:
        os.unlink(RESTORE_POINT)
    except OSError:
        pass


def install_offline(state, now=None, link=None, target=None):
    """What runs at start-up in system-update.target. Returns the power action:
    "continue" (go on to the desktop), "restart", "shutdown" or None (another
    tool armed the start-up, leave it)."""
    link, target = link or OFFLINE_LINK, target or OFFLINE_TARGET
    if offline_owner(link, target) != "rift":
        return None
    then = (state.armed or {}).get("then", "restart")
    state.installAttempts += 1
    interrupted = state.installAttempts > 1 or state.phase == "installing"
    if state.installAttempts > MAX_ATTEMPTS:
        set_error(state, "install-failed", "gave up after several tries")
        _finish(state, ok=False, now=now, link=link, target=target)
        return then
    state.phase = "installing"
    save(state)

    # the mode as a message: plymouth change-mode reads the script again
    # from the disk, where it is the English fallback, not the words of
    # the language the initramfs drew in
    plymouth("display-message", "--text=rift:mode:updates")
    screen = OfflineScreen()
    screen.progress(0)
    if interrupted or dpkg_half_configured():
        plymouth("display-message", "--text=rift:finishing-updates")
    # the TPM, the restore point and dpkg's own repair hold the 0 a while
    screen.set_slow(True)
    coming = {p["name"] for p in state.pending} | {p["name"] for p in cached_set_plan()}
    if any(BOOT_CHAIN.match(n.split(":", 1)[0]) for n in coming):
        # a new shim, GRUB or dbx can change PCR 7 in ways rift-tpm cannot predict:
        # the TPM opens the next start without it, then seals to it again
        rc, out, err = run([RIFT_TPM, "suspend"], timeout=600)
        if rc not in (0, 3, 127):
            log(f"rift-update: the TPM could not be suspended, the disk may ask its password: "
                f"{(out + err)[-400:]}")
    point = restore_point_before(now)
    before = boot_files()
    # one pair of restore points for the whole install, not one per dpkg run
    if point:
        APT_ENV["DISABLE_APT_SNAPSHOT"] = "yes"
    try:
        ok, out = install_packages(screen.progress, on_item=screen.item)
        if ok:
            ota_ok, ota_out = install_ota_packages(state.pending, screen.progress,
                                                   on_item=screen.item)
            if not ota_ok:
                ok, out = False, ota_out
            else:
                remove_obsolete()
    finally:
        APT_ENV.pop("DISABLE_APT_SNAPSHOT", None)
    if not ok:
        if dpkg_half_configured() and state.installAttempts < MAX_ATTEMPTS:
            # keep /system-update: the next start-up tries to finish
            set_error(state, "install-failed", out)
            state.phase = "installing"
            save(state)
            return "restart"
        restore_point_after(point)
        set_error(state, "install-failed", out)
        action = after_install(state, then, before)
        _finish(state, ok=False, now=now, link=link, target=target)
        return action
    fw_count = 0
    if state.firmware:
        # fwupd says nothing while it writes, often for a minute: the
        # screen shows the firmware words and the ring, not a number
        plymouth("display-message", "--text=rift:mode:firmware-upgrade")
        if install_firmware(state.firmware):
            fw_count = len(state.firmware)
        else:
            set_error(state, "firmware-failed")
    restore_point_after(point)
    skipped = still_pending(state.pending)
    if skipped:
        # not downloaded, or held back with something that was not: the next check offers them
        log("rift-update: left for the next round: " + ", ".join(p["name"] for p in skipped))
    clean_downloads()
    screen.set_slow(False)
    screen.progress(100)
    action = after_install(state, then, before)
    _finish(state, ok=True, now=now, link=link, target=target, firmware=fw_count)
    if skipped:
        state.lastInstall["count"] = max(0, state.lastInstall["count"] - len(skipped))
        save(state)
    return action


def _finish(state, ok, now, link, target, firmware=0):
    if offline_owner(link, target) == "rift":
        os.unlink(link)
    try:
        os.unlink(target)
    except OSError:
        pass
    state.lastInstall = {"time": now if now is not None else time.time(),
                         "count": state.count, "firmware": firmware, "ok": ok}
    state.armed, state.installAttempts = None, 0
    if ok:
        state.pending, state.count, state.firmware = [], 0, []
        state.readyId, state.needsRestart, state.kernelChange = "", False, False
        state.totalBytes = state.downloadedBytes = 0
        clean_ota_staging([])
        if state.error is None:
            state.phase = "idle"
    else:
        # the set stays downloaded, the next check offers it again
        state.readyId, state.needsRestart = "", False
    save(state)


# --- taskbar progress (user side) -------------------------------------------

def launcher_props(state):
    """(progress 0..1, visible) for the Unity launcher entry of Rift Settings."""
    if state.phase == "downloading" and state.totalBytes > 0:
        return min(1.0, state.downloadedBytes / state.totalBytes), True
    return 0.0, False


def emit_progress(progress, visible):
    props = f"{{'progress': <{progress:.3f}>, 'progress-visible': <{'true' if visible else 'false'}>}}"
    subprocess.run(["gdbus", "emit", "--session", "--object-path", "/org/rift/update",
                    "--signal", "com.canonical.Unity.LauncherEntry.Update",
                    f"'{SETTINGS_APP}'", props], capture_output=True, timeout=10)


def progress_loop(interval=1.0, sleep=time.sleep, emit=None):
    """Follow a download until it ends, then hide the bar."""
    emit = emit or emit_progress
    shown = None
    while True:
        value, visible = launcher_props(load())
        if (round(value, 3), visible) != shown:
            emit(value, visible)
            shown = (round(value, 3), visible)
        if not visible:
            return 0
        sleep(interval)


# --- command line -----------------------------------------------------------

def _int(text):
    if text is None or not re.fullmatch(r"-?\d{1,12}", text):
        raise ValueError(text)
    return int(text)


def parse_arm(args, now):
    """(then, at, now_flag) from arm's arguments; raises ValueError."""
    then, at, right_now = None, 0, False
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--then" and i + 1 < len(args):
            then = args[i + 1]
            i += 2
        elif a == "--at" and i + 1 < len(args):
            at = _int(args[i + 1])
            i += 2
        elif a == "--now":
            right_now = True
            i += 1
        else:
            raise ValueError(a)
    if then not in ("restart", "shutdown"):
        raise ValueError("--then")
    if at and not now < at <= now + MAX_SCHEDULE:
        raise ValueError("--at")
    if at and right_now:
        raise ValueError("--now")
    return then, at, right_now


def refresh_armed(state, now, lists_timeout=3600, download_timeout=None, asked=False):
    """The set waiting for the next start is brought to the newest version:
    the lists are read again and what came out since is downloaded, the
    install at start-up stays armed. When the lists cannot be read, the
    set stays as it was (the newest this PC knows). When a newer version
    cannot be downloaded now, the start-up install leaves that package for
    the next round rather than install its older file (apt takes only what
    its lists name), and a Rift source waits whole (start_up_holds).

    A Rift source installed in part (an older Rift Update, 0.5 to 1.0 Beta)
    is finished first with what is downloaded: the sign-in screen depends
    on it, a newer version comes the round after."""
    if not state.armed or state.phase != "armed" or is_paused(state, now):
        return state
    split = split_rift_sources(state.pending)
    if split:
        log("rift-update: " + ", ".join(sorted(split))
            + " is finished at the next start before anything newer is looked for")
        return state
    saved = _copy(state)
    check(state, now, lists_timeout=lists_timeout, firmware=False)
    if state.phase in ("error", "waiting"):
        _restore(state, saved)
        save_run(state)
        return state
    if state.pending and (not state.readyId or set_bytes_to_download(state.pending)):
        download(state, asked=asked, timeout=download_timeout)
        if state.phase == "error":
            cur = [(p["name"], p["to"], p.get("sha256")) for p in ota_entries(state.pending)]
            old = [(p["name"], p["to"], p.get("sha256")) for p in ota_entries(saved.pending)]
            if old != cur or any(not ota_entry_ready(p) for p in ota_entries(state.pending)):
                # a new OTA set could not be downloaded: the old armed set
                # (still on disk) stays what the next start installs
                _restore(state, saved)
                save_run(state)
                return state
            # what is downloaded and still the newest installs at the start
            state.error, state.phase = None, "ready"
    newest = {(p["name"], p["to"], p.get("sha256", "")) for p in state.pending}
    if newest != {(p["name"], p["to"], p.get("sha256", "")) for p in saved.pending}:
        log("rift-update: the update waiting for the next start now has the newest versions")
    state.phase = "armed"
    save_run(state)
    return state


def run_auto(state, command, now):
    if state.phase == "installing" and state.armed:
        return 0                    # the install at start-up runs or was cut: leave it
    if state.phase == "armed":
        asked = take_check_asked()
        if command == "auto" and not state.autoCheck and not asked:
            return 0
        # the install at the next start takes the newest version, also one
        # that came out after the person chose to restart
        refresh_armed(state, now, asked=asked)
        return 0
    if state.phase == "installing":
        if live_running():
            return 0
        # an install in use that was cut (power loss): finish what dpkg
        # left before apt is asked anything; the set is still downloaded
        if dpkg_half_configured():
            repair_dpkg()
        state.phase, state.installPercent = ("ready" if state.readyId else "idle"), 0
    if is_paused(state, now):
        state.phase = "paused"
        save_run(state)
        return 0
    if state.pausedUntil:
        resume(state)               # the pause is over
    asked = take_check_asked()
    if command == "auto" and not state.autoCheck and not asked:
        # automatic checking is off: no repository or GitHub query, and no
        # new download; what was already prepared stays ready
        save_run(state)
        return 0 if state.phase != "error" else 1
    state = check(state, now, asked=asked)
    if command == "auto" and state.phase in ("idle", "ready") and (state.pending or state.firmware):
        # download what is new, or what was cleaned from the cache since
        if not state.readyId or (state.pending and set_bytes_to_download(state.pending)) \
                or not all(firmware_ready(f) for f in state.firmware):
            state = download(state, asked=asked)
    if command == "auto" and state.phase in ("idle", "ready") and not live_running():
        if swap_left_over(swap=not state.needsRestart):
            log("rift-update: WineHQ's packages replaced by rift-wine-compat")
    if command == "auto" and state.phase == "ready" and state.readyId and not state.armed:
        split = split_rift_sources(state.pending)
        if split:
            # a PC an earlier install in use left half way (0.5 to 1.0 Beta):
            # the rest must not wait for a restart someone asks for, the
            # sign-in screen may be gone. Any next start finishes it.
            log("rift-update: " + ", ".join(sorted(split))
                + " installed in part, the rest installs at the next start")
            save_run(state)
            with locked():
                if not load().armed and arm(state, "restart", 0, now) == 0:
                    save(state)
    if command == "auto" and state.phase == "ready" and state.readyId and not state.armed:
        with locked():
            if not load().armed and arm_broken(state, now):
                save(state)
    save_run(state)
    if command == "auto" and live_waiting(state):
        start_live()
    return 0 if state.phase != "error" else 1


def archive_check(args):
    """`rift-update archive-check`: say whether the Rift archive's address and
    key hang together. 0 when they do, 1 when they do not.

    RIFT_RELEASE makes it strict: a provisional address and an unpinned key
    are then failures, so an image cannot ship with either.
    """
    source = mirrors = None
    rest = list(args)
    while rest:
        flag = rest.pop(0)
        if flag == "--source" and rest:
            source = rest.pop(0)
        elif flag == "--mirrors" and rest:
            mirrors = rest.pop(0)
        else:
            print("rift-update: archive-check [--source FILE] [--mirrors FILE]",
                  file=sys.stderr)
            return 2
    release = bool(os.environ.get("RIFT_RELEASE"))
    cfg = archive_config(source, mirrors)
    problems, notes = _archive_findings(cfg, release=release)
    print(json.dumps({**cfg, "release": release, "pinned": list(ARCHIVE_FINGERPRINTS),
                      "problems": problems, "notes": notes}, indent=2))
    return 1 if problems else 0


def config_status(command, state=None):
    """The OTA preferences in `state` as JSON: channel and automatic checks."""
    st = state if state is not None else load()
    if command == "ota-channel":
        return json.dumps({"channel": st.otaChannel, "channels": list(OTA_CHANNELS)}, indent=2)
    return json.dumps({"autoCheck": bool(st.autoCheck)}, indent=2)


def main(argv):
    command = argv[1] if len(argv) > 1 else "status"
    args = argv[2:]
    if command == "status":
        print(json.dumps(to_json(load()), indent=2))
        return 0
    if command == "progress":
        return progress_loop()
    if command == "channel":
        return channel_command(args)       # the status for anyone, set as root
    if command in ("ota-channel", "auto-check") and args in ([], ["status"]):
        print(config_status(command))
        return 0
    if command == "archive-check":
        # only reads /etc, so no root: a check that asks for a password is a
        # check nobody runs
        return archive_check(args)
    if os.geteuid() != 0:
        print("rift-update: needs root", file=sys.stderr)
        return 1
    if command == "shutdown-screen":
        return shutdown_screen()           # no lock: an "auto" run may hold it
    if command == "auto" and not wait_out_game():
        log("rift-update: a game is still running, the lists are read at the next look")
        return 0
    if command in ("check", "auto"):
        return run_auto(load(), command, time.time())   # saves through save_run
    if command == "install-live":
        return run_live(args, time.time())
    if command == "live-ended":
        return live_ended()
    if command == "arm-if-split":
        return arm_if_split(time.time())
    if command == "catch-up":
        # what rift-update-catch-up.service runs as the PC stops, before
        # the network goes: only then, never when an upgrade restarts it
        if args not in ([], ["--stopping"]):
            print("rift-update: catch-up [--stopping]", file=sys.stderr)
            return 2
        if args and not system_stopping():
            return 0
        return catch_up_before_restart(time.time())
    if command == "check-now":
        # Check for updates: pkexec waits for an admin password as long as it
        # takes, a polkit prompt behind systemctl gives up after 25 s. A
        # check already running is joined (systemd merges the start); the
        # mark makes the run a person's (check(asked=True))
        try:
            os.makedirs(os.path.dirname(CHECK_ASKED), exist_ok=True)
            with open(CHECK_ASKED, "w") as f:
                f.write(f"{time.time():.0f}\n")
        except OSError:
            pass
        run(["systemctl", "start", "--no-block", "rift-update.service"], timeout=60)
        return 0
    if command == "kernel-switch":
        kernel_switch()
        return 0
    if command == "install-now":
        # the Install button: the install runs in its own unit, not under pkexec
        start_live(asked=True)
        return 0
    with locked():
        rc = run_command(command, args, load(), time.time())
    if _RESTART_QUEUED:
        # outside the lock: the look at the lists saves as it goes
        asked = any(_RESTART_QUEUED)
        _RESTART_QUEUED.clear()
        catch_up_before_restart(time.time(), asked=asked)
        power("restart")
    return rc


# "Restart now" and the restart Rift Update decides on queue the restart
# here; main() first brings the waiting set to the newest, then restarts.
_RESTART_QUEUED = []
# a look right before a restart someone waits for: the lists in a minute,
# the newest files in four, else the set as it is downloaded installs
# (never an older file of a newer version: apt takes what its lists name)
RESTART_LISTS_TIMEOUT = 60
RESTART_DOWNLOAD_TIMEOUT = 240


def restart_soon(asked=False):
    """asked: a person pressed Restart now (a metered network does not
    stop the look for a newer version then)."""
    _RESTART_QUEUED.append(asked)


def system_stopping():
    """True while the PC shuts down or restarts."""
    rc, out, _ = run(["systemctl", "is-system-running"], timeout=30)
    return out.strip() == "stopping"


def catch_up_before_restart(now, asked=False):
    """The set armed for the next start, brought to the newest version just
    before the PC restarts (refresh_armed, with a short time limit). A
    check this recent is not read again."""
    state = load()
    if not state.armed or state.phase != "armed" or offline_owner() != "rift":
        return 0
    if now - (state.lastCheck or 0) < CATCH_UP_FRESH:
        return 0
    try:
        refresh_armed(state, now, lists_timeout=RESTART_LISTS_TIMEOUT,
                      download_timeout=RESTART_DOWNLOAD_TIMEOUT, asked=asked)
    except Exception as e:      # never in the way of the restart
        log(f"rift-update: the waiting set could not be looked at again: {e}")
    return 0


def arm_if_split(now, link=None, target=None):
    """`arm-if-split`, from rift-update's postinst: a PC an older Rift Update
    left with a Rift source installed in part (0.5 to 1.0 Beta: rift-desktop
    1.0 and rift-system 0.5, no sign-in screen) finishes at its next start,
    whatever start that is. Never waits: the install at start-up holds the
    state while it runs, and its dpkg runs this very script."""
    if offline_owner(link, target) is not None:
        return 0                    # an install at start-up is set or running
    with locked(wait=False) as mine:
        if not mine:
            return 0
        state = load()
        if not state.readyId or state.armed:
            return 0
        split = split_rift_sources(state.pending)
        if split and arm(state, "restart", 0, now, link, target) == 0:
            log("rift-update: " + ", ".join(sorted(split))
                + " installed in part, the rest installs at the next start")
            save(state)
        elif arm_broken(state, now, link, target):
            save(state)
    return 0


def run_live(args, now):
    """`install-live [auto|now]`, what rift-update-live@.service runs."""
    if args not in ([], ["auto"], ["now"]):
        print("rift-update: install-live [auto|now]", file=sys.stderr)
        return 2
    with live_lock() as held:
        if held is None:
            return 0                # one install at a time
        state = load()
        if state.phase == "installing" and not state.armed:
            state.phase = "ready" if state.readyId else "idle"   # an earlier one was cut
            clear_marks(state)
        state = install_live(state, asked=args == ["now"], now=now)
        save_run(state)
    return 0


def live_ended():
    """After rift-update-live@ stops: one that died without writing its end
    would show "Installing updates" until the next check, hours later. And
    the restart someone asked for while it ran (arm --now) happens now."""
    restart = False
    with live_lock() as held:
        if held is None:
            return 0                # another install in use runs
        with locked():
            state = load()
            if state.phase == "installing" and not state.armed:
                state.phase = "ready" if state.readyId else "idle"
                state.installPercent = 0
                clear_marks(state)
                save(state)
            if state.armed and state.armed.get("afterInstall"):
                state.armed.pop("afterInstall", None)
                if state.phase == "installing":
                    state.phase = "armed"
                save(state)
                # the PC already stops (that is what stopped the install):
                # the restart is under way
                restart = not system_stopping()
    if restart:
        log("rift-update: the updates in use are installed, restarting as asked")
        catch_up_before_restart(time.time(), asked=True)
        power("restart")
    return 0


def run_command(command, args, state, now):
    if command == "pause":
        try:
            weeks = _int(args[0] if args else None)
        except ValueError:
            weeks = 0
        if not pause(state, weeks, now):
            print(f"rift-update: pause takes 1 to {MAX_PAUSE_WEEKS} weeks", file=sys.stderr)
            return 2
        save(state)
        return 0
    if command == "resume":
        resume(state)
        save(state)
        return 0
    if command == "arm":
        try:
            then, at, right_now = parse_arm(args, now)
        except ValueError:
            print("rift-update: arm --then restart|shutdown [--at TIME] [--now]", file=sys.stderr)
            return 2
        was_in_use = state.phase == "installing" and not state.armed
        rc = arm(state, then, at, now)
        if rc == 3:
            print("rift-update: no updates are downloaded", file=sys.stderr)
            return 3
        if rc == 4:
            print("rift-update: another install is already set up for the next start",
                  file=sys.stderr)
            return 4
        if right_now and was_in_use and live_running():
            # apt holds a block inhibitor while dpkg works: a restart now is
            # refused. The end of the install in use (live-ended) restarts.
            state.armed["afterInstall"] = True
            log("rift-update: the PC restarts when the updates in use are installed")
            save(state)
            return 0
        save(state)
        if right_now:
            restart_soon(asked=True)   # the install runs at start-up, then "then" applies
        return 0
    if command == "disarm":
        disarm(state)
        save(state)
        return 0
    if command == "active-hours":
        try:
            start, end = _int(args[0]), _int(args[1])
        except (IndexError, ValueError):
            start = end = -1
        if len(args) != 2 or not valid_active_hours(start, end):
            print(f"rift-update: active-hours START END, hours 0-23, {MAX_ACTIVE_SPAN} hours at most",
                  file=sys.stderr)
            return 2
        state.activeHours = {"start": start, "end": end}
        save(state)
        return 0
    if command == "auto-restart":
        if args not in (["on"], ["off"]):
            print("rift-update: auto-restart on|off", file=sys.stderr)
            return 2
        state.autoRestart = args == ["on"]
        save(state)
        return 0
    if command == "ota-channel":
        if args not in (["stable"], ["beta"]):
            print("rift-update: ota-channel [status|stable|beta]", file=sys.stderr)
            return 2
        state.otaChannel = args[0]
        save(state)
        return 0
    if command == "auto-check":
        if args not in (["on"], ["off"]):
            print("rift-update: auto-check [status|on|off]", file=sys.stderr)
            return 2
        state.autoCheck = args == ["on"]
        save(state)
        return 0
    if command == "restart-due":
        on_ac, _ = battery_level()
        why = restart_decision(state, now, time.localtime(now).tm_hour, is_gaming(), on_ac)
        if not why:
            return 0
        if why == "auto" and state.phase != "armed":
            if arm(state, "restart", 0, now) != 0:
                return 0
        if state.armed:
            state.armed["at"] = 0
        save(state)
        restart_soon()
        return 0
    if command == "install-offline":
        then = install_offline(state)
        if then == "continue":
            # one restart, as on Windows: nothing the next start reads has
            # changed, so the start-up goes on to the sign-in screen
            if not continue_boot():
                restart_after_install()
        elif then == "restart":
            restart_after_install()
        elif then:
            power(then)
        return 0
    print(f"rift-update: unknown command {command}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
