"""Rows 61/62: authored frozen-policy and ledger refusal before migration publication."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class FrozenRunPolicyLoadRows(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        for name in ('PlayerRunStateComponent', 'ExplorationCombatDefeatDomainLogic',
                     'ManualExplorationRivalPlunderPolicyLogic'):
            self.h.load_class(name)
        self.lua.execute('''
            _ContentBuildCatalogLogic={IsSupportedStoredPatchPolicy=function(_,id)return id=='' or id=='known' end}
            _DataStorageService=setmetatable({},{__index=function()error('frozen policy IO')end})
            policy_component=_PlayerRunStateComponent
            policy_component.Entity={GetComponent=function()return nil end}
            function policy_source()
                return {schemaVersion=1,dataVersion=9,version=7,state='ACTIVE',ownerProfileCode='fixture',
                    run={schemaVersion=1,runId='held-run',version=7,ownerProfileCode='fixture',state='ACTIVE',
                        settlement={cargo={schemaVersion=1,receipt='retain'}},
                        manual={playerPartyId='p',parties={p={partyId='p',combatDefeatCount=1}},
                            combatDefeatPolicy=_ExplorationCombatDefeatDomainLogic:CreateLegacyCombatDefeatPolicy(),
                            processedCombatDefeatKeys={schemaVersion=1,paid={receipt='retained'}},
                            pendingInjuryCauses={schemaVersion=1},decisionTrace={},
                            rivalPlunderAppliedKeys={schemaVersion=1,retained=true},
                            rivalPlunderPolicy={schemaVersion=1,algorithm='manual-rival-plunder-v1',
                                bpFull=10000,supplyBp=1000,itemBp=1000}}}}
            end
            function policy_refused(data,code)
                local raw=_HttpService:JSONEncode(data)
                -- Native-load input; hydration's live simulation restore is outside this refusal boundary.
                policy_component.PayloadJson=raw;policy_component.CachedJson='';policy_component.CachedData=nil
                local result=policy_component:MigrateToCurrent()
                assert(not result.ok and result.code==code,tostring(result.code))
                assert(policy_component.PayloadJson==raw,'failed frozen policy migration published a changed draft')
            end
        ''')

    def test_row_61_unknown_patch_and_frozen_policy_never_use_current_catalog_defaults(self):
        self.lua.execute('''
            for _,patch in ipairs({false,17,'unreleased'})do
                local data=policy_source();data.run.manual.patchPolicyId=patch
                policy_refused(data,'UNSUPPORTED_PATCH_POLICY')
            end
            for _,field in ipairs({'schemaVersion','algorithm','retainedRewardBp','recoveryHpBp'})do
                local data=policy_source()
                data.run.manual.combatDefeatPolicy[field]=field=='algorithm' and 'future' or -1
                policy_refused(data,'COMBAT_DEFEAT_POLICY_INVALID')
            end
            for _,field in ipairs({'schemaVersion','algorithm','supplyBp','itemBp'})do
                local data=policy_source()
                data.run.manual.rivalPlunderPolicy[field]=field=='algorithm' and 'future' or -1
                policy_refused(data,'RIVAL_PLUNDER_POLICY_INVALID')
            end
        ''')

    def test_row_62_invalid_defeat_ledgers_and_plunder_references_keep_saved_evidence(self):
        self.lua.execute('''
            local codes={processedCombatDefeatKeys='COMBAT_DEFEAT_LEDGER_INVALID',
                pendingInjuryCauses='COMBAT_DEFEAT_INJURY_LEDGER_INVALID',decisionTrace='COMBAT_DEFEAT_TRACE_INVALID'}
            for field,code in pairs(codes)do
                local data=policy_source();data.run.manual[field]='retained-invalid'
                policy_refused(data,code)
            end
            local run={parties={one={partyId='one'}},turn=1,elapsedTicks=2}
            local original=_HttpService:JSONEncode(run)
            for _,pending in ipairs({false,{attackerPartyId='one',defenderPartyId='missing'}})do
                local result=_ManualExplorationRivalPlunderPolicyLogic:EnsureRivalPlunderBattleKey(run,pending)
                assert(not result.ok and (result.code=='RIVAL_PLUNDER_BATTLE_INVALID'
                    or result.code=='RIVAL_PLUNDER_PARTY_MISSING'))
                assert(_HttpService:JSONEncode(run)==original)
            end
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
