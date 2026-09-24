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
            local applied=_SettlementLogic:ApplyCurrentStage(handed, settlement, {
                resources={CreateWorkingCopy=function() return {} end},
                inventory={}, characters={},
                history={CreateWorkingCopy=function() return historyData end, ReplaceData=function() end}})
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
            _ManualRewardSummaryDomainLogic={EnsureRunRecoveredResources=function()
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

    def test_run04_real_start_checkpoint_cold_takeover_settlement_keeps_start_version(self):
        """RUN04: authored auto start, checkpoint save/load, V2 cold takeover, one settlement grant.

        DataService rows and DataStorage/endgame snapshot IO are host ports. Start, checkpoint
        codec, cold load, takeover, and settlement stage methods stay the authored implementations.
        """
        root = Path(__file__).resolve().parents[4]
        catalog_dir = root / "RootDesk/MyDesk/Data/Catalogs"
        h = create_harness()
        selections = {
            "MasterDataValueLogic": None,
            "AsyncSnapshotLogic": None,
            "ExplorationRunVersionLogic": None,
            "ExplorationFrozenLayoutSupportLogic": {"BuildGraphFromLayoutSnapshot", "ValidateFrozenLayoutNodes",
                "ValidateFrozenLayoutAdjacency", "ValidateFrozenLayoutReachability", "ValidateFrozenLayoutSnapshot",
                "BuildFrozenInitialEnvironment", "ValidateSessionNodeLayoutGraphShape", "ValidateSessionNodeLayoutGraphNodes",
                "ValidateSessionNodeLayoutGraphEdges", "ValidateSessionNodeLayoutGraph", "ApplyFrozenDispatchSnapshot"},
            "DungeonExplorationRulesSupportLogic": None,
            "DungeonExplorationRulesLogic": None,
            "AutoExplorationSimulationLogic": None,
            "ManualExplorationRunDomainLogic": None,
            "ManualExplorationRunEnvironmentSchemaSupportLogic": None,
            "ManualExplorationPartyDomainLogic": None,
            "ManualExplorationRivalPlunderPolicyLogic": {"CreateRivalPlunderPolicy"},
            "ExplorationCombatDefeatDomainLogic": {"CreateCombatDefeatPolicy", "CreateLegacyCombatDefeatPolicy",
                "ValidateCombatDefeatPolicy", "ValidateCombatDefeatContainers", "EnsureCombatDefeatPolicy"},
            "ManualExplorationActivityDomainLogic": {"EnsureActivityToken"},
            "TreasureChestDomainLogic": None,
            "ExplorationPartyHpDomainLogic": None,
            "FixedPointMathLogic": None,
            "ExplorationRunQueryLogic": None,
            "DimensionalInvasionDomainLogic": {"IsEroded"},
            "ManualRewardSummaryDomainLogic": {"CreateRecoveredResources", "GetOrderedResourceIds"},
            "ManualProgressionCargoSupportLogic": None,
            "DeterministicRandomLogic": None,
            "PendingJobSupportLogic": None,
            "PendingJobComponent": None,
            "LiveAutoExplorationApplicationLogic": {"Initialize", "SaveSession", "PrepareSession",
                "WritePreparedSession", "LoadSession", "IsInlineCheckpoint", "CanStartJournal",
                "TakeOver", "BuildRun", "MaterializeTakeoverProgression", "DeleteSupersededReplays",
                "ReplayReferences"},
            "ExplorationCheckpointStorageLogic": None,
            "LiveExplorationCheckpointStorageLogic": None,
            "ExplorationCheckpointCodecLogic": None,
            "ExplorationResultCodecLogic": None,
            "ExplorationRuleCatalogLogic": None,
            "ExplorationRuleCatalogLoaderLogic": None,
            "ExplorationRuleCatalogLoaderSupportLogic": None,
            "ExplorationRuleCatalogParseLogic": None,
            "AutoExplorationPolicyCatalogLogic": None,
            "AutoExplorationPolicyScalarSchemaSupportLogic": None,
            "AutoExplorationLogic": {"BuildDungeonLayoutSnapshotForSession", "BuildEquipmentSkillSummary"},
            "AutoExplorationDecisionLogic": None,
            "RivalEncounterPolicyLogic": None,
            "DungeonContentRepositoryLogic": None,
            "DungeonContentRepositoryLoaderLogic": None,
            "DungeonContentRepositoryParseLogic": None,
            "ExplorationResourceDeltaDomainLogic": None,
            "ManualExplorationLogic": {"GetPartyCountForDungeon", "BuildGeneratedRivalSnapshots"},
            "FacilityJobApplicationLogic": {"StartAutoExploration", "StartAutoExplorationMode",
                "FinalizeUnitOfWork", "Result"},
            "AutoSnapshotRetentionLogic": {"EnsurePolicy", "EnsureBuckets", "TrimSummaryHistory", "Cleanup"},
            "CommerceEntitlementLogic": {"GetAutoSlotStatus", "GetDungeonModifiers"},
            "CommerceEntitlementDomainLogic": {"GetAutoSlotStatus", "CountActiveAutoJobs", "GetDungeonModifiers"},
            "EntitlementStateDomainLogic": None,
            "SharedStoragePolicyCatalogLogic": None,
            "SnapshotMatchCatalogLogic": None,
            "CharacterDataComponent": {"GetData", "CreateWorkingCopy", "RestorePayload", "ReplaceData",
                "FindCharacter", "GetEligibility", "SetRunLock", "BuildCombatantSnapshot", "ValidatePayload",
                "ValidateCharacter", "IsNonNegativeInteger"},
            "CharacterDataSupportLogic": {"FindCombatantCharacter", "BuildCombatSkillSlotContext",
                "BuildCombatantSnapshotCore", "ApplyCombatantPowerAndAppearance",
                "FinalizeCombatantCombatStats", "BuildCombatantSnapshot"},
            "CharacterDomainLogic": None,
            "CharacterGenerationCatalogLogic": None,
            "CharacterAvatarPartCatalogSupportLogic": None,
            "SquadDataComponent": {"GetData", "FindSquad", "ResolveDispatchSquad"},
            "PlayerInventoryComponent": {"GetData", "GetEquippedStatBonuses", "GetEquippedCombatBonuses",
                "ProjectCombatSnapshot", "BuildEquipmentExplorationModifiers", "MergeExplorationModifiers"},
            "PlayerInventorySupportLogic": {"BuildEquippedCombatBonuses"},
            "PlayerResourceComponent": {"GetData", "CreateWorkingCopy", "RestorePayload", "ReplaceData",
                "ApplySupportPayload", "ConsumeRewardCharge", "PrepareForPersistence", "IsNonNegativeInteger"},
            "PlayerDBManagerComponent": {"SaveDomainsAtomicAndWait", "MarkDomainsDirty", "BlockUnsafeSaves"},
            "PlayerSaveCoordinatorComponent": None,
            "LiveOpsJournalStorageLogic": None,
            "OperatorOperationReceiptLogic": {"Normalize", "ValidKey"},
            "PersistencePayloadCodecLogic": None,
            "PersistenceTextKeyCodecLogic": None,
            "PersistenceCodecAliasCatalogLogic": None,
            "PersistenceDomainRegistryLogic": None,
            "PersistenceDomainRegistrySupportLogic": None,
            "LeagueApplicationLogic": {"PreserveClaimedRunBeforeDispatch"},
            "ManualExplorationApplicationLogic": {"Failure", "Result"},
            "PlayerRunStateComponent": None,
            "ManualExplorationProjectionPolicyLogic": None,
            "ExplorationJournalDomainLogic": None,
            "ManualExplorationNodeFunctionLedgerSupportLogic": None,
            "PlayerRunStateClientProjectionSupportLogic": None,
            "SettlementLogic": {"ResumeAll", "EnsureSettlement", "ApplyCurrentStage"},
            "SettlementRewardSupportLogic": None,
            "SettlementRewardPolicyLogic": None,
            "CharacterPersistencePolicyLogic": None,
            "CharacterProgressionRepositoryLogic": None,
            "CharacterLifecycleCatalogLogic": None,
            "ResourceEconomyCatalogLogic": None,
            "ResourceEconomyCatalogSupportLogic": None,
            "ResourceLedgerCatalogLogic": None,
            "ValidationResultLogic": None,
            "CalendarRuleCatalogLogic": None,
            "SkillGrowthRuleCatalogLogic": None,
            "UniqueSkillEvolutionCatalogLogic": None,
            "SkillDefinitionCatalogLogic": None,
            "SkillCompatibilityCatalogLogic": None,
            "MonsterSkillCatalogLogic": None,
            "SkillSelectionPolicyLogic": None,
            "PersonalityPolicyLogic": None,
            "PersonalityCatalogLogic": None,
            "CombatFormulaLogic": {"ComputeMaxHp", "ComputeAttack", "ComputeMagic"},
            "CombatDefinitionRepositoryLogic": None,
            "CombatRuntimeCatalogLogic": None,
            "CombatSkillCatalogLogic": None,
            "SkillCatalogCodecLogic": None,
            "AppearanceCodeLogic": None,
            "CharacterAppearanceGenerationSupportLogic": None,
            "AvatarEquipmentAppearanceLogic": None,
            "PresentationAssetCatalogLogic": None,
            "DataSetManifestCatalogLogic": None,
            "SystemTextCatalogLogic": None,
            "HeadlessCombatLogic": set(),
            "ContentBuildCatalogLogic": None,
            "ExplorationTestOverrideLogic": None,
            "SharedEndgameStorageLogic": None,
            "SharedEndgameStorageSupportLogic": None,
        }
        for name, methods in selections.items():
            h.load_class(name, methods)
        source = (root / "RootDesk/MyDesk/Exploration/Domain/ExplorationFrozenLayoutSupportLogic.mlua").read_text(
            encoding="utf-8-sig")
        metadata = re.search(
            r'^\tmethod table ApplyFrozenDispatchMetadata\(table run, table layout, table frozenInput\)\s*\n'
            r'(.*?)^\tend\s*\n\s*@ExecSpace\("ServerOnly"\)\s*\n\tmethod table ApplyFrozenDispatchSnapshot\(',
            source, re.M | re.S)
        self.assertIsNotNone(metadata)
        h.lua.globals()._ExplorationFrozenLayoutSupportLogic.ApplyFrozenDispatchMetadata = h.lua.eval(
            "function(self, run, layout, frozenInput)\n" + metadata[1] + "\nend")
        tables = {}

        def dataset(name):
            if name not in tables:
                with (catalog_dir / f"{name}.csv").open(encoding="utf-8-sig", newline="") as stream:
                    entries = list(csv.DictReader(stream))
                tables[name] = h.lua.table_from({
                    "GetRowCount": lambda _, count=len(entries): count,
                    "GetCell": lambda _, index, column, rows=entries: rows[index - 1].get(column, ""),
                })
            return tables[name]

        g = h.lua.globals()
        g._DataService = h.lua.table_from({"GetTable": lambda _, name: dataset(name)})
        g._GameDataRepositoryLogic = h.lua.table_from({"GetTable": lambda _, name: dataset(name)})
        numbers = {}
        with (catalog_dir / "PlayerResourceRuleData.csv").open(encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream):
                if row["enabled"] == "true":
                    numbers[row["ruleId"]] = int(row["numberValue"])
        self.assertGreaterEqual(numbers["ENERGY_COST_PER_EXPEDITION"], 1)
        g.energyCost = numbers["ENERGY_COST_PER_EXPEDITION"]
        g.energyMax = numbers["ENERGY_MAX"]
        g.energyRechargeInterval = numbers["ENERGY_RECHARGE_INTERVAL_MS"]
        h.lua.execute(r"""
            observedLogs = {}
            function log(message) table.insert(observedLogs, tostring(message)) end
            function log_error(message) table.insert(observedLogs, "ERR " .. tostring(message)) end
            function log_warning(message) table.insert(observedLogs, "WARN " .. tostring(message)) end
            function wait() end
            _ExplorationJournalStorageLogic = nil
            assert(_PersistenceRuntimePolicyCatalogLogic:EnsureLoaded())
            assert(_ResourceEconomyCatalogLogic:EnsureLoaded())
            assert(_CalendarRuleCatalogLogic:EnsureLoaded())
            assert(_CharacterProgressionRepositoryLogic:EnsureLoaded())
            assert(_CharacterLifecycleCatalogLogic:EnsureLoaded())
            assert(_ExplorationRuleCatalogLogic:EnsureLoaded())
            assert(_AutoExplorationPolicyCatalogLogic:EnsureLoaded())
            assert(_SharedStoragePolicyCatalogLogic:EnsureLoaded())
            assert(_SnapshotMatchCatalogLogic:EnsureLoaded())
            assert(_MonetizationCatalogLogic:EnsureLoaded())
            assert(_DataSetManifestCatalogLogic:GetDeclaredMinimum("PersistenceDomainData") >= 1)
            assert(_PersistenceDomainRegistryLogic:EnsureLoaded())
            _PresentationAssetCatalogLogic.IsServer = function() return true end
            _MonsterSkillCatalogLogic.IsServer = function() return true end
            _HeadlessCombatLogic.IsReady = true
            _HeadlessCombatLogic.SimRuleVersion = 'SIM_V1'
            local nodes = {N1={nodeId='N1', nodeType='START', deterministicSalt=1},
                N2={nodeId='N2', nodeType='START', deterministicSalt=2},
                N3={nodeId='N3', nodeType='BOSS', deterministicSalt=3},
                N4={nodeId='N4', nodeType='MONSTER', hiddenBossAnchor=true, encounterId='E_MONSTER', deterministicSalt=4},
                N5={nodeId='N5', nodeType='TREASURE', deterministicSalt=5}}
            local graph = {graphId='FIXTURE_GRAPH', partyCount=2, nodeCount=5,
                nodeOrder={'N1','N2','N3','N4','N5'}, startOrder={'N1','N2'}, bossNodeId='N3', hiddenBossNodeId='N4',
                activeNodes={N1=true, N2=true, N3=true, N4=true, N5=true},
                adjacency={N1={'N2'}, N2={'N1','N3'}, N3={'N2','N4'}, N4={'N3','N5'}, N5={'N4'}},
                edgeOrder={{fromNodeId='N1', toNodeId='N2', edgeId='E12', cost=1},
                    {fromNodeId='N2', toNodeId='N3', edgeId='E23', cost=1},
                    {fromNodeId='N3', toNodeId='N4', edgeId='E34', cost=1},
                    {fromNodeId='N4', toNodeId='N5', edgeId='E45', cost=1}},
                presentationNodes={{nodeId='N1', presentationOrder=1, presentationKey='N1'},
                    {nodeId='N2', presentationOrder=2, presentationKey='N2'},
                    {nodeId='N3', presentationOrder=3, presentationKey='N3'},
                    {nodeId='N4', presentationOrder=4, presentationKey='N4'},
                    {nodeId='N5', presentationOrder=5, presentationKey='N5'}},
                presentationEdges={{edgeId='E12', fromNodeId='N1', toNodeId='N2'}}}
            local dungeon = {dungeonId='DUN_LOW_FOREST', displayName='Forest', nodeMapId=graph.graphId,
                themeId='FOREST', grade='LOWER', gradeOrder=1, partyCount=2, enabled=true, recommendedPower=100}
            _DungeonCatalogLogic = {
                GetDungeon=function(_, id) return id == dungeon.dungeonId and dungeon or nil end,
                GetGraph=function() return graph end,
                GetNode=function(_, id) return nodes[id] end,
                GetEncounter=function(_, id)
                    if id == 'E_MONSTER' then return {encounterId=id, handlerKind='MONSTER'} end
                end,
                ValidateNodeHandler=function() return true end,
                BuildEnvironmentDeclarationForLayout=function()
                    return {schemaVersion=1, earthquake={enabled=false, edgeIds={}}, fog={enabled=false}, obstacles={}}
                end
            }
            _LiveOpsObservationLogic = {ObserveCommit=function() end}
            _LiveOpsAnalyticsLogic = {ObserveCommit=function() end}
            _OperatorPlayerDirectoryLogic = {NoteAccountChanged=function() end}
            local function character(id)
                return {characterId=id, displayName=id, baseName=id, templateId='tpl', promotion=0, level=1,
                    exp=0, overflowExp=0, potential=0, ability=6,
                    stats={str=1, agi=1, int=1, vit=1, sense=1, luck=1},
                    skillSlots={slot1='', slot2='', slot3='', slot4='', slot5=''},
                    uniqueSkillId='unique_v2_ignition', uniqueSkillLevel=1,
                    growthPolicy={kind='BALANCED'}, injury={severity='NONE', healCompleteAtUtcMs=0},
                    runLockId='', instructorId='', equipmentVersion=0, skillFailStreak=0,
                    skillFragments=0, retired=false, appearance={}}
            end
            local characterJson = _HttpService:JSONEncode({schemaVersion=2, dataVersion=1,
                characters={character('A'), character('B'), character('C')}})
            local squadJson = _HttpService:JSONEncode({schemaVersion=1, dataVersion=1,
                squads={{squadId='S1', memberIds={'A','B','C'}, version=1}}})
            local resourceJson = _HttpService:JSONEncode({schemaVersion=4, dataVersion=1, gold=0,
                wallet=_ResourceEconomyCatalogLogic:BuildInitialWallet(),
                energy={current=energyMax, max=energyMax, nextRechargeAtUtcMs=0,
                    rechargeIntervalMs=energyRechargeInterval},
                appliedOps={schemaVersion=1}, appliedOpOrder={'__ORDER_SENTINEL__'},
                financialOps={schemaVersion=1}, energySpendAmounts={schemaVersion=1},
                energyRefunds={schemaVersion=1},
                progressionPity={schemaVersion=1, midPromotionSealFailures=0, highAscensionCoreFailures=0},
                tutorialState={schemaVersion=1, flowId='INTRO', stepId='START', completed=false,
                    skipped=false, grantGeneration=1, rewardGranted=false},
                audioSettings={schemaVersion=1, masterVolume=1, bgmVolume=1, sfxVolume=1},
                displaySettings={schemaVersion=1, reducedMotion=false},
                convenience={schemaVersion=1, monthlyPass={expiresAtUtcMs=0, lastDailyGrantDay=-1},
                    cosmetics={schemaVersion=1}, champions={schemaVersion=1,
                        titles={schemaVersion=1}, claims={schemaVersion=1}}}})
            local runJson = _HttpService:JSONEncode({schemaVersion=1, ownerProfileCode='profile-1',
                version=1, state='NONE', dataVersion=1, run={runId=''}})
            local pendingJson = _HttpService:JSONEncode({schemaVersion=1, dataVersion=1, jobs={schemaVersion=1}})
            local inventoryJson = _HttpService:JSONEncode({schemaVersion=1, equippedByCharacter={}})
            characters = setmetatable({PayloadJson=characterJson, CachedJson='', CachedData=nil},
                {__index=_CharacterDataComponent})
            squads = setmetatable({PayloadJson=squadJson, CachedJson='', CachedData=nil}, {__index=_SquadDataComponent})
            resources = setmetatable({PayloadJson=resourceJson, CachedJson='', CachedData=nil},
                {__index=_PlayerResourceComponent})
            runState = setmetatable({PayloadJson=runJson, CachedJson='', CachedData=nil},
                {__index=_PlayerRunStateComponent})
            pending = setmetatable({PayloadJson=pendingJson, CachedJson='', CachedData=nil, _T={}},
                {__index=_PendingJobComponent})
            inventory = setmetatable({PayloadJson=inventoryJson, CachedJson='', CachedData=nil},
                {__index=_PlayerInventoryComponent})
            manager = setmetatable({LoadComplete=true, LoadSucceeded=true, RequestReady=true, LoadAttempt=1,
                BlockUnsafeSaves=function(self, reason) self.blocked = reason end},
                {__index=_PlayerDBManagerComponent})
            coordinator = _PlayerSaveCoordinatorComponent
            coordinator._T = {accountLayout={bundles={}, confirmed={}}}
            owner = {Id='owner-1', PlayerComponent={UserId='user-1', ProfileCode='profile-1'},
                GetComponent=function(_, name)
                    if name == 'script.PlayerCoreDataComponent' then
                        return {GetOrCreatePublicOwnerId=function() return 'public-owner' end}
                    end
                    if name == 'script.PlayerRunStateComponent' then return runState end
                    if name == 'script.SquadDataComponent' then return squads end
                    if name == 'script.CharacterDataComponent' then return characters end
                    if name == 'script.PlayerInventoryComponent' then return inventory end
                    if name == 'script.PendingJobComponent' then return pending end
                    if name == 'script.PlayerResourceComponent' then return resources end
                    if name == 'script.PlayerDBManagerComponent' then return manager end
                    if name == 'script.PlayerSaveCoordinatorComponent' then return coordinator end
                end}
            manager.Entity = owner
            coordinator.Entity = owner
            runState.Entity = owner
            characters.Entity = owner
            resources.Entity = owner
            pending.Entity = owner
            stored = {}
            local function page(keys)
                local items = {}
                for _, key in ipairs(keys) do
                    if stored[key] ~= nil then
                        table.insert(items, {KeyInfo={Key=key}, Value=stored[key]})
                    end
                end
                return {IsLastPage=true, GetCurrentPageDatas=function() return items end}
            end
            storage = {
                SetAndWait=function(_, key, raw) stored[key] = raw; return 0 end,
                BatchSetAndWait=function(_, values)
                    local keys = {}
                    for key, raw in pairs(values) do stored[key] = raw; table.insert(keys, key) end
                    return 0, keys
                end,
                BatchGetAndWait=function(_, keys) return 0, page(keys) end,
                BatchDeleteAndWait=function(_, keys)
                    for _, key in ipairs(keys) do stored[key] = nil end
                    return 0, keys
                end
            }
            storage.TransactSetByInfoAndWait = function(_, values)
                local plain = {}
                for info, raw in pairs(values) do plain[info.Key] = raw end
                local code, keys = storage:BatchSetAndWait(plain)
                local infos = {}
                for _, key in ipairs(keys) do table.insert(infos, {Key=key}) end
                return code, infos
            end
            _DataStorageService = {GetUserDataStorage=function(_, profile)
                assert(profile == 'profile-1')
                return storage
            end}
            DataStorageKeyInfo = function(key) return {Key=key, Tag=''} end
            coordinator:Initialize()
            startRules = _ExplorationRunVersionLogic.RunRulesVersion
            startContent = _ManualExplorationLogic.ContentVersion
            startBalance = _ManualExplorationLogic.BalanceVersion
            startSim = _HeadlessCombatLogic.SimRuleVersion
            startBundle = _ContentBuildCatalogLogic:GetContentBundleId()
            startPolicy = _ContentBuildCatalogLogic:GetPatchPolicyId()
            local beforeEnergy = resources:CreateWorkingCopy().energy.current
            local started = _FacilityJobApplicationLogic:StartAutoExploration(
                owner, 'S1', 'DUN_LOW_FOREST', 'SAFE', 'run04-start', '')
            startOk = started.ok
            startCode = started.code
            afterEnergy = resources:CreateWorkingCopy().energy.current
            local pendingData = pending:GetData()
            local job = nil
            for _, candidate in pairs(pendingData.jobs or {}) do
                if type(candidate) == 'table' and candidate.jobId ~= nil then job = candidate end
            end
            assert(job ~= nil and type(job.liveCheckpoint) == 'table')
            pending._T.liveAutoSessions = {}
            _ExplorationRunVersionLogic.RunRulesVersion = 'V2-LIVE'
            _ManualExplorationLogic.ContentVersion = 'V2-LIVE'
            _ManualExplorationLogic.BalanceVersion = 'V2-LIVE'
            _HeadlessCombatLogic.SimRuleVersion = 'V2-LIVE'
            _ContentBuildCatalogLogic.ContentBundleId = 'bundle-v2'
            _ContentBuildCatalogLogic.PatchPolicyId = 'V2-LIVE'
            local loaded = _LiveAutoExplorationApplicationLogic:LoadSession(owner, job)
            loadOk = loaded.ok
            loadCode = loaded.code
            local coldRun = loaded.ok and loaded.value.run or {}
            coldRules = coldRun.runRulesVersion
            coldContent = coldRun.contentVersion
            coldBundle = coldRun.contentBundleId
            coldPolicy = coldRun.patchPolicyId
            local takeover = _LiveAutoExplorationApplicationLogic:TakeOver(
                owner, pending, pending:GetData(), job, loaded.value, 'run04-takeover')
            takeoverOk = takeover.ok
            takeoverCode = takeover.code
            assert(takeover.ok, tostring(takeover.code))
            local handed = runState:GetData().run or {}
            assert(type(handed.memberIds) == 'table', tostring(handed.runId))
            handedRules = handed.runRulesVersion
            handedContent = handed.contentVersion
            handedBalance = handed.balanceVersion
            handedSim = handed.simRuleVersion
            handedBundle = handed.contentBundleId
            handedPolicy = handed.patchPolicyId
            transferred = handed.transferredFromAuto == true
            handed.rewardMode = 'PRACTICE'
            handed.settlement = {schemaVersion=1, settlementId='settlement:' .. handed.runId,
                state='GRANT_RESOURCES', settlementAtUtcMs=1000,
                cargo={schemaVersion=1, gold=7, expPerCharacter=0, walletRewards={schemaVersion=1}},
                reportFacts={}, appliedStages={schemaVersion=1}}
            local domains = {resources=resources, inventory=inventory, characters=characters,
                history={CreateWorkingCopy=function(self)
                    self.data = self.data or {schemaVersion=1, dataVersion=1, entries={schemaVersion=1}}
                    return self.data
                end, ReplaceData=function(self, data) self.data = data end}}
            local first = _SettlementLogic:ResumeAll(handed, domains)
            local goldAfter = resources:CreateWorkingCopy().gold
            local entry = domains.history.data.entries[handed.settlement.settlementId]
            local coldRetry = _HttpService:JSONDecode(_HttpService:JSONEncode(handed))
            local second = _SettlementLogic:ResumeAll(coldRetry, domains)
            local goldRetry = resources:CreateWorkingCopy().gold
            local entryRetry = domains.history.data.entries[handed.settlement.settlementId]
            outcome = {startOk, startCode, beforeEnergy - afterEnergy, loadOk, loadCode,
                coldRules == startRules, coldContent == startContent,
                coldBundle == startBundle, coldPolicy == startPolicy, takeoverOk, takeoverCode,
                handedRules == startRules, handedContent == startContent,
                handedContent ~= 'V2-LIVE', handedBalance == startBalance,
                handedSim == startSim, handedBundle == startBundle, handedPolicy == startPolicy, transferred,
                first.ok, first.code, first.settlement.state, goldAfter, second.ok,
                second.settlement.state, goldRetry == goldAfter, entry ~= nil,
                entry.runRulesVersion == startRules, entry.contentVersion == startContent,
                entryRetry.sequence == entry.sequence}
        """)
        g = h.lua.globals()
        self.assertTrue(g.startOk, (g.startCode, list(g.observedLogs.values())[-12:]))
        self.assertEqual(g.startCode, "OK")
        self.assertEqual(g.outcome[3], g.energyCost)
        self.assertTrue(g.loadOk, g.loadCode)
        self.assertEqual(list(g.outcome.values())[5:], [
            True, True, True, True, True, "OK",
            True, True, True, True, True, True, True, True,
            True, "OK", "COMPLETE", 7, True,
            "COMPLETE", True, True, True, True, True])


if __name__ == "__main__":
    unittest.main(verbosity=2)
