"""Resolved injury facts must survive storage representations without hash iteration differences."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/"tools/msw"))
from mlua_test_harness import create_harness
h=create_harness()
h.load_class("SettlementRewardPolicyLogic")
h.load_class("SettlementRewardSupportLogic")
h.lua.execute("""
 local rows={
   a={characterId='C1',severity='LIGHT',cause='MONSTER_DEFEAT'},
   z={characterId='C1',severity='HEAVY',cause='RIVAL_DEFEAT'},
   c={characterId='C2',severity='LIGHT',cause='MONSTER_DEFEAT'}}
 local first=nil
 for _,order in ipairs({{'a','z','c'},{'c','z','a'},{'z','a','c'}}) do
   local injuries={}
   for _,key in ipairs(order) do injuries[key]=copy(rows[key]) end
   local run={memberIds={'C1','C2'},manual={resolvedCombatInjuries=injuries}}
   local data={characters={{characterId='C1',injury={severity='NONE'}},{characterId='C2',injury={severity='NONE'}}}}
   local settlement={reportFacts={}}
   assert(_SettlementRewardSupportLogic:SupportApplyResolvedCombatInjuries(run,data,settlement)==3)
   assert(data.characters[1].injury.severity=='HEAVY' and data.characters[2].injury.severity=='LIGHT')
   local raw=_HttpService:JSONEncode(settlement.reportFacts)
   if first==nil then first=raw else assert(raw==first) end
   assert(_SettlementRewardSupportLogic:SupportApplyResolvedCombatInjuries(run,data,settlement)==0)
   assert(_HttpService:JSONEncode(settlement.reportFacts)==first)
 end
""")

# Actual defeat/cure producers, cause selection, settlement and character operation receipts.
# Catalog reads and entropy/HP/navigation/component replacement are isolated host ports.
import csv
for name in ('ExplorationCombatDefeatDomainLogic', 'DungeonEventLogic', 'CharacterPersistencePolicyLogic'):
    h.load_class(name)
h.load_class('ManualExplorationPartyDomainLogic', {'ApplyForcedRoutExit'})
data_dir = ROOT / 'RootDesk/MyDesk/Data/Catalogs'
def catalog_rows(name):
    with (data_dir / name).open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))
injury_rows = [{'cause':row['cause'], 'injuryRiskBp':int(row['injuryRiskBp']),
                'severeChanceBp':int(row['severeChanceBp'])}
               for row in catalog_rows('InjuryOutcomeData.csv') if row['enabled']=='true']
lifecycle = next(row for row in catalog_rows('CharacterLifecycleRuleData.csv') if row['enabled']=='true')
h.lua.globals().injuryExitRows = h.lua.table_from(injury_rows, recursive=True)
h.lua.globals().injuryExitLifecycle = h.lua.table_from({key:int(value) for key,value in lifecycle.items()
    if key not in ('ruleSetId','enabled')})
h.lua.globals().injuryExitNumeric = h.lua.table_from({row['ruleId']:float(row['value'])
    for row in catalog_rows('ExplorationNumericRuleData.csv') if row['value']})
h.lua.execute("""
 _CharacterLifecycleCatalogLogic={
   GetLifecycleRule=function() return injuryExitLifecycle end,
   GetProbabilityScale=function() return injuryExitLifecycle.probabilityScale end,
   GetOrderedInjuryOutcomeRules=function() return injuryExitRows end,
   GetOrderedInjuryCauses=function()
     local causes={} for _,row in ipairs(injuryExitRows) do table.insert(causes,row.cause) end return causes
   end,
   GetInjuryOutcome=function(_,cause)
     for _,row in ipairs(injuryExitRows) do if row.cause==cause then return row end end
   end}
 _ExplorationRuleCatalogLogic={GetInteger=function(_,key) return injuryExitNumeric[key] end}
 _FixedPointMathLogic={BasisPointsFull=function() return 10000 end}
 _CharacterPersistencePolicyLogic.GetOperationLimit=function() return 100 end
 _DeterministicRandomLogic={HashV1=function() return combatExitRoll end,
   LegacySettlementInjuryRollV1=function() return 0 end,
   LegacySettlementSevereSaltV1=function(_,salt) return salt+100 end,
   LegacySettlementMultiCauseSaltV1=function(_,index,causeIndex) return index+causeIndex*100 end}
 _AsyncSnapshotLogic={CopyValue=function(_,value) return copy(value) end}
 _ExplorationPartyHpDomainLogic={BuildMemberHpFloorPlan=function() return {ok=true,commitPlan={}} end,
   CommitPartyHpPlan=function() return {ok=true} end,
   ApplyPartyFullRecoveryHp=function() return {ok=true} end}
 _DungeonExplorationRulesLogic={ApplyPartyHpDeltaBp=function() return {ok=true} end}
 _AutoExplorationPathfindingLogic={ChooseVacantRetreatNeighbor=function() return {nodeId='prev'} end,
   ChooseDefeatRetreatNode=function() return {nodeId='prev',viaNodeId=''} end}
 _AutoExplorationPartyIdentityLogic={TreatAsPlayerParty=function(_,simulation,p) return p.partyId==simulation.playerPartyId end}
 _ManualExplorationPartyDomainLogic.AfterPartyRelocated=function(_,simulation,p,node) p.nodeId=node end
 _ManualExplorationPartyDomainLogic.ExitForfeitPort=function() return {ok=true,forfeited=false} end
 _DimensionalInvasionDomainLogic={ApplyFailureLoss=function() end}
 local domain=_ExplorationCombatDefeatDomainLogic
 local support=_SettlementRewardSupportLogic
 function injuryExitFixture(mode,cause,initial,oldAccountSeverity)
   local p={partyId='p',nodeId='battle',lastNodeId='prev',
     snapshots={{characterId='C1',injurySeverity=initial,stats={vit=10,luck=10}}}}
   local simulation={seed=1,playerPartyId='p',parties={p=p},combatDefeatPolicy=domain:CreateCombatDefeatPolicy()}
   local run={seed=1,memberIds={'C1'},rewardMode='STANDARD',winner='PARTY',injuryCause=cause}
   if mode=='manual' then run.manual=simulation else run.autoSimulation={run=simulation} end
   local data={dataVersion=1,characters={{characterId='C1',stats={vit=10},injury={severity=oldAccountSeverity}},
     {characterId='outside',injury={severity='HEAVY'}}}}
   local characters={CreateWorkingCopy=function() return copy(data) end,
     ReplaceData=function(_,nextData) data=nextData end}
   local receipt={settlementId=mode..':'..cause,reportFacts={}}
   return p,simulation,run,characters,receipt,function() return data end
 end
 function injuryExitSettleAndRetry(run,characters,receipt,getData,expected)
   support:SupportApplyInjuries(run,receipt,characters)
   local data=getData()
   assert(data.characters[1].injury.severity==expected)
   assert(data.characters[2].injury.severity=='HEAVY' and data.dataVersion==2)
   assert(_CharacterPersistencePolicyLogic:HasOperation(data,receipt.settlementId..':injuries'))
   local savedData=_HttpService:JSONEncode(data)
   local savedFacts=_HttpService:JSONEncode(receipt.reportFacts)
   support:SupportApplyInjuries(run,receipt,characters)
   assert(_HttpService:JSONEncode(getData())==savedData)
   assert(_HttpService:JSONEncode(receipt.reportFacts)==savedFacts)
 end
 for _,mode in ipairs({'manual','auto'}) do
   for _,cause in ipairs({'EMERGENCY_ESCAPE','SUPPLY_EXHAUSTION'}) do
     local p,simulation,run,characters,receipt,getData=injuryExitFixture(mode,cause,'NONE','NONE')
     combatExitRoll=4000
     assert(domain:ApplyRegularCombatDefeat(simulation,p,'first','MONSTER','MONSTER_DEFEAT',{}).ok)
     assert(simulation.resolvedCombatInjuries['first:C1'].severity=='LIGHT')
     injuryExitSettleAndRetry(run,characters,receipt,getData,'NONE')
     local exitFact=false
     for _,fact in ipairs(receipt.reportFacts) do
       if fact.values.cause==cause then assert(fact.values.severity=='LIGHT');exitFact=true end
     end
     assert(exitFact)

     -- Existing LIGHT from a legacy account also cannot become HEAVY at either exit.
     p,simulation,run,characters,receipt,getData=injuryExitFixture(mode,cause,'NONE','LIGHT')
     injuryExitSettleAndRetry(run,characters,receipt,getData,'NONE')

     -- A genuine combat escalation remains HEAVY even though the exit cannot create it.
     p,simulation,run,characters,receipt,getData=injuryExitFixture(mode,cause,'LIGHT','NONE')
     assert(domain:ApplyRegularCombatDefeat(simulation,p,'heavy','MONSTER','MONSTER_DEFEAT',{}).ok)
     assert(simulation.resolvedCombatInjuries['heavy:C1'].severity=='HEAVY')
     injuryExitSettleAndRetry(run,characters,receipt,getData,'HEAVY')

     -- Recovery heals old facts; the next defeat produces a distinct unhealed LIGHT.
     p,simulation,run,characters,receipt,getData=injuryExitFixture(mode,cause,'LIGHT','HEAVY')
     assert(domain:ApplyRegularCombatDefeat(simulation,p,'old','MONSTER','MONSTER_DEFEAT',{}).ok)
     assert(_DungeonEventLogic:RecoverPartyFully(simulation,p).ok)
     assert(simulation.resolvedCombatInjuries['old:C1'].healed and p.snapshots[1].injurySeverity=='NONE')
     combatExitRoll=4000
     assert(domain:ApplyRegularCombatDefeat(simulation,p,'after-cure','MONSTER','MONSTER_DEFEAT',{}).ok)
     assert(simulation.resolvedCombatInjuries['after-cure:C1'].severity=='LIGHT')
     injuryExitSettleAndRetry(run,characters,receipt,getData,'NONE')
     for _,fact in ipairs(receipt.reportFacts) do assert(fact.values.severity~='HEAVY') end
     assert(domain:ApplyRegularCombatDefeat(simulation,p,'after-cure','MONSTER','MONSTER_DEFEAT',{}).duplicate)
   end
   -- Other catalog causes keep their existing cumulative escalation behavior.
   local p,simulation,run,characters,receipt,getData=injuryExitFixture(mode,'TRAP_FAILURE','NONE','NONE')
   combatExitRoll=4000
   assert(domain:ApplyRegularCombatDefeat(simulation,p,'trap-before','MONSTER','MONSTER_DEFEAT',{}).ok)
   injuryExitSettleAndRetry(run,characters,receipt,getData,'HEAVY')
   -- A prior cause's HEAVY must not be cleared by either light-only exit in a mixed stream.
   for _,cause in ipairs({'EMERGENCY_ESCAPE','SUPPLY_EXHAUSTION'}) do
     p,simulation,run,characters,receipt,getData=injuryExitFixture(mode,cause,'NONE','NONE')
     p.pendingEventInjuryCauses={TRAP_FAILURE=true}
     combatExitRoll=4000
     assert(domain:ApplyRegularCombatDefeat(simulation,p,'mixed','MONSTER','MONSTER_DEFEAT',{}).ok)
     injuryExitSettleAndRetry(run,characters,receipt,getData,'HEAVY')
   end
 end
""")
print("PASS: stable injury order, light-only exits, combat/cure producers and settlement receipts")

