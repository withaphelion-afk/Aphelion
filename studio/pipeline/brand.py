"""Branded shirt texture for the 3D presenter, made from the CC0 MakeHuman tee:
recolour the shirt to the brand colour, erase the stock logo, print our logo.
Swap the brand later = edit BRAND or drop assets/brand/logo.png (transparent PNG) and re-run.
  python -m pipeline.brand   → .cache/3d/brand/male_casualsuit04_diffuse.png"""
from pathlib import Path
import colorsys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / ".cache" / "3d" / "brand"
BRAND = {"shirt": (255, 196, 0), "ink": (20, 22, 30), "text": "A", "sub": "APHELION"}  # placeholder until the owner's logo arrives
SUIT = "male_casualsuit04"
LOGO_C, LOGO_R = (1140, 400), 170  # front-panel logo position in the 2048² texture


def _src():
    for base in sorted(Path.home().glob(".config/blender/*/extensions/.user/user_default/mpfb/data/clothes")):
        p = base / SUIT / f"{SUIT}_diffuse.png"
        if p.exists():
            return p
    raise SystemExit("MakeHuman clothes not installed: run ./setup3d.sh")


def build() -> Path:
    im = np.asarray(Image.open(_src()).convert("RGB")).astype(np.float32) / 255
    h, w, _ = im.shape
    r, g, b = im[..., 0], im[..., 1], im[..., 2]
    mx, mn = im.max(-1), im.min(-1)
    sat = (mx - mn) / np.maximum(mx, 1e-4)
    blue = (b > r * 1.25) & (b > g * 1.05) & (sat > 0.25)
    shirt = blue.copy(); shirt[int(h * 0.42):] = False  # jeans live in the lower half
    lum = (0.3 * r + 0.59 * g + 0.11 * b)
    ref = np.median(lum[shirt]) if shirt.any() else 0.4
    col = np.array(BRAND["shirt"], np.float32) / 255
    shade = np.clip(lum / ref, 0.55, 1.35)[..., None]
    out = np.where(shirt[..., None], np.clip(col * shade, 0, 1), im)
    img = Image.fromarray((out * 255).astype(np.uint8))
    # erase the stock logo: paint a soft fabric-coloured disc, then add subtle noise back
    d = ImageDraw.Draw(img)
    cx, cy = LOGO_C
    flat = tuple(int(c) for c in (np.asarray(img)[int(h * 0.05):int(h * 0.4)][shirt[int(h * 0.05):int(h * 0.4)]].mean(0)))  # average fabric tone
    d.ellipse((cx - LOGO_R, cy - LOGO_R, cx + LOGO_R, cy + LOGO_R), fill=flat)
    logo = ROOT / "assets" / "brand" / "logo.png"
    if logo.exists():
        L = Image.open(logo).convert("RGBA"); L.thumbnail((LOGO_R * 2 - 30, LOGO_R * 2 - 30))
        img.paste(L, (cx - L.width // 2, cy - L.height // 2), L)
    else:
        ink = BRAND["ink"]
        d.ellipse((cx - 120, cy - 120, cx + 120, cy + 120), outline=ink, width=14)
        try:
            f = ImageFont.truetype("DejaVuSans-Bold.ttf", 150); f2 = ImageFont.truetype("DejaVuSans-Bold.ttf", 34)
        except OSError:
            f = f2 = ImageFont.load_default()
        d.text((cx, cy - 8), BRAND["text"], font=f, fill=ink, anchor="mm")
        d.text((cx, cy + 160), BRAND["sub"], font=f2, fill=ink, anchor="mm")
    img = img.filter(ImageFilter.SMOOTH)
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / f"{SUIT}_diffuse.png"
    img.save(p)
    return p


if __name__ == "__main__":
    print(build())
