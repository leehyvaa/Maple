"""Post-settlement growth must consume only the exact request it issued."""
from pathlib import Path
import re
import sys
import unittest


ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class PostSettlementGrowthResponseRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class(
            "PostSettlementGrowthQueueLogic",
            {
                "BeginWithSnapshotWithOptions",
                "BeginWithLoadWithOptions",
                "ClearActiveWithoutNavigate",
                "FinishQueue",
                "ContinueQueue",
                "FindCharacter",
                "CountPendingOffers",
                "OnSkillParentReturn",
            },
        )
        source = (
            ROOT
            / "RootDesk/MyDesk/Expedition/Presentation/PostSettlementGrowthQueueLogic.mlua"
        ).read_text(encoding="utf-8")
        body = re.search(
            r"\thandler OnPostSettlementGrowthRequestResult\([^\n]+\)\n(.*?)^\tend",
            source,
            re.M | re.S,
        ).group(1)
        self.lua = self.h.lua
        self.g = self.lua.globals()
        self.g._PostSettlementGrowthQueueLogic.OnPostSettlementGrowthRequestResult = (
            self.lua.eval("function(self,event)\n" + body + "\nend")
        )
        self.lua.execute(
            """
            requestSerial = 0
            loadCalls = 0
            resolveCalls = 0
            summaryCalls = 0
            continueCalls = 0
            finishCalls = 0
            navigations = 0
            syncLoad = false
            syncLoadMarker = ""
            loadRequestHistory = {}

            _UtilLogic = {
                NewGuid = function()
                    requestSerial = requestSerial + 1
                    return "guid-" .. tostring(requestSerial)
                end
            }
            _UIPresentationEventBusLogic = {
                DecodePresentationEnvelope = function(_, topic, action, payload, expected) return payload end,
                DecodeObject = function(_, payload, action) return payload end
            }
            _UIScreenStateLogic = { Navigate = function() navigations = navigations + 1 end }
            _HttpService = { JSONEncode = function(_, value) return "{}" end }
            function log(_) end
            function log_warning(_) end

            bridge = {}
            function bridge:RequestLoadCached(requestId, requireFresh)
                loadCalls = loadCalls + 1
                lastLoadRequest = requestId
                loadRequestHistory[loadCalls] = requestId
                assert(_PostSettlementGrowthQueueLogic.PendingLoadRequest == requestId,
                    "PendingLoadRequest must be set before RequestLoadCached")
                if syncLoad then
                    _PostSettlementGrowthQueueLogic:OnPostSettlementGrowthRequestResult({
                        Topic="REQUEST_RESULT",
                        Action="Load",
                        PayloadJson={
                            ok=true,
                            code="OK",
                            clientActionId=requestId,
                            payloadJson={characters={}, marker=syncLoadMarker}
                        }
                    })
                end
            end
            _PostSettlementGrowthQueueLogic.GetBridge = function() return bridge end
            _PostSettlementGrowthQueueLogic.FinishSettlement = function() return false end
            _PostSettlementGrowthQueueLogic.ShowLevelUpSummary = function(self, character, offer)
                summaryCalls = summaryCalls + 1
                summaryCharacter = character.characterId
                summaryOffer = offer.offerId
            end
            _GameRequestBridgeCharacterLogic = {
                RequestResolveLevelUp = function(_, bridgeArg, characterId, offerId, policyKind, requestId)
                    resolveCalls = resolveCalls + 1
                    lastResolveRequest = requestId
                    assert(_PostSettlementGrowthQueueLogic.PendingResolveRequest == requestId,
                        "PendingResolveRequest must be set before RequestResolveLevelUp")
                end
            }
            _ExpeditionMaintenanceGrowthPolicyLogic = {
                BuildPendingGrowthPlan = function()
                    return {kind="RESOLVE_LEVELUP", offerId="offer-B", policyKind="BALANCED"}
                end
            }
            """
        )

    def event(self, action, request_id, payload=None, ok=True, code="OK"):
        return self.lua.table_from(
            {
                "Topic": "REQUEST_RESULT",
                "Action": action,
                "PayloadJson": {
                    "ok": ok,
                    "code": code,
                    "clientActionId": request_id,
                    "payloadJson": payload or {},
                },
            },
            recursive=True,
        )

    def test_wrong_resolve_response_cannot_consume_wait(self):
        self.lua.execute(
            """
            q = _PostSettlementGrowthQueueLogic
            q.Active = true
            q.WaitingResolve = true
            q.WaitingLoad = false
            q.PendingResolveRequest = "resolve-owned"
            q.CurrentCharacterId = "char-B"
            q.CurrentOfferId = "offer-B"
            q.LastResolvedOffer = nil
            """
        )
        payload = self.lua.table_from(
            {
                "characters": [
                    {
                        "characterId": "char-B",
                        "pendingLevelUps": {
                            "offersById": {
                                "offer-B": {"offerId": "offer-B", "state": "PENDING"}
                            }
                        },
                    }
                ]
            },
            recursive=True,
        )
        self.g._PostSettlementGrowthQueueLogic.OnPostSettlementGrowthRequestResult(
            self.g._PostSettlementGrowthQueueLogic,
            self.event("ResolveLevelUp", "resolve-other", payload),
        )
        self.assertTrue(self.g._PostSettlementGrowthQueueLogic.WaitingResolve)
        self.assertEqual(
            self.g._PostSettlementGrowthQueueLogic.PendingResolveRequest,
            "resolve-owned",
        )
        self.assertEqual(self.g.summaryCalls, 0)

    def test_wrong_load_response_cannot_consume_wait(self):
        self.lua.execute(
            """
            q = _PostSettlementGrowthQueueLogic
            q.Active = true
            q.WaitingLoad = true
            q.WaitingResolve = false
            q.PendingLoadRequest = "load-owned"
            q.ContinueQueue = function() continueCalls = continueCalls + 1 end
            """
        )
        self.g._PostSettlementGrowthQueueLogic.OnPostSettlementGrowthRequestResult(
            self.g._PostSettlementGrowthQueueLogic,
            self.event("Load", "load-other", self.lua.table_from({"characters": []}, recursive=True)),
        )
        self.assertTrue(self.g._PostSettlementGrowthQueueLogic.WaitingLoad)
        self.assertEqual(
            self.g._PostSettlementGrowthQueueLogic.PendingLoadRequest,
            "load-owned",
        )
        self.assertEqual(self.g.continueCalls, 0)

    def test_real_begin_and_continue_set_pending_ids_before_calls(self):
        self.lua.execute(
            """
            q = _PostSettlementGrowthQueueLogic
            q.PendingResolveRequest = "stale-resolve"
            q.PendingLoadRequest = "stale-load"
            q:BeginWithLoadWithOptions("OPEN_DUNGEON_EXPEDITION", false)
            assert(q.PendingResolveRequest == "")
            assert(q.PendingLoadRequest == lastLoadRequest)

            q.Active = true
            q.WaitingLoad = false
            q.WaitingResolve = false
            q.PendingLoadRequest = ""
            q.Snapshot = {
                characters = {{
                    characterId="char-B",
                    stats={str=10},
                    pendingLevelUps={count=1,offersById={["offer-B"]={offerId="offer-B",state="PENDING"}}}
                }}
            }
            q:ContinueQueue()
            assert(resolveCalls == 1)
            assert(q.PendingResolveRequest == lastResolveRequest)
            """
        )

    def test_matching_resolve_consumes_once_and_old_id_cannot_own_next_wait(self):
        self.lua.execute(
            """
            q = _PostSettlementGrowthQueueLogic
            q.Active = true
            q.WaitingResolve = true
            q.WaitingLoad = false
            q.PendingResolveRequest = "resolve-owned"
            q.CurrentCharacterId = "char-B"
            q.CurrentOfferId = "offer-B"
            q.LastResolvedOffer = {offerId="offer-B", state="RESOLVED"}
            """
        )
        payload = self.lua.table_from(
            {
                "characters": [
                    {
                        "characterId": "char-B",
                        "pendingLevelUps": {"count": 0, "offersById": {}},
                    }
                ],
                "marker": "owned-snapshot",
            },
            recursive=True,
        )
        event = self.event("ResolveLevelUp", "resolve-owned", payload)
        q = self.g._PostSettlementGrowthQueueLogic
        q.OnPostSettlementGrowthRequestResult(q, event)
        self.assertFalse(q.WaitingResolve)
        self.assertEqual(q.PendingResolveRequest, "")
        self.assertEqual(self.g.summaryCalls, 1)
        self.assertEqual(self.g.summaryCharacter, "char-B")
        self.assertEqual(self.g.summaryOffer, "offer-B")
        self.assertEqual(q.Snapshot.marker, "owned-snapshot")

        q.OnPostSettlementGrowthRequestResult(q, event)
        self.assertEqual(self.g.summaryCalls, 1)

        q.WaitingResolve = True
        q.PendingResolveRequest = "resolve-next"
        q.OnPostSettlementGrowthRequestResult(q, event)
        self.assertTrue(q.WaitingResolve)
        self.assertEqual(q.PendingResolveRequest, "resolve-next")
        self.assertEqual(self.g.summaryCalls, 1)

    def test_synchronous_cached_load_and_reload_use_preowned_request_ids(self):
        self.lua.execute(
            """
            q = _PostSettlementGrowthQueueLogic
            q.ContinueQueue = function() continueCalls = continueCalls + 1 end
            syncLoad = true
            syncLoadMarker = "initial"
            q:BeginWithLoadWithOptions("OPEN_DUNGEON_EXPEDITION", false)
            assert(loadCalls == 1)
            assert(string.find(loadRequestHistory[1], "growth-q-load-", 1, true) == 1)
            assert(q.PendingLoadRequest == "" and not q.WaitingLoad)
            assert(q.Snapshot.marker == "initial" and continueCalls == 1)

            syncLoadMarker = "reload"
            q.WaitingResolve = true
            q.PendingResolveRequest = "resolve-in-flight"
            q:OnSkillParentReturn()
            assert(loadCalls == 2)
            assert(string.find(loadRequestHistory[2], "growth-q-reload-", 1, true) == 1)
            assert(q.PendingLoadRequest == "" and not q.WaitingLoad)
            assert(q.WaitingResolve and q.PendingResolveRequest == "resolve-in-flight")
            assert(q.Snapshot.marker == "reload" and continueCalls == 2)
            """
        )

    def test_begin_clear_finish_and_matching_failure_release_ids(self):
        self.lua.execute(
            """
            q = _PostSettlementGrowthQueueLogic
            local realContinue = q.ContinueQueue
            q.ContinueQueue = function() end
            q.PendingResolveRequest = "old-r"
            q.PendingLoadRequest = "old-l"
            q:BeginWithSnapshotWithOptions({characters={}}, "OPEN_DUNGEON_EXPEDITION", false)
            assert(q.PendingResolveRequest == "" and q.PendingLoadRequest == "")
            q.ContinueQueue = realContinue

            q.PendingResolveRequest = "clear-r"
            q.PendingLoadRequest = "clear-l"
            q.Snapshot = {characters={}}
            q:ClearActiveWithoutNavigate()
            assert(q.PendingResolveRequest == "" and q.PendingLoadRequest == "")

            q.Active = true
            q.WaitingResolve = true
            q.WaitingLoad = true
            q.PendingResolveRequest = "finish-r"
            q.PendingLoadRequest = "finish-l"
            q.Snapshot = {characters={}}
            q.ReturnAction = "OPEN_DUNGEON_EXPEDITION"
            q:FinishQueue()
            assert(not q.Active and not q.WaitingResolve and not q.WaitingLoad)
            assert(q.PendingResolveRequest == "" and q.PendingLoadRequest == "")
            assert(navigations == 1)

            q.Active = true
            q.WaitingResolve = true
            q.PendingResolveRequest = "failure-owned"
            q.FinishQueue = function(self)
                finishCalls = finishCalls + 1
                self.Active = false
                self.WaitingResolve = false
                self.WaitingLoad = false
                self.PendingResolveRequest = ""
                self.PendingLoadRequest = ""
            end
            """
        )
        self.g._PostSettlementGrowthQueueLogic.OnPostSettlementGrowthRequestResult(
            self.g._PostSettlementGrowthQueueLogic,
            self.event("ResolveLevelUp", "failure-owned", ok=False, code="SAVE_FAILED"),
        )
        self.assertEqual(self.g.finishCalls, 1)
        self.assertEqual(self.g._PostSettlementGrowthQueueLogic.PendingResolveRequest, "")
        self.assertFalse(self.g._PostSettlementGrowthQueueLogic.WaitingResolve)


if __name__ == "__main__":
    unittest.main(verbosity=2)
