#!/usr/bin/env python3
"""Apply the RiftOS neutral icon pack to the drawn icon themes.

The pack holds the 18 neutral app icons (black tile, light ink) that
replace the tinted everyday apps at Rift's original canvas proportions.
This draws them at every size in Rift and links Rift-Dark to them, then
draws the black-tile fallbacks for every remaining everyday app, the
Rift system apps and the menu categories the pack does not cover.

Called by art/icons/lib.py after drawing the base themes; can also be
run alone once the base themes exist:

    python3 art/icons/pack.py [icons-root]
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
THEME = os.path.dirname(os.path.dirname(HERE))
PACK = os.path.join(THEME, "art", "icon-pack", "icons", "svg")
OUT = os.path.join(THEME, "icons")

sys.path.insert(0, HERE)
import apps  # noqa: E402

SIZES = ("16", "22", "24", "32", "48", "scalable")
PX = {"16": 16, "22": 22, "24": 24, "32": 32, "48": 48, "scalable": 64}

PACK_MAP = {
    "settings": ["preferences-system", "systemsettings", "settings"],
    "files": ["system-file-manager", "org.rift.files", "org.kde.dolphin", "file-manager", "files"],
    "firefox": ["firefox"],
    "calendar": ["org.rift.calendar", "calendar"],
    "clock": ["org.rift.clock", "org.kde.kclock", "kclock", "rift-clock", "clock"],
    "control-panel": ["org.rift.controlpanel", "control-panel"],
    "graphics-card": ["org.rift.graphics", "nvidia-settings", "graphics-card"],
    "install-rift-os": ["rift-installer", "org.rift.installer", "system-installer", "calamares", "install-rift-os"],
    "registry-editor": ["org.rift.regedit", "registry-editor"],
    "remote-viewer": ["org.kde.krdc", "krdc", "rift-remote-desktop", "remote-viewer"],
    "run": ["system-run", "run"],
    "scan": ["org.rift.scan", "org.kde.skanpage", "skanpage", "rift-scan", "scan"],
    "store": ["org.rift.store", "system-software-install", "plasma-discover", "plasmadiscover", "store"],
    "task-manager": ["org.kde.plasma-systemmonitor", "plasma-systemmonitor", "utilities-system-monitor", "ksysguard", "task-manager"],
    "music": ["org.kde.elisa", "elisa", "multimedia-audio-player", "music"],
    "media-player": ["org.kde.haruna", "haruna", "video-player", "multimedia-video-player", "media-player"],
    "photos": ["org.kde.gwenview", "gwenview", "multimedia-photo-viewer", "image-viewer", "photos"],
    "terminal": ["org.kde.konsole", "konsole", "utilities-terminal", "terminal"],
}

PACK_CANONICAL = set()
for names in PACK_MAP.values():
    PACK_CANONICAL.update(names)

# The original Rift tile is 42 px on a 48 px canvas (87.5 %); the pack's
# 400 px tile on a 512 px canvas is 78.1 %. Scale the drawing 1.12x about
# the centre so the tile becomes 448 px (87.5 %), leaving 32 px a side.
SCALE = 1.12
OFFSET = 256 - 256 * 1.12


def _fmt(v: float) -> str:
    s = f"{v:.6f}".rstrip("0").rstrip(".")
    return "0" if s in ("", "-0") else s


def _root_attr(root: str, attr: str, value: str) -> str:
    new, n = re.subn(rf'\b{attr}="[^"]*"', f'{attr}="{value}"', root, count=1)
    assert n == 1, (attr, root)
    return new


def scaled_pack_svg(icon: str, n: int = 512) -> str:
    """The pack icon on an n x n grid, with its tile at 87.5 %."""
    text = open(os.path.join(PACK, icon + ".svg"), encoding="utf-8").read()
    root = re.match(r"<svg\b[^>]*>", text).group(0)
    new_root = _root_attr(root, "viewBox", f"0 0 {n} {n}")
    new_root = _root_attr(new_root, "width", str(n))
    new_root = _root_attr(new_root, "height", str(n))
    k = SCALE * n / 512.0
    t = OFFSET * n / 512.0
    g = f'<g transform="matrix({_fmt(k)} 0 0 {_fmt(k)} {_fmt(t)} {_fmt(t)})">'
    body = text[len(root):]
    return new_root + g + body.replace("</svg>", "</g></svg>", 1)


def _write_icon(out: str, theme: str, ctx: str, sd: str, name: str, text: str) -> None:
    if theme == "Rift":
        p = os.path.join(out, "Rift", ctx, sd, name + ".svg")
        os.makedirs(os.path.dirname(p), exist_ok=True)
        if os.path.lexists(p):
            os.remove(p)
        with open(p, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        return
    p = os.path.join(out, "Rift-Dark", ctx, sd, name + ".svg")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    keep_regular = os.path.lexists(p) and not os.path.islink(p)
    if os.path.lexists(p):
        os.remove(p)
    if keep_regular:
        # A base drawing has its own dark version: replace it with the
        # overlay drawing on the same regular-file slot.
        with open(p, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
    else:
        os.symlink(f"../../../Rift/{ctx}/{sd}/{name}.svg", p)


def apply(out: str = OUT) -> dict[str, int]:
    """Overlay the pack and the black-tile fallbacks on out/Rift[-Dark]."""
    pack_count = 0
    for icon, names in PACK_MAP.items():
        for sd in SIZES:
            text = scaled_pack_svg(icon, PX[sd])
            for theme in ("Rift", "Rift-Dark"):
                for name in names:
                    _write_icon(out, theme, "apps", sd, name, text)
                    pack_count += 1

    ink = "#1F1F1F"
    black_tile = ("#303030", ink)

    def draw_everyday(draw, box):
        def make(n):
            s, m, size = apps.tile(n, black_tile)
            b = box if n > 16 else min(0.78, box + 0.1)
            draw(apps.Grid(s, m, size, b), n, ink)
            return s
        return make

    def draw_black(fn):
        def make(n):
            s, m, size = apps.tile(n, black_tile)
            fn(apps.Grid(s, m, size, 0.6), n)
            return s
        return make

    def windows_apps_black(n):
        s, m, size = apps.tile(n, black_tile)
        g = apps.Grid(s, m, size, 0.66)
        g.fill(apps.rrect(1, 3, 22, 18, 2.5))
        g.fill("M1 8H23V6A3 3 0 0 0 20 3H4A3 3 0 0 0 1 6Z", "#E5E5E5")
        if n >= 22:
            g.fill(apps.circle(19.5, 5.5, 0.9), "#E5E5E5")
            g.fill(apps.circle(16.5, 5.5, 0.9), "#E5E5E5", 0.5)
            apps.logo(g, 12, 14.5, 10.0, ink)
        else:
            g.fill(apps.circle(12, 14.5, 3))
        return s

    rift_black = {
        "system-software-update": apps.update,
        "rift-windows-apps": windows_apps_black,
        "rift-app-chooser": apps.app_chooser,
    }
    cat_draws = {
        "applications-development": apps._dev,
        "applications-games": apps._games,
        "applications-graphics": apps._graphics,
        "applications-internet": apps._internet,
        "applications-multimedia": apps._multimedia,
        "applications-office": apps._office,
        "applications-other": apps._other,
        "applications-system": apps._system,
        "applications-utilities": apps._utilities,
    }
    black_apps = {}
    for name, (tone, draw, box) in apps.EVERYDAY.items():
        if name in PACK_CANONICAL:
            continue
        black_apps[name] = draw_everyday(draw, box)
    black_apps.update(rift_black)
    black_cats = {name: draw_black(fn) for name, fn in cat_draws.items()}
    extra_aliases = {
        "system-software-update": ["update", "rift-update", "org.rift.update"],
    }

    black_count = 0
    saved_defaults = apps.tile.__defaults__
    try:
        # Rift's own black-tile apps call tile(n) without colours.
        apps.tile.__defaults__ = (black_tile,)
        entries = list(black_apps.items()) + [
            ("__cat__" + name, make) for name, make in black_cats.items()
        ]
        for name, make in entries:
            is_cat = name.startswith("__cat__")
            real = name[7:] if is_cat else name
            targets = [real]
            if not is_cat:
                targets += extra_aliases.get(real, [])
            ctx = "categories" if is_cat else "apps"
            for sd in SIZES:
                text = make(PX[sd]).text()
                for t in dict.fromkeys(targets):
                    for theme in ("Rift", "Rift-Dark"):
                        _write_icon(out, theme, ctx, sd, t, text)
                        black_count += 1
    finally:
        apps.tile.__defaults__ = saved_defaults

    return {"pack": pack_count, "black_apps": len(black_apps),
            "categories": len(black_cats), "black_files": black_count}


def main() -> int:
    out = sys.argv[1] if len(sys.argv) > 1 else OUT
    counts = apply(out)
    print("pack files:", counts["pack"])
    print("black app icons:", counts["black_apps"],
          "categories:", counts["categories"], "files:", counts["black_files"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
