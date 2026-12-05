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


def verify_shared_layout():
    """Exercise the real shell ports and re-layout sequence, not just a changed viewport rectangle."""
    h = create_harness()
    h.lua.execute('''
        Vector2=function(x,y) return {x=x,y=y} end
        Vector3=function(x,y,z) return {x=x,y=y,z=z} end
        Color={white={r=1,g=1,b=1,a=1}};ImageType={Simple=0}
        DataRef=function(id) return {DataId=id} end
    ''')
    for name, methods in {
        'ManualExplorationMapPresenterLogic': {'ApplyTerrainTheme', 'ApplyTerrainCamera', 'RefreshTerrainLayout'},
        'ManualExplorationUILogic': {'RefreshMapLayout', 'PlaceEscapeUnderPartyRail'},
        'ManualExplorationLandmarkPresenterLogic': {'RefreshLayout', 'UpdateEdges'},
        'UISafeContentLayoutLogic': {'RegisterSafeContentPort', 'PrepareCurrent', 'Layout', 'ResizeTree'},
        'UILargeScreenLayoutLogic': {'RegisterLayoutPort', 'GetLayoutScreen', 'PrepareCurrentLayout', 'ApplyViewportChange'},
        'UIScreenShellPortsLogic': {'RegisterLayoutPorts'},
    }.items():
        h.load_class(name, methods)
    h.lua.execute('''
        -- This fixture contains terrain only; other map controls are exercised in manual_map_layout_regression.
        _ManualExplorationUILogic.EscapeButton=nil
        local entities={}
        function entity(name,w,h,parent)
            local path=(parent and parent.Path or '/ui')..'/'..name
            local e={Id=path,Name=name,Path=path,Parent=parent,Enable=true,children={},
                UITransformComponent={RectSize=Vector2(w,h),anchoredPosition=Vector2(0,0),
                    UIScale=Vector3(1,1,1),AnchorsMin=Vector2(.5,.5),AnchorsMax=Vector2(.5,.5)}}
            e.Children={ToTable=function() return e.children end}
            e.GetChildByName=function(_,key)
                for _,child in ipairs(e.children) do if child.Name==key then return child end end
            end
            if parent then table.insert(parent.children,e) end
            entities[path]=e;return e
        end
        local group=entity('ManualExplorationUI',1920,1080)
        local screen=entity('ScreenRoot',1920,1080,group)
        local window=entity('Window',1920,1080,screen)
        local panel=entity('MapPanel',1416,776,window)
        local clip=entity('GraphClip',1384,744,panel)
        local terrain=entity('TerrainLayer',1384,744,clip)
        for i=1,9 do
            local tile=entity('Tile'..i,1384,1384,terrain);tile.SpriteGUIRendererComponent={}
        end
        local graph=entity('GraphHost',1384,744,clip)
        local nodeLayer=entity('NodeLayer',1384,744,graph)
        nodeLayer.UITransformComponent.anchoredPosition=Vector2(-400,125)
        _EntityService={GetEntityByPath=function(_,path) return entities[path] end}
        local safe=Vector2(2107.2,1080)
        _UIViewportLayoutLogic={LayoutFrozen=true,GetSafeSize=function() return safe end,
            CommitViewport=function(_,metrics) safe=Vector2(metrics.safeWidth,metrics.safeHeight);return true end}
        _UIScreenStateLogic={CurrentScreen='MANUAL_DUNGEON',CurrentLayer='MODAL'}
        _UIScreenRegistryLogic={ResolvePresentationRootPath=function() return screen.Path end}
        _SlicedButtonPresentationLogic={States={},FrozenEntities={},IsTransitionRetained=function() return false end,
            RestoreAll=function() end,NormalizeVisible=function() end}
        _IllustratedLoadingLogic={RegisterLoadingPort=function() end}
        _PartyStatusHudUILogic={RegisterMobilityTextPort=function() end}
        _WarehousePresentationLogic={Context=nil,IsWarehouse=function() return true end}
        local layout=_UISafeContentLayoutLogic
        layout.Geometry={}
        local profile={screen='MANUAL_DUNGEON|AUTO_REPLAY|MINIGAME_TEST_RUN',group='ManualExplorationUI',
            root='ScreenRoot/Window',width=1872,names='MapPanel',fixedFactor=1.1}
        layout.Profiles={profile}
        local shell=_UILargeScreenLayoutLogic
        shell.Entries={}
        shell.PrepareCurrent=function()
            local fit=math.max(.01,math.min(1,safe.x/1920,safe.y/1080))
            window.UITransformComponent.UIScale=Vector3(fit,fit,1)
        end
        shell.PrepareChrome=function() end
        shell.CurrentLayoutKey=function() return _UIScreenStateLogic.CurrentScreen..':'..safe.x end
        _UIScreenShellPortsLogic:RegisterLayoutPorts()
        local owns=layout.Ports.ownsEntityLayout
        assert(owns(terrain) and not owns(clip),'terrain only must own the repeated geometry')
        _WarehousePresentationLogic.Context={}
        assert(owns({Path='/ui/ExpeditionMaintenanceUI/ScreenRoot/Window/EquipmentTab'}))
        assert(owns({Path='/ui/ExpeditionMaintenanceUI/ScreenRoot/Window/GrowthItemsTab'}))
        _WarehousePresentationLogic.Context=nil
        shell:PrepareCurrentLayout()
        local p=_ManualExplorationMapPresenterLogic
        p:ApplyTerrainTheme({repeatBackdropRuid='forest'}, {Enable=true})
        local function checkTiles()
            local size=math.max(clip.UITransformComponent.RectSize.x,clip.UITransformComponent.RectSize.y)
            for i,tile in ipairs(p.TerrainTiles) do
                local t=tile.UITransformComponent
                assert(math.abs(t.RectSize.x-size)<.001 and math.abs(t.RectSize.y-size)<.001,'tile is not square at live viewport size')
                assert(layout.Geometry[tostring(tile.Id)]==nil,'common layout cached runtime terrain geometry')
                if i%3~=0 then
                    local nextTile=p.TerrainTiles[i+1].UITransformComponent
                    local gap=nextTile.anchoredPosition.x-nextTile.RectSize.x/2-(t.anchoredPosition.x+t.RectSize.x/2)
                    assert(math.abs(gap)<.001,'vertical strip between tiles: '..gap)
                end
                if i<=6 then
                    local nextTile=p.TerrainTiles[i+3].UITransformComponent
                    local gap=nextTile.anchoredPosition.y-nextTile.RectSize.y/2-(t.anchoredPosition.y+t.RectSize.y/2)
                    assert(math.abs(gap)<.001,'horizontal strip between tiles: '..gap)
                end
            end
            local first=p.TerrainTiles[1].UITransformComponent.anchoredPosition
            local last=p.TerrainTiles[9].UITransformComponent.anchoredPosition
            local rect=clip.UITransformComponent.RectSize
            assert(first.x-size/2<=-rect.x/2 and last.x+size/2>=rect.x/2,'horizontal coverage lost')
            assert(first.y-size/2<=-rect.y/2 and last.y+size/2>=rect.y/2,'vertical coverage lost')
            assert(nodeLayer.UITransformComponent.anchoredPosition.x==-400,'graph coordinate owner was changed')
        end
        -- The final shell normalization is after the prepare port: coverage must already be repaired here.
        local visibleChecks=0
        _SlicedButtonPresentationLogic.NormalizeVisible=function() checkTiles();visibleChecks=visibleChecks+1 end
        for _,route in ipairs({'MANUAL_DUNGEON','AUTO_REPLAY','MINIGAME_TEST_RUN'}) do
            _UIScreenStateLogic.CurrentScreen=route
            for _,focus in ipairs({{400,0},{-9999,4500},{0,-744},{120000,-45000}}) do
                p:ApplyTerrainCamera(Vector2(focus[1],focus[2]));checkTiles()
                for _,extent in ipairs({{1957.44,1080},{2560,1080},{1920,1080},{1080,1920},{2107.2,1080}}) do
                    assert(shell:ApplyViewportChange({safeWidth=extent[1],safeHeight=extent[2]}))
                    assert(p.TerrainFocus.x==focus[1] and p.TerrainFocus.y==focus[2],'resize moved the camera')
                    shell:PrepareCurrentLayout() -- same resolution / screen reopen must not compound offsets
                end
            end
        end
        assert(visibleChecks==120)
        -- Repair a foreign size write even if TerrainTileSize itself did not change.
        local tr=p.TerrainTiles[5].UITransformComponent
        local cached=p.TerrainTileSize
        tr.RectSize=Vector2(cached-100,cached-50)
        p:RefreshTerrainLayout();assert(p.TerrainTileSize==cached);checkTiles()
        local keep=clip.UITransformComponent.RectSize
        clip.UITransformComponent.RectSize=Vector2(0,0)
        p:RefreshTerrainLayout();assert(p.TerrainTileSize==cached)
        clip.UITransformComponent.RectSize=keep;p:RefreshTerrainLayout();checkTiles()
        p:ApplyTerrainTheme({repeatBackdropRuid=''}, {Enable=true})
        p:RefreshTerrainLayout();assert(not p.TerrainRepeatEnabled and not terrain.Enable)
    ''')
    print('PASS: real layout ports/refits, 120 resize/reopen passes on 3 routes, gap-free coverage, cache repair and ownership')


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
    verify_shared_layout()


if __name__ == '__main__':
    main()
