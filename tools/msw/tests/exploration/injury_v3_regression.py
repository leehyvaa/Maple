"""Authored defeat and settlement methods; HP/movement and entropy are isolated ports."""
from pathlib import Path
import csv
import sys
import unittest
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw'))
from mlua_test_harness import create_harness

class InjuryV3Regression(unittest.TestCase):
    def setUp(self):
        self.h=create_harness()
        for name in ('ExplorationCombatDefeatDomainLogic', 'SettlementRewardSupportLogic'):
            self.h.load_class(name)
        self.lua=self.h.lua
        def rows(name):
            with (ROOT/'RootDesk/MyDesk/Data/Catalogs'/name).open(encoding='utf-8-sig') as f:
                return list(csv.DictReader(f))
        g=self.lua.globals()
        g.injuryRows=self.lua.table_from({r['cause']:{'injuryRiskBp':int(r['injuryRiskBp']), 'severeChanceBp':int(r['severeChanceBp'])}
                                        for r in rows('InjuryOutcomeData.csv')},recursive=True)
        g.rules=self.lua.table_from({r['ruleId']:float(r['value']) for r in rows('ExplorationNumericRuleData.csv') if r['value']})
        lifecycle = rows('CharacterLifecycleRuleData.csv')[0]
        g.lifecycleRule = self.lua.table_from({key:int(lifecycle[key])
            for key in ('exhaustionTriggerCount', 'exhaustionBonusBp')})
        self.lua.execute("""
            _CharacterLifecycleCatalogLogic={GetLifecycleRule=function() return lifecycleRule end,
                GetInjuryOutcome=function(self,cause) return injuryRows[cause] end}
            _ExplorationRuleCatalogLogic={GetInteger=function(self,key) return rules[key] end}
            _FixedPointMathLogic={BasisPointsFull=function() return 10000 end}
            _ExplorationPartyHpDomainLogic={BuildMemberHpFloorPlan=function() return {ok=true,commitPlan={}} end,
                CommitPartyHpPlan=function() return {ok=true} end}
            _AutoExplorationPathfindingLogic={ChooseVacantRetreatNeighbor=function() return {nodeId='prev'} end,
                ChooseBossRetreatNode=function() return {nodeId='prev'} end,
                ChooseDefeatRetreatNode=function() return {nodeId='prev',viaNodeId=''} end}
            _AutoExplorationPartyIdentityLogic={TreatAsPlayerParty=function(self,run,party) return party.partyId==run.playerPartyId end}
            _ManualExplorationPartyDomainLogic={ApplyForcedRoutExit=function(self,run,party) party.state='ROUTED';return {ok=true} end,
                AfterPartyRelocated=function(self,run,party,node) party.nodeId=node end}
            _AsyncSnapshotLogic={CopyValue=function(self,value) return copy(value) end}
            _DeterministicRandomLogic={HashV1=function() return forcedRoll or 0 end}
            domain=_ExplorationCombatDefeatDomainLogic
            function fixture(severity,player)
                party={partyId=player==false and 'npc' or 'p',nodeId='battle',lastNodeId='prev',
                    snapshots={{characterId='hero',injurySeverity=severity,stats={vit=10,luck=10}}}}
                run={seed=1,playerPartyId='p',parties={[party.partyId]=party},combatDefeatPolicy=domain:CreateCombatDefeatPolicy()}
            end
            function lose(key)
                return domain:ApplyRegularCombatDefeat(run,party,key,'MONSTER','MONSTER_DEFEAT',{})
            end
            _SettlementRewardPolicyLogic={Contains=function(self,ids,id)
                for _,value in ipairs(ids or {}) do if value==id then return true end end return false end,
                AddFact=function() end, GetExplorationParty=function() return {snapshots={}} end,
                GetInjuryCauses=function() return {'NONE'} end}
            _CharacterPersistencePolicyLogic={NormalizeOperationLedger=function() end,
                HasOperation=function(self,data,id) return data.applied==id end,
                MarkOperation=function(self,data,id) data.applied=id end}
            _SettlementRewardSupportLogic.GetFrozenInjuryOutcomeRows=function() return {} end
        """)

    def test_exact_unresisted_distribution_and_resistance(self):
        self.lua.execute("""
            fixture('NONE')
            local totals={NONE=0,LIGHT=0,HEAVY=0}
            for roll=0,9999 do
                forcedRoll=roll
                local result=domain:BuildRegularCombatInjuryPlan(run,party,'one','MONSTER','MONSTER_DEFEAT',{},run.combatDefeatPolicy)
                assert(result.ok and not result.plan.routed)
                local kind=#result.plan.newHeavyCharacterIds>0 and 'HEAVY' or (#result.plan.newLightCharacterIds>0 and 'LIGHT' or 'NONE')
                totals[kind]=totals[kind]+1
            end
            assert(totals.LIGHT==3500 and totals.HEAVY==1500 and totals.NONE==5000)
            party.snapshots[1].injuryResistBp=6000; forcedRoll=3200
            local result=domain:BuildRegularCombatInjuryPlan(run,party,'one','MONSTER','MONSTER_DEFEAT',{},run.combatDefeatPolicy)
            assert(result.ok and #result.plan.newHeavyCharacterIds==0 and #result.plan.newLightCharacterIds==0)
        """)

    def test_light_escalates_heavy_only_next_defeat_routes_and_duplicate_is_stable(self):
        # 2026-10-17: the current policy retires on any carried injury, so a LIGHT member's loss routes at once.
        # A v3 policy frozen before that (retireOnAnyInjury absent) keeps the old HEAVY-only gate.
        self.lua.execute("""
            for _,player in ipairs({true,false}) do
                fixture('LIGHT',player);forcedRoll=9999
                local first=lose('one');assert(first.ok and first.outcome.routed)
                assert(party.snapshots[1].injurySeverity=='HEAVY')
                local duplicate=lose('one');assert(duplicate.ok and duplicate.duplicate)
                fixture('LIGHT',player);run.combatDefeatPolicy.retireOnAnyInjury=nil;forcedRoll=9999
                first=lose('one');assert(first.ok and not first.outcome.routed)
                assert(party.snapshots[1].injurySeverity=='HEAVY')
                duplicate=lose('one');assert(duplicate.ok and duplicate.duplicate and party.state~='ROUTED')
                local second=lose('two');assert(second.ok and second.outcome.routed)
            end
            fixture('NONE');forcedRoll=0
            assert(lose('first').ok and party.snapshots[1].injurySeverity=='HEAVY' and party.state~='ROUTED')
        """)

    def test_exhaustion_risk_uses_frozen_inputs_before_resistance_for_both_sides(self):
        self.lua.execute("""
            for _,player in ipairs({true,false}) do
                fixture('NONE',player)
                local policy=run.combatDefeatPolicy
                assert(policy.exhaustionTriggerCount==2 and policy.exhaustionBonusBp==1000)
                party.exhaustionCount=1;forcedRoll=5500
                local healthy=domain:BuildRegularCombatInjuryPlan(run,party,'one','MONSTER','MONSTER_DEFEAT',{},policy)
                assert(healthy.ok and healthy.plan.riskRows[1].finalRiskBp==5000)
                assert(#healthy.plan.newLightCharacterIds==0 and #healthy.plan.newHeavyCharacterIds==0)
                party.exhaustionCount=2
                local exhausted=domain:BuildRegularCombatInjuryPlan(run,party,'one','MONSTER','MONSTER_DEFEAT',{},policy)
                assert(exhausted.ok and exhausted.plan.riskRows[1].finalRiskBp==6000)
                assert(#exhausted.plan.newLightCharacterIds==1 and #exhausted.plan.newHeavyCharacterIds==0)
                party.snapshots[1].injuryResistBp=2000
                local resisted=domain:BuildRegularCombatInjuryPlan(run,party,'one','MONSTER','MONSTER_DEFEAT',{},policy)
                assert(resisted.ok and resisted.plan.riskRows[1].finalRiskBp==4800)
                assert(policy.baseRiskBp.MONSTER_DEFEAT==5000)
                party.snapshots[1].injuryResistBp=0
                local serialized=copy(policy)
                lifecycleRule.exhaustionBonusBp=3000
                local frozen=domain:BuildRegularCombatInjuryPlan(run,party,'one','MONSTER','MONSTER_DEFEAT',{},serialized)
                assert(frozen.ok and frozen.plan.riskRows[1].finalRiskBp==6000)
                lifecycleRule.exhaustionBonusBp=1000
                for kind,cause in pairs({RIVAL='RIVAL_DEFEAT',MONSTER='MONSTER_DEFEAT',BOSS='BOSS_FAILURE',
                    HIDDEN_BOSS='HIDDEN_BOSS_FAILURE',DIMENSIONAL_BOSS='DIMENSIONAL_BOSS_FAILURE'}) do
                    local all=domain:BuildRegularCombatInjuryPlan(run,party,'one',kind,cause,{},policy)
                    assert(all.ok and all.plan.riskRows[1].finalRiskBp==6000)
                end
                policy.baseRiskBp.MONSTER_DEFEAT=9500
                local capped=domain:BuildRegularCombatInjuryPlan(run,party,'one','MONSTER','MONSTER_DEFEAT',{},policy)
                assert(capped.ok and capped.plan.riskRows[1].finalRiskBp==10000)
                policy.baseRiskBp.MONSTER_DEFEAT=5000
                assert(lose('exhausted').ok)
                local retry=lose('exhausted')
                assert(retry.ok and retry.duplicate)
            end
        """)

    def test_existing_frozen_policies_keep_risks_and_partial_exhaustion_inputs_fail_closed(self):
        self.lua.execute("""
            fixture('NONE');party.exhaustionCount=2;forcedRoll=5500
            local policy=run.combatDefeatPolicy
            policy.exhaustionTriggerCount=nil;policy.exhaustionBonusBp=nil
            assert(domain:ValidateCombatDefeatPolicy(policy).ok)
            local old=domain:BuildRegularCombatInjuryPlan(run,party,'one','MONSTER','MONSTER_DEFEAT',{},policy)
            assert(old.ok and old.plan.riskRows[1].finalRiskBp==5000)
            policy.exhaustionTriggerCount=2
            assert(not domain:ValidateCombatDefeatPolicy(policy).ok)
            policy.exhaustionBonusBp=10001
            assert(not domain:ValidateCombatDefeatPolicy(policy).ok)
            policy.exhaustionBonusBp=1000;policy.exhaustionTriggerCount=math.huge
            assert(not domain:ValidateCombatDefeatPolicy(policy).ok)
            policy.exhaustionTriggerCount=2
            policy.schemaVersion=2;policy.algorithm='player-combat-injury-v2';policy.severeChanceBp=nil
            assert(domain:ValidateCombatDefeatPolicy(policy).ok)
            local v2=domain:BuildRegularCombatInjuryPlan(run,party,'one','MONSTER','MONSTER_DEFEAT',{},policy)
            assert(v2.ok and v2.plan.riskRows[1].finalRiskBp==5000)
        """)

    def test_v2_frozen_rules_and_future_rejection(self):
        self.lua.execute("""
            fixture('LIGHT')
            run.combatDefeatPolicy.schemaVersion=2;run.combatDefeatPolicy.algorithm='player-combat-injury-v2'
            run.combatDefeatPolicy.severeChanceBp=nil
            assert(lose('legacy').outcome.routed)
            fixture('NONE');run.combatDefeatPolicy.schemaVersion=4
            assert(not domain:ValidateCombatDefeatPolicy(run.combatDefeatPolicy).ok)
        """)

    def test_old_v2_dimensional_loss_backfill_preserves_frozen_risks(self):
        self.lua.execute("""
            fixture('NONE')
            local policy=run.combatDefeatPolicy
            policy.schemaVersion=2;policy.algorithm='player-combat-injury-v2'
            policy.severeChanceBp=nil;policy.baseRiskBp.DIMENSIONAL_BOSS_FAILURE=nil
            policy.baseRiskBp.MONSTER_DEFEAT=2300;policy.baseRiskBp.BOSS_FAILURE=4700
            local migrated=domain:MigrateLegacyCombatDefeatState({},run)
            assert(migrated.ok and migrated.changed)
            assert(policy.baseRiskBp.DIMENSIONAL_BOSS_FAILURE==5000)
            assert(policy.baseRiskBp.MONSTER_DEFEAT==2300 and policy.baseRiskBp.BOSS_FAILURE==4700)
            assert(domain:MigrateLegacyCombatDefeatState({},run).changed==false)
            forcedRoll=0
            local loss=domain:ApplyRegularCombatDefeat(run,party,'dimensional-loss',
                'DIMENSIONAL_BOSS','DIMENSIONAL_BOSS_FAILURE',{})
            assert(loss.ok and not loss.outcome.routed and loss.outcome.injuryCause=='DIMENSIONAL_BOSS_FAILURE')
            assert(party.snapshots[1].injurySeverity=='LIGHT')
            assert(run.processedCombatDefeatKeys['dimensional-loss']~=nil)
            assert(run.resolvedCombatInjuries['dimensional-loss:hero']~=nil and #run.decisionTrace==1)
            local receipt=run.processedCombatDefeatKeys['dimensional-loss']
            local retry=domain:ApplyRegularCombatDefeat(run,party,'dimensional-loss',
                'DIMENSIONAL_BOSS','DIMENSIONAL_BOSS_FAILURE',{})
            assert(retry.ok and retry.duplicate and retry.outcome==receipt)
            assert(run.processedCombatDefeatKeys['dimensional-loss']==receipt)
            assert(party.snapshots[1].injurySeverity=='LIGHT' and party.state=='ACTIVE')
            assert(#run.decisionTrace==1 and run.resolvedCombatInjuries['dimensional-loss:hero']~=nil)
            fixture('NONE')
            policy=run.combatDefeatPolicy
            policy.schemaVersion=2;policy.algorithm='player-combat-injury-v2'
            policy.severeChanceBp=nil;policy.baseRiskBp.DIMENSIONAL_BOSS_FAILURE=3700
            assert(domain:MigrateLegacyCombatDefeatState({},run).ok)
            assert(policy.baseRiskBp.DIMENSIONAL_BOSS_FAILURE==3700)
            fixture('NONE')
            run.combatDefeatPolicy.baseRiskBp.DIMENSIONAL_BOSS_FAILURE=nil
            local rejected=domain:MigrateLegacyCombatDefeatState({},run)
            assert(not rejected.ok and rejected.code=='COMBAT_DEFEAT_POLICY_INVALID')
            assert(run.combatDefeatPolicy.baseRiskBp.DIMENSIONAL_BOSS_FAILURE==nil)
            assert(run.processedCombatDefeatKeys==nil)
        """)

    def test_every_combat_cause_uses_the_same_heavy_gate(self):
        self.lua.execute("""
            for kind,cause in pairs({RIVAL='RIVAL_DEFEAT',MONSTER='MONSTER_DEFEAT',BOSS='BOSS_FAILURE',
                HIDDEN_BOSS='HIDDEN_BOSS_FAILURE',DIMENSIONAL_BOSS='DIMENSIONAL_BOSS_FAILURE'}) do
                fixture('LIGHT')
                local now=domain:ApplyRegularCombatDefeat(run,party,'now',kind,cause,{})
                assert(now.ok and now.outcome.routed and party.snapshots[1].injurySeverity=='HEAVY')
                fixture('LIGHT');run.combatDefeatPolicy.retireOnAnyInjury=nil
                local first=domain:ApplyRegularCombatDefeat(run,party,'first',kind,cause,{})
                assert(first.ok and not first.outcome.routed and party.snapshots[1].injurySeverity=='HEAVY')
                local second=domain:ApplyRegularCombatDefeat(run,party,'second',kind,cause,{})
                assert(second.ok and second.outcome.routed)
            end
        """)

    def test_manual_and_auto_settlement_preserve_heavy_clear_light_no_reroll(self):
        self.lua.execute("""
            for _,mode in ipairs({'manual','auto'}) do
                fixture('LIGHT');assert(lose('one').ok)
                local simulation=run
                run={memberIds={'hero','light'},rewardMode='STANDARD',seed=1}
                if mode=='manual' then run.manual=simulation else run.autoSimulation={run=simulation} end
                simulation.resolvedCombatInjuries.extra={characterId='hero',severity='LIGHT',cause='MONSTER_DEFEAT'}
                local data={dataVersion=1,characters={{characterId='hero',injury={severity='NONE'}},
                    {characterId='light',injury={severity='LIGHT'}}}}
                local characters={CreateWorkingCopy=function() return copy(data) end,ReplaceData=function(self,value) data=value end}
                _CharacterLifecycleCatalogLogic.GetLifecycleRule=function() return {exhaustionTriggerCount=1,vitBaseline=10,
                    vitResistanceCapBp=4000,vitPointResistanceBp=200,totalResistanceCapBp=6000} end
                local filtered=_SettlementRewardSupportLogic:FilterLegacyInjuryCauses(run,{'MONSTER_DEFEAT','BOSS_FAILURE','HIDDEN_BOSS_FAILURE','DIMENSIONAL_BOSS_FAILURE'})
                assert(#filtered==1 and filtered[1]=='NONE')
                _SettlementRewardSupportLogic:SupportApplyInjuries(run,{settlementId='settle'},characters)
                assert(data.characters[1].injury.severity=='HEAVY')
                assert(data.characters[2].injury.severity=='NONE')
                _SettlementRewardSupportLogic:SupportApplyInjuries(run,{settlementId='settle'},characters)
                assert(data.dataVersion==2)
            end
        """)

if __name__=='__main__': unittest.main(verbosity=2)
