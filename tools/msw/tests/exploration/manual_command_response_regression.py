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
        cls.lua = cls.h.lua
        cls.h.load_class("MasterDataValueLogic", {"CopyValue", "CopyJsonSafe"})
        cls.h.load_class("ExplorationResultCodecLogic")
        cls.h.load_class("ManualExplorationApplicationLogic")
        cls.h.load_class("ExplorationBattleReplayPersistenceLogic")
        cls.h.load_class("PlayerRunStateComponent", {
            "ApplyManualCommand", "ChooseNode", "CreateWorkingCopy", "RestorePayload", "GetData",
            "EncodeData", "Success", "Failure", "BuildClientRun", "BuildClientData", "ProjectClientManual",
        })
        cls.h.load_class("PlayerRunStateSupportLogic", {"SupportApplyManualCommand", "SupportBuildManualCommandResult"})
        cls.lua.execute('actualApplyManualCommand = _PlayerRunStateSupportLogic.SupportApplyManualCommand')
        cls.h.load_class("PlayerRunStateClientProjectionSupportLogic")
        # Live checkpoint/bag fixtures share this harness and also exercise the
        # real materializers; a projection-only cached class disables those tests.
        cls.h.load_class("ManualProgressionCargoSupportLogic")
        cls.h.classes.pop("PlayerClientSnapshotProjectorLogic", None)
        cls.h.load_class("PlayerClientSnapshotProjectorLogic", {"BuildManualRunDetailJson"})
        cls.h.load_class("ManualExplorationProjectionPolicyLogic", {
            "ProjectClientManual", "ProjectClientCombatDefeat", "BuildClientPartyProjection",
            "BuildClientGraphProjection",
        })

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
            _ExplorationJournalDomainLogic = { ProjectFootprints = function() return {} end }
            _ExplorationPartyHpDomainLogic = {
                BuildOrderedMemberHpSummary = function()
                    return { ok = true, averageMemberHpPercent = 100, members = {} }
                end
            }
            _ManualExplorationNodeFunctionLedgerSupportLogic = {
                GetNodeFunctionStatus = function()
                    return { applicable = true, available = true, kind = "FARMING", siteKind = "MINING" }
                end
            }
            _ManualExplorationPartyDomainLogic = {
                IsGaugeFrozen = function() return false end,
                GetGaugeFreezeRemainingTicks = function() return 0 end
            }
            _CharacterLifecycleCatalogLogic = { GetOrderedInjuryCauses = function() return {} end }
            _SystemTextCatalogLogic = { Get = function(self, key) return key end }
            _RivalEncounterPolicyLogic = { GetKnownRivalNodeId = function() return "" end }
            _ExplorationRunQueryLogic = {
                BuildAvailableMoves = function() return { { nodeId = "N02" } } end,
                GetNodeForRun = function(self, manual, nodeId) return manual.graph.nodeLayout[nodeId] end
            }
            _AsyncSnapshotLogic = { CopyValue = function(self, value) return copy(value) end }
            owner = { PlayerComponent = { ProfileCode = "private-owner-profile" } }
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
            resources, characters = {}, {}
            local components = {
                ["script.PlayerDBManagerComponent"] = manager,
                ["script.PlayerSaveCoordinatorComponent"] = coordinator,
                ["script.PlayerRunStateComponent"] = runState,
                ["script.PlayerResourceComponent"] = resources,
                ["script.CharacterDataComponent"] = characters,
            }
            owner.GetComponent = function(self, name) return components[name] end
            initial = { schemaVersion = 1, dataVersion = 1, state = "ACTIVE_WAITING_INPUT",
                version = 4, lastActionId = "previous-action",
                run = { runId = "run-1", version = 4, state = "ACTIVE_WAITING_INPUT",
                    ownerProfileCode = "private-owner-profile", seed = 912345,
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

    def assert_private_storage_retained(self, raw):
        stored = json.loads(raw)
        self.assertEqual(stored["run"]["ownerProfileCode"], "private-owner-profile")
        self.assertEqual(stored["run"]["seed"], 912345)
        self.assertEqual(stored["run"]["manual"]["parties"]["P02"]["snapshots"][0]["privateBuild"],
                         "private-rival-snapshot")
        self.assertEqual(stored["lastActionId"], "action-1")
        self.assertEqual(stored["version"], 5)

    def assert_public_success(self, envelope, payload):
        self.assertTrue(envelope.ok)
        self.assertEqual(envelope.version, 5)
        self.assertTrue(envelope.updateActiveVersion)
        self.assertEqual(payload["run"]["runId"], "run-1")
        self.assertEqual(payload["run"]["version"], 5)
        manual = payload["run"]["manual"]
        self.assertEqual(manual["parties"]["P01"]["pendingActivity"]["activityToken"], "public-current-token")
        self.assertEqual(manual["parties"]["P01"]["cargo"]["rows"], [{
            "bagKey": "R:gold", "resourceId": "gold", "quantity": 7,
            "escapeRank": 1, "emergencyRetained": True,
        }])
        self.assertEqual(manual["graph"]["nodeOrder"], ["N01", "N02"])
        self.assertNotIn("P02", manual["parties"])
        self.assertEqual(payload["replay"], {"winner": "PARTY", "events": [{"kind": "PUBLIC_REPLAY"}]})
        self.assertEqual(payload["lastEventResult"], {"code": "PUBLIC_EVENT"})
        self.assertEqual(payload["stopReason"], "MINIGAME_REQUIRED")
        self.assertNotIn("payloadJson", payload, "storage bytes must not be nested in the client response")
        self.assertNotIn("private-", envelope.payloadJson)

    def test_manual_success_preserves_public_projection_and_canonical_storage(self):
        envelope, payload = self.command()
        self.assert_private_storage_retained(self.lua.globals().saved_payload)
        self.assertEqual(self.lua.globals().runState.PayloadJson, self.lua.globals().saved_payload)
        self.assertEqual(self.lua.globals().save_calls, 1)
        self.assertEqual(self.lua.globals().save_reason, "MANUAL_COMMAND")
        self.assertEqual(payload["rewardSummary"]["rows"], [{"resourceId": "gold", "quantity": 5}])
        self.assertEqual(self.lua.globals().finalize_calls, 1)
        self.assert_public_success(envelope, payload)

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

    def test_save_failure_omits_rolled_back_draft_and_success_fields(self):
        self.lua.globals().save_ok = False
        envelope, payload = self.command()
        self.assertFalse(envelope.ok)
        self.assertEqual(envelope.code, "SAVE_FAILED")
        self.assertEqual(envelope.version, 4)
        self.assertEqual(self.lua.globals().runState.PayloadJson, self.lua.globals().before_payload)
        self.assertIsNone(self.lua.globals().saved_payload)
        self.assert_private_storage_retained(self.lua.globals().attempted_payload)
        self.assertEqual(self.lua.globals().finalize_calls, 0)
        for field in ("run", "manual", "replay", "stateDelta", "rewardSummary", "rewardSummaryCandidate", "payloadJson"):
            with self.subTest(field=field):
                self.assertNotIn(field, payload)
        self.assertNotIn("private-", envelope.payloadJson)

    def test_legacy_choose_node_uses_the_same_response_boundary(self):
        envelope, payload = self.command(legacy=True)
        self.assertEqual(self.lua.globals().save_reason, "LEGACY_CHOOSE_NODE")
        self.assert_private_storage_retained(self.lua.globals().saved_payload)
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

    def test_reconnect_and_repeated_start_return_exact_committed_replay(self):
        _, first = self.command()
        saved = self.lua.globals().saved_payload
        for _ in range(5):
            self.lua.globals().runState.RestorePayload(self.lua.globals().runState, saved)
            loaded = self.lua.eval('_ExplorationBattleReplayPersistenceLogic:Load(owner, runState:GetData().run)')
            self.assertTrue(loaded.ok)
            self.lua.globals().loaded = loaded
            self.assertEqual(json.loads(self.lua.eval('_HttpService:JSONEncode(loaded.replay)')), first['replay'])
            envelope, duplicate = self.command()
            self.assertTrue(envelope.ok)
            self.assertEqual(duplicate['replay'], first['replay'])
            self.assertEqual(duplicate['run']['pendingBattleId'], first['run']['pendingBattleId'])
        self.assertEqual(self.lua.globals().save_calls, 1)
        self.assertEqual(self.lua.globals().finalize_calls, 1)
        self.assertEqual(self.lua.globals().runState.PayloadJson, saved)

    def test_replay_save_failure_rolls_back_before_outcome_is_published(self):
        self.lua.globals().replay_save_ok = False
        result = self.lua.eval("_ManualExplorationApplicationLogic:ManualCommand(owner, 'run-1', 'WAIT', '', 4, 'action-1')")
        self.assertFalse(result.ok)
        self.assertEqual(result.code, 'REPLAY_SAVE_FAILED')
        self.assertEqual(result.payloadJson, '')
        self.assertEqual(self.lua.globals().runState.PayloadJson, self.lua.globals().before_payload)
        self.assertEqual(self.lua.globals().save_calls, 0)

    def test_repeated_detail_and_duplicate_command_read_replay_only_once(self):
        _, first = self.command()
        stored = self.lua.globals().saved_payload
        for _ in range(5):
            raw = self.lua.eval("_PlayerClientSnapshotProjectorLogic:BuildManualRunDetailJson(owner)")
            self.assertEqual(json.loads(raw)["activeRun"]["run"]["pendingBattleReplay"], first["replay"])
            envelope, duplicate = self.command()
            self.assertTrue(envelope.ok)
            self.assertEqual(duplicate["replay"], first["replay"])
        self.assertEqual(self.lua.globals().replay_read_calls, 1)
        self.assertEqual(self.lua.globals().save_calls, 1)
        self.assertEqual(self.lua.globals().finalize_calls, 1)
        self.assertEqual(self.lua.globals().runState.PayloadJson, stored)

    def test_replay_cache_returns_detached_copies_including_first_read(self):
        self.command()
        self.lua.execute("""
            local run=runState:GetData().run
            replay_records[run.pendingBattle.storageKey].replay.flags={enabled=false,amount=0}
            local first=_ExplorationBattleReplayPersistenceLogic:Load(owner,run)
            first.replay.events[1].kind='CHANGED'
            first.replay.flags.enabled=true;first.replay.flags.amount=99
            local second=_ExplorationBattleReplayPersistenceLogic:Load(owner,run)
            assert(second.replay.events[1].kind=='PUBLIC_REPLAY')
            assert(second.replay.flags.enabled==false and second.replay.flags.amount==0)
            second.replay.events[1].kind='CHANGED_AGAIN'
            local third=_ExplorationBattleReplayPersistenceLogic:Load(owner,run)
            assert(third.replay.events[1].kind=='PUBLIC_REPLAY')
        """)
        self.assertEqual(self.lua.globals().replay_read_calls, 1)

    def test_replay_read_failure_is_retried_without_caching_failure(self):
        self.command()
        self.lua.globals().replay_read_ok = False
        load = "_ExplorationBattleReplayPersistenceLogic:Load(owner,runState:GetData().run)"
        failed = self.lua.eval(load)
        self.assertFalse(failed.ok)
        self.assertEqual(failed.code, "REPLAY_READ_FAILED")
        self.assertIsNone(self.lua.globals().runState._T.pendingBattleReplay)
        self.lua.globals().replay_read_ok = True
        self.assertTrue(self.lua.eval(load).ok)
        self.assertTrue(self.lua.eval(load).ok)
        self.assertEqual(self.lua.globals().replay_read_calls, 2)

    def test_invalid_record_never_populates_replay_cache(self):
        self.command()
        self.lua.execute("""
            local run=runState:GetData().run
            local key=run.pendingBattle.storageKey
            local original=copy(replay_records[key])
            for _,field in ipairs({'schemaVersion','runId','battleId','replay'}) do
                runState:RestorePayload(runState.PayloadJson)
                replay_records[key]=copy(original)
                replay_records[key][field]='INVALID'
                local failed=_ExplorationBattleReplayPersistenceLogic:Load(owner,run)
                assert(not failed.ok and failed.code=='BATTLE_REPLAY_INVALID')
                assert(runState._T.pendingBattleReplay==nil)
                replay_records[key]=copy(original)
                assert(_ExplorationBattleReplayPersistenceLogic:Load(owner,run).ok)
                assert(_ExplorationBattleReplayPersistenceLogic:Load(owner,run).ok)
            end
        """)
        self.assertEqual(self.lua.globals().replay_read_calls, 8)

    def test_cache_matches_run_battle_and_storage_key_independently(self):
        self.command()
        self.lua.execute("""
            local run=runState:GetData().run
            local key=run.pendingBattle.storageKey
            assert(_ExplorationBattleReplayPersistenceLogic:Load(owner,run).ok)
            local alternate=copy(run);alternate.runId='another-run'
            local failed=_ExplorationBattleReplayPersistenceLogic:Load(owner,alternate)
            assert(not failed.ok and failed.code=='BATTLE_REPLAY_INVALID')
            assert(_ExplorationBattleReplayPersistenceLogic:Load(owner,run).ok)
            alternate=copy(run);alternate.pendingBattle.battleId='another-battle'
            failed=_ExplorationBattleReplayPersistenceLogic:Load(owner,alternate)
            assert(not failed.ok and failed.code=='BATTLE_REPLAY_INVALID')
            assert(_ExplorationBattleReplayPersistenceLogic:Load(owner,run).ok)
            alternate=copy(run);alternate.pendingBattle.storageKey='another-key'
            replay_records['another-key']=copy(replay_records[key])
            replay_records['another-key'].replay.winner='OTHER'
            assert(_ExplorationBattleReplayPersistenceLogic:Load(owner,alternate).replay.winner=='OTHER')
            assert(_ExplorationBattleReplayPersistenceLogic:Load(owner,run).replay.winner=='PARTY')
        """)
        self.assertEqual(self.lua.globals().replay_read_calls, 7)

    def test_replay_cache_is_player_entity_local_and_profile_scoped(self):
        self.command()
        self.lua.execute("""
            local run=runState:GetData().run
            assert(_ExplorationBattleReplayPersistenceLogic:Load(owner,run).replay.winner=='PARTY')
            local originalLoad=_SharedEndgameStorageLogic.LoadUserJson
            _SharedEndgameStorageLogic.LoadUserJson=function(self,entity,key)
                local result=originalLoad(self,entity,key)
                if entity.PlayerComponent.ProfileCode=='second-profile' then result.value.replay.winner='SECOND' end
                return result
            end
            local secondState={_T={}}
            local second={PlayerComponent={ProfileCode='second-profile'},
                GetComponent=function() return secondState end}
            assert(_ExplorationBattleReplayPersistenceLogic:Load(second,run).replay.winner=='SECOND')
            assert(_ExplorationBattleReplayPersistenceLogic:Load(owner,run).replay.winner=='PARTY')
            assert(_ExplorationBattleReplayPersistenceLogic:Load(second,run).replay.winner=='SECOND')
            owner.PlayerComponent.ProfileCode='second-profile'
            assert(_ExplorationBattleReplayPersistenceLogic:Load(owner,run).replay.winner=='SECOND')
            owner.PlayerComponent.ProfileCode='private-owner-profile'
            assert(_ExplorationBattleReplayPersistenceLogic:Load(owner,run).replay.winner=='PARTY')
        """)
        self.assertEqual(self.lua.globals().replay_read_calls, 4)

    def test_restore_invalidates_identical_bytes_and_inflight_replay_read(self):
        self.command()
        self.lua.execute("""
            local run=runState:GetData().run
            assert(_ExplorationBattleReplayPersistenceLogic:Load(owner,run).ok)
            runState:RestorePayload(runState.PayloadJson)
            assert(runState._T.pendingBattleReplay==nil)
            local originalLoad=_SharedEndgameStorageLogic.LoadUserJson
            _SharedEndgameStorageLogic.LoadUserJson=function(self,entity,key)
                local result=originalLoad(self,entity,key)
                runState:RestorePayload(runState.PayloadJson)
                return result
            end
            assert(_ExplorationBattleReplayPersistenceLogic:Load(owner,run).ok)
            assert(runState._T.pendingBattleReplay==nil,'late read must not republish after restore')
            _SharedEndgameStorageLogic.LoadUserJson=originalLoad
            assert(_ExplorationBattleReplayPersistenceLogic:Load(owner,run).ok)
            assert(_ExplorationBattleReplayPersistenceLogic:Load(owner,run).ok)
        """)
        self.assertEqual(self.lua.globals().replay_read_calls, 3)

    def test_ack_failure_and_retry_clear_cache_without_regranting_rewards(self):
        _, first = self.command()
        self.lua.globals().battleId = first["run"]["pendingBattleId"]
        self.lua.execute("""
            _PlayerRunStateSupportLogic.SupportApplyManualCommand=actualApplyManualCommand
            assert(_ExplorationBattleReplayPersistenceLogic:Load(owner,runState:GetData().run).ok)
            beforeAck=runState.PayloadJson
        """)
        self.lua.globals().save_ok = False
        ack = "_ManualExplorationApplicationLogic:ManualCommand(owner,'run-1','ACK_BATTLE_REPLAY',battleId,5,'ack-1')"
        self.assertFalse(self.lua.eval(ack).ok)
        self.assertEqual(self.lua.globals().runState.PayloadJson, self.lua.globals().beforeAck)
        self.assertIsNone(self.lua.globals().runState._T.pendingBattleReplay)
        self.assertTrue(self.lua.eval("_ExplorationBattleReplayPersistenceLogic:Load(owner,runState:GetData().run)").ok)
        self.lua.globals().save_ok = True
        self.assertTrue(self.lua.eval(ack).ok)
        self.assertIsNone(self.lua.globals().runState._T.pendingBattleReplay)
        self.assertIsNone(self.lua.eval("next(replay_records)"))
        self.assertTrue(self.lua.eval(
            "_ManualExplorationApplicationLogic:ManualCommand(owner,'run-1','ACK_BATTLE_REPLAY',battleId,6,'ack-2')"
        ).ok)
        self.assertEqual(self.lua.globals().replay_read_calls, 2)
        self.assertEqual(self.lua.globals().finalize_calls, 1)
        self.assertEqual(self.lua.globals().save_calls, 3)

    def test_pending_battle_blocks_other_commands_and_owner_spoofing(self):
        self.command()
        for run, action, code in [('run-1', 'new-action', 'BATTLE_REPLAY_PENDING'),
                                  ('another-run', 'action-1', 'NOT_OWNER')]:
            result = self.lua.eval(f"_ManualExplorationApplicationLogic:ManualCommand(owner, '{run}', 'WAIT', '', 5, '{action}')")
            self.assertFalse(result.ok)
            self.assertEqual(result.code, code)
        self.assertEqual(self.lua.globals().save_calls, 1)

    def test_acknowledgement_is_idempotent_and_does_not_repeat_rewards(self):
        _, first = self.command()
        self.lua.execute('_PlayerRunStateSupportLogic.SupportApplyManualCommand = actualApplyManualCommand')
        self.lua.globals().battleId = first['run']['pendingBattleId']
        wrong = self.lua.eval("_ManualExplorationApplicationLogic:ManualCommand(owner, 'run-1', 'ACK_BATTLE_REPLAY', 'wrong', 5, 'ack-wrong')")
        self.assertEqual(wrong.code, 'BATTLE_REPLAY_ID_MISMATCH')
        ack = self.lua.eval("_ManualExplorationApplicationLogic:ManualCommand(owner, 'run-1', 'ACK_BATTLE_REPLAY', battleId, 5, 'ack-1')")
        self.assertTrue(ack.ok)
        self.assertEqual(json.loads(ack.payloadJson)['run']['pendingBattleId'], '')
        after = self.lua.globals().runState.PayloadJson
        again = self.lua.eval("_ManualExplorationApplicationLogic:ManualCommand(owner, 'run-1', 'ACK_BATTLE_REPLAY', battleId, 6, 'ack-2')")
        self.assertTrue(again.ok)
        self.assertEqual(self.lua.globals().runState.PayloadJson, after)
        self.assertEqual(self.lua.globals().finalize_calls, 1)
        self.assertEqual(self.lua.globals().save_calls, 2)

    def test_final_battle_can_be_acknowledged_before_settlement(self):
        _, first = self.command()
        self.lua.globals().battleId = first['run']['pendingBattleId']
        self.lua.execute('''
            _PlayerRunStateSupportLogic.SupportApplyManualCommand = actualApplyManualCommand
            local data=runState:CreateWorkingCopy()
            data.state='FINISHED_UNCLAIMED';data.run.state='FINISHED_UNCLAIMED'
            data.run.manual.stopReason='SETTLEMENT'
            runState:RestorePayload(runState:EncodeData(data,'TEST'))
        ''')
        result = self.lua.eval("_ManualExplorationApplicationLogic:ManualCommand(owner, 'run-1', 'ACK_BATTLE_REPLAY', battleId, 5, 'final-ack')")
        self.assertTrue(result.ok)
        run = json.loads(result.payloadJson)['run']
        self.assertEqual(run['state'], 'FINISHED_UNCLAIMED')
        self.assertEqual(run['pendingBattleId'], '')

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
