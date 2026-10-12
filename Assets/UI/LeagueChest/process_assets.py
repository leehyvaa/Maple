"""Prepare selected design 05 with a shared canvas and aligned bottom silhouette."""
from pathlib import Path
from PIL import Image
HERE = Path(__file__).resolve().parent
for name, shift in (('closed', 0), ('open', 61)):
    art = Image.open(HERE / 'raw' / f'{name}.png').convert('RGBA')
    art = art.crop((80, 1 + shift, 1213, 1120 + shift)).resize((360, 356), Image.Resampling.LANCZOS)
    out = Image.new('RGBA', (400, 368), (0, 0, 0, 0))
    out.alpha_composite(art, (20, 6))
    out.save(HERE / f'chest_{name}.png', optimize=True)
    print(name, out.size)
