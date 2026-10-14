"""Shared live streams outlive the finite replay cap without losing cues or saved combat state."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class SharedBossCueBudget(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        for name in ('HeadlessCombatResultLogic', 'SharedBossEncounterDomainLogic'):
            self.h.load_class(name)
        self.h.lua.execute('''
            s = _SharedBossEncounterDomainLogic
            result = _HeadlessCombatResultLogic
            _CombatRuntimeCatalogLogic = {GetInteger=function(_,key)
                return ({MAX_CUES=1024,CUE_CRITICAL_RESERVE=256,EMIT_EVIDENCE_CUES=0})[key] or 0 end}
            s.GetTuning=function() return {maxTicks=100000,maxSlots=3,
                damageWeight=40,tankingWeight=30,healingWeight=30,minimumShare=.1} end
            _ExplorationRunQueryLogic={GetPlayerPreparationStopReason=function() return '' end}
            _SharedBossCombatPolicyLogic=nil
            s.ProjectHp=function() end
            s.ReleaseMovement=function() end
            s.SweepDeadParties=function() return {ok=true} end
            s.CommitActiveParticipantHp=function() return {ok=true} end
            _HeadlessCombatLogic={SimRuleVersion='cue-fixture',AdvanceBattleTo=function(_,runtime,target)
                local frame=result:PushCueBudget(runtime.cueBudget)
                for tick=runtime.currentTick+1,target do
                    result:PushCue(runtime.cues,{type='DAMAGE',tick=tick,amount=1})
                    result:PushCue(runtime.cues,{type='UNIQUE_EFFECT',tick=tick})
                end
                result:PopCueBudget(frame)
                runtime.currentTick=target
            end}
            boss={id='B',boss=true,team='MONSTER',hp=3736,maxHp=5330,alive=true}
            e={bossInstanceId='B',bossKind='MAIN',combatSerial=1,state='ENGAGED',hp=3736,maxHp=5330,
                contributionLedger={P02={damage=1594,tanking=0,healing=0,joinOrder=1}},
                participantsByParty={P01={active=true},P02={active=true}},slots={'join1','join2',''},
                runtime={units={boss},cues={},currentTick=0,maxTicks=100000,
                    rng={state=123,drawIndex=17},cueBudget={dropped=0,degraded=0,damageEvents=0}}}
            p={partyId='P01',sharedBossReplayInstanceId='B',sharedBossReplayCursor=0,
                sharedBossReplayReady=true,sharedBossReplayCombatId=1,bossEngaged=true}
            run={playerPartyId='P01',parties={schemaVersion=1,P01=p,P02={partyId='P02'}},
                environment={bossEncounters={B=e}}}
        ''')

    def run_lua(self, code):
        self.h.lua.execute(code)

    def test_live_damage_and_visuals_survive_the_finite_cap_in_order(self):
        self.run_lua('''
            local delivered=0
            for batch=1,80 do
                s:AdvanceActiveCombats(run,20)
                local chunk=s:TakeReplayChunk(run,p)
                assert(chunk and not chunk.terminal and #chunk.cues==40)
                for _,cue in ipairs(chunk.cues) do
                    delivered=delivered+1
                    assert(cue.sequence==delivered)
                    assert(cue.type==(delivered%2==1 and 'DAMAGE' or 'UNIQUE_EFFECT'))
                end
            end
            assert(delivered==3200 and #e.runtime.cues==3200)
            assert(e.runtime.cueBudget.dropped==0 and e.runtime.cueBudget.degraded==0)
            assert(e.runtime.cueBudget.damageEvents==1600)
            assert(s:TakeReplayChunk(run,p)==nil,'already delivered cues must not repeat')
        ''')

    def test_unobserved_npc_history_is_released_without_touching_combat_or_ledger(self):
        self.run_lua('''
            p.sharedBossReplayInstanceId=nil; p.bossEngaged=false
            for batch=1,80 do
                s:AdvanceActiveCombats(run,20)
                assert(#e.runtime.cues==0,'unobserved lifetime history must not accumulate')
            end
            assert(e.runtime.currentTick==1600 and e.hp==3736 and boss.hp==3736)
            assert(e.runtime.rng.state==123 and e.runtime.rng.drawIndex==17)
            assert(e.contributionLedger.P02.damage==1594)
        ''')

    def test_opening_client_and_pending_previous_round_keep_their_cues(self):
        self.run_lua('''
            p.sharedBossReplayReady=false
            s:AdvanceActiveCombats(run,20)
            assert(#e.runtime.cues==40 and s:TakeReplayChunk(run,p)==nil)
            p.sharedBossReplayReady=true
            local first=s:TakeReplayChunk(run,p)
            assert(#first.cues==40)
            p.bossEngaged=false
            table.insert(e.runtime.cues,{type='END',tick=20,winner='MONSTER',combatSerial=1})
            e.combatSerial=2
            table.insert(e.runtime.cues,{type='SPAWN',tick=21,partyId='P02'})
            s:ReleaseUnobservedReplayCues(run,e)
            assert(#e.runtime.cues==42,'the previous stream still owns its END')
            local last=s:TakeReplayChunk(run,p)
            assert(last.terminal and #last.cues==1 and last.cues[1].type=='END')
            assert(last.cues[1].combatSerial==1 and p.sharedBossReplayInstanceId==nil)
            assert(#e.runtime.cues==0,'finished readers release the unobserved NPC stream')
        ''')

    def test_other_unobserved_boss_is_released_while_player_fights_this_boss(self):
        self.run_lua('''
            e.runtime.cues={{type='DAMAGE',tick=1}}
            local other={bossInstanceId='OTHER',participantsByParty={P02={active=true}},
                runtime={cues={{type='DAMAGE',tick=2}}}}
            run.environment.bossEncounters.OTHER=other
            s:ReleaseUnobservedReplayCues(run,other)
            assert(#other.runtime.cues==0,'a different watched boss cannot pin NPC history')
            assert(#e.runtime.cues==1 and p.sharedBossReplayInstanceId=='B')
        ''')

    def test_long_round_keeps_end_without_displacing_a_prior_event(self):
        self.run_lua('''
            s:AdvanceActiveCombats(run,700)
            local count=#e.runtime.cues
            assert(count==1400)
            assert(s:EndRoundBody(run,e,'NO_PARTICIPANTS').ok)
            assert(#e.runtime.cues==count+1 and e.runtime.cues[count].type=='UNIQUE_EFFECT')
            local chunk=s:TakeReplayChunk(run,p)
            assert(chunk.terminal and #chunk.cues==count+1)
            assert(chunk.cues[#chunk.cues].type=='END' and #e.runtime.cues==0)
        ''')

    def test_legacy_checkpoint_enables_streaming_and_preserves_saved_state(self):
        self.run_lua('''
            s:AdvanceActiveCombats(run,20)
            local checkpoint=s:BuildCheckpoint(e)
            checkpoint.runtime.cueBudget.streamed=nil -- released checkpoint format
            local before=_HttpService:JSONEncode(checkpoint)
            local loaded={environment={}}
            assert(s:RestoreCheckpoint(loaded,_HttpService:JSONDecode(before)).ok)
            local restored=loaded.environment.bossEncounters.B
            assert(restored.runtime.cueBudget.streamed and restored.hp==3736)
            assert(restored.contributionLedger.P02.damage==1594 and #restored.runtime.cues==40)
            assert(restored.runtime.rng.state==123 and restored.runtime.rng.drawIndex==17)
            assert(_HttpService:JSONEncode(checkpoint)==before,'loading must not rewrite the input')
            local second=s:BuildCheckpoint(restored)
            assert(s:RestoreCheckpoint(loaded,_HttpService:JSONDecode(_HttpService:JSONEncode(second))).ok)
            assert(loaded.environment.bossEncounters.B.runtime.cueBudget.damageEvents==20)
        ''')

    def test_late_join_keeps_spawn_after_the_finite_budget_is_full(self):
        self.run_lua('''
            for tick=1,1022 do table.insert(e.runtime.cues,{type='DAMAGE',tick=tick}) end
            e.runtime.currentTick=1022
            e.participantsByParty.P03={active=true,participationId='B:P03:1',slotId=3,joinOrder=3}
            _ExplorationPartyHpDomainLogic=nil; _PlacementCombatGridLogic=nil
            _MonsterSkillCombatLogic=nil; _PlacementCombatManaLogic=nil; _MonsterSkillV2CombatLogic=nil
            _SharedBossCombatPolicyLogic={PlaceUnit=function() end}
            s.GridCellResolver=function() return nil end
            _HeadlessCombatLogic.EmitBattleSpawnCues=function(_,units,cues)
                for _,unit in ipairs(units) do
                    result:PushCue(cues,{type='SPAWN',tick=unit.spawnTick,unitId=unit.id,partyId=unit.partyId})
                end
            end
            local party={partyId='P03',snapshots={{characterId='c3',maxHp=100,currentHpBp=5000}}}
            assert(s:AppendPartyUnits(e,party,nil).ok)
            assert(#e.runtime.cues==1023 and e.runtime.cues[1023].type=='SPAWN')
            assert(e.runtime.cues[1023].partyId=='P03' and e.runtime.cues[1023].tick==1022)
            assert(s:AppendPartyUnits(e,party,nil).code=='ALREADY_APPENDED' and #e.runtime.cues==1023)
            assert(boss.hp==3736 and e.runtime.rng.drawIndex==17)
        ''')

    def test_retreat_keeps_contribution_but_dungeon_exit_renormalizes_survivors(self):
        self.run_lua('''
            e.contributionLedger.P01={damage=3736,tanking=0,healing=0,joinOrder=2}
            e.participantsByParty.P02.active=false -- battle retreat, still inside the dungeon
            local rows=s:ScoreLedger(e)
            assert(#rows==2 and rows[1].displayBp>0 and rows[2].displayBp<10000)
            local result=s:ForfeitPartyBody(run,'P02')
            assert(result.ok and result.forfeitedCount==1)
            rows=s:ScoreLedger(e)
            assert(#rows==1 and rows[1].partyId=='P01' and rows[1].displayBp==10000)
            assert(e.contributionLedger.P02.damage==1594,'audit history survives exit')
            assert(s:ForfeitPartyBody(run,'P02').forfeitedCount==0,'exit retry is idempotent')
        ''')

    def test_finite_nonstream_replay_still_has_its_original_guard(self):
        self.run_lua('''
            local cues,budget={},{}
            local frame=result:PushCueBudget(budget)
            for i=1,1200 do result:PushCue(cues,{type='DAMAGE',tick=i}) end
            result:PopCueBudget(frame)
            assert(#cues==1022 and budget.dropped==178)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
