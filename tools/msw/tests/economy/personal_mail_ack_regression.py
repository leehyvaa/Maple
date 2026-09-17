"""Personal mail must ACK durable deliveries even after their template retires.

Executes authored Ingest/LoadState, DeliverTemplate, mailbox, UTC, UoW and
SharedStorage methods in Lua 5.4. JSON, Entity, catalog and atomic account-save
ports are local substitutes. The global storage port compares exact raw bytes,
can reject a CAS, insert a concurrent delivery or lose a successful ACK response.
This is not native DataStorage, engine scheduling, actual reconnect or Maker QA.
"""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class PersonalMailAckRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        for name in ("GeneralMailLogic", "PlayerGeneralMailComponent",
                     "PersonalMailDeliveryLogic", "SharedStorageLogic",
                     "UtcSchedulePolicyLogic"):
            self.h.load_class(name)
        self.lua = self.h.lua
        self.lua.execute("""
            now = 1800000000000
            DateTime.UtcNow.Elapsed = now + _UtcSchedulePolicyLogic.UnixEpochOffsetMs
            enabled, catalogReady = true, true
            _OperationalFlagLogic = { IsFeatureEnabled = function() return enabled end }
            _MailCatalogLogic = { EnsureLoaded = function() return catalogReady end,
                MailTemplates = { TEST = { enabled = true, title = "Original",
                    message = "Original body", sender = "System",
                    attachmentJson = '{"items":{"gold":25}}', retentionDays = 7 } } }
            _SharedStoragePolicyCatalogLogic = {
                EnsureLoaded = function() return true end,
                GetInteger = function() return 30720 end,
                GetString = function() return "" end,
                WaitBeforeCasRetry = function() end
            }
            _PersistenceDomainRegistryLogic.GeneralMailKey = "GeneralMail"
            mail = _PlayerGeneralMailComponent
            personal = _PersonalMailDeliveryLogic
            saveAttempts, casAttempts, notifications = 0, 0, 0
            saveFails, concurrentAppend, loseAckResponse = false, false, false
            coordinator = { WriteInProgress = false, MarkDomainDirty = function() end }
            manager = { LoadComplete = true, LoadSucceeded = true,
                MarkDomainsDirty = function() end }
            bridge = { NotifyGeneralMailChanged = function() notifications = notifications + 1 end }
            owner = { PlayerComponent = { UserId = "recipient" },
                GetComponent = function(self, name)
                    if name == "script.PlayerGeneralMailComponent" then return mail end
                    if name == "script.PlayerDBManagerComponent" then return manager end
                    if name == "script.PlayerSaveCoordinatorComponent" then return coordinator end
                    if name == "script.GameRequestBridgeComponent" then return bridge end
                end }
            mail.Entity = owner
            mail:Hydrate(mail:BuildDefaultPayload())
            persistedMail = mail.PayloadJson
            function manager:SaveDomainsAtomicAndWait(keys, reason)
                saveAttempts = saveAttempts + 1
                assert(#keys == 1 and keys[1] == "GeneralMail")
                assert(reason == "PERSONAL_MAIL_INGEST")
                if saveFails then return false end
                persistedMail = mail.PayloadJson
                return true
            end
            function delivery(id, at)
                return { deliveryId = id, templateId = "TEST", deliverAtUtcMs = at or now }
            end
            function setQueue(rows)
                globalRaw = _HttpService:JSONEncode({ schemaVersion = 2, revision = 1,
                    deliveries = rows, receipts = { schemaVersion = 1 } })
            end
            function globalState() return _HttpService:JSONDecode(globalRaw) end
            function mailCount()
                local count = 0
                for id in pairs(mail:GetData().mails) do
                    if id ~= "schemaVersion" then count = count + 1 end
                end
                return count
            end
            globalStorage = {
                GetAndWait = function() return 0, globalRaw end,
                UpdateAndWait = function(self, key, expected, replacement)
                    casAttempts = casAttempts + 1
                    assert(key == "recipient:recipient")
                    local nextState = _HttpService:JSONDecode(replacement)
                    local durable = _HttpService:JSONDecode(persistedMail)
                    for id in pairs(nextState.receipts) do
                        if id ~= "schemaVersion" then
                            assert(durable.delivered["personal:" .. id] ~= nil,
                                "ACK preceded durable account receipt")
                        end
                    end
                    if concurrentAppend then
                        concurrentAppend = false
                        local other = globalState()
                        table.insert(other.deliveries, delivery("concurrent", now + 50000))
                        other.revision = other.revision + 1
                        globalRaw = _HttpService:JSONEncode(other)
                    end
                    if expected ~= globalRaw then return 2000000, globalRaw end
                    globalRaw = replacement
                    if loseAckResponse then
                        loseAckResponse = false
                        return 1000004, ""
                    end
                    return 0, replacement
                end
            }
            _DataStorageService = { GetGlobalDataStorage = function() return globalStorage end }
            setQueue({ delivery("first") })
            function exhaustAck()
                assert(_SharedStorageLogic:ConfigureFailureInjection("CAS", 3))
                personal:Ingest(owner, "recipient")
                assert(saveAttempts == 1 and mailCount() == 1)
                assert(#globalState().deliveries == 1 and globalState().receipts.first == nil)
            end
        """)

    def test_ack_exhaustion_and_reload_do_not_redeliver(self):
        self.lua.execute("""
            exhaustAck()
            local original = persistedMail
            mail:Hydrate(persistedMail)
            now = now + 1000
            DateTime.UtcNow.Elapsed = now + _UtcSchedulePolicyLogic.UnixEpochOffsetMs
            personal:Ingest(owner, "recipient")
            assert(#globalState().deliveries == 0 and globalState().receipts.first ~= nil)
            assert(saveAttempts == 1 and persistedMail == original and mail.PayloadJson == original)
            assert(mailCount() == 1 and notifications == 1)
        """)

    def test_retired_template_does_not_block_ack_of_saved_mail(self):
        for mode in ("disabled", "removed", "catalog_unavailable"):
            with self.subTest(mode=mode):
                self.setUp()
                self.lua.globals().retirement = mode
                self.lua.execute("""
                    exhaustAck()
                    local original = persistedMail
                    mail:Hydrate(persistedMail)
                    if retirement == "disabled" then _MailCatalogLogic.MailTemplates.TEST.enabled = false
                    elseif retirement == "removed" then _MailCatalogLogic.MailTemplates.TEST = nil
                    else catalogReady = false end
                    personal:Ingest(owner, "recipient")
                    assert(#globalState().deliveries == 0, "durable mail remained queued: " .. retirement)
                    assert(globalState().receipts.first ~= nil)
                    assert(saveAttempts == 1 and mail.PayloadJson == original and persistedMail == original)
                    assert(mailCount() == 1)
                """)

    def test_new_delivery_still_requires_available_enabled_template(self):
        for mode in ("disabled", "removed", "catalog_unavailable"):
            with self.subTest(mode=mode):
                self.setUp()
                self.lua.globals().retirement = mode
                self.lua.execute("""
                    if retirement == "disabled" then _MailCatalogLogic.MailTemplates.TEST.enabled = false
                    elseif retirement == "removed" then _MailCatalogLogic.MailTemplates.TEST = nil
                    else catalogReady = false end
                    personal:Ingest(owner, "recipient")
                    assert(mailCount() == 0 and saveAttempts == 0 and casAttempts == 0)
                    assert(#globalState().deliveries == 1 and globalState().receipts.first == nil)
                """)

    def test_queue_rejects_currently_disabled_template_before_cas(self):
        self.lua.execute("""
            _MailCatalogLogic.MailTemplates.TEST.enabled = false
            _UserService = { GetUserEntityByUserId = function() return nil end }
            local original = globalRaw
            local result = personal:Queue("recipient", "TEST", "disabled-create", now)
            assert(not result.ok and result.code == "PERSONAL_MAIL_INVALID")
            assert(casAttempts == 0 and globalRaw == original)
            assert(#globalState().deliveries == 1 and globalState().deliveries[1].deliveryId == "first")
        """)

    def test_queue_disabled_template_preserves_existing_idempotent_retries(self):
        self.lua.execute("""
            _MailCatalogLogic.MailTemplates.TEST.enabled = false
            local queuedRaw = globalRaw
            local queued = personal:Queue("recipient", "TEST", "first", now)
            assert(queued.ok and queued.code == "ALREADY_QUEUED")
            assert(casAttempts == 0 and globalRaw == queuedRaw)

            globalRaw = _HttpService:JSONEncode({ schemaVersion = 2, revision = 2,
                deliveries = {}, receipts = { schemaVersion = 1, first = now } })
            local deliveredRaw = globalRaw
            local delivered = personal:Queue("recipient", "TEST", "first", now)
            assert(delivered.ok and delivered.code == "ALREADY_DELIVERED")
            assert(casAttempts == 0 and globalRaw == deliveredRaw)
        """)

    def test_failed_local_save_rolls_back_without_ack_and_can_retry(self):
        self.lua.execute("""
            local original, queued = persistedMail, globalRaw
            saveFails = true
            personal:Ingest(owner, "recipient")
            assert(mail.PayloadJson == original and persistedMail == original and globalRaw == queued)
            assert(saveAttempts == 1 and casAttempts == 0)
            saveFails = false
            personal:Ingest(owner, "recipient")
            assert(saveAttempts == 2 and casAttempts == 1 and mailCount() == 1)
            assert(#globalState().deliveries == 0 and globalState().receipts.first ~= nil)
        """)

    def test_concurrent_queue_append_survives_ack_conflict(self):
        self.lua.execute("""
            concurrentAppend = true
            personal:Ingest(owner, "recipient")
            local state = globalState()
            assert(casAttempts == 2 and saveAttempts == 1 and mailCount() == 1)
            assert(#state.deliveries == 1 and state.deliveries[1].deliveryId == "concurrent")
            assert(state.receipts.first ~= nil and state.receipts.concurrent == nil)
        """)

    def test_lost_successful_ack_response_keeps_one_durable_mail(self):
        self.lua.execute("""
            loseAckResponse = true
            personal:Ingest(owner, "recipient")
            mail:Hydrate(persistedMail)
            personal:Ingest(owner, "recipient")
            assert(casAttempts == 1 and saveAttempts == 1 and mailCount() == 1)
            assert(#globalState().deliveries == 0 and globalState().receipts.first ~= nil)
        """)

    def test_full_mailbox_acknowledges_old_receipt_but_retains_new_delivery(self):
        self.lua.execute("""
            exhaustAck()
            local original = persistedMail
            _GeneralMailLogic.MaxMailboxEntries = 1
            setQueue({ delivery("first"), delivery("second") })
            personal:Ingest(owner, "recipient")
            local state = globalState()
            assert(#state.deliveries == 1 and state.deliveries[1].deliveryId == "second")
            assert(state.receipts.first ~= nil and state.receipts.second == nil)
            assert(mailCount() == 1 and saveAttempts == 1 and mail.PayloadJson == original)
        """)

    def test_feature_gate_blocks_even_receipt_only_ack(self):
        self.lua.execute("""
            exhaustAck()
            local queued = globalRaw
            enabled = false
            personal:Ingest(owner, "recipient")
            assert(globalRaw == queued and casAttempts == 0 and saveAttempts == 1)
        """)


if __name__ == "__main__":
    unittest.main(verbosity=2)

