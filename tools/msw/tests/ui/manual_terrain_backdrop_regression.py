"""Execute authored terrain methods against explicit native UI ports.

Covers camera continuity/coverage, tier mappings, resolution changes and
screen recreation. This is local Lua validation, not a Maker render test.
"""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


def main():
    h = create_harness()
    h.lua.execute('''
    function Vector2(x,y) return {x=x,y=y} end
    Color = {white={r=1,g=1,b=1,a=1}}
    ImageType = {Simple=0}
    function DataRef(ruid) return {DataId=ruid} end
    function makeLayer(width,height)
        local root = {Enable=false, Parent={UITransformComponent={RectSize=Vector2(width,height)}}, tiles={}}
        for i=1,9 do root.tiles['Tile'..i] = {SpriteGUIRendererComponent={},UITransformComponent={}} end
        function root:GetChildByName(name) return self.tiles[name] end
        return root
    end
    root = makeLayer(1384,744)
    backdrop = {Enable=true}
    _EntityService = {GetEntityByPath=function() return root end}
    ''')
    presenter = h.load_class('ManualExplorationMapPresenterLogic', {
        'ApplyTerrainTheme', 'ApplyTerrainCamera', 'ResetTerrainBackdrop'})
    h.lua.execute('''
    p = _ManualExplorationMapPresenterLogic
    function apply(ruid) p:ApplyTerrainTheme({repeatBackdropRuid=ruid,dungeonId='test'},backdrop) end
    function checkCoverage(fx,fy)
        p:ApplyTerrainCamera(Vector2(fx,fy))
        local rect=root.Parent.UITransformComponent.RectSize
        for ix=0,12 do for iy=0,12 do
            local x=-rect.x/2+rect.x*ix/12
            local y=-rect.y/2+rect.y*iy/12
            local covered=false
            for _,tile in ipairs(p.TerrainTiles) do
                local tr=tile.UITransformComponent
                if math.abs(x-tr.anchoredPosition.x)<=tr.RectSize.x/2+1e-8
                    and math.abs(y-tr.anchoredPosition.y)<=tr.RectSize.y/2+1e-8 then covered=true break end
            end
            assert(covered,'viewport hole')
        end end
        local center=p.TerrainTiles[5].UITransformComponent.anchoredPosition
        assert(math.abs((center.x+fx)/p.TerrainTileSize-math.floor((center.x+fx)/p.TerrainTileSize+0.5))<1e-8)
        assert(math.abs((center.y+fy)/p.TerrainTileSize-math.floor((center.y+fy)/p.TerrainTileSize+0.5))<1e-8)
    end
    apply('forest')
    assert(root.Enable and not backdrop.Enable and #p.TerrainTiles==9)
    for _,pt in ipairs({{0,0},{100,200},{691,373},{692,744},{693,745},{-693,-745},{120000,-45000}}) do
        checkCoverage(pt[1],pt[2])
    end
    checkCoverage(100,200)
    assert(p.TerrainTiles[5].UITransformComponent.anchoredPosition.x==-100)
    assert(p.TerrainTiles[5].UITransformComponent.anchoredPosition.y==-200)
    root.Parent.UITransformComponent.RectSize=Vector2(540,960)
    checkCoverage(4500,-9999)
    assert(p.TerrainTileSize==960)
    apply('snow')
    for _,tile in ipairs(p.TerrainTiles) do
        assert(tile.SpriteGUIRendererComponent.ImageRUID.DataId=='snow')
        assert(tile.SpriteGUIRendererComponent.RaycastTarget==false)
    end
    root.destroyed=true
    root=makeLayer(1384,744)
    apply('snow')
    assert(root.tiles.Tile5.SpriteGUIRendererComponent.ImageRUID.DataId=='snow','same-RUID screen recreation')
    checkCoverage(-1400,2500)
    apply('')
    assert(not root.Enable and backdrop.Enable)
    root.tiles.Tile9.destroyed=true
    root.tiles.Tile9=nil
    apply('ruins')
    assert(not root.Enable and backdrop.Enable and #p.TerrainTiles==0)
    root.tiles.Tile9={SpriteGUIRendererComponent={},UITransformComponent={}}
    apply('ruins')
    assert(root.Enable and root.tiles.Tile9.SpriteGUIRendererComponent.ImageRUID.DataId=='ruins')
    p:ResetTerrainBackdrop()
    assert(not root.Enable and not p.TerrainRepeatEnabled and #p.TerrainTiles==0 and p.TerrainTileSize==0)
    ''')
    base = ROOT / 'RootDesk/MyDesk/Data/Catalogs'
    with (base / 'PresentationAssetData.csv').open(encoding='utf-8-sig', newline='') as stream:
        rows = {r['assetKey']: r for r in csv.DictReader(stream)}
    with (base / 'PresentationAssetVariantData.csv').open(encoding='utf-8-sig', newline='') as stream:
        variants = list(csv.DictReader(stream))
    selected = {'FOREST': '2d6415b1f6af4af5a16e389e84eb9bcd',
                'SNOW': 'f36faa11907148bda59feb09e12da865',
                'RUINS': '634c47c6a00442dcbfa806f51fe38720',
                'UNDERWATER': 'b0e57e07ca724df5ba5408b27a19a1bd',
                'LAVA': '55095f599dfd486595f6b32b0a7570df'}
    for theme, ruid in selected.items():
        for tier in ('LOW', 'MID', 'UP', 'TOP'):
            for slot in ('MAP_BACKDROP', 'MAP_REPEAT_BACKDROP'):
                key = f'DUNGEON.DUN_{tier}_{theme}.{slot}'
                assert rows[key]['ruid'] == ruid, key
                matched = [r for r in variants if r['logicalAssetKey'] == key]
                assert matched and all(r['pcRuid'] == ruid and r['mobileRuid'] == ruid for r in matched), key
    print('PASS: authored terrain camera coverage/phase, resize, themes, recovery, cleanup and 40 catalog mappings')


if __name__ == '__main__':
    main()
