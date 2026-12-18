"""The old Rift eye is gone from this repository: none of the pictures that
carried it still has the bytes of the old drawing, and each one holds the
neutral gray cut triangle (no scanline slices, no purple)."""
import hashlib
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
OLD = {
    "assets/logo/rift-eye.png": "4c25d6b5c2d4ab3b38c1320d488e0201e2ac56e5a6d1cd52f84fe95dbda30cda",
    "assets/logo/rift-logo.png": "3f62ae00c292f6e4f55a72859cb046ad84925036a215c5a94d227c0694160296",
    "assets/logo/rift-logo-night.png": "866304573f7a4088a00795608a6e640a2b35f285bef0b53766e5134a92ca6140",
    "assets/plymouth/eye.png": "3496827df6f8044b4707abeb802f5368c68fd2373bf0a0ffffaa3ed8e265eedc",
    "plymouth/rift/eye.png": "a27c71899b4644813cc06626facb2c650050bd7068dedde9bc986a72fea0d445",
    "grub/rift/logo.png": "50c31b04e6167715f314d730d10105c7fa744a533f4be7597c151bdae8a01b2d",
    "grub/rift/icons/rift.png": "046b575671ec8ffd3eebbc3d1014c12049f76600d2fa55dca71d189820cb9ede",
    "assets/icons/rift-eye-16.png": "1d41d1e79603b86ea9fd868189e65352e4094711c32770f1a8b11a91b5ada8a3",
    "assets/icons/rift-eye-22.png": "70b2e9a05c1df2dfd7e5217b38f7565e90ee7bcebb726774d51e861292f2561a",
    "assets/icons/rift-eye-24.png": "bee55afb15f8cdb4407f7f4b0393998f6bc0eec230a6f5c8fbd5507c936d5848",
    "assets/icons/rift-eye-32.png": "3657dfdacc93e8b15d9aa47ea10cb72f665f110d54681d9a9b678909fba3d976",
    "assets/icons/rift-eye-48.png": "60a55725bb307b0b3659d8ca825f9caf5085cd685f0bac138397a421d1e1640a",
    "assets/icons/rift-eye-64.png": "cb95a97fbf88164a0d4839c2a4de65e11deba4dc9c6e89a9ef51924c7aa9a6d3",
    "assets/icons/rift-eye-96.png": "ba5f66c40fbbd4599a56a2d125ac5d11f13a11b77963400ffacd8529d7280007",
    "assets/icons/rift-eye-128.png": "1f3d136fad06f1bc4a6479fc08be3184c8490d0d9ab7fea5b817dae3849188e9",
    "assets/icons/rift-eye-256.png": "5776842d1f86da6e7ffe6738c8061734d07db3d592c5fefcb018a33be06a9ad1",
    "assets/icons/rift-eye-512.png": "49f4b904a0445b70aad265aa00fd28adffc4d5cc8b50820bee133e3d1afa098f"
}


# the default wallpaper drew the eye; the sign-in screens blur it
OLD_WALLPAPER = {
    "wallpaper/Rift/contents/images/1920x1080.png": "15f449994ef55ca69f3963bd2644cd75db155a3dfd2ff8c6ce3d2e57696879d8",
    "wallpaper/Rift/contents/images/3840x2160.png": "ea9d933f0b6b440bd17fb627342477ecd3fc8956abcb04af1f2b35aee524bac6",
    "assets/signin/rift-night-blur-1920.jpg": "b98ca14f57b4f265012b22ad138923d4a3efbbab7ef4299ff86cfe7cb882d0b1",
    "assets/signin/rift-night-blur-3840.jpg": "8c3444c2b698e991103b0ee7b509e73b8cae63ad68c23647cde35586ba4c93f8",
}


def test_the_old_eye_is_not_referenced_any_more():
    for rel, digest in {**OLD, **OLD_WALLPAPER}.items():
        data = (ROOT / rel).read_bytes()
        assert hashlib.sha256(data).hexdigest() != digest, rel


def test_the_pictures_are_the_new_logo():
    from PIL import Image
    for rel in OLD:
        if not rel.endswith(".png"):
            continue
        im = Image.open(ROOT / rel).convert("RGBA")
        px = [p for p in im.resize((32, 32)).getdata() if p[3] > 200]
        assert px, rel
        # the logo is a neutral gray cut triangle, not the old violet eye
        assert sum(1 for r, g, b, a in px
                   if max(abs(r - g), abs(g - b), abs(r - b)) <= 4) > len(px) * 0.9, rel
        assert sum(1 for r, g, b, a in px if b > r + 20) < len(px) * 0.02, rel


def test_the_default_wallpaper_draws_the_logo_not_the_eye():
    """The desktop, sign-in and lock screens kept the eye wallpaper: it is
    drawn by art/wallpapers.py night(), which now traces the logo."""
    text = (ROOT / "art" / "wallpapers.py").read_text()
    night = text[text.index("def night("):text.index("# --- the packages")]
    assert "logo_outline(" in night
    assert "lid(" not in night and "ellipse" not in night
