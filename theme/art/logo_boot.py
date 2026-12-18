#!/usr/bin/env python3
"""Makes the boot animation of the Rift logo: its pictures and its curves.

    python3 art/logo_boot.py path/to/rift-os-tiktok.mp4

Reads art/logo/rift-logo-source.png (the logo) and art/logo/curves-raw.json
(what art/logo_analyse.py measured in the video). Writes into plymouth/rift:

  logo-p<0-3>.png   the four pieces of the triangle, cut from the clean logo
  logo-pw<0-3>.png  the same shapes in white (the sheen)
  logo-l<0-8>.png   (stale) the letters are drawn by art/wordmark.py
  logo-lw<0-8>.png  the same letters in white
  glow.png          the soft gray halo behind the logo
  animation.inc     the curves, as plymouth script, pasted into
                    rift.script.in and rift.script between the
                    "# BEGIN ANIMATION" and "# END ANIMATION" lines

Everything is in video pixels (the video is 1080x1920); the script scales
them to the screen. The video repeats every 4 s, so 240 frames at 60 fps
are the loop; the curves keep every other frame (30 per second) after a
light smoothing and the script blends two neighbours, which also softens
the moves.
"""
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
THEME = os.path.dirname(HERE)
OUT = os.path.join(THEME, "plymouth", "rift")
X0, Y0 = 120, 420                       # crop origin the analysis used
STEP = 2                                # curve samples every 2 frames
INK = 85


def smooth(a, sigma):
    return ndi.gaussian_filter1d(a, sigma, axis=0, mode="wrap")


def frame0(video):
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", video, "-frames:v", "1",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(1920, 1080, 3)


def white_of(rgba):
    out = np.zeros_like(rgba)
    out[..., :3] = 255
    out[..., 3] = rgba[..., 3]
    return out


def save(arr, name):
    Image.fromarray(arr.astype(np.uint8), "RGBA").save(os.path.join(OUT, name), optimize=True)


def main(video):
    cur = json.load(open(os.path.join(HERE, "logo", "curves-raw.json")))
    src = np.asarray(Image.open(os.path.join(HERE, "logo", "rift-logo-source.png")).convert("RGBA"))
    lab, n = ndi.label(src[..., 3] > 128)
    # pieces ordered like the video's: top, small right, left, bottom
    cms = [np.array(ndi.center_of_mass(lab == i)) for i in range(1, n + 1)]
    areas = [(lab == i).sum() for i in range(1, n + 1)]
    # the pieces as the first frame of the video shows them (absolute px)
    f0 = frame0(video)
    vlab, vn = ndi.label(f0[:1190].max(2) > INK)
    vp = [(int((vlab == i).sum()), np.array(ndi.center_of_mass(vlab == i))) for i in range(1, vn + 1)]
    vp = sorted([p for p in vp if p[0] > 3000], key=lambda p: p[1][0])      # top to bottom
    assert len(vp) == 4
    base = [[a, c[1], c[0]] for a, c in vp]
    k = float(np.sqrt(sum(b[0] for b in base) / sum(areas)))
    # translation: mean of (video centroid - scaled reference centroid)
    sh = np.mean([[b[1] - cm[1] * k, b[2] - cm[0] * k] for b, cm in zip(base, cms)], axis=0)
    # soft edge: the pieces keep the antialiasing of the logo
    big = Image.fromarray(src, "RGBA")
    geo = {"k": k, "pieces": []}
    for i in range(n):
        m = (lab == i + 1)
        piece = src.copy()
        piece[..., 3] = np.where(ndi.binary_dilation(m, iterations=2), src[..., 3], 0)
        ys, xs = np.where(piece[..., 3] > 0)
        box = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
        im = Image.fromarray(piece, "RGBA").crop(box)
        w, h = round(im.width * k), round(im.height * k)
        # one size for every screen: 1.35 x the video, so 4K stays sharp
        s = 1.35
        im = im.resize((round(w * s), round(h * s)), Image.LANCZOS)
        arr = np.asarray(im)
        save(arr, f"logo-p{i}.png")
        save(white_of(arr), f"logo-pw{i}.png")
        geo["pieces"].append([float(box[0] * k + sh[0]), float(box[1] * k + sh[1]), w, h])
    # letters: art/wordmark.py replaces these with the drawn wordmark
    rows = cur["text_rows"]
    letters = []
    for j, (a, b) in enumerate(cur["letter_windows"]):
        x0, x1 = a + X0 - 4, b + X0 + 5
        y0, y1 = rows[0] + Y0 - 6, rows[1] + Y0 + 7
        crop = f0[y0:y1, x0:x1].astype(np.float32)
        mx = crop.max(2)
        alpha = np.clip((mx - 38) / 70.0, 0, 1)
        alpha = alpha * alpha * (3 - 2 * alpha)
        rgb = np.clip(crop / np.maximum(alpha[..., None], 0.2), 0, 255)
        arr = np.dstack([rgb, alpha * 255]).astype(np.uint8)
        save(arr, f"logo-l{j}.png")
        save(white_of(arr), f"logo-lw{j}.png")
        letters.append([x0, y0, x1 - x0, y1 - y0])
    geo["letters"] = letters
    # halo: its colour is what the video shows around the logo
    ring = f0[300:1500, 100:980].astype(np.float32)
    # radial gray gaussian, soft, 1400 video px across
    N = 512
    yy, xx = np.mgrid[0:N, 0:N]
    r = np.hypot(xx - N / 2 + 0.5, yy - N / 2 + 0.5) / (N / 2)
    alpha = np.exp(-(r / 0.5) ** 2) * np.clip(1.2 - r, 0, 1)
    col = np.array([79, 79, 79], np.float32)
    halo = np.dstack([np.full((N, N), col[0]), np.full((N, N), col[1]), np.full((N, N), col[2]), alpha * 255])
    save(halo, "glow.png")
    # the tight glow that hugs the triangle: its silhouette, blurred
    sil = np.zeros((1200 + 2 * 120, 900 + 2 * 120), np.float32)     # video px, own origin
    ox, oy = 120, 120
    x0t = min(g[0] for g in geo["pieces"])
    y0t = min(g[1] for g in geo["pieces"])
    for i in range(n):
        al = np.asarray(Image.open(os.path.join(OUT, f"logo-p{i}.png")).getchannel("A"), np.float32) / 255
        px, py, pw, ph = geo["pieces"][i]
        al = np.asarray(Image.fromarray((al * 255).astype(np.uint8)).resize((pw, ph), Image.LANCZOS), np.float32) / 255
        xx, yy = int(round(px - x0t)) + ox, int(round(py - y0t)) + oy
        sil[yy:yy + ph, xx:xx + pw] = np.maximum(sil[yy:yy + ph, xx:xx + pw], al)
    tight = np.clip(ndi.gaussian_filter(sil, 16) * 1.1 + ndi.gaussian_filter(sil, 48) * 0.5, 0, 1)
    ys_, xs_ = np.where(tight > 0.004)
    tx0, ty0, tx1, ty1 = xs_.min(), ys_.min(), xs_.max() + 1, ys_.max() + 1
    tight = tight[ty0:ty1, tx0:tx1]
    col = np.array([82, 82, 82], np.float32)
    save(np.dstack([np.full(tight.shape, col[0]), np.full(tight.shape, col[1]), np.full(tight.shape, col[2]), tight * 255]),
         "glow-tight.png")
    geo["tight"] = [float(x0t + tx0 - ox), float(y0t + ty0 - oy), int(tx1 - tx0), int(ty1 - ty0)]
    # curves
    pieces = np.array(cur["pieces"], np.float32)               # frames x 4 x (dx, dy)
    halo_c = np.array(cur["halo"], np.float32)                 # brightness, radius
    sp = np.array(cur["sheen_piece"], np.float32)
    sl = np.array(cur["sheen_letter"], np.float32)
    lt = np.array(cur["letter"], np.float32)                   # frames x 9 x (dx, dy)
    pieces = smooth(pieces.reshape(len(pieces), -1), 1.4)
    halo_c = smooth(halo_c, 1.4)
    lt_dy = smooth(lt[..., 1], 1.0)
    # sheen: 0 at the resting white, 1 at the brightest, per element
    def sheen(a):
        base = np.median(a, axis=0)
        top = a.max(0)
        return np.clip((a - base) / np.maximum(top - base, 1), 0, 1)
    sp, sl = sheen(sp), sheen(sl)
    hb = (halo_c[:, 0] - halo_c[:, 0].min()) / (halo_c[:, 0].max() - halo_c[:, 0].min())
    cols = np.hstack([pieces, halo_c[:, 1:2] / halo_c[:, 1].mean(), hb[:, None], sp, sl, lt_dy])
    # per frame: 8 piece, radius, halo, 4 + 9 sheen, 9 letters = 32
    cols = cols[::STEP]
    names = ["pieces 4x(dx dy)", "halo radius (x mean)", "halo strength 0-1", "sheen on 4 pieces",
             "sheen on 9 letters", "letter lift 9"]
    lines = ["# curves of the logo animation: %d samples, 30 per second, %d numbers each"
             % (len(cols), cols.shape[1]),
             "ANIM_N = %d;" % len(cols), "ANIM_W = %d;" % cols.shape[1]]
    for i, row in enumerate(cols):
        for c, v in enumerate(row):
            lines.append("AC[%d] = %s;" % (i * cols.shape[1] + c, ("%.2f" % v).rstrip("0").rstrip(".")))
    geo["hold_phase"] = 0
    geo["origin"] = [X0, Y0]
    inc = "\n".join(lines) + "\n"
    geo_lines = []
    for i, (x, y, w, h) in enumerate(geo["pieces"]):
        geo_lines.append("P_X[%d] = %.1f; P_Y[%d] = %.1f; P_W[%d] = %d; P_H[%d] = %d;" % (i, x, i, y, i, w, i, h))
    for j, (x, y, w, h) in enumerate(geo["letters"]):
        geo_lines.append("L_X[%d] = %d; L_Y[%d] = %d; L_W[%d] = %d; L_H[%d] = %d;" % (j, x, j, y, j, w, j, h))
    # the block is what the pieces and letters cover at rest (alpha over 8/255)
    xs0, ys0, xs1, ys1 = [], [], [], []
    for i, (x, y, w, h) in enumerate(geo["pieces"]):
        bb = Image.open(os.path.join(OUT, f"logo-p{i}.png")).getchannel("A").point(
            lambda v: 255 if v > 8 else 0).getbbox()
        xs0.append(x + bb[0] / 1.35); ys0.append(y + bb[1] / 1.35); xs1.append(x + bb[2] / 1.35); ys1.append(y + bb[3] / 1.35)
    for j, (x, y, w, h) in enumerate(geo["letters"]):
        bb = Image.open(os.path.join(OUT, f"logo-l{j}.png")).getchannel("A").point(
            lambda v: 255 if v > 8 else 0).getbbox()
        xs0.append(x + bb[0]); ys0.append(y + bb[1]); xs1.append(x + bb[2]); ys1.append(y + bb[3])
    geo_lines.append("BLOCK_H = %.1f;" % (max(ys1) - min(ys0)))
    geo_lines.append("BLOCK_CX = %.1f;" % ((min(xs0) + max(xs1)) / 2))
    geo_lines.append("BLOCK_CY = %.1f;" % ((min(ys0) + max(ys1)) / 2))
    geo_lines.append("TG_X = %.1f; TG_Y = %.1f; TG_W = %d; TG_H = %d;" % tuple(geo["tight"]))
    block = "# BEGIN ANIMATION\n" + "\n".join(geo_lines) + "\n" + inc + "# END ANIMATION"
    for name in ("rift.script.in", "rift.script"):
        path = os.path.join(OUT, name)
        text = open(path).read()
        a, b = text.index("# BEGIN ANIMATION"), text.index("# END ANIMATION") + len("# END ANIMATION")
        open(path, "w").write(text[:a] + block + text[b:])
    open(os.path.join(HERE, "logo", "animation.inc"), "w").write(inc)
    json.dump(geo, open(os.path.join(HERE, "logo", "geometry.json"), "w"), indent=1)
    print(json.dumps({k_: geo[k_] for k_ in ("k",)}), len(inc), "bytes of curves", cols.shape)


if __name__ == "__main__":
    main(sys.argv[1])
