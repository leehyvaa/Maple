"""White X-shaped sword-clash flash for the map brawl effect (2026-10-13).

White art with alpha; the runtime tints it. Two tapered blades cross at the centre, a soft glow sits
under them and four short sparks fly out between the blades.
Usage: python generate_clash.py  ->  clash_x.png (192x192)
"""
import math
from pathlib import Path
from PIL import Image

SIZE = 192
HALF = SIZE / 2


def blade_alpha(x, y, angle, length, width):
    # Distance-to-axis lens: widest at the centre, a sharp point at both ends.
    ca, sa = math.cos(angle), math.sin(angle)
    u = x * ca + y * sa
    v = -x * sa + y * ca
    t = abs(u) / length
    if t >= 1:
        return 0.0
    half_width = width * (1 - t) ** 1.4
    if half_width <= 0:
        return 0.0
    d = abs(v) / half_width
    return max(0.0, min(1.0, 1.6 * (1 - d)))


def spark_alpha(x, y, angle, start, end, width):
    ca, sa = math.cos(angle), math.sin(angle)
    u = x * ca + y * sa
    v = -x * sa + y * ca
    if u < start or u > end:
        return 0.0
    t = (u - start) / (end - start)
    half_width = width * (1 - t)
    if half_width <= 0:
        return 0.0
    return max(0.0, min(1.0, 1.4 * (1 - abs(v) / half_width)))


def main():
    image = Image.new("RGBA", (SIZE, SIZE), (255, 255, 255, 0))
    pixels = image.load()
    blades = [(math.radians(45), 84, 12.0), (math.radians(-45), 84, 12.0)]
    sparks = [(math.radians(a), 30, 62, 2.6) for a in (0, 90, 180, 270)]
    for py in range(SIZE):
        for px in range(SIZE):
            x, y = px + 0.5 - HALF, py + 0.5 - HALF
            r = math.hypot(x, y) / HALF
            glow = 0.55 * max(0.0, 1 - r / 0.62) ** 2
            core = max(0.0, 1 - math.hypot(x, y) / 13.0)
            a = glow + core
            for angle, length, width in blades:
                a = max(a, blade_alpha(x, y, angle, length, width))
            for angle, start, end, width in sparks:
                a = max(a, 0.85 * spark_alpha(x, y, angle, start, end, width))
            pixels[px, py] = (255, 255, 255, int(round(min(1.0, a) * 255)))
    out = Path(__file__).with_name("clash_x.png")
    image.save(out)
    print("wrote", out)


if __name__ == "__main__":
    main()
