# SPDX-License-Identifier: GPL-3.0-or-later
"""The Start menu's cybersecurity catalog: all 42 tools of the pack, shown
verbatim, with a launcher only for tools confirmed in this image.

    python3 -m pytest -q tests/shell/test_security_catalog.py

tools.json is the pack catalog copied as it is. gen-security-catalog.py
turns it into the QML library the Start applet loads; --check keeps the two
together, and --probe looks at a root filesystem for the commands. In this
image the 25 tools installed from the Ubuntu archive exist, so they have
enabled launchers; the other 17 stay catalog-only.
"""
import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
SHELL = ROOT / "shell"
MENUS = SHELL / "menus"
CATALOG = MENUS / "security-catalog" / "tools.json"
GENERATOR = MENUS / "gen-security-catalog.py"
LIBRARY = SHELL / "plasmoids" / "org.rift.start" / "contents" / "ui" / "securitycatalog.js"
VIEW = SHELL / "plasmoids" / "org.rift.start" / "contents" / "ui" / "start" / "SecurityView.qml"

TOOL_IDS = (
    "nmap", "netdiscover", "arp-scan", "theharvester", "recon-ng", "maltego",
    "owasp-zap", "burp-suite", "nikto", "whatweb",
    "wireshark", "tcpdump", "tshark", "zeek", "kismet", "aircrack-ng",
    "john", "hashcat", "autopsy", "sleuthkit", "volatility3", "foremost",
    "ghidra", "radare2", "cutter", "jadx", "yara", "capa", "floss",
    "greenbone", "nuclei", "aflpp", "libfuzzer",
    "bloodhound", "impacket", "dradis", "faraday",
    "cyberchef", "binwalk", "steghide", "netcat", "socat",
)

# Tools whose executables are installed in the image and whose launchers
# shell/menus ships, in catalog order.
ENABLED_IDS = (
    "nmap", "netdiscover", "arp-scan", "recon-ng", "nikto", "whatweb",
    "wireshark", "tcpdump", "tshark", "aircrack-ng", "john", "hashcat",
    "autopsy", "sleuthkit", "foremost", "radare2", "yara", "greenbone",
    "aflpp", "libfuzzer", "impacket", "binwalk", "steghide", "netcat",
    "socat",
)

CATEGORIES = [
    "Reconnaissance", "OSINT", "Web Security", "Network Analysis", "Wireless",
    "Password Auditing", "Forensics", "Reverse Engineering", "Malware Analysis",
    "Vulnerability Assessment", "Fuzzing", "Active Directory Auditing",
    "Reporting", "Utilities",
]


def launcher_name(tool_id):
    return f"org.rift.cybersecurity.{tool_id}.desktop"


def catalog():
    return json.loads(CATALOG.read_text(encoding="utf-8"))


def js_array(name):
    text = LIBRARY.read_text(encoding="utf-8")
    if name == "categories":
        pattern = r"^var categories = (\[.*?\])\n\n"
    else:
        pattern = r"^var tools = (\[.*?\])\n\nfunction normalize"
    found = re.search(pattern, text, re.S | re.M)
    assert found, f"securitycatalog.js has no {name} array"
    return json.loads(found.group(1))


def desktop_entry(path):
    entries = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        key, sep, value = line.partition("=")
        if sep:
            entries[key.strip()] = value.strip()
    return entries


def test_catalog_is_the_whole_pack():
    data = catalog()
    assert data["catalog_version"] == "1.0"
    assert data["os_target"] == "Rift OS 2.0"
    tools = data["tools"]
    assert data["tool_count"] == 42 == len(tools)
    assert [t["id"] for t in tools] == list(TOOL_IDS)
    seen = set()
    categories = []
    for tool in tools:
        for key in ("id", "name", "category", "description"):
            assert isinstance(tool[key], str) and tool[key], (tool.get("id"), key)
        assert isinstance(tool["commands"], list) and tool["commands"], tool["id"]
        assert all(isinstance(c, str) and c for c in tool["commands"]), tool["id"]
        assert tool["launch"] in ("terminal", "gui"), tool["id"]
        if tool["id"] in seen:
            raise AssertionError(f"duplicate tool id: {tool['id']}")
        seen.add(tool["id"])
        if tool["category"] not in categories:
            categories.append(tool["category"])
    assert categories == CATEGORIES


def test_generated_library_is_current_and_verbatim():
    result = subprocess.run(
        [sys.executable, str(GENERATOR), "--check"],
        capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stderr or result.stdout
    source = catalog()["tools"]
    records = js_array("tools")
    assert len(records) == len(source) == 42
    for src, got in zip(source, records):
        for key in ("id", "name", "category", "description", "commands", "launch"):
            assert got[key] == src[key], (src["id"], key, got[key], src[key])
        enabled = src["id"] in ENABLED_IDS
        assert got["available"] is enabled, src["id"]
        assert got["launcherId"] == (
            launcher_name(src["id"]) if enabled else ""
        ), src["id"]
        assert got["icon"], src["id"]
    assert js_array("categories") == CATEGORIES
    assert "Generated by shell/menus/gen-security-catalog.py" in LIBRARY.read_text(encoding="utf-8")


def test_enabled_tools_have_verified_local_launchers():
    tools = {t["id"]: t for t in catalog()["tools"]}
    enabled = [t for t in js_array("tools") if t["available"]]
    assert [t["id"] for t in enabled] == list(ENABLED_IDS)
    assert len(ENABLED_IDS) == 25

    launchers = sorted(p.name for p in MENUS.glob("org.rift.cybersecurity.*.desktop"))
    assert launchers == sorted(launcher_name(tid) for tid in ENABLED_IDS)

    cmake = (MENUS / "CMakeLists.txt").read_text(encoding="utf-8")
    install = (ROOT / "debian" / "rift-shell.install").read_text(encoding="utf-8")
    assert "usr/share/applications/org.rift.*" in install

    for tid in ENABLED_IDS:
        tool = tools[tid]
        entry = desktop_entry(MENUS / launcher_name(tid))
        assert entry["Type"] == "Application", tid
        assert entry["Name"] == tool["name"], tid
        assert entry["Name[fr]"] == tool["name"], tid
        assert entry["Comment"] and entry["Comment[fr]"], tid
        assert entry["Icon"], tid
        assert entry.get("NoDisplay", "false") != "true", tid
        assert entry["Terminal"] == ("true" if tool["launch"] == "terminal" else "false"), tid
        categories = [c for c in entry["Categories"].split(";") if c]
        assert "Utility" in categories or "Development" in categories, tid
        # The launcher opens the catalog's command with no target or option.
        command = shlex.split(entry["Exec"])
        assert command == [tool["commands"][0]], (tid, command)
        assert "%" not in entry["Exec"], tid
        assert (
            f"install(FILES {launcher_name(tid)} DESTINATION ${{KDE_INSTALL_APPDIR}})"
            in cmake
        ), tid

    # No other menu entry launches a cybersecurity catalog command.
    all_commands = {c for t in tools.values() for c in t["commands"]}
    for path in MENUS.glob("*.desktop"):
        if path.name.startswith("org.rift.cybersecurity."):
            continue
        lines = desktop_entry(path)
        if "Exec" not in lines:
            continue
        exe = shlex.split(lines["Exec"])[0]
        assert exe not in all_commands, path.name


def test_catalog_page_keeps_the_notice_and_never_offers_installs():
    text = VIEW.read_text(encoding="utf-8")
    for message in (
        "Authorized use only",
        "Use these tools only on systems and networks you own or have explicit permission to assess.",
        "All categories",
        "Included in this ISO",
        "Not included in this ISO",
        "No tools match your search.",
    ):
        assert f'i18nd("rift_shell_start", "{message}")' in text, message
    # Prompts and status are plain text; catalog data stays untranslated.
    assert "textFormat: Text.PlainText" in text
    assert "text: row.modelData.name" in text
    assert "text: row.modelData.category" in text
    assert "text: row.modelData.description" in text
    # Only an available catalog entry with a launcherId can reach the backend.
    assert "if (tool && tool.available === true && tool.launcherId !== \"\" && view.backend)" in text
    assert "view.backend.launch(tool.launcherId)" in text
    assert "setTimeout" not in text and "Timer" not in text and "Process" not in text
    for word in ("download", "install"):
        assert not re.search(rf'i18nd\("rift_shell_start", "[^"]*{word}', text, re.I), word


def test_probe_checks_a_root_before_enabling(tmp_path):
    tools = {t["id"]: t for t in catalog()["tools"]}

    def run_probe():
        return subprocess.run(
            [sys.executable, str(GENERATOR), "--probe", str(tmp_path)],
            capture_output=True, text=True,
        )

    def add_exec(path):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("#!/bin/sh\n", encoding="utf-8")
        path.chmod(0o755)

    empty = run_probe()
    assert empty.returncode != 0
    assert "absent   42" in empty.stdout

    for tid in ENABLED_IDS:
        cmd = tools[tid]["commands"][0]
        if tid == "netcat":
            # /usr/bin/nc -> /etc/alternatives/nc -> /bin/nc.openbsd, all inside the root
            add_exec(tmp_path / "usr/bin/nc.openbsd")
            (tmp_path / "etc/alternatives").mkdir(parents=True, exist_ok=True)
            os.symlink("/bin/nc.openbsd", tmp_path / "etc/alternatives/nc")
            (tmp_path / "usr/bin").mkdir(parents=True, exist_ok=True)
            os.symlink("/etc/alternatives/nc", tmp_path / "usr/bin/nc")
            os.symlink("usr/bin", tmp_path / "bin")
        elif tid == "impacket":
            add_exec(tmp_path / "usr/share/impacket/script")
            (tmp_path / "usr/local/bin").mkdir(parents=True, exist_ok=True)
            os.symlink("/usr/share/impacket/script", tmp_path / "usr/local/bin/impacket-smbclient")
        elif tid in ("netdiscover", "arp-scan", "john"):
            add_exec(tmp_path / "usr/sbin" / cmd)
        else:
            add_exec(tmp_path / "usr/bin" / cmd)

    full = run_probe()
    assert full.returncode == 0, full.stderr or full.stdout
    assert "present  socat: /usr/bin/socat  launcher=org.rift.cybersecurity.socat.desktop" in full.stdout
    assert "present  netcat: /usr/bin/nc  launcher=org.rift.cybersecurity.netcat.desktop" in full.stdout
    assert "present  impacket: /usr/local/bin/impacket-smbclient  launcher=org.rift.cybersecurity.impacket.desktop" in full.stdout
    assert "absent   17" in full.stdout

    # An enabled tool whose executable is gone is flagged, not linked.
    (tmp_path / "usr/bin/socat").unlink()
    missing = run_probe()
    assert missing.returncode != 0
    assert "enabled tools without an executable in the root: socat" in missing.stderr

    # A catalog tool that appears without a launcher is flagged too.
    add_exec(tmp_path / "usr/bin/socat")
    add_exec(tmp_path / "usr/bin/kismet")
    unlisted = run_probe()
    assert unlisted.returncode != 0
    assert "kismet" in unlisted.stderr and "not enabled" in unlisted.stderr
