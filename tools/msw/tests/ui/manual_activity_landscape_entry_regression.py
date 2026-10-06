"""Exercise real scene entry methods with UIBuilder geometry and catalog RUIDs.

Native rendering, timers and avatar playback are explicit ports. This is local
Lua regression coverage, not a Maker build or visual verification.
"""
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class LandscapeEntryRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Structured UI is inspected through its native builder, never raw JSON.
        result = subprocess.run(['node', '-e', r'''
const {UIBuilder}=require('./.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs');
const b=UIBuilder.read('ui/ManualExplorationUI.ui');
console.log(JSON.stringify(b.listEntities().map(e=>({name:e.name,path:e.path,enable:e.enable,
  transform:b.getComponent(e.path,'MOD.Core.UITransformComponent'),
  sprite:b.getComponent(e.path,'MOD.Core.SpriteGUIRendererComponent')}))));
'''], cwd=ROOT, check=True, capture_output=True, text=True)
        cls.nodes = json.loads(result.stdout.strip().splitlines()[-1])

    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.lua.globals().uiNodes = self.lua.table_from(self.nodes, recursive=True)
        self.lua.execute('''
        function Vector2(x,y) return {x=x,y=y} end
        Color=setmetatable({white={r=1,g=1,b=1,a=1}},
            {__call=function(_,r,g,b,a) return {r=r,g=g,b=b,a=a} end})
        ImageType={Simple=0}
        function DataRef(ruid) return {DataId=ruid} end
        entities={}
        for _,node in ipairs(uiNodes) do
            local e={Name=node.name,Enable=node.enable,children={},
                UITransformComponent=node.transform,SpriteGUIRendererComponent=node.sprite,
                TextGUIRendererComponent={Text=''},AvatarGUIRendererComponent={}}
            e.Children={ToTable=function() return e.children end}
            function e:GetChildByName(name)
                for _,child in ipairs(self.children) do if child.Name==name then return child end end
            end
            entities[node.path]=e
            local parentPath=string.match(node.path,'^(.*)/[^/]+$')
            e.Parent=entities[parentPath]
            if e.Parent then table.insert(e.Parent.children,e) end
        end
        _EntityService={GetEntityByPath=function(_,path) return entities[path] end}
        function part(path) return entities['/ui/ManualExplorationUI/ScreenRoot/'..path] end
        activityRoot=part('ActivityRoot')
        scene=part('ActivityRoot/Forest')
        eventScene=part('EventRoot/Window/Forest')
        function assertScene(host,key,baseline)
            assert(host.Enable,'landscape host remains hidden')
            for _,variant in ipairs(host.Children:ToTable()) do
                assert(variant.Enable==(variant.Name==key),'wrong variant '..variant.Name..' expected '..key)
            end
            local selected=host:GetChildByName(key)
            for _,layer in ipairs(selected.Children:ToTable()) do
                local nodes=layer.Name=='Ground' and layer.Children:ToTable() or {layer}
                for _,node in ipairs(nodes) do
                    local slot=string.match(node.Name,'^([A-Z]+)_')
                    local artwork=node:GetChildByName('Artwork') or node
                    if slot and artwork.SpriteGUIRendererComponent then
                        assert(artwork.Enable,'artwork disabled')
                        assert(artwork.SpriteGUIRendererComponent.ImageRUID.DataId==
                            _PresentationAssetCatalogLogic:GetRuid('UI.SCENE_'..key..'.'..slot),'wrong catalog RUID')
                    end
                end
            end
            if baseline then assert(selected:GetChildByName('Ground').UITransformComponent.anchoredPosition.y==baseline,
                'platform does not match actor/ore baseline') end
        end
        _TimerService={SetTimerRepeat=function() return 1 end,ClearTimer=function() end}
        _UtilLogic.ElapsedSeconds=0
        _ManualExplorationPresentationCatalogLogic={GetSharedWalkPlayRate=function() return 1 end,
            GetSharedMotionTickSeconds=function() return .1 end}
        ''')
        self.h.load_class('ManualExplorationMapPresenterLogic', {
            'ApplyActivityLandscape', 'AlignActivityGround', 'PrepareActivityLandscape'})

    def test_gathering_entry_replaces_stale_scene_from_active_run(self):
        self.h.load_class('ManualExplorationActivityPresenterLogic', {'ApplyGatheringSceneStart'})
        self.h.load_class('ManualExplorationMapGraphPresenterLogic', {'SupportStartGatheringPresentation'})
        self.lua.execute('''
        local presenter=_ManualExplorationActivityPresenterLogic
        presenter.BuildGatheringSite=function() return {} end
        presenter.ApplyGatheringSite=function() end
        presenter.BuildGatheringPositions=function() return {{x=-400},{x=-200},{x=0}} end
        presenter.PlayAvatarBodyState=function() end
        MapleAvatarBodyActionState={Walk='walk'}
        local graph=_ManualExplorationMapGraphPresenterLogic
        graph.SupportApplyPartyActivityAppearances=function() end
        local dungeon='DUN_MID_RUINS'
        local ctx={GetRun=function() return {dungeonId=dungeon} end,
            GetSelectedDungeonId=function() return 'DUN_LOW_FOREST' end,
            GetMapWindow=function() return part('Window') end,
            GetActivityRoot=function() return activityRoot end,GetEventRoot=function() return part('EventRoot') end,
            GetMiniGamePopup=function() return part('ActivityRoot/MiniGamePopup') end,
            GetTrapNotice=function() return part('ActivityRoot/TrapNotice') end,
            GetActivityTitle=function() return {} end,GetActivityLog=function() return {} end,
            GetOre1=function() return part('ActivityRoot/Ore1') end,
            GetOre2=function() return part('ActivityRoot/Ore2') end,
            GetOre3=function() return part('ActivityRoot/Ore3') end,
            GetSealedChest=function() return part('ActivityRoot/SealedChest') end,
            GetGatherGuardian=function() return {UITransformComponent={}} end,
            GetGatherScout=function() return {UITransformComponent={}} end,
            GetGatherMage=function() return {UITransformComponent={}} end,
            ClearPresentationTimers=function() end,SetActiveActivity=function() end,
            SetActivityActorsEnabled=function() end,SetActivityTimerId=function() end}
        graph.InstalledContexts={test=ctx}
        scene.Enable=false
        graph:SupportStartGatheringPresentation('test',{miniGameKind='MINING'})
        assertScene(scene,'RUINS',-310)
        dungeon='DUN_TOP_UNDERWATER'
        graph:SupportStartGatheringPresentation('test',{miniGameKind='MINING'})
        assertScene(scene,'CANYON',-310)
        for _,grade in ipairs({'LOW','MID','UP','TOP'}) do
            for theme,variant in pairs({FOREST='FOREST',LAVA='LAVA',VOLCANO='LAVA',
                CANYON='CANYON',UNDERWATER='CANYON',SNOW='SNOW_FOREST',GLACIER='SNOW_FOREST',RUINS='RUINS'}) do
                dungeon='DUN_'..grade..'_'..theme
                scene.Enable=false
                graph:SupportStartGatheringPresentation('test',{miniGameKind='MINING'})
                assertScene(scene,variant,-310)
            end
        end
        dungeon=''
        graph:SupportStartGatheringPresentation('test',{miniGameKind='MINING'})
        assertScene(scene,'FOREST',-310)
        ''')

    def test_squad_entry_selects_active_run_and_restores_host(self):
        self.h.load_class('ManualExplorationEncounterScenePresenterLogic', {'StartSquadApproachScene'})
        self.lua.execute('''
        local p=_ManualExplorationEncounterScenePresenterLogic
        local c={ActivityRoot=activityRoot,EventRoot=part('EventRoot'),EncounterRoot={},
            MiniGamePopup={},TrapNotice={},Ore1={},Ore2={},Ore3={},SealedChest={},
            ActivityTitle={},ActivityLog={},GetMapWindow=function() return {} end,
            GetRun=function() return {dungeonId='DUN_UP_GLACIER'} end,
            GetSelectedDungeonId=function() return 'DUN_LOW_FOREST' end,
            SetEncounterSceneKey=function() end,SetEncounterSceneReady=function() end,
            SetEncounterSceneElapsed=function() end,SetEncounterChoiceButtonsVisible=function() end}
        p.InstalledContexts={test=c}
        p.SupportComputeSquadApproachLayout=function() return {actorYBase=-120} end
        p.SupportStartSquadApproachAnimation=function() end
        scene.Enable=false
        p:StartSquadApproachScene('test',{},'encounter')
        assertScene(scene,'SNOW_FOREST',-120)
        ''')

    def test_event_after_altar_reselects_theme(self):
        self.h.load_class('ManualExplorationEventPresentationSupportLogic', {'ApplyEventLayout'})
        self.lua.execute('''
        local p=_ManualExplorationEventPresentationSupportLogic
        p.EventStageBackplate=part('EventRoot/Window/Forest').Parent:GetChildByName('StageBackplate')
        assert(p.EventStageBackplate,'event stage binding')
        p.EventStageFrame=nil;p.EventInfoHeader=nil;p.EventCheckTag=nil;p.EventChance1=nil;p.EventChance2=nil
        local c={GetRun=function() return {dungeonId='DUN_TOP_VOLCANO'} end,
            GetSelectedDungeonId=function() return 'DUN_LOW_FOREST' end,
            EventContinueButton={Entity={UITransformComponent={}}},
            EventLog={Entity={UITransformComponent={}}}}
        p:ApplyEventLayout(c,true,false,nil)
        assert(not eventScene.Enable,'altar must hide ordinary art')
        p:ApplyEventLayout(c,false,false,{})
        assertScene(eventScene,'LAVA')
        ''')

    def test_practice_uses_preview_theme_and_restores_previous_scene(self):
        self.h.load_class('MiniGameTestUILogic', {'StartPractice','StopPractice'})
        self.lua.execute('''
        local p=_MiniGameTestUILogic
        p.Copy=function(_,key) return key end
        p.Preview={kind='MINING',theme='RUINS',scoreCeiling=100,basisPointsPerPercent=100}
        p.Theme='FOREST'
        _UIScreenStateLogic={CurrentScreen='MINIGAME_TEST_RUN'}
        _ManualExplorationUILogic={ScreenRoot=entities['/ui/ManualExplorationUI/ScreenRoot'],ActivityRoot=activityRoot,
            ResetSession=function() end}
        _ManualExplorationMiniGameControllerLogic={ClearPracticeCompletionHandler=function() end,
            SetPracticeCompletionHandler=function() end,OpenMiniGame=function() end}
        _ManualExplorationMapPresenterLogic:ApplyActivityLandscape(scene,'LAVA',false)
        _ManualExplorationMapPresenterLogic:AlignActivityGround(activityRoot,-120)
        p:StartPractice()
        assertScene(scene,'RUINS',-310)
        p:StopPractice()
        assertScene(scene,'LAVA',-120)
        ''')

    def test_mining_popup_exposes_background_and_restores_other_games(self):
        self.h.load_class('ManualExplorationActivityPresenterLogic', {'ApplyMiniGameView'})
        self.lua.execute('''
        local popup=part('ActivityRoot/MiniGamePopup')
        local p=_ManualExplorationActivityPresenterLogic
        local panels={}
        for _,name in ipairs({'MiningPanel','LockPanel','SpikePanel','ArrowPanel'}) do
            table.insert(panels,popup:GetChildByName(name))
        end
        local button={Entity=popup:GetChildByName('ActionButton')}
        _ManualExplorationMapPresenterLogic:PrepareActivityLandscape(activityRoot,'DUN_MID_RUINS',-310)
        local gauge=panels[1]:GetChildByName('Gauge')
        local gaugeY=gauge.UITransformComponent.anchoredPosition.y
        local hiddenChrome={'GameWell','WellEdge','OuterFrame','InnerFrame','Rivet1','Rivet2','Rivet3','Rivet4'}
        for _,kind in ipairs({'MINING','LOCKPICK','MINING','SPIKE_PATH','MINING','ARROW_DODGE','MINING'}) do
            local mining=kind=='MINING'
            local dto={mining=mining,lockpick=kind=='LOCKPICK',spike=kind=='SPIKE_PATH',arrow=kind=='ARROW_DODGE'}
            p:ApplyMiniGameView(dto,popup,panels[1],panels[2],panels[3],panels[4],button,{}, {}, {})
            assert(popup.Enable and popup.SpriteGUIRendererComponent.RaycastTarget,'input surface must remain active')
            assert(popup.SpriteGUIRendererComponent.Color.a==(mining and 0 or 1),'opaque popup hides landscape')
            for _,name in ipairs(hiddenChrome) do
                assert(popup:GetChildByName(name).Enable==not mining,'incorrect chrome state '..name)
            end
            assertScene(scene,'RUINS',-310)
            assert(gauge.UITransformComponent.anchoredPosition.y==gaugeY,'timing rail geometry changed')
            assert(button.Entity.Enable==(mining or kind=='LOCKPICK'),'timing button disabled')
        end
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
