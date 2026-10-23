"""2026-10-20 supply rules: camping (WAIT), ambush and erasing traces each cost 4 supply, and a rival battle
gives the winner +50 and takes 20 from the loser instead of moving the loser's whole supply."""
import csv
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness
DATA = ROOT / 'RootDesk/MyDesk/Data/Catalogs'


def csv_rules(name):
    with (DATA / name).open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    column = 'value' if 'value' in rows[0] else 'integerValue'
    return {r['ruleId']: int(float(r[column])) for r in rows if r[column]}


class TacticalSupplyCostRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.lua.globals().rules = self.lua.table_from(csv_rules('ExplorationNumericRuleData.csv'))
        self.lua.globals().autoRules = self.lua.table_from(csv_rules('AutoExplorationScalarRuleData.csv'))
        self.lua.execute('''
            _ExplorationRuleCatalogLogic={GetInteger=function(_,key) assert(rules[key]~=nil,key) return rules[key] end}
            _AutoExplorationPolicyCatalogLogic={GetInteger=function(_,key) assert(autoRules[key]~=nil,key) return autoRules[key] end}
            _AsyncSnapshotLogic={CopyValue=function(_,v) return copy(v) end}
        ''')

    def test_catalog_values_are_required(self):
        rules = csv_rules('ExplorationNumericRuleData.csv')
        self.assertEqual(4, rules['MANUAL_TACTICAL_ACTION_SUPPLY_COST'])
        self.assertEqual(50, rules['MANUAL_RIVAL_WIN_SUPPLY_GAIN'])
        self.assertEqual(20, rules['MANUAL_RIVAL_LOSS_SUPPLY_LOSS'])
        loader = (ROOT / 'RootDesk/MyDesk/Exploration/Catalog/ExplorationRuleCatalogLoaderSupportLogic.mlua').read_text(
            encoding='utf-8')
        for key in ('MANUAL_TACTICAL_ACTION_SUPPLY_COST', 'MANUAL_RIVAL_WIN_SUPPLY_GAIN', 'MANUAL_RIVAL_LOSS_SUPPLY_LOSS'):
            self.assertIn('"' + key + '"', loader)

    def test_camp_ambush_and_erase_trace_spend_supply(self):
        self.h.load_class('ManualExplorationCommandDomainLogic', {'ExecuteApplyCommandAction'})
        self.lua.execute('''
            _DimensionalInvasionDomainLogic={IsEroded=function() return false end,ApplyFailureLoss=function() end}
            _ManualExplorationPartyDomainLogic={ApplyAmbush=function() return {ok=true} end,
                ApplyWaitRecovery=function() return {ok=true} end,EraseOwnTraces=function() end}
            _ExplorationResourceDeltaDomainLogic={SetSupply=function(_,p,v) assert(v>=0) p.supply=v end}
            for _,command in ipairs({'WAIT','AMBUSH','AMBUSH_DEFEND','REMOVE_TRACE'}) do
                for _,case in ipairs({{30,26},{3,0}}) do
                    local party={partyId='p',nodeId='N1',supply=case[1],trace=10}
                    local result=_ManualExplorationCommandDomainLogic:ExecuteApplyCommandAction(
                        {environment={},turn=1},party,command,'',100,'B')
                    assert(result==nil or result.ok~=false,command)
                    assert(party.supply==case[2],command..' supply='..tostring(party.supply))
                end
            end
        ''')

    def test_auto_camp_stops_before_the_retreat_reserve(self):
        self.h.load_class('AutoExplorationDecisionLogic', {'GetCampRecoveryDecision'})
        self.lua.execute('''
            _AutoExplorationPolicyCatalogLogic.NormalizeStrategyPlan=function(_,plan) return plan end
            _AutoExplorationPathfindingLogic={GetRemainingClosureTicks=function() return 100000 end}
            Environment={IsPublishedPlay=function() return true end}
            local function camp(supply)
                local party={partyId='p',nodeId='N1',supply=supply,averageMemberHpPercent=30,
                    strategyPlan={strategyId='TREASURE'},autoStrategyState={},pendingEncounter={kind='NONE'}}
                return _AutoExplorationDecisionLogic:GetCampRecoveryDecision({pendingBattleId=''},party)
            end
            local reserve=autoRules.SUPPLY_RETREAT_MARGIN+rules.MANUAL_TACTICAL_ACTION_SUPPLY_COST
            local ok=camp(reserve)
            assert(ok~=nil and ok.camp==true,'a squad that can pay still camps')
            assert(camp(reserve-1)==nil,'camping must not eat the retreat reserve')
        ''')

    def test_incomplete_fixed_supply_pair_fails_before_planning_and_preserves_saved_state(self):
        self.h.load_class('ManualExplorationRivalPlunderPolicyLogic')
        self.lua.execute('''
            local policy=_ManualExplorationRivalPlunderPolicyLogic
            for _,missing in ipairs({'winnerSupplyGain','loserSupplyLoss'}) do
                local saved={seed=3,rivalPlunderPolicy=policy:CreateRivalPlunderPolicy(),
                    rivalPlunderAppliedKeys={schemaVersion=2,previous=true},
                    parties={W={partyId='W',supply=40,maxSupply=150},L={partyId='L',supply=90}}}
                saved.rivalPlunderPolicy[missing]=nil
                saved=_HttpService:JSONDecode(_HttpService:JSONEncode(saved))
                local before=_HttpService:JSONEncode(saved)
                local checked=policy:EnsureRivalPlunderPolicy(saved)
                assert(not checked.ok and checked.code=='RIVAL_PLUNDER_POLICY_INVALID' and not checked.changed,missing)
                local callOk,result=pcall(function()
                    return policy:BuildRivalPlunderPlan(saved,saved.parties.W,saved.parties.L,'new-battle')
                end)
                assert(callOk and not result.ok and result.code=='RIVAL_PLUNDER_POLICY_INVALID',missing)
                assert(_HttpService:JSONEncode(saved)==before,'invalid policy must not replace balances or receipts')
                assert(policy:IsRivalPlunderApplied(saved,'previous'),'old receipt survives validation')
            end
            local legacy=policy:CreateRivalPlunderPolicy()
            legacy.winnerSupplyGain=nil;legacy.loserSupplyLoss=nil
            assert(policy:ValidateRivalPlunderPolicy(legacy).ok,'both absent remains a released policy')
            local zero=policy:CreateRivalPlunderPolicy()
            zero.winnerSupplyGain=0;zero.loserSupplyLoss=0
            assert(policy:ValidateRivalPlunderPolicy(zero).ok,'zero is a valid explicit amount')
        ''')

    def test_rival_plan_applies_fixed_gain_and_loss_and_replays_old_runs(self):
        self.h.load_class('ManualExplorationRivalPlunderPolicyLogic')
        self.h.load_class('ManualExplorationActivityDomainLogic', {'ApplyRivalPlunderPlan'})
        self.lua.execute('''
            local ids={'low_mana_stone'}
            _ManualRewardSummaryDomainLogic={GetOrderedResourceIds=function() return ids end,
                CreateRecoveredResources=function() return {schemaVersion=2,low_mana_stone=0} end}
            _DeterministicRandomLogic={WeightedIndexV1=function(_,_,_,w) for i,v in ipairs(w) do if v>0 then return i end end return 0 end}
            _TreasureChestDomainLogic={HasKey=function() return false end,CanReceiveKey=function() return true end}
            _ManualExplorationActivitySupportLogic={ValidateRivalPlunderTransfer=function() return {ok=true,orderedIds=ids} end}
            _ManualProgressionCargoSupportLogic={AddRecoveredItem=function() return {ok=true} end}
            _ExplorationResourceDeltaDomainLogic={SetSupply=function(_,p,v) assert(v>=0) p.supply=v end}
            local policy=_ManualExplorationRivalPlunderPolicyLogic
            local function parties(ws,wmax,ls)
                return {partyId='W',supply=ws,maxSupply=wmax,recoveredResources={schemaVersion=2,low_mana_stone=0}},
                    {partyId='L',supply=ls,recoveredResources={schemaVersion=2,low_mana_stone=2}}
            end
            local run={seed=3,rivalPlunderPolicy=policy:CreateRivalPlunderPolicy()}
            local w,l=parties(40,150,90)
            local plan=policy:BuildRivalPlunderPlan(run,w,l,'k1').plan
            local applied=_ManualExplorationActivityDomainLogic:ApplyRivalPlunderPlan(run,w,l,plan)
            assert(applied.ok and w.supply==90 and l.supply==70,'winner +50, loser -20')
            assert(applied.summary.winnerSupplyGain==50 and applied.summary.loserSupplyLoss==20)
            assert(w.recoveredResources.low_mana_stone==2,'carried items still go to the winner')
            -- A retry with the same key never pays twice.
            local again=_ManualExplorationActivityDomainLogic:ApplyRivalPlunderPlan(run,w,l,plan)
            assert(again.ok and again.duplicate and w.supply==90 and l.supply==70)
            -- Gains cap at max supply and losses stop at zero.
            w,l=parties(130,150,5)
            plan=policy:BuildRivalPlunderPlan(run,w,l,'k2').plan
            assert(_ManualExplorationActivityDomainLogic:ApplyRivalPlunderPlan(run,w,l,plan).ok)
            assert(w.supply==150 and l.supply==0)
            -- A tampered plan cannot overshoot the cap.
            w,l=parties(130,150,50)
            plan=policy:BuildRivalPlunderPlan(run,w,l,'k3').plan;plan.winnerSupplyGain=50
            assert(not _ManualExplorationActivityDomainLogic:ApplyRivalPlunderPlan(run,w,l,plan).ok)
            -- A run frozen before 2026-10-20 has no fixed amounts and keeps the whole-supply transfer.
            local old={seed=3,rivalPlunderPolicy=policy:CreateRivalPlunderPolicy()}
            old.rivalPlunderPolicy.winnerSupplyGain=nil;old.rivalPlunderPolicy.loserSupplyLoss=nil
            w,l=parties(40,150,90)
            plan=policy:BuildRivalPlunderPlan(old,w,l,'k4').plan
            assert(plan.winnerSupplyGain==nil and plan.supplyAmount==90)
            assert(_ManualExplorationActivityDomainLogic:ApplyRivalPlunderPlan(old,w,l,plan).ok)
            assert(w.supply==130 and l.supply==0)
            -- Malformed fixed amounts fail closed.
            local bad=policy:CreateRivalPlunderPolicy();bad.loserSupplyLoss=-1
            assert(not policy:ValidateRivalPlunderPolicy(bad).ok)
        ''')


    def test_node_loot_runs_move_no_cargo_but_keep_the_fixed_supply_pair(self):
        # 2026-10-23: a beaten expedition drops its cargo when it falls instead of being plundered.
        self.h.load_class('ManualExplorationRivalPlunderPolicyLogic')
        self.h.load_class('ManualExplorationActivityDomainLogic', {'ApplyRivalPlunderPlan'})
        self.lua.execute('''
            local ids={'low_mana_stone'}
            _ManualRewardSummaryDomainLogic={GetOrderedResourceIds=function() return ids end,
                CreateRecoveredResources=function() return {schemaVersion=2,low_mana_stone=0} end}
            _DeterministicRandomLogic={WeightedIndexV1=function(_,_,_,w) for i,v in ipairs(w) do if v>0 then return i end end return 0 end}
            _TreasureChestDomainLogic={HasKey=function() return true end,CanReceiveKey=function() return true end}
            _ManualExplorationActivitySupportLogic={ValidateRivalPlunderTransfer=function() return {ok=true,orderedIds=ids} end}
            _ManualProgressionCargoSupportLogic={AddRecoveredItem=function() return {ok=true} end,
                BuildRecoveredItemKey=function(_,row) return row.itemKey end}
            _ExplorationResourceDeltaDomainLogic={SetSupply=function(_,p,v) assert(v>=0) p.supply=v end}
            local policy=_ManualExplorationRivalPlunderPolicyLogic
            local run={seed=3,rivalPlunderPolicy=policy:CreateRivalPlunderPolicy(),nodeLootRuleVersion=1,
                carriedItemRuleVersion='manual-carried-items-v1'}
            local w={partyId='W',supply=40,maxSupply=150,recoveredResources={schemaVersion=2,low_mana_stone=0}}
            local l={partyId='L',supply=90,recoveredResources={schemaVersion=2,low_mana_stone=2},
                recoveredItems={schemaVersion=1,rows={{kind='MATERIAL',templateId='M1',itemKey='MATERIAL:M1',quantity=3}}}}
            local plan=policy:BuildRivalPlunderPlan(run,w,l,'k1').plan
            assert(plan.itemUnits==0 and plan.supplyAmount==0 and plan.treasureKey==false, 'no item, supply or key plunder')
            assert((plan.progressionItemUnits or 0)==0 and plan.progressionItems==nil)
            assert(_ManualExplorationActivityDomainLogic:ApplyRivalPlunderPlan(run,w,l,plan).ok)
            assert(w.supply==90 and l.supply==70, 'the fixed win/loss pair still applies')
            assert(w.recoveredResources.low_mana_stone==0 and l.recoveredResources.low_mana_stone==2)
        ''')

if __name__ == '__main__':
    unittest.main(verbosity=2)
