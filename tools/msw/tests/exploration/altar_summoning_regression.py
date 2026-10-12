"""Execute authored altar, inventory, clock and spawn methods. Combat/render ports are explicit.

This is host Lua regression coverage, not an MSW rendering or storage integration test.
"""
import csv
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness



def load_neutral_personality(h):
    # Catalog input is neutral; adjustment/cap behavior remains the authored policy.
    h.load_class("PersonalityPolicyLogic", {"BuildPartyAdjustedSnapshots", "GetDungeonPartyModifiers"})
    with (ROOT / "RootDesk/MyDesk/Data/Catalogs/CharacterLifecycleRuleData.csv").open(encoding="utf-8-sig", newline="") as stream:
        cap = int(next(row for row in csv.DictReader(stream) if row["enabled"] == "true")["practicalStatCap"])
    def definition(_, tag):
        assert tag == "", "fixture has only neutral personalities"
        return h.lua.table_from({"tag": ""})
    h.lua.globals()._PersonalityCatalogLogic = h.lua.table_from({"EnsureLoaded": lambda _: True, "GetDefinition": definition})
    h.lua.globals()._CharacterLifecycleCatalogLogic = h.lua.table_from({"EnsureLoaded": lambda _: True, "GetPracticalStatCap": lambda _: cap})

class AltarRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class("InventoryOperationCatalogLogic", {"IsRetiredUnusedMaterial", "CanonicalEngravingScrollId"})
        for name, methods in {
            "HiddenBossAltarDomainLogic": None,
            "ManualProgressionCargoSupportLogic": {"CreateRecoveredItems", "EnsureRecoveredItems", "BuildRecoveredItemKey", "AddRecoveredItem"},
            "DungeonExplorationRulesLogic": {"GetTuning", "EnsureHiddenBossSpawnNode", "ShouldActivateHiddenBoss", "RegisterHiddenBossSealTrigger", "HashDeterministic"},
            "DeterministicRandomLogic": None,
            "ExplorationJournalDomainLogic": {"GetTraceKey", "EnsureTraceClock", "SyncTraceLifetime", "BuildLiveTraceIndex"},
            "ManualExplorationRunDomainLogic": {"AdvanceDungeonTick"},
            "ManualExplorationActivityDomainLogic": {"BroadcastWorldNotification", "ResolveEventActivity", "ApplyRivalPlunderPlan"},
            "DungeonEventLogic": {"BroadcastWorldNotification"},
            "ManualExplorationRivalPlunderPolicyLogic": {"GetRivalPlunderOutcome", "MarkRivalPlunderApplied", "ValidateRivalPlunderRetry"},
            "AsyncSnapshotLogic": {"CopyValue"},
            "MasterDataValueLogic": {"CopyValue"},
            "ManualExplorationNodeFunctionLedgerSupportLogic": {"SupportClearDeferredNodeFunction", "GetNodeFunctionStatus", "IsHiddenAltarSpent"},
            "DungeonExplorationRulesSupportLogic": {"BuildNodeLayoutFingerprint"},
        }.items():
            self.h.load_class(name, methods)
        self.lua = self.h.lua
        self.h.load_class("ManualExplorationEnvironmentDomainLogic", {"SupportExpireEnvironmentTraces"})
        expire_traces = self.h.lua.globals()._ManualExplorationEnvironmentDomainLogic.SupportExpireEnvironmentTraces
        self.h.load_class("ManualExplorationPartyDomainLogic", {"ExpireRivalIntel"})
        expire_intel = self.h.lua.globals()._ManualExplorationPartyDomainLogic.ExpireRivalIntel
        self.lua.execute(PORTS)
        self.lua.globals()._ManualExplorationEnvironmentDomainLogic.SupportExpireEnvironmentTraces = expire_traces
        self.lua.globals()._ManualExplorationPartyDomainLogic.ExpireRivalIntel = expire_intel

    def test_one_event_quota_is_replaced_and_repeated_placement_is_stable(self):
        self.lua.execute("""
        for seed=1,100 do
          local graph={nodeOrder={'S','E1','E2','M','B'}}
          local nodes={S={nodeType='START'},E1={nodeType='EVENT'},E2={nodeType='EVENT'},M={nodeType='MONSTER'},B={nodeType='BOSS'}}
          local counts={EVENT=2,MONSTER=1,BOSS=1,START=1}
          local id=altar:PlaceAltar(graph,nodes,counts,seed)
          assert(id=='E1' or id=='E2')
          assert(counts.ALTAR==1 and counts.EVENT==1 and #graph.nodeOrder==5)
          assert(altar:PlaceAltar(graph,nodes,counts,seed)==id and counts.EVENT==1)
        end
        """)

    def test_missing_items_wrong_theme_and_invalid_choices_never_spend(self):
        self.lua.execute("""
        give('luminous_bloom_snow',1);give('resentment_crystal',4)
        for _,choice in ipairs({'CHOICE_1','CHOICE_2','HACK','INVESTIGATE'}) do
          assert(not altar:ResolveOffering(run,party,choice).ok)
          assert(altar:CountOffering(party,'resentment_crystal')==4)
          assert(run.environment.hiddenBoss.summonDueTick==nil)
        end
        assert(altar:ResolveOffering(run,party,'CHOICE_3').ok)
        assert(party.pendingActivity.kind=='NONE')
        """)

    def test_saved_layout_migration_keeps_original_and_does_not_repeat(self):
        self.lua.execute("""
        run.frozenNodeLayout.A.nodeType='EVENT';run.roleCounts={EVENT=1}
        run.layoutFingerprint='original';run.nodeLayoutVersion=2
        run.nodeLayoutAlgorithmVersion='session-role-shuffle-v2'
        party.discoveredNodeTypes={A='EVENT'}
        altar:EnsureLayout(run)
        assert(run.frozenNodeLayout.A.nodeType=='ALTAR' and run.roleCounts.EVENT==0)
        assert(run.environment.hiddenBoss.altarMigration.originalNode.nodeType=='EVENT')
        assert(run.environment.hiddenBoss.altarMigration.originalFingerprint=='original')
        assert(party.discoveredNodeTypes.A=='ALTAR')
        local fingerprint=run.layoutFingerprint
        altar:EnsureLayout(run)
        assert(run.roleCounts.ALTAR==1 and run.layoutFingerprint==fingerprint)
        """)

    def test_flower_consumes_one_and_cannot_charge_another_party_or_retry(self):
        self.lua.execute("""
        give('luminous_bloom_forest',2)
        assert(_ManualExplorationActivityDomainLogic:ResolveEventActivity(run,party,'CHOICE_1').ok)
        assert(altar:CountOffering(party,'luminous_bloom_forest')==1)
        assert(run.environment.hiddenBoss.summonDueTick==115)
        assert(party.pendingWorldNotificationLocaleKey=='event.altar.summoning')
        assert(not altar:ResolveOffering(run,party,'CHOICE_1').ok)
        altar:OpenAltar(run,party,run.frozenNodeLayout.A)
        assert(not altar:OfferingState(run,party).flowerEnabled)
        assert(not altar:ResolveOffering(run,party,'CHOICE_1').ok)
        assert(altar:CountOffering(party,'luminous_bloom_forest')==1)
        """)

    def test_five_crystals_substitute_for_flower_and_extra_crystals_remain(self):
        self.lua.execute("""
        give('resentment_crystal',7)
        assert(altar:ResolveOffering(run,party,'CHOICE_2').ok)
        assert(altar:CountOffering(party,'resentment_crystal')==2)
        assert(run.environment.hiddenBoss.offeringItemId=='resentment_crystal')
        """)

    def test_spent_altar_arrivals_are_silent_for_every_party_and_saved_state(self):
        self.lua.execute("""
        give('luminous_bloom_forest',2)
        assert(altar:ResolveOffering(run,party,'CHOICE_1').ok)
        for _,state in ipairs({'SUMMONING','AWAKENED','FAILED','DEFEATED','LEGACY_ACTIVE','LEGACY_DEFEATED'}) do
          local restored=_HttpService:JSONDecode(_HttpService:JSONEncode(run))
          local hidden=restored.environment.hiddenBoss
          hidden.encounterState=state
          hidden.active=state=='AWAKENED' or state=='LEGACY_ACTIVE'
          hidden.defeated=state=='DEFEATED' or state=='LEGACY_DEFEATED'
          if state=='LEGACY_ACTIVE' or state=='LEGACY_DEFEATED' then hidden.summonDueTick=nil end
          for _,id in ipairs({'P','OTHER'}) do
            local visitor=id=='P' and restored.parties.P or {partyId=id,nodeId='A',pendingActivity={kind='NONE'}}
            visitor.deferredNodeFunction=true;visitor.deferredNodeReason='ARRIVAL_WINDOW'
            local before=_HttpService:JSONEncode(visitor.recoveredItems)
            assert(altar:OpenAltar(restored,visitor,restored.frozenNodeLayout.A)=='NONE',state)
            assert(visitor.pendingActivity.kind=='NONE' and visitor.deferredNodeFunction==false,state)
            assert(_HttpService:JSONEncode(visitor.recoveredItems)==before)
            local status=_ManualExplorationNodeFunctionLedgerSupportLogic:GetNodeFunctionStatus(restored,visitor,'A')
            assert(status.applicable and not status.available and status.permanentlyUnavailable,state)
          end
        end
        """)

    def test_real_global_clock_spawns_at_tick_15_after_save_roundtrip_and_escape(self):
        self.lua.execute("""
        give('luminous_bloom_forest',1);assert(altar:ResolveOffering(run,party,'CHOICE_1').ok)
        party.nodeId='M';run.turn=9999
        for i=1,14 do assert(_ManualExplorationRunDomainLogic:AdvanceDungeonTick(run).ok) end
        assert(run.elapsedTicks==114 and not run.environment.hiddenBoss.active and collisions==0)
        run=_HttpService:JSONDecode(_HttpService:JSONEncode(run));party=run.parties.P
        assert(_ManualExplorationRunDomainLogic:AdvanceDungeonTick(run).ok)
        local hidden=run.environment.hiddenBoss
        assert(run.elapsedTicks==115 and hidden.active and hidden.nodeId=='A' and hidden.spawnFlashTick==115)
        assert(party.nodeId=='M' and collisions==1 and hidden.monsterId=='ancient-fixture')
        assert(altar:AdvanceSummon(run).ok and collisions==1)
        assert(run.environment.latestDungeonIncident=="HIDDEN_BOSS_UNSEALED")
        run.environment.latestDungeonIncident="BOSS_RAMPAGE"
        assert(altar:AdvanceSummon(run).ok and collisions==1)
        assert(run.environment.latestDungeonIncident=="BOSS_RAMPAGE")
        """)

    def test_auto_prefers_flower_and_uses_the_same_offer_resolution(self):
        self.lua.execute("""
        give('luminous_bloom_forest',1);give('resentment_crystal',5)
        party.nodeId='M'
        local goal=altar:ChooseAltarGoal(run,party)
        assert(goal.moveToward==true and goal.targetNodeId=='A' and goal.reason=='ALTAR_OFFERING')
        party.nodeId='A'
        assert(altar:ChooseAltarGoal(run,party).command=='USE_NODE')
        altar:OpenAltar(run,party,run.frozenNodeLayout.A)
        assert(altar:ResolveOffering(run,party,'AUTO').ok)
        assert(altar:CountOffering(party,'luminous_bloom_forest')==0)
        assert(altar:CountOffering(party,'resentment_crystal')==5)
        assert(altar:ChooseAltarGoal(run,party)==nil)
        """)

    def test_retired_ab_can_never_awaken_a_monster(self):
        self.lua.execute("""
        run.environment.hiddenBoss.triggerIds={A=true,B=true}
        assert(not _DungeonExplorationRulesLogic:ShouldActivateHiddenBoss(run))
        assert(not _DungeonExplorationRulesLogic:RegisterHiddenBossSealTrigger(run,'A','old','A','old').activated)
        assert(not _DungeonExplorationRulesLogic:RegisterHiddenBossSealTrigger(run,'B','old','A','old').activated)
        assert(not run.environment.hiddenBoss.active)
        """)

    def test_victory_grants_one_crystal_and_receipt_replay_does_not_duplicate(self):
        self.lua.execute("""
        local loser={partyId='R',supply=0,maxSupply=100,recoveredResources={schemaVersion=2}}
        party.supply=0;party.maxSupply=100;party.recoveredResources={schemaVersion=2}
        local plan={schemaVersion=2,algorithm='manual-rival-plunder-v2',battleKey='battle-1',
          winnerPartyId='P',loserPartyId='R',supplyAmount=0,itemUnits=0,
          resources={schemaVersion=2},progressionItemUnits=0,treasureKey=false}
        assert(_ManualExplorationActivityDomainLogic:ApplyRivalPlunderPlan(run,party,loser,plan).ok)
        assert(altar:CountOffering(party,'resentment_crystal')==1)
        assert(_ManualExplorationActivityDomainLogic:ApplyRivalPlunderPlan(run,party,loser,plan).ok)
        assert(altar:CountOffering(party,'resentment_crystal')==1)
        plan.battleKey='battle-2'
        assert(_ManualExplorationActivityDomainLogic:ApplyRivalPlunderPlan(run,party,loser,plan).ok)
        assert(altar:CountOffering(party,'resentment_crystal')==2)
        """)


PORTS = r"""
altar=_HiddenBossAltarDomainLogic
_ExplorationRuleCatalogLogic={GetInteger=function(self,key) return authoredExplorationRules[key] or 100 end}
_ExplorationRunQueryLogic={GetNodeForRun=function(self,r,id) return r.frozenNodeLayout[id] end}
_DungeonContentRepositoryLogic={GetDungeonHiddenBossPool=function() return {{monsterId='ancient-fixture',weight=1,mobility=5}} end}
-- Altar-clock isolation: these runs have no earthquake or timed event effects.
_ManualExplorationEnvironmentDomainLogic={UpdateDungeonGlobalClocks=function() return {timeout=false} end,
 UpdateEarthquake=function() end}
_ManualExplorationPartyDomainLogic={IsGaugeFrozen=function() return false end}
_ExplorationResourceDeltaDomainLogic={ApplyThemeActionResult=function(self,p,r) if type(r)=='table' and r.supplyAfter~=nil then self:SetSupply(p,r.supplyAfter) end return r end,ExpireMobility=function() end,ExpireEventEffects=function() end,SetSupply=function(self,p,n)p.supply=n end}
_DimensionalInvasionDomainLogic={Advance=function() return {ok=true} end}
_ManualExplorationActivitySupportLogic={ValidateRivalPlunderTransfer=function()return {ok=true,orderedIds={},treasureKey=false}end}
_ManualRewardSummaryDomainLogic={GetOrderedResourceIds=function()return {}end}
collisions=0
_ManualExplorationHiddenBossDomainLogic={ApplyMoveAndResolveCollision=function(self,r,h,from,to)assert(to=='A');collisions=collisions+1;return 'NONE' end}
_AutoExplorationDecisionLogic={BtMoveToward=function(self,r,p,target,reason)return {command='MOVE_PARTY',targetNodeId=target,reason=reason}end}
party={partyId='P',nodeId='A',state='ACTIVE'}
run={seed=123,turn=10,elapsedTicks=100,dungeonTheme='FOREST',dungeonId='DUN_LOW_FOREST',
 graph={nodeOrder={'A','M'},hiddenBossNodeId='M'},
 frozenNodeLayout={A={nodeId='A',nodeType='ALTAR'},M={nodeId='M',nodeType='MONSTER'}},
 environment={hiddenBoss={active=false,defeated=false}},partyOrder={'P'},parties={P=party}}
altar:OpenAltar(run,party,run.frozenNodeLayout.A)
function give(id,n) assert(_ManualProgressionCargoSupportLogic:AddRecoveredItem(party,
 {kind='GATHERING_MATERIAL',templateId=id,quantity=n},'give:'..id).ok)end
"""

class AltarEncounterContractRegression(unittest.TestCase):
    def test_generated_altar_keeps_only_compatible_event_encounter(self):
        h = create_harness()
        h.load_class('DungeonCatalogLogic', {'ValidateNodeHandler'})
        h.load_class('HiddenBossAltarDomainLogic', {'PlaceAltar'})
        h.load_class('DeterministicRandomLogic', {'HashV1'})
        h.lua.execute('''
            local graph={nodeOrder={'S','E','B'}}
            local nodes={S={nodeType='START'},E={nodeType='EVENT',encounterId='EVENT_REF'},
                B={nodeType='BOSS'}}
            local counts={START=1,EVENT=1,BOSS=1}
            assert(_HiddenBossAltarDomainLogic:PlaceAltar(graph,nodes,counts,7)=='E')
            assert(nodes.E.nodeType=='ALTAR' and nodes.E.encounterId=='EVENT_REF')
            assert(counts.ALTAR==1 and counts.EVENT==0)
            local catalog=_DungeonCatalogLogic
            assert(catalog:ValidateNodeHandler(nodes.E,{handlerKind='EVENT'}))
            assert(not catalog:ValidateNodeHandler(nodes.E,nil))
            for _,kind in ipairs({'MONSTER','BOSS','FARMING','PORT','TREASURE','UNKNOWN'}) do
                assert(not catalog:ValidateNodeHandler(nodes.E,{handlerKind=kind,mobTier=kind}))
            end
            assert(catalog:ValidateNodeHandler({nodeType='EVENT'},{handlerKind='EVENT'}))
            assert(not catalog:ValidateNodeHandler({nodeType='BOSS'},{handlerKind='EVENT'}))
        ''')


class MobilityOwnershipRegression(unittest.TestCase):
    def test_grant_expiry_and_party_queries_share_bounded_projection_and_exact_deltas(self):
        h = create_harness()
        h.load_class('ExplorationResourceDeltaDomainLogic')
        load_neutral_personality(h)
        h.load_class('ManualExplorationPartyDomainLogic', {'GetPartySchemaMobility'})
        h.load_class('DungeonExplorationRulesSupportLogic', {'ClampInteger'})
        h.lua.execute('''
            _ExplorationRuleCatalogLogic={GetInteger=function(_,key)
                local values={BASIS_POINTS_FULL=10000,PERCENT_FULL=100,
                    MOBILITY_BASE=8,MOBILITY_AGI_OFFSET=1,MOBILITY_AGI_STEP=10,MOBILITY_STEP_GAIN=1,
                    MOBILITY_BASE_MIN=1,MOBILITY_BASE_MAX=10,MOBILITY_RATIO_MIN_BP=0,MOBILITY_RATIO_MAX_BP=10000}
                if values[key]~=nil then return values[key] end
                if key=='MOBILITY_FINAL_MIN' then return 1 end
                if key=='MOBILITY_FINAL_MAX' then return 10 end
                if key=='RESOURCE_DELTA_RETAINED' then return authoredExplorationRules[key] end
                error(key)
            end,GetThemeRules=function(_,theme)assert(theme=='LAVA');return {mobilityBp=10000}end}
            _DungeonExplorationRulesLogic={GetPartyMobility=function(_,snapshots,theme)
                assert(theme=='LAVA' and snapshots[1].mobility==8)
                return snapshots[1].mobility
            end}
            local delta=_ExplorationResourceDeltaDomainLogic
            local party={mobility=8,supply=4,snapshots={{stats={agi=1}}}}
            local run={elapsedTicks=5,dungeonTheme='LAVA'}
            delta:GrantMobility(run,party,5,2)
            assert(party.mobility==10 and party.mobilityEffects[1].expiresTick==7)
            assert(party.resourceDeltas[1].amount==2)
            delta:GrantMobility(run,party,-2,0)
            assert(party.mobility==10 and #party.resourceDeltas==1)
            assert(_ManualExplorationPartyDomainLogic:GetPartySchemaMobility(party,'LAVA')==10)
            run.elapsedTicks=6;delta:ExpireMobility(run,party)
            assert(#party.mobilityEffects==2 and party.mobility==10)
            run.elapsedTicks=7;delta:ExpireMobility(run,party)
            assert(#party.mobilityEffects==1 and party.mobility==6)
            assert(party.resourceDeltas[2].before==10 and party.resourceDeltas[2].amount==-4)
            delta:ExpireMobility(run,party)
            assert(#party.resourceDeltas==2)
            delta:GrantMobility(run,party,0,1);delta:GrantMobility(run,party,9,-1)
            assert(#party.mobilityEffects==1 and #party.resourceDeltas==2)
            delta:GrantMobility(run,party,-100,1)
            assert(party.mobility==1)
            run.elapsedTicks=8;delta:ExpireMobility(run,party)
            assert(party.mobility==6 and party.resourceDeltas[4].amount==5)
            delta:SetSupply(party,9);delta:SetSupply(party,9)
            assert(party.supply==9 and #party.resourceDeltas==5)
            for index,row in ipairs(party.resourceDeltas) do assert(row.sequence==index) end
        ''')


if __name__ == "__main__":
    unittest.main()
