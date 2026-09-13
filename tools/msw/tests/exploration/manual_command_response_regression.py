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
        cls.h.load_class("ManualExplorationApplicationLogic")
        cls.h.load_class("PlayerRunStateComponent", {
            "ApplyManualCommand", "ChooseNode", "CreateWorkingCopy", "RestorePayload",
            "EncodeData", "Success", "Failure", "BuildClientRun", "ProjectClientManual",
        })
        cls.h.load_class("PlayerRunStateSupportLogic", {"SupportBuildManualCommandResult"})
        cls.h.load_class("PlayerRunStateClientProjectionSupportLogic")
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
        self.assertEqual(manual["parties"]["P01"]["cargo"]["rows"], [{"resourceId": "gold", "quantity": 7}])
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
