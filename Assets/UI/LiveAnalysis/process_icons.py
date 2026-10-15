"""Live combat analysis metric icons (2026-10-13).

Copies the blue soft-volume sword and shield icons and recolours the plus icon to a thick lime green
so the support row reads as healing at a glance. Sources: SourceAssets/redesign/ui-parts-v1/assets/icons.
Usage: python Assets/UI/LiveAnalysis/process_icons.py
"""
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "SourceAssets/redesign/ui-parts-v1/assets/icons"
OUT = Path(__file__).resolve().parent


def lerp(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def lime(img):
    # Luminance-driven colourise: dark outline -> deep green, white body -> bright lime.
    dark, mid, light = (28, 92, 22), (120, 210, 48), (214, 250, 150)
    px = img.load()
    for y in range(img.height):
        for x in range(img.width):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            t = (0.299 * r + 0.587 * g + 0.114 * b) / 255
            c = lerp(dark, mid, t / 0.72) if t < 0.72 else lerp(mid, light, (t - 0.72) / 0.28)
            px[x, y] = (*c, a)
    return img


for name, src, fn in [("live_damage", "icon-sword", None), ("live_taken", "icon-shield", None),
                      ("live_support", "icon-plus", lime)]:
    img = Image.open(SRC / f"{src}.png").convert("RGBA")
    if fn:
        img = fn(img)
    img.save(OUT / f"{name}.png")
    print(name, img.size)
