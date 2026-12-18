#!/usr/bin/env python3
"""Draws the wordmark of the boot animation: the letters of "Rift OS".

    python3 art/wordmark.py [theme-root]

The theme used to borrow the nine letters of the old wordmark from a
video frame.  This draws the six letters of "Rift OS" with Inter
SemiBold, in the same place under the triangle: same baseline, same
horizontal centre, same cap height as the old wordmark, so the logo
animation keeps its proportions.

Writes plymouth/rift/logo-l<0-5>.png and logo-lw<0-5>.png (the same
letters in white, the sheen layer), deletes the leftover l6..l8, and
replaces the L_* lines and the two 9-letter loops in rift.script.in and
rift.script.  The animation curves keep their 32 columns; the last
three letter columns are simply no longer read (the old video had nine
letters).

Run it after art/logo_boot.py, which regenerates the triangle pieces and
the curves.
"""
import json
import os
import re
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
THEME = os.path.dirname(HERE)
OUT = os.path.join(THEME, "plymouth", "rift")
GEO = os.path.join(HERE, "logo", "geometry.json")

TEXT = "Rift OS"
FONT = os.environ.get("RIFT_WORDMARK_FONT",
                      "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf")
CAP = 72          # cap height of the old wordmark, video pixels
BASELINE = 1312   # old wordmark baseline, video pixels
CENTER_X = 543    # old wordmark ink centre, video pixels
TRACKING = 6      # air between the letters, video pixels
SCALE = 1.35      # same oversampling as the triangle pieces
WHITE = (255, 255, 255, 255)
# the old wordmark ran from this dark gray at its left ink edge to this gray at
# its right ink edge; the new letters take the same gradient across their span
LEFT_GRAY = (57, 57, 57)
RIGHT_GRAY = (100, 100, 100)


def gradient(x, left, right):
    t = max(0.0, min(1.0, (x - left) / (right - left)))
    return tuple(round(LEFT_GRAY[i] + (RIGHT_GRAY[i] - LEFT_GRAY[i]) * t) for i in range(3))


def render_letters():
    """Returns [(x, y, w, h, image)] in video pixels, spaces skipped."""
    probe = ImageFont.truetype(FONT, 100)
    x0, y0, x1, y1 = probe.getbbox("H", anchor="ls")
    size = round(100 * CAP / (y1 - y0))
    font = ImageFont.truetype(FONT, size)
    space = font.getlength(" ") + TRACKING
    glyphs = []
    cursor = 0.0
    for ch in TEXT:
        if ch == " ":
            cursor += space
            continue
        adv = font.getlength(ch)
        glyphs.append((ch, cursor))
        cursor += adv + TRACKING
    # centre the ink, not the advances
    boxes = []
    for ch, x in glyphs:
        b = font.getbbox(ch, anchor="ls")
        boxes.append((x + b[0], b[1], x + b[2], b[3]))
    left = min(b[0] for b in boxes)
    right = max(b[2] for b in boxes)
    shift = CENTER_X - (left + right) / 2
    ink_left, ink_right = left + shift, right + shift
    out = []
    for (ch, x) in glyphs:
        b = font.getbbox(ch, anchor="ls")
        w, h = int(b[2] - b[0]), int(b[3] - b[1])
        canvas = Image.new("L", (w + 8, h + 8), 0)
        d = ImageDraw.Draw(canvas)
        d.text((4 - b[0], 4 - b[1]), ch, font=font, fill=255, anchor="ls")
        alpha = canvas.crop((4, 4, 4 + w, 4 + h))
        # same gradient across the whole wordmark: colour each pixel by the
        # video x it will occupy, not by the letter it belongs to
        gx = round(b[0] + x + shift)
        rgb = Image.new("RGB", (w, h))
        put = rgb.load()
        for px in range(w):
            colour = gradient(gx + px, ink_left, ink_right)
            for py in range(h):
                put[px, py] = colour
        img = rgb.convert("RGBA")
        img.putalpha(alpha)
        out.append((gx, BASELINE + b[1], w, h, img))
    return out


def patch_script(path, letters):
    text = open(path).read()
    lines = []
    for j, (x, y, w, h, _) in enumerate(letters):
        lines.append("L_X[%d] = %d; L_Y[%d] = %d; L_W[%d] = %d; L_H[%d] = %d;"
                     % (j, x, j, y, j, w, j, h))
    text = re.sub(r"(?m)^L_X\[\d+\] = .*\n", "", text)
    anchor = "BLOCK_H = "
    at = text.index(anchor)
    text = text[:at] + "\n".join(lines) + "\n" + text[at:]
    text = text.replace("for (j = 0; j < 9; j++)", "for (j = 0; j < 6; j++)")
    open(path, "w").write(text)


def block(letters):
    geo = json.load(open(GEO))
    xs0, ys0, xs1, ys1 = [], [], [], []
    for i, (x, y, w, h) in enumerate(geo["pieces"]):
        im = Image.open(os.path.join(OUT, f"logo-p{i}.png")).getchannel("A")
        bb = im.point(lambda v: 255 if v > 8 else 0).getbbox()
        xs0.append(x + bb[0] / SCALE)
        ys0.append(y + bb[1] / SCALE)
        xs1.append(x + bb[2] / SCALE)
        ys1.append(y + bb[3] / SCALE)
    for j, (x, y, w, h, _) in enumerate(letters):
        im = Image.open(os.path.join(OUT, f"logo-l{j}.png")).getchannel("A")
        bb = im.point(lambda v: 255 if v > 8 else 0).getbbox()
        xs0.append(x + bb[0] / SCALE)
        ys0.append(y + bb[1] / SCALE)
        xs1.append(x + bb[2] / SCALE)
        ys1.append(y + bb[3] / SCALE)
    return (max(ys1) - min(ys0), (min(xs0) + max(xs1)) / 2,
            (min(ys0) + max(ys1)) / 2)


def main(root=None):
    global OUT, GEO
    if root:
        OUT = os.path.join(os.path.abspath(root), "plymouth", "rift")
        GEO = os.path.join(os.path.abspath(root), "art", "logo", "geometry.json")
    letters = render_letters()
    for j, (x, y, w, h, img) in enumerate(letters):
        big = img.resize((round(w * SCALE), round(h * SCALE)), Image.LANCZOS)
        big.save(os.path.join(OUT, f"logo-l{j}.png"), optimize=True)
        white = Image.new("RGBA", big.size, WHITE)
        white.putalpha(big.getchannel("A"))
        white.save(os.path.join(OUT, f"logo-lw{j}.png"), optimize=True)
    for j in range(len(letters), 9):
        for name in (f"logo-l{j}.png", f"logo-lw{j}.png"):
            p = os.path.join(OUT, name)
            if os.path.exists(p):
                os.unlink(p)
    h, cx, cy = block(letters)
    for name in ("rift.script.in", "rift.script"):
        path = os.path.join(OUT, name)
        patch_script(path, letters)
        text = open(path).read()
        text = re.sub(r"(?m)^BLOCK_H = .*\n", "BLOCK_H = %.1f;\n" % h, text)
        text = re.sub(r"(?m)^BLOCK_CX = .*\n", "BLOCK_CX = %.1f;\n" % cx, text)
        text = re.sub(r"(?m)^BLOCK_CY = .*\n", "BLOCK_CY = %.1f;\n" % cy, text)
        open(path, "w").write(text)
    geo = json.load(open(GEO))
    geo["letters"] = [[x, y, w, h] for x, y, w, h, _ in letters]
    geo["block"] = [h, cx, cy]
    json.dump(geo, open(GEO, "w"), indent=1)
    print("wordmark: %d letters, block %.1f %.1f %.1f" % (len(letters), h, cx, cy))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
