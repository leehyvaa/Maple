"""Crops/resizes the raw Codex image_gen outputs in raw/ into the registered PNGs.

Run from anywhere: python Assets/UI/DungeonEvent/process_assets.py
Prints the frame opening geometry that manifest.json records.
"""
from pathlib import Path
from PIL import Image, ImageChops

HERE = Path(__file__).resolve().parent
RAW = HERE / 'raw'


def crop_alpha(im, threshold=8):
    alpha = im.getchannel('A').point(lambda v: 255 if v > threshold else 0)
    return im.crop(alpha.getbbox())


def fit(name, out, size=None, height=None, width=None):
    im = crop_alpha(Image.open(RAW / name).convert('RGBA'))
    if size is None:
        w, h = im.size
        size = (round(w * height / h), height) if height else (width, round(h * width / w))
    im = im.resize(size, Image.LANCZOS)
    im.save(HERE / out, optimize=True)
    return im


fit('panel_window.png', 'panel_window.png', size=(512, 512))
fit('panel_inset.png', 'panel_inset.png', size=(256, 256))
fit('button_primary.png', 'button_primary.png', height=96)
fit('button_secondary.png', 'button_secondary.png', height=96)
divider = Image.open(RAW / 'divider.png').convert('RGBA')
# The generator painted the glow on an opaque black band; derive alpha from brightness instead.
r, g, b, a = divider.split()
lum = Image.merge('RGB', (r, g, b)).convert('L').point(lambda v: min(255, max(0, (v - 18) * 3)))
divider = Image.merge('RGBA', (r, g, b, ImageChops.darker(a, lum)))
divider.save(RAW / 'divider_alpha.png')
fit('divider_alpha.png', 'divider.png', width=1024)

frame = crop_alpha(Image.open(RAW / 'illust_frame.png').convert('RGBA'), threshold=128)
scale = 1200 / frame.width
frame = frame.resize((1200, round(frame.height * scale)), Image.LANCZOS)
frame.save(HERE / 'illust_frame.png', optimize=True)
px = frame.load()
cx, cy = frame.width // 2, frame.height // 2
left = next(x for x in range(cx, -1, -1) if px[x, cy][3] > 128) + 1
right = next(x for x in range(cx, frame.width) if px[x, cy][3] > 128)
top = next(y for y in range(cy, -1, -1) if px[cx + 200, y][3] > 128) + 1
bottom = next(y for y in range(cy, frame.height) if px[cx + 200, y][3] > 128)
print({'width': frame.width, 'height': frame.height,
       'opening': {'left': left, 'top': top, 'right': right, 'bottom': bottom}})
for p in sorted(HERE.glob('*.png')):
    with Image.open(p) as im:
        print(p.name, im.size)
