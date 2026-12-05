"""2026-10-17 dungeon rules: any carried injury retires on the next loss, escape ports are single-use
(no emergency escape), rival plunder takes every carried item, and light injuries no longer cut stats."""
import csv
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness
DATA = ROOT / 'RootDesk/MyDesk/Data/Catalogs'


def numeric_rules():
    with (DATA / 'ExplorationNumericRuleData.csv').open(encoding='utf-8-sig', newline='') as f:
        return {r['ruleId']: int(float(r['value'])) for r in csv.DictReader(f) if r['value']}


class InjuryRetirePortPlunderRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.lua.globals().rules = self.lua.table_from(numeric_rules())
        self.lua.execute('''
            _ExplorationRuleCatalogLogic={GetInteger=function(_,key) return rules[key] end}
            _FixedPointMathLogic={BasisPointsFull=function() return 10000 end}
            _AsyncSnapshotLogic={CopyValue=function(_,v) return copy(v) end}
        ''')

    def test_catalog_values(self):
        rules = numeric_rules()
        self.assertEqual(10000, rules['MANUAL_PLUNDER_ITEM_BP'])
        self.assertEqual(10000, rules['MANUAL_PLUNDER_SUPPLY_BP'])
        with (DATA / 'CharacterLifecycleRuleData.csv').open(encoding='utf-8-sig', newline='') as f:
            row = next(csv.DictReader(f))
        self.assertEqual('10000', row['lightInjuryPowerBp'])
        self.assertLessEqual(int(row['heavyInjuryPowerBp']), int(row['lightInjuryPowerBp']))

    def test_any_carried_injury_retires_only_under_the_new_frozen_policy(self):
        self.h.load_class('ExplorationCombatDefeatDomainLogic')
        self.lua.execute('''
            _CharacterLifecycleCatalogLogic={GetLifecycleRule=function() return {} end,
                GetInjuryOutcome=function() return {} end}
            _ExplorationPartyHpDomainLogic={BuildMemberHpFloorPlan=function() return {ok=true,commitPlan={}} end}
            _DeterministicRandomLogic={HashV1=function() return 9999 end}
            _AutoExplorationPathfindingLogic={
                ChooseDefeatRetreatNode=function() return {nodeId='prev',viaNodeId=''} end,
                ChooseVacantRetreatNeighbor=function() return {nodeId='prev'} end,
                ChooseBossRetreatNode=function() return {nodeId='prev'} end}
            local domain=_ExplorationCombatDefeatDomainLogic
            local policy=domain:CreateCombatDefeatPolicy()
            assert(policy.retireOnAnyInjury==true)
            assert(domain:ValidateCombatDefeatPolicy(policy).ok)
            local function party(severity)
                return {partyId='p',nodeId='battle',lastNodeId='prev',
                    snapshots={{characterId='A',injurySeverity=severity,stats={}},
                        {characterId='B',injurySeverity='NONE',stats={}}}}
            end
            local run={seed=1}
            local light=domain:BuildRegularCombatInjuryPlan(run,party('LIGHT'),'k1','MONSTER','MONSTER_DEFEAT',nil,policy)
            assert(light.ok and light.plan.routed==true,'a LIGHT member must retire the squad')
            assert(light.plan.newHeavyCharacterIds[1]=='A','the light injury still worsens to HEAVY')
            assert(light.plan.destinationNodeId=='battle')
            local heavy=domain:BuildRegularCombatInjuryPlan(run,party('HEAVY'),'k2','RIVAL','RIVAL_DEFEAT',nil,policy)
            assert(heavy.ok and heavy.plan.routed==true)
            local clean=domain:BuildRegularCombatInjuryPlan(run,party('NONE'),'k3','MONSTER','MONSTER_DEFEAT',nil,policy)
            assert(clean.ok and clean.plan.routed==false and clean.plan.destinationNodeId=='prev')
            -- A v3 run frozen before the rule keeps retiring on HEAVY only.
            local legacy=copy(policy); legacy.retireOnAnyInjury=nil
            assert(domain:ValidateCombatDefeatPolicy(legacy).ok)
            local old=domain:BuildRegularCombatInjuryPlan(run,party('LIGHT'),'k4','MONSTER','MONSTER_DEFEAT',nil,legacy)
            assert(old.ok and old.plan.routed==false and old.plan.newHeavyCharacterIds[1]=='A')
            local bad=copy(policy); bad.retireOnAnyInjury='yes'
            assert(not domain:ValidateCombatDefeatPolicy(bad).ok)
            -- Failed exits keep only the bag's top-left cell (settlement covers the cargo itself).
            assert(policy.failureCargoMode=='TOP_SLOT')
            local badCargo=copy(policy); badCargo.failureCargoMode='ALL'
            assert(not domain:ValidateCombatDefeatPolicy(badCargo).ok)
        ''')

    def test_used_port_rejects_every_exit_command(self):
        self.h.load_class('ManualExplorationCommandDomainLogic', {'GetCommandAllowList',
            'ValidateApplyCommandPreconditions', 'ResolvePendingActivityGateCode', 'Failure'})
        self.lua.execute('''
            _ManualExplorationRunDomainLogic={EnsureGraphSchema=function() return true end}
            _ManualExplorationPartyDomainLogic={EnsureDiscoveredNodeTypes=function() end}
            _ExplorationRunQueryLogic={GetNodeForRun=function(_,_,id) return {nodeId=id,nodeType='PORT'} end,
                GetBossNodeId=function() return 'B' end}
            _DimensionalInvasionDomainLogic={IsEroded=function() return false end}
            _ManualExplorationEnvironmentDomainLogic={GetPortClockState=function() return {opened=true} end}
            local domain=_ManualExplorationCommandDomainLogic
            local function run(used)
                return {playerPartyId='p',parties={p={partyId='p',state='ACTIVE',nodeId='P1'}},
                    environment={portsUsed={schemaVersion=1,P1=used}}}
            end
            local function code(r,command)
                local result=domain:ValidateApplyCommandPreconditions(r,'p',command,'',1,'','')
                return result.ok and 'OK' or result.failure.code
            end
            assert(code(run(true),'EMERGENCY_ESCAPE')=='PORT_ALREADY_USED')
            assert(code(run(true),'OPEN_REST_PORTS')=='PORT_ALREADY_USED')
            assert(code(run(nil),'EMERGENCY_ESCAPE')=='PORT_STILL_AVAILABLE')
            assert(code(run(nil),'OPEN_REST_PORTS')=='OK')
        ''')

    def test_ai_skips_spent_ports_and_treats_light_injury_as_retire_pressure(self):
        self.h.load_class('AutoExplorationPathfindingLogic', {'GetKnownEscapeNodes',
            'GetDiscoveredBossNodeId', 'HasHeavyInjury'})
        self.lua.execute('''
            _ExplorationRunQueryLogic={GetNodeForRun=function(_,_,id)
                return ({P1={nodeType='PORT'},P2={nodeType='PORT'},R={nodeType='REST'}})[id] end}
            _AutoExplorationPolicyCatalogLogic={GetInteger=function() return 0 end}
            local path=_AutoExplorationPathfindingLogic
            local run={elapsedTicks=500,turn=0,environment={portClockVersion=2,portOpenTick=100,
                portsUsed={schemaVersion=1,P1=true}}}
            local party={partyId='p',nodeId='R',knownPortNodes={P1=true,P2=true}}
            local exits=path:GetKnownEscapeNodes(run,party,false)
            assert(#exits==1 and exits[1].nodeId=='P2' and exits[1].usable==true and exits[1].exitKind=='FORMAL_PORT')
            local withRest=path:GetKnownEscapeNodes(run,party,true)
            assert(#withRest==2)
            for _,exit in ipairs(withRest) do
                assert(exit.exitKind~='EMERGENCY_ESCAPE')
                if exit.nodeId=='P1' then assert(exit.usable==false and exit.restOnly==true) end
            end
            assert(path:HasHeavyInjury({snapshots={{injurySeverity='LIGHT'}}})==true)
            assert(path:HasHeavyInjury({snapshots={{injurySeverity='HEAVY'}}})==true)
            assert(path:HasHeavyInjury({snapshots={{injurySeverity='NONE'}}})==false)
        ''')

    def test_rival_plunder_takes_every_carried_item_under_the_new_policy(self):
        self.h.load_class('ManualExplorationRivalPlunderPolicyLogic')
        self.lua.execute('''
            local ids={'low_mana_stone','mid_mana_stone'}
            _ManualRewardSummaryDomainLogic={GetOrderedResourceIds=function() return ids end,
                CreateRecoveredResources=function() return {low_mana_stone=0,mid_mana_stone=0} end}
            _DeterministicRandomLogic={WeightedIndexV1=function(_,_,_,weights)
                for i,w in ipairs(weights) do if w>0 then return i end end return 0 end}
            _TreasureChestDomainLogic={HasKey=function() return false end,CanReceiveKey=function() return true end}
            local plunder=_ManualExplorationRivalPlunderPolicyLogic
            local run={seed=7,rivalPlunderPolicy=plunder:CreateRivalPlunderPolicy()}
            assert(run.rivalPlunderPolicy.itemBp==10000)
            local winner={partyId='W',supply=0,maxSupply=100,recoveredResources={}}
            local loser={partyId='L',supply=17,recoveredResources={low_mana_stone=3,mid_mana_stone=2}}
            local built=plunder:BuildRivalPlunderPlan(run,winner,loser,'battle')
            -- 2026-10-20: supply is no longer transferred; the winner gains 50 and the loser loses 20 (clamped).
            assert(built.ok and built.plan.itemUnits==5 and built.plan.supplyAmount==0)
            assert(built.plan.winnerSupplyGain==50 and built.plan.loserSupplyLoss==17)
            assert(built.plan.resources.low_mana_stone==3 and built.plan.resources.mid_mana_stone==2)
            -- A run frozen with the old 50% policy keeps it.
            run.rivalPlunderPolicy.itemBp=5000
            built=plunder:BuildRivalPlunderPlan(run,winner,loser,'battle')
            assert(built.ok and built.plan.itemUnits==2)
            -- A run frozen before the fixed amounts keeps moving the loser's supply to the winner.
            run.rivalPlunderPolicy.winnerSupplyGain=nil;run.rivalPlunderPolicy.loserSupplyLoss=nil
            assert(plunder:ValidateRivalPlunderPolicy(run.rivalPlunderPolicy).ok)
            built=plunder:BuildRivalPlunderPlan(run,winner,loser,'battle')
            assert(built.ok and built.plan.supplyAmount==17 and built.plan.winnerSupplyGain==nil)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
