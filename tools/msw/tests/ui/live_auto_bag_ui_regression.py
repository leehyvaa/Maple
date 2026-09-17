"""Regression coverage for live-auto cargo publication into the shared exploration bag UI.

The server response, client live-result handler, manual render pass and bag projection/update
are authored mLua methods. Unrelated map/layout/native services are explicit ports so this
suite stays focused on the immediate-reward boundary rather than rebuilding the full UI tree.
"""

import json
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools" / "msw"))

from mlua_test_harness import create_harness  # noqa: E402


class LiveAutoBagUIRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = create_harness()
        cls.lua = cls.h.lua
        cls.h.load_class("MasterDataValueLogic", {"CopyJsonSafe"})
        cls.h.load_class("ManualExplorationApplicationLogic", {"Result", "Failure"})
        cls.server = cls.h.load_class(
            "LiveAutoExplorationApplicationLogic", {"BuildRun", "PendingBattle", "Response"}
        )
        cls.run_state = cls.h.load_class(
            "PlayerRunStateComponent", {"BuildClientRun", "ProjectClientManual"}
        )
        cls.client_projection = cls.h.load_class(
            "PlayerRunStateClientProjectionSupportLogic",
            {
                "ProjectClientCargo",
                "ProjectClientPlayerParty",
                "CopyClientSafe",
                "ProjectClientPendingActivity",
                "ProjectClientEncounter",
                "ProjectClientDiscoveredNodeTypes",
                "ProjectClientTraceIntel",
            },
        )
        cls.projection_policy = cls.h.load_class(
            "ManualExplorationProjectionPolicyLogic",
            {
                "ProjectClientManual",
                "BuildClientPartyProjection",
                "SupportClearInventoryGrid",
                "SupportWireInventoryGrid",
                "SupportRefreshInventory",
                "SupportSelectInventoryResource",
            },
        )
        cls.presenter = cls.h.load_class(
            "ManualExplorationMapGraphPresenterLogic", {"GetRegisteredView", "SupportRender"}
        )
        cls.view = cls.h.load_class("ManualExplorationUILogic", {"Render", "GetPlayerParty"})
        cls.live_ui = cls.h.load_class("LiveAutoExplorationUILogic", {"HandleResult"})

    def setUp(self):
        self.lua.execute(
            r'''
            _UtilLogic.ElapsedSeconds = 10
            _HeadlessCombatLogic = { SimRuleVersion = 'test-sim' }
            _ManualExplorationLogic = { BalanceVersion = 'test-balance', ContentVersion = 'test-content' }
            _ManualRewardSummaryDomainLogic = {
                GetOrderedResourceIds = function() return { 'gold', 'low_mana_stone' } end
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
                    return { applicable = false, available = false, kind = 'NONE', siteKind = 'NONE' }
                end
            }
            _ManualExplorationPartyDomainLogic = {
                IsGaugeFrozen = function() return false end,
                GetGaugeFreezeRemainingTicks = function() return 0 end
            }
            _ExplorationJournalDomainLogic = { ProjectFootprints = function() return {} end }
            _AsyncSnapshotLogic = { CopyValue = function(self, value) return copy(value) end }
            _RivalEncounterPolicyLogic = { GetKnownRivalNodeId = function() return '' end }
            _ExplorationRunQueryLogic = {
                BuildAvailableMoves = function() return {} end,
                GetNodeForRun = function() return { nodeId='N01', nodeType='MONSTER', x=0, y=0 } end
            }

            -- Keep the actual player-party/cargo projection while porting unrelated graph/HUD branches.
            _ManualExplorationProjectionPolicyLogic.ProjectClientCombatDefeat = function()
                return { schemaVersion = 2, latest = { plunder = {} }, injuryCauses = {} }
            end
            _ManualExplorationProjectionPolicyLogic.BuildClientGraphProjection = function()
                return { graph = { schemaVersion = 1, presentationNodes = {}, presentationEdges = {} } }
            end
            _PlayerRunStateClientProjectionSupportLogic.BuildPlayerMemberHud = function()
                return { schemaVersion = 1, rows = {} }
            end
            _PlayerRunStateClientProjectionSupportLogic.ProjectClientNodeStates = function()
                return { schemaVersion = 1 }
            end
            _PlayerRunStateClientProjectionSupportLogic.ProjectClientEnvironment = function()
                return { schemaVersion = 1 }
            end

            owner = { PlayerComponent = { ProfileCode = 'owner-profile' } }
            activeRunReads = 0
            runState = _PlayerRunStateComponent
            runState.GetData = function()
                activeRunReads = activeRunReads + 1
                return { run = { runId = 'manual-concurrent', manual = { marker = 'manual-active' } } }
            end
            owner.GetComponent = function(self, name)
                if name == 'script.PlayerRunStateComponent' then return runState end
                return nil
            end

            job = {
                jobId = 'auto-1', version = 1, seed = 77, squadId = 'S01', dungeonId = 'DUN_LOW_FOREST',
                dungeonName = 'Forest', dungeonGrade = 'LOWER', dungeonTheme = 'FOREST', nodeMapId = 'map-1',
                rewardMode = 'STANDARD', snapshot = { squadId = 'S01', memberIds = { 'C1', 'C2', 'C3' } }
            }
            session = {
                jobId = 'auto-1', acknowledgedBattles = 0, finished = false,
                run = {
                    schemaVersion = 1, runRulesVersion = 'rules-v1', state = 'ACTIVE', turn = 1,
                    elapsedTicks = 1, playerPartyId = 'P01', partyOrder = { 'P01' }, autoBattleReplays = {},
                    graph = { schemaVersion = 1 }, environment = {}, currentNodeType = 'MONSTER',
                    parties = {
                        P01 = {
                            partyId = 'P01', ownerKind = 'PLAYER', sourceKind = 'PLAYER', state = 'ACTIVE',
                            nodeId = 'N01', snapshots = {}, visited = { N01 = true }, discoveredNodeTypes = {},
                            recoveredResources = { schemaVersion = 2, gold = 3, low_mana_stone = 2 },
                            recoveredItems = { schemaVersion = 1, appliedDropKeys = { schemaVersion = 1 }, rows = {
                                { itemKey='EQUIPMENT:sword_1', kind='EQUIPMENT', templateId='sword_1',
                                  itemLevel=7, displayName='Sword', quantity=1 },
                                { itemKey='SKILL_STONE:skill_stone.fire:LOW', kind='SKILL_STONE',
                                  templateId='skill_stone.fire', skillId='fire', grade='LOW',
                                  displayName='Fire Stone', quantity=1 }
                            } }
                        }
                    }
                }
            }

            function serverResponse()
                return _LiveAutoExplorationApplicationLogic:Response(owner, job, session)
            end

            refreshCalls = 0
            navigations = {}
            local view = _ManualExplorationUILogic
            view._T = {}
            view.ScreenRoot = { Enable = true }
            view.StatusText = { Text = '' }
            view.ThemeBadge = nil
            view.ThemeBadgeText = nil
            view.TitleText = nil
            view.InventoryGridView = {
                TotalCount = 0,
                Refresh = function(self) refreshCalls = refreshCalls + 1 end
            }
            view.InventoryItemTemplate = {}
            view.InventoryCellHandlers = {}
            view.InventoryRows = {}
            view.InventoryDetailText = nil
            view.SelectedInventoryResourceId = ''
            view.InventoryRoot = { Enable = true }
            view.RequestPhase = 'IDLE'
            view.PendingRequestId = ''
            view.RequestDeadline = 0
            view.RequestTimeoutSeconds = 5
            view.SessionActive = true
            view.MapGraphRenderSignature = 'stable-graph'
            view.MapDetailRenderSignature = 'stable-detail'
            view.MarkerTimerId = 1
            view.MoveTargets = {}
            view.GetMapWindow = function() return { Enable = true } end
            view.GetBridge = function() return {} end
            view.EnsureNodeHandlers = function() end
            view.RenderContextActions = function() end
            view.RenderRivalParties = function() end
            view.RenderTraceIntel = function() end
            view.RenderSquadEncounter = function() end
            view.RenderNodeFunctionChoice = function() end
            view.SetRunInteractionEnabled = function() end
            view.UpdateExplorationHudLayout = function() end
            view.PresentPendingActivityIfNeeded = function() end
            view.ClearPollTimer = function() end

            _ManualExplorationMapGraphPresenterLogic.SupportPrepareRenderData = function() return true end
            _ManualExplorationMapGraphPresenterLogic.BuildGraphRenderSignature = function() return 'stable-graph' end
            _ManualExplorationMapGraphPresenterLogic.BuildDetailRenderSignature = function() return 'stable-detail' end
            _ManualExplorationMapGraphPresenterLogic.SupportApplyPartyMarkerAppearance = function() end
            _ManualExplorationMapGraphPresenterLogic.SupportPresentClosureWarningPopup = function() end
            _ManualExplorationMapGraphPresenterLogic.SupportPresentInvasionActivePopup = function() end
            _ManualExplorationMapGraphPresenterLogic.SupportPresentSupplyExhaustedPopup = function() end
            _ManualExplorationMapGraphPresenterLogic.SupportPresentEarthquakePopup = function() end
            _ManualExplorationMapGraphPresenterLogic.SupportPresentWorldNotificationPopup = function() end
            _ManualExplorationMapGraphPresenterLogic.RegisteredViews = { default = view }

            _ManualExplorationMapViewPolicyLogic = {
                GetPlayerParty = function(self, manual)
                    return manual ~= nil and manual.parties ~= nil and manual.parties[manual.playerPartyId] or nil
                end,
                BuildHeader = function(self, run, manual)
                    return { party = self:GetPlayerParty(manual), currentNodeType = 'MONSTER', moves = {},
                        supply = 0, maxSupply = 0, dungeonName = run ~= nil and run.dungeonName or '' }
                end
            }
            _ExplorationJournalPresenterLogic = { Render=function() end, SetDungeonName=function() end }
            _ExplorationResourceDeltaPresenterLogic = { Observe=function() end }
            _ManualExplorationMapPresenterLogic = { ApplyHeader=function() end }
            _PartyStatusHudSinkLogic = { PresentManual=function() end }
            _ClientDisplaySettingsLogic = { ShouldLogHotPath=function() return false end }
            _PresentationCopyCatalogLogic = { Text=function(self,key) return key end }
            _UIPresentationEventBusLogic = {
                DecodeObject = function(self, payloadJson) return _HttpService:JSONDecode(payloadJson) end
            }
            _UIScreenStateLogic = {
                Navigate = function(self, action, payload)
                    table.insert(navigations, { action=action, payload=payload })
                end
            }

            local live = _LiveAutoExplorationUILogic
            live.JobId = 'auto-1'
            live.SquadId = 'S01'
            live.PlayingBattleId = ''
            live.DeferredAcknowledgement = ''
            live.DeferredTakeover = false
            live.RecoveryAttempts = 0
            live.RecoveryAt = 0
            live.StepPaused = false
            live.TakeoverRequested = false
            live.NextStepAt = 0
            live.RenderControls = function() end
            live.ScheduleRecovery = function(self, view, code) self.StepPaused=true; self._T.lastRecovery=code end
            live.Send = function(self, view, command, battleId)
                self._T.sentCommand = command
                self._T.sentBattleId = battleId
            end
            '''
        )

    def _response(self):
        result = self.lua.globals().serverResponse()
        self.assertTrue(result.ok)
        return result, json.loads(result.payloadJson)

    def _handle(self, result, request_id, phase="COMMAND:AUTO_STEP"):
        view = self.view
        view.PendingRequestId = request_id
        view.RequestPhase = phase
        envelope = self.lua.table_from(
            {
                "ok": True,
                "code": "OK",
                "payloadJson": result.payloadJson,
                "clientActionId": request_id,
            }
        )
        return bool(self.live_ui.HandleResult(self.live_ui, view, "ManualCommand", envelope))

    @staticmethod
    def _rows_by_key(rows):
        result = {}
        for row in rows:
            key = row.get("resourceId") or row.get("itemKey")
            result[key] = row
        return result

    def _inventory_rows(self):
        rows = []
        table = self.view.InventoryRows
        for index in range(1, len(table) + 1):
            rows.append({str(k): v for k, v in table[index].items()})
        return rows

    def test_response_and_render_publish_resource_equipment_and_skillstone_rows(self):
        result, payload = self._response()
        party = payload["run"]["manual"]["parties"]["P01"]
        projected = self._rows_by_key(party["cargo"]["rows"])
        self.assertEqual(projected["gold"]["quantity"], 3)
        self.assertEqual(projected["low_mana_stone"]["quantity"], 2)
        self.assertEqual(projected["EQUIPMENT:sword_1"]["quantity"], 1)
        self.assertEqual(projected["SKILL_STONE:skill_stone.fire:LOW"]["quantity"], 1)

        self.assertTrue(self._handle(result, "owned-1"))
        rendered = self._rows_by_key(self._inventory_rows())
        self.assertEqual(set(rendered), set(projected))
        self.assertEqual(self.lua.globals().refreshCalls, 1)

    def test_successive_live_and_auto_load_responses_refresh_latest_cargo(self):
        first, _ = self._response()
        self.assertTrue(self._handle(first, "owned-1"))
        self.lua.execute(
            """
            session.run.parties.P01.recoveredResources.gold = 8
            session.run.parties.P01.recoveredItems.rows[1].quantity = 2
            job.version = 2
            """
        )
        second, _ = self._response()
        self.assertTrue(self._handle(second, "load-2", "COMMAND:AUTO_LOAD"))

        rendered = self._rows_by_key(self._inventory_rows())
        self.assertEqual(rendered["gold"]["quantity"], 8)
        self.assertEqual(rendered["EQUIPMENT:sword_1"]["quantity"], 2)
        self.assertEqual(self.lua.globals().refreshCalls, 2)

    def test_replay_updates_owned_run_then_ack_refreshes_the_visible_bag(self):
        initial, _ = self._response()
        self.assertTrue(self._handle(initial, "initial"))
        before_refresh = self.lua.globals().refreshCalls
        self.lua.execute(
            """
            session.run.parties.P01.recoveredResources.gold = 11
            session.run.parties.P01.recoveredItems.rows[2].quantity = 3
            session.run.autoBattleReplays = {
                { replay = { winner='PARTY', cues = { { kind='END', timeMs=100 } } } }
            }
            job.version = 2
            """
        )
        replay_result, replay_payload = self._response()
        self.assertEqual(replay_payload["run"]["pendingBattleId"], "auto-1:1")
        self.assertTrue(self._handle(replay_result, "battle-2"))
        self.assertEqual(self.lua.globals().refreshCalls, before_refresh)
        self.assertEqual(self.lua.globals().navigations[1].action, "START_MANUAL_REPLAY")

        self.lua.execute("session.acknowledgedBattles = 1; job.version = 3")
        ack_result, ack_payload = self._response()
        self.assertEqual(ack_payload["run"].get("pendingBattleId", ""), "")
        self.assertTrue(self._handle(ack_result, "ack-3", "COMMAND:AUTO_ACK_REPLAY"))
        rendered = self._rows_by_key(self._inventory_rows())
        self.assertEqual(rendered["gold"]["quantity"], 11)
        self.assertEqual(rendered["SKILL_STONE:skill_stone.fire:LOW"]["quantity"], 3)
        self.assertEqual(self.lua.globals().refreshCalls, before_refresh + 1)

    def test_stale_request_is_ignored_and_concurrent_manual_state_cannot_replace_own_auto_run(self):
        result, _ = self._response()
        self.assertEqual(self.lua.globals().activeRunReads, 0)

        self.view.Run = self.lua.table_from({"runId": "manual-concurrent"}, recursive=True)
        self.view.Manual = self.lua.table_from(
            {"playerPartyId": "P01", "parties": {"P01": {"cargo": {"rows": []}}}}, recursive=True
        )
        self.view.PendingRequestId = "current-auto"
        self.view.RequestPhase = "COMMAND:AUTO_STEP"
        stale = self.lua.table_from(
            {
                "ok": True,
                "code": "OK",
                "payloadJson": result.payloadJson,
                "clientActionId": "old-auto",
            }
        )
        self.assertFalse(self.live_ui.HandleResult(self.live_ui, self.view, "ManualCommand", stale))
        self.assertEqual(self.view.Run.runId, "manual-concurrent")
        self.assertEqual(self.lua.globals().refreshCalls, 0)

        self.assertTrue(self._handle(result, "current-auto"))
        self.assertEqual(self.view.Run.runId, "auto-1")
        rendered = self._rows_by_key(self._inventory_rows())
        self.assertEqual(rendered["gold"]["quantity"], 3)
        self.assertEqual(self.lua.globals().activeRunReads, 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
