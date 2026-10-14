"""Builds the registered battle transition PNGs from raw/ (Codex image_gen) plus procedurally drawn effects.

Run from anywhere: python Assets/UI/BattleTransition/process_assets.py
"""
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
RAW = HERE / 'raw'


def crop_alpha(im, threshold=128):
    # Codex output carries a faint alpha haze; crop on the solid silhouette only.
    alpha = im.getchannel('A').point(lambda v: 255 if v > threshold else 0)
    return im.crop(alpha.getbbox())


def fit(name, out, width=None, height=None):
    im = crop_alpha(Image.open(RAW / name).convert('RGBA'))
    w, h = im.size
    size = (width, round(h * width / w)) if width else (round(w * height / h), height)
    im = im.resize(size, Image.LANCZOS)
    im.save(HERE / out, optimize=True)


def light_burst(out, size=512, rays=16):
    # Soft warm rays fading out from the centre; tinted at runtime (gold for victory).
    canvas = Image.new('L', (size, size), 0)
    draw = ImageDraw.Draw(canvas)
    c = size / 2
    for i in range(rays):
        a = 2 * math.pi * i / rays
        spread = math.radians(4.5 if i % 2 == 0 else 2.5)
        reach = c * (0.98 if i % 2 == 0 else 0.72)
        points = [(c, c),
                  (c + reach * math.cos(a - spread), c + reach * math.sin(a - spread)),
                  (c + reach * math.cos(a + spread), c + reach * math.sin(a + spread))]
        draw.polygon(points, fill=150 if i % 2 == 0 else 95)
    rays_img = canvas.filter(ImageFilter.GaussianBlur(size / 90))
    glow = Image.new('L', (size, size), 0)
    ImageDraw.Draw(glow).ellipse((c * 0.45, c * 0.45, c * 1.55, c * 1.55), fill=200)
    glow = glow.filter(ImageFilter.GaussianBlur(size / 10))
    falloff = Image.new('L', (size, size), 0)
    px = falloff.load()
    for y in range(size):
        for x in range(size):
            d = math.hypot(x - c, y - c) / c
            px[x, y] = int(255 * max(0.0, 1 - d) ** 1.4)
    combined = Image.new('L', (size, size))
    rp, gp, fp, cp = rays_img.load(), glow.load(), falloff.load(), combined.load()
    for y in range(size):
        for x in range(size):
            cp[x, y] = min(255, int((rp[x, y] + gp[x, y]) * fp[x, y] / 255))
    im = Image.new('RGBA', (size, size), (255, 236, 190, 0))
    im.putalpha(combined)
    im.save(HERE / out, optimize=True)


def slash_streak(out, width=1024, height=96):
    # A tapered white blade-light streak (thick middle, needle ends) for the battle-entry wipe.
    alpha = Image.new('L', (width, height), 0)
    px = alpha.load()
    mid = height / 2
    for x in range(width):
        t = x / (width - 1)
        thickness = (height * 0.42) * math.sin(math.pi * t) ** 0.7
        for y in range(height):
            d = abs(y - mid)
            if d < thickness:
                core = 1 - (d / max(1e-6, thickness)) ** 2
                px[x, y] = int(255 * core)
    alpha = alpha.filter(ImageFilter.GaussianBlur(2))
    im = Image.new('RGBA', (width, height), (255, 255, 255, 0))
    im.putalpha(alpha)
    im.save(HERE / out, optimize=True)


fit('battle_emblem.png', 'battle_emblem.png', width=512)
fit('victory_banner.png', 'victory_banner.png', width=1200)
fit('defeat_banner.png', 'defeat_banner.png', width=1200)
light_burst('light_burst.png')
slash_streak('slash_streak.png')
for p in sorted(HERE.glob('*.png')):
    with Image.open(p) as im:
        print(p.name, im.size)
