#!/usr/bin/env python3
"""Measures the boot animation in the owner's source video, one number
per element and per frame, and writes art/logo/curves.json.

    python3 art/logo_analyse.py rift-os-tiktok.mp4

Elements: the four pieces of the triangle (dx, dy, scale), the halo
(brightness, radius), the white sheen on each piece and on each letter,
and the vertical jump of each letter of "Rift OS". Needs numpy, scipy,
opencv and ffmpeg. The video is 1080x1920 at 60 fps, 720 frames, and its
last frame meets its first, so the curves are a loop.
"""
import json
import subprocess
import sys

import cv2
import numpy as np
from scipy import ndimage as ndi

W, H = 1080, 1920
X0, X1, Y0, Y1 = 120, 960, 420, 1450          # the part of the frame we read
TRI_Y = 1190                                  # triangle above, text below
INK = 85                                      # brightest channel of a lit pixel


def frames(path):
    p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-i", path, "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    n = W * H * 3
    while True:
        b = p.stdout.read(n)
        if len(b) < n:
            return
        yield np.frombuffer(b, np.uint8).reshape(H, W, 3)[Y0:Y1, X0:X1].astype(np.float32)


def letter_windows(first):
    """x ranges of the nine letters of frame 0 (the i dot joins its stem)."""
    t = first[TRI_Y - Y0 + 20:, :].max(2) > INK
    xs = np.where(t.any(0))[0]
    runs, start = [], xs[0]
    for a, b in zip(xs, xs[1:]):
        if b - a > 1:
            runs.append((start, a))
            start = b
    runs.append((start, xs[-1]))
    return runs


def windows_of(mask, grow):
    """Bounding box (x0, y0, x1, y1) of each of the four biggest blobs."""
    lab, n = ndi.label(mask)
    out = []
    for i in range(1, n + 1):
        m = lab == i
        a = int(m.sum())
        if a > 3000:
            ys, xs = np.where(m)
            out.append((a, int(xs.min()) - grow, int(ys.min()) - grow, int(xs.max()) + grow, int(ys.max()) + grow, m))
    return sorted(out, key=lambda o: o[1] * 0 + o[2])


def shift(ref, cur, box):
    """How far the picture in box moved from ref to cur (sub-pixel)."""
    x0, y0, x1, y1 = box
    a, b = ref[y0:y1, x0:x1], cur[y0:y1, x0:x1]
    w = cv2.createHanningWindow((a.shape[1], a.shape[0]), cv2.CV_32F)
    (dx, dy), resp = cv2.phaseCorrelate(a, b, w)
    return float(dx), float(dy), float(resp)


LOOP = 240      # the source repeats every 4 s: 240 frames of the 720


def main(path):
    data = {"fps": 60, "frames": LOOP, "pieces": [], "halo": [], "sheen_piece": [],
            "sheen_letter": [], "letter": []}
    ref = None
    for k, f in enumerate(frames(path)):
        if k >= LOOP:
            break
        mx = f.max(2)
        white = f.min(2)
        if ref is None:
            ref = mx.copy()
            tri = ref[: TRI_Y - Y0] > INK
            blobs = windows_of(tri, 40)
            data["origin"] = [X0, Y0]
            data["piece_base"] = [[int(b[0]), (b[1] + b[3]) // 2, (b[2] + b[4]) // 2] for b in blobs]
            masks = [ndi.binary_erosion(b[5], iterations=18) for b in blobs]
            wins = letter_windows(f)
            data["letter_windows"] = [[int(a), int(b)] for a, b in wins]
            lbase = TRI_Y - Y0 + 20
            ys = np.where((ref[lbase:] > INK).any(1))[0]
            data["text_rows"] = [int(lbase + ys.min()), int(lbase + ys.max())]
            lbox = [(max(a - 14, 0), data["text_rows"][0] - 30, b + 15, data["text_rows"][1] + 30) for a, b in wins]
        data["pieces"].append([[round(v, 2) for v in shift(ref, mx, (max(b[1], 0), max(b[2], 0), b[3], b[4]))[:2]]
                               for b in blobs])
        halo = ~ndi.binary_dilation(mx > INK, iterations=6)
        v = mx[: TRI_Y - Y0 + 60]
        ring = halo[: TRI_Y - Y0 + 60]
        ys, xs = np.where(ring & (v > 6))
        wgt = v[ring & (v > 6)]
        r = float(np.sqrt(((xs - 390) ** 2 + (ys - 330) ** 2) @ wgt / max(wgt.sum(), 1)))
        data["halo"].append([round(float(v[ring].mean()), 3), round(r, 1)])
        data["sheen_piece"].append([round(float(white[: TRI_Y - Y0][m].mean()), 2) for m in masks])
        data["letter"].append([[round(v, 2) for v in shift(ref, mx, bx)[:2]] for bx in lbox])
        data["sheen_letter"].append([round(float(white[bx[1]:bx[3], bx[0]:bx[2]][ref[bx[1]:bx[3], bx[0]:bx[2]] > INK].mean()), 2)
                                     for bx in lbox])
    json.dump(data, open(sys.argv[2] if len(sys.argv) > 2 else "curves-raw.json", "w"), separators=(",", ":"))


if __name__ == "__main__":
    main(sys.argv[1])
