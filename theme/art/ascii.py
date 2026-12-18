#!/usr/bin/env python3
#
# The Rift logo as half-block text, for fastfetch and anything else that
# runs in a terminal. Drawn from art/logo/rift-logo-source.png, one
# character per 1x2 pixels. $1 to $4 follow the logo's gradient, dark gray
# to light gray (fastfetch fills in the colours).
#
#   python3 art/ascii.py > fetch/rift.txt

import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import logo  # noqa: E402

COLS = 36
INK = 110            # alpha over which a pixel is part of the logo


def picture(cols=COLS):
    im = logo.ink()
    rows2 = round(cols * im.height / im.width / 2) * 2
    return im.resize((cols, rows2), Image.BOX)


def bands(im):
    """Each inked pixel's place on the dark-to-light gray gradient, 1 to 4:
    the red channel is what grows from the logo's dark gray to its light gray."""
    px = im.load()
    reds = [px[x, y][0] for x in range(im.width) for y in range(im.height) if px[x, y][3] > INK]
    lo, hi = min(reds), max(reds)
    out = {}
    for x in range(im.width):
        for y in range(im.height):
            r, g, b, a = px[x, y]
            if a > INK:
                out[x, y] = 1 + min(3, int(4 * (r - lo) / max(1, hi - lo + 1)))
    return out


def text(cols=COLS):
    im = picture(cols)
    cls = bands(im)
    lines = []
    for row in range(im.height // 2):
        line, colour = "", 0
        for x in range(im.width):
            top, bot = cls.get((x, row * 2), 0), cls.get((x, row * 2 + 1), 0)
            c = top or bot
            if c == 0:
                line += " "
                continue
            if c != colour:
                line += f"${c}"
                colour = c
            line += "█" if top and bot else ("▀" if top else "▄")
        lines.append(line.rstrip())
    while lines and not lines[-1]:
        lines.pop()
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    sys.stdout.write(text())
