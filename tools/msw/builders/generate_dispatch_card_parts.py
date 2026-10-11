"""Dispatch card parts (2026-10-11): recolor/resize the existing blue-soft artwork for 9-slice use.

- dispatch-member-card.png: the HQ clinic/championship button (home-ref-button-volume-v2, 640x256, whole-image art)
  scaled to 0.4 so its bevel matches the HQ button's on-screen thickness; registered with 18px slice borders.
- dispatch-member-card-selected.png: the same card recolored to the button-accent gold (hue/saturation/value map
  measured from button-secondary -> button-accent), for the selected member.
- dispatch-choice-locked.png: button-secondary desaturated to gray, so locked dungeon rows keep the exact shape and
  40px slice borders of the other dungeon buttons (the old Maple gray button had its own thick end caps).

Usage: python tools/msw/builders/generate_dispatch_card_parts.py
Outputs go to SourceAssets/redesign/ui-parts-v1/assets/dispatch/. Upload them to the D3vBO group storage and record
the RUIDs in PresentationAssetData.csv (UI.DISPATCH_MEMBER_CARD.* and UI.DISPATCH_CHOICE.DISABLED).
"""
import colorsys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
ASSETS = ROOT / 'SourceAssets/redesign/ui-parts-v1/assets'
OUT = ASSETS / 'dispatch'
CARD_SCALE = 0.4


def recolor(image, transform):
    # Applies transform(h, s, v) -> (h, s, v) per pixel and keeps alpha.
    data = np.asarray(image.convert('RGBA')).astype(np.float64) / 255.0
    rgb = data[:, :, :3].reshape(-1, 3)
    out = np.empty_like(rgb)
    for index, (r, g, b) in enumerate(rgb):
        h, s, v = transform(*colorsys.rgb_to_hsv(r, g, b))
        out[index] = colorsys.hsv_to_rgb(h % 1.0, min(1.0, max(0.0, s)), min(1.0, max(0.0, v)))
    data[:, :, :3] = out.reshape(data.shape[0], data.shape[1], 3)
    return Image.fromarray(np.round(data * 255).astype(np.uint8), 'RGBA')


def gold(h, s, v):
    # button-secondary center (0.61,0.48,0.72) -> button-accent center (0.12,0.83,1.0); darker rim leans orange.
    return 0.08 + 0.05 * min(1.0, v / 0.72), s * 1.75, v * 1.38


def gray(h, s, v):
    # Same geometry and shading, nearly no hue, slightly darker so the row reads unavailable.
    return h, s * 0.12, v * 0.82


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    source = Image.open(ASSETS / 'home-reference/home-ref-button-volume-v2.png').convert('RGBA')
    size = (round(source.width * CARD_SCALE), round(source.height * CARD_SCALE))
    card = source.resize(size, Image.LANCZOS)
    card.save(OUT / 'dispatch-member-card.png')
    recolor(card, gold).save(OUT / 'dispatch-member-card-selected.png')
    recolor(Image.open(ASSETS / 'buttons/button-secondary.png'), gray).save(OUT / 'dispatch-choice-locked.png')
    for name in ('dispatch-member-card.png', 'dispatch-member-card-selected.png', 'dispatch-choice-locked.png'):
        with Image.open(OUT / name) as image:
            print(name, image.size)


if __name__ == '__main__':
    main()
