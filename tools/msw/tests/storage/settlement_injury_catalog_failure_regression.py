"""Authored settlement-stage and receipt bodies with isolated ports; no Maker or DB."""
import sys
import unittest
from pathlib import Path
from lupa.lua54 import LuaRuntime

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import method_bodies, lower_compound_assignments, lower_continue


class SettlementInjuryCatalogFailureRegression(unittest.TestCase):
    def setUp(self):
        self.lua = LuaRuntime(unpack_returned_tuples=True)
        sources = {
            'Settlement/SettlementLogic': {'ApplyCurrentStage'},
            'Settlement/SettlementRewardSupportLogic': {'SupportApplyCurrentStage', 'SupportApplyInjuries',
                'SupportGrantExperience', 'SupportUpdateHistory', 'BuildHistorySummary',
                'FilterLegacyInjuryCauses', 'SupportApplyResolvedCombatInjuries',
                'BuildFrozenInjuryCauseRules', 'GetFrozenInjuryOutcomeRows'},
            'Settlement/Policy/SettlementRewardPolicyLogic': {'FinishStage', 'Contains', 'AddFact'},
            'Character/Policy/CharacterPersistencePolicyLogic': {'NormalizeOperationLedger', 'SameOrder',
                'HasOperation', 'MarkOperation', 'GetPayloadCompatibilityCode', 'GetMetaCompatibilityCode'},
            'Replay/State/RunHistoryComponent': {'ValidatePayload'},
        }
        for relative, selected in sources.items():
            path = ROOT / 'RootDesk/MyDesk' / (relative + '.mlua')
            obj = self.lua.table()
            self.lua.globals()['_' + path.stem] = obj
            for name, params, body in method_bodies(path.read_text(encoding='utf-8-sig')):
                if name in selected:
                    names = [p.strip().split()[-1] for p in params.split(',') if p.strip()]
                    obj[name] = self.lua.eval('function(self' + (', ' + ', '.join(names) if names else '') + ')\n'
                        + lower_continue(lower_compound_assignments(body)) + '\nend')
        self.lua.execute('''
            function log() end
            function log_error() end
            function copy(value)
                if type(value)~='table' then return value end
                local result={} for key,item in pairs(value) do result[key]=copy(item) end return result
            end
            _CharacterPersistencePolicyLogic.OrderSentinel='__ORDER_SENTINEL__'
            _CharacterPersistencePolicyLogic.GetOperationLimit=function()return 100 end
            _SettlementRewardPolicyLogic.GetExplorationParty=function(_,run)return run.manual.parties.p end
            _SettlementRewardPolicyLogic.GetInjuryCauses=function()return {'NONE'} end
            _CharacterLifecycleCatalogLogic={GetLifecycleRule=function()return lifecycle end,
                GetOrderedInjuryOutcomeRules=function()return {} end}
            _MasterDataValueLogic={CopyJsonSafe=function(_,value)return copy(value)end}
            Environment={IsPublishedPlay=function()return false end}
            lifecycle=nil;replacements=0
            account={schemaVersion=2,dataVersion=7,appliedOps={schemaVersion=1,['older:injuries']=true},
                appliedOpOrder={'__ORDER_SENTINEL__','older:injuries'},characters={
                    {characterId='c1',stats={vit=10},injury={severity='HEAVY',healCompleteAtUtcMs=321}}}}
            characters={CreateWorkingCopy=function()return copy(account)end,
                ReplaceData=function(_,data)account=copy(data);replacements=replacements+1 end}
            party={snapshots={{characterId='c1'}},curedInjuryCharacterIds={c1=true}}
            row={characterId='c1',severity='HEAVY',cause='MONSTER_DEFEAT'}
            run={seed=5,memberIds={'c1'},rewardMode='STANDARD',manual={parties={p=party},
                resolvedCombatInjuries={['battle:c1']=row}}}
            settlement={settlementId='current',state='APPLY_INJURIES',appliedStages={schemaVersion=1},reportFacts={}}
            settlement.settlementAtUtcMs=500
            historyData={schemaVersion=1,dataVersion=9,maxEntries=2,nextSequence=8,
                entries={schemaVersion=1,
                    old={sequence=7,settlementId='old',runId='old-run',replayAvailable=true,
                        reportFacts={{code='old-fact'}}},
                    recent={sequence=8,settlementId='recent',runId='recent-run'}},
                pendingReplayDeletes={schemaVersion=1,['previous-eviction']=true}}
            historyWrites=0
            history={CreateWorkingCopy=function()return copy(historyData)end,
                ReplaceData=function(_,data)historyData=copy(data);historyWrites=historyWrites+1 end,
                GetData=function()return historyData end}
            function advanceHistory()
                return _SettlementLogic:ApplyCurrentStage(run,settlement,{history=history})
            end
            function advance()
                return _SettlementRewardSupportLogic:SupportApplyCurrentStage(run,settlement,{},nil,characters,nil)
            end
            function restoreCatalog()
                lifecycle={probabilityScale=10000,exhaustionTriggerCount=2,vitBaseline=10,
                    vitResistanceCapBp=8000,vitPointResistanceBp=100,totalResistanceCapBp=8000}
            end
        ''')

    def test_missing_catalog_preserves_stage_character_receipt_and_resolved_fact(self):
        self.lua.execute('''
            local result=advance()
            assert(result.ok==false and result.code=='CHARACTER_LIFECYCLE_RULE_MISSING')
            assert(settlement.state=='APPLY_INJURIES' and settlement.appliedStages.APPLY_INJURIES==nil)
            assert(row.applied~=true and replacements==0 and #settlement.reportFacts==0)
            assert(account.characters[1].injury.severity=='HEAVY' and account.characters[1].injury.healCompleteAtUtcMs==321)
            assert(account.appliedOps['older:injuries'] and account.appliedOps['current:injuries']==nil)
        ''')

    def test_catalog_recovery_applies_once_and_keeps_previous_receipts(self):
        self.lua.execute('''
            assert(advance().ok==false)
            restoreCatalog();assert(advance().ok)
            assert(row.applied and replacements==1 and account.dataVersion==8)
            assert(account.appliedOps['older:injuries'] and account.appliedOps['current:injuries'])
            settlement.state='APPLY_INJURIES';lifecycle=nil
            assert(advance().ok and replacements==1 and account.dataVersion==8)
        ''')

    def test_practice_does_not_require_injury_catalog(self):
        self.lua.execute('''
            run.rewardMode='PRACTICE'
            assert(advance().ok and settlement.state=='UPDATE_HISTORY')
            assert(account.appliedOps['current:injuries'] and replacements==1 and row.applied~=true)
            assert(account.characters[1].injury.severity=='HEAVY')
        ''')

    def test_missing_domain_work_never_advances_experience_or_history(self):
        self.lua.execute('''
            local support=_SettlementRewardSupportLogic
            for stage,code in pairs({GRANT_EXPERIENCE='EXPERIENCE_NOT_READY',UPDATE_HISTORY='HISTORY_NOT_READY'}) do
                settlement.state=stage
                local result=support:SupportApplyCurrentStage(run,settlement,{},nil,nil,nil)
                assert(not result.ok and result.code==code)
                assert(settlement.state==stage and settlement.appliedStages[stage]==nil and replacements==0)
            end
        ''')

    def test_incomplete_domain_result_cannot_cross_completion_boundary(self):
        self.lua.execute('''
            _SettlementRewardSupportLogic.SupportApplyInjuries=function()return nil end
            local result=advance()
            assert(not result.ok and result.code=='SETTLEMENT_STAGE_RESULT_INVALID')
            assert(settlement.state=='APPLY_INJURIES' and settlement.appliedStages.APPLY_INJURIES==nil)
        ''')

    def test_injury_stage_does_not_depend_on_resource_reads(self):
        self.lua.execute('''
            local domains={characters=characters,resources={CreateWorkingCopy=function()
                error('unrelated resource read') end}}
            local result=_SettlementLogic:ApplyCurrentStage(run,settlement,domains)
            assert(not result.ok and result.code=='CHARACTER_LIFECYCLE_RULE_MISSING')
            assert(settlement.state=='APPLY_INJURIES' and replacements==0 and row.applied~=true)
            restoreCatalog()
            assert(_SettlementLogic:ApplyCurrentStage(run,settlement,domains).ok)
            assert(settlement.state=='UPDATE_HISTORY' and replacements==1)
            assert(account.appliedOps['older:injuries'] and account.appliedOps['current:injuries'])
        ''')

    def test_missing_resource_domain_returns_failure_without_advancing(self):
        self.lua.execute('''
            settlement.state='GRANT_RESOURCES'
            local result=_SettlementLogic:ApplyCurrentStage(run,settlement,{characters=characters})
            assert(not result.ok and result.code=='LOAD_NOT_READY')
            assert(settlement.state=='GRANT_RESOURCES')
            assert(settlement.appliedStages.GRANT_RESOURCES==nil and #settlement.reportFacts==0)
        ''')

    def test_missing_history_rule_preserves_history_stage_and_replay_deletion_receipts(self):
        self.lua.execute('''
            settlement.state='UPDATE_HISTORY'
            assert(_RunHistoryComponent.ValidatePayload(history))
            local result=advanceHistory()
            assert(not result.ok and result.code=='CHARACTER_LIFECYCLE_RULE_MISSING')
            assert(settlement.state=='UPDATE_HISTORY' and settlement.appliedStages.UPDATE_HISTORY==nil)
            assert(historyWrites==0 and historyData.dataVersion==9 and historyData.nextSequence==8)
            assert(historyData.maxEntries==2 and historyData.entries.current==nil)
            assert(historyData.entries.old.reportFacts[1].code=='old-fact')
            assert(historyData.pendingReplayDeletes['previous-eviction'] and not historyData.pendingReplayDeletes['old-run'])
            assert(_RunHistoryComponent.ValidatePayload(history))
        ''')

    def test_history_rule_recovery_and_duplicate_preserve_bounded_records(self):
        self.lua.execute('''
            settlement.state='UPDATE_HISTORY'
            assert(not advanceHistory().ok)
            lifecycle={historyMaxEntries=2}
            assert(advanceHistory().ok and settlement.state=='COMPLETE')
            assert(settlement.appliedStages.UPDATE_HISTORY and historyWrites==1)
            assert(historyData.dataVersion==10 and historyData.nextSequence==9 and historyData.maxEntries==2)
            assert(historyData.entries.current.sequence==9 and historyData.entries.recent.sequence==8)
            assert(historyData.entries.old==nil and historyData.pendingReplayDeletes['old-run'])
            assert(historyData.pendingReplayDeletes['previous-eviction'] and _RunHistoryComponent.ValidatePayload(history))
            settlement.state='UPDATE_HISTORY'
            _CharacterLifecycleCatalogLogic.GetLifecycleRule=function()error('duplicate read current catalog')end
            assert(advanceHistory().ok and settlement.state=='COMPLETE' and historyWrites==1)
            assert(historyData.dataVersion==10 and historyData.nextSequence==9)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
