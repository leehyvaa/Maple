"""Measure existing PNG alpha bounds; generate display-only mLua scale profiles."""
import csv
import json
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
TARGET = 0.88
OUTPUT = ROOT / 'RootDesk/MyDesk/Shared/Presentation/ItemIconFitLogic.mlua'


def profiles():
    with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/GrowthItemCatalogData.csv').open(encoding='utf-8-sig') as source:
        catalog = list(csv.DictReader(source))
    allowed = {r['iconImageRuid'] for r in catalog if r['enabled'] == 'true' and r['storageCategory'] in {'MATERIAL', 'CONSUMABLE'}
               and not r['itemId'].startswith('skill_stone.') and r['itemId'] not in {'dimension_crystal', 'expedition_rename_ticket'}}
    assets = json.loads((ROOT / 'Assets/UI/ItemIcons/manifest.json').read_text(encoding='utf-8'))['items']
    result = {}
    for item in assets:
        if item.get('status') != 'uploaded' or item.get('ruid') not in allowed:
            continue
        with Image.open(ROOT / item['path']) as image:
            width, height = image.size
            # Generated PNGs contain alpha=1 residue across the transparent canvas.
            # Exclude that invisible residue, while retaining every meaningful edge pixel.
            bounds = image.convert('RGBA').getchannel('A').point(lambda a: 255 if a >= 2 else 0).getbbox()
        if bounds is None:
            raise ValueError(f"Empty icon: {item['id']}")
        left, top, right, bottom = bounds
        # Measure from the canvas centre, so even off-centre art remains within its slot.
        extent = max(1 - 2 * left / width, 2 * right / width - 1,
                     1 - 2 * top / height, 2 * bottom / height - 1)
        scale = max(1.0, min(2.5, TARGET / extent))
        if scale > 1.01:
            result[item['ruid']] = (scale, item['id'])
    return result


def generate():
    entries = profiles()
    rows = '\n'.join(f'\t\t\t["{ruid}"] = {scale:.6f}, -- {item_id}' for ruid, (scale, item_id) in sorted(entries.items()))
    return '''@Logic
script ItemIconFitLogic extends Logic
\t@ExecSpace("ClientOnly")
\tmethod table Profiles()
\t\t-- Generated from existing alpha bounds; IDs and resource data are unchanged.
\t\tif self._T.profiles == nil then
\t\t\tself._T.profiles = {
''' + rows + '''
\t\t\t}
\t\tend
\t\treturn self._T.profiles
\tend

\t@ExecSpace("ClientOnly")
\tmethod number ScaleForRuid(string ruid)
\t\t-- Only small authored material/consumable art grows; other resource types keep their size.
\t\treturn self:Profiles()[ruid or ""] or 1
\tend

\t@ExecSpace("ClientOnly")
\tmethod void Apply(SpriteGUIRendererComponent renderer)
\t\t-- Fit the art inside the existing rect, and reset scale when a pooled icon changes items.
\t\tif not isvalid(renderer) then return end
\t\tlocal reference = renderer.ImageRUID
\t\tlocal scale = self:ScaleForRuid(reference ~= nil and reference.DataId or "")
\t\trenderer.LocalScale = Vector2(scale, scale)
\tend

\t@ExecSpace("ClientOnly")
\tmethod void OnBeginPlay()
\t\t-- Warm the immutable display profiles and provide a Maker boot marker.
\t\tlocal count = 0
\t\tfor _, value in pairs(self:Profiles()) do count += 1 end
\t\tlog("[VRF] ITEM_ICON_FIT_READY profiles=" .. tostring(count))
\tend
end
'''


if __name__ == '__main__':
    OUTPUT.write_text(generate(), encoding='utf-8')
    data = profiles()
    print(f'Generated {len(data)} icon profiles; lava scale=' + str(next((scale for scale, item in data.values() if item == 'MAT_LAVA_ESSENCE'), 1)))
