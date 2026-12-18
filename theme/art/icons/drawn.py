# Icons drawn by hand (in Inkscape or another editor) instead of by code.
#
#   art/icons/drawn/<theme>/<context>/<size>/<name>.svg
#
# lib.py copies these files into icons/ as they are. A Rift-Dark file is
# optional at each size; where there is none, Rift-Dark links to Rift.
#
# Editors save more than the drawing. Before committing a new export, run
#
#   python3 art/icons/drawn.py art/icons/drawn/Rift/places/48/folder.svg ...
#
# which removes the editor's metadata and scripts, and copies each linked
# gradient's stops and settings into the gradient that links to it, so no
# file carries an href (test_icons.py refuses them).
#
# Line icons (the 16, 22 and 24 px places) draw in the text colour, like
# the theme's other line icons: after cleaning, run
#
#   python3 art/icons/drawn.py --scheme light|dark <files>
#
# with the ink the file was drawn in (black for light, white for dark).
# It becomes currentColor with KDE's "current-color-scheme" style sheet, so
# Plasma repaints it in the colour of the surface it sits on.

import copy
import os
import sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "drawn")
SVG = "http://www.w3.org/2000/svg"
XLINK = "http://www.w3.org/1999/xlink"
EDITOR_NS = ("http://www.inkscape.org/namespaces/inkscape",
             "http://sodipodi.sourceforge.net/DTD/sodipodi-0.dtd")
GRADIENTS = ("linearGradient", "radialGradient")
SHARED = ("gradientUnits", "gradientTransform", "spreadMethod")
GEOMETRY = {"linearGradient": ("x1", "y1", "x2", "y2"),
            "radialGradient": ("cx", "cy", "r", "fx", "fy", "fr")}


class Drawn:
    """A hand-drawn file, in the shape lib.write() expects of a drawing."""

    def __init__(self, path: str):
        self.path = path

    def text(self) -> str:
        with open(self.path) as fh:
            return fh.read()


def _size_dir(n: int) -> str:
    return "scalable" if n == 64 else str(n)


def drawing(theme: str, ctx: str, name: str):
    """n -> Drawn, or None at a size that has no file (Rift-Dark then links)."""
    def draw(n: int):
        p = os.path.join(ROOT, theme, ctx, _size_dir(n), name + ".svg")
        return Drawn(p) if os.path.isfile(p) else None
    return draw


def names(theme: str, ctx: str) -> list[str]:
    seen: set[str] = set()
    base = os.path.join(ROOT, theme, ctx)
    if os.path.isdir(base):
        for sd in os.listdir(base):
            seen.update(f[:-4] for f in os.listdir(os.path.join(base, sd)) if f.endswith(".svg"))
    return sorted(seen)


# ------------------------------------------------------------------ cleaner

def _local(tag: str) -> str:
    return tag.split("}", 1)[1] if "}" in tag else tag


def _href(el: ET.Element) -> str | None:
    return el.get(f"{{{XLINK}}}href") or el.get("href")


def _flatten(el: ET.Element, by_id: dict[str, ET.Element], seen: set[str]) -> None:
    ref = _href(el)
    if not ref:
        return
    if not ref.startswith("#"):
        raise ValueError(f"external link {ref!r}")
    base = by_id.get(ref[1:])
    if base is None or _local(base.tag) not in GRADIENTS or ref in seen:
        raise ValueError(f"link {ref!r} is not a gradient of this file")
    _flatten(base, by_id, seen | {ref})
    kinds = (_local(el.tag), _local(base.tag))
    attrs = SHARED + (GEOMETRY[kinds[0]] if kinds[0] == kinds[1] else ())
    for a in attrs:
        if el.get(a) is None and base.get(a) is not None:
            el.set(a, base.get(a))
    if not any(_local(c.tag) == "stop" for c in el):
        for c in base:
            if _local(c.tag) == "stop":
                stop = copy.deepcopy(c)
                stop.attrib.pop("id", None)
                el.append(stop)
    el.attrib.pop(f"{{{XLINK}}}href", None)
    el.attrib.pop("href", None)


def _is_editor(name: str) -> bool:
    return name.startswith("{") and name[1:].split("}", 1)[0] in EDITOR_NS


def clean(path: str) -> None:
    ET.register_namespace("", SVG)
    tree = ET.parse(path)
    root = tree.getroot()
    parents = {c: p for p in root.iter() for c in p}
    for el in list(root.iter()):
        if el in parents and (_is_editor(el.tag) or _local(el.tag) in ("script", "metadata", "meshgradient")):
            parents[el].remove(el)
    by_id = {el.get("id"): el for el in root.iter() if el.get("id")}
    for el in root.iter():
        if _local(el.tag) in GRADIENTS:
            _flatten(el, by_id, set())
        for a in [a for a in el.attrib if _is_editor(a)]:
            del el.attrib[a]
    # the gradients that were only linked to are no longer used
    text = ET.tostring(root, encoding="unicode")
    for parent in list(root.iter()):
        for el in list(parent):
            if _local(el.tag) in GRADIENTS and f"url(#{el.get('id')})" not in text:
                parent.remove(el)
    for el in root.iter():
        el.tail = None
        if len(el) and el.text is not None and not el.text.strip():
            el.text = None
    ET.indent(root, space=" ")
    with open(path, "w") as fh:
        fh.write(ET.tostring(root, encoding="unicode").rstrip() + "\n")


# ------------------------------------------------------------------ scheme

DRAWN_INK = {"light": ("#000000", "rgb(0,0,0)"), "dark": ("#ffffff", "rgb(255,255,255)")}
INK_PROPS = ("fill", "stroke", "stop-color", "color")


def _ink(value: str, mode: str) -> bool:
    return value.strip().lower() in DRAWN_INK[mode]


def scheme(path: str, mode: str) -> None:
    """Draw the file's ink in currentColor, with the theme's style sheet."""
    from symbolic import style
    ET.register_namespace("", SVG)
    tree = ET.parse(path)
    root = tree.getroot()
    for el in root.iter():
        if _local(el.tag) in ("filter", "style") or _local(el.tag).startswith("fe"):
            continue
        used = False
        for a in INK_PROPS:
            if el.get(a) and _ink(el.get(a), mode):
                el.set(a, "currentColor")
                used = True
        decls = [d for d in (el.get("style") or "").split(";") if d.strip()]
        for i, d in enumerate(decls):
            k, _, v = d.partition(":")
            if k.strip() in INK_PROPS and _ink(v, mode):
                decls[i] = f"{k.strip()}:currentColor"
                used = True
        if decls:
            el.set("style", ";".join(decls))
        if used:
            cls = (el.get("class") or "").split()
            if "ColorScheme-Text" not in cls:
                el.set("class", " ".join(cls + ["ColorScheme-Text"]))
    sheet = ET.fromstring(f'<defs xmlns="{SVG}">{style(mode)}</defs>')[0]
    defs = next((c for c in root if _local(c.tag) == "defs"), None)
    if defs is None:
        defs = ET.Element(f"{{{SVG}}}defs")
        root.insert(0, defs)
    for old in [c for c in defs if c.get("id") == "current-color-scheme"]:
        defs.remove(old)
    defs.insert(0, sheet)
    ET.indent(root, space=" ")
    with open(path, "w") as fh:
        fh.write(ET.tostring(root, encoding="unicode").rstrip() + "\n")


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["--scheme"]:
        sys.path.insert(0, HERE)
        for p in args[2:]:
            scheme(p, args[1])
    else:
        for p in args:
            clean(p)
