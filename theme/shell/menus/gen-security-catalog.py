#!/usr/bin/env python3
"""Keep the Start menu's cybersecurity catalog in step with the pack.

The catalog is the 42-tool list of the Rift OS 2.0 cybersecurity pack
(security-catalog/tools.json, copied verbatim from the pack). Start reads
it through the committed QML library plasmoids/org.rift.start/contents/ui/
securitycatalog.js, which this script writes:

    python3 shell/menus/gen-security-catalog.py            # rewrite the library
    python3 shell/menus/gen-security-catalog.py --check    # exit 1 when stale
    python3 shell/menus/gen-security-catalog.py --probe ROOT

A tool is only marked as included when its executable was confirmed in the
image and it has a local launcher in shell/menus; ENABLED is the only place
that grants that. Absent tools stay in the catalog as catalog-only entries
and get no launcher and no install action. --probe scans a root filesystem
(an unpacked image or the package build chroot) and reports what is really
there, without changing anything.
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CATALOG = HERE / "security-catalog" / "tools.json"
OUTPUT = HERE.parent / "plasmoids" / "org.rift.start" / "contents" / "ui" / "securitycatalog.js"

# Existing icons only (Rift's own icon theme, then Breeze). Every category
# gets a fitting one; tools do not carry artwork of their own.
CATEGORY_ICONS = {
    "Reconnaissance": "system-search",
    "OSINT": "applications-internet",
    "Web Security": "security-high",
    "Network Analysis": "utilities-system-monitor",
    "Wireless": "preferences-system-network",
    "Password Auditing": "lock",
    "Forensics": "utilities-log-viewer",
    "Reverse Engineering": "applications-engineering",
    "Malware Analysis": "tools-report-bug",
    "Vulnerability Assessment": "security-medium",
    "Fuzzing": "applications-development",
    "Active Directory Auditing": "preferences-system",
    "Reporting": "view-list-details",
    "Utilities": "utilities-terminal",
}
DEFAULT_ICON = "applications-other"

# Tools verified present in the image and given a clickable launcher there.
# Everything else in the pack is catalog-only: shown as "Not included in
# this ISO", with no launcher. Never add an entry here without the local
# executable in the image and the matching shell/menus desktop file.
ENABLED = {
    "nmap": "org.rift.cybersecurity.nmap.desktop",
    "netdiscover": "org.rift.cybersecurity.netdiscover.desktop",
    "arp-scan": "org.rift.cybersecurity.arp-scan.desktop",
    "recon-ng": "org.rift.cybersecurity.recon-ng.desktop",
    "nikto": "org.rift.cybersecurity.nikto.desktop",
    "whatweb": "org.rift.cybersecurity.whatweb.desktop",
    "wireshark": "org.rift.cybersecurity.wireshark.desktop",
    "tcpdump": "org.rift.cybersecurity.tcpdump.desktop",
    "tshark": "org.rift.cybersecurity.tshark.desktop",
    "aircrack-ng": "org.rift.cybersecurity.aircrack-ng.desktop",
    "john": "org.rift.cybersecurity.john.desktop",
    "hashcat": "org.rift.cybersecurity.hashcat.desktop",
    "autopsy": "org.rift.cybersecurity.autopsy.desktop",
    "sleuthkit": "org.rift.cybersecurity.sleuthkit.desktop",
    "foremost": "org.rift.cybersecurity.foremost.desktop",
    "radare2": "org.rift.cybersecurity.radare2.desktop",
    "yara": "org.rift.cybersecurity.yara.desktop",
    "greenbone": "org.rift.cybersecurity.greenbone.desktop",
    "aflpp": "org.rift.cybersecurity.aflpp.desktop",
    "libfuzzer": "org.rift.cybersecurity.libfuzzer.desktop",
    "impacket": "org.rift.cybersecurity.impacket.desktop",
    "binwalk": "org.rift.cybersecurity.binwalk.desktop",
    "steghide": "org.rift.cybersecurity.steghide.desktop",
    "netcat": "org.rift.cybersecurity.netcat.desktop",
    "socat": "org.rift.cybersecurity.socat.desktop",
}

# Where an image keeps executables. Probe looks at the same places a login
# shell would, under the given root.
BIN_DIRS = ("usr/bin", "usr/sbin", "bin", "sbin", "usr/local/bin", "usr/local/sbin")


def fail(message):
    print(f"gen-security-catalog.py: {message}", file=sys.stderr)
    return 1


def load_catalog():
    data = json.loads(CATALOG.read_text(encoding="utf-8"))
    tools = data.get("tools")
    if not isinstance(tools, list):
        raise ValueError("tools must be a list")
    if data.get("tool_count") != len(tools):
        raise ValueError("tool_count does not match the number of tools")
    seen = set()
    categories = []
    for tool in tools:
        for key in ("id", "name", "category", "description"):
            if not isinstance(tool.get(key), str) or not tool[key]:
                raise ValueError(f"tool {tool.get('id', '?')}: missing {key}")
        if not isinstance(tool.get("commands"), list) or not tool["commands"]:
            raise ValueError(f"tool {tool['id']}: missing commands")
        if not all(isinstance(c, str) and c for c in tool["commands"]):
            raise ValueError(f"tool {tool['id']}: bad command")
        if tool.get("launch") not in ("terminal", "gui"):
            raise ValueError(f"tool {tool['id']}: launch must be terminal or gui")
        if tool["id"] in seen:
            raise ValueError(f"duplicate tool id: {tool['id']}")
        seen.add(tool["id"])
        if tool["category"] not in categories:
            categories.append(tool["category"])
    for tid, desktop in ENABLED.items():
        if tid not in seen:
            raise ValueError(f"ENABLED names unknown tool: {tid}")
        entry = HERE / desktop
        if not entry.is_file():
            raise ValueError(f"ENABLED launcher is missing: shell/menus/{desktop}")
        text = entry.read_text(encoding="utf-8")
        m = re.search(r"^Exec=(.+)$", text, re.M)
        if not m:
            raise ValueError(f"{desktop}: no Exec=")
        exe = m.group(1).split()[0]
        tool = next(t for t in tools if t["id"] == tid)
        if exe not in tool["commands"]:
            raise ValueError(f"{desktop}: Exec {exe!r} is not a command of {tid}")
        if "Terminal=true" not in text and tool["launch"] == "terminal":
            raise ValueError(f"{desktop}: terminal tool must use Terminal=true")
        if "Terminal=true" in text and tool["launch"] != "terminal":
            raise ValueError(f"{desktop}: GUI tool must not use Terminal=true")
    return data, tools, categories


def render(data, tools, categories):
    records = []
    for tool in tools:
        desktop = ENABLED.get(tool["id"], "")
        records.append({
            "id": tool["id"],
            "name": tool["name"],
            "category": tool["category"],
            "description": tool["description"],
            "commands": tool["commands"],
            "launch": tool["launch"],
            "icon": CATEGORY_ICONS.get(tool["category"], DEFAULT_ICON),
            "available": bool(desktop),
            "launcherId": desktop,
        })
    lines = [
        "// Generated by shell/menus/gen-security-catalog.py from",
        "// shell/menus/security-catalog/tools.json. Do not edit: change the",
        "// catalog or the generator and run it again.",
        ".pragma library",
        "",
        "var catalogVersion = " + json.dumps(data.get("catalog_version", ""), ensure_ascii=False),
        "var osTarget = " + json.dumps(data.get("os_target", ""), ensure_ascii=False),
        "var toolCount = " + json.dumps(len(records)),
        "",
        "// The categories in catalog order; names are catalog data, never translated.",
        "var categories = " + json.dumps(categories, ensure_ascii=False, indent=4),
        "",
        "// Every tool of the pack, with its catalog fields verbatim and its",
        "// local status. Only available tools have a launcherId.",
        "var tools = " + json.dumps(records, ensure_ascii=False, indent=4),
        "",
        "function normalize(value) {",
        "    return String(value === undefined || value === null ? \"\" : value).toLowerCase()",
        "}",
        "",
        "function matches(tool, query, category) {",
        "    if (category && tool.category !== category)",
        "        return false",
        "    var q = normalize(query).trim()",
        "    if (q === \"\")",
        "        return true",
        "    var haystack = normalize([tool.name, tool.category, tool.description, tool.id, tool.commands.join(\" \")].join(\" \"))",
        "    var words = q.split(/\\s+/)",
        "    for (var i = 0; i < words.length; ++i) {",
        "        if (haystack.indexOf(words[i]) < 0)",
        "            return false",
        "    }",
        "    return true",
        "}",
        "",
        "// Tools matching a free-text query and an optional exact category, in catalog order.",
        "function filter(query, category) {",
        "    var out = []",
        "    for (var i = 0; i < tools.length; ++i) {",
        "        if (matches(tools[i], query, category))",
        "            out.push(tools[i])",
        "    }",
        "    return out",
        "}",
        "",
        "function toolById(id) {",
        "    for (var i = 0; i < tools.length; ++i) {",
        "        if (tools[i].id === id)",
        "            return tools[i]",
        "    }",
        "    return null",
        "}",
        "",
        "function availableTools() {",
        "    return tools.filter(function (tool) { return tool.available })",
        "}",
        "",
    ]
    return "\n".join(lines), records


def resolve_in_root(root, relative):
    """Follow a path and its symlinks inside root, never against the host.

    Image symlinks such as /usr/bin/nc -> /etc/alternatives/nc -> /bin/nc.openbsd
    are absolute inside the image; resolving them from the build host would
    look at the host's /etc and /bin instead of the root being probed.
    Returns None for a symlink loop.
    """
    parts = [p for p in Path(relative).parts if p not in ("", "/", ".")]
    resolved = []
    hops = 0
    while parts:
        part = parts.pop(0)
        if part == "..":
            if resolved:
                resolved.pop()
            continue
        candidate = root.joinpath(*resolved, part)
        if candidate.is_symlink():
            hops += 1
            if hops > 40:
                return None
            target = os.readlink(candidate)
            target_parts = [p for p in Path(target).parts if p not in ("", "/", ".")]
            if target.startswith("/"):
                resolved = []
            parts = target_parts + parts
        else:
            resolved.append(part)
    return root.joinpath(*resolved)


def probe(root):
    root = Path(root)
    if not root.is_dir():
        return fail(f"probe root is not a directory: {root}")
    present = {}
    for tool in json.loads(CATALOG.read_text(encoding="utf-8"))["tools"]:
        found = []
        for command in tool["commands"]:
            for rel in BIN_DIRS:
                path = resolve_in_root(root, f"{rel}/{command}")
                if path is not None and path.is_file() and path.stat().st_mode & 0o111:
                    found.append("/" + rel + "/" + command)
                    break
            if found:
                break
        if found:
            present[tool["id"]] = found[0]
    print(f"probed {root}:")
    for tool_id in present:
        desktop = ENABLED.get(tool_id, "")
        print(f"  present  {tool_id}: {present[tool_id]}  launcher={desktop or 'NONE'}")
    missing_launchers = [tid for tid in ENABLED if tid not in present]
    unlisted = [tid for tid in present if tid not in ENABLED]
    absent = len(json.loads(CATALOG.read_text(encoding="utf-8"))["tools"]) - len(present)
    print(f"  absent   {absent}")
    if missing_launchers:
        print("enabled tools without an executable in the root: " + ", ".join(missing_launchers), file=sys.stderr)
    if unlisted:
        print("executables present but not enabled (no launcher yet): " + ", ".join(unlisted), file=sys.stderr)
    return 1 if (missing_launchers or unlisted) else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="exit 1 when the committed library is stale")
    parser.add_argument("--probe", metavar="ROOT", help="scan a root filesystem for the catalog's commands")
    args = parser.parse_args()
    if args.probe:
        return probe(args.probe)
    try:
        data, tools, categories = load_catalog()
    except (OSError, ValueError) as exc:
        return fail(str(exc))
    content, _ = render(data, tools, categories)
    if args.check:
        if not OUTPUT.is_file() or OUTPUT.read_text(encoding="utf-8") != content:
            return fail(f"{OUTPUT.relative_to(HERE.parent.parent)} is stale: run shell/menus/gen-security-catalog.py")
        print(f"security catalog is current: {len(tools)} tools, {len(ENABLED)} enabled")
        return 0
    OUTPUT.write_text(content, encoding="utf-8", newline="\n")
    print(f"wrote {OUTPUT}: {len(tools)} tools, {sum(1 for t in tools if t['id'] in ENABLED)} enabled")
    return 0


if __name__ == "__main__":
    sys.exit(main())
