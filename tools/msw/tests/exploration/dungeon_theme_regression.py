"""Actual mLua theme methods with CSV data; native rendering is a test double."""
import csv
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class DungeonThemes(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.lua.execute("function Vector2(x,y) return {x=x,y=y} end")
        for name, methods in {
            'PresentationAssetCatalogLogic': {'FindRuid', 'GetRuid', 'Get', 'CopyValue'},
            'ManualExplorationPresentationCatalogLogic': None,
            'ManualExplorationMapViewPolicyLogic': {'BuildTheme'},
            'ManualExplorationMapPresenterLogic': {'ApplyTheme'},
            'ExpeditionDispatchBackgroundSupportLogic': None,
            'DungeonThemePresentationLogic': None,
        }.items():
            self.h.load_class(name, methods)
        lua = self.h.lua
        def rows(name):
            with (ROOT / 'RootDesk/MyDesk/Data/Catalogs' / name).open(encoding='utf-8-sig', newline='') as f:
                return lua.table_from(list(csv.DictReader(f)), recursive=True)
        lua.globals().themeRows = rows('ManualThemeColorData.csv')
        lua.globals().assetRows = rows('PresentationAssetData.csv')
        lua.execute('''
            Color=setmetatable({white={r=1,g=1,b=1,a=1}},
                {__call=function(_,r,g,b,a) return {r=r,g=g,b=b,a=a} end})
            DataRef=function(x) return x end
            ImageType={Simple=0,Sliced=1};PreserveSpriteType={None=0,AspectOnly=1}
            log_warning=function() end
            _EntityService={GetEntityByPath=function() return nil end}
            a=_PresentationAssetCatalogLogic
            function a:EnsureLoaded() return true end
            a.Entries={}
            for _,row in ipairs(assetRows) do a.Entries[row.assetKey]=row end
            _PresentationAssetVariantCatalogLogic={Resolve=function(_,key,ruid) return ruid end}
            c=_ManualExplorationPresentationCatalogLogic
            function c:EnsureLoaded() return true end
            local dataset={GetRowCount=function() return #themeRows end,
                GetCell=function(_,row,key) return themeRows[row][key] end}
            local result=c:LoadPresentationThemes(dataset)
            assert(result.ok,'actual theme CSV must pass its production loader')
            c.Themes=result.themes;c.OrderedThemes=result.orderedThemes
            _PresentationCopyCatalogLogic={Text=function(_,key) return key end}
            _ExpeditionPresentationUILogic={ReplayOwner='NONE'}
            _ManualExplorationMapGraphPresenterLogic={GetContext=function() return {GetRun=function() return {dungeonId='DUN_MID_LAVA'} end} end}
            nodes={}
            function entity(id)
                return {Id=id,Enable=true,Children={ToTable=function() return {} end},GetChildByName=function() return nil end,SpriteGUIRendererComponent={ImageRUID='original',
                    Type=1,PreserveSprite=0,Color={r=.2,g=.3,b=.4,a=1}}}
            end
            _PlacementCombatPresenterLogic={Find=function(_,path)
                if not nodes[path] then nodes[path]=entity(path) end
                return nodes[path]
            end}
            p=_DungeonThemePresentationLogic
            p:Install({Find=function(path) return _PlacementCombatPresenterLogic:Find(path) end,
                GetFallbackDungeonId=function()
                    return _ExpeditionPresentationUILogic.ReplayOwner=='MANUAL' and 'DUN_MID_LAVA' or ''
                end})
            bg='/GridSurface/ArenaViewport/Background'
            light='/GridSurface/ArenaViewport/ThemeLighting'
            function replay(id,boss)
                return {dungeonId=id,cues={{type='SPAWN',boss=boss~=nil,team='MONSTER',monsterId=boss or 'slime'}}}
            end
        ''')

    def test_all_twenty_dungeons_use_exact_catalog_art_or_theme_fallback(self):
        self.h.lua.execute('''
            local seen={}
            for _,theme in ipairs({'FOREST','LAVA','RUINS','SNOW','UNDERWATER'}) do
                local low=a:FindRuid('DUNGEON','DUN_LOW_'..theme,'MAP_BACKDROP')
                assert(low~='' and not seen[low]);seen[low]=true
                for _,grade in ipairs({'LOW','MID','UP','TOP'}) do
                    for _,slot in ipairs({'MAP_BACKDROP','SELECT_BACKGROUND'}) do
                        local key='DUNGEON.DUN_'..grade..'_'..theme..'.'..slot
                        local exact=a.Entries[key]
                        assert(a:FindRuid('DUNGEON','DUN_'..grade..'_'..theme,slot)==(exact and exact.ruid or a.Entries['DUNGEON.DUN_LOW_'..theme..'.'..slot].ruid))
                    end
                end
            end
        ''')

    def test_exact_override_variant_and_unknown_isolation(self):
        self.h.lua.execute('''
            local key='DUNGEON.DUN_TOP_FOREST.MAP_BACKDROP'
            a.Entries[key]={category='DUNGEON',ownerId='DUN_TOP_FOREST',slot='MAP_BACKDROP',assetKey=key,ruid='override'}
            _PresentationAssetVariantCatalogLogic.Resolve=function(_,k,r) return 'variant:'..r end
            assert(a:FindRuid('DUNGEON','DUN_TOP_FOREST','MAP_BACKDROP')=='variant:override')
            assert(a:FindRuid('DUNGEON','DUN_MID_FOREST','MAP_BACKDROP'):sub(1,8)=='variant:')
            assert(a:FindRuid('MONSTER','DUN_MID_FOREST','MAP_BACKDROP')=='')
            assert(a:FindRuid('DUNGEON','DUN_MID_UNKNOWN','MAP_BACKDROP')=='')
            assert(a:FindRuid('DUNGEON','DUN_MID_FOREST','UNKNOWN')=='')
        ''')

    def test_palette_aliases_and_boss_identity(self):
        self.h.lua.execute('''
            for alias,expected in pairs({CANYON='CANYON',UNDERWATER='CANYON',VOLCANO='LAVA',GLACIER='SNOW',RUINS='RUINS',FOREST='DEFAULT'}) do
                assert(c:GetThemeForDungeon('DUN_TOP_'..alias).themeId==expected)
                assert(a:FindRuid('DUNGEON','DUN_TOP_'..alias,'MAP_BACKDROP')~='')
            end
            for suffix,expected in pairs({forest='LOTUS',snow='DAMIEN',lava='LUCID',ruins='WILL'}) do
                assert(c:GetThemeForDungeon('boss_dimensional_'..suffix).themeId==expected)
            end
            local t=c:GetThemeForDungeon('DUN_TOP_LAVA');t.map.r=0
            assert(c:GetThemeForDungeon('DUN_TOP_LAVA').map.r>0)
        ''')

    def test_manual_scenes_switch_and_unknown_clears_art(self):
        self.h.lua.execute('''
            local backdrop,badge=entity('back'),entity('badge')
            local function landscape(id)
                local root=entity(id); local list,children={},{}
                for _,name in ipairs({'FOREST','LAVA','SNOW_FOREST','RUINS','CANYON'}) do
                    local child=entity(name);child.Name=name
                    table.insert(list,child);children[name]=child
                end
                root.Children={ToTable=function() return list end}
                root.GetChildByName=function(_,name) return children[name] end
                return root
            end
            local activity,event=landscape('activity'),landscape('event')
            for _,id in ipairs({'FOREST','LAVA','SNOW','RUINS','UNDERWATER','UNKNOWN'}) do
                local theme=_ManualExplorationMapViewPolicyLogic:BuildTheme('DUN_TOP_'..id)
                _ManualExplorationMapPresenterLogic:ApplyTheme(theme,backdrop,badge,{},activity,event)
                local expected=theme.backdropRuid~='' and theme.backdropRuid or '2860136c06ab075439721c027de365af'
                assert(backdrop.SpriteGUIRendererComponent.ImageRUID==expected)
                local variant=({SNOW='SNOW_FOREST',UNDERWATER='CANYON',UNKNOWN='FOREST'})[id] or id
                for _,root in ipairs({activity,event}) do
                    local active=0
                    for _,child in ipairs(root.Children:ToTable()) do
                        if child.Enable then active=active+1;assert(child.Name==variant) end
                    end
                    assert(active==1,'exactly one landscape owns each scene')
                    assert(root.SpriteGUIRendererComponent.ImageRUID=='original',
                        'activity landscapes must not inherit the map backdrop image')
                end
            end
            assert(backdrop.SpriteGUIRendererComponent.PreserveSprite==PreserveSpriteType.None)
        ''')

    def test_combat_theme_floor_is_shared_by_preparation_and_replay(self):
        self.h.lua.execute('''
            for _,grade in ipairs({'LOW','MID','UP','TOP'}) do
                for suffix,ruid in pairs({FOREST='cd4c79afc9174f04bd8c54215ce5ccc6',
                    LAVA='839b97f3e817445d8daaa51b9801ec22',
                    VOLCANO='839b97f3e817445d8daaa51b9801ec22',
                    UNDERWATER='becc6a6b19f04bfd9950a498b9da2fc0',
                    CANYON='becc6a6b19f04bfd9950a498b9da2fc0',
                    SNOW='731ff485aa6b4b079296b20b803cb078',
                    GLACIER='731ff485aa6b4b079296b20b803cb078',
                    RUINS='f39f5781cc044b2f9c0faa50b0f05a0c'}) do
                    local id='DUN_'..grade..'_'..suffix
                    local data=replay(id)
                    data.preparation=true
                    p:ApplyCombat(data)
                    assert(nodes[bg].SpriteGUIRendererComponent.ImageRUID==ruid)
                    data.preparation=false
                    p:ApplyCombat(data)
                    assert(nodes[bg].SpriteGUIRendererComponent.ImageRUID==ruid)
                end
            end
        ''')

    def test_combat_boss_lighting_keeps_map_art_and_light_panels(self):
        self.h.lua.execute('''
            local expected=a:FindRuid('DUNGEON','DUN_TOP_RUINS','COMBAT_BACKDROP')
            for suffix,palette in pairs({forest='LOTUS',snow='DAMIEN',lava='LUCID',ruins='WILL'}) do
                local data=replay('DUN_TOP_RUINS','boss_dimensional_'..suffix)
                p:ApplyCombat(data)
                assert(nodes[bg].SpriteGUIRendererComponent.ImageRUID==expected)
                local tint=nodes[light].SpriteGUIRendererComponent.Color
                assert(tint.r==c.Themes[palette].scene.r and tint.a==.22)
                assert(nodes['/Inspection/Tooltip'].SpriteGUIRendererComponent.Color.r>=.84)
                assert(data.cues[1].monsterId=='boss_dimensional_'..suffix and #data.cues==1)
            end
            p:ApplyCombat(replay('DUN_TOP_RUINS','boss_hidden_stumpy'))
            assert(nodes[light].SpriteGUIRendererComponent.Color.a==.10)
            assert(nodes[light].SpriteGUIRendererComponent.Color.r==c.Themes.RUINS.scene.r)
        ''')

    def test_combat_floor_covers_the_whole_screen_and_follows_the_board_scale(self):
        # 2026-10-13: no board panel; the floor art covers the physical screen at its own aspect, also when
        # FitStage shrinks the centred board (ScreenToLocalUIPosition ignores ancestor UIScale in Maker), and a
        # hit shake on GridSurface moves the floor with the actors instead of triggering a re-fit.
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/ExpeditionPresentationRuleData.csv').open(encoding='utf-8-sig', newline='') as f:
            rules = {r['ruleId'].upper(): float(r['value']) for r in csv.DictReader(f) if r['enabled'] == 'true'}
        self.h.lua.globals().ruleValues = self.h.lua.table_from(rules)
        self.h.lua.execute('''
            Vector3=function(x,y,z) return {x=x,y=y,z=z} end
            AlignmentType={Center=4}
            _ExpeditionPresentationRuleCatalogLogic={GetRuleSnapshot=function() return ruleValues end,
                GetNumber=function(_,id) return ruleValues[id] or 0 end,
                MissingSnapshotRuleZero=function() return 0 end}
            local bleed=ruleValues.COMBAT_ARENA_SHAKE_BLEED
            assert(bleed>=32,'bleed covers the strongest local shake (8 px x intensity 2) on both sides')
            local stage={UITransformComponent={UIScale={x=1,y=1}}}
            local frameEntity={Parent=stage,UITransformComponent={UIScale={x=1,y=1},shift=0}}
            local surface={Parent=frameEntity,UITransformComponent={UIScale={x=1,y=1},shift=0}}
            local vp='/GridSurface/ArenaViewport'
            nodes[vp]=entity(vp)
            nodes[vp].EnabledInHierarchy=true
            nodes[vp].Parent=surface
            nodes[vp].UITransformComponent={UIScale={x=1,y=1},RectSize={x=1680,y=880},anchoredPosition={x=0,y=0}}
            nodes[bg]=entity(bg)
            nodes[bg].UITransformComponent={RectSize={x=1680,y=880},anchoredPosition={x=0,y=0}}
            -- Native conversion: local to the given transform's displaced origin, blind to ancestor scale.
            _UILogic={ScreenWidth=1920,ScreenHeight=1080,ScreenToLocalUIPosition=function(_,point,t)
                return {x=point.x-_UILogic.ScreenWidth/2-t.shift,y=point.y-_UILogic.ScreenHeight/2}
            end}
            local function near(a,b) return math.abs(a-b)<0.01 end
            p:ApplyCombat(replay('DUN_LOW_LAVA'))
            local mask,art=nodes[vp].UITransformComponent,nodes[bg].UITransformComponent
            assert(near(mask.RectSize.x,1920+bleed) and near(mask.RectSize.y,1080+bleed),'the arena mask is the whole screen')
            assert(near(art.RectSize.x,1920+bleed) and near(art.RectSize.y,(1920+bleed)/1.5),'1536x1024 art covers 16:9 by width')
            assert(nodes[bg].SpriteGUIRendererComponent.PreserveSprite==PreserveSpriteType.AspectOnly,'art is never stretched')
            -- A hit shake jitters the surface: the floor is not re-centred against it.
            local key=p.ArenaFitKey
            surface.UITransformComponent.shift=12
            p:OnUpdate(0.016)
            assert(p.ArenaFitKey==key and near(mask.anchoredPosition.x,0),'a shake does not re-fit the floor')
            surface.UITransformComponent.shift=0
            -- A narrow tablet: the stage shrinks the board, the floor still reaches every screen edge.
            _UILogic.ScreenWidth=1440
            stage.UITransformComponent.UIScale={x=0.75,y=0.75}
            p:OnUpdate(0.016)
            assert(near(mask.RectSize.x,1920+bleed) and near(mask.RectSize.y,1440+bleed),'mask undoes the stage scale')
            assert(near(art.RectSize.y,1440+bleed) and near(art.RectSize.x,(1440+bleed)*1.5),'4:3 screen is covered by height')
            -- The forest art has its own aspect row keyed by its RUID.
            _UILogic.ScreenWidth=1920
            stage.UITransformComponent.UIScale={x=1,y=1}
            p:ApplyCombat(replay('DUN_LOW_FOREST'))
            assert(near(art.RectSize.y,(1920+bleed)/1.668),'forest art keeps 1620x971')
        ''')

    def test_stop_and_unrelated_replay_restore_authored_state(self):
        self.h.lua.execute('''
            p:ApplyCombat(replay('DUN_MID_FOREST'))
            p:ApplyCombat(replay('DUN_TOP_SNOW'))
            p:ApplyCombat({cues={}})
            assert(nodes[bg].SpriteGUIRendererComponent.ImageRUID=='original')
            assert(nodes[bg].SpriteGUIRendererComponent.Type==1)
            assert(nodes[bg].SpriteGUIRendererComponent.PreserveSprite==0)
            assert(not nodes[light].Enable and next(p.OriginalSprites)==nil)
            p:Reset();p:OnEndPlay()
            assert(nodes['/Inspection/Tooltip'].SpriteGUIRendererComponent.Color.r==.2)
        ''')

    def test_prepared_battle_keeps_renderers_until_theme_changes(self):
        self.h.lua.execute('''
            p:ApplyCombat(replay('DUN_MID_FOREST'))
            local background=nodes[bg].SpriteGUIRendererComponent.ImageRUID
            local tint=nodes[light].SpriteGUIRendererComponent.Color
            local resets,paints=0,0
            local reset,paint=p.Reset,p.Paint
            function p:Reset() resets=resets+1;return reset(self) end
            function p:Paint(...) paints=paints+1;return paint(self,...) end
            p:ApplyCombat(replay('DUN_MID_FOREST'))
            assert(resets==0 and paints==0,'prepared scene must not briefly restore authored art')
            assert(nodes[bg].SpriteGUIRendererComponent.ImageRUID==background)
            assert(nodes[light].Enable and nodes[light].SpriteGUIRendererComponent.Color==tint)
            p:ApplyCombat(replay('DUN_MID_FOREST','boss_dimensional_forest'))
            assert(resets==1 and paints>0,'authoritative boss lighting still replaces a different theme')
            p:Reset()
            assert(nodes[bg].SpriteGUIRendererComponent.ImageRUID=='original' and p.ActiveThemeKey=='')
        ''')

    def test_legacy_manual_fallback_does_not_leak_into_other_modes(self):
        self.h.lua.execute('''
            assert(p:ResolveDungeonId({})=='')
            assert(p:ResolveDungeonId({themeId='CANYON'})=='DUN_LOW_CANYON')
            assert(p:ResolveDungeonId({themeId='UNKNOWN'})=='')
            assert(p:ResolveDungeonId({preparation=true})=='')
            _ExpeditionPresentationUILogic.ReplayOwner='MANUAL'
            assert(p:ResolveDungeonId({})=='DUN_MID_LAVA')
            assert(p:ResolveDungeonId({dungeonId='DUN_TOP_SNOW'})=='DUN_TOP_SNOW')
        ''')

    def test_dispatch_cancel_restores_rendering_mode(self):
        self.h.lua.execute('''
            local view=_ExpeditionDispatchBackgroundSupportLogic;view.ContentEntity=entity('dispatch')
            local artwork=entity('artwork')
            local clip={Enable=false,UITransformComponent={},GetChildByName=function(_,name)
                return name=='Artwork' and artwork or nil end}
            _EntityService.GetEntityByPath=function(_,path)
                return path=='/ui/ExpeditionDispatchUI/ScreenRoot/Window/Content/DungeonStep/BackgroundClip' and clip or nil end
            _UILogic={SetSiblingIndex=function(_,transform,index)assert(transform==clip.UITransformComponent and index==1)end}
            local logic=_ExpeditionDispatchBackgroundSupportLogic
            logic:ApplyDungeonSelectionBackground('DUN_TOP_LAVA')
            local sprite=artwork.SpriteGUIRendererComponent
            assert(sprite.Type==0 and sprite.PreserveSprite==1 and clip.Enable)
            assert(view.ContentEntity.SpriteGUIRendererComponent.ImageRUID=='original')
            logic:ApplyDungeonSelectionBackground('DUN_TOP_SNOW')
            logic:RestoreDefaultBackground()
            local background=view.ContentEntity.SpriteGUIRendererComponent
            assert(background.ImageRUID==logic:GetDefaultDungeonSelectionBackgroundRuid())
            assert(background.Type==1 and background.PreserveSprite==0 and not view.DispatchBackgroundCaptured and not clip.Enable)
        ''')

    def test_server_result_preserves_theme_metadata_without_rng_changes(self):
        self.h.load_class('HeadlessCombatLogic', {'AssembleBattleResult'})
        self.h.load_class('HeadlessCombatUnitTargetLogic', {'CountAlive'})
        self.h.load_class('HeadlessCombatResultLogic')
        self.h.lua.execute('''
            _CombatRuntimeCatalogLogic={GetInteger=function(_,key)
                if key=='MILLISECONDS_PER_SECOND' then return 1000 end
                return 200
            end}
            local rng={drawIndex=7}
            local result=_HeadlessCombatLogic:AssembleBattleResult({}, {}, {}, {}, rng,
                {dungeonId='DUN_TOP_SNOW',themeId='SNOW',kind='BOSS'}, 123, 'PARTY', 9, 10000, 1800)
            assert(result.dungeonId=='DUN_TOP_SNOW' and result.themeId=='SNOW')
            assert(result.rngDrawIndex==7 and rng.drawIndex==7 and result.winner=='PARTY')
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
