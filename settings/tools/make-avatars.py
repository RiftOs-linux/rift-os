#!/usr/bin/env python3
# The account pictures to pick from in Accounts > Your info. Drawn here,
# committed under data/icons-avatars. A shape in soft white on a Rift
# gradient; run this again to change them.
#
#   tools/make-avatars.py [output folder]
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFilter

SIZE = 256
SCALE = 4
S = SIZE * SCALE
INK = (238, 238, 238, 255)


def gradient(top, bottom):
    image = Image.new("RGB", (S, S))
    pixels = image.load()
    for y in range(S):
        for x in range(S):
            t = (x + y) / (2 * S - 2)
            pixels[x, y] = tuple(round(a + (b - a) * t) for a, b in zip(top, bottom))
    return image


def glow(image, centre, radius, colour):
    layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    x, y = centre
    draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=colour)
    layer = layer.filter(ImageFilter.GaussianBlur(radius * 0.6))
    image.paste(layer, (0, 0), layer)


def _rounded_poly(points, radius, steps=8):
    out = []
    n = len(points)
    for i, (x, y) in enumerate(points):
        pvx, pvy = points[(i - 1) % n]
        nvx, nvy = points[(i + 1) % n]
        ax, ay = pvx - x, pvy - y
        bx, by = nvx - x, nvy - y
        la, lb = math.hypot(ax, ay) or 1.0, math.hypot(bx, by) or 1.0
        rr = min(radius, 0.45 * la, 0.45 * lb)
        p0 = (x + ax / la * rr, y + ay / la * rr)
        p2 = (x + bx / lb * rr, y + by / lb * rr)
        for k in range(steps + 1):
            t = k / steps
            u = 1 - t
            out.append((u * u * p0[0] + 2 * u * t * x + t * t * p2[0],
                        u * u * p0[1] + 2 * u * t * y + t * t * p2[1]))
    return out


def logo(d):
    c = S / 2
    w, h = S * 0.46, S * 0.39
    outer = _rounded_poly([(c, c - h / 2), (c + w / 2, c + h / 2),
                           (c - w / 2, c + h / 2)], w * 0.14)
    hole = _rounded_poly([(c + w * 0.01, c - h * 0.08),
                          (c - w * 0.33, c + h * 0.22),
                          (c + w * 0.21, c + h * 0.22)], w * 0.035)
    d.polygon(outer, fill=INK)
    d.polygon(hole, fill=(0, 0, 0, 0))


def moon(d):
    c, r = S / 2, S * 0.27
    d.ellipse((c - r, c - r, c + r, c + r), fill=INK)
    x, y = c + r * 0.45, c - r * 0.3
    k = r * 0.86
    d.ellipse((x - k, y - k, x + k, y + k), fill=(0, 0, 0, 0))


def star(d):
    c, outer, inner = S / 2, S * 0.3, S * 0.09
    points = []
    for i in range(8):
        r = outer if i % 2 == 0 else inner
        a = i * math.pi / 4 - math.pi / 2
        points.append((c + r * math.cos(a), c + r * math.sin(a)))
    d.polygon(points, fill=INK)


def mountain(d):
    b = S * 0.72
    d.polygon([(S * 0.14, b), (S * 0.42, S * 0.3), (S * 0.62, b)], fill=INK)
    d.polygon([(S * 0.46, b), (S * 0.66, S * 0.44), (S * 0.86, b)], fill=(238, 238, 238, 170))


def wave(d):
    for row, alpha in ((0.38, 255), (0.5, 200), (0.62, 140)):
        points = []
        for i in range(101):
            x = S * 0.16 + S * 0.68 * i / 100
            points.append((x, S * row + S * 0.05 * math.sin(i / 100 * 2 * math.pi * 1.5)))
        d.line(points, fill=(238, 238, 238, alpha), width=int(S * 0.045), joint="curve")


def planet(d):
    c, r = S / 2, S * 0.17
    d.ellipse((c - r, c - r, c + r, c + r), fill=INK)
    points = []
    for i in range(121):
        a = i / 120 * 2 * math.pi
        x, y = S * 0.34 * math.cos(a), S * 0.09 * math.sin(a)
        t = -0.4
        points.append((c + x * math.cos(t) - y * math.sin(t), c + x * math.sin(t) + y * math.cos(t)))
    d.line(points, fill=INK, width=int(S * 0.022), joint="curve")


def leaf(d):
    points = []
    for i in range(61):
        t = i / 60
        points.append((S * (0.26 + 0.48 * t), S * (0.74 - 0.48 * t) - S * 0.16 * math.sin(t * math.pi)))
    for i in range(61):
        t = 1 - i / 60
        points.append((S * (0.26 + 0.48 * t), S * (0.74 - 0.48 * t) + S * 0.16 * math.sin(t * math.pi)))
    d.polygon(points, fill=INK)


def bolt(d):
    d.polygon([(S * 0.56, S * 0.18), (S * 0.3, S * 0.56), (S * 0.47, S * 0.56),
               (S * 0.42, S * 0.82), (S * 0.7, S * 0.42), (S * 0.52, S * 0.42)], fill=INK)


PICTURES = [
    ("eye", (49, 49, 49), (16, 16, 16), logo),
    ("moon", (43, 43, 43), (91, 91, 91), moon),
    ("star", (107, 107, 107), (129, 129, 129), star),
    ("mountain", (65, 65, 65), (20, 90, 130), mountain),
    ("wave", (24, 70, 160), (91, 91, 91), wave),
    ("planet", (68, 68, 68), (37, 37, 37), planet),
    ("leaf", (24, 110, 100), (66, 66, 66), leaf),
    ("bolt", (104, 104, 104), (74, 74, 74), bolt),
]


def main(argv):
    out = argv[1] if len(argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "icons-avatars")
    os.makedirs(out, exist_ok=True)
    for name, top, bottom, shape in PICTURES:
        image = gradient(top, bottom).convert("RGBA")
        glow(image, (S * 0.25, S * 0.2), S * 0.28, (129, 129, 129, 90))
        mark = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        shape(ImageDraw.Draw(mark))
        image.paste(mark, (0, 0), mark)
        image.resize((SIZE, SIZE), Image.LANCZOS).convert("RGB").save(os.path.join(out, name + ".png"), optimize=True)


if __name__ == "__main__":
    main(sys.argv)
