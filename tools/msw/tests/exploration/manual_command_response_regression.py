"""Exercise authored manual-response serialization with explicit command/storage ports.

The command effect is a controlled fixture; the support result builder, component
payload publication, application, UoW rollback and client projections are authored
methods. This does not verify Maker RPC transport or live DataStorage behavior.
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
LOCAL_DEPS = ROOT / ".builder-work" / "ui-review-deps"
if LOCAL_DEPS.is_dir():
    sys.path.insert(0, str(LOCAL_DEPS))
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class ManualCommandResponseRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = create_harness()
        # Danger skulls (2026-10-24) are covered by exploration_danger_sense_regression.py.
        cls.h.lua.execute("_ExplorationDangerSensePolicyLogic = {BuildAdjacentDangerReads = function() return {tier = 'NONE', reads = {}} end, BuildSenseReadout = function() return nil end}")
        cls.lua = cls.h.lua
        cls.h.load_class("MasterDataValueLogic", {"CopyValue", "CopyJsonSafe"})
        cls.h.load_class("ExplorationResultCodecLogic")
        cls.h.load_class("ManualExplorationApplicationLogic")
        cls.h.load_class("ExplorationBattleReplayPersistenceLogic")
        cls.h.load_class("PendingJobSupportLogic", {"SupportCaptureEquipmentReservation"})
        cls.h.load_class("PlayerRunStateComponent", {"BuildSupportHandle",
            "ApplyManualCommand", "ChooseNode", "CreateWorkingCopy", "RestorePayload", "GetData",
            "EncodeData", "BuildPersistenceData", "Success", "Failure", "BuildClientRun", "BuildClientData", "ProjectClientManual",
            "EnsureEphemeralRuntimeState", "IsEphemeralHeader", "BuildEphemeralHeader",
            "PrepareEphemeralRuntime", "PublishEphemeralRuntime", "GetEphemeralRuntimeData",
            "CheckExplorationEquipmentReservation",
            "CreateEphemeralRuntimeWorkingCopy", "ReplaceEphemeralRuntimeData", "GetAuthoritativeRunData",
        })
        cls.h.load_class("PlayerRunStateSupportLogic", {"SupportApplyManualCommand", "SupportBuildManualCommandResult",
            "SupportAcknowledgeBattleReplay"})
        cls.lua.execute('actualApplyManualCommand = _PlayerRunStateSupportLogic.SupportApplyManualCommand')
        cls.h.load_class("PlayerRunStateClientProjectionSupportLogic")
        # Live checkpoint/bag fixtures share this harness and also exercise the
        # real materializers; a projection-only cached class disables those tests.
        cls.h.load_class("ManualProgressionCargoSupportLogic")
        cls.h.classes.pop("PlayerClientSnapshotProjectorLogic", None)
        cls.h.load_class("PlayerClientSnapshotProjectorLogic", {"BuildManualRunDetailJson"})
        cls.h.load_class("ManualExplorationProjectionPolicyLogic", {"ProjectClientCombatDefeat"})
        cls.h.load_class("ExplorationRunQueryLogic", {"IsPlayerTerminalForSettlement"})
        cls.lua.execute('terminalSettlementPredicate = _ExplorationRunQueryLogic.IsPlayerTerminalForSettlement')

    def setUp(self):
        self.lua.execute("""
            security_error_logs = {}
            save_ok, save_calls, finalize_calls = true, 0, 0
            saved_payload, save_reason, marked_keys = nil, nil, nil
            _PersistenceDomainRegistryLogic.ActiveRunKey = "ActiveRun"
            _ManualRewardSummaryDomainLogic = {
                GetOrderedResourceIds = function() return { "gold" } end,
                FinalizeImmediateCandidate = function(self, candidate, actionId, runId, version)
                    finalize_calls = finalize_calls + 1
                    return { ok = true, summary = { schemaVersion = 1, sourceKind = "MINIGAME",
                        runId = runId, version = version, rows = candidate.rows } }
                end
            }
            _TreasureChestDomainLogic = { HasKey = function() return false end }
            _ExplorationJournalDomainLogic = {
                ProjectFootprints = function() return {} end,
                ProjectOwnFootprints = function() return {} end
            }
            _ExplorationPartyHpDomainLogic = {
                BuildOrderedMemberHpSummary = function()
                    return { ok = true, averageMemberHpPercent = 100, members = {} }
                end
            }
            _ManualExplorationNodeFunctionLedgerSupportLogic = {
                GetNodeFunctionStatus = function()
                    return { applicable = true, available = true, kind = "FARMING", siteKind = "MINING" }
                end,
                -- The graph's "!" port; this response test does not judge the mark.
                IsArrivalReady = function() return false end
            }
            _ManualExplorationPartyDomainLogic = {
                IsGaugeFrozen = function() return false end,
                GetGaugeFreezeRemainingTicks = function() return 0 end
            }
            _CharacterLifecycleCatalogLogic = { GetOrderedInjuryCauses = function() return {} end }
            _SystemTextCatalogLogic = { Get = function(self, key) return key end }
            _RivalEncounterPolicyLogic = { GetKnownRivalNodeId = function() return "" end }
            _ExplorationRunQueryLogic = {
                IsPlayerTerminalForSettlement = terminalSettlementPredicate,
                BuildAvailableMoves = function() return { { nodeId = "N02" } } end,
                GetNodeForRun = function(self, manual, nodeId) return manual.graph.nodeLayout[nodeId] end,
                GetBossNodeId = function() return "" end,
                -- Fixed-seat fixture: no RANDOM seats in this layout.
                IsRandomNode = function() return false end
            }
            _AsyncSnapshotLogic = { CopyValue = function(self, value) return copy(value) end }
            owner = { Id = "manual-response-owner", PlayerComponent = { ProfileCode = "private-owner-profile" } }
            manager = { LoadComplete = true, LoadSucceeded = true,
                MarkDomainsDirty = function(self, keys) marked_keys = copy(keys) end,
                SaveDomainsAtomicAndWait = function(self, keys, reason)
                    save_calls = save_calls + 1
                    save_reason = reason
                    attempted_payload = runState.PayloadJson
                    if save_ok then saved_payload = attempted_payload end
                    return save_ok
                end
            }
            coordinator = { WriteInProgress = false }
            replay_records, replay_save_ok = {}, true
            replay_read_calls, replay_read_ok = 0, true
            _SharedEndgameStorageLogic = {
                SaveUserJson = function(self, entity, key, value)
                    if not replay_save_ok then return { ok = false, code = "REPLAY_SAVE_FAILED" } end
                    replay_records[key] = copy(value)
                    return { ok = true, code = "OK" }
                end,
                LoadUserJson = function(self, entity, key)
                    replay_read_calls = replay_read_calls + 1
                    if not replay_read_ok then return { ok = false, code = "REPLAY_READ_FAILED" } end
                    return { ok = replay_records[key] ~= nil, value = copy(replay_records[key]), code = "REPLAY_MISSING" }
                end,
                DeleteUserJson = function(self, entity, key) replay_records[key] = nil; return { ok = true } end,
            }
            runState = setmetatable({ Entity = owner, PayloadJson = "", CachedJson = "", _T = {} },
                { __index = _PlayerRunStateComponent })
            runState.ReconcileMemberIdentities = function() return { ok = true, changed = false } end
            -- Abandon reads first-expedition eligibility; this fixture already holds it, so no resources write joins.
            resources = {GetData = function() return {rewardClaims = {FIRST_NORMAL_ESCAPE = true}} end}
            characters = {}
            inventory = {GetData = function() return {items={}, equippedByCharacter={}} end}
            pending = {_T={}}
            local components = {
                ["script.PlayerDBManagerComponent"] = manager,
                ["script.PlayerSaveCoordinatorComponent"] = coordinator,
                ["script.PlayerRunStateComponent"] = runState,
                ["script.PlayerResourceComponent"] = resources,
                ["script.CharacterDataComponent"] = characters,
                ["script.PlayerInventoryComponent"] = inventory,
                ["script.PendingJobComponent"] = pending,
            }
            owner.GetComponent = function(self, name) return components[name] end
            initial = { schemaVersion = 1, dataVersion = 1, state = "ACTIVE_WAITING_INPUT",
                version = 4, lastActionId = "previous-action",
                run = { runId = "run-1", version = 4, state = "ACTIVE_WAITING_INPUT",
                    ownerProfileCode = "private-owner-profile", squadId = "squad-1", seed = 912345,
                    settlement = { hiddenLedger = "private-ledger" },
                    memberIds = { "C001", "C002", "C003" },
                    manual = { schemaVersion = 1, turn = 1, playerPartyId = "P01",
                        stopReason = "MINIGAME_REQUIRED", partyOrder = { "P01", "P02" },
                        parties = {
                            P01 = { partyId = "P01", nodeId = "N01", state = "ACTIVE",
                                snapshots = { { privateBuild = "private-player-snapshot" } },
                                recoveredResources = { gold = 2 }, visited = { N01 = true },
                                pendingActivity = { kind = "FARMING", phase = "SITE", siteKind = "MINING",
                                    miniGameKind = "MINING", activityToken = "public-current-token",
                                    rewardSeed = 823456, hiddenOutcome = "private-reward-outcome" } },
                            P02 = { partyId = "P02", nodeId = "N03", state = "ACTIVE",
                                snapshots = { { privateBuild = "private-rival-snapshot" } } }
                        },
                        graph = { nodeOrder = { "N01", "N02", "N03" },
                            adjacency = { N01 = { "N02" }, N02 = { "N01", "N03" }, N03 = { "N02" } },
                            nodeLayout = { N01 = { nodeType = "FARMING" }, N02 = { nodeType = "EVENT" },
                                N03 = { nodeType = "BOSS" } } },
                        trace = { "private-trace" }
                    }
                }
            }
            before_payload = _HttpService:JSONEncode(initial)
            runState:RestorePayload(before_payload)
            -- Bootstrap hydrates the aggregate before dispatch captures its equipment reservation.
            runState:EnsureEphemeralRuntimeState()
            -- All manual runs are ephemeral: the durable ActiveRun row holds only a header,
            -- while the live run lives in PlayerRunStateComponent RAM (_T.ephemeralRuns).
            local prepared = runState:PrepareEphemeralRuntime(initial, "MANUAL", "MANUAL", "", 1)
            assert(prepared.ok, "ephemeral runtime prepare failed: " .. tostring(prepared.code))
            runState:RestorePayload(prepared.headerJson)
            assert(runState:PublishEphemeralRuntime("run-1", prepared.token), "ephemeral publish failed")
            ephemeral_header = prepared.headerJson
            -- The ephemeral manual terminal branch settles a league entry inside the same command.
            _LeagueApplicationLogic = { SettleMatch = function() return { ok = true, code = "LEAGUE_NO_PENDING_MATCH" } end }
            _ExplorationSettlementServiceLogic = { ClaimManual = function(self, owner, profile, runId, version, actionId)
                local data = runState:GetAuthoritativeRunData(runId)
                return runState:Success(data.run, version, true) end }
            -- Controlled domain effect; all serialization/publication after it uses actual methods.
            _PlayerRunStateSupportLogic.SupportApplyManualCommand = function(self, data, entity, target,
                    profile, runId, command, argument, version, actionId)
                data.run.manual.parties.P01.recoveredResources.gold = 7
                local applied = { stopReason = "MINIGAME_REQUIRED",
                    lastEventResult = { code = "PUBLIC_EVENT", seed = 934567 },
                    rewardSummaryCandidate = { sourceKind = "MINIGAME", rows = {
                        { resourceId = "gold", quantity = 5 } } } }
                local replay = { winner = "PARTY", seed = 745678,
                    events = { { kind = "PUBLIC_REPLAY", snapshot = { private = true } } } }
                domain_result = self:SupportBuildManualCommandResult(data, target, applied, replay, command, actionId)
                return domain_result
            end
        """)

    def command(self, legacy=False):
        method = "ChooseNode(owner, 'run-1', 'N02', 4, 'action-1')" if legacy else (
            "ManualCommand(owner, 'run-1', 'MINIGAME_COMPLETE', "
            "'public-current-token:SUCCESS:100', 4, 'action-1')"
        )
        envelope = self.lua.eval("_ManualExplorationApplicationLogic:" + method)
        return envelope, json.loads(envelope.payloadJson)

    def assert_public_success(self, envelope, payload):
        self.assertTrue(envelope.ok)
        self.assertEqual(envelope.version, 5)
        self.assertTrue(envelope.updateActiveVersion)
        self.assertEqual(payload["run"]["runId"], "run-1")
        self.assertEqual(payload["run"]["version"], 5)
        # An ephemeral manual command that produces a replay stages a pending battle in RAM.
        self.assertNotEqual(payload["run"].get("pendingBattleId", ""), "")
        manual = payload["run"]["manual"]
        self.assertEqual(manual["parties"]["P01"]["pendingActivity"]["activityToken"], "public-current-token")
        self.assertEqual(manual["graph"]["nodeOrder"], ["N01", "N02"])
        self.assertNotIn("P02", manual["parties"])
        self.assertEqual(payload["replay"], {"winner": "PARTY", "events": [{"kind": "PUBLIC_REPLAY"}]})
        self.assertEqual(payload["lastEventResult"], {"code": "PUBLIC_EVENT"})
        self.assertEqual(payload["stopReason"], "MINIGAME_REQUIRED")
        self.assertNotIn("payloadJson", payload, "storage bytes must not be nested in the client response")
        self.assertNotIn("private-", envelope.payloadJson)

    def test_manual_success_publishes_public_projection_and_keeps_ephemeral_header(self):
        # No durable exploration writer: the live run stays in RAM (_T.ephemeralRuns) while the
        # persisted ActiveRun row keeps only an EPHEMERAL_RUN_V1 header.
        envelope, payload = self.command()
        header = json.loads(self.lua.globals().runState.PayloadJson)
        self.assertEqual(header["run"]["storageModel"], "EPHEMERAL_RUN_V1")
        self.assertEqual(header["run"]["ownerProfileCode"], "private-owner-profile")
        # The authoritative live run advanced in RAM and never touched the save coordinator.
        auth = self.lua.eval("runState:GetAuthoritativeRunData('run-1')")
        self.assertEqual(auth.version, 5)
        self.assertEqual(self.lua.globals().save_calls, 0)
        self.assertEqual(payload["rewardSummary"]["rows"], [{"resourceId": "gold", "quantity": 5}])
        self.assertEqual(self.lua.globals().finalize_calls, 1)
        self.assert_public_success(envelope, payload)

    def test_ephemeral_commands_skip_private_json_but_still_normalize_the_public_response(self):
        self.lua.execute('''
            local encode=runState.EncodeData
            function runState:EncodeData(data,source)
                assert(source~='MANUAL_COMMAND' or data.run.storageModel~='EPHEMERAL_RUN_V1',
                    'unused private runtime JSON must not be built')
                return encode(self,data,source)
            end
        ''')
        envelope,payload=self.command()
        self.assert_public_success(envelope,payload)
        self.assertIsNone(self.lua.globals().domain_result.payloadJson)

    def test_failed_replay_staging_restores_the_command_and_preserves_pending_receipts(self):
        self.lua.execute('''
            local data=runState:GetAuthoritativeRunData('run-1')
            data.receipts={rewardOnce=true};data.run.manual.parties.P01.shieldStacks={}
            rollbackBefore=copy(data)
            local apply=_PlayerRunStateSupportLogic.SupportApplyManualCommand
            _PlayerRunStateSupportLogic.SupportApplyManualCommand=function(self,draft,...)
                draft.run.manual.parties.P01.visited.N03=true
                return apply(self,draft,...)
            end
            _ExplorationBattleReplayPersistenceLogic.PrepareEphemeralOriginal=_ExplorationBattleReplayPersistenceLogic.PrepareEphemeral
            _ExplorationBattleReplayPersistenceLogic.PrepareEphemeral=function() return {ok=false,code='BATTLE_REPLAY_TOO_LARGE'} end
        ''')
        try:
            result=self.lua.eval("_ManualExplorationApplicationLogic:ManualCommand(owner,'run-1','MINIGAME_COMPLETE','public-current-token:SUCCESS:100',4,'action-1')")
            self.assertFalse(result.ok)
            self.assertEqual(result.code,'BATTLE_REPLAY_TOO_LARGE')
            self.assertEqual(
                json.loads(self.lua.eval("_HttpService:JSONEncode(runState:GetAuthoritativeRunData('run-1'))")),
                json.loads(self.lua.eval('_HttpService:JSONEncode(rollbackBefore)')))
            self.lua.execute('''
                local restored=runState:GetAuthoritativeRunData('run-1')
                assert(restored.receipts.rewardOnce and restored.version==4 and restored.lastActionId=='previous-action')
                assert(type(restored.run.manual.parties.P01.shieldStacks)=='table')
                assert(finalize_calls==0 and save_calls==0 and runState.PayloadJson==ephemeral_header)
                local public=runState:BuildClientRun(restored.run)
                assert(public.manual.graph.nodeLayout.N03==nil,'rolled-back visibility poisoned the projection cache')
            ''')
        finally:
            self.lua.execute('''
                _ExplorationBattleReplayPersistenceLogic.PrepareEphemeral=_ExplorationBattleReplayPersistenceLogic.PrepareEphemeralOriginal
                _ExplorationBattleReplayPersistenceLogic.PrepareEphemeralOriginal=nil
            ''')

    def test_legacy_command_builder_still_encodes_the_saved_shape(self):
        self.lua.execute('''
            local data=copy(initial)
            data.run.storageModel=nil
            local built=_PlayerRunStateSupportLogic:SupportBuildManualCommandResult(data,runState:BuildSupportHandle(),
                {stopReason='NONE'},nil,'WAIT','legacy-action')
            local saved=_HttpService:JSONDecode(built.payloadJson)
            assert(saved.version==5 and saved.lastActionId=='legacy-action')
            assert(saved.run.ownerProfileCode=='private-owner-profile' and saved.run.seed==912345)
            assert(saved.run.manual.parties.P02.snapshots[1].privateBuild=='private-rival-snapshot')
            local wire=_ManualExplorationApplicationLogic:Result(built)
            assert(string.find(wire.payloadJson,'private-',1,true)==nil)
        ''')

    def test_replay_is_json_safe_before_native_size_validation(self):
        self.lua.execute('''
            local apply=_PlayerRunStateSupportLogic.SupportApplyManualCommand
            _PlayerRunStateSupportLogic.SupportApplyManualCommand=function(...)
                local result=apply(...)
                result.replay.emptyOptional={}
                return result
            end
            local encode=_HttpService.JSONEncode
            _HttpService.JSONEncode=function(self,value)
                if value.battleId~=nil and value.replay~=nil then
                    assert(value.replay.emptyOptional==nil,'native JSONEncode rejects the empty optional branch')
                end
                return encode(self,value)
            end
        ''')
        envelope, payload = self.command()
        self.assertTrue(envelope.ok)
        self.assertNotIn('emptyOptional', payload['replay'])

    def test_legacy_choose_node_routes_through_the_ephemeral_move_party_command(self):
        # ChooseNode is now a thin alias: it forwards to ManualCommand(MOVE_PARTY) on the
        # ephemeral runtime and shares the same public response boundary.
        envelope, payload = self.command(legacy=True)
        self.assertEqual(self.lua.globals().save_calls, 0)
        auth = self.lua.eval("runState:GetAuthoritativeRunData('run-1')")
        self.assertEqual(auth.version, 5)
        self.assert_public_success(envelope, payload)

    def test_result_does_not_mutate_internal_result_or_remove_public_false(self):
        self.lua.execute("""
            input_result = { ok = true, code = "OK", version = 3, mutated = false,
                payloadJson = "private-storage-bytes", run = { runId = "run-2" },
                cancelled = false, lastEventResult = { triggerActivated = false }, optional = {} }
            response = _ManualExplorationApplicationLogic:Result(input_result)
        """)
        g = self.lua.globals()
        payload = json.loads(g.response.payloadJson)
        self.assertEqual(g.input_result.payloadJson, "private-storage-bytes")
        self.assertEqual(payload, {"ok": True, "code": "OK", "version": 3, "mutated": False,
                                 "run": {"runId": "run-2"}, "cancelled": False,
                                 "lastEventResult": {"triggerActivated": False}})

    def test_pending_battle_blocks_other_commands_and_rejects_unknown_runs(self):
        self.command()
        # A staged ephemeral battle blocks a different action id on the same run,
        blocked = self.lua.eval(
            "_ManualExplorationApplicationLogic:ManualCommand(owner, 'run-1', 'WAIT', '', 5, 'new-action')")
        self.assertFalse(blocked.ok)
        self.assertEqual(blocked.code, "BATTLE_REPLAY_PENDING")
        # while a run id that is not the live ephemeral runtime is not playable at all.
        unknown = self.lua.eval(
            "_ManualExplorationApplicationLogic:ManualCommand(owner, 'another-run', 'WAIT', '', 5, 'action-1')")
        self.assertFalse(unknown.ok)
        self.assertEqual(unknown.code, "EPHEMERAL_RUN_NOT_AVAILABLE")
        self.assertEqual(self.lua.globals().save_calls, 0)

    def test_acknowledgement_is_idempotent_and_does_not_repeat_rewards(self):
        _, first = self.command()
        self.lua.execute('_PlayerRunStateSupportLogic.SupportApplyManualCommand = actualApplyManualCommand')
        self.lua.globals().battleId = first['run']['pendingBattleId']
        wrong = self.lua.eval(
            "_ManualExplorationApplicationLogic:ManualCommand(owner, 'run-1', 'ACK_BATTLE_REPLAY', 'wrong', 5, 'ack-wrong')")
        self.assertEqual(wrong.code, 'BATTLE_REPLAY_ID_MISMATCH')
        ack = self.lua.eval(
            "_ManualExplorationApplicationLogic:ManualCommand(owner, 'run-1', 'ACK_BATTLE_REPLAY', battleId, 5, 'ack-1')")
        self.assertTrue(ack.ok)
        self.assertEqual(json.loads(ack.payloadJson)['run']['pendingBattleId'], '')
        # The staged ephemeral replay is cleared on ack; repeating it must not re-grant rewards.
        self.assertFalse(self.lua.eval(
            "runState._T.ephemeralBattleReplays~=nil and runState._T.ephemeralBattleReplays['run-1']~=nil"))
        again = self.lua.eval(
            "_ManualExplorationApplicationLogic:ManualCommand(owner, 'run-1', 'ACK_BATTLE_REPLAY', battleId, 6, 'ack-2')")
        self.assertTrue(again.ok)
        self.assertEqual(self.lua.globals().finalize_calls, 1)
        self.assertEqual(self.lua.globals().save_calls, 0)


    def test_result_without_storage_payload_preserves_failure_contract(self):
        result = self.lua.eval("_ManualExplorationApplicationLogic:Result({ ok = false, code = 'VERSION_CONFLICT', version = 9, mutated = false, run = { runId = '' } })")
        self.assertFalse(result.ok)
        self.assertEqual(result.code, "VERSION_CONFLICT")
        self.assertEqual(result.version, 9)
        self.assertTrue(result.updateActiveVersion)
        self.assertEqual(json.loads(result.payloadJson), {"ok": False, "code": "VERSION_CONFLICT",
                         "version": 9, "mutated": False, "run": {"runId": ""}})

    def test_unencodable_result_keeps_existing_failure_fallback(self):
        result = self.lua.eval("_ManualExplorationApplicationLogic:Result({})")
        self.assertFalse(result.ok)
        self.assertEqual(result.code, "ENCODE_FAILED")
        self.assertEqual(result.payloadJson, "")
        self.assertFalse(result.updateActiveVersion)


if __name__ == "__main__":
    unittest.main(verbosity=2)
