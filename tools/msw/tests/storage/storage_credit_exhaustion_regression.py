"""Host regressions for DataStorage resource-exhaustion retry boundaries.

Actual authored SharedStorageLogic and EndgameSnapshotStorageLogic methods run
through mlua_test_harness. Native storage, retry wait, clock and diagnostics are
explicit ports; no product data, Maker build, or live DataStorage is involved.
"""
import csv
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
LOCAL_DEPS = ROOT / ".builder-work" / "ui-review-deps"
if LOCAL_DEPS.is_dir():
    sys.path.insert(0, str(LOCAL_DEPS))
sys.path.insert(0, str(ROOT / "tools" / "msw"))

from mlua_test_harness import create_harness


class StorageCreditExhaustionRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.h.load_class("DiagnosticLogLogic")
        self.shared = self.h.load_class("SharedStorageLogic")
        self.endgame = self.h.load_class("EndgameSnapshotStorageLogic")
        self.lua.globals()._UtilLogic.ElapsedSeconds = 100
        self.shared.LastKnownGood = self.lua.table()
        self.shared.FailureInjection = self.lua.table()
        self.lua.execute(r'''
            wait_calls = {}
            get_codes = {}
            set_codes = {}
            update_codes = {}
            sortable_codes = {}
            get_calls = 0
            set_calls = 0
            update_calls = 0
            sortable_calls = 0

            function nextCode(sequence, index, fallback)
                return sequence[index] or fallback
            end

            native = {
                GetAndWait = function(self, key)
                    get_calls = get_calls + 1
                    local code = nextCode(get_codes, get_calls, 0)
                    if code == 0 then return 0, 'native-value-' .. tostring(get_calls) end
                    return code, ''
                end,
                SetAndWait = function(self, key, value)
                    set_calls = set_calls + 1
                    return nextCode(set_codes, set_calls, 0)
                end,
                UpdateAndWait = function(self, key, expected, value)
                    update_calls = update_calls + 1
                    local code = nextCode(update_codes, update_calls, 0)
                    if code == 0 then return 0, 'native-update-' .. tostring(update_calls) end
                    if code == 2000000 then return code, 'current-token' end
                    return code, ''
                end
            }
            sortable = {
                SetAndWait = function(self, key, value)
                    sortable_calls = sortable_calls + 1
                    return nextCode(sortable_codes, sortable_calls, 0)
                end
            }
            _DataStorageService = {
                GetGlobalDataStorage = function(self, name)
                    assert(name == 'test-store')
                    return native
                end,
                GetSortableDataStorage = function(self, name)
                    assert(name == 'snapshot-store:PowerIndex')
                    return sortable
                end
            }
            _SharedStoragePolicyCatalogLogic = {
                EnsureLoaded = function() return true end,
                GetInteger = function(self, key)
                    assert(key == 'MAX_PAYLOAD_BYTES')
                    return 32768
                end,
                GetString = function() return '' end,
                WaitBeforeCasRetry = function(self, attempt)
                    table.insert(wait_calls, attempt)
                end
            }
        ''')

    def test_missing_policy_never_uses_a_fallback_or_contacts_storage(self):
        self.lua.execute("_SharedStoragePolicyCatalogLogic.EnsureLoaded=function()return false end")
        for result in (self.shared.Set(self.shared,'test-store','key','value'),
                       self.shared.CompareAndSwap(self.shared,'test-store','key','','value')):
            self.assertFalse(result.ok)
            self.assertEqual(result.code,'STORAGE_POLICY_UNAVAILABLE')
        self.assertEqual(self.counts(),{'get':0,'set':0,'update':0,'sortable':0,'waits':0})

    def test_shared_payload_boundary_uses_the_declared_policy(self):
        self.assertTrue(self.shared.Set(self.shared,'test-store','key','x'*32768).ok)
        self.assertEqual(self.shared.Set(self.shared,'test-store','key','x'*32769).code,'PAYLOAD_TOO_LARGE')
        self.assertEqual(self.shared.CompareAndSwap(self.shared,'test-store','key','','x'*32769).code,'PAYLOAD_TOO_LARGE')
        self.assertEqual(self.counts()['set'],1)
        self.assertEqual(self.counts()['update'],0)

    def sequence(self, name, values):
        self.lua.globals()[name] = self.lua.table_from(values)

    def counts(self):
        g = self.lua.globals()
        return {
            "get": g.get_calls,
            "set": g.set_calls,
            "update": g.update_calls,
            "sortable": g.sortable_calls,
            "waits": len(g.wait_calls),
        }

    def assert_exhausted(self, result, code):
        self.assertFalse(result.ok)
        self.assertEqual(result.code, code)
        self.assertEqual(result.nativeCode, 1000005)
        self.assertTrue(result.resourceExhausted)
        self.assertFalse(result.retryable)

    def test_get_exhaustion_stops_after_first_attempt(self):
        self.sequence("get_codes", [1000005, 0, 0])
        result = self.shared.Get(self.shared, "test-store", "secret-key")
        self.assert_exhausted(result, "STORAGE_READ_FAILED")
        self.assertEqual(self.counts(), {"get": 1, "set": 0, "update": 0, "sortable": 0, "waits": 0})

    def test_get_exhaustion_preserves_last_known_good_with_error_metadata(self):
        self.shared.LastKnownGood["test-store|secret-key"] = "cached-value"
        self.sequence("get_codes", [1000005, 0, 0])
        result = self.shared.Get(self.shared, "test-store", "secret-key")
        self.assertTrue(result.ok)
        self.assertEqual(result.code, "LAST_KNOWN_GOOD")
        self.assertEqual(result.value, "cached-value")
        self.assertTrue(result.stale)
        self.assertEqual(result.nativeCode, 1000005)
        self.assertTrue(result.resourceExhausted)
        self.assertFalse(result.retryable)
        self.assertEqual(self.counts()["get"], 1)
        self.assertEqual(self.counts()["waits"], 0)

    def test_get_missing_is_normal_success_and_updates_cache(self):
        self.sequence("get_codes", [1000002])
        result = self.shared.Get(self.shared, "test-store", "missing-key")
        self.assertTrue(result.ok)
        self.assertEqual(result.code, "OK")
        self.assertTrue(result.missing)
        self.assertEqual(result.value, "")
        self.assertEqual(self.shared.LastKnownGood["test-store|missing-key"], "")
        self.assertEqual(self.counts()["get"], 1)
        self.assertEqual(self.counts()["waits"], 0)

    def test_get_timeout_keeps_three_attempts_and_two_waits(self):
        self.sequence("get_codes", [1000004, 1000004, 1000004])
        result = self.shared.Get(self.shared, "test-store", "timeout-key")
        self.assertFalse(result.ok)
        self.assertEqual(result.code, "STORAGE_READ_FAILED")
        self.assertTrue(result.retryable)
        self.assertFalse(result.resourceExhausted is True)
        self.assertEqual(self.counts()["get"], 3)
        self.assertEqual(self.counts()["waits"], 2)

    def test_get_timeout_then_exhaustion_stops_on_second_attempt_after_one_wait(self):
        self.sequence("get_codes", [1000004, 1000005, 0])
        result = self.shared.Get(self.shared, "test-store", "mixed-key")
        self.assert_exhausted(result, "STORAGE_READ_FAILED")
        self.assertEqual(self.counts()["get"], 2)
        self.assertEqual(self.counts()["waits"], 1)

    def test_set_exhaustion_stops_after_first_attempt(self):
        self.sequence("set_codes", [1000005, 0, 0])
        result = self.shared.Set(self.shared, "test-store", "secret-key", "payload")
        self.assert_exhausted(result, "STORAGE_WRITE_FAILED")
        self.assertIsNone(self.shared.LastKnownGood["test-store|secret-key"])
        self.assertEqual(self.counts()["set"], 1)
        self.assertEqual(self.counts()["waits"], 0)

    def test_set_timeout_keeps_three_attempts_and_two_waits(self):
        self.sequence("set_codes", [1000004, 1000004, 1000004])
        result = self.shared.Set(self.shared, "test-store", "timeout-key", "payload")
        self.assertFalse(result.ok)
        self.assertEqual(result.code, "STORAGE_WRITE_FAILED")
        self.assertTrue(result.retryable)
        self.assertFalse(result.resourceExhausted is True)
        self.assertEqual(self.counts()["set"], 3)
        self.assertEqual(self.counts()["waits"], 2)

    def test_set_timeout_then_exhaustion_stops_on_second_attempt_after_one_wait(self):
        self.sequence("set_codes", [1000004, 1000005, 0])
        result = self.shared.Set(self.shared, "test-store", "mixed-key", "payload")
        self.assert_exhausted(result, "STORAGE_WRITE_FAILED")
        self.assertEqual(self.counts()["set"], 2)
        self.assertEqual(self.counts()["waits"], 1)

    def test_cas_exhaustion_is_terminal_non_conflict(self):
        self.sequence("update_codes", [1000005])
        result = self.shared.CompareAndSwap(
            self.shared, "test-store", "secret-key", "old", "new"
        )
        self.assert_exhausted(result, "STORAGE_UPDATE_FAILED")
        self.assertFalse(result.conflict is True)
        self.assertEqual(self.counts()["update"], 1)
        self.assertEqual(self.counts()["waits"], 0)

    def test_cas_conflict_preserves_retryable_conflict_contract(self):
        self.sequence("update_codes", [2000000])
        result = self.shared.CompareAndSwap(
            self.shared, "test-store", "conflict-key", "old", "new"
        )
        self.assertFalse(result.ok)
        self.assertEqual(result.code, "STORAGE_CONFLICT")
        self.assertTrue(result.conflict)
        self.assertTrue(result.retryable)
        self.assertFalse(result.resourceExhausted is True)
        self.assertEqual(result.value, "current-token")
        self.assertEqual(self.counts()["update"], 1)

    def test_power_index_exhaustion_stops_immediately_and_reports_actual_attempts(self):
        self.sequence("sortable_codes", [1000005, 0, 0])
        result = self.endgame.CommitPowerIndex(
            self.endgame, "snapshot-store", "snapshot-id", 123, 3
        )
        self.assertFalse(result.ok)
        self.assertEqual(result.code, "SNAPSHOT_INDEX_SAVE_1000005")
        self.assertEqual(result.attempts, 1)
        self.assertEqual(self.counts()["sortable"], 1)
        self.assertEqual(self.counts()["waits"], 0)

    def test_power_index_transient_failure_uses_budget_without_final_extra_wait(self):
        self.sequence("sortable_codes", [1000004, 1000004, 1000004])
        result = self.endgame.CommitPowerIndex(
            self.endgame, "snapshot-store", "snapshot-id", 123, 3
        )
        self.assertFalse(result.ok)
        self.assertEqual(result.code, "SNAPSHOT_INDEX_SAVE_1000004")
        self.assertEqual(result.attempts, 3)
        self.assertEqual(self.counts()["sortable"], 3)
        self.assertEqual(self.counts()["waits"], 2)

    def test_power_index_timeout_then_exhaustion_waits_once_and_stops_at_two(self):
        self.sequence("sortable_codes", [1000004, 1000005, 0])
        result = self.endgame.CommitPowerIndex(
            self.endgame, "snapshot-store", "snapshot-id", 123, 3
        )
        self.assertFalse(result.ok)
        self.assertEqual(result.code, "SNAPSHOT_INDEX_SAVE_1000005")
        self.assertEqual(result.attempts, 2)
        self.assertEqual(self.counts()["sortable"], 2)
        self.assertEqual(self.counts()["waits"], 1)

    def install_outer_retry_ports(self, raw_value="", get_code=0):
        self.global_mail = self.h.load_class("GlobalMailCampaignLogic")
        self.h.load_class("PersonalMailQueueStorageLogic")
        self.personal_mail = self.h.load_class("PersonalMailDeliveryLogic")
        self.liveops = self.h.load_class("LiveOpsOverrideSupportLogic")
        self.audit = self.h.load_class("OperatorAuditStorageLogic")
        self.lua.globals().outer_raw_value = raw_value
        self.lua.globals().outer_get_code = get_code
        self.lua.execute(r'''
            get_calls = 0
            update_calls = 0
            wait_calls = {}
            update_codes = {}
            native.GetAndWait = function(self, key)
                get_calls = get_calls + 1
                return outer_get_code, outer_raw_value
            end
            native.UpdateAndWait = function(self, key, expected, value)
                update_calls = update_calls + 1
                local code = nextCode(update_codes, update_calls, 0)
                if code == 2000000 then return code, outer_raw_value end
                if code == 0 then return 0, value end
                return code, ''
            end
            _SharedStoragePolicyCatalogLogic.GetString = function(self, key) return 'test-store' end
            _SharedStoragePolicyCatalogLogic.WaitBeforeCasRetry = function(self, attempt)
                table.insert(wait_calls, attempt)
            end
            _OperationalFlagLogic = { IsFeatureEnabled = function() return true end }
            _MailCatalogLogic = {
                MailTemplates = { tpl = { enabled = true, title = 'Test', message = 'Body',
                    sender = 'System', retentionDays = 7, attachmentJson = '{}' } },
                EnsureLoaded = function() return true end
            }
            _UtcSchedulePolicyLogic = {
                NowUtcMs = function() return 100000 end,
                GetCycleStartUtcMs = function(self, cycle, value) return 86400000 end,
                NormalizePersistedUtcMs = function(self, value) return value end
            }
            _UserService = {
                UserEntities = { Values = {} },
                GetUserEntityByUserId = function() return nil end
            }
        ''')

    def test_global_mail_register_exhaustion_stops_outer_loop(self):
        self.install_outer_retry_ports('{"schemaVersion":1,"revision":0,"campaigns":[]}')
        self.sequence("update_codes", [1000005, 0, 0])
        result = self.global_mail.Register(self.global_mail, "tpl", "campaign-a")
        self.assert_exhausted(result, "STORAGE_UPDATE_FAILED")
        self.assertEqual(self.counts()["get"], 1)
        self.assertEqual(self.counts()["update"], 1)
        self.assertEqual(self.counts()["waits"], 0)

    def test_global_mail_revoke_conflict_keeps_three_outer_attempts(self):
        raw = ('{"schemaVersion":1,"revision":0,"campaigns":'
               '[{"campaignId":"campaign-a","templateId":"tpl","revoked":false}]}')
        self.install_outer_retry_ports(raw)
        self.sequence("update_codes", [2000000, 2000000, 2000000])
        result = self.global_mail.Revoke(self.global_mail, "campaign-a")
        self.assertFalse(result.ok)
        self.assertEqual(result.code, "MAIL_CAMPAIGN_CONFLICT")
        self.assertEqual(self.counts()["get"], 3)
        self.assertEqual(self.counts()["update"], 3)
        self.assertEqual(self.counts()["waits"], 2)

    def test_personal_mail_queue_exhaustion_stops_outer_loop(self):
        self.install_outer_retry_ports('{"schemaVersion":2,"revision":0,"deliveries":[],"receipts":{"schemaVersion":1}}')
        self.sequence("update_codes", [1000005, 0, 0])
        result = self.personal_mail.Queue(
            self.personal_mail, "user-a", "tpl", "delivery-a", 0
        )
        self.assert_exhausted(result, "STORAGE_UPDATE_FAILED")
        self.assertEqual(self.counts()["get"], 1)
        self.assertEqual(self.counts()["update"], 1)
        self.assertEqual(self.counts()["waits"], 0)

    def test_personal_mail_ingest_ack_exhaustion_keeps_committed_mail(self):
        raw = ('{"schemaVersion":2,"revision":0,"deliveries":'
               '[{"deliveryId":"delivery-a","templateId":"tpl","deliverAtUtcMs":0}],'
               '"receipts":{"schemaVersion":1}}')
        self.install_outer_retry_ports(raw)
        self.sequence("update_codes", [1000005, 0, 0])
        self.h.load_class("PlayerGeneralMailComponent")
        self.h.load_class("NotificationBadgeProjectionLogic", {"PushMail"})
        self.h.load_class("GeneralMailLogic", {
            "GetOperationsPolicy", "PersistenceBudgetBytes", "PayloadBytes", "RemoveTerminalMail", "CompactData",
            "CompactAcknowledgedDeliveryReceipts", "LogCompaction", "DeliverTemplate",
        })
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs/PersistenceDomainData.csv").open(encoding="utf-8-sig", newline="") as stream:
            mail_policy = next(row for row in csv.DictReader(stream) if row["domainKey"] == "GeneralMail")
        self.lua.globals().mail_budget = int(mail_policy["warnBytes"])
        self.lua.execute(r'''
            _PersistenceDomainRegistryLogic.GetDescriptor = function(_, key)
                assert(key == "GeneralMail")
                return {warnBytes=mail_budget}
            end
            commit_calls = 0
            rollback_calls = 0
            notify_calls = 0
            deliver_calls = 0
            -- Run the actual mailbox working-copy and compaction path; only commit I/O is a port.
            mail_component = setmetatable({ _T = {} }, { __index = _PlayerGeneralMailComponent })
            bridge_component = {
                NotifyGeneralMailChanged = function()
                    notify_calls = notify_calls + 1
                end
            }
            owner = {
                PlayerComponent = { UserId = 'user-a' },
                GetComponent = function(self, typeName)
                    if typeName == 'script.PlayerGeneralMailComponent' then return mail_component end
                    if typeName == 'script.GameRequestBridgeComponent' then return bridge_component end
                    return nil
                end
            }
            mail_component.Entity = owner
            mail_component:Hydrate(mail_component:BuildDefaultPayload())
            committed_mail = mail_component.PayloadJson
            _MailCatalogLogic.MailTemplates.tpl = { enabled = true, title = 'Fixture', message = 'Test',
                sender = 'Test', attachmentJson = '{}', retentionDays = 1 }
            _PersistenceDomainRegistryLogic.GeneralMailKey = 'GeneralMail'
            _PersistenceUnitOfWorkLogic = {
                Begin = function() return { ok = true } end,
                Commit = function()
                    commit_calls = commit_calls + 1
                    committed_mail = mail_component.PayloadJson
                    return { ok = true }
                end,
                Rollback = function()
                    rollback_calls = rollback_calls + 1
                    mail_component:RestorePayload(committed_mail)
                end
            }
            local deliver = _GeneralMailLogic.DeliverTemplate
            _GeneralMailLogic.DeliverTemplate = function(self, target, templateId, deliveryId)
                deliver_calls = deliver_calls + 1
                return deliver(self, target, templateId, deliveryId)
            end
        ''')
        result = self.personal_mail.Ingest(
            self.personal_mail, self.lua.globals().owner, "user-a"
        )
        self.assertTrue(result.ok)
        self.assertEqual(result.code, "DELIVERY_ACK_DEFERRED")
        g = self.lua.globals()
        self.assertEqual(g.commit_calls, 1)
        self.assertEqual(g.rollback_calls, 0)
        self.assertEqual(g.deliver_calls, 1)
        self.assertEqual(g.notify_calls, 0)
        self.assertEqual(self.counts()["get"], 1)
        self.assertEqual(self.counts()["update"], 1)
        self.assertEqual(self.counts()["waits"], 0)
        self.lua.execute('''
            local saved = _HttpService:JSONDecode(committed_mail)
            assert(saved.mails['mail:personal:delivery-a'] ~= nil)
            assert(saved.delivered['personal:delivery-a'] == 100000)
            assert(mail_component.PayloadJson == committed_mail)
        ''')

    def test_liveops_mutate_exhaustion_stops_outer_loop(self):
        self.install_outer_retry_ports('{"schemaVersion":1,"revision":0,"items":{"schemaVersion":1}}')
        self.sequence("update_codes", [1000005, 0, 0])
        result = self.liveops.Mutate(
            self.liveops, "LIVEOPS_CONFIG_STORAGE_NAME", "state", "item-a",
            self.lua.table_from({"enabled": True}), False
        )
        self.assert_exhausted(result, "STORAGE_UPDATE_FAILED")
        self.assertEqual(self.counts()["get"], 1)
        self.assertEqual(self.counts()["update"], 1)
        self.assertEqual(self.counts()["waits"], 0)

    def test_liveops_mutate_conflict_keeps_three_outer_attempts(self):
        self.install_outer_retry_ports('{"schemaVersion":1,"revision":0,"items":{"schemaVersion":1}}')
        self.sequence("update_codes", [2000000, 2000000, 2000000])
        result = self.liveops.Mutate(
            self.liveops, "LIVEOPS_CONFIG_STORAGE_NAME", "state", "item-a",
            self.lua.table_from({"enabled": True}), False
        )
        self.assertFalse(result.ok)
        self.assertEqual(result.code, "LIVEOPS_OVERRIDE_CONFLICT")
        self.assertEqual(self.counts()["get"], 3)
        self.assertEqual(self.counts()["update"], 3)
        self.assertEqual(self.counts()["waits"], 2)

    def install_liveops_creation_ports(self, ticket=1):
        self.install_outer_retry_ports("", 1000002)
        self.lua.globals().initialization_ticket = ticket
        self.lua.execute('''
            _DataStorageService.GetSortableDataStorage=function(_,name)
                assert(name=='DE_LIVEOPS_INIT_V1')
                return {IncreaseAndWait=function(_,key,delta)
                    assert(key=='override:test-store:announcements' and delta==1)
                    return 0,initialization_ticket
                end}
            end
            native.UpdateAndWait=function()
                update_calls=update_calls+1
                return 1000002,''
            end
            native.SetAndWait=function(_,key,value)
                set_calls=set_calls+1
                created_value=value
                return nextCode(set_codes,set_calls,0)
            end
        ''')

    def create_liveops_item(self):
        return self.liveops.Mutate(self.liveops, "LIVEOPS_ANNOUNCEMENT_STORAGE_NAME",
                                   "announcements", "item-a", self.lua.table_from({"enabled": True}), False)

    def test_liveops_first_write_uses_elected_creation_not_update(self):
        self.install_liveops_creation_ports()
        result = self.create_liveops_item()
        self.assertTrue(result.ok)
        self.assertEqual(result.revision, 1)
        self.assertEqual(self.counts()["set"], 1)
        self.assertEqual(self.counts()["update"], 0)
        self.assertTrue(self.lua.eval('_HttpService:JSONDecode(created_value).items["item-a"].enabled'))

    def test_liveops_non_elected_writer_never_overwrites(self):
        self.install_liveops_creation_ports(ticket=2)
        result = self.create_liveops_item()
        self.assertFalse(result.ok)
        self.assertEqual(result.code, "LIVEOPS_INITIALIZATION_PENDING")
        self.assertEqual(self.counts()["set"], 0)
        self.assertEqual(self.counts()["update"], 0)

    def test_liveops_uncertain_creation_does_not_retry_unconditional_set(self):
        self.install_liveops_creation_ports()
        self.sequence("set_codes", [1000004, 0])
        result = self.create_liveops_item()
        self.assertFalse(result.ok)
        self.assertEqual(result.code, "LIVEOPS_INITIALIZATION_UNCONFIRMED")
        self.assertEqual(self.counts()["set"], 1)
        self.assertEqual(self.counts()["update"], 0)
        self.assertEqual(self.counts()["waits"], 0)

    def test_liveops_missing_update_error_is_not_reported_as_conflict(self):
        self.install_outer_retry_ports('{"schemaVersion":1,"revision":1,"items":{"schemaVersion":1}}')
        self.sequence("update_codes", [1000002, 1000002, 1000002])
        result = self.create_liveops_item()
        self.assertFalse(result.ok)
        self.assertEqual(result.code, "STORAGE_UPDATE_FAILED")
        self.assertEqual(result.nativeCode, 1000002)

    def install_audit_append_ports(self):
        self.install_outer_retry_ports("", 1000002)
        self.lua.execute('''
            _DataStorageService.GetSortableDataStorage=function(_,name)
                assert(name=='test-store_INDEX_V2')
                return {IncreaseAndWait=function()
                    sortable_calls=sortable_calls+1
                    return nextCode(sortable_codes,sortable_calls,0),sortable_calls
                end}
            end
        ''')

    def test_mail_initializer_creates_only_elected_scoped_document(self):
        self.lua.execute('''
            election_ticket=1
            _DataStorageService.GetSortableDataStorage=function(_,name)
                assert(name=='DE_MAIL_INIT_V1')
                return {IncreaseAndWait=function() return 0,election_ticket end}
            end
            _DataStorageService.GetGlobalDataStorage=function() return native end
        ''')
        result = self.shared.InitializeMailDocument(self.shared, "DE_GLOBAL_MAIL_V1", "campaigns", "payload")
        self.assertTrue(result.ok)
        self.assertEqual(self.counts()["set"], 1)
        self.lua.globals().election_ticket = 2
        result = self.shared.InitializeMailDocument(self.shared, "DE_GENERAL_MAIL_DELIVERY_V1", "recipient:test", "payload")
        self.assertFalse(result.ok)
        self.assertEqual(self.counts()["set"], 1)
        result = self.shared.InitializeMailDocument(self.shared, "account", "session", "payload")
        self.assertEqual(result.code, "MAIL_INITIALIZER_SCOPE_INVALID")
        self.assertEqual(self.counts()["set"], 1)

    def test_mail_initializer_timeout_never_repeats_set(self):
        self.lua.execute('''
            _DataStorageService.GetSortableDataStorage=function()
                return {IncreaseAndWait=function() return 0,1 end}
            end
            _DataStorageService.GetGlobalDataStorage=function() return native end
        ''')
        self.sequence("set_codes", [1000004, 0])
        result = self.shared.InitializeMailDocument(self.shared, "DE_GLOBAL_MAIL_V1", "campaigns", "payload")
        self.assertEqual(result.code, "MAIL_INITIALIZATION_UNCONFIRMED")
        self.assertEqual(self.counts()["set"], 1)
        self.assertEqual(self.counts()["waits"], 0)

    def test_empty_delivery_queue_encodes_with_native_empty_table_rejection(self):
        queue = self.h.load_class("PersonalMailQueueStorageLogic")
        self.lua.execute('''
            original_encode=_HttpService.JSONEncode
            _HttpService.JSONEncode=function(self,value)
                local function rejectEmpty(item)
                    if type(item)~='table' then return end
                    assert(next(item)~=nil,'LuaTableToJsonType.UnknownType')
                    for _,child in pairs(item) do rejectEmpty(child) end
                end
                rejectEmpty(value)
                return original_encode(self,value)
            end
        ''')
        state = self.lua.eval('{schemaVersion=2,revision=4,deliveries={},receipts={schemaVersion=1,delivered=123}}')
        encoded = queue.EncodeState(queue, state)
        import json
        decoded = json.loads(encoded)
        self.assertEqual(decoded["deliveries"], [])
        self.assertEqual(decoded["receipts"]["delivered"], 123)
        self.assertEqual(decoded["revision"], 4)

    def test_operator_audit_append_exhaustion_stops_without_retry(self):
        self.install_audit_append_ports()
        self.sequence("set_codes", [1000005, 0, 0])
        result = self.audit.Record(
            self.audit, "operator-a", "ACTION", "target-a", True, "OK"
        )
        self.assert_exhausted(result, "AUDIT_APPEND_FAILED")
        self.assertEqual(self.counts()["get"], 0)
        self.assertEqual(self.counts()["set"], 1)
        self.assertEqual(self.counts()["update"], 0)
        self.assertEqual(self.counts()["waits"], 0)

    def test_operator_audit_index_exhaustion_never_writes_record(self):
        self.install_audit_append_ports()
        self.sequence("sortable_codes", [1000005, 0, 0])
        result = self.audit.Record(
            self.audit, "operator-a", "ACTION", "target-a", True, "OK"
        )
        self.assert_exhausted(result, "AUDIT_INDEX_FAILED")
        self.assertEqual(self.counts()["sortable"], 1)
        self.assertEqual(self.counts()["set"], 0)
        self.assertEqual(self.counts()["update"], 0)
        self.assertEqual(self.counts()["waits"], 0)


if __name__ == "__main__":
    unittest.main()
