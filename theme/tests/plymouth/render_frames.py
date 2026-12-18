#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Draws the boot screen of plyscript.py to pictures, to look at them.

    python3 tests/plymouth/render_frames.py out-dir [video.mp4]

Writes one picture per sample time and a contact sheet. With the owner's
video it puts the matching video frame (scaled the same) beside each one
and prints the mean difference, which is how the curves were checked."""
import subprocess
import subprocess as sp
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
from plyscript import Plymouth  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
THEME = REPO / "plymouth" / "rift"
W, H = 1280, 720


def script_text():
    import os, tempfile
    root = Path(tempfile.mkdtemp())
    (root / "usr/share/plymouth/themes").mkdir(parents=True)
    (root / "usr/share/plymouth/themes/rift").symlink_to(THEME)
    return subprocess.run(["sh", str(REPO / "initramfs/rift-plymouth"), "render", "en", ""],
                          env={"PATH": "/usr/bin:/bin", "RIFT_PLYMOUTH_ROOT": str(root)},
                          capture_output=True, text=True, check=True).stdout


def compose(p, size):
    img = Image.new("RGB", size, (5, 6, 12))
    sx, sy, sw, sh = p.screens[0]
    for s in sorted(p.live_sprites(), key=lambda s: s.z):
        if s.img is None or s.opacity <= 0:
            continue
        pil = s.img.pil.convert("RGBA")
        if s.opacity < 1:
            a = pil.getchannel("A").point(lambda v: int(v * s.opacity))
            pil.putalpha(a)
        img.paste(pil.convert("RGB"), (int(s.x) - sx, int(s.y) - sy), pil)
    return img


def video_frame(video, n):
    raw = sp.run(["ffmpeg", "-loglevel", "error", "-i", video, "-vf", f"select=eq(n\\,{n})", "-frames:v", "1",
                  "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return Image.fromarray(np.frombuffer(raw, np.uint8).reshape(1920, 1080, 3))


def main(out, video=None, times=(0, 30, 60, 90, 120, 150, 165, 175, 185, 200, 230)):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    p = Plymouth(script_text(), THEME, [(W, H)], mode="boot")
    t = 0
    tiles = []
    for want in times:
        p.frames(want - t)
        t = want
        mine = compose(p, (W, H))
        mine.save(out / f"boot-{want:03d}.png")
        row = [mine.resize((W // 3, H // 3))]
        if video:
            u = p.globals["u"] if "u" in p.globals else None
            # the video block (1080 wide) scaled by u, its middle on the screen's
            vf = video_frame(video, want)
            u = p.eval_global("u") if hasattr(p, "eval_global") else H * 0.36 / 811
            box = (538.5 - W / 2 / u, 931.5 - H / 2 / u, 538.5 + W / 2 / u, 931.5 + H / 2 / u)
            vc = vf.crop(tuple(round(v) for v in box)).resize((W, H), Image.LANCZOS)
            vc.save(out / f"video-{want:03d}.png")
            a = np.asarray(mine, np.float32)
            b = np.asarray(vc, np.float32)
            print(f"t={want:3d}  mean difference {abs(a - b).mean():.2f}/255")
            row.append(vc.resize((W // 3, H // 3)))
        tiles.append(row)
    cols = len(tiles[0])
    sheet = Image.new("RGB", (cols * W // 3 * 2, ((len(tiles) + 1) // 2) * H // 3))
    for i, row in enumerate(tiles):
        for c, im in enumerate(row):
            sheet.paste(im, (((i % 2) * cols + c) * W // 3, (i // 2) * H // 3))
    sheet.save(out / "sheet.png")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
