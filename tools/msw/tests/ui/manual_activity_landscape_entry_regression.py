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
        _UILogic={SetSiblingIndex=function(_,transform,index) transform.siblingIndex=index end}
        function Vector3(x,y,z) return {x=x,y=y,z=z} end
        -- Physical screen in activity-root space; CoverScreen is the shared viewport port.
        screen={w=1920,h=1080,cx=0,cy=0}
        _UIViewportLayoutLogic={ViewportKey='1920x1080',CoverScreen=function(_,target,bleed)
            local t=target.UITransformComponent
            t.RectSize=Vector2(screen.w+bleed,screen.h+bleed)
            t.anchoredPosition=Vector2(screen.cx,screen.cy)
        end}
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
            if host==scene then assert(host.UITransformComponent.siblingIndex==1,'background is above the actors') end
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
            'ApplyActivityLandscape', 'FitActivityLandscape', 'RefitActivityLandscape', 'PrepareActivityLandscape'})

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
            GetGatherGuardian=function() return {UITransformComponent={},AvatarGUIRendererComponent={}} end,
            GetGatherScout=function() return {UITransformComponent={},AvatarGUIRendererComponent={}} end,
            GetGatherMage=function() return {UITransformComponent={},AvatarGUIRendererComponent={}} end,
            SetEncounterSceneKey=function() end,SetEncounterSceneReady=function() end,
            SetEncounterSceneElapsed=function() end,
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

    def test_gathering_clears_prior_rivals_and_rejects_late_preload(self):
        self.h.load_class('ManualExplorationActivityPresenterLogic', {'ApplyGatheringSceneStart'})
        self.h.load_class('ManualExplorationMapGraphPresenterLogic', {'SupportStartGatheringPresentation'})
        self.h.load_class('ManualExplorationEncounterScenePresenterLogic', {'SupportPreloadRivalAppearances'})
        self.lua.execute('''
        local graph=_ManualExplorationMapGraphPresenterLogic
        graph.SupportApplyPartyActivityAppearances=function() end
        local p=_ManualExplorationActivityPresenterLogic
        p.PlayAvatarBodyState=function() end
        p.BuildGatheringPositions=function() return {{x=-400},{x=-200},{x=0}} end
        _PresentationCopyCatalogLogic={Text=function(_,key) return key end}
        MapleAvatarBodyActionState={Walk='walk'}
        local key='old-encounter';local ready=true;local elapsed=1
        local rivals={part('ActivityRoot/Rival1'),part('ActivityRoot/Rival2'),part('ActivityRoot/Rival3')}
        local allies={part('ActivityRoot/Guardian'),part('ActivityRoot/Scout'),part('ActivityRoot/Mage')}
        local slash=part('ActivityRoot/Slash');local encounter=part('EncounterRoot')
        local timerCleared=false;local lateLoad=nil;local applied=0
        _AvatarAppearanceUILogic={GetSessionGeneration=function() return 1 end,
            PreloadAppearances=function(_,looks,done) lateLoad=done end,
            Apply=function() applied=applied+1 end}
        local ctx={GetRun=function() return {dungeonId='DUN_LOW_FOREST'} end,
            GetSelectedDungeonId=function() return '' end,GetMapWindow=function() return part('Window') end,
            GetActivityRoot=function() return activityRoot end,GetEventRoot=function() return part('EventRoot') end,
            GetMiniGamePopup=function() return part('ActivityRoot/MiniGamePopup') end,
            GetTrapNotice=function() return part('ActivityRoot/TrapNotice') end,
            GetActivityTitle=function() return {} end,GetActivityLog=function() return {} end,
            GetOre1=function() return part('ActivityRoot/Ore1') end,GetOre2=function() return part('ActivityRoot/Ore2') end,
            GetOre3=function() return part('ActivityRoot/Ore3') end,
            GetSealedChest=function() return part('ActivityRoot/SealedChest') end,
            GetGatherGuardian=function() return allies[1] end,GetGatherScout=function() return allies[2] end,
            GetGatherMage=function() return allies[3] end,SetActivityActorsEnabled=function()
                for _,a in ipairs(allies) do a.Enable=true end end,
            SetActiveActivity=function() end,SetActivityTimerId=function() end,
            ClearPresentationTimers=function() timerCleared=true end,
            SetEncounterSceneKey=function(v) assert(timerCleared);key=v end,
            SetEncounterSceneReady=function(v) ready=v end,SetEncounterSceneElapsed=function(v) elapsed=v end,
            GetEncounterSceneKey=function() return key end,GetSessionActive=function() return true end,
            ScreenRoot={Enable=true},EncounterRoot=encounter,EncounterSlash=slash,
            EncounterRival1=rivals[1],EncounterRival2=rivals[2],EncounterRival3=rivals[3]}
        graph.InstalledContexts={test=ctx}
        _ManualExplorationEncounterScenePresenterLogic.InstalledContexts={test=ctx}
        for _,site in ipairs({'SEALED_CHEST','TREASURE_CHEST','ORE'}) do
            key='old-encounter';ready=true;elapsed=1;timerCleared=false
            for _,r in ipairs(rivals) do r.Enable=true end
            slash.Enable=true;encounter.Enable=true
            _ManualExplorationEncounterScenePresenterLogic:SupportPreloadRivalAppearances('test',rivals,{{},{},{}},key)
            graph:SupportStartGatheringPresentation('test',{siteKind=site,miniGameKind='LOCKPICK'})
            assert(key=='' and ready==false and elapsed==0,'old encounter still owns activity stage')
            assert(not slash.Enable and not encounter.Enable,'encounter chrome remains visible')
            for _,r in ipairs(rivals) do assert(not r.Enable,'stale rival visible') end
            for _,a in ipairs(allies) do assert(a.Enable,'own actor was hidden') end
            assert(part('ActivityRoot/SealedChest').Enable==(site~='ORE'))
            lateLoad()
            assert(applied==0,'late rival appearance revived previous encounter')
            for _,r in ipairs(rivals) do assert(not r.Enable,'late rival re-enabled') end
        end
        local artwork=part('ActivityRoot/SealedChest/Artwork')
        assert(artwork.SpriteGUIRendererComponent.ImageRUID.DataId=='b6913d1e5a794c1baaa72bc6d58dd749')
        assert(artwork.SpriteGUIRendererComponent.Type==0 and not artwork.SpriteGUIRendererComponent.RaycastTarget)
        assert(not part('ActivityRoot/SealedChest/Body') and not part('ActivityRoot/SealedChest/Lid'))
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

    def test_late_costume_load_resumes_current_gathering_motion_only(self):
        self.h.load_class('ManualExplorationMapGraphPresenterLogic', {'SupportApplyPartyActivityAppearances'})
        self.lua.execute('''
        local p=_ManualExplorationMapGraphPresenterLogic
        local activity={nodeId='N1'};local active=activity;local kind='';local signature=''
        local actors={{},{},{}};local motions={}
        _ManualExplorationActivityPresenterLogic={
            CollectOrderedMemberAppearances=function() return {{},{},{}} end,
            BuildAppearanceListSignature=function() return 'new-look' end,
            ApplyAppearancesToActors=function(_,a,looks,stale,reason,done) applied=done end}
        _ManualExplorationPresentationCatalogLogic.GetNumber=function() return 1 end
        MapleAvatarBodyActionState={Walk='walk'};SpriteAnimClipPlayType={Loop='loop'}
        local ctx={GetGatherGuardian=function() return actors[1] end,
            GetGatherScout=function() return actors[2] end,GetGatherMage=function() return actors[3] end,
            GetPlayerParty=function() return {} end,GetPartyActorAppearanceSig=function() return signature end,
            SetPartyActorAppearanceSig=function(v) signature=v end,GetActiveActivity=function() return active end,
            GetActivityRoot=function() return {Enable=true} end,GetMiniGameKind=function() return kind end,
            PlayAvatarBodyState=function(a) table.insert(motions,'walk') end,
            PlayAvatarCustomAction=function(a,core,parts,loop) assert(core==parts and loop=='loop');table.insert(motions,core) end}
        p.InstalledContexts={test=ctx}
        p:SupportApplyPartyActivityAppearances('test','GATHER_START')
        kind='MINING';applied()
        assert(#motions==3 and motions[1]=='swingO1' and motions[3]=='swingT1')
        signature='';motions={};kind=''
        p:SupportApplyPartyActivityAppearances('test','GATHER_START');applied()
        assert(#motions==3 and motions[1]=='walk')
        signature='';motions={}
        p:SupportApplyPartyActivityAppearances('test','GATHER_START')
        active={nodeId='N2'};applied()
        assert(#motions==0,'stale activity re-started a mining pose')
        ''')

    def test_walk_faces_destination_then_mining_faces_ore(self):
        self.h.load_class('ManualExplorationActivityPresenterLogic', {'ApplyGatheringFrame'})
        self.lua.execute('''
        local p=_ManualExplorationActivityPresenterLogic
        p.BuildGatheringPositions=function(_,a,progress)
            return {{x=-700+340*progress},{x=-520+570*progress},{x=-340+820*progress}} end
        local actors={part('ActivityRoot/Guardian'),part('ActivityRoot/Scout'),part('ActivityRoot/Mage')}
        local view={guardian=actors[1],scout=actors[2],mage=actors[3],ore1=part('ActivityRoot/Ore1')}
        p:ApplyGatheringFrame({}, {progress=0}, view)
        p:ApplyGatheringFrame({}, {progress=.5}, view)
        for _,actor in ipairs(actors) do
            assert(actor.AvatarGUIRendererComponent.FlipX==true,'walking away from destination')
        end
        p:ApplyGatheringFrame({}, {progress=1}, view)
        for index,actor in ipairs(actors) do
            local ore=part('ActivityRoot/Ore'..index)
            assert(actor.AvatarGUIRendererComponent.FlipX==false,'mining away from ore')
            assert(actor.UITransformComponent.anchoredPosition.x>ore.UITransformComponent.anchoredPosition.x)
            assert(actor.UITransformComponent.anchoredPosition.y==ore.UITransformComponent.anchoredPosition.y)
        end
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
        -- 967b7f80f: mining practice labels the A/B layout toggle from the mining presenter.
        _ManualExplorationMiningPresenterLogic={MiningUIVariant='A'}
        _ManualExplorationMapPresenterLogic:ApplyActivityLandscape(scene,'LAVA',false)
        _ManualExplorationMapPresenterLogic:FitActivityLandscape(activityRoot,-120)
        p:StartPractice()
        assertScene(scene,'RUINS',-310)
        p:StopPractice()
        assertScene(scene,'LAVA',-120)
        ''')

    def test_scene_covers_wider_narrower_and_notched_screens_without_squeezing(self):
        # 2026-10-15: a 1920-wide mask left bare side bands on screens wider than 16:9 (windowed PC, ultrawide).
        self.lua.execute('''
        local p=_ManualExplorationMapPresenterLogic
        local function check(w,h,cx,cy,expected,baseline)
            screen={w=w,h=h,cx=cx,cy=cy}
            p:PrepareActivityLandscape(activityRoot,'DUN_MID_RUINS',baseline)
            local mask=scene.UITransformComponent
            assert(mask.RectSize.x==w and mask.RectSize.y==h,'mask must cover the screen '..w..'x'..h)
            assert(part('ActivityRoot/Shade').UITransformComponent.RectSize.x==w,'shade must cover the screen')
            for _,variant in ipairs(scene.Children:ToTable()) do
                local t=variant.UITransformComponent
                assert(math.abs(t.UIScale.x-expected)<1e-6 and t.UIScale.x==t.UIScale.y,
                    variant.Name..' scale '..tostring(t.UIScale.x)..' expected uniform '..expected)
                assert(t.RectSize.x*t.UIScale.x>=w-1e-6 and t.RectSize.y*t.UIScale.y>=h-1e-6,'art leaves a bare band')
                local ground=variant:GetChildByName('Ground').UITransformComponent
                local feet=cy+t.anchoredPosition.y+ground.anchoredPosition.y*t.UIScale.y
                assert(math.abs(feet-baseline)<1e-6,'platform '..feet..' misses actor feet '..baseline)
            end
        end
        check(1920,1080,0,0,1,-310)                 -- 16:9 keeps the authored stage
        check(2087,1080,0,0,2087/1920,-310)         -- windowed PC wider than 16:9
        check(2560,1080,0,0,2560/1920,-250)         -- 21:9 ultrawide
        check(1440,1080,0,0,1,-310)                 -- narrower: crop the sides, no shrink
        check(1920,1440,0,0,1440/1080,-310)         -- 4:3 tablet with a taller canvas
        check(2338,1080,-40,0,2338/1920,-310)       -- phone: mask reaches the notch band off-center
        ''')

    def test_resize_during_scene_refits_until_settled(self):
        self.lua.execute('''
        local p=_ManualExplorationMapPresenterLogic
        activityRoot.EnabledInHierarchy=true
        p:PrepareActivityLandscape(activityRoot,'DUN_LOW_FOREST',-310)
        p:RefitActivityLandscape()
        assert(scene.UITransformComponent.RectSize.x==1920,'no refit without a viewport change')
        screen={w=2560,h=1080,cx=0,cy=0}
        _UIViewportLayoutLogic.ViewportKey='2560x1080'
        p:RefitActivityLandscape()
        assert(scene.UITransformComponent.RectSize.x==2560,'resize refits the scene')
        assert(p._T.activityFit.settle==1,'one more settle pass after the engine propagates transforms')
        p:RefitActivityLandscape()
        assert(p._T.activityFit.settle==0)
        -- A hidden scene waits; the next entry fits it anyway.
        _UIViewportLayoutLogic.ViewportKey='1920x1080'; screen={w=1920,h=1080,cx=0,cy=0}
        activityRoot.EnabledInHierarchy=false
        p:RefitActivityLandscape()
        assert(scene.UITransformComponent.RectSize.x==2560 and p._T.activityFit.settle==2)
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
