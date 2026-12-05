"""A stored run keeps its start version and layout when later content appears."""
import csv
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness


class ContentPatchResume(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class("LiveAutoExplorationApplicationLogic", only={"BuildRun"})
        self.h.load_class("ManualExplorationRunDomainLogic", only={"ConfigureDungeonSession"})
        self.h.load_class("ContentBuildCatalogLogic")
        self.h.lua.execute("""
            _HeadlessCombatLogic={SimRuleVersion="V2-LIVE"}
            _ManualExplorationLogic={BalanceVersion="V2-LIVE", ContentVersion="V2-LIVE"}
        """)

    def test_added_dungeon_does_not_replace_a_stored_run(self):
        versions = self.h.lua.eval("""function()
            local owner={PlayerComponent={ProfileCode="profile"}}
            local stored={parties={player={nodeId="N1", pendingRewardId="reward-v1"}}, playerPartyId="player",
                dungeonId="DUN_LOW_FOREST", graph={graphId="GRAPH_39_LOWER", nodeOrder={"N1"}},
                contentVersion="V1", balanceVersion="V1", simRuleVersion="V1", runRulesVersion="V1",
                contentBundleId="bundle-v1", patchPolicyId="LAYOUT_FROZEN_UNRESOLVED_LIVE_V1",
                pendingChoiceId="choice-v1"}
            local run=_LiveAutoExplorationApplicationLogic:BuildRun(owner,
                {jobId="auto:1", seed=1, dungeonId="DUN_LOW_FOREST_B", snapshot={squadId="S", memberIds={"C"}}},
                {run=stored}, 2)
            return {run.dungeonId, run.manual.dungeonId, run.contentVersion, run.contentBundleId, run.patchPolicyId,
                run.manual.parties.player.nodeId, run.manual.graph.graphId, run.manual.pendingChoiceId,
                run.manual.parties.player.pendingRewardId}
        end""")()
        self.assertEqual(list(versions.values()), [
            "DUN_LOW_FOREST", "DUN_LOW_FOREST", "V1", "bundle-v1", "LAYOUT_FROZEN_UNRESOLVED_LIVE_V1",
            "N1", "GRAPH_39_LOWER", "choice-v1", "reward-v1"])

    def test_missing_version_stays_unknown_and_a_missing_definition_is_not_replaced(self):
        outcome = self.h.lua.eval("""function()
            local owner={PlayerComponent={ProfileCode="profile"}}
            local legacy={parties={player={nodeId="N9"}}, playerPartyId="player", dungeonId="DUN_OLD"}
            local run=_LiveAutoExplorationApplicationLogic:BuildRun(owner,
                {jobId="auto:old", seed=1, dungeonId="DUN_OLD", snapshot={squadId="S", memberIds={"C"}}},
                {run=legacy}, 2)
            _DungeonCatalogLogic={GetDungeon=function(self, id) return id=="DUN_LOW_FOREST" and {nodeMapId="GRAPH_39_LOWER"} or nil end}
            local payload={dungeonId="DUN_OLD", rewardId="reward-kept", energy=4, graph={graphId="GRAPH_OLD"}}
            local before=_HttpService:JSONEncode(payload)
            local refused=_ManualExplorationRunDomainLogic:ConfigureDungeonSession(payload, "DUN_OLD", "FOREST", "LOWER")
            return {run.contentVersion, run.balanceVersion, run.simRuleVersion, run.contentBundleId,
                run.patchPolicyId, refused.code, payload.dungeonId, payload.rewardId, payload.energy,
                payload.graph.graphId, before == _HttpService:JSONEncode(payload)}
        end""")()
        self.assertEqual(list(outcome.values()), [
            "LEGACY_UNKNOWN", "LEGACY_UNKNOWN", "LEGACY_UNKNOWN", "LEGACY_UNKNOWN", "LEGACY_UNKNOWN",
            "CONTENT_REFERENCE_UNRESOLVED", "DUN_OLD", "reward-kept", 4, "GRAPH_OLD", True])

    def test_cold_component_roundtrip_keeps_frozen_layout_reward_and_value_isolation(self):
        h = create_harness()
        h.load_class("PlayerRunStateComponent", only={
            "EncodeData", "Hydrate", "RestorePayload", "GetData", "CreateWorkingCopy"})
        h.lua.execute("""
            _MasterDataValueLogic={CopyJsonSafe=function(_,value) return value end}
            _ManualExplorationLogic={EnsureActivityToken=function() return false end}
            _PersistencePayloadCacheLogic={Resolve=function(_,_,payload)
                return _HttpService:JSONDecode(payload)
            end}
            local saved={schemaVersion=1,dataVersion=1,ownerProfileCode="profile",version=9,
                state="ACTIVE",run={runId="run-1",schemaVersion=1,ownerProfileCode="profile",
                state="ACTIVE",version=9,dungeonId="DUN_RETIRED",squadId="S",
                memberIds={"A","B","C"},rewardMode="STANDARD",
                contentVersion="V1",contentBundleId="bundle-v1",
                graph={graphId="GRAPH_OLD",nodeOrder={"N1"}},
                confirmedRewards={receiptId="reward-v1",gold=7},
                manual={playerPartyId="party",parties={party={snapshots={},nodeId="N1"}},
                    pendingChoiceId="choice-v1",preparedCombat={confirmed=true,encounter={monsters={
                        {monsterId="mon_slime",bookSkillId="skill_monster_mon_slime"},
                        {monsterId="mon_orange_mushroom",skills={{id="OLD_PATTERN"}}}
                    }}}}}}
            local writer=_PlayerRunStateComponent
            local bytes=writer:EncodeData(saved,"START_RUN")
            local cold={PayloadJson="",CachedJson="",CachedData=nil}
            setmetatable(cold,{__index=_PlayerRunStateComponent})
            cold:Hydrate(bytes)
            local loaded=cold:GetData()
            local draft=cold:CreateWorkingCopy()
            draft.run.confirmedRewards.gold=99
            draft.run.graph.nodeOrder[1]="CHANGED"
            local reread=cold:GetData()
            roundtrip={bytes==cold.PayloadJson,loaded.run.dungeonId,loaded.run.contentVersion,
                loaded.run.contentBundleId,loaded.run.graph.graphId,
                reread.run.confirmedRewards.gold,reread.run.graph.nodeOrder[1],
                reread.run.manual.pendingChoiceId,
                reread.run.manual.preparedCombat.encounter.monsters[1].bookSkillId,
                reread.run.manual.preparedCombat.encounter.monsters[2].bookSkillId == nil,
                reread.run.manual.preparedCombat.encounter.monsters[2].skills[1].id}
        """)
        self.assertEqual(list(h.lua.globals().roundtrip.values()), [
            True, "DUN_RETIRED", "V1", "bundle-v1", "GRAPH_OLD", 7, "N1", "choice-v1",
            "skill_monster_mon_slime", True, "OLD_PATTERN"])

    def test_completed_settlement_retry_and_relogin_grant_nothing(self):
        self.h.load_class("SettlementLogic", only={"ResumeAll", "EnsureSettlement"})
        outcome = self.h.lua.eval("""function()
            grants = 0
            _SettlementLogic.ApplyCurrentStage = function()
                grants = grants + 1
                return {ok=true}
            end
            _ResourceEconomyCatalogLogic = {GetSettlementNumber=function() return 8 end}
            local run = {runId="run-v1", settlement={schemaVersion=1, settlementId="settlement:run-v1",
                state="COMPLETE", settlementAtUtcMs=1000, cargo={gold=7}, reportFacts={},
                appliedStages={schemaVersion=1}}}
            local domains = {resources={}, inventory={}, characters={}, history={}}
            local first = _SettlementLogic:ResumeAll(run, domains)
            local second = _SettlementLogic:ResumeAll(run, domains)
            local reloaded = _HttpService:JSONDecode(_HttpService:JSONEncode(run))
            local relogin = _SettlementLogic:ResumeAll(reloaded, domains)
            return {first.ok, second.ok, relogin.ok, grants, first.settlement.cargo.gold,
                reloaded.settlement.cargo.gold, reloaded.settlement.state}
        end""")()
        self.assertEqual(list(outcome.values()), [True, True, True, 0, 7, 7, "COMPLETE"])

    def test_run04_cold_handoff_and_settlement_keep_the_start_version(self):
        self.h.load_class("SettlementLogic", only={"ApplyCurrentStage"})
        self.h.load_class("SettlementRewardSupportLogic", only={
            "SupportApplyCurrentStage", "SupportUpdateHistory", "BuildHistorySummary"})
        with (Path(__file__).resolve().parents[4] / "RootDesk/MyDesk/Data/Catalogs/CharacterLifecycleRuleData.csv").open(
                encoding="utf-8-sig", newline="") as stream:
            self.h.lua.globals().historyMaxEntries = int(next(
                row for row in csv.DictReader(stream) if row["enabled"] == "true")["historyMaxEntries"])
        outcome = self.h.lua.eval("""function()
            local session={schemaVersion=1, jobId="auto:v1", finished=true, steps=1, acknowledgedBattles=0,
                summary={schemaVersion=1, playerMoveCount=0, rivalMoveCount=0, nodeResolutionCount=0,
                    miniGameCount=0, eventCount=0, combatCount=0, encounterCount=0, cooperationCount=0,
                    rivalBattleCount=0, obstacleRetryCount=0},
                run={playerPartyId="player", parties={player={nodeId="N1"}},
                    contentVersion="V1", balanceVersion="V1", simRuleVersion="V1", runRulesVersion="V1",
                    contentBundleId="bundle-v1", patchPolicyId="LAYOUT_FROZEN_UNRESOLVED_LIVE_V1",
                    dungeonId="DUN_LOW_FOREST"}}
            local checkpoint=_HttpService:JSONEncode(session)
            local cold=_HttpService:JSONDecode(checkpoint)
            local owner={PlayerComponent={ProfileCode="profile"}}
            local handed=_LiveAutoExplorationApplicationLogic:BuildRun(owner,
                {jobId="auto:v1", seed=1, dungeonId="DUN_LOW_FOREST_B", snapshot={squadId="S", memberIds={"C"}}},
                cold, 4)
            local historyData={schemaVersion=1, dataVersion=1, entries={schemaVersion=1}}
            _SettlementRewardPolicyLogic={
                GetExplorationParty=function() return nil end,
                FinishStage=function(_, settlement, _, nextState) settlement.state=nextState end}
            _CharacterLifecycleCatalogLogic={GetLifecycleRule=function() return nil end}
            _MasterDataValueLogic.CopyJsonSafe=function(_, value) return value end
            local settlement={state="UPDATE_HISTORY", settlementId=handed.settlementId, settlementAtUtcMs=1,
                reportFacts={}, cargo={gold=0}}
            local domains={
                resources={CreateWorkingCopy=function() return {} end},
                inventory={}, characters={},
                history={CreateWorkingCopy=function() return historyData end, ReplaceData=function() end}}
            local before=_HttpService:JSONEncode(historyData)
            local rejected=_SettlementLogic:ApplyCurrentStage(handed, settlement, domains)
            assert(not rejected.ok and rejected.code=='CHARACTER_LIFECYCLE_RULE_MISSING')
            assert(settlement.state=='UPDATE_HISTORY' and before==_HttpService:JSONEncode(historyData))
            -- Version retention is the success path; a required catalog outage must not masquerade as it.
            _CharacterLifecycleCatalogLogic.GetLifecycleRule=function()return {historyMaxEntries=historyMaxEntries}end
            local applied=_SettlementLogic:ApplyCurrentStage(handed, settlement, domains)
            assert(applied.ok,applied.code)
            local recorded=historyData.entries[handed.settlementId]
            return {applied.ok, cold.run.contentVersion, handed.contentVersion, handed.balanceVersion,
                handed.simRuleVersion, handed.runRulesVersion, handed.contentBundleId,
                recorded.contentVersion, recorded.balanceVersion, recorded.runRulesVersion}
        end""")()
        self.assertEqual(list(outcome.values()), [
            True, "V1", "V1", "V1", "V1", "V1", "bundle-v1", "V1", "V1", "V1"])

    def test_saved_placement_stays_while_the_next_live_pool_choice_changes(self):
        self.h.load_class("ExplorationRunQueryLogic", only={"GetNodeForRun"})
        self.h.load_class("DungeonEventLogic", only={"SelectEvent"})
        self.h.load_class("DungeonContentRepositoryLogic", only={"GetEventPool", "GetEventPoolWeights"})
        self.h.load_class("DungeonCatalogLogic", only={"GetMonsterPool"})
        outcome = self.h.lua.eval("""function()
            _DimensionalInvasionDomainLogic={IsEroded=function() return false end}
            _DungeonExplorationRulesLogic={HashDeterministic=function() return 0 end}
            _ExplorationRuleCatalogLogic={GetInteger=function(_, key)
                local values={MANUAL_BP_FULL=10000, MANUAL_EVENT_POOL_TURN_SALT=1,
                    MANUAL_EVENT_PICK_TURN_SALT=1, ROLL_PERCENT_TO_BP=1}
                return values[key] or 0
            end}
            local events=_DungeonEventLogic
            events.IsEventCandidateEligible=function() return true end
            events.GetGoodEventWeightRateBp=function() return 10000 end
            local repository=_DungeonContentRepositoryLogic
            repository.EnsureLoaded=function() return true end
            repository.EventPools={DUN_LOW_FOREST={themeWeight=1, commonWeight=0,
                THEME={{data={eventId="evt_v1", choices={{nature="BAD"}}}, weight=1}}, COMMON={}}}
            local catalog=_DungeonCatalogLogic
            catalog.MonsterPoolsByDungeon={DUN_LOW_FOREST={"mon_v1"}}
            local run={dungeonId="DUN_LOW_FOREST", seed=1, turn=2,
                frozenNodeLayout={N1={nodeId="N1", nodeType="EVENT", eventId="evt_v1", monsterId="mon_v1"}}}
            local party={nodeId="N1", snapshots={}}
            local placed=_ExplorationRunQueryLogic:GetNodeForRun(run, party.nodeId)
            repository.EventPools.DUN_LOW_FOREST.THEME={{data={eventId="evt_v2", choices={{nature="BAD"}}}, weight=1}}
            catalog.MonsterPoolsByDungeon.DUN_LOW_FOREST={"mon_v2"}
            local picked=events:SelectEvent(run, party, party.nodeId)
            local again=_ExplorationRunQueryLogic:GetNodeForRun(run, party.nodeId)
            local liveMonsters=catalog:GetMonsterPool(run.dungeonId)
            return {placed.eventId, placed.monsterId, party.nodeId, again.eventId, again.monsterId,
                picked.data.eventId, liveMonsters[1]}
        end""")()
        self.assertEqual(list(outcome.values()), ["evt_v1", "mon_v1", "N1", "evt_v1", "mon_v1", "evt_v2", "mon_v2"])

    def test_event_pool_fallback_preserves_eligibility_weights_and_roll_boundaries(self):
        self.h.load_class("DungeonEventLogic", only={"SelectEvent", "IsEventCandidateEligible"})
        self.h.lua.execute('''
            _ExplorationRuleCatalogLogic={GetInteger=function(_,key)
                local values={MANUAL_BP_FULL=10000,MANUAL_EVENT_POOL_TURN_SALT=1,
                    MANUAL_EVENT_PICK_TURN_SALT=1,ROLL_PERCENT_TO_BP=100}
                assert(values[key],key);return values[key] end}
            local events=_DungeonEventLogic
            events.GetGoodEventWeightRateBp=function()return 15000 end
            _DungeonExplorationRulesLogic={HashDeterministic=function(_,seed,salt)
                return string.sub(salt,1,11)=='EVENT_POOL:' and poolRoll or pickRoll end}
            _ManualExplorationEnvironmentDomainLogic={IsEarthquakeActive=function()return false end,
                SupportCollectEarthquakeEdgeCandidates=function()return {} end,
                CanTriggerEarthquake=function(self,run) return not self:IsEarthquakeActive(run)
                    and #self:SupportCollectEarthquakeEdgeCandidates(run)>0 end}
            local good={id='good',choices={{nature='GOOD'}}}
            local bad={id='bad',choices={{nature='BAD'}}}
            local blocked={
                {weight=100,data={id='seal',hiddenBossTriggerId='used',choices={{nature='GOOD'}}}},
                {weight=100,data={id='empower',containsEmpowerBossOp=true,choices={{nature='GOOD'}}}},
                {weight=100,data={id='quake',containsEarthquakeOp=true,choices={{nature='GOOD'}}}}}
            local choices={{data=good,weight=2},{data=bad,weight=4}}
            local pools={THEME=choices,COMMON=choices}
            _DungeonContentRepositoryLogic={GetEventPoolWeights=function()return {themeWeight=50}end,
                GetEventPool=function(_,dungeonId,kind)assert(dungeonId=='DUN_LOW_FOREST');return pools[kind]end}
            local party={snapshots={},nodeId='N1'}
            local run={dungeonId='DUN_LOW_FOREST',seed=5,turn=9,
                environment={bossDefeated=true,hiddenBoss={triggerIds={used=true}}},
                eventHistory={schemaVersion=2,consumed={schemaVersion=1,legacy=true},rows={{eventId='old'}}}}
            for _,initial in ipairs({'THEME','COMMON'}) do
                poolRoll=initial=='THEME' and 4999 or 5000
                for _,fallback in ipairs({false,true}) do
                    pools.THEME=choices;pools.COMMON=choices
                    if fallback then pools[initial]=blocked end
                    local expected=fallback and (initial=='THEME' and 'COMMON' or 'THEME') or initial
                    for _,roll in ipairs({0,2,3,6}) do
                        pickRoll=roll
                        local picked=events:SelectEvent(run,party,'N1')
                        assert(picked.poolKind==expected and picked.totalWeight==7 and picked.eventRoll==roll)
                        assert(picked.poolRoll==poolRoll and picked.goodEventWeightRateBp==15000)
                        assert(picked.data.id==(roll<3 and 'good' or 'bad'))
                        assert(picked.selectedWeight==(roll<3 and 3 or 4))
                        assert(choices[1].weight==2 and choices[2].weight==4)
                        assert(run.eventHistory.consumed.legacy and #run.eventHistory.rows==1)
                    end
                end
            end
            pools.THEME=blocked;pools.COMMON=blocked
            assert(events:SelectEvent(run,party,'N1')==nil)
        ''')

    def test_missing_dungeon_start_keeps_payload_checkpoint_energy_and_reward(self):
        self.h.load_class("PlayerRunStateSupportLogic", only={"SupportStartRun"})
        self.h.load_class("PlayerRunStateComponent", only={"Failure"})
        outcome = self.h.lua.eval("""function()
            _DungeonCatalogLogic={GetDungeon=function() return nil end}
            local data={version=3, state="NONE", lastActionId="prior", checkpoint="ckpt-v1",
                rewardId="reward-v1", energy=4}
            local resources={energy=4}
            local before=_HttpService:JSONEncode(data)
            local beforeResources=_HttpService:JSONEncode(resources)
            local runState=setmetatable({PayloadJson=before},{__index=_PlayerRunStateComponent})
            local result=_PlayerRunStateSupportLogic:SupportStartRun(data, {}, runState, "profile", 3,
                "start-v2", "DUN_MISSING", "S", nil, nil, nil, nil, resources, "STANDARD", {}, nil)
            return {result.ok, result.mutated, result.code, result.payloadJson == nil,
                before==_HttpService:JSONEncode(data), data.checkpoint, data.rewardId, data.energy,
                beforeResources==_HttpService:JSONEncode(resources), runState.PayloadJson==before}
        end""")()
        self.assertEqual(list(outcome.values()), [
            False, False, "DUNGEON_INVALID", True, True, "ckpt-v1", "reward-v1", 4, True, True])

    def test_versioned_unsupported_policy_cold_load_does_not_write(self):
        h = create_harness()
        h.load_class("ContentBuildCatalogLogic")
        h.load_class("PlayerRunStateComponent", only={
            "EncodeData", "Hydrate", "RestorePayload", "CreateWorkingCopy", "MigrateToCurrent"})
        outcome = h.lua.eval("""function()
            _ManualExplorationLogic={EnsureActivityToken=function() return false end}
            local saved={schemaVersion=1,dataVersion=1,ownerProfileCode="profile",version=4,
                state="ACTIVE",checkpoint="ckpt-v1",energy=4,
                reward={receiptId="receipt-v1",gold=7},
                run={runId="run-1",schemaVersion=1,ownerProfileCode="profile",state="ACTIVE",
                    version=4,dungeonId="DUN_LOW_FOREST",patchPolicyId="FUTURE_POLICY_V2",
                    manual={nodeLayoutVersion=2,patchPolicyId="FUTURE_POLICY_V2",
                        parties={player={nodeId="N1"}},playerPartyId="player"}}}
            local bytes=_HttpService:JSONEncode(saved)
            local cold=setmetatable({PayloadJson="",CachedJson="",CachedData=nil},{__index=_PlayerRunStateComponent})
            cold:Hydrate(bytes)
            local result=cold:MigrateToCurrent()
            local after=_HttpService:JSONDecode(cold.PayloadJson)
            return {result.ok, result.changed, result.code, cold.PayloadJson==bytes,
                after.checkpoint, after.energy, after.reward.receiptId, after.reward.gold,
                after.run.manual.layoutRecoveryRequired==nil}
        end""")()
        self.assertEqual(list(outcome.values()), [
            False, False, "UNSUPPORTED_PATCH_POLICY", True, "ckpt-v1", 4, "receipt-v1", 7, True])

    def test_non_string_policy_cold_load_keeps_original_json_and_receipt(self):
        h = create_harness()
        h.load_class("ContentBuildCatalogLogic")
        h.load_class("PlayerRunStateComponent", only={
            "EncodeData", "Hydrate", "RestorePayload", "CreateWorkingCopy", "MigrateToCurrent"})
        outcome = h.lua.eval("""function()
            _ManualExplorationLogic={EnsureActivityToken=function() return false end}
            local function reject(saved)
                local bytes=_HttpService:JSONEncode(saved)
                local cold=setmetatable({PayloadJson="",CachedJson="",CachedData=nil},{__index=_PlayerRunStateComponent})
                cold:Hydrate(bytes)
                local result=cold:MigrateToCurrent()
                local after=_HttpService:JSONDecode(cold.PayloadJson)
                return result.ok==false and result.changed==false and result.code=="UNSUPPORTED_PATCH_POLICY"
                    and cold.PayloadJson==bytes and after.reward.receiptId=="receipt-v1" and after.reward.gold==7
            end
            local saved={schemaVersion=1,dataVersion=1,ownerProfileCode="profile",version=4,
                state="ACTIVE",checkpoint="ckpt-v1",energy=4,reward={receiptId="receipt-v1",gold=7},
                run={runId="run-1",schemaVersion=1,ownerProfileCode="profile",state="ACTIVE",version=4,
                    dungeonId="DUN_LOW_FOREST",patchPolicyId="LAYOUT_FROZEN_UNRESOLVED_LIVE_V1",
                    manual={nodeLayoutVersion=2,patchPolicyId=4,
                        parties={player={nodeId="N1"}},playerPartyId="player"}}}
            local manualNumber=reject(saved)
            saved.run.manual.patchPolicyId="LAYOUT_FROZEN_UNRESOLVED_LIVE_V1"
            saved.run.patchPolicyId={id="not-a-string"}
            local runObject=reject(saved)
            saved.run.patchPolicyId="FUTURE_POLICY_V2"
            saved.run.manual.nodeLayoutVersion=nil
            local versionlessFuture=reject(saved)
            return {manualNumber, runObject, versionlessFuture}
        end""")()
        self.assertEqual(list(outcome.values()), [True, True, True])

    def test_legacy_nil_version_and_unknown_policy_keep_layout_recovery(self):
        h = create_harness()
        h.load_class("ContentBuildCatalogLogic")
        h.load_class("PlayerRunStateComponent", only={
            "EncodeData", "RestorePayload", "CreateWorkingCopy", "MigrateToCurrent",
            "HasCompleteFrozenManualLayout"})
        outcome = h.lua.eval("""function()
            _ExplorationCombatDefeatDomainLogic={MigrateLegacyCombatDefeatState=function()
                return {ok=true, changed=false} end}
            _ManualExplorationRivalPlunderPolicyLogic={EnsureRivalPlunderPolicy=function()
                return {ok=true, changed=false} end}
            _ManualRewardSummaryDomainLogic={EnsureRunRecoveredResourcesForRun=function()
                return {ok=true, changed=false} end}
            local function migrate(saved)
                local cold=setmetatable({PayloadJson=_HttpService:JSONEncode(saved),CachedJson="",CachedData=nil},
                    {__index=_PlayerRunStateComponent})
                local result=cold:MigrateToCurrent()
                local data=_HttpService:JSONDecode(cold.PayloadJson)
                return {result.ok, result.code, data.run.manual.layoutRecoveryRequired==true,
                    data.run.manual.layoutRecoveryCode}
            end
            local base={schemaVersion=1,dataVersion=1,ownerProfileCode="profile",version=1,state="ACTIVE",
                checkpoint="ckpt-old",energy=2,reward={receiptId="receipt-old",gold=1},
                run={runId="run-old",schemaVersion=1,settlement={cargo={gold=1}},
                    manual={parties={player={nodeId="N9"}},playerPartyId="player"}}}
            local nilVersion=migrate(base)
            base.run.manual.nodeLayoutVersion=2
            base.run.manual.patchPolicyId="LEGACY_UNKNOWN"
            base.run.patchPolicyId="LEGACY_UNKNOWN"
            local unknown=migrate(base)
            base.run.manual.patchPolicyId=nil
            base.run.patchPolicyId=nil
            local emptyPolicy=migrate(base)
            base.run.manual.patchPolicyId="LAYOUT_FROZEN_UNRESOLVED_LIVE_V1"
            base.run.patchPolicyId="LAYOUT_FROZEN_UNRESOLVED_LIVE_V1"
            local current=migrate(base)
            return {nilVersion[1], nilVersion[2], nilVersion[3], nilVersion[4],
                unknown[1], unknown[2], unknown[3],
                emptyPolicy[1], emptyPolicy[2],
                current[1], current[2], current[3]}
        end""")()
        self.assertEqual(list(outcome.values()), [
            True, "OK", True, "RECOVERY_REQUIRED",
            True, "OK", True,
            True, "OK",
            True, "OK", True])


if __name__ == "__main__":
    unittest.main(verbosity=2)
