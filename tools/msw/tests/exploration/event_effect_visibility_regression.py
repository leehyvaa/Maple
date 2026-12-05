"""Execute authored event effects and fog projection against isolated run tables."""
import csv,json,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw'))
sys.path.insert(0,str(ROOT/'tools/msw/tests'))
from mlua_test_harness import create_harness
from native_localization_test_support import install_native_localization
class EventEffects(unittest.TestCase):
 def setUp(self):
  self.h=create_harness(); self.lua=self.h.lua
  # Danger skulls (2026-10-24) are covered by exploration_danger_sense_regression.py.
  self.h.lua.execute("_ExplorationDangerSensePolicyLogic = {BuildAdjacentDangerReads = function() return {tier = 'NONE', reads = {}} end}")
  for name,methods in {
   'DungeonEventLogic': {'RevealEventNode','RevealNearestElitePath','RevealNearby','RevealAll','ApplyCanonicalOperation','SupportApplyCanonicalResourceOp','SupportApplyCanonicalPartyEffectOp','SupportApplyCanonicalRevealOp','SupportApplyCanonicalEncounterOp'},
   'ExplorationResourceDeltaDomainLogic': None,
   'ExplorationRunQueryLogic': {'GetNodeForRun','GetEncounterForRun','GetRunNeighbors','BuildAvailableMoves','IsEdgeClosed','GetDiscoveryNodeType','IsRandomNode'},
   'PlayerRunStateClientProjectionSupportLogic': {'ProjectClientDiscoveredNodeTypes','BuildClientVisitedNodeSet','BuildClientVisibleNodeSet','BuildClientGraphProjection','CopyClientSafe','BuildPlayerMemberHud','IsPartyWideEventEffect','BuildExplorationStatusRefs'},
   'HeadlessCombatUnitTargetLogic': {'BuildEventCombatStatuses'},
   'HeadlessCombatEffectLogic': {'TickStatuses'},
   'HeadlessCombatResultLogic': {'PushCue','IsEvidenceOnlyCue','IsPresentationOnlyCue'},
   'HeadlessCombatDamageResolutionLogic': {'GetTemporaryStatusValueBp','ResolveDamageEffect','ClearScratchTable'},
   'CombatFormulaLogic': {'ComputeMaxHp'},
   'HeadlessCombatVitalEffectLogic': {'ApplyStatusKindEffect'},
   'HeadlessCombatLogic': {'FindNextRelevantBattleTick','EmitBattleSpawnCues'},
   'SharedBossEncounterDomainLogic': {'AppendPartyUnits','ApplySharedEntryHp'},
   'PartyStatusHudUILogic': {'BindReplayUnit','MapReplayUnit','ApplyReplayStatusCue','BuildStatusDtos','StatusSlotKey','BuildPresentationContext'},
   'PartyStatusHudViewPolicyLogic': {'MapUnitIdToSideAndIndex','SortStatusRefs'},
  }.items(): self.h.load_class(name,methods)
  self.lua.execute('''
   local getCombatInteger=_CombatRuntimeCatalogLogic.GetInteger
   _CombatRuntimeCatalogLogic.GetInteger=function(self,key) if key=="BASIS_POINTS" then return 10000 elseif key=="MONSTER_DEFAULT_SPEED" then return 170 end return getCombatInteger(self,key) end
   _ExplorationRuleCatalogLogic.NormalizeTheme=function(_,s) return s=="volcano" and "LAVA" or s end
   -- The graph's "!" port; fog reveal is what these cases judge.
   _ManualExplorationNodeFunctionLedgerSupportLogic=_ManualExplorationNodeFunctionLedgerSupportLogic or {}
   _ManualExplorationNodeFunctionLedgerSupportLogic.IsArrivalReady=function() return false end
  ''')
 def test_reveal_and_timed_effects(self):
  self.lua.execute((ROOT/'tools/msw/fixtures/event_effect_visibility_cases.lua').read_text(encoding='utf-8'))
 def test_initial_status_cues_follow_spawn_and_use_effect_polarity(self):
  self.lua.execute('''
   local unit={id="C01",team="PARTY",spawnTick=20,statuses={
    EVENT_TEMP_DAMAGE_DONE={id="TEMP_DAMAGE_DONE",valueBp=-1200,eventSource=true,expireTick=1},
    MANA_SEAL={id="MANA_SEAL",eventSource=true,expireTick=1}}}
   local cues={}
   _HeadlessCombatLogic:EmitBattleSpawnCues({unit},cues)
   assert(#cues==3 and cues[1].type=="SPAWN")
   assert(cues[2].type=="STATUS_ADD" and cues[2].statusId=="DAMAGE_DONE_DOWN")
   assert(cues[3].statusId=="MANA_SEAL" and cues[3].eventSource)
   assert(cues[2].targetId=="C01" and cues[2].tick==20)
   local batch={}
   _HeadlessCombatLogic:EmitBattleSpawnCues({unit,{id="C02",team="PARTY",spawnTick=20,statuses={}}},batch)
   assert(batch[1].type=="SPAWN" and batch[2].type=="SPAWN" and batch[3].type=="STATUS_ADD")
  ''')
 def test_portrait_projection_includes_all_active_targeted_effects(self):
  self.lua.execute('''
   _AppearanceCodeLogic={EnsureCode=function() return "" end,Decode=function() return {} end}
   _AvatarEquipmentAppearanceLogic={BuildWithWeaponTemplate=function() return {} end,BuildWithEquipment=function() return {} end}
   _ExplorationPartyHpDomainLogic={GetInjuryHealCapBp=function() return 10000 end}
   local p={eventEffectTick=10,snapshots={{characterId="front"},{characterId="back"}},eventEffects={
    TEMP_DAMAGE_DONE={valueBp=-1200,expiresTick=20},
    MANA_SEAL={valueBp=0,expiresTick=11,targetIds={front=true}},
    TEMP_HEALING_DONE={valueBp=0,expiresTick=20}}}
   local hud=_PlayerRunStateClientProjectionSupportLogic:BuildPlayerMemberHud(p,{{memberIndex=1},{memberIndex=2}})
   assert(#hud.rows[1].statusRefs==1 and #hud.rows[2].statusRefs==0)
   assert(hud.rows[1].statusRefs[1].statusId=="MANA_SEAL")
   assert(#hud.commonStatusRefs==1 and hud.commonStatusRefs[1].statusId=="DAMAGE_DONE_DOWN")
   assert(hud.commonStatusRefs.schemaVersion==nil and hud.rows[1].statusRefs.schemaVersion==nil)
   assert(hud.rows[2].statusRefs.schemaVersion==1)
   assert(hud.commonStatusRefs[1].remainingTicks==10)
   p.mobilityEffects={{amount=2,expiresTick=20},{amount=5,expiresTick=10}}
   local nextHud=_PlayerRunStateClientProjectionSupportLogic:BuildPlayerMemberHud(p,{{memberIndex=1}})
   assert(#nextHud.rows[1].statusRefs==1 and #nextHud.commonStatusRefs==2 and nextHud.commonStatusRefs[2].statusId=="MOBILITY_UP")
   p.mobilityEffects={{amount=1,expiresTick=0},{amount=5,expiresTick=10}}
   local persistent=_PlayerRunStateClientProjectionSupportLogic:BuildPlayerMemberHud(p,{{memberIndex=1}})
   assert(persistent.commonStatusRefs[2].amount==1 and persistent.commonStatusRefs[2].permanent)
   assert(persistent.commonStatusRefs[2].remainingTicks==0)
  ''')
 def test_shared_icon_aliases_and_authored_event_coverage(self):
  def rows(name):
   with (ROOT/'RootDesk/MyDesk/Data/Catalogs'/name).open(encoding='utf-8-sig',newline='') as stream:return list(csv.DictReader(stream))
  manifest=json.loads((ROOT/'Assets/UI/StatusIcons/manifest.json').read_text(encoding='utf-8'))
  status={r['statusId']:r for r in rows('CombatStatusPresentationData.csv') if r['enabled']=='true'}
  asset={r['assetKey']:r for r in rows('PresentationAssetData.csv')}
  variants={r['logicalAssetKey']:r for r in rows('PresentationAssetVariantData.csv') if r['enabled']=='true'}
  self.assertEqual(len(manifest['items']),18)
  self.assertEqual(sum(i['includeInCatalog'] for i in manifest['items']),16)
  for item in manifest['items']:
   self.assertTrue((ROOT/item['path']).is_file())
   self.assertEqual(asset[item['assetKey']]['ruid'],item['ruid'])
   self.assertEqual(variants[item['assetKey']]['pcRuid'],item['ruid'])
   self.assertEqual(variants[item['assetKey']]['mobileRuid'],item['ruid'])
  self.assertEqual(status['DAMAGE_DONE_DOWN']['iconAssetKey'],status['WEAKEN']['iconAssetKey'])
  self.assertEqual(status['TEMP_DAMAGE_TAKEN']['iconAssetKey'],status['VULNERABLE']['iconAssetKey'])
  self.assertNotIn('ATTACK_DOWN',status)
  self.assertNotIn('STR_UP',status)
  self.h.load_class('PartyStatusHudPresentationCatalogLogic',{'GetStatus','GetStatusIconRuid','Copy'})
  self.lua.globals()._PartyStatusHudPresentationCatalogLogic.StatusById=self.lua.table_from(status,recursive=True)
  self.lua.execute('_PartyStatusHudPresentationCatalogLogic.EnsureLoaded=function() return true end')
  icon_map={key:r['pcRuid'] for key,r in variants.items()}
  self.lua.globals()._PresentationAssetCatalogLogic=self.lua.table_from({'GetRuid':lambda _,key:icon_map.get(key,'')})
  catalog=self.lua.globals()._PartyStatusHudPresentationCatalogLogic
  self.assertEqual(catalog.GetStatusIconRuid(catalog,'DAMAGE_DONE_DOWN'),catalog.GetStatusIconRuid(catalog,'WEAKEN'))
  self.assertEqual(catalog.GetStatusIconRuid(catalog,'TEMP_DAMAGE_TAKEN'),catalog.GetStatusIconRuid(catalog,'VULNERABLE'))
  self.assertNotEqual(status['DAMAGE_DONE_DOWN']['titleLocaleKey'],status['WEAKEN']['titleLocaleKey'])
  for effect in rows('EventEffectData.csv'):
   extra=json.loads(effect['extraJson'] or '{}');ids=[]
   if effect['op']=='TIMED_COMBAT_STATUS':
    effect_id=effect['status']
    if effect_id=='TEMP_DAMAGE_DONE' and extra.get('magnitude_bp',0)<0:effect_id='DAMAGE_DONE_DOWN'
    ids=[effect_id]
   elif effect['op']=='RUN_MODIFIER':ids=['TEMP_DAMAGE_DONE','TEMP_HEALING_DONE']
   elif effect['op']=='ELITE_DROP_RATE':ids=['ELITE_DROP_RATE']
   elif effect['op']=='GRANT_FARM_PROFILE_RATE':ids=['FARM_RATE']
   elif effect['op']=='ENVIRONMENT_DAMAGE_IMMUNITY':ids=['ENVIRONMENT_IMMUNITY_LAVA']
   elif effect['op']=='MOBILITY_FLAT' and float(effect['value'])>0:ids=['MOBILITY_UP']
   for effect_id in ids:
    self.assertIn(effect_id,status,effect['choiceId'])
    self.assertTrue(catalog.GetStatusIconRuid(catalog,effect_id),effect['choiceId'])
 def test_scope_split_tick_updates_and_expiration(self):
  self.lua.execute('''
   local projection=_PlayerRunStateClientProjectionSupportLogic
   local party={snapshots={{characterId='a'},{characterId='b'}},eventEffectTick=10,eventEffects={
    TEMP_DAMAGE_DONE={valueBp=1200,expiresTick=60,targetIds={a=true,b=true}},
    SLOW={valueBp=2500,expiresTick=12,targetIds={b=true}},
    MANA_SEAL={expiresTick=12,targetIds={outsider=true}},
    TEMP_DAMAGE_TAKEN={valueBp=0,expiresTick=60}}}
   assert(#projection:BuildExplorationStatusRefs(party,'',true)==1)
   assert(#projection:BuildExplorationStatusRefs(party,'a',false)==0)
   local b=projection:BuildExplorationStatusRefs(party,'b',false)
   assert(#b==1 and b[1].statusId=='SLOW' and b[1].remainingTicks==2)
   party.eventEffectTick=11
   assert(projection:BuildExplorationStatusRefs(party,'b',false)[1].remainingTicks==1)
   party.eventEffectTick=12
   assert(#projection:BuildExplorationStatusRefs(party,'b',false)==0)
   assert(projection:BuildExplorationStatusRefs(party,'',true)[1].remainingTicks==48)
   party.eventEffectTick=60
   assert(#projection:BuildExplorationStatusRefs(party,'',true)==0)
  ''')
 def test_hover_uses_current_values_and_hides_when_effect_expires(self):
  self.h.load_class('PartyStatusHudPresenterLogic',{'MemberRootPath','SlotKey','ApplyStatuses','BuildStatusTooltip','ShowTooltip','HideTooltip','GetEntity','DisconnectStatusHandlers'})
  install_native_localization(self.h)
  self.lua.execute('''
   local catalog={titleLocaleKey='status.damage_done_down.title',descriptionLocaleKey='status.damage_done_down.desc'}
   _PartyStatusHudPresentationCatalogLogic={GetInteger=function(_,key) return key=='STATUS_SLOT_COUNT' and 1 or 100 end,
    GetStatus=function() return catalog end,GetStatusIconRuid=function() return 'icon' end,GetDefaultStatusIconRuid=function() return 'fallback' end}
   UITouchEnterEvent='enter'; UITouchExitEvent='exit'
   Vector2=function(x,y) return {x=x,y=y} end
   DataRef=function(value) return value end; ImageType={Simple=0}; PreserveSpriteType={None=0}
   Color=setmetatable({white={r=1,g=1,b=1,a=1}},{__call=function(_,r,g,b,a) return {r=r,g=g,b=b,a=a} end})
   Environment={IsPublishedPlay=function() return true end}
   local icon={Enable=false,SpriteGUIRendererComponent={}}
   local slot={Enable=false,events={},SpriteGUIRendererComponent={}}
   slot.GetChildByName=function() return icon end
   slot.ConnectEvent=function(self,kind,callback) self.events[kind]=callback return callback end
   slot.DisconnectEvent=function(self,kind) self.events[kind]=nil end
   _EntityService={GetEntityByPath=function() return slot end}
   local view={SlotStatusIds={},SlotStatusDtos={},StatusHandlers={},HoveredHandlerKey='',
    TooltipRoot={Enable=false},TooltipTitle={Entity={}},TooltipBody={Entity={}}}
   setmetatable(view,{__index=_PartyStatusHudUILogic})
   local context=view:BuildPresentationContext()
   local presenter=_PartyStatusHudPresenterLogic
   presenter:ApplyStatuses('party',0,{{statusId='DAMAGE_DONE_DOWN',magnitudeBp=-1200,remainingTicks=50}},context)
   assert(slot.Enable and icon.Enable and not view.TooltipRoot.Enable)
   slot.events.enter({})
   assert(view.TooltipRoot.Enable and string.find(view.TooltipBody.Text,'-12%%'))
   assert(string.find(view.TooltipBody.Text,'50틱'))
   presenter:ApplyStatuses('party',0,{{statusId='DAMAGE_DONE_DOWN',magnitudeBp=-875,remainingTicks=49}},context)
   assert(string.find(view.TooltipBody.Text,'-8.75%%') and string.find(view.TooltipBody.Text,'49틱'))
   assert(catalog.magnitudeBp==nil and catalog.remainingTicks==nil)
   slot.events.exit({})
   assert(not view.TooltipRoot.Enable)
   slot.events.enter({})
   presenter:ApplyStatuses('party',0,{schemaVersion=1},context)
   assert(not slot.Enable and not icon.Enable and not view.TooltipRoot.Enable)
   assert(view.SlotStatusDtos['party:0:slot1']==nil and view.HoveredHandlerKey=='')
   local permanent=presenter:BuildStatusTooltip('MOBILITY_UP',{amount=2,permanent=true})
   assert(string.find(permanent.body,'+2',1,true) and string.find(permanent.body,'이번 탐험'))
   presenter:DisconnectStatusHandlers(context)
   assert(slot.events.enter==nil and slot.events.exit==nil)
  ''')
 def test_shared_boss_owner_mapping_and_signed_effect_removal(self):
  self.lua.execute('''
   local hud=_PartyStatusHudUILogic
   hud.Owner="MANUAL_REPLAY";hud._T={ObserverPartyId="player"}
   hud.ActiveStatuses={}
   _PartyStatusHudPresentationCatalogLogic={StatusById={},EnsureLoaded=function() return true end,GetStatus=function() return nil end,ResolveStatusPresentation=function(_,id,ref) return ref end}
   _PartyStatusHudPresenterLogic={ApplyStatuses=function(_,side,index,dtos) assert(side=="player" and index==2) end}
   hud:BindReplayUnit("joinMine:2","player",2)
   hud:BindReplayUnit("joinOther:2","npc",2)
   assert(hud:MapReplayUnit("joinMine:2",false).index==2)
   assert(hud:MapReplayUnit("joinOther:2",false)==nil)
   hud:ApplyReplayStatusCue("joinMine:2","DAMAGE_DONE_DOWN","ADD","BOSS")
   assert(hud.ActiveStatuses["player:2"][1].statusId=="DAMAGE_DONE_DOWN")
   hud:ApplyReplayStatusCue("joinMine:2","EVENT_TEMP_DAMAGE_DONE","DISPEL","BOSS")
   assert(#hud.ActiveStatuses["player:2"]==0)
  ''')
 def test_closed_path_and_no_elite(self):
  self.lua.execute('''
   local r={graph={adjacency={A={"B","C"},B={"A"},C={"A","D"},D={"C"}}},
    frozenNodeLayout={A={nodeType="EVENT"},B={nodeType="ELITE"},C={nodeType="EVENT"},D={nodeType="ELITE"}},
    environment={closedEdges={["A:B"]=true}}}
   r.graph.edgeOrder={{edgeId="A:B",fromNodeId="A",toNodeId="B"},{edgeId="A:C",fromNodeId="A",toNodeId="C"},{edgeId="C:D",fromNodeId="C",toNodeId="D"}}
   local p={}; assert(_DungeonEventLogic:RevealNearestElitePath(r,p,"A")=="D")
   assert(not p.eventRevealedNodes.B and p.eventRevealedNodes.C)
   r.environment.closedEdges["C:D"]=true
   local q={}; assert(_DungeonEventLogic:RevealNearestElitePath(r,q,"A")=="")
   assert(q.eventRevealedNodes==nil)
  ''')
 def test_targeted_event_status_reapplication_and_serialization(self):
  self.lua.execute('''
   _CombatFormulaLogic={ReduceStatusDuration=function(_,duration) return duration end}
   local effects={{id="SLOW",valueBp=3000,remainingMs=1,targetIds={front=true}}}
   local front={alive=true,id="front",statuses=_HeadlessCombatUnitTargetLogic:BuildEventCombatStatuses({characterId="front",eventCombatStatuses=effects})}
   local back=_HeadlessCombatUnitTargetLogic:BuildEventCombatStatuses({characterId="back",eventCombatStatuses=effects})
   assert(back.SLOW==nil)
   _HeadlessCombatVitalEffectLogic:ApplyStatusKindEffect({id="enemy"},front,{statusId="SLOW",magnitudeBp=4000,durationTicks=2},{},10,10000)
   local restored=_HttpService:JSONDecode(_HttpService:JSONEncode(front))
   _HeadlessCombatEffectLogic:TickStatuses({restored},{},1000,{})
   assert(restored.statuses.SLOW.eventSource and restored.statuses.SLOW.magnitudeBp==4000)
   local normal={alive=true,id="normal",statuses={}}
   _HeadlessCombatVitalEffectLogic:ApplyStatusKindEffect({id="enemy"},normal,{statusId="SLOW",magnitudeBp=4000,durationTicks=2},{},10,10000)
   _HeadlessCombatEffectLogic:TickStatuses({normal},{},12,{})
   assert(normal.statuses.SLOW==nil)
  ''')
 def test_pinned_status_does_not_force_expired_deadline_steps(self):
  self.lua.execute('''
   _MonsterSkillV2CombatLogic={FindNextTick=function(_,unit,tick,maxTicks) return maxTicks+1 end}
   local unit={alive=true,state="WAITING",statuses={SLOW={eventSource=true,expireTick=5,tickInterval=0}}}
   assert(_HeadlessCombatLogic:FindNextRelevantBattleTick({unit},{},10,100,5,{})==101)
   unit.statuses.SLOW.eventSource=false
   assert(_HeadlessCombatLogic:FindNextRelevantBattleTick({unit},{},10,100,5,{})==11)
  ''')
 def test_shared_boss_late_join_pins_only_active_entry_effects(self):
  self.lua.execute('''
   local run={elapsedTicks=10}
   local party={partyId="P",snapshots={{characterId="front"}}}
   _ExplorationResourceDeltaDomainLogic:GrantEventEffect(run,party,"MANA_SEAL",0,1)
   _ExplorationPartyHpDomainLogic={BuildCombatSnapshots=function(_,p)
    return {ok=true,snapshots={{characterId="front",eventCombatStatuses=_ExplorationResourceDeltaDomainLogic:BuildEventCombatStatuses(p)}}}
   end}
   _HeadlessCombatLogic.BuildUnits=function(_,snapshots)
    return {{team="PARTY",alive=true,statuses=_HeadlessCombatUnitTargetLogic:BuildEventCombatStatuses(snapshots[1])}}
   end
   _HeadlessCombatLogic.EmitBattleSpawnCues=function() end
   _SharedBossCombatPolicyLogic={PlaceUnit=function() end}
   _SharedBossEncounterDomainLogic.GridCellResolver=function() return nil end
   local encounter={participantsByParty={P={participationId="join1",joinOrder=1,slotId=1}},runtime={currentTick=1000,units={},cues={}}}
   _SharedBossEncounterDomainLogic:AppendPartyUnits(encounter,party,nil)
   local joined=encounter.runtime.units[1]
   assert(joined.statuses.MANA_SEAL and joined.spawnTick==1000)
   run.elapsedTicks=11
   _ExplorationResourceDeltaDomainLogic:ExpireEventEffects(run,party)
   _HeadlessCombatEffectLogic:TickStatuses({joined},{},10000,{})
   assert(joined.statuses.MANA_SEAL)
   encounter.participantsByParty.P.participationId="join2"
   _SharedBossEncounterDomainLogic:AppendPartyUnits(encounter,party,nil)
   assert(encounter.runtime.units[2].statuses.MANA_SEAL==nil)
  ''')
 def test_authored_contract(self):
  p=ROOT/'RootDesk/MyDesk/Data/Catalogs/EventChoiceData.csv'
  with p.open(encoding='utf-8-sig',newline='') as f: rows=list(csv.DictReader(f))
  seen=0
  for r in rows:
   for field in ('costJson','successJson','failureJson','majorFailureJson'):
    for op in json.loads(r[field] or '[]'):
     self.assertNotIn(op['op'],['NEXT_COMBAT_START_STATUS','NEXT_ELITE_DROP_RATE','IGNORE_POST_COMBAT_SUPPLY_COST'])
     if op['op'] in ('RUN_MODIFIER','TIMED_COMBAT_STATUS','ELITE_DROP_RATE','ENVIRONMENT_DAMAGE_IMMUNITY','GRANT_FARM_PROFILE_RATE'):
      self.assertEqual(op['duration_ticks'],50);seen+=1
   if r['choiceId']=='evt_air_pocket__maintain':self.assertEqual(json.loads(r['successJson']),[{'op':'SUPPLY_FLAT','value':50}])
  self.assertEqual(seen,8)

 def test_fairy_dialogue_damage_only_effects_and_50_tick_expiration(self):
  with (ROOT/'RootDesk/MyDesk/Data/Catalogs/EventChoiceData.csv').open(encoding='utf-8-sig',newline='') as stream:
   row=next(r for r in csv.DictReader(stream) if r['choiceId']=='evt_fairy_ring__guard_ring')
  self.lua.globals().fairyEffects=self.lua.table_from({
   'success':json.loads(row['successJson']), 'failure':json.loads(row['failureJson'])},recursive=True)
  self.lua.execute('''
   _SkillDefinitionCatalogLogic={HasNormalizedTag=function() return false end}
   for phase,operations in pairs(fairyEffects) do
    assert(#operations==1)
    local run={elapsedTicks=5}
    local party={supply=10,trace=50,mobility=2,recoveredResources={rare_resource=0}}
    local expected=phase=='success' and 1200 or -1200
    for _,op in ipairs(operations) do
     assert(_DungeonEventLogic:SupportApplyCanonicalPartyEffectOp(run,party,{},op,{},'fairy',10000,op.op))
    end
    assert(party.eventEffects.TEMP_DAMAGE_DONE.valueBp==expected)
    assert(party.eventEffects.TEMP_DAMAGE_DONE.expiresTick==55)
    assert(party.eventEffects.TEMP_HEALING_DONE==nil and party.eventEffects.TEMP_DAMAGE_TAKEN==nil)
    assert(party.supply==10 and party.trace==50 and party.mobility==2 and party.recoveredResources.rare_resource==0)
    local effects=_ExplorationResourceDeltaDomainLogic:BuildEventCombatStatuses(party)
    local unit={characterId='hero',statuses=_HeadlessCombatUnitTargetLogic:BuildEventCombatStatuses({characterId='hero',eventCombatStatuses=effects})}
    for _,damageType in ipairs({'PHYSICAL','MAGICAL'}) do
     local resolved=_HeadlessCombatDamageResolutionLogic:ResolveDamageEffect(unit,{kind='DAMAGE',damageType=damageType,coefficientBp=10000})
     assert(resolved.coefficientBp==10000+expected)
    end
    party=_HttpService:JSONDecode(_HttpService:JSONEncode(party))
    run.elapsedTicks=54; _ExplorationResourceDeltaDomainLogic:ExpireEventEffects(run,party)
    assert(_ExplorationResourceDeltaDomainLogic:GetEventEffectBp(party,'TEMP_DAMAGE_DONE')==expected)
    run.elapsedTicks=55; _ExplorationResourceDeltaDomainLogic:ExpireEventEffects(run,party)
    assert(_ExplorationResourceDeltaDomainLogic:GetEventEffectBp(party,'TEMP_DAMAGE_DONE')==0)
    assert(#_ExplorationResourceDeltaDomainLogic:BuildEventCombatStatuses(party)==0)
   end
  ''')
if __name__=='__main__':unittest.main(verbosity=2)
