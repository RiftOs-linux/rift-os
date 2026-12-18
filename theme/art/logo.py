#!/usr/bin/env python3
"""Writes every picture of the Rift logo from art/logo/rift-logo-source.png.

    python3 art/logo.py [repo-root]

The logo is the cut triangle (dark gray to light gray, transparent background).
It is cropped to its ink, padded to a square and resized with Lanczos, so
the same drawing sits in the icon sizes, the sign-in screen, GRUB, the
installer and the other repositories (when ../installer, ../files, ../account
and ../settings are next to this one).
"""
import os
import sys
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(HERE, "logo", "rift-logo-source.png")


def ink():
    im = Image.open(SRC).convert("RGBA")
    return im.crop(im.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox())


def square(size, pad=0.06, canvas=None):
    """The logo centred in a size x size (or canvas) transparent picture."""
    im = ink()
    w, h = canvas or (size, size)
    k = min(w, h) * (1 - 2 * pad) / max(im.size)
    im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out.alpha_composite(im, ((w - im.width) // 2, (h - im.height) // 2))
    return out


def save(im, *path):
    p = os.path.join(*path)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    im.save(p, optimize=True)


def main():
    sib = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.dirname(ROOT)
    for n in (16, 22, 24, 32, 48, 64, 96, 128, 256, 512):
        save(square(n, 0.04 if n <= 32 else 0.06), ROOT, "assets", "icons", f"rift-eye-{n}.png")
    save(square(1024), ROOT, "assets", "logo", "rift-eye.png")
    save(square(0, canvas=(1000, 850)), ROOT, "assets", "logo", "rift-logo.png")
    save(square(0, canvas=(1000, 850)), ROOT, "assets", "logo", "rift-logo-night.png")
    save(square(320), ROOT, "assets", "plymouth", "eye.png")
    save(square(768), ROOT, "plymouth", "rift", "eye.png")
    save(square(220, 0.04), ROOT, "grub", "rift", "logo.png")
    save(square(32, 0.04), ROOT, "grub", "rift", "icons", "rift.png")
    for rel, n in (("installer/etc/calamares/branding/rift/logo.png", 256),
                   ("files/logo.png", 128),
                   ("account/server/static/rift-eye.png", 96)):
        if os.path.isdir(os.path.join(sib, rel.split("/")[0])):
            save(square(n), sib, rel)
    if os.path.isdir(os.path.join(sib, "installer")):
        save(square(128, 0.06), sib, "installer/etc/calamares/branding/rift/icon.png")
        save(square(0, canvas=(1000, 850)), sib,
             "installer/etc/calamares/branding/rift/welcome.png")


if __name__ == "__main__":
    main()
