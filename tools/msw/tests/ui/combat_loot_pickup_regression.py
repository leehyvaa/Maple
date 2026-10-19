"""Execute authored victory pickup timing/geometry with explicit native UI doubles; no reward writes."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class CombatLootPickupRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class("UIFloatingIconFxLogic")
        self.h.load_class("PlacementCombatPresenterLogic", {
            "BeginOutro", "OnUpdate", "UpdateVictoryPickup", "FinishOutro", "UpdateHealthTrail",
            "Install", "GetContext", "GetFacadeContext", "ResetReplayState", "Find",
        })
        self.h.lua.execute('''
            function isvalid(e) return type(e)=='table' and not e.destroyed end
            Vector2=setmetatable({zero={x=0,y=0}}, {__call=function(_,x,y) return {x=x,y=y} end})
            Vector3=setmetatable({zero={x=0,y=0,z=0}}, {__call=function(_,x,y,z) return {x=x,y=y,z=z} end})
            Color=setmetatable({white={r=1,g=1,b=1,a=1}}, {__call=function(_,r,g,b,a) return {r=r,g=g,b=b,a=a} end})
            Environment={IsPublishedPlay=function() return false end}
            _ClientDisplaySettingsLogic={IsReducedMotion=function() return reduced==true end}
            _EntityService={Destroy=function(_,e) e.destroyed=true end}
            _UILogic={SetSiblingIndex=function() end}
            _CombatReplayDirectorLogic={Speed=1,IsPaused=false}
            _PlacementCombatEffectsPresenterLogic=setmetatable({}, {__index=function() return function() end end})
            _CombatInspectionPresenterLogic={Update=function() end,Stop=function() end}
            _ManualCombatOutcomePresenterLogic={ResolveReplayOutcome=function() end}
            _PresentationCopyCatalogLogic={Text=function(_,key) return key end}
            _BossVictoryOverlayLogic={HasStaged=function() return false end}
            _AudioCueLogic={Play=function() end}
            bannerCalls=0; completed=0; kind='MONSTER'; delay=2
            _BattleTransitionOverlayLogic={ShowResult=function() bannerCalls=bannerCalls+1 end,HideResult=function() end}
            _UIPresentationRuleCatalogLogic={GetNumber=function(_,key)
                if key=='BATTLE_RESULT_DELAY_SECONDS' then return delay end
                if key=='BATTLE_RESULT_HOLD_SECONDS' then return 1.8 end
                return 1.4
            end}
            function entity(id,x,y)
                local e={Id=id,Name=id,Enable=true,EnabledInHierarchy=true,children={},
                    UITransformComponent={anchoredPosition=Vector2(x or 0,y or 0),scale=1},
                    SpriteGUIRendererComponent={},TextGUIRendererComponent={}}
                function e.UITransformComponent:ToWorldPoint(v)
                    return Vector3((v.x+self.anchoredPosition.x)*self.scale,
                        (v.y+self.anchoredPosition.y)*self.scale,0)
                end
                function e.UITransformComponent:ToLocalPoint(v)
                    return Vector3(v.x/self.scale-self.anchoredPosition.x,
                        v.y/self.scale-self.anchoredPosition.y,0)
                end
                function e:GetChildByName(name)
                    if not self.children[name] then self.children[name]=entity(name) end
                    return self.children[name]
                end
                return e
            end
            f=_UIFloatingIconFxLogic; f.ActiveByOwner={}; f.Sequence=0
            p=_PlacementCombatPresenterLogic; p._T={}; p.Active=true; p.OutroStarted=false
            p.OutroFinished=false; p.OutroArmed=false; p.DropRoot=entity('loot')
            p.OutcomePanel=entity('outcome'); p.Units={}; p.Nudges={}; p.Moves={}; p.Timers={}
            p.CompletionCallback=function() completed=completed+1 end
            function p:Find() return nil end
            p:Install('default',{GetCombatPresentationKind=function() return kind end})
            function ally(id,x,y,hp)
                local r={team='PARTY',hp=hp or 10,dead=false,entity=entity(id,x,y)}
                p.Units[id]=r; return r
            end
            function drop(id,x,y,owner)
                owner=owner or p.DropRoot
                local d={sequenceId=id,drop=true,landed=true,owner=owner,
                    clone=entity('drop'..id,x,y),visual=entity('visual'..id),
                    duration=.85,elapsed=.85,origin=Vector2(x,y),landing=Vector2(x,y),rise=105,turns=3}
                f.ActiveByOwner[owner.Id]=f.ActiveByOwner[owner.Id] or {}
                table.insert(f.ActiveByOwner[owner.Id],d); return d
            end
            function start()
                ally('alive',-200,0); d=drop(1,200,16); p:BeginOutro({winner='PARTY'})
            end
            function close(a,b) assert(math.abs(a-b)<0.00001,tostring(a)..' ~= '..tostring(b)) end
        ''')

    def run_lua(self, source):
        self.h.lua.execute(source)

    def test_normal_and_rival_start_halfway_and_arrive_before_banner(self):
        for kind in ("MONSTER", "RIVAL"):
            with self.subTest(kind=kind):
                self.setUp()
                self.run_lua("kind='" + kind + "'" + '''
                    start(); p:OnUpdate(.99)
                    assert(d.pickup==nil and bannerCalls==0)
                    p:OnUpdate(.011); assert(d.pickup and not d.clone.destroyed and bannerCalls==0)
                    p:OnUpdate(.325)
                    local pos=d.clone.UITransformComponent.anchoredPosition
                    assert(pos.x<200 and pos.x>-200)
                    local progress=(200-pos.x)/400
                    assert(pos.y>16+(32-16)*progress, 'pickup must rise above the straight line')
                    p:OnUpdate(.325)
                    assert(d.clone.destroyed and f.ActiveByOwner.loot==nil and bannerCalls==0)
                    close(d.clone.UITransformComponent.anchoredPosition.x,-200)
                    close(d.clone.UITransformComponent.anchoredPosition.y,32)
                    p:OnUpdate(.35); assert(bannerCalls==1)
                    p:OnUpdate(1.8); assert(completed==1 and bannerCalls==1)
                ''')

    def test_only_living_local_members_are_targets(self):
        self.run_lua('''
            ally('alive',-300,0)
            ally('dead',195,0).dead=true
            ally('zero',196,0,0)
            ally('rock',197,0).isSkillObstacle=true
            ally('remote',198,0).sharedBossActorSlot=1
            ally('hidden',199,0).entity.EnabledInHierarchy=false
            ally('gone',200,0).entity.destroyed=true
            ally('enemy',201,0).team='MONSTER'
            d=drop(1,200,16); p:BeginOutro({winner='PARTY'}); p:OnUpdate(1.01)
            close(d.pickup.target.x,-300); close(d.pickup.target.y,32)
        ''')

    def test_nearest_survivor_and_transformed_destination(self):
        self.run_lua('''
            p.DropRoot.UITransformComponent.anchoredPosition=Vector2(10,20)
            p.DropRoot.UITransformComponent.scale=2
            ally('left',-200,0).entity.UITransformComponent.scale=2
            ally('right',200,0).entity.UITransformComponent.scale=2
            local a=drop(1,-100,0); local b=drop(2,100,0)
            p:BeginOutro({winner='PARTY'}); p:OnUpdate(1.01)
            close(a.pickup.target.x,-210); close(b.pickup.target.x,190)
            close(a.pickup.target.y,12); close(b.pickup.target.y,12)
        ''')

    def test_boss_defeat_cancel_and_skip_do_not_pick_up(self):
        for winner, boss, kind, reason, skip in [
            ("PARTY", True, "BOSS", "", False),
            ("PARTY", True, "MONSTER", "", False),
            ("PARTY", False, "BOSS", "", False),
            ("MONSTER", False, "MONSTER", "", False),
            ("RIVAL", False, "RIVAL", "", False),
            ("CANCELLED", False, "MONSTER", "INVASION", False),
            ("PARTY", False, "MONSTER", "", True),
        ]:
            with self.subTest(winner=winner, boss=boss, kind=kind, reason=reason, skip=skip):
                self.setUp()
                self.run_lua(f'''
                    kind='{kind}'; ally('alive',-200,0)
                    if {str(boss).lower()} then p.Units.boss={{boss=true,dead=true}} end
                    d=drop(1,200,16)
                    p:BeginOutro({{winner='{winner}',reason='{reason}',suppressAudio={str(skip).lower()}}})
                    p:OnUpdate(10); assert(d.pickup==nil and not d.clone.destroyed)
                ''')

    def test_shared_boss_metadata_alone_excludes_pickup(self):
        self.run_lua('''
            p._T.sharedBossBoard=true; start(); p:OnUpdate(2)
            assert(d.pickup==nil and not d.clone.destroyed)
        ''')

    def test_pause_and_speed_share_outro_clock(self):
        self.run_lua('''
            start(); _CombatReplayDirectorLogic.IsPaused=true
            p:OnUpdate(4); assert(d.pickup==nil)
            _CombatReplayDirectorLogic.IsPaused=false; _CombatReplayDirectorLogic.Speed=4
            p:OnUpdate(.67); assert(d.pickup and not d.clone.destroyed)
            local pos=d.clone.UITransformComponent.anchoredPosition
            _CombatReplayDirectorLogic.IsPaused=true
            p:OnUpdate(4); f:OnUpdate(4)
            close(pos.x,d.clone.UITransformComponent.anchoredPosition.x)
            assert(not d.clone.destroyed and bannerCalls==0)
            _CombatReplayDirectorLogic.IsPaused=false; p:OnUpdate(.44)
            assert(d.clone.destroyed and bannerCalls==0)
        ''')

    def test_long_frame_finishes_pickup_before_show_result(self):
        self.run_lua('''
            start()
            _BattleTransitionOverlayLogic.ShowResult=function()
                assert(d.clone.destroyed and f.ActiveByOwner.loot==nil)
                bannerCalls=bannerCalls+1
            end
            p:OnUpdate(5); assert(completed==1 and bannerCalls==1)
        ''')

    def test_reduced_motion_and_zero_delay_release_without_flight(self):
        for setup in ("reduced=true", "delay=0"):
            with self.subTest(setup=setup):
                self.setUp()
                self.run_lua(setup + '''
                    start(); p:OnUpdate(1.01)
                    assert(d.clone.destroyed and f.ActiveByOwner.loot==nil)
                ''')

    def test_no_survivor_or_drop_is_safe(self):
        self.run_lua('''
            d=drop(1,200,16); p:BeginOutro({winner='PARTY'}); p:OnUpdate(1.01)
            assert(d.pickup==nil and not d.clone.destroyed)
            p:OnUpdate(5); assert(completed==1)
        ''')
        self.setUp()
        self.run_lua("ally('alive',0,0); p:BeginOutro({winner='PARTY'}); p:OnUpdate(5); assert(completed==1)")

    def test_pickup_reuses_glow_and_composed_icon_and_skips_other_owners(self):
        self.run_lua('''
            start(); d.glow=entity('glow'); local visual=d.visual
            local other=drop(2,100,16,entity('bossOwner'))
            local ordinary={clone=entity('floating'),timerId=0}
            table.insert(f.ActiveByOwner.loot,ordinary)
            p:OnUpdate(1.1); assert(d.glow and d.visual==visual and d.pickup)
            assert(other.pickup==nil and ordinary.pickup==nil)
            p:OnUpdate(.6); assert(d.clone.destroyed and not other.clone.destroyed and not ordinary.clone.destroyed)
        ''')

    def test_skill_stone_is_composed_once_and_its_inset_moves_and_is_destroyed_with_pickup(self):
        self.h.load_class('SkillStoneIconPresentationLogic', {'Apply', 'Clear'})
        self.run_lua('''
            function DataRef(id) return {DataId=id} end
            ImageType={Simple=0};PreserveSpriteType={None=0}
            _GrowthItemCatalogLogic={GetSkillStoneVisual=function(_,id)
                return {stoneRuid='stone',iconRuid=id,grade='COMMON',skillId=id}
            end}
            _PresentationAssetCatalogLogic={GetRuid=function() return 'glow' end}
            function copyUi(source,name,parent,includeChild)
                local e=entity(name);e.Parent=parent
                e.UITransformComponent.RectSize=Vector2(54,54)
                e.UITransformComponent.UIScale=Vector3(1,1,1)
                function e:GetChildByName(key) return self.children[key] end
                e.SpriteGUIRendererComponent.SetNativeSize=function()
                    e.UITransformComponent.RectSize=Vector2(54,54)
                end
                if parent then parent.children[name]=e end
                if includeChild~=false then
                    for childName,child in pairs(source.children) do
                        copyUi(child,childName,e,true)
                    end
                end
                return e
            end
            _SpawnService={SpawnByEntity=function(_,source,name,pos,parent,includeChild)
                return copyUi(source,name,parent,includeChild)
            end}
            local function destroy(e)
                for _,child in pairs(e.children) do destroy(child) end
                e.destroyed=true
            end
            _EntityService.Destroy=function(_,e) destroy(e) end
            local function world(e)
                local v=e.UITransformComponent.anchoredPosition
                if not e.Parent then return v end
                local parent=world(e.Parent)
                local scale=e.Parent.UITransformComponent.UIScale or Vector3(1,1,1)
                return Vector2(parent.x+v.x*scale.x,parent.y+v.y*scale.y)
            end
            local template=entity('template')
            template.children.SkillStoneSkillIcon=entity('inset')
            template.children.SkillStoneSkillIcon.children.Image=entity('image')
            template.children.SkillStoneSkillIcon.children.Backing=entity('backing')
            local seq=f:PlayDrop(p.DropRoot,p.DropRoot,template,'stone',Vector2(150,100),Vector2(180,-40),3)
            f:ApplyDropItemIcon(p.DropRoot,seq,'skill_stone.test')
            f:HighlightDrop(p.DropRoot,seq)
            local item=f.ActiveByOwner.loot[1]
            local inset=item.visual:GetChildByName('SkillStoneSkillIcon')
            local image=inset:GetChildByName('Image')
            local backing=inset:GetChildByName('Backing')
            assert(item.clone:GetChildByName('SkillStoneSkillIcon')==nil,'carrier copied a second skill icon')
            assert(item.glow:GetChildByName('SkillStoneSkillIcon')==nil,'glow copied a third skill icon')
            assert(inset.Parent==item.visual and image.Parent==inset and inset.Enable)
            assert(image.SpriteGUIRendererComponent.ImageRUID.DataId=='skill_stone.test')
            f:OnUpdate(1)
            local before=world(image)
            local carrierBefore=world(item.clone)
            f:BeginDropPickup(p.DropRoot,{Vector2(-220,40)},.8)
            f:UpdateDropPickup(p.DropRoot,.4)
            local after=world(image)
            local carrierAfter=world(item.clone)
            assert(after.x<before.x,'skill icon remained on the floor')
            close(after.x-before.x,carrierAfter.x-carrierBefore.x)
            close(after.y-before.y,carrierAfter.y-carrierBefore.y)
            assert(not image.destroyed and not backing.destroyed)
            f:UpdateDropPickup(p.DropRoot,.8)
            assert(item.clone.destroyed and item.visual.destroyed and item.glow.destroyed)
            assert(inset.destroyed and image.destroyed and backing.destroyed)
            assert(f.ActiveByOwner.loot==nil)
        ''')

    def test_airborne_drop_is_taken_from_current_position_once(self):
        self.run_lua('''
            start(); d.landed=false; d.elapsed=.2
            f:OnUpdate(.1); local pos=d.clone.UITransformComponent.anchoredPosition
            p:OnUpdate(1.01)
            close(d.pickup.origin.x,pos.x); close(d.pickup.origin.y,pos.y)
            local pickup=d.pickup
            f:OnUpdate(.5); assert(d.pickup==pickup)
            assert(f:BeginDropPickup(p.DropRoot,{Vector2(999,999)},.5)==0)
            assert(d.pickup==pickup)
        ''')

    def test_skip_hidden_owner_reset_and_endplay_release_pickup(self):
        for cleanup in ("p:FinishOutro()", "p.DropRoot.EnabledInHierarchy=false; f:UpdateDropPickup(p.DropRoot,.2)",
                        "p:ResetReplayState(false)", "f:OnEndPlay()"):
            with self.subTest(cleanup=cleanup):
                self.setUp()
                self.run_lua('''
                    _GameAudioPresentationLogic={EndCombat=function() end}
                    _DungeonThemePresentationLogic={Reset=function() end}
                    _PlacementCombatDragLogic={Reset=function() end}
                    _UIPresentationWidgetMotionLogic={Cancel=function() end}
                    _PartyStatusHudSinkLogic={EndLiveAnalysis=function() end}
                    _DamageNumberPresenterLogic={CancelParent=function() end}
                    _CombatVisualPresetLogic={Unregister=function() end}
                    function p:EndIntro() end
                    function p:RefreshPlacementHighlights() end
                    start(); p:OnUpdate(1.1)
                ''' + cleanup + '''
                    assert(d.clone.destroyed and f.ActiveByOwner.loot==nil)
                    f:OnUpdate(10)
                    local nextDrop=drop(2,300,16)
                    f:OnUpdate(.1); assert(nextDrop.pickup==nil and not nextDrop.clone.destroyed)
                ''')


if __name__ == "__main__":
    unittest.main(verbosity=2)
