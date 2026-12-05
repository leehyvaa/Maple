"""Crops the raw Codex image_gen map-landmark icons in raw/ and writes the registered 128x128 PNGs.

Run from anywhere: python Assets/UI/MapLandmarks/process_assets.py
The generator leaves a faint alpha haze around each object, so the crop uses a solid-alpha threshold, the
haze is cleared, and the object is centred on a square transparent canvas before resizing.
"""
from pathlib import Path
from PIL import Image

HERE = Path(__file__).resolve().parent
RAW = HERE / 'raw'
SIZE = 128
PAD = 4

for name in ['boss', 'altar', 'oasis', 'portal_open', 'portal_closed', 'check_off', 'check_on', 'arrow']:
    im = Image.open(RAW / f'{name}.png').convert('RGBA')
    alpha = im.getchannel('A').point(lambda v: 0 if v < 24 else v)
    im.putalpha(alpha)
    solid = im.getchannel('A').point(lambda v: 255 if v > 128 else 0)
    left, top, right, bottom = solid.getbbox()
    side = max(right - left, bottom - top)
    square = Image.new('RGBA', (side, side), (0, 0, 0, 0))
    square.alpha_composite(im.crop((left, top, right, bottom)), ((side - (right - left)) // 2, (side - (bottom - top)) // 2))
    inner = SIZE - PAD * 2
    square = square.resize((inner, inner), Image.LANCZOS)
    out = Image.new('RGBA', (SIZE, SIZE), (0, 0, 0, 0))
    out.alpha_composite(square, (PAD, PAD))
    out.save(HERE / f'{name}.png', optimize=True)
    print(name, out.size)
