"""Crops the raw Codex image_gen badges in raw/ to the circle and writes the registered 128x128 PNGs.

Run from anywhere: python Assets/UI/FacilityUpgrade/process_assets.py
The generator leaves a faint alpha haze around the badge, so the crop uses a solid-alpha threshold and the
haze outside the circle is cleared before resizing.
"""
from pathlib import Path
from PIL import Image

HERE = Path(__file__).resolve().parent
RAW = HERE / 'raw'
SIZE = 128
PAD = 4

for name in ['time', 'discount', 'potential', 'slots', 'preference']:
    im = Image.open(RAW / f'{name}.png').convert('RGBA')
    solid = im.getchannel('A').point(lambda v: 255 if v > 128 else 0)
    left, top, right, bottom = solid.getbbox()
    side = max(right - left, bottom - top)
    cx, cy = (left + right) // 2, (top + bottom) // 2
    box = (cx - side // 2, cy - side // 2, cx - side // 2 + side, cy - side // 2 + side)
    badge = im.crop(box)
    alpha = badge.getchannel('A').point(lambda v: 0 if v < 24 else v)
    badge.putalpha(alpha)
    inner = SIZE - PAD * 2
    badge = badge.resize((inner, inner), Image.LANCZOS)
    out = Image.new('RGBA', (SIZE, SIZE), (0, 0, 0, 0))
    out.alpha_composite(badge, (PAD, PAD))
    out.save(HERE / f'{name}.png', optimize=True)
    print(name, out.size)
