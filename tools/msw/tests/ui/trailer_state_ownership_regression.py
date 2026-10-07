"""Trailer fixture failure boundaries: detached user snapshots, context and audition ownership.

Executes authored mLua with explicit simulation/audio/environment ports. Does not run
Maker, a live battle, native audio, network delivery or any database operation.
"""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness, method_bodies, lower_compound_assignments


class TrailerStateOwnershipRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.h.load_class('TrailerReplayFixtureLogic', {'PlaySoundSequence', 'AdvanceSoundQueue', 'OnEndPlay', 'OnUpdate'})
        self.h.load_class('TrailerSceneFixtureLogic', {'GetScene', 'EncodeClientSafe', 'SummarizeCues'})
        self.h.load_class('MasterDataValueLogic', {'CopyValue'})
        self.h.load_class('SharedBossCombatPolicyLogic', {'PushCombatContext', 'PopCombatContext'})
        # Keep the engine-facing builders as explicit ports; execute these actual boundaries.
        source = (ROOT / 'RootDesk/MyDesk/Trailer/Testing/TrailerSceneFixtureLogic.mlua').read_text(encoding='utf-8-sig')
        for name, params, body in method_bodies(source):
            if name not in {'BuildParty', 'BuildSharedBoss', 'BuildAndSend'}:
                continue
            names = [parameter.strip().split()[-1] for parameter in params.split(',')]
            self.lua.globals()._TrailerSceneFixtureLogic[name] = self.lua.eval(
                'function(self,' + ','.join(names) + ')\n' + lower_compound_assignments(body) + '\nend')
        self.lua.execute('''
            log=function() end; log_warning=function() end; log_error=function() end
            maker,published=true,false
            Environment={IsMakerPlay=function() return maker end, IsPublishedPlay=function() return published end}
            begun,ended,loaded,played,sent=0,{}, {}, {},0
            _BGMStateLogic={AuditionActive=false,
                BeginAudition=function(self) self.AuditionActive=true; begun=begun+1 end,
                EndAudition=function(self,resume)
                    self.AuditionActive=false; table.insert(ended,resume)
                    if afterEnd then local callback=afterEnd; afterEnd=nil; callback() end
                end}
            _AudioCueLogic={AuditionActive=false}
            _SoundService={LoadSound=function(_,ruid) table.insert(loaded,ruid) end,
                PlaySound=function(_,ruid,volume) table.insert(played,ruid) end}
            _UtilLogic={ElapsedSeconds=0}
            scene=_TrailerSceneFixtureLogic; replay=_TrailerReplayFixtureLogic
            originalBuildParty=scene.BuildParty
            scene.BuildParty=function() return {{power=10}} end
            scene.ApplyPartyBoost=function() end
            _RivalSquadGenerationLogic={BuildSquad=function() return {combatants={{power=1}}} end}
            runtime={units={{team='PARTY',hp=10,maxHp=10}},cues={{type='SPAWN'}},maxTicks=10,currentTick=7}
            encounter={runtime=runtime,limitTick=10,combatSerial='cut',monsterId='boss',maxHp=10}
            _SharedBossEncounterDomainLogic={Mode='SHARED',
                InstanceId=function() return 'fixture-boss' end,
                TryJoin=function() return {joined=true} end,
                GetEncounter=function() return encounter end,
                BuildRosterReplay=function() return {units={}} end}
            simulationFails=false
            _HeadlessCombatLogic={AdvanceBattleTo=function()
                if simulationFails then error('injected simulation failure') end
                return {winner='PARTY',endTick=7}
            end}
            prior,outer={id='prior'},{id='outer'}
            _SharedBossCombatPolicyLogic.ActiveContextStack={prior}
            _SharedBossCombatPolicyLogic.ActiveContext=outer
            fixtureScene={kind='SHARED_BOSS',seed=1,dungeonId='fixture',gradeOrder=1,themeId='FOREST',monsterId='boss'}
        ''')

    def test_failed_shared_simulation_restores_outer_context_and_returns_no_replay(self):
        self.lua.execute('''
            simulationFails=true
            local ok,result=pcall(function() return scene:BuildSharedBoss(fixtureScene,{}) end)
            assert(_SharedBossCombatPolicyLogic.ActiveContext==outer, 'failed cut leaked shared combat context')
            assert(#_SharedBossCombatPolicyLogic.ActiveContextStack==1)
            assert(ok and result==nil)
        ''')

    def test_successful_shared_cut_restores_outer_context_and_finishes_chunk(self):
        self.lua.execute('''
            local result=scene:BuildSharedBoss(fixtureScene,{})
            assert(result.chunk.terminal and result.chunk.cues[1].type=='END')
            assert(_SharedBossCombatPolicyLogic.ActiveContext==outer)
            assert(#_SharedBossCombatPolicyLogic.ActiveContextStack==1)
        ''')

    def test_invalid_duration_never_acquires_audition_or_discards_current_queue(self):
        self.lua.execute('''
            local existing={}; replay.SoundQueue=existing
            for _,duration in ipairs({'.','1.2.3',string.rep('9',400)}) do
                local ok=pcall(function() replay:PlaySoundSequence('abc:'..duration,0,0,1) end)
                assert(ok and begun==0 and not _AudioCueLogic.AuditionActive)
                assert(replay.SoundQueue==existing and #loaded==0)
            end
        ''')

    def test_valid_sound_sequence_retains_zero_duration_and_restores_music_once(self):
        self.lua.execute('''
            replay:PlaySoundSequence('abc:0,def:0.5',0.1,0.2,0.8)
            assert(begun==1 and #loaded==2 and _AudioCueLogic.AuditionActive)
            replay:AdvanceSoundQueue(0.1); assert(#played==1)
            replay:AdvanceSoundQueue(0.21); assert(#played==2)
            replay:AdvanceSoundQueue(2); replay:AdvanceSoundQueue(2)
            assert(replay.SoundQueue==nil and not _AudioCueLogic.AuditionActive)
            assert(#ended==1 and ended[1]==true)
        ''')

    def test_end_discards_sound_queue_without_resuming_music(self):
        self.lua.execute('''
            replay:PlaySoundSequence('abc:10',5,0,1)
            assert(type(replay.OnEndPlay)=='function', 'fixture must release its client lifetime')
            replay:OnEndPlay(); replay:OnEndPlay(); replay:AdvanceSoundQueue(20)
            assert(replay.SoundQueue==nil and #played==0 and not _AudioCueLogic.AuditionActive)
            assert(#ended==1 and ended[1]==false)
        ''')

    def test_reentrant_audition_keeps_its_new_queue(self):
        self.lua.execute('''
            replay:PlaySoundSequence('abc:0',0,0,1)
            afterEnd=function() replay:PlaySoundSequence('def:0',0,0,1) end
            replay:AdvanceSoundQueue(10)
            assert(#played==1 and replay.SoundQueue~=nil and _AudioCueLogic.AuditionActive)
            replay:AdvanceSoundQueue(0)
            assert(#played==2 and played[2]=='def')
        ''')

    def test_build_party_mutates_detached_snapshots_and_never_user_data(self):
        self.lua.execute('''
            local original={currentHp=7,currentHpBp=5000,skillSlots={slot1='kept'},equipmentBonuses={attack=12}}
            local squad={activeSquadId='s',squads={{squadId='s',memberIds={'c'}}}}
            local owner={GetComponent=function(_,key)
                if key=='script.SquadDataComponent' then return {CreateWorkingCopy=function() return squad end} end
                if key=='script.CharacterDataComponent' then return {BuildCombatantSnapshot=function() return original end} end
                if key=='script.PlayerInventoryComponent' then return {} end
                error('unexpected component')
            end}
            local copies=originalBuildParty(scene,owner)
            assert(copies[1]~=original and copies[1].currentHp==nil and copies[1].currentHpBp==nil)
            copies[1].skillSlots.slot1='staged'; copies[1].equipmentBonuses.attack=999
            assert(original.currentHp==7 and original.currentHpBp==5000)
            assert(original.skillSlots.slot1=='kept' and original.equipmentBonuses.attack==12)
            assert(squad.activeSquadId=='s' and squad.squads[1].memberIds[1]=='c')
        ''')

    def test_published_and_non_maker_audio_are_rejected_before_side_effects(self):
        self.lua.execute('''
            published=true; replay:PlaySoundSequence('abc:0',0,0,1)
            published=false; maker=false; replay:PlaySoundSequence('abc:0',0,0,1)
            assert(begun==0 and #loaded==0 and replay.SoundQueue==nil)
            published=true; scene.GetScene=function() error('published build reached catalog') end
            scene:BuildAndSend('SHARED_CHIMERA')
        ''')

    def test_failed_shared_build_never_sends_or_falls_back_to_solo(self):
        self.lua.execute('''
            simulationFails=true
            _UserService={UserEntities={Values={{PlayerComponent={UserId='fixture-user'}}}}}
            _OperatorBridgeAuthorizationValidatorLogic={HasCapability=function() return true end}
            scene.GetScene=function() return fixtureScene end
            scene.BuildReplay=function() error('shared failure fell back to solo') end
            replay.ReceiveScene=function() sent=sent+1 end
            scene:BuildAndSend('SHARED_CHIMERA')
            assert(sent==0 and _SharedBossCombatPolicyLogic.ActiveContext==outer)
        ''')

    def test_release_after_replay_handoff_restores_settings_and_routes_once(self):
        self.lua.execute('''
            speeds,routes={},{}
            _CombatInspectionPresenterLogic={HideBossPanel=true}
            _CombatReplayDirectorLogic={SetSpeed=function(_,speed) table.insert(speeds,speed) end}
            _ExpeditionPresentationRuleCatalogLogic={GetNumber=function() return 1 end}
            _UIScreenStateLogic={Navigate=function(_,route) table.insert(routes,route) end}
            _ExpeditionPresentationUILogic={ReplayOwner='TRAILER'}
            replay.Watching=true; replay.CaptureSpeed=0.5
            replay:OnUpdate(1)
            assert(replay.Watching and #speeds==0 and #routes==0)
            _ExpeditionPresentationUILogic.ReplayOwner=''
            replay:OnUpdate(0.6); replay:OnUpdate(1); replay:OnEndPlay()
            assert(not replay.Watching and not _CombatInspectionPresenterLogic.HideBossPanel)
            assert(#speeds==1 and speeds[1]==1)
            assert(#routes==1 and routes[1]=='OPEN_PRODUCT_HOME')
        ''')

    def test_end_clears_capture_work_and_leaves_foreign_audio_untouched(self):
        self.lua.execute('''
            speeds,routes={},{}
            _CombatInspectionPresenterLogic={HideBossPanel=true}
            _CombatReplayDirectorLogic={SetSpeed=function(_,speed) table.insert(speeds,speed) end}
            _ExpeditionPresentationRuleCatalogLogic={GetNumber=function() return 1 end}
            _UIScreenStateLogic={Navigate=function(_,route) table.insert(routes,route) end}
            replay.Watching=true; replay.CaptureSpeed=0.5
            replay.PendingPayloadJson='pending'; replay.PendingChunkJson='chunk'
            replay.TourSteps={{at=1,kind='NAVIGATE'}}; replay.TraceBeginMs=3
            _AudioCueLogic.AuditionActive=true; _BGMStateLogic.AuditionActive=true
            replay:OnEndPlay(); replay:OnEndPlay()
            assert(replay.PendingPayloadJson=='' and replay.PendingChunkJson=='' and replay.TourSteps==nil)
            assert(replay.TraceBeginMs==0 and not replay.Watching and #speeds==1 and #routes==0)
            assert(_AudioCueLogic.AuditionActive and _BGMStateLogic.AuditionActive and #ended==0)
        ''')


if __name__ == '__main__':
    unittest.main()
