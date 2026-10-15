"""Production RAM boundary regressions; host Lua, explicit surrounding ports, no Maker/DB."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw/probes'))
import shared_boss_architecture_comparison as fixture


class SharedBossTransitionBoundaryRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # baseline loads authored methods unchanged. Never install the experimental guard.
        cls.h = fixture.boot_experiment(ROOT, 'baseline')
        cls.h.load_class('ExplorationRunQueryLogic', {'IsPlayerTerminalForSettlement'})
        cls.h.load_class('PlayerRunStateSupportLogic', {'SupportRecoverFinishedBossPreparation'})
        cls.lua = cls.h.lua
        cls.source = {n: (ps, body) for n, ps, body in fixture.definitions(ROOT)}
        cls.spawn = cls.lua.globals()._HeadlessCombatLogic.EmitBattleSpawnCues
        cls.target = cls.lua.globals()._SharedBossCombatPolicyLogic.RefreshBossTarget

    def setUp(self):
        for name, (params, body) in self.source.items():
            self.lua.globals()._SharedBossEncounterDomainLogic[name] = fixture.compile_body(self.lua, params, body)
        self.lua.globals()._HeadlessCombatLogic.EmitBattleSpawnCues = self.spawn
        self.lua.globals()._SharedBossCombatPolicyLogic.RefreshBossTarget = self.target
        self.lua.execute(fixture.EXPERIMENT_PORTS)
        self.lua.execute('''
            storageCalls=0
            _DataStorageService=setmetatable({}, {__index=function()
                return function() storageCalls=storageCalls+1;error('unexpected storage') end end})
        ''')

    def run_fault(self, name):
        self.lua.execute(fixture.FAULT_CASES[name])
        self.lua.execute('''
            if encounter~=nil then
                encounter.runtime.terminal=true
                encounter.runtime.cues={{type='END',tick=9,winner='PARTY',combatSerial=encounter.combatSerial}}
                local p=run.parties.P01
                p.sharedBossReplayInstanceId=id;p.sharedBossReplayReady=true
                p.sharedBossReplayCombatId=encounter.combatSerial;p.sharedBossReplayCursor=0
            end
            before=fingerprint(run,encounter)
            originalParty=run.parties.P01;originalBoss=encounter~=nil and encounter.bossUnit or nil
            result=operation()
            assert(result.ok==false)
            assert(run.parties.P01==originalParty)
            assert(encounter==nil or encounter.bossUnit==originalBoss)
            after=fingerprint(run,encounter)
        ''')
        self.assertEqual(json.loads(self.lua.globals().before), json.loads(self.lua.globals().after))
        self.assertEqual(self.lua.globals().storageCalls, 0)
        if name.startswith('settlement'):
            self.lua.execute('''
                assert(encounter.settlementPending==true and encounter.settlementReceipt==nil)
                local chunk=shared:TakeReplayChunk(run,run.parties.P01)
                assert(chunk==nil or chunk.terminal~=true)
            ''')
        self.setUp()  # Repair only fixture ports; the original run/operation remains in Lua.
        self.lua.execute('''
            local retry=operation()
            assert(retry.ok)
            if encounter~=nil and encounter.settlementReceipt~=nil then
                local again=shared:FinalizeDefeat(run,id,'kill:1')
                assert(again.ok and again.alreadyDefeated)
                assert(run.parties.P01.recoveredResources.dimension_crystal==3)
                local p=run.parties.P01
                local chunk=shared:TakeReplayChunk(run,p)
                assert(chunk~=nil and chunk.terminal)
                assert(shared:TakeReplayChunk(run,p)==nil)
            end
            assert(storageCalls==0)
        ''')

    def test_unknown_command_does_not_execute_or_mutate(self):
        self.lua.execute('''
            run=makeRun();before=fingerprint(run)
            assert(shared:ExecuteTransition(run,{operation='UNKNOWN'}).code=='SIMULATION_ERROR')
            assert(shared:ExecuteTransition(run,nil).ok==false)
            assert(before==fingerprint(run) and storageCalls==0)
        ''')

    def test_failure_preserves_aliases_cycles_and_existing_receipts(self):
        self.lua.execute('''
            run=makeRun();local p=run.parties.P01
            p.unreceived={receipt={id='old-receipt',amount=73},extension='preserve'}
            run.extension={party=p,unknown={version=92}};run.extension.cycle=run.extension
            local extension=run.extension;local receipt=p.unreceived.receipt
            shared.TryJoinBody=function(self,r)
                r.extension.party.unreceived.receipt.amount=0
                r.extension.cycle={};r.parties.P01={};r.extension.unknown=nil
                return {ok=false,code='SNAPSHOT_INVALID',joined=false,detail='original'}
            end
            local result=shared:TryJoin(run,'P01','x',{})
            assert(result.code=='SNAPSHOT_INVALID' and result.detail=='original')
            assert(run.extension==extension and extension.cycle==extension)
            assert(run.parties.P01==p and extension.party==p)
            assert(p.unreceived.receipt==receipt and receipt.amount==73)
            assert(extension.unknown.version==92 and storageCalls==0)
        ''')

    def test_legacy_end_round_signature_retries_without_double_end(self):
        self.lua.execute('''
            run,encounter,id=prepareFaultRun('MAIN')
            local tuning=shared.GetTuning
            shared.GetTuning=function() error('injected legacy cleanup') end
            local result=shared:EndRound(encounter,'NO_PARTICIPANTS')
            assert(result.ok==false and result.code=='BOSS_DEFEAT_FAILED')
            assert(encounter.state=='ENGAGED' and encounter.roundEndPending=='NO_PARTICIPANTS')
            shared.GetTuning=tuning
            assert(shared:EndRound(encounter,'NO_PARTICIPANTS').ok)
            assert(encounter.roundEndPending==nil and encounter.state=='IDLE')
            local ends=0
            for _,cue in ipairs(encounter.runtime.cues) do if cue.type=='END' then ends=ends+1 end end
            assert(ends==1 and storageCalls==0)
        ''')

    def test_left_failure_restores_before_explicit_retry(self):
        self.lua.execute('''
            run,encounter,id=prepareFaultRun('DIMENSIONAL')
            local count=shared.CountActive
            shared.CountActive=function() error('failed departure after ledger mutation') end
            before=fingerprint(run,encounter)
            local result=shared:DetachParty(run,'P01',id,'LEFT',true)
            assert(result.ok==false and result.code=='BOSS_DEFEAT_FAILED')
            after=fingerprint(run,encounter)
            shared.CountActive=count
        ''')
        self.assertEqual(json.loads(self.lua.globals().before), json.loads(self.lua.globals().after))
        self.lua.execute("assert(shared:DetachParty(run,'P01',id,'LEFT',true).ok and storageCalls==0)")

    def test_failure_codes_and_join_shape_are_existing_contract(self):
        self.lua.execute('''
            run=makeRun();shared.TryJoinBody=function() return nil end
            local result=shared:TryJoin(run,'P01','x',{})
            assert(result.code=='JOIN_COMMIT_FAILED' and result.joined==false)
            shared.DetachPartyBody=function() return {ok='true'} end
            assert(shared:DetachParty(run,'P01','x','LEFT',false).code=='BOSS_DEFEAT_FAILED')
            assert(storageCalls==0)
        ''')

    def test_alive_and_settled_bosses_skip_snapshot(self):
        self.lua.execute('''
            run,encounter,id=prepareFaultRun('DIMENSIONAL')
            local capture=_MasterDataValueLogic.CaptureTableState;local calls=0
            _MasterDataValueLogic.CaptureTableState=function(self,r) calls=calls+1;return capture(self,r) end
            assert(shared:FinalizeDefeat(run,id,'kill').code=='BOSS_ALIVE')
            assert(encounter.settlementPending==nil and calls==0)
            encounter.hp=0;encounter.bossUnit.hp=0
            encounter.contributionLedger.P01.damage=100
            assert(shared:FinalizeDefeat(run,id,'kill').ok and calls==1)
            assert(shared:FinalizeDefeat(run,id,'kill').alreadyDefeated and calls==1)
            _MasterDataValueLogic.CaptureTableState=capture
            assert(storageCalls==0)
        ''')

    def test_frame_retries_keep_ephemeral_header_clean_and_do_not_call_storage(self):
        self.h.load_class('PersistenceHooksLogic', {'SaveCoordinatorState'})
        self.h.load_class('PlayerRunStateComponent', {
            'OnUpdate', 'IsEphemeralHeader', 'GetEphemeralRuntimeData', 'ReplaceEphemeralRuntimeData'})
        self.lua.execute('''
            run,encounter,id=prepareFaultRun('DIMENSIONAL')
            encounter.hp=0;encounter.bossUnit.hp=0
            encounter.contributionLedger.P01.damage=100;encounter.settlementPending=true
            _ManualRewardSummaryDomainLogic.BuildCandidate=function() error('recap unavailable') end
            rs=_PlayerRunStateComponent
            rs._T={ephemeralRuns={}}
            header={schemaVersion=1,version=7,run={runId='ram-1',storageModel='EPHEMERAL_RUN_V1'}}
            rs.PayloadJson=_HttpService:JSONEncode(header)
            local raw=rs.PayloadJson
            rs._T.ephemeralRuns['ram-1']={mode='MANUAL',originMode='MANUAL',
                data={schemaVersion=1,version=7,run={runId='ram-1',version=7,manual=run,
                    oldReceipt={operationId='old',amount=5},extension={unknown=73}}}}
            rs.GetData=function() return header end
            rs.EnsureEphemeralRuntimeState=function(self) return self._T end
            rs.PublishSharedBossReplay=function() end -- Transport is an explicit port.
            local save={Closing=false,OperationInProgress=false,WriteInProgress=false,_T={}}
            local manager={RequestReady=true}
            rs.Entity={GetComponent=function(self,name)
                if name=='script.PlayerSaveCoordinatorComponent' then return save end
                if name=='script.PlayerDBManagerComponent' then return manager end end}
            dirtyCalls=0
            _PersistenceHooksLogic.MarkDomainDirty=function() dirtyCalls=dirtyCalls+1 end
            _PersistenceDomainRegistryLogic={ActiveRunKey='existing-active-run'}
            local boundary=_SharedBossClockSupportLogic.ApplyDungeonBoundary
            _SharedBossClockSupportLogic.ApplyDungeonBoundary=function(self,r)
                r.elapsedTicks=r.elapsedTicks+1;return {ok=true} end -- Dungeon routing port.
            local ms=_CombatRuntimeCatalogLogic:GetInteger('STEP_MS')
            -- The native frame now schedules request-owned work; deliver timers after each frame.
            local timers={};local serial=0;local attempts=0
            _TimerService={SetTimerOnce=function(_,callback)
                serial=serial+1;timers[serial]=callback;return serial end,
                ClearTimer=function(_,id)timers[id]=nil end}
            _PersistenceHooksLogic.TryAccountOperation=function(_,owner,reason,invoke)
                attempts=attempts+1;return invoke() end
            for i=1,100 do
                rs:OnUpdate(ms/1000)
                local batch=timers;timers={}
                for _,callback in pairs(batch) do callback() end
            end
            assert(attempts>0,'failed transition retries must execute, not just queue')
            local current=rs:GetEphemeralRuntimeData('ram-1')
            local e=shared:GetEncounter(current.run.manual,id)
            assert(e.settlementPending and e.settlementReceipt==nil)
            assert(current.run.manual.parties.P01.recoveredResources.dimension_crystal==2)
            assert(current.version==7 and current.run.version==7)
            assert(current.run.oldReceipt.operationId=='old' and current.run.extension.unknown==73)
            assert(rs.PayloadJson==raw and dirtyCalls==0 and storageCalls==0)
            _SharedBossClockSupportLogic.ApplyDungeonBoundary=boundary
        ''')

    def test_legacy_json_roundtrip_preserves_unreceived_reward_and_receipt(self):
        self.lua.execute('''
            run,encounter,id=prepareFaultRun('DIMENSIONAL')
            run.schemaVersion=1;run.dataVersion=7
            run.oldReward={state='UNCLAIMED',resources={rare_ore=21}}
            run.oldReceipt={operationId='granted-001',applied=true};run.extension={unknown=33}
            encounter.hp=0;encounter.bossUnit.hp=0;encounter.contributionLedger.P01.damage=100
            _ManualRewardSummaryDomainLogic.BuildCandidate=function() error('recap unavailable') end
            assert(shared:FinalizeDefeat(run,id,'kill:1').ok==false)
            run=_HttpService:JSONDecode(_HttpService:JSONEncode(run))
            assert(run.schemaVersion==1 and run.dataVersion==7)
            assert(run.oldReward.state=='UNCLAIMED' and run.oldReward.resources.rare_ore==21)
            assert(run.oldReceipt.operationId=='granted-001' and run.oldReceipt.applied)
            assert(run.extension.unknown==33)
        ''')
        self.setUp()
        self.lua.execute('''
            assert(shared:FinalizeDefeat(run,id,'kill:1').ok)
            run=_HttpService:JSONDecode(_HttpService:JSONEncode(run))
            assert(shared:FinalizeDefeat(run,id,'kill:1').alreadyDefeated)
            assert(run.parties.P01.recoveredResources.dimension_crystal==3)
            assert(run.oldReceipt.applied and run.oldReward.resources.rare_ore==21 and storageCalls==0)
        ''')

    def test_last_departure_propagates_nested_round_failure(self):
        self.lua.execute('''
            run,encounter,id=prepareFaultRun('DIMENSIONAL')
            assert(shared:DetachParty(run,'P02',id,'LEFT',false).ok)
            local project=shared.ProjectHp
            shared.ProjectHp=function() error('failed last-participant round cleanup') end
            before=fingerprint(run,encounter)
            local result=shared:DetachParty(run,'P01',id,'LEFT',true)
            assert(result.ok==false and result.code=='BOSS_DEFEAT_FAILED')
            assert(encounter.participantsByParty.P01.active and run.parties.P01.bossEngaged)
            after=fingerprint(run,encounter)
            shared.ProjectHp=project
        ''')
        self.assertEqual(json.loads(self.lua.globals().before), json.loads(self.lua.globals().after))
        self.lua.execute("assert(shared:DetachParty(run,'P01',id,'LEFT',true).ok and storageCalls==0)")

    def test_exit_forfeit_propagates_failure_and_restores_earlier_ledger_changes(self):
        self.h.load_class('BossContributionDomainLogic')
        self.lua.execute('''
            run,encounter,id=prepareFaultRun('DIMENSIONAL')
            assert(shared:DetachParty(run,'P02',id,'LEFT',false).ok)
            local project=shared.ProjectHp
            shared.ProjectHp=function() error('failed exit round cleanup') end
            before=fingerprint(run,encounter)
            local result=_BossContributionDomainLogic:ForfeitBossContributionOnExit(run,run.parties.P01,'EXIT')
            assert(result.ok==false and result.forfeited==false)
            assert(encounter.participantsByParty.P01.active and run.parties.P01.bossEngaged)
            after=fingerprint(run,encounter)
            shared.ProjectHp=project
        ''')
        self.assertEqual(json.loads(self.lua.globals().before), json.loads(self.lua.globals().after))
        self.lua.execute('''
            assert(_BossContributionDomainLogic:ForfeitBossContributionOnExit(run,run.parties.P01,'EXIT').ok)
            assert(encounter.contributionLedger.P01.exited and encounter.contributionLedger.P01.disqualified)
            assert(not encounter.participantsByParty.P01.active and encounter.state=='IDLE')
            assert(storageCalls==0)
        ''')

    def test_exhaustion_failure_is_returned_before_settlement_stop(self):
        party_logic = self.h.load_class('ManualExplorationPartyDomainLogic', {'ApplyExhaustionIfNeeded'})
        old_rules = self.lua.globals()._DungeonExplorationRulesLogic
        old_forfeit = party_logic.ExitForfeitPort
        try:
            self.lua.execute('''
                run=makeRun();local p=run.parties.P01;p.supply=0
                _DungeonExplorationRulesLogic={ApplyExhaustionAction=function(self,party)
                    party.exhaustionCount=_ExplorationRuleCatalogLogic:GetInteger('MANUAL_EXHAUSTION_FORCE_ROUT_THRESHOLD')
                    return {powerBp=0} end}
                _ManualExplorationPartyDomainLogic.ExitForfeitPort=function()
                    return {ok=false,code='BOSS_DEFEAT_FAILED'} end
                local result=_ManualExplorationPartyDomainLogic:ApplyExhaustionIfNeeded(run,p)
                assert(result.ok==false and result.code=='BOSS_DEFEAT_FAILED')
                assert(run.stopReason~='SETTLEMENT' and p.state~='FORCED_ROUTED' and storageCalls==0)
            ''')
        finally:
            self.lua.globals()._DungeonExplorationRulesLogic = old_rules
            party_logic.ExitForfeitPort = old_forfeit

    def test_closure_failure_reaches_tick_and_turn_clock_consumers(self):
        self.h.load_class('ManualExplorationRunEnvironmentSchemaSupportLogic', {'SupportEnsureClosurePacingSchema'})
        env = self.h.load_class('ManualExplorationEnvironmentDomainLogic', {'UpdateDungeonGlobalClocks'})
        party_logic = self.h.load_class('ManualExplorationPartyDomainLogic', {'ApplyForcedRoutExit'})
        old_forfeit = party_logic.ExitForfeitPort
        old_boss = self.lua.globals()._ManualExplorationBossDomainLogic
        try:
            self.lua.execute('''
                _ManualExplorationPartyDomainLogic.ExitForfeitPort=function()
                    return {ok=false,code='BOSS_DEFEAT_FAILED'} end
                _ManualExplorationBossDomainLogic={AdvanceBossSession=function() error('advanced after failed closure') end}
                for version=1,2 do
                    run=makeRun();run.turn=5;run.elapsedTicks=5
                    run.environment.collapseTick=5;run.environment.collapseTurn=5
                    run.environment.closureClockVersion=version
                    local result=_ManualExplorationEnvironmentDomainLogic:UpdateDungeonGlobalClocks(run)
                    assert(result.ok==false and result.code=='BOSS_DEFEAT_FAILED')
                    assert(run.state=='ACTIVE' and run.parties.P01.state=='ACTIVE')
                end
                assert(storageCalls==0)
            ''')
        finally:
            party_logic.ExitForfeitPort = old_forfeit
            self.lua.globals()._ManualExplorationBossDomainLogic = old_boss

    def test_closure_second_exit_failure_restores_authority_boundary_and_retries(self):
        self.h.load_class('ManualExplorationRunDomainLogic', {'AdvanceDungeonTick'})
        self.h.load_class('ManualExplorationEnvironmentDomainLogic', {'UpdateDungeonGlobalClocks', 'SupportExpireEnvironmentTraces'})
        self.h.load_class('ManualExplorationRunEnvironmentSchemaSupportLogic', {'SupportEnsureClosurePacingSchema'})
        self.h.load_class('DimensionalInvasionDomainLogic', {'ApplyFailureLoss'})
        self.h.load_class('ExplorationJournalDomainLogic', {'BuildLiveTraceIndex'})
        party_logic = self.h.load_class('ManualExplorationPartyDomainLogic', {'ApplyForcedRoutExit', 'ExpireRivalIntel'})
        old_forfeit = party_logic.ExitForfeitPort
        try:
            self.lua.execute('''
                run,encounter,id=prepareFaultRun('DIMENSIONAL')
                run.environment.collapseTick=1;run.environment.closureClockVersion=2
                local stepMs=_CombatRuntimeCatalogLogic:GetInteger('STEP_MS')
                local tickMs=_ExplorationRuleCatalogLogic:GetInteger('SHARED_BOSS_MS_PER_DUNGEON_TICK')
                run.clock={subTickMs=tickMs-stepMs,combatDebtMs=0,advanceSequence=0,drive=true}
                local commits=0
                _ManualExplorationPartyDomainLogic.ExitForfeitPort=function()
                    commits=commits+1
                    return {ok=commits~=2,code=commits==2 and 'BOSS_DEFEAT_FAILED' or 'OK'} end
                local p=run.parties.P01;local boss=encounter.bossUnit
                local result=_SharedBossClockSupportLogic:AdvanceAuthority(run,stepMs)
                assert(result.ok==false and result.code=='BOSS_DEFEAT_FAILED' and result.advancedCombatTicks==0)
                assert(run.state=='ACTIVE' and run.elapsedTicks==0)
                for _,party in pairs(run.parties) do assert(party.state=='ACTIVE') end
                assert(run.parties.P01==p and encounter.bossUnit==boss)
                _ManualExplorationPartyDomainLogic.ExitForfeitPort=function() return {ok=true,code='OK'} end
                assert(_SharedBossClockSupportLogic:AdvanceAuthority(run,stepMs).ok)
                assert(run.state=='TIMEOUT' and run.elapsedTicks==1 and storageCalls==0)
            ''')
        finally:
            party_logic.ExitForfeitPort = old_forfeit


for _name in fixture.FAULT_CASES:
    def _test(self, name=_name):
        self.run_fault(name)
    setattr(SharedBossTransitionBoundaryRegression, 'test_' + _name, _test)

if __name__ == '__main__':
    unittest.main()
