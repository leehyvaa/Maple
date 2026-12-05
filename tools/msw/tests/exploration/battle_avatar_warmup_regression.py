"""Prepare real pooled avatar slots during the unchanged encounter intro.

Authored overlay, presenter and appearance code run with controlled native entity,
costume, resource and route ports. Checks setter/clone work per Update and lifetime;
does not measure MSW rendering time or prove native assembly while parents are hidden.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class BattleAvatarWarmupRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.h.load_class('AvatarAppearanceUILogic')
        self.h.load_class('BattleTransitionOverlayLogic')
        self.h.load_class('PlacementCombatPresenterLogic', {
            'OnBeginPlay', 'BuildPresenterContext', 'Install', 'GetContext', 'GetFacadeContext',
            'DescribeActor', 'ResolveActorEntity', 'PrepareIntroAppearances',
            'AdvanceIntroAppearances', 'CancelIntroAppearances', 'FindSharedBossActorSlot', 'Spawn',
        })
        self.lua.execute('''
            function isvalid(e) return type(e)=='table' and not e.destroyed end
            function Vector2(x,y) return {x=x,y=y} end
            function Color(r,g,b,a) return {r=r,g=g,b=b,a=a} end
            PreserveSpriteType={AspectOnly=1}; MapleAvatarBodyActionState={Stand=1}
            _ClientDisplaySettingsLogic={IsReducedMotion=function() return reduced==true end}
            _UIPresentationRuleCatalogLogic={GetNumber=function(_,key)
                local values={BATTLE_INTRO_SECONDS=1.6,BATTLE_INTRO_WAIT_LIMIT_SECONDS=6,
                    DUNGEON_BATTLE_ENTER_REVEAL_SECONDS=.45}
                return values[key] or 0
            end}
            _UITransitionStatusLogic={SetBusy=function() end}
            _PresentationCopyCatalogLogic={Text=function(_,key) return key end}
            _BGMStateLogic={Hush=function() end,Unhush=function() end}
            _AudioCueLogic={BattleIntroSoundEnabled=false}
            routes={}; loads={}; actorWrites={}; clones={}; appliedThisFrame={}
            _IllustratedLoadingLogic={IsCoveredRouteActive=function() return false end,
                BeginCoveredRoute=function(_,action,payload,out,reveal)
                    assert(out==0 and reveal==.45,'intro changed the existing reveal')
                    table.insert(routes,{action=action,payload=payload}); return true
                end}
            _UIScreenStateLogic={Navigate=function() error('warmup navigated early') end}
            _CombatReplayDirectorLogic={StartReplay=function() error('warmup started combat') end}
            _ResourceService={PreloadAsync=function(_,ruids,done)
                table.insert(loads,{ruids=ruids,done=done})
            end}
            PreloadResultStatus={Success=1,Failure=2}
            function completeLoad(index,failed)
                local status={}
                for i=1,#loads[index].ruids do status[i]=failed and 2 or 1 end
                loads[index].done(status)
            end
            panel={Enable=false,EnabledInHierarchy=false}
            entities={}; localActors={}
            function actor(name)
                local values={}
                local costume=setmetatable({}, {__index=values,__newindex=function(_,key,value)
                    actorWrites[name]=(actorWrites[name] or 0)+1
                    appliedThisFrame[name]=true
                    values[key]=value
                end})
                local e={Id=name,Name=name,Enable=false,EnabledInHierarchy=false,Children={},
                    CostumeManagerComponent=costume,AvatarGUIRendererComponent={},UITransformComponent={}}
                function e:GetChildByName() return nil end
                function e:Clone(newName)
                    table.insert(clones,newName)
                    local copy=actor(newName)
                    entities['/GridSurface/'..newName]=copy
                    return copy
                end
                return e
            end
            for i,name in ipairs({'GuardianAvatar','ScoutAvatar','MageAvatar'}) do
                localActors[i]=actor(name); entities['/GridSurface/'..name]=localActors[i]
            end
            for _,name in ipairs({'PartyAvatarTemplate','RivalAvatarTemplate'}) do
                entities['/GridSurface/'..name]=actor(name)
            end
            _PlacementCombatDragLogic={Install=function() end}
            _PlacementCombatEffectsPresenterLogic={Install=function() end,ResetSkillEffect=function() end}
            _CombatInspectionPresenterLogic={Install=function() end,Spawn=function() end}
            _DungeonThemePresentationLogic={Install=function() end}
            _CombatVisualPresetLogic={Register=function() end}
            _AvatarMotionPresenterLogic={PlayBodyActionState=function() end}
            _PartyStatusHudSinkLogic={BindReplayUnit=function() end,RegisterLiveAnalysisMember=function() end,
                PresentRivalReplaySpawn=function() end}
            _AvatarAppearanceUILogic:OnBeginPlay()
            p=_PlacementCombatPresenterLogic; o=_BattleTransitionOverlayLogic
            p.Units={}; p.Active=false; p.Preparing=false; p.PartyCount=0; p.MonsterCount=0
            p:Install('default',{GetBattlePanel=function() return panel end,
                GetPlacementAvatar=function(index) return localActors[index] end,
                GetCombatPresentationKind=function() return 'RIVAL' end})
            p.Find=function(_,suffix) return entities[suffix] end
            p.Render=function() end
            p:OnBeginPlay()
            o.Root={Enable=false}; o.RootCanvas={}
            o.Show=function() o.Root.Enable=true end
            o.Hooks=nil; o.Mode=''; o.PreparationPending=false
            function cue(id,team,slot,localParty)
                return {type='SPAWN',unitId=id,team=team,slotId=slot or 0,isLocalParty=localParty,
                    cell=1,maxMp=100,appearance={bodyRuid='body-'..id,hairRuid='hair-'..id}}
            end
            function roster()
                local result={preparation=true,cues={}}
                for i=1,3 do table.insert(result.cues,cue('L'..i,'PARTY')) end
                for i=1,3 do table.insert(result.cues,cue('R'..i,'MONSTER')) end
                return result
            end
            function start(replay)
                payload=_HttpService:JSONEncode({replay=replay})
                assert(o:BeginIntro('TEST',{pending=function() return true end}))
                assert(o:AcceptRoute('START_MANUAL_REPLAY',payload))
                assert(#routes==0 and next(actorWrites)==nil)
            end
            function frame(delta)
                appliedThisFrame={}; local oldClones=#clones
                o:OnUpdate(delta or .1)
                local count=0; for _ in pairs(appliedThisFrame) do count=count+1 end
                assert(count<=2,'one update applied more than two avatars')
                assert(#clones-oldClones<=2,'one update cloned more than two avatars')
                assert(not panel.Enable,'warmup exposed the board before the route')
                return count
            end
        ''')

    def test_prepares_two_per_frame_then_actual_spawns_reuse_the_same_costumes(self):
        self.lua.execute('''
            replay=roster(); start(replay)
            assert(#loads==1 and #loads[1].ruids==12)
            completeLoad(1)
            for i=1,3 do assert(frame(.1)==2) end
            assert(#clones==3 and not p.Active and not p.Preparing and next(p.Units)==nil)
            assert(p.PartyCount==0 and p.MonsterCount==0 and #routes==0)
            frame(1.29); assert(#routes==0,'intro was shortened')
            frame(.02); assert(#routes==1 and routes[1].payload==payload)
            assert(p.IntroAppearancePreparation==nil)
            local before=_HttpService:JSONEncode(actorWrites)
            for _,entry in ipairs(replay.cues) do p:Spawn('default',entry) end
            assert(p.Units.L1.entity==localActors[1] and p.Units.R3.entity==entities['/GridSurface/RivalAvatar3'])
            assert(_HttpService:JSONEncode(actorWrites)==before,'normal spawn reapplied a warmed costume')
            assert(p.PartyCount==3 and p.MonsterCount==3)
        ''')

    def test_slow_resources_finish_under_existing_black_without_early_handoff(self):
        self.lua.execute('''
            start(roster()); frame(1.7)
            assert(o.Covered and #routes==0 and next(actorWrites)==nil)
            completeLoad(1)
            frame(.016); frame(.016); assert(#routes==0)
            frame(.016); assert(#routes==1 and o.Mode=='')
            frame(.5); assert(#routes==1)
        ''')

    def test_cached_resources_still_apply_avatars_on_separate_updates(self):
        self.lua.execute('''
            local replay=roster(); local appearances={}
            for _,entry in ipairs(replay.cues) do table.insert(appearances,entry.appearance) end
            _AvatarAppearanceUILogic:PreloadAppearancesDetailed(appearances,function() end)
            completeLoad(1); start(replay)
            assert(#loads==1 and p.IntroAppearancePreparation.loaded)
            for i=1,3 do assert(frame(.1)==2) end
            frame(1.31); assert(#routes==1)
        ''')

    def test_duplicate_route_does_not_restart_inflight_or_partially_applied_work(self):
        self.lua.execute('''
            start(roster()); local work=p.IntroAppearancePreparation
            assert(o:AcceptRoute('START_MANUAL_REPLAY',payload)); assert(#loads==1)
            completeLoad(1); frame(.1)
            assert(o:AcceptRoute('START_MANUAL_REPLAY',payload))
            assert(p.IntroAppearancePreparation==work and work.nextIndex==3 and #loads==1)
            frame(.1); frame(.1); frame(1.31); assert(#routes==1)
        ''')

    def test_replacement_discards_old_preload_and_uses_only_the_latest_roster(self):
        self.lua.execute('''
            start(roster())
            local latest={preparation=true,cues={cue('NEW','PARTY')}}
            local nextPayload=_HttpService:JSONEncode({replay=latest})
            o:AcceptRoute('START_MANUAL_REPLAY',nextPayload)
            completeLoad(1); frame(.1); assert(next(actorWrites)==nil)
            completeLoad(2); frame(.1)
            assert(localActors[1].CostumeManagerComponent.CustomBodyEquip=='body-NEW')
            assert(actorWrites.ScoutAvatar==nil)
            frame(1.41); assert(#routes==1 and routes[1].payload==nextPayload)
        ''')

    def test_exit_and_presenter_generation_revoke_late_loading(self):
        for operation in ("o:Hide('NAVIGATION')", "p:CancelIntroAppearances()", "p.Generation=p.Generation+1"):
            with self.subTest(operation=operation):
                self.setUp()
                self.lua.execute(f'''
                    start(roster()); {operation}
                    completeLoad(1); frame(.1)
                    assert(next(actorWrites)==nil and #clones==0)
                ''')

    def test_failed_or_hung_loading_keeps_original_battle_entry_and_drops_late_work(self):
        for failed in (True, False):
            with self.subTest(failed=failed):
                self.setUp()
                self.lua.execute('start(roster())')
                if failed:
                    self.lua.execute('completeLoad(1,true); frame(1.61)')
                else:
                    self.lua.execute('frame(7.61); completeLoad(1)')
                self.lua.execute('''
                    assert(#routes==1 and routes[1].payload==payload and o.Mode=='')
                    frame(.1); assert(next(actorWrites)==nil and #clones==0)
                    assert(p.IntroAppearancePreparation==nil)
                ''')

    def test_native_prepare_exception_does_not_strand_or_duplicate_the_battle(self):
        self.lua.execute('''
            start(roster()); completeLoad(1)
            _AvatarAppearanceUILogic.Apply=function() error('native appearance port failure') end
            frame(.1); assert(not o.PreparationPending)
            frame(1.51); assert(#routes==1 and o.Mode=='' and p.IntroAppearancePreparation==nil)
        ''')

    def test_active_or_visible_or_prepared_board_is_never_repainted(self):
        for block in ('p.Active=true', 'p.Preparing=true', 'panel.EnabledInHierarchy=true'):
            with self.subTest(block=block):
                self.setUp()
                self.lua.execute(f'''
                    {block}; start(roster())
                    assert(#loads==0 and not o.PreparationPending)
                    frame(1.61); assert(#routes==1 and next(actorWrites)==nil)
                ''')

    def test_board_ownership_change_during_loading_cancels_remaining_work(self):
        for block in ('p.Active=true', 'p.Preparing=true', 'panel.EnabledInHierarchy=true'):
            with self.subTest(block=block):
                self.setUp()
                self.lua.execute(f'''
                    start(roster()); {block}; completeLoad(1)
                    frame(.1); assert(next(actorWrites)==nil and p.IntroAppearancePreparation==nil)
                    frame(1.51); assert(#routes==1)
                ''')

    def test_reduced_motion_and_missing_preparation_ports_keep_existing_entry(self):
        self.lua.execute('''
            reduced=true
            assert(not o:BeginIntro('TEST',{}))
            assert(not o:AcceptRoute('START_MANUAL_REPLAY','{}') and #loads==0)
            reduced=false; o.PreparationPorts=nil
            start(roster()); assert(#loads==0)
            frame(1.61); assert(#routes==1)
        ''')

    def test_future_live_spawns_are_not_prepared_ahead_of_their_cues(self):
        self.lua.execute('''
            start({streamMode='LIVE',cues={cue('FIRST','PARTY'),{type='MOVE',unitId='FIRST'},cue('FUTURE','PARTY')}})
            completeLoad(1); assert(frame(.1)==1)
            assert(#loads[1].ruids==2 and actorWrites.ScoutAvatar==nil)
            assert(localActors[1].CostumeManagerComponent.CustomBodyEquip=='body-FIRST')
        ''')

    def test_nine_shared_boss_actors_keep_local_and_remote_pool_identity(self):
        self.lua.execute('''
            local replay={preparation=true,cues={}}
            -- A local party may enter after either remote cohort.
            for slot=1,3 do for member=1,3 do
                table.insert(replay.cues,cue('P'..slot..':'..member,'PARTY',slot,slot==2))
            end end
            start(replay); completeLoad(1)
            for i=1,4 do assert(frame(.1)==2) end
            assert(frame(.1)==1 and #clones==6)
            frame(1.11); assert(#routes==1)
            local before=_HttpService:JSONEncode(actorWrites)
            for _,entry in ipairs(replay.cues) do p:Spawn('default',entry) end
            assert(p.Units['P2:1'].entity==localActors[1])
            assert(p.Units['P1:1'].entity==entities['/GridSurface/RivalAvatar1'])
            assert(p.Units['P3:3'].entity==entities['/GridSurface/RivalAvatar6'])
            assert(p.PartyCount==3 and p.MonsterCount==0)
            assert(_HttpService:JSONEncode(actorWrites)==before)
        ''')

    def test_unmounted_or_invalid_payload_does_not_block_existing_route(self):
        self.lua.execute('''
            assert(not p:PrepareIntroAppearances('OTHER','{}'))
            assert(not p:PrepareIntroAppearances('START_MANUAL_REPLAY','broken-json'))
            assert(not p:PrepareIntroAppearances('START_MANUAL_REPLAY','{}'))
            p.InstalledContexts={}
            assert(not p:PrepareIntroAppearances('START_MANUAL_REPLAY',_HttpService:JSONEncode({replay=roster()})))
            assert(#loads==0)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
