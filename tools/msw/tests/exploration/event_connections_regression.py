"""Event consumers: costs, best-of rewards, targeting, scouting, debt and encounter pools.
Native catalogs/storage are explicit ports; Maker fixtures verify catalog integration.
"""
import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw'))
from mlua_test_harness import create_harness
class EventConnections(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.h=create_harness();cls.lua=cls.h.lua
  for name,methods in {
   'DungeonEventLogic':{'ValidateChoiceCosts','ResolveOperationTargets','SupportApplyCanonicalPartyEffectOp','SupportApplyCanonicalEncounterOp','SupportApplyCanonicalRevealOp','RevealEventOccupancy'},
   'ManualProgressionCargoSupportLogic':{'AppendPendingEventEquipment'},
   'ExplorationResourceDeltaDomainLogic':None,
   'RivalEncounterPolicyLogic':{'GetKnownRivalNodeId','TraceIntelHasDirection'},
   'DungeonCombatCatalogLogic':{'ApplyEventEncounterOptions'},
   'DeterministicRandomLogic':{'HashV1'},
   'ExplorationDefeatedMonsterRewardDomainLogic':{'ResolveEventDropBonusBp'},
   'ExplorationRunQueryLogic':{'GetNodeForRun','GetEncounterForRun'},
   'HeadlessCombatUnitTargetLogic':{'BuildEventCombatStatuses'},
   'SettlementRewardPolicyLogic':{'GetInjuryCauses'},
  }.items():cls.h.load_class(name,methods)
  cls.lua.execute('''
   _AsyncSnapshotLogic={CopyValue=function(_,v) return _HttpService:JSONDecode(_HttpService:JSONEncode(v)) end}
   _DungeonExplorationRulesLogic={HashDeterministic=function() return 0 end,GetThemeAmbushBonusBp=function() return 2000 end}
   _ResourceEconomyCatalogLogic={GetSettlementNumber=function() return 10000 end}
   _ManualProgressionCargoSupportLogic.ResolveRunThemeId=function() return "FOREST" end
   _ExplorationJournalDomainLogic={SyncTraceLifetime=function() end}
   _ExplorationRunVersionLogic={BuildMonsterBattleKeyV1=function() return "battle1" end}
   _CharacterLifecycleCatalogLogic={GetOrderedInjuryCauses=function() return {"NONE","EVENT_MAJOR_FAILURE"} end}
   _DungeonContentRepositoryLogic={GetMonsterEncounterPool=function() return {encounterOrder={{weight=1,members={{monsterId="a",minCount=2,maxCount=2}}}}} end,GetContentTheme=function() return {combatElement="FIRE"} end}
   _DungeonCombatCatalogLogic.MonsterDefinition=function(_,id) return {id=id} end
   _DungeonCombatCatalogLogic.BuildDungeonMonsterFromDefinition=function(_,definition,selection,index,grade,element)
    return {id=index,monsterId=selection.monsterId,grade=grade,element=element}
   end
  ''')
 def test_costs_validate_aggregate_without_mutating(self):
  self.lua.execute('''
   local p={supply=9,recoveredResources={low_ore=10}}
   assert(not _DungeonEventLogic:ValidateChoiceCosts(p,{{op="SUPPLY_FLAT",value=-10}}).ok)
   assert(not _DungeonEventLogic:ValidateChoiceCosts(p,{{op="RESOURCE_FLAT",resource_id="low_ore",value=-6},{op="RESOURCE_FLAT",resource_id="low_ore",value=-6}}).ok)
   assert(_DungeonEventLogic:ValidateChoiceCosts(p,{{op="RESOURCE_FLAT",resource_id="low_ore",value=-10}}).ok)
   assert(p.supply==9 and p.recoveredResources.low_ore==10)
  ''')
 def test_vault_keeps_one_per_batch_and_ordinary_reward(self):
  self.lua.execute('''
   local p={pendingEquipmentRewardRolls=1}
   local op={rolls=3}; local result={}
   for i=1,2 do assert(_DungeonEventLogic:SupportApplyCanonicalPartyEffectOp({},p,{},op,result,"test",10000,"ROLL_EQUIPMENT_DROP_KEEP_HIGHEST")) end
   assert(p.pendingEquipmentRewardRolls==1 and #p.pendingBestEquipmentRolls==2)
   local levels={2,3,9,4,5,8,1};local index=0
   _SettlementRewardPolicyLogic.AppendEquipmentDropFor=function(_,request)
    index=index+1;table.insert(request.items,{kind="EQUIPMENT",itemLevel=levels[index],templateId=tostring(index),quantity=1});return true
   end
   _SettlementRewardPolicyLogic.RetainDiscreteDrop=function() return true end
   local items={};_ManualProgressionCargoSupportLogic:AppendPendingEventEquipment(items,{},p,"LOW",10000,"batch")
   assert(#items==3 and items[1].itemLevel==2 and items[2].itemLevel==9 and items[3].itemLevel==8)
  ''')
 def test_action_loss_and_injury_are_not_inert_flags(self):
  self.lua.execute('''
   local p={actionGauge=0,snapshots={{characterId="front"},{characterId="back"}}};local a={}
   assert(_DungeonEventLogic:SupportApplyCanonicalPartyEffectOp({},p,a,{value=1},{},"test",10000,"CONSUME_ACTION"))
   assert(p.actionGauge==-100)
   assert(_DungeonEventLogic:SupportApplyCanonicalPartyEffectOp({},p,a,{cause="TRAP_MAJOR_FAIL",selector="FRONTMOST_ALLY"},{},"test",10000,"ROLL_INJURY"))
   assert(p.pendingEventInjuryCauses.EVENT_MAJOR_FAILURE)
   assert(p.pendingEventInjuryTargets.EVENT_MAJOR_FAILURE.front and not p.pendingEventInjuryTargets.EVENT_MAJOR_FAILURE.back)
   local causes=_SettlementRewardPolicyLogic:GetInjuryCauses({winner="PARTY"},p)
   assert(#causes==1 and causes[1]=="EVENT_MAJOR_FAILURE")
  ''')
 def test_targeted_debuff_survives_into_combat_for_target_only(self):
  self.lua.execute('''
   local p={snapshots={{characterId="front"},{characterId="back"}}};local a={}
   assert(_DungeonEventLogic:SupportApplyCanonicalPartyEffectOp({elapsedTicks=7},p,a,{status="SLOW",selector="FRONTMOST_ALLY"},{},"test",10000,"NEXT_COMBAT_START_STATUS"))
   assert(p.eventEffects.SLOW.expiresTick==57)
   local effects=_ExplorationResourceDeltaDomainLogic:BuildEventCombatStatuses(p)
   local front=_HeadlessCombatUnitTargetLogic:BuildEventCombatStatuses({characterId="front",eventCombatStatuses=effects})
   local back=_HeadlessCombatUnitTargetLogic:BuildEventCombatStatuses({characterId="back",eventCombatStatuses=effects})
   assert(front.SLOW.magnitudeBp==3000 and back.SLOW==nil)
  ''')
 def test_event_encounter_pool_and_ambush(self):
  self.lua.execute('''
   local p={};local op={pool_id="pool",ambush_side="MONSTER"}
   assert(_DungeonEventLogic:SupportApplyCanonicalEncounterOp({},p,{nodeId="A"},op,{},"test",10000,"START_MONSTER_ENCOUNTER"))
   assert(p.pendingNodeBattle.encounterKind=="MONSTER" and p.pendingNodeBattle.eventEncounter)
   local encounter=_DungeonCombatCatalogLogic:ApplyEventEncounterOptions({kind="NORMAL",themeId="FOREST"},p.pendingNodeBattle,100,2)
   assert(#encounter.monsters==2 and encounter.monsters[1].grade==2 and encounter.monsterAmbushBonusBp==2000)
   assert(_DungeonEventLogic:SupportApplyCanonicalEncounterOp({},p,{nodeId="A"},{ambush_side="MONSTER"},{},"test",10000,"START_ELITE_ENCOUNTER"))
   assert(p.pendingNodeBattle.encounterKind=="ELITE" and p.pendingNodeBattle.ambushSide=="MONSTER")
  ''')
 def test_occupancy_is_bounded_last_seen_and_trace_removal_is_complete(self):
  self.lua.execute('''
   local p={partyId="P",trace=80};local q={partyId="Q",nodeId="B",state="ACTIVE",rivalIntelByPartyId={P={trace={toNodeId="A"},proximity={nodeId="A"}}}}
   local r={elapsedTicks=10,turn=1,partyOrder={"P","Q"},parties={P=p,Q=q},traces={A={{partyId="P"},{partyId="Q"}}}}
   _DungeonEventLogic:RevealEventOccupancy(r,p,{B=true})
   assert(_RivalEncounterPolicyLogic:GetKnownRivalNodeId(r,p,q)=="B")
   q.nodeId="C";assert(_RivalEncounterPolicyLogic:GetKnownRivalNodeId(r,p,q)=="B")
   r.elapsedTicks=60;assert(_RivalEncounterPolicyLogic:GetKnownRivalNodeId(r,p,q)=="")
   assert(_DungeonEventLogic:SupportApplyCanonicalRevealOp(r,p,{}, {},{},"test",10000,"REMOVE_ALL_TRACES"))
   assert(p.trace==0 and #r.traces.A==1 and q.rivalIntelByPartyId.P.trace==nil and q.rivalIntelByPartyId.P.proximity~=nil)
  ''')
 def test_drop_buff_recognizes_normal_elite_nodes_and_expiry(self):
  self.lua.execute('''
   local r={elapsedTicks=0,frozenNodeLayout={A={encounterId="elite"}},frozenEncounterLayout={elite={mobTier="ELITE"}}}
   local p={nodeId="A"}
   _ExplorationResourceDeltaDomainLogic:GrantEventEffect(r,p,"ELITE_DROP_RATE",4000,50)
   assert(_ExplorationDefeatedMonsterRewardDomainLogic:ResolveEventDropBonusBp(r,p,{nodeId="A",encounterKind="MONSTER"})==4000)
   assert(_ExplorationDefeatedMonsterRewardDomainLogic:ResolveEventDropBonusBp(r,p,{encounterKind="ELITE",eventEncounter=true})==4000)
   assert(_ExplorationDefeatedMonsterRewardDomainLogic:ResolveEventDropBonusBp(r,p,{encounterKind="MONSTER",resolvedEncounterKind="NORMAL"})==0)
   r.elapsedTicks=50;_ExplorationResourceDeltaDomainLogic:ExpireEventEffects(r,p)
   assert(_ExplorationDefeatedMonsterRewardDomainLogic:ResolveEventDropBonusBp(r,p,{encounterKind="ELITE"})==0)
  ''')
if __name__=='__main__':unittest.main(verbosity=2)
