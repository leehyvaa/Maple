import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
LOCAL_DEPS = ROOT / ".builder-work" / "ui-review-deps"
if LOCAL_DEPS.is_dir():
    sys.path.insert(0, str(LOCAL_DEPS))
sys.path.insert(0, str(ROOT / "tools" / "msw"))

from mlua_test_harness import create_harness


class PersistenceArchitectureRegressionTests(unittest.TestCase):
    def setUp(self):
        self.harness = create_harness()
        self.lua = self.harness.lua

    def test_uow_rejects_domain_key_target_mismatch(self):
        self.lua.execute(
            """
            test_manager = { LoadComplete = true, LoadSucceeded = true }
            test_coordinator = { WriteInProgress = false }
            test_resources = { PayloadJson = '{"schemaVersion":4}', RestorePayload = function(self, raw) self.PayloadJson = raw end }
            test_inventory = { PayloadJson = '{"schemaVersion":1}', RestorePayload = function(self, raw) self.PayloadJson = raw end }
            test_owner = {
                GetComponent = function(self, name)
                    if name == 'script.PlayerDBManagerComponent' then return test_manager end
                    if name == 'script.PlayerSaveCoordinatorComponent' then return test_coordinator end
                    if name == 'script.PlayerResourceComponent' then return test_resources end
                    if name == 'script.PlayerInventoryComponent' then return test_inventory end
                    return nil
                end
            }
            _PersistenceDomainRegistryLogic.GetDescriptor = function(self, key)
                if key == 'Resources' then return { componentType = 'script.PlayerResourceComponent' } end
                if key == 'Inventory' then return { componentType = 'script.PlayerInventoryComponent' } end
                return nil
            end
            """
        )
        participants = self.lua.table_from(
            [
                self.lua.table_from(
                    {
                        "target": self.lua.globals().test_resources,
                        "domainKey": "Inventory",
                    }
                )
            ]
        )
        logic = self.harness.classes["PersistenceUnitOfWorkLogic"]
        result = logic.Begin(logic, self.lua.globals().test_owner, participants)
        self.assertFalse(result["ok"])
        self.assertEqual("PERSISTENCE_PARTICIPANT_OWNERSHIP", result["code"])

    def test_resource_ledger_rejects_fractional_amount(self):
        logic = self.harness.load_class("ResourceLedgerDomainLogic", {"Classify", "ResolveStore"})
        self.lua.execute(
            """
            _ResourceLedgerCatalogLogic = {
                GetStore = function(self, itemId)
                    if itemId == 'gold' then return 'GOLD' end
                    return ''
                end
            }
            """
        )
        result = logic.Classify(logic, self.lua.table_from({"gold": 1.5}))
        self.assertFalse(result["ok"])
        self.assertEqual("LEDGER_AMOUNT_INVALID", result["code"])

    def test_wallet_financial_debit_rejects_non_integer_and_wrong_store(self):
        support = self.harness.classes["PlayerResourceSupportLogic"]
        self.lua.execute(
            """
            _ResourceLedgerCatalogLogic = {
                AcceptsIntoStore = function(self, store, itemId)
                    return store == 'WALLET' and (itemId == 'ore' or itemId == 'expedition_token')
                end,
                GetStore = function(self, itemId)
                    if itemId == 'gold' then return 'GOLD' end
                    if itemId == 'ore' or itemId == 'expedition_token' then return 'WALLET' end
                    if itemId == 'skill_stone' then return 'STACKABLE' end
                    return ''
                end
            }
            """
        )
        data = self.lua.table_from(
            {
                "dataVersion": 1,
                "gold": 10,
                "wallet": {"ore": 10, "gold": 10, "expedition_token": 10},
                "financialOps": {"schemaVersion": 1},
            },
            recursive=True,
        )
        fractional = support.SupportBeginWalletDebit(
            support,
            data,
            "operation-123",
            "fingerprint-123",
            self.lua.table_from({"ore": 1.5}),
        )
        self.assertFalse(fractional["ok"])
        self.assertEqual("AMOUNT_INVALID", fractional["code"])
        self.assertEqual(10, data["wallet"]["ore"])

        wrong_store = support.SupportBeginWalletDebit(
            support,
            data,
            "operation-456",
            "fingerprint-456",
            self.lua.table_from({"skill_stone": 1}),
        )
        self.assertFalse(wrong_store["ok"])
        self.assertEqual("WALLET_KEY_INVALID", wrong_store["code"])

        # Donations debit gold: the ledger gold id routes to the scalar, never the wallet map.
        gold = support.SupportBeginWalletDebit(
            support, data, "operation-789", "fingerprint-789", self.lua.table_from({"gold": 1}))
        self.assertTrue(gold["ok"])
        self.assertEqual(9, data["gold"])
        self.assertEqual(10, data["wallet"]["gold"])

        # Expedition tokens are spent only by expedition token shop orders.
        token = support.SupportBeginWalletDebit(
            support, data, "operation-790", "fingerprint-790", self.lua.table_from({"expedition_token": 1}))
        self.assertFalse(token["ok"])
        self.assertEqual("EXPEDITION_TOKEN_SHOP_ONLY", token["code"])
        self.assertEqual(10, data["wallet"]["expedition_token"])

    def test_gold_spend_rejects_fractional_amount(self):
        support = self.harness.classes["PlayerResourceSupportLogic"]
        data = self.lua.table_from(
            {
                "dataVersion": 1,
                "gold": 10,
                "appliedOps": {"schemaVersion": 1},
                "appliedOpOrder": ["__ORDER_SENTINEL__"],
            },
            recursive=True,
        )
        result = support.SupportSpendGoldOnce(support, data, "operation-789", 1.5)
        self.assertFalse(result["ok"])
        self.assertEqual("AMOUNT_INVALID", result["code"])
        self.assertEqual(10, data["gold"])

    def test_energy_schedule_change_advances_projection_version(self):
        support = self.harness.classes["PlayerResourceSupportLogic"]
        data = self.lua.table_from(
            {
                "dataVersion": 7,
                "energy": {
                    "current": 3,
                    "max": 3,
                    "rechargeIntervalMs": 1000,
                    "nextRechargeAtUtcMs": 12345,
                },
            },
            recursive=True,
        )
        result = support.SupportRefreshEnergy(support, data, 20000)
        self.assertTrue(result["changed"])
        self.assertEqual(0, data["energy"]["nextRechargeAtUtcMs"])
        self.assertEqual(8, data["dataVersion"])

    def _prepare_load_bridge(self):
        self.harness.load_class("UIPresentationEventBusLogic")
        self.harness.load_class("UIPresentationBridgeSupportLogic")
        self.harness.load_class("AccountAvailabilityPresentationLogic")
        self.lua.execute(
            """
            -- Exercise Load retry ownership outside the separate Maker startup-smoke path.
            Environment.IsMakerPlay = function() return false end
            timers, cleared, requests, results = {}, {}, {}, {}
            next_timer = 0
            _TimerService = {
                ClearTimer = function(self, id) cleared[id] = true; timers[id] = nil end,
                SetTimerOnce = function(self, callback, delay)
                    next_timer = next_timer + 1
                    timers[next_timer] = callback
                    return next_timer
                end
            }
            _GameRequestBridgeSessionLogic = {
                RequestLoad = function(self, bridge, id) table.insert(requests, id) end
            }
            _UIPresentationEventBusLogic.Publish = function(self, topic, action, payload)
                table.insert(results, _HttpService:JSONDecode(payload))
            end
            -- The bridge publisher uses its own event port after the UI dependency split.
            _UIPresentationBridgeSupportLogic.Publish = _UIPresentationEventBusLogic.Publish
            fire_timer = function(id)
                local callback = timers[id]
                timers[id] = nil
                if callback then callback() end
            end
            """
        )
        bridge = self.lua.table_from(
            {
                "_T": {"responseDomainStamp": "stamp:1"},
                "SnapshotCacheValid": False,
                "CachedSnapshotJson": "",
                "CachedSnapshotVersion": 0,
                "CachedDomainStamp": "",
                "CachedStaticContentJson": "",
                "SnapshotCacheAge": 9,
                "LastRequestContext": "",
                "ResultSequence": 0,
            },
            recursive=True,
        )
        self.lua.globals().test_bridge = bridge
        self.lua.execute("setmetatable(test_bridge, {__index = _GameRequestBridgeComponent})")
        # 2026-09-27 cycle plan P2: load retries leave through the port the client composition root installs.
        self.lua.execute("""
            test_bridge.LoadPort = function(id) _GameRequestBridgeSessionLogic:RequestLoad(test_bridge, id) end
            test_bridge.ResultPort = function() end
            test_bridge.MailChangedPort = function() end
        """)
        return bridge

    def _load_result(self, bridge, request_id, ok=False):
        support = self.harness.classes["GameRequestBridgeSupportLogic"]
        payload = '{}' if ok else '{"retryPolicy":{"maxAttempts":2,"delayMs":1000,"millisecondsPerSecond":1000}}'
        support.ApplyResult(support, bridge, "Load", ok, "OK" if ok else "LOAD_NOT_READY", "", payload, 3, request_id)

    def test_successful_load_does_not_cancel_another_screens_retry(self):
        bridge = self._prepare_load_bridge()
        self._load_result(bridge, "ui-open-123")
        self._load_result(bridge, "load-bootstrap-123", ok=True)
        bridge.AdvanceLoadRecovery(bridge, 12)
        self.assertEqual("ui-open-123", self.lua.globals().requests[1])

    def test_concurrent_loads_keep_their_ids_and_cancel_only_completed_retry(self):
        bridge = self._prepare_load_bridge()
        self._load_result(bridge, "load-bootstrap-123")
        self._load_result(bridge, "ui-open-123")
        self.assertIsNone(self.lua.globals().cleared[1])
        self._load_result(bridge, "ui-open-123", ok=True)
        self.assertIsNone(bridge['_T']['loadRetries']['ui-open-123'])
        bridge.AdvanceLoadRecovery(bridge, 12)
        self.assertEqual("load-bootstrap-123", self.lua.globals().requests[1])

    def test_duplicate_pending_failure_does_not_spend_retry_budget_and_exhaustion_replies(self):
        bridge = self._prepare_load_bridge()
        for _ in range(4):
            self._load_result(bridge, "ui-open-123")
        self.assertEqual(0, self.lua.globals().next_timer)
        self.assertEqual(0, bridge['_T']['loadRetries']['ui-open-123']['attempts'])
        bridge.AdvanceLoadRecovery(bridge, 12)
        self._load_result(bridge, "ui-open-123")
        bridge.AdvanceLoadRecovery(bridge, 12)
        self._load_result(bridge, "ui-open-123")
        self.assertEqual(2, len(self.lua.globals().requests))
        result = self.lua.globals().results[1]
        self.assertIsNotNone(result, "Exhausted requests must release the owning UI with a failure")
        self.assertFalse(result["ok"])
        self.assertEqual("ui-open-123", result["clientActionId"])

    def test_destroyed_bridge_has_no_queued_native_retry_callback(self):
        bridge = self._prepare_load_bridge()
        self.lua.globals().bridge_data = bridge
        self.lua.execute(
            """
            bridge_destroyed = false
            -- Engine components cannot be accessed after destruction. A plain table masks this bug.
            isvalid = function(value) return value ~= nil and not bridge_destroyed end
            bridge_proxy = setmetatable({}, {
                __index = function(self, key)
                    assert(not bridge_destroyed, 'read after destruction: ' .. key)
                    return bridge_data[key]
                end,
                __newindex = function(self, key, value)
                    assert(not bridge_destroyed, 'write after destruction: ' .. key)
                    bridge_data[key] = value
                end
            })
            """
        )
        bridge = self.lua.globals().bridge_proxy
        retry_policy = self.lua.table_from(
            {"maxAttempts": 3, "delayMs": 1000, "millisecondsPerSecond": 1000}
        )
        bridge.ScheduleLoadRetry(bridge, "request-456", retry_policy)
        self.assertEqual(0, self.lua.globals().next_timer)
        self.lua.globals().bridge_destroyed = True
        self.lua.globals().fire_timer(1)
        self.assertEqual(0, len(self.lua.globals().requests))

    def test_bridge_teardown_clears_read_owners_and_stops_frame_retry(self):
        bridge = self._prepare_load_bridge()
        self._load_result(bridge, "load-bootstrap-123")
        self._load_result(bridge, "ui-open-123")
        bridge.OnEndPlay(bridge)
        bridge.AdvanceLoadRecovery(bridge, 30)
        self.assertEqual(0, len(bridge['_T']['loadRetries']))
        self.assertEqual(0, len(self.lua.globals().requests))


if __name__ == "__main__":
    unittest.main()
