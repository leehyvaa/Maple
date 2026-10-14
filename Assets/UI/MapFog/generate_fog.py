"""Builds the map-node fog-of-war textures (2026-10-13).

All textures are white; the runtime tints them (fog black, shadow black, torch warm).

Fog cells are marching-square tiles: each corner of a grid cell is explored (1) or dark (0),
and the cell's darkness is 1 - smoothstep(bilinear(corners)). Because a shared edge depends
only on its two shared corners, neighbouring cells join without seams. Corner bits run
counter-clockwise BL=1, BR=2, TR=4, TL=8; the four canonical shapes below cover every case
by 90-degree counter-clockwise rotation (rotating by k steps maps bit b to rotl4(b, k)).
"""
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
CELL = 64
LIGHT = 256
# Fully bright inside this share of the light radius; the rest fades to the shadow tint.
LIGHT_INNER = 0.72


def smoothstep(edge0, edge1, x):
    t = min(1.0, max(0.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3 - 2 * t)


def fog_cell(mask):
    bl, br, tr, tl = (mask >> 0) & 1, (mask >> 1) & 1, (mask >> 2) & 1, (mask >> 3) & 1
    img = Image.new("RGBA", (CELL, CELL))
    px = img.load()
    for y in range(CELL):
        v = 1 - (y + 0.5) / CELL  # image rows run top-down; v=1 is the top edge
        for x in range(CELL):
            u = (x + 0.5) / CELL
            f = bl * (1 - u) * (1 - v) + br * u * (1 - v) + tr * u * v + tl * (1 - u) * v
            px[x, y] = (255, 255, 255, round(255 * (1 - smoothstep(0, 1, f))))
    return img


def radial(size, alpha_of_r):
    img = Image.new("RGBA", (size, size))
    px = img.load()
    half = size / 2
    for y in range(size):
        for x in range(size):
            r = (((x + 0.5 - half) ** 2 + (y + 0.5 - half) ** 2) ** 0.5) / half
            px[x, y] = (255, 255, 255, round(255 * alpha_of_r(r)))
    return img


def main():
    shapes = {"fog_one": 1, "fog_edge": 1 | 2, "fog_diag": 1 | 4, "fog_three": 1 | 2 | 4}
    for name, mask in shapes.items():
        fog_cell(mask).save(HERE / f"{name}.png")
    Image.new("RGBA", (8, 8), (255, 255, 255, 255)).save(HERE / "fog_solid.png")
    radial(LIGHT, lambda r: smoothstep(LIGHT_INNER, 1.0, r)).save(HERE / "light_hole.png")
    radial(LIGHT, lambda r: (1 - smoothstep(0.0, 1.0, r)) ** 1.6).save(HERE / "light_glow.png")


if __name__ == "__main__":
    main()
