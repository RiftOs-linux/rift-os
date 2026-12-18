#!/usr/bin/env python3
#
# Renders the pictures the theme ships. The logo pictures come from
# art/logo.py (the cut triangular ribbon):
#
#   assets/icons/rift-eye-<n>.png      the logo alone, transparent, icon sizes
#   assets/logo/rift-eye.png           the logo alone, transparent
#   assets/logo/rift-logo.png          logo + RIFT wordmark, transparent
#   assets/logo/rift-logo-night.png    same on the night background
#   assets/plymouth/dot.png            the boot spinner dot
#   assets/plymouth/field.png          password field and prompts
#
#   python3 art/render.py [font]
#
# The output is committed, so the package build doesn't need Pillow.
# Run it again only when the drawing changes.

import os
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets")
FONT = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
TEXT_FONT = "/usr/share/fonts/opentype/inter/Inter-Regular.otf"
NIGHT = (0x0c, 0x0c, 0x0c)
PALE_GRAY = (0xa2, 0xa2, 0xa2)
GRAY = (0x6b, 0x6b, 0x6b)
WHITE = (0xee, 0xee, 0xee)

# what the boot screen says when the disk wants its password; the
# initramfs hook picks the language of the system
PROMPTS = {
    "en": ("Enter the password of this disk",
           "Your recovery key works here too"),
    "fr": ("Entrez le mot de passe du disque",
           "Votre clé de récupération fonctionne aussi"),
}
ICON_SIZES = (16, 22, 24, 32, 48, 64, 96, 128, 256, 512)


def out(*parts: str) -> str:
    path = os.path.join(OUT, *parts)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    return path


def wallpaper(w: int = 3840, h: int = 2160) -> Image.Image:
    """Night background with soft gray glows. Drawn small, blurred and
    scaled up, so the gradients stay smooth and the file stays small."""
    sw, sh = w // 10, h // 10
    base = Image.new("RGB", (sw, sh), NIGHT)
    glow = Image.new("RGB", (sw, sh), (0, 0, 0))
    d = ImageDraw.Draw(glow)
    d.ellipse((-sw * 0.15, sh * 0.35, sw * 0.55, sh * 1.35), fill=(59, 59, 59))
    d.ellipse((sw * 0.55, -sh * 0.45, sw * 1.2, sh * 0.55), fill=(77, 77, 77))
    d.ellipse((sw * 0.30, sh * 0.30, sw * 0.70, sh * 0.80), fill=(32, 32, 32))
    glow = glow.filter(ImageFilter.GaussianBlur(sw * 0.12))
    return ImageChops.add(base, glow).resize((w, h), Image.BICUBIC)


def main() -> None:
    font = sys.argv[1] if len(sys.argv) > 1 else FONT

    # the default wallpaper is supplied by the wallpaper packages and the
    # logo pictures come from art/logo.py, which draws the cut-triangle logo
    import logo
    logo.main()

    # one dot for the boot spinner, drawn big for clean edges
    dot = Image.new("RGBA", (48, 48), (0, 0, 0, 0))
    ImageDraw.Draw(dot).ellipse((7, 7, 7, 47), fill=PALE_GRAY + (255,))
    dot.resize((12, 12), Image.LANCZOS).save(out("plymouth", "dot.png"))

    password_field(font)


def text_line(text: str, font: str, size: int, colour: tuple) -> Image.Image:
    """One line of text on a transparent background, tight around it."""
    f = ImageFont.truetype(font, size * 4)
    box = ImageDraw.Draw(Image.new("L", (1, 1))).textbbox((0, 0), text, font=f)
    w, h = box[2] - box[0] + 8, box[3] - box[1] + 8
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(img).text((4 - box[0], 4 - box[1]), text, font=f,
                             fill=colour + (255,))
    return img.resize((w // 4, h // 4), Image.LANCZOS)


def password_field(font: str) -> None:
    """The rounded field the password dots go in, and its two lines of
    text per language. Drawn here because the initramfs has no Inter."""
    w, h, k = 380, 50, 4
    field = Image.new("RGBA", (w * k, h * k), (0, 0, 0, 0))
    ImageDraw.Draw(field).rounded_rectangle(
        (k, k, w * k - k - 1, h * k - k - 1), radius=14 * k,
        fill=(0x14, 0x14, 0x14, 240), outline=GRAY + (255,), width=2 * k)
    field.resize((w, h), Image.LANCZOS).save(out("plymouth", "field.png"))

    for lang, (title, hint) in PROMPTS.items():
        title_img = text_line(title, font, 20, WHITE)
        hint_img = text_line(hint, TEXT_FONT, 14, (0x94, 0x94, 0x94))
        title_img.save(out("plymouth", f"prompt-{lang}.png"))
        hint_img.save(out("plymouth", f"hint-{lang}.png"))


if __name__ == "__main__":
    main()
