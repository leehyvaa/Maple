"""Actual minigame transitions through ActiveRun UoW and atomic-save failure recovery.

Lua 5.4 host tests, not Maker or real reconnect tests. Native storage/JSON,
reward rules/bundle values, projection, combat/NPC advance and world services
are explicit ports. Command/token gates, TRAP/SITE mutations, payload publish,
UoW rollback, dirty generations and write-result handling execute authored code.
"""
import csv
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / ".builder-work/ui-review-deps"))
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class MinigamePersistenceRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = create_harness()
        cls.lua = cls.h.lua
        cls.lua.globals().json_equivalent = lambda left, right: json.loads(left) == json.loads(right)
        for name, methods in {
            "ManualExplorationApplicationLogic": {"ManualCommand", "Failure", "Result"},
            "PlayerRunStateComponent": {"Hydrate", "GetData", "RestorePayload", "CreateWorkingCopy",
                "ApplyManualCommand", "EncodeData", "Success", "Failure", "BuildClientRun", "ProjectClientManual"},
            "PlayerRunStateSupportLogic": {"SupportApplyManualCommand", "SupportRecoverPendingRivalBattle",
                "SupportBuildManualCommandResult", "SupportFinalizeManualCommandSettlement", "SupportHandleManualCombatReplay"},
            "ManualExplorationLogic": {"ApplyCommand", "EnsureActivityToken"},
            "ManualExplorationCommandDomainLogic": {"ApplyCommand", "SupportApplyCommandCore",
                "ValidateApplyCommandPreconditions", "ResolvePendingActivityGateCode", "GetCommandAllowList",
                "ExecuteApplyCommandAction", "ExecuteMiniGameCommand", "ReplaceTableContents", "AppendTrace", "Failure"},
            "ManualExplorationActivityDomainLogic": {"EnsureActivityToken", "ParseMiniGameArgument",
                "ResolveMiniGameActivity", "ApplyMiniGameSiteRewards", "SupportApplyFarmingResourceStage",
                "GetObstacleRewardPenaltyBp", "BuildMiniGameRewardResult"},
            "PlayerRunStateClientProjectionSupportLogic": {"CopyClientSafe", "ProjectClientPendingActivity"},
            "PlayerDBManagerComponent": {"SaveDomainsAtomicAndWait", "MarkDomainsDirty", "BlockUnsafeSaves",
                "HandleTerminalLoadFailure"},
            "PlayerSaveCoordinatorComponent": None,
            "MasterDataValueLogic": {"CopyValue", "CopyJsonSafe", "ContainsEveryKey"},
        }.items():
            cls.h.load_class(name, methods)
        cls.h.load_class("ExplorationBattleReplayPersistenceLogic")
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs/PersistenceDomainData.csv").open(
                encoding="utf-8-sig", newline="") as rows:
            cls.descriptors = {r["domainKey"]: {
                "componentType": r["componentType"], "maxBytes": int(r["maxBytes"]),
                "warnBytes": int(r["warnBytes"])} for r in csv.DictReader(rows) if r["enabled"] == "true"}

    def setUp(self):
        self.lua.globals().test_descriptors = self.lua.table_from(self.descriptors, recursive=True)
        self.lua.execute("""
            writes, resolves, summaries, storage_mode, codec_failure = 0, 0, 0, "success", false
            security_error_logs = {}
            _PersistenceDomainRegistryLogic.ActiveRunKey = "ActiveRun"
            _PersistenceDomainRegistryLogic.GetStorageKeys = function() return {"ActiveRun"} end
            _PersistenceDomainRegistryLogic.GetDescriptor = function(self, key) return test_descriptors[key] end
            -- ActiveRun codec is outside this test; preserve the authored encoded payload exactly.
            _PersistenceDomainRegistryLogic.CollectPayloadsResult = function(self, entity, keys)
                assert(#keys == 1 and keys[1] == "ActiveRun")
                if codec_failure then return {ok=false, key="ActiveRun", code="TEST_CODEC_FAILURE"} end
                return {ok=true, values={ActiveRun=runState.PayloadJson}}
            end
            _AsyncSnapshotLogic = {CopyValue=function(self, value) return copy(value) end}
            _ExplorationRunVersionLogic = {GraphSchemaVersion=1, RunRuleVersion="fixture", RunRulesVersion="fixture"}
            _ManualExplorationRunDomainLogic = {EnsureGraphSchema=function() return true end}
            _ManualExplorationEnvironmentDomainLogic = {UpdateEarthquake=function() end, UpdateEnvironment=function() end}
            _DimensionalInvasionDomainLogic = {IsEroded=function() return false end,
                HasPendingPlayerBattle=function() return false end}
            _AutoExplorationPartyIdentityLogic = {TreatAsPlayerParty=function(self, run, party)
                return party.partyId == run.playerPartyId end}
            _ExplorationRunQueryLogic = {
                GetNodeForRun=function() return {nodeType="FARMING"} end,
                GetBossNodeId=function() return "BOSS" end,
                GetEncounterForRun=function() return {supplyDelta=2, traceDelta=1} end
            }
            _ManualExplorationPartyDomainLogic = {
                EnsureDiscoveredNodeTypes=function() end,
                FreezeActionGauge=function(self, run, party)
                    party.freezeCount=(party.freezeCount or 0)+1 end
            }
            _ManualExplorationNodeFunctionLedgerSupportLogic = {
                SupportReleaseGlobalNodeFunction=function(self, run) run.claimReleased=true end,
                SupportStartGlobalCooldown=function(self, run) run.cooldownStarted=true end
            }
            _ExplorationResourceDeltaDomainLogic = {SetSupply=function(self, party, amount) party.supply=amount end}
            _ExplorationJournalDomainLogic = {CommandKind=function() return "MINING" end, RecordOutcome=function() end}
            _ManualProgressionCargoSupportLogic = {MaterializePendingRewards=function() return {ok=true, added=0} end}
            _ManualExplorationLogic.GetNodeForRun = function() return {nodeType="FARMING"} end
            -- Keep this test at the persistence boundary; no NPC or combat scheduling is simulated.
            _ManualExplorationLogic.AdvanceUntilStop = function(self, run)
                return {ok=true, code="OK", stopReason="NONE", run=run} end
            _DungeonExplorationRulesLogic = {
                ResolveMiniGameEnvelope=function(self, seed, turn, node, kind, snapshots, grade, theme, score)
                    resolves=resolves+1
                    return {verifiedScore=score, success=true, requiredStat=1, primaryStat=1,
                        senseValue=1, successChanceBp=10000, roll=0} end,
                GetExplorationRequiredStat=function() return 1 end,
                GetMiniGameSenseModifierBp=function() return 0 end
            }
            _ManualRewardSummaryDomainLogic = {
                CaptureParty=function(self, party) return copy(party) end,
                BuildMiningResourceBundle=function() return {resources={low_ore=3}, totalUnits=3} end,
                AddRecoveredResources=function(self, party, values)
                    party.recoveredResources=party.recoveredResources or {}
                    for key, value in pairs(values) do
                        party.recoveredResources[key]=(party.recoveredResources[key] or 0)+value end
                end,
                TryBuildImmediateCandidate=function(self, kind, before, after)
                    if after.resourceScore == before.resourceScore then return {ok=true} end
                    return {ok=true, candidate={sourceKind=kind, rows={{quantity=3}}}} end,
                FinalizeImmediateCandidate=function(self, candidate, action, runId, version)
                    summaries=summaries+1
                    return {ok=true, summary={sourceKind=candidate.sourceKind, rows=candidate.rows,
                        sourceActionId=action, runId=runId, version=version}} end
            }
            -- Reward magnitude is a fixture input; test publication/rollback, not balance math.
            _ManualExplorationActivityDomainLogic.SupportComputeFarmingStagedReward = function()
                return {stagedReward=60, stageRewardBp=10000, miningEfficiencyBp=10000,
                    rareAwarded=false, extraBundleAwarded=false}
            end
            _ManualExplorationProjectionPolicyLogic = {
                ProjectClientManual=function(self, manual)
                    local party=manual.parties[manual.playerPartyId]
                    return {playerPartyId=manual.playerPartyId, parties={
                        [party.partyId]={partyId=party.partyId, resourceScore=party.resourceScore,
                            pendingActivity=_PlayerRunStateClientProjectionSupportLogic:ProjectClientPendingActivity(party.pendingActivity)}}}
                end
            }
            coordinator=setmetatable({WriteInProgress=false, OperationInProgress=false, Closing=false, BufferExplorationEnabled=false},
                {__index=_PlayerSaveCoordinatorComponent})
            manager=setmetatable({LoadComplete=true, LoadSucceeded=true, RequestReady=true,
                IsLoading=false, AutosaveTimerId=0}, {__index=_PlayerDBManagerComponent})
            runState=setmetatable({PayloadJson="", CachedJson="", CachedData=nil,
                ReconcileMemberIdentities=function() return {ok=true, changed=false} end},
                {__index=_PlayerRunStateComponent})
            owner={PlayerComponent={ProfileCode="minigame-profile", UserId="minigame-user"},
                GetComponent=function(self, name) return components[name] end}
            components={["script.PlayerDBManagerComponent"]=manager, ["script.PlayerSaveCoordinatorComponent"]=coordinator,
                ["script.PlayerRunStateComponent"]=runState, ["script.CharacterDataComponent"]={},
                ["script.PlayerResourceComponent"]={}}
            manager.Entity, coordinator.Entity, runState.Entity=owner, owner, owner
            coordinator:Initialize()
            _DataStorageService={GetUserDataStorage=function(self, profile)
                assert(profile=="minigame-profile")
                local s={TransactSetAndWait=function(self, values)
                    writes=writes+1
                    attempted=values.ActiveRun
                    assert(attempted~=nil and coordinator.WriteInProgress and coordinator.OperationInProgress)
                    if storage_mode=="exception" then error("native storage exception double") end
                    if storage_mode=="success" or storage_mode=="committed_ack_lost" then persisted=attempted end
                    if storage_mode=="timeout" or storage_mode=="committed_ack_lost" then return 1000004, nil end
                    if storage_mode=="incomplete_ack" then return 0, {} end
                    return 0, {"ActiveRun"}
                end}
                s.BatchSetAndWait = s.TransactSetAndWait
                s.TransactSetByInfoAndWait = s.TransactSetAndWait
                return s
            end}
            function begin_phase(phase)
                local party={partyId="P", nodeId="N", state="ACTIVE", supply=20, maxSupply=100, trace=0,
                    resourceScore=5, resourceClears=0, actionGauge=100, snapshots={{id="member"}},
                    recoveredResources={low_ore=2}, trapChecks={N={consumed=false}},
                    pendingActivity={kind="FARMING", nodeId="N", phase=phase, stage=1, siteKind="ORE",
                        activityToken="original-token", claimToken="claim-token", trapTriggered=false,
                        miniGameKind=phase=="TRAP" and "SPIKE_PATH" or "MINING", baseMiniGameKind="MINING"}}
                local data={state="ACTIVE_WAITING_INPUT", version=7, lastActionId="prior-action",
                    run={runId="run-1", ownerProfileCode="minigame-profile", state="ACTIVE_WAITING_INPUT",
                        version=7, seed=42, manual={playerPartyId="P", seed=42, turn=1, state="ACTIVE",
                            parties={P=party}, resourceStages={N=0}, nodeStates={schemaVersion=1},
                            environment={schemaVersion=1}, decisionTrace={{turn=0}}}}}
                before=_HttpService:JSONEncode(data)
                runState:Hydrate(before)
                persisted=before
                previousCache=runState:GetData()
                argument="original-token:"..party.pendingActivity.miniGameKind..":50"
            end
            function submit(action, version, arg)
                return coordinator:RunAccountOperation("TEST_MANUAL_COMMAND", false, function()
                    return _ManualExplorationApplicationLogic:ManualCommand(owner, "run-1",
                        "MINIGAME_COMPLETE", arg or argument, version or 7, action or "complete-action")
                end)
            end
            function reload_persisted()
                -- Hydrate an independent component as a local reconstruction; this is not native reconnect.
                local restored=setmetatable({PayloadJson="", CachedJson="", CachedData=nil,
                    ReconcileMemberIdentities=function() return {ok=true, changed=false} end},
                    {__index=_PlayerRunStateComponent})
                restored.Entity=owner
                restored:Hydrate(persisted)
                runState=restored
                components["script.PlayerRunStateComponent"]=restored
                manager.LoadComplete, manager.LoadSucceeded, manager.RequestReady=true, true, true
                coordinator:Initialize()
            end
            function assert_rolled_back()
                assert(runState.PayloadJson==before, "rollback changed canonical bytes")
                assert(runState:GetData()~=previousCache, "rollback retained decoded cache")
                assert(json_equivalent(_HttpService:JSONEncode(previousCache), before), "command mutated the prior read cache")
                local data=runState:GetData()
                assert(data.version==7 and data.lastActionId=="prior-action")
                assert(data.run.manual.parties.P.pendingActivity.activityToken=="original-token")
                assert(data.run.manual.parties.P.resourceScore==5 and data.run.manual.parties.P.recoveredResources.low_ore==2)
            end
        """)

    def test_trap_and_site_timeout_restore_whole_snapshot_and_block_replay(self):
        for phase in ("TRAP", "SITE"):
            with self.subTest(phase=phase):
                self.setUp()
                self.lua.globals().phase = phase
                self.lua.execute("""
                    begin_phase(phase); storage_mode="timeout"
                    local result=submit()
                    assert(not result.ok and result.code=="SAVE_FAILED" and result.version==7)
                    local dto=_HttpService:JSONDecode(result.payloadJson)
                    assert(dto.run==nil and dto.rewardSummary==nil and dto.replay==nil)
                    assert_rolled_back()
                    assert(not manager.RequestReady and not manager.LoadComplete and not manager.LoadSucceeded)
                    assert(coordinator:IsDirty() and writes==1 and summaries==0)
                    assert(not coordinator.OperationInProgress and not coordinator.WriteInProgress)
                    assert(submit().code=="PROFILE_NOT_LOADED" and writes==1)
                    reload_persisted(); storage_mode="success"
                    assert(submit().ok and writes==2 and runState:GetData().version==8)
                """)

    def test_incomplete_ack_and_exception_restore_without_unsafe_retry(self):
        for mode in ("incomplete_ack", "exception"):
            with self.subTest(mode=mode):
                self.setUp()
                self.lua.globals().mode = mode
                self.lua.execute("""
                    begin_phase("SITE"); storage_mode=mode
                    assert(submit().code=="SAVE_FAILED")
                    assert_rolled_back()
                    assert(not manager.RequestReady and writes==1 and summaries==0)
                    assert(submit().code=="PROFILE_NOT_LOADED" and writes==1)
                """)

    def test_prewrite_codec_failure_allows_safe_same_action_retry(self):
        self.lua.execute("""
            begin_phase("TRAP"); codec_failure=true
            assert(submit().code=="SAVE_FAILED")
            assert_rolled_back()
            assert(manager.RequestReady and writes==0 and summaries==0)
            codec_failure=false
            assert(submit().ok and writes==1)
            local data=runState:GetData()
            assert(data.version==8 and data.lastActionId=="complete-action")
            assert(data.run.manual.parties.P.pendingActivity.phase=="SITE")
        """)

    def test_committed_timeout_reloads_storage_and_deduplicates_both_phases(self):
        for phase in ("TRAP", "SITE"):
            with self.subTest(phase=phase):
                self.setUp()
                self.lua.globals().phase = phase
                self.lua.execute("""
                    begin_phase(phase); storage_mode="committed_ack_lost"
                    assert(submit().code=="SAVE_FAILED")
                    assert_rolled_back()
                    assert(persisted~=before and summaries==0 and writes==1)
                    reload_persisted(); storage_mode="success"
                    local loaded=runState.PayloadJson
                    local retry=submit()
                    assert(retry.ok and retry.version==8 and runState.PayloadJson==loaded)
                    assert(writes==1 and resolves==1 and summaries==0)
                """)

    def test_lost_success_response_does_not_repeat_site_rewards(self):
        self.lua.execute("""
            begin_phase("SITE")
            assert(submit().ok)
            local data=runState:GetData()
            assert(data.version==8 and data.lastActionId=="complete-action")
            assert(data.run.manual.parties.P.pendingActivity.kind=="NONE")
            assert(data.run.manual.parties.P.resourceScore==65 and data.run.manual.parties.P.recoveredResources.low_ore==5)
            assert(data.run.manual.parties.P.resourceClears==1 and data.run.manual.parties.P.freezeCount==1)
            assert(data.run.manual.resourceStages.N==1 and data.run.manual.claimReleased==true)
            assert(writes==1 and resolves==1 and summaries==1 and not coordinator:IsDirty())
            reload_persisted()
            assert(submit().ok and writes==1 and resolves==1 and summaries==1)
            assert(runState:GetData().run.manual.parties.P.recoveredResources.low_ore==5)
        """)

    def test_rotated_token_accepts_current_site_once_and_rejects_stale_token(self):
        self.lua.execute("""
            begin_phase("TRAP")
            assert(submit().ok and writes==1 and summaries==0)
            local activity=runState:GetData().run.manual.parties.P.pendingActivity
            assert(activity.phase=="SITE" and activity.activityToken~="original-token")
            local token=activity.activityToken
            assert(submit().ok and writes==1 and resolves==1)
            assert(submit("new-action", 7).code=="VERSION_CONFLICT")
            assert(submit("new-action", 8).code=="MINIGAME_ACTIVITY_TOKEN_INVALID")
            assert(writes==1 and resolves==1)
            assert(submit("site-action", 8, token..":MINING:50").ok)
            assert(writes==2 and resolves==2 and summaries==1 and runState:GetData().version==9)
        """)


if __name__ == "__main__":
    unittest.main(verbosity=2)
