"""Writes the look of the game (src/ui/identity.ts) into the files that cannot read it: the icons and the arrow boards beside the road. Run it after the name was changed, then change index.html, public/404.html and public/icons/site.webmanifest by hand.
    pip install pillow numpy fonttools brotli        (Pillow 11.3 or newer: AVIF)
    python tools/identity.py"""
import io, os, re
import numpy as np
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
def at(*p): return os.path.join(ROOT, *p)
GAME = dict(re.findall(r"(word|year): '([^']*)'", open(at("src/ui/identity.ts"), encoding="utf-8").read()))
BLUE, ORANGE = "#1c25a8", "#ff6a1f"

# ---------------------------------------------------------------- icons: the arrow of a road book, from the ball to the point
SHAPES = f'<path d="M20 50V37Q20 27 30 27H41" fill="none" stroke="#fff" stroke-width="7.5"/><path d="M39 15L55 27L39 39Z" fill="#fff"/><circle cx="20" cy="50" r="7.5" fill="{ORANGE}"/>'
open(at("public/icons/icon.svg"), "w").write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="9" fill="{BLUE}"/>{SHAPES}</svg>\n')
def icon(size, corner):
    k = 16; im = Image.new("RGBA", (64 * k, 64 * k)); d = ImageDraw.Draw(im); s = lambda *v: [x * k for x in v]
    d.rounded_rectangle(s(0, 0, 64, 64), corner * k, BLUE); w = 3.75
    d.rectangle(s(20 - w, 37, 20 + w, 50), "white"); d.rectangle(s(30, 27 - w, 41, 27 + w), "white")
    p = [((1 - t) ** 2 * 20 + 2 * t * (1 - t) * 20 + t * t * 30, (1 - t) ** 2 * 37 + 2 * t * (1 - t) * 27 + t * t * 27) for t in np.linspace(0, 1, 120)]
    for x, y in p: d.ellipse(s(x - w, y - w, x + w, y + w), "white")
    d.polygon(s(39, 15, 55, 27, 39, 39), "white"); d.ellipse(s(12.5, 42.5, 27.5, 57.5), ORANGE); return im.resize((size, size), Image.LANCZOS)
for size, corner in ((32, 9), (180, 0), (192, 9), (512, 9)): icon(size, corner).save(at(f"public/icons/icon-{size}.png"))

# ---------------------------------------------------------------- the arrow boards of the stage: orange, with the name of the game below the arrow
FILE = at("public/assets/stage/props_base.avif"); a = np.asarray(Image.open(FILE).convert("RGB")).astype(np.float32)
YELLOW, INK, PLATE = (np.array(c, np.float32) for c in ((202, 167, 40), (37, 39, 41), (226, 88, 30)))
BOX, NAMES = (255, 644, 1595, 1566), ((623, 1052), (1259, 1448))     # box around both boards in the picture; middles of the name
f = TTFont(at("src/ui/type/wide.woff2")); f.flavor = None; b = io.BytesIO(); f.save(b)
def font(n): b.seek(0); return ImageFont.truetype(b, n)
x0, y0, x1, y1 = BOX; r = a[y0:y1, x0:x1]; v = YELLOW - INK; t = np.clip(((r - INK) @ v) / (v @ v), 0, 1.3)[..., None]; near = np.abs(r - INK - t * v).max(-1) < 22; r[near] = (INK + t * (PLATE - INK))[near]
im = Image.fromarray(np.round(np.clip(a, 0, 255)).astype(np.uint8)); d = ImageDraw.Draw(im); name = f"{GAME['word']} {GAME['year']}"
for x, y in NAMES:
    box = (x - 225, y - 38, x + 225, y + 38); im.paste(im.crop((box[0], y + 38, box[2], y + 46)).resize((450, 76)), box[:2])
    n = 72
    while d.textlength(name, font(n)) > 430: n -= 1
    d.text((x, y), name, tuple(INK.astype(int)), font(n), "mm")
im.save(FILE, "AVIF", quality=92, subsampling="4:4:4", speed=4); print(name, os.path.getsize(FILE))
