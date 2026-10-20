"""Personal mail must ACK durable deliveries even after their template retires.

Executes authored Ingest/LoadState, DeliverTemplate, mailbox, UTC, UoW and
SharedStorage methods in Lua 5.4. JSON, Entity, catalog and atomic account-save
ports are local substitutes. The global storage port compares exact raw bytes,
can reject a CAS, insert a concurrent delivery or lose a successful ACK response.
Online polling also executes the actual account-operation guard. Coroutine
scheduling, JSON and native storage remain ports, not Maker or reconnect QA.
Frozen operator mail also runs through actual staging, target receipts, UoW,
delivery-status lookup and bulk reconciliation; account-save and audit I/O
are explicit fixtures. Queue ACKs must follow durable mailbox receipts.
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
                     "PersonalMailDeliveryLogic", "PersonalMailQueueStorageLogic", "GlobalMailCampaignLogic", "SharedStorageLogic",
                     "UtcSchedulePolicyLogic", "GameRequestBridgeNotificationLogic", "NotificationBadgeProjectionLogic"):
            self.h.load_class(name)
        self.lua = self.h.lua
        self.lua.execute("""
            now = 1800000000000
            _UtilLogic.ElapsedSeconds = 100
            DateTime.UtcNow.Elapsed = now + _UtcSchedulePolicyLogic.UnixEpochOffsetMs
            function advanceTime(milliseconds)
                now = now + milliseconds
                _UtilLogic.ElapsedSeconds = _UtilLogic.ElapsedSeconds + milliseconds / 1000
                DateTime.UtcNow.Elapsed = now + _UtcSchedulePolicyLogic.UnixEpochOffsetMs
            end
            enabled, catalogReady = true, true
            _OperationalFlagLogic = setmetatable({ IsFeatureEnabled = function() return enabled end }, {__index=_OperationalFlagLogic})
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
            coordinator = { _T={}, WriteInProgress = false, MarkDomainDirty = function() end }
            manager = { _T={}, LoadComplete = true, LoadSucceeded = true,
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
                    local expectedState = _HttpService:JSONDecode(expected)
                    local durable = _HttpService:JSONDecode(persistedMail)
                    for id in pairs(nextState.receipts) do
                        if id ~= "schemaVersion" then
                            local receiptId = frozenDeliveryIds and frozenDeliveryIds[id] and id or "personal:" .. id
                            if expectedState.receipts[id] == nil then
                                assert(durable.delivered[receiptId] ~= nil,
                                    "ACK preceded durable account receipt")
                            else
                                -- Already acknowledged local receipts may be compacted.
                                assert(nextState.receipts[id] == expectedState.receipts[id],
                                    "retained ACK timestamp changed")
                            end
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
            function enableSharedFaultTest()
                -- This fixture explicitly opts into the Maker-only injection flag; other policy stays unchanged.
                Environment.IsMakerPlay=function() return true end
                local originalPolicy=_ResiliencePolicyLogic
                _ResiliencePolicyLogic={IsEnabled=function(_,id)
                    if id=='RESILIENCE_FAULT_INJECTION_ENABLED' then return true end
                    return originalPolicy~=nil and originalPolicy:IsEnabled(id) or false
                end}
            end
            function exhaustAck()
                enableSharedFaultTest()
                assert(_SharedStorageLogic:ConfigureFailureInjection("CAS", 3))
                personal:Ingest(owner, "recipient")
                assert(saveAttempts == 1 and mailCount() == 1)
                assert(#globalState().deliveries == 1 and globalState().receipts.first == nil)
            end
        """)

    def test_native_ack_port_rejects_unpersisted_receipt_and_rewritten_ack(self):
        self.lua.execute("""
            local original = globalRaw
            local forged = globalState()
            forged.receipts.first = now
            local ok, err = pcall(function()
                globalStorage:UpdateAndWait('recipient:recipient', original, _HttpService:JSONEncode(forged))
            end)
            assert(not ok and string.find(err, 'ACK preceded durable account receipt', 1, true))
            assert(globalRaw == original and mailCount() == 0 and saveAttempts == 0)
            forged.receipts.first = now - 1
            globalRaw = _HttpService:JSONEncode(forged)
            local acknowledged = globalRaw
            forged.receipts.first = now
            ok, err = pcall(function()
                globalStorage:UpdateAndWait('recipient:recipient', acknowledged, _HttpService:JSONEncode(forged))
            end)
            assert(not ok and string.find(err, 'retained ACK timestamp changed', 1, true))
            assert(globalRaw == acknowledged and mailCount() == 0 and saveAttempts == 0)
        """)

    def install_frozen_delivery(self):
        """Keep delivery, mailbox, UoW, shared CAS and operator receipt code real.

        Authored frozen payloads enter through the native storage fixture. Only
        the manager's atomic account-save and operator-audit I/O remain ports.
        """
        for name in ("OperatorCompensationMailLogic", "OperatorOperationStorageLogic",
                     "OperatorOperationReceiptLogic", "OperatorAccountFieldCatalogLogic",
                     "OperatorBulkMailLogic"):
            self.h.load_class(name)
        self.h.load_class("MasterDataValueLogic", {"CopyJsonSafe", "CopyValue"})
        self.lua.execute("""
            owner.PlayerComponent.ProfileCode = 'recipient-profile'
            frozenDeliveryIds, frozenPayloads, operatorReceipts, failedFrozenIds = {}, {}, {}, {}
            local queueGet = globalStorage.GetAndWait
            globalStorage.GetAndWait = function(self, key)
                if string.sub(key, 1, 7) == 'opmail:' then return 0, frozenPayloads[key] or '' end
                return queueGet(self, key)
            end
            function frozenDelivery(id, at)
                local operationId = 'operation-' .. id
                frozenDeliveryIds[id] = true
                frozenPayloads['opmail:' .. operationId] = _HttpService:JSONEncode({
                    kind='DE_OPERATOR_MAIL_PAYLOAD', schemaVersion=1, operationId=operationId,
                    targetUserId='recipient', targetProfileCode='recipient-profile', actorProfileCode='operator-profile',
                    title='Frozen reward', message='Fixture', sender='Operator', retentionDays=7,
                    sourceTemplateId='TEST', attachmentJson='{"gold":25}'})
                return {deliveryId=id, operationId=operationId, payloadKind='FROZEN',
                    targetProfileCode='recipient-profile', deliverAtUtcMs=at or now}
            end
            function manager:SaveOperatorReceiptAndWait(keys, reason, receipt)
                saveAttempts = saveAttempts + 1
                assert(#keys == 1 and keys[1] == 'GeneralMail' and reason == 'OPERATOR_MAIL_DELIVER')
                local body = _HttpService:JSONDecode(receipt.raw)
                assert(body.effectKind == 'MAIL_DELIVERED' and body.ownerProfileCode == 'recipient-profile')
                local staged = mail:GetData()
                assert(staged.delivered[body.deliveryId] ~= nil)
                assert(staged.mails[body.mailId].operatorOperationId == body.operationId)
                if saveFails or failedFrozenIds[body.deliveryId] then return false end
                persistedMail = mail.PayloadJson
                operatorReceipts[receipt.key] = receipt.raw
                return true
            end
            _OperatorAccountAuditStorageLogic = {
                EventKey=function(_, id, phase, suffix) return id .. ':' .. phase .. ':' .. suffix end,
                Append=function() return {ok=true, code='OK'} end}
            _OperatorAuthorizationLogic = {HasCapability=function(_, actor, capability)
                return actor == 'operator' and capability == 'GENERAL_MAIL_WRITE' end}
        """)

    def test_frozen_delivery_retains_shared_receipt_and_delivery_status(self):
        self.install_frozen_delivery()
        self.lua.execute("""
            setQueue({frozenDelivery('frozen-first')})
            assert(personal:Ingest(owner, 'recipient').ok)
            assert(mailCount() == 1 and saveAttempts == 1 and casAttempts == 1)
            assert(operatorReceipts['opsreceipt:v1:operation-frozen-first:MAIL_DELIVERED'] ~= nil)
            assert(#globalState().deliveries == 0)
            local described = _OperatorCompensationMailLogic:DescribeDelivery('recipient', 'frozen-first', nil)
            assert(described.ok and described.stage == 'DELIVERED', 'saved frozen delivery was reported missing')
            assert(globalState().receipts['frozen-first'] ~= nil, 'frozen delivery left no shared ACK receipt')
            local before = globalRaw
            local retry = _PersonalMailQueueStorageLogic:QueueFrozen('recipient', 'replacement-operation',
                'frozen-first', 'recipient-profile', now)
            assert(not retry.ok and retry.code == 'DELIVERY_BINDING_UNVERIFIED')
            assert(globalRaw == before and casAttempts == 1, 'completed delivery was queued again')
        """)

    def test_frozen_delivery_reconciles_uncertain_bulk_target_from_shared_receipt(self):
        self.install_frozen_delivery()
        self.lua.execute("""
            setQueue({frozenDelivery('bulk-first')})
            assert(personal:Ingest(owner, 'recipient').ok)
            local loaded = {data={id='bulk-job-fixture', revision=1, status='READY',
                targets={{userId='recipient', deliveryId='bulk-first', status='UNKNOWN'}}}}
            local saves = 0
            _OperatorBulkMailLogic.Save = function(_, current)
                saves = saves + 1
                assert(current == loaded and current.data.status == 'COMPLETE')
                return {ok=true, code='OK'}
            end
            local result = _OperatorBulkMailLogic:Reconcile('operator', loaded, 1)
            assert(result.ok and loaded.data.targets[1].status == 'QUEUED',
                'delivered bulk target lost the evidence required for reconciliation')
            assert(saves == 1 and mailCount() == 1 and saveAttempts == 1)
        """)

    def test_frozen_full_mailbox_acknowledges_saved_mail_but_keeps_new_delivery(self):
        self.install_frozen_delivery()
        self.lua.execute("""
            local first = frozenDelivery('frozen-first')
            local second = frozenDelivery('frozen-second')
            setQueue({first, second})
            assert(personal:DeliverFrozen(owner, first).ok)
            local original = persistedMail
            _GeneralMailLogic:GetOperationsPolicy().MAILBOX_ENTRIES_MAX = 1
            mail:Hydrate(persistedMail)
            assert(personal:Ingest(owner, 'recipient').ok)
            local state = globalState()
            assert(#state.deliveries == 1 and state.deliveries[1].deliveryId == 'frozen-second',
                'full mailbox blocked acknowledgement of an already saved frozen delivery')
            assert(state.receipts['frozen-first'] ~= nil and state.receipts['frozen-second'] == nil)
            assert(mailCount() == 1 and saveAttempts == 1 and persistedMail == original)
        """)

    def test_frozen_delivery_keeps_a_claim_committed_during_its_payload_read(self):
        # 2026-10-10: the mailbox working copy is taken after the yielding payload read, so a claim
        # committed meanwhile is not overwritten (which would reopen that mail for a second payout).
        self.install_frozen_delivery()
        self.lua.execute("""
            local first, second = frozenDelivery('frozen-first'), frozenDelivery('frozen-second')
            assert(personal:DeliverFrozen(owner, first).ok)
            local payloadGet = globalStorage.GetAndWait
            globalStorage.GetAndWait = function(self, key)
                if key == 'opmail:operation-frozen-second' then
                    local data = _HttpService:JSONDecode(mail.PayloadJson)
                    data.mails['mail:frozen-first'].claimed, data.mails['mail:frozen-first'].read = true, true
                    data.claimed['mail:frozen-first'] = now
                    mail:Hydrate(_HttpService:JSONEncode(data))
                end
                return payloadGet(self, key)
            end
            assert(personal:DeliverFrozen(owner, second).ok)
            local saved = _HttpService:JSONDecode(persistedMail)
            assert(saved.mails['mail:frozen-second'] ~= nil)
            assert(saved.mails['mail:frozen-first'].claimed == true and saved.claimed['mail:frozen-first'] == now,
                'the delivery overwrote a claim committed during its payload read')
        """)

    def test_frozen_mixed_batch_acknowledges_only_durable_due_deliveries(self):
        self.install_frozen_delivery()
        self.lua.execute("""
            setQueue({frozenDelivery('frozen-good'), frozenDelivery('frozen-failed'),
                delivery('template-good'), frozenDelivery('frozen-future', now + 10000)})
            failedFrozenIds['frozen-failed'] = true
            assert(personal:Ingest(owner, 'recipient').ok)
            local state = globalState()
            assert(mailCount() == 2 and saveAttempts == 3 and casAttempts == 1)
            assert(state.receipts['frozen-good'] ~= nil and state.receipts['template-good'] ~= nil)
            assert(state.receipts['frozen-failed'] == nil and state.receipts['frozen-future'] == nil)
            assert(#state.deliveries == 2 and state.deliveries[1].deliveryId == 'frozen-failed'
                and state.deliveries[2].deliveryId == 'frozen-future')
            assert(operatorReceipts['opsreceipt:v1:operation-frozen-good:MAIL_DELIVERED'] ~= nil)
            assert(operatorReceipts['opsreceipt:v1:operation-frozen-failed:MAIL_DELIVERED'] == nil)
        """)

    def test_frozen_failed_account_save_keeps_queue_and_retries_once(self):
        self.install_frozen_delivery()
        self.lua.execute("""
            setQueue({frozenDelivery('frozen-first')})
            local original, queued = persistedMail, globalRaw
            saveFails = true
            personal:Ingest(owner, 'recipient')
            assert(saveAttempts == 1 and casAttempts == 0 and mailCount() == 0)
            assert(mail.PayloadJson == original and persistedMail == original and globalRaw == queued)
            assert(next(operatorReceipts) == nil)
            saveFails = false
            assert(personal:Ingest(owner, 'recipient').ok)
            assert(saveAttempts == 2 and mailCount() == 1 and casAttempts == 1)
            assert(globalState().receipts['frozen-first'] ~= nil and #globalState().deliveries == 0)
        """)

    def test_frozen_ack_exhaustion_and_full_mailbox_reload_never_redeliver(self):
        self.install_frozen_delivery()
        self.lua.execute("""
            setQueue({frozenDelivery('frozen-first'), frozenDelivery('frozen-second')})
            _GeneralMailLogic:GetOperationsPolicy().MAILBOX_ENTRIES_MAX = 1
            enableSharedFaultTest()
            assert(_SharedStorageLogic:ConfigureFailureInjection('CAS', 3))
            local first = personal:Ingest(owner, 'recipient')
            assert(first.ok and first.code == 'DELIVERY_ACK_DEFERRED')
            assert(mailCount() == 1 and saveAttempts == 1 and #globalState().deliveries == 2)
            assert(globalState().receipts['frozen-first'] == nil)
            local original = persistedMail
            mail:Hydrate(persistedMail)
            assert(personal:Ingest(owner, 'recipient').ok)
            local state = globalState()
            assert(#state.deliveries == 1 and state.deliveries[1].deliveryId == 'frozen-second')
            assert(state.receipts['frozen-first'] ~= nil and state.receipts['frozen-second'] == nil)
            assert(mailCount() == 1 and saveAttempts == 1 and persistedMail == original and mail.PayloadJson == original)
        """)

    def test_frozen_ack_conflict_and_lost_response_preserve_one_delivery(self):
        for mode in ('concurrent_append', 'lost_ack_response'):
            with self.subTest(mode=mode):
                self.setUp()
                self.install_frozen_delivery()
                self.lua.globals().ackMode = mode
                self.lua.execute("""
                    setQueue({frozenDelivery('frozen-first')})
                    concurrentAppend = ackMode == 'concurrent_append'
                    loseAckResponse = ackMode == 'lost_ack_response'
                    assert(personal:Ingest(owner, 'recipient').ok)
                    local original = persistedMail
                    mail:Hydrate(persistedMail)
                    assert(personal:Ingest(owner, 'recipient').ok)
                    local state = globalState()
                    assert(state.receipts['frozen-first'] ~= nil)
                    if ackMode == 'concurrent_append' then
                        assert(#state.deliveries == 1 and state.deliveries[1].deliveryId == 'concurrent')
                        assert(state.receipts.concurrent == nil and casAttempts == 3)
                    else assert(#state.deliveries == 0 and casAttempts == 2) end
                    -- Reopen compacts only the acknowledged local receipt, not its mail.
                    local before = _HttpService:JSONDecode(original)
                    local after = _HttpService:JSONDecode(persistedMail)
                    assert(after.delivered['frozen-first'] == nil)
                    if ackMode == 'concurrent_append' then
                        assert(before.delivered['frozen-first'] ~= nil)
                    else
                        -- Lost ACK readback already compacted during the first Ingest retry.
                        assert(before.delivered['frozen-first'] == nil)
                    end
                    before.delivered['frozen-first'] = nil
                    local function sameValue(a, b)
                        if type(a) ~= type(b) then return false end
                        if type(a) ~= 'table' then return a == b end
                        for key, value in pairs(a) do if not sameValue(value, b[key]) then return false end end
                        for key in pairs(b) do if a[key] == nil then return false end end
                        return true
                    end
                    assert(sameValue(before, after), 'compaction changed more than the acknowledged receipt')
                    assert(mailCount() == 1 and saveAttempts == 2 and mail.PayloadJson == persistedMail)
                """)

    def test_frozen_committed_receipt_survives_following_uow_refusal(self):
        self.install_frozen_delivery()
        self.lua.execute("""
            setQueue({frozenDelivery('frozen-first'), delivery('template-pending')})
            local saveFrozen = manager.SaveOperatorReceiptAndWait
            manager.SaveOperatorReceiptAndWait = function(self, keys, reason, receipt)
                local saved = saveFrozen(self, keys, reason, receipt)
                if saved then manager.LoadSucceeded = false end
                return saved
            end
            local result = personal:Ingest(owner, 'recipient')
            assert(not result.ok and result.code == 'PERSISTENCE_NOT_READY')
            local state = globalState()
            assert(mailCount() == 1 and saveAttempts == 1 and casAttempts == 1)
            assert(state.receipts['frozen-first'] ~= nil and state.receipts['template-pending'] == nil)
            assert(#state.deliveries == 1 and state.deliveries[1].deliveryId == 'template-pending')
        """)

    def test_frozen_mail_survives_later_template_rollback_and_ack_retry(self):
        self.install_frozen_delivery()
        self.lua.execute("""
            setQueue({frozenDelivery('frozen-first'), delivery('template-pending')})
            local saveTemplate = manager.SaveDomainsAtomicAndWait
            manager.SaveDomainsAtomicAndWait = function()
                saveAttempts = saveAttempts + 1
                return false
            end
            local queued = globalRaw
            local failed = personal:Ingest(owner, 'recipient')
            assert(not failed.ok and failed.code == 'SAVE_FAILED')
            assert(mailCount() == 1 and saveAttempts == 2 and casAttempts == 0 and globalRaw == queued)
            assert(mail.PayloadJson == persistedMail and mail:GetData().delivered['frozen-first'] ~= nil)
            assert(mail:GetData().delivered['personal:template-pending'] == nil)
            manager.SaveDomainsAtomicAndWait = saveTemplate
            assert(personal:Ingest(owner, 'recipient').ok)
            local state = globalState()
            assert(mailCount() == 2 and saveAttempts == 3 and casAttempts == 1)
            assert(#state.deliveries == 0 and state.receipts['frozen-first'] ~= nil
                and state.receipts['template-pending'] ~= nil)
        """)

    def test_ack_exhaustion_and_reload_do_not_redeliver(self):
        self.lua.execute("""
            exhaustAck()
            local original = persistedMail
            mail:Hydrate(persistedMail)
            advanceTime(1000)
            personal:Ingest(owner, "recipient")
            assert(#globalState().deliveries == 0 and globalState().receipts.first ~= nil)
            assert(saveAttempts == 1 and persistedMail == original and mail.PayloadJson == original)
            -- Delivery is durable without a push: the mailbox reads on reopen.
            -- The former GENERAL_MAIL handler only logged DEFERRED_UNTIL_REOPEN.
            assert(mailCount() == 1 and notifications == 0)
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
            local compacted = persistedMail
            assert(_HttpService:JSONDecode(compacted).delivered['personal:first'] == nil)
            mail:Hydrate(persistedMail)
            personal:Ingest(owner, "recipient")
            assert(casAttempts == 2 and saveAttempts == 2 and mailCount() == 1)
            assert(persistedMail == compacted and mail.PayloadJson == compacted)
            assert(#globalState().deliveries == 0 and globalState().receipts.first ~= nil)
        """)

    def test_full_mailbox_acknowledges_old_receipt_but_retains_new_delivery(self):
        self.lua.execute("""
            exhaustAck()
            local original = persistedMail
            _GeneralMailLogic:GetOperationsPolicy().MAILBOX_ENTRIES_MAX = 1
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

    def install_online_driver(self):
        self.h.load_class("PlayerSaveCoordinatorComponent", {"RunAccountOperation"})
        self.lua.execute("""
            coordinator = _PlayerSaveCoordinatorComponent
            coordinator.Entity = owner
            -- Dirty bookkeeping remains the original fixture port; operation ownership is real.
            coordinator.MarkDomainDirty = function() end
            manager.RequestReady = true
            manager.BlockUnsafeSaves = function(self, reason)
                self.RequestReady = false; self.blocked = reason
            end
            _UserService = { UserEntities = { Values = { owner } },
                GetUserEntityByUserId = function(_, id) return id == 'recipient' and owner or nil end }
            getAttempts = 0
            globalStorage.GetAndWait = function()
                getAttempts = getAttempts + 1
                return 0, globalRaw
            end
        """)

    def test_online_poll_skips_unready_closing_and_busy_accounts_before_read(self):
        self.install_online_driver()
        self.lua.execute("""
            manager.RequestReady = false
            personal:OnUpdate(5)
            manager.RequestReady = true; coordinator.Closing = true
            personal:OnUpdate(5)
            coordinator.Closing = false; coordinator.WriteInProgress = true
            personal:OnUpdate(5)
            coordinator.WriteInProgress = false; coordinator.OperationInProgress = true
            personal:OnUpdate(5)
            assert(getAttempts == 0 and saveAttempts == 0 and casAttempts == 0)
            coordinator.OperationInProgress = false
            personal:OnUpdate(5)
            assert(getAttempts == 1 and saveAttempts == 1 and casAttempts == 1)
            assert(mailCount() == 1 and not coordinator.OperationInProgress)
        """)

    def test_online_ingest_holds_account_ownership_across_yielding_read(self):
        self.install_online_driver()
        self.lua.execute("""
            globalStorage.GetAndWait = function()
                getAttempts = getAttempts + 1
                coroutine.yield('NATIVE_READ_PENDING')
                return 0, globalRaw
            end
            local task = coroutine.create(function() personal:TryIngestOnline(owner, 'recipient') end)
            local ok, state = coroutine.resume(task)
            assert(ok and state == 'NATIVE_READ_PENDING' and coordinator.OperationInProgress)
            personal:TryIngestOnline(owner, 'recipient')
            local competing = coordinator:RunAccountOperation('CLAIM', false, function()
                error('claim interleaved with delivery')
            end)
            assert(not competing.ok and competing.code == 'ACCOUNT_BUSY')
            assert(getAttempts == 1 and saveAttempts == 0)
            assert(coroutine.resume(task))
            assert(coroutine.status(task) == 'dead' and not coordinator.OperationInProgress)
            assert(getAttempts == 1 and saveAttempts == 1 and casAttempts == 1 and mailCount() == 1)
        """)

    def test_login_hook_keeps_its_pre_request_ready_delivery_boundary(self):
        self.install_online_driver()
        self.lua.execute("""
            manager.RequestReady = false
            personal:OnAccountLogin(owner)
            assert(getAttempts == 1 and saveAttempts == 1 and casAttempts == 1)
            assert(mailCount() == 1 and not manager.RequestReady)
        """)

    def test_queue_success_defers_only_ingestion_while_recipient_is_busy(self):
        self.install_online_driver()
        self.lua.execute("""
            setQueue({})
            coordinator.OperationInProgress = true
            local result = personal:Queue('recipient', 'TEST', 'queued-new', now)
            assert(result.ok and #globalState().deliveries == 1)
            assert(getAttempts == 1 and casAttempts == 1 and saveAttempts == 0)
            coordinator.OperationInProgress = false
            personal:OnUpdate(5)
            assert(getAttempts == 2 and casAttempts == 2 and saveAttempts == 1)
            assert(mailCount() == 1 and #globalState().deliveries == 0)
        """)

    def test_online_driver_rejects_wrong_recipient_and_guards_exceptions(self):
        self.install_online_driver()
        self.lua.execute("""
            personal:TryIngestOnline(owner, 'other-recipient')
            assert(getAttempts == 0)
            globalStorage.GetAndWait = function() error('native transport exception') end
            personal:TryIngestOnline(owner, 'recipient')
            assert(manager.blocked == 'ACCOUNT_OPERATION_EXCEPTION')
            assert(not coordinator.OperationInProgress and saveAttempts == 0 and casAttempts == 0)
        """)

    def test_idle_poll_reconciles_twice_per_minute_without_user_writes(self):
        self.install_online_driver()
        self.lua.execute("""
            setQueue({})
            personal:TryIngestOnline(owner, 'recipient')
            for tick = 1, 12 do
                advanceTime(5000)
                personal:OnUpdate(5)
            end
            -- Initial read + two reconciliation reads, formerly initial + twelve polls.
            assert(getAttempts == 3 and saveAttempts == 0 and casAttempts == 0)
        """)

    def test_known_future_delivery_uses_original_due_poll_not_idle_interval(self):
        self.install_online_driver()
        self.lua.execute("""
            setQueue({ delivery('scheduled', now + 10000) })
            personal:TryIngestOnline(owner, 'recipient')
            advanceTime(5000)
            personal:OnUpdate(5)
            assert(getAttempts == 1 and mailCount() == 0)
            advanceTime(5000)
            personal:OnUpdate(5)
            assert(getAttempts == 2 and mailCount() == 1 and saveAttempts == 1)
        """)

    def test_peer_hint_is_coalesced_and_cannot_grant_or_force_unbounded_reads(self):
        self.install_online_driver()
        self.lua.execute("""
            setQueue({})
            personal:TryIngestOnline(owner, 'recipient')
            for i = 1, 40 do personal:HandleDeliveryHint('recipient', 1000 + i, false) end
            assert(getAttempts == 1 and mailCount() == 0)
            advanceTime(5000)
            personal:OnUpdate(5)
            assert(getAttempts == 2 and mailCount() == 0 and saveAttempts == 0)
            advanceTime(5000)
            personal:OnUpdate(5)
            assert(getAttempts == 2, 'a forged high revision poisoned the idle schedule')
        """)

    def test_hint_during_read_is_not_lost_and_duplicate_verified_revision_is_free(self):
        self.install_online_driver()
        self.lua.execute("""
            setQueue({})
            local captured = globalRaw
            globalStorage.GetAndWait = function()
                getAttempts = getAttempts + 1
                if getAttempts == 1 then coroutine.yield('READING'); return 0, captured end
                return 0, globalRaw
            end
            local task = coroutine.create(function() personal:TryIngestOnline(owner, 'recipient') end)
            assert(coroutine.resume(task))
            globalRaw = _HttpService:JSONEncode({ schemaVersion = 2, revision = 2,
                deliveries = { delivery('after-read') }, receipts = { schemaVersion = 1 } })
            personal:HandleDeliveryHint('recipient', 2, false)
            assert(coroutine.resume(task))
            assert(mailCount() == 0 and getAttempts == 1)
            advanceTime(5000)
            personal:OnUpdate(5)
            assert(mailCount() == 1 and getAttempts == 2)
            personal:HandleDeliveryHint('recipient', 2, false)
            assert(getAttempts == 2 and saveAttempts == 1)
        """)

    def test_local_committed_queue_keeps_immediate_delivery_after_recent_empty_read(self):
        self.install_online_driver()
        self.lua.execute("""
            setQueue({})
            personal:TryIngestOnline(owner, 'recipient')
            local result = personal:Queue('recipient', 'TEST', 'immediate', now)
            assert(result.ok and mailCount() == 1 and getAttempts == 3)
            assert(saveAttempts == 1 and #globalState().deliveries == 0)
        """)

    def test_explicit_mailbox_read_recovers_lost_hint_without_refresh_spam(self):
        self.install_online_driver()
        self.lua.execute("""
            setQueue({})
            personal:TryIngestOnline(owner, 'recipient')
            advanceTime(5000)
            setQueue({ delivery('lost-hint') })
            coordinator.OperationInProgress = true
            personal:RefreshForMailbox(owner, 'recipient')
            for i = 1, 20 do personal:RefreshForMailbox(owner, 'recipient') end
            coordinator.OperationInProgress = false
            assert(getAttempts == 2 and mailCount() == 1 and saveAttempts == 1)
        """)

    def test_failed_refresh_does_not_cache_an_empty_mailbox(self):
        self.install_online_driver()
        self.lua.execute("""
            local originalGet = globalStorage.GetAndWait
            globalStorage.GetAndWait = function() getAttempts = getAttempts + 1; return 1000005, '' end
            personal:TryIngestOnline(owner, 'recipient')
            assert(getAttempts == 1 and mailCount() == 0 and mail._T.deliveryRevision == nil)
            globalStorage.GetAndWait = originalGet
            advanceTime(5000)
            personal:OnUpdate(5)
            assert(getAttempts == 2 and mailCount() == 1)
        """)

    def test_delivery_hint_failure_does_not_undo_committed_queue(self):
        self.install_online_driver()
        self.lua.execute("""
            _UserService.GetUserEntityByUserId = function() return nil end
            Environment.IsPublishedPlay = function() return true end
            LiveOpsRevisionChangedEvent = function() return {} end
            _WorldInstanceService = { RequestSendEventToAllWorldInstancesAsync = function(_, event)
                assert(event.PolicyKey == 'GENERAL_MAIL_DELIVERY_STORAGE_NAME' and event.TargetUserId == 'recipient')
                assert(globalState().revision == event.Revision and #globalState().deliveries == 2)
                error('notification unavailable')
            end }
            local result = personal:Queue('recipient', 'TEST', 'committed', now)
            assert(result.ok and #globalState().deliveries == 2 and saveAttempts == 0)
        """)

    def test_mailbox_dispatch_never_reopens_a_gate_closed_by_delivery_save(self):
        self.install_online_driver()
        self.h.load_class("OperationalFlagBridgeValidatorLogic")
        self.h.load_class("GameRequestBridgeGeneralMailLogic")
        self.lua.execute("""
            _GameRequestBridgeSupportLogic.DispatchRead = function(_, bridge, kind, userId, requestId, invoke)
                mailboxResponse = invoke()
            end
            bridge.Entity = owner
            coordinator.OperationInProgress = true
            manager.SaveDomainsAtomicAndWait = function(self) self.RequestReady = false; return false end
            _GameRequestBridgeGeneralMailLogic:GetGeneralMail(bridge, 'recipient', 'request')
            assert(not mailboxResponse.ok and mailboxResponse.code == 'PROFILE_NOT_LOADED')
            assert(mailboxResponse.payloadJson == '' and mailCount() == 0)
        """)

    def install_mailbox_dispatch(self):
        self.install_online_driver()
        self.h.load_class("OperationalFlagBridgeValidatorLogic")
        self.h.load_class("GameRequestBridgeGeneralMailLogic")
        self.lua.execute("""
            _GameRequestBridgeSupportLogic.DispatchRead = function(_, bridge, kind, userId, requestId, invoke)
                mailboxResponse = invoke()
            end
            -- Authenticated dispatch and display DTO are ports; ingestion and durable receipts are real.
            _GeneralMailLogic.BuildSnapshot = function() return { { mailId = 'display-only' } } end
            bridge.Entity = owner
            function requestMailbox()
                coordinator.OperationInProgress = true
                _GameRequestBridgeGeneralMailLogic:GetGeneralMail(bridge, 'recipient', 'request')
                coordinator.OperationInProgress = false
            end
        """)

    def test_explicit_read_failure_and_cooldown_remain_errors_until_fresh_recovery(self):
        self.install_mailbox_dispatch()
        self.lua.execute("""
            setQueue({})
            personal:TryIngestOnline(owner, 'recipient')
            local nativeGet = globalStorage.GetAndWait
            advanceTime(5000)
            setQueue({ delivery('after-empty-read') })
            globalStorage.GetAndWait = function() getAttempts = getAttempts + 1; return 1000005, '' end
            requestMailbox()
            assert(not mailboxResponse.ok and mailboxResponse.code == 'STORAGE_READ_FAILED')
            assert(mailboxResponse.payloadJson == '' and manager.RequestReady and mailCount() == 0)
            for i = 1, 20 do
                requestMailbox()
                assert(not mailboxResponse.ok and mailboxResponse.code == 'STORAGE_READ_FAILED')
            end
            assert(getAttempts == 2 and saveAttempts == 0)
            globalStorage.GetAndWait = nativeGet
            advanceTime(5000)
            personal:OnUpdate(5)
            assert(getAttempts == 3 and mailCount() == 1 and saveAttempts == 1)
            requestMailbox()
            assert(mailboxResponse.ok and mailboxResponse.code == 'OK' and getAttempts == 3)
        """)

    def test_stale_delivery_fallback_is_not_fresh_success_or_authority_to_deliver(self):
        self.install_mailbox_dispatch()
        self.lua.execute("""
            local name = _SharedStorageLogic:ResolveStorageName(personal.StorageName)
            _SharedStorageLogic.LastKnownGood[_SharedStorageLogic:CacheKey(name,'recipient:recipient')] = globalRaw
            globalStorage.GetAndWait = function() getAttempts = getAttempts + 1; return 1000004, '' end
            requestMailbox()
            assert(not mailboxResponse.ok and mailboxResponse.code == 'PERSONAL_MAIL_STATE_STALE')
            assert(mailboxResponse.payloadJson == '' and manager.RequestReady)
            assert(getAttempts == 3 and saveAttempts == 0 and casAttempts == 0 and mailCount() == 0)
            requestMailbox()
            assert(not mailboxResponse.ok and getAttempts == 3)
            assert(mail._T.deliveryRevision == nil)
        """)

    def test_queue_ack_failure_after_durable_mail_does_not_hide_successful_delivery(self):
        self.install_mailbox_dispatch()
        self.lua.execute("""
            globalStorage.UpdateAndWait = function()
                casAttempts = casAttempts + 1
                return 1000005, ''
            end
            requestMailbox()
            assert(mailboxResponse.ok and mailboxResponse.code == 'OK' and manager.RequestReady)
            assert(getAttempts == 1 and saveAttempts == 1 and casAttempts == 1)
            assert(mailCount() == 1 and #globalState().deliveries == 1)
            local durable = persistedMail
            requestMailbox()
            assert(mailboxResponse.ok and getAttempts == 1 and mailCount() == 1 and persistedMail == durable)
        """)

    def test_clock_utc_rollback_preserves_mailbox_cooldown_and_recovery(self):
        self.install_mailbox_dispatch()
        self.lua.execute("""
            setQueue({})
            personal:TryIngestOnline(owner, 'recipient')
            now = now - 3600000
            DateTime.UtcNow.Elapsed = now + _UtcSchedulePolicyLogic.UnixEpochOffsetMs
            setQueue({ delivery('clock-backward') })
            advanceTime(4000)
            requestMailbox()
            assert(getAttempts == 1 and mailCount() == 0, 'elapsed cooldown was bypassed')
            advanceTime(1000)
            requestMailbox()
            assert(getAttempts == 2 and mailCount() == 1, 'UTC rollback blocked an elapsed-time refresh')
            local stored = mail:GetData().mails['mail:personal:clock-backward']
            assert(stored.createdAtUtcMs == now and stored.expiresAtUtcMs == now + 7 * 86400000)
            local durable = persistedMail
            for i = 1, 20 do requestMailbox() end
            assert(getAttempts == 2 and saveAttempts == 1 and casAttempts == 1 and persistedMail == durable)
        """)

    def test_clock_utc_rollback_preserves_idle_lost_hint_reconciliation(self):
        self.install_online_driver()
        self.lua.execute("""
            setQueue({})
            personal:TryIngestOnline(owner, 'recipient')
            now = now - 3600000
            DateTime.UtcNow.Elapsed = now + _UtcSchedulePolicyLogic.UnixEpochOffsetMs
            setQueue({ delivery('missed-during-clock-change') })
            for tick = 1, 5 do advanceTime(5000); personal:OnUpdate(5) end
            assert(getAttempts == 1 and mailCount() == 0)
            advanceTime(5000); personal:OnUpdate(5)
            assert(getAttempts == 2 and mailCount() == 1, 'UTC rollback stalled idle reconciliation')
            assert(saveAttempts == 1 and casAttempts == 1 and #globalState().deliveries == 0)
        """)

    def test_clock_utc_forward_jumps_cannot_amplify_explicit_reads(self):
        self.install_mailbox_dispatch()
        self.lua.execute("""
            setQueue({})
            personal:TryIngestOnline(owner, 'recipient')
            for i = 1, 20 do
                now = now + 3600000
                DateTime.UtcNow.Elapsed = now + _UtcSchedulePolicyLogic.UnixEpochOffsetMs
                requestMailbox()
            end
            assert(getAttempts == 1, 'UTC jumps bypassed the elapsed read ceiling')
            advanceTime(5000)
            requestMailbox()
            assert(getAttempts == 2 and saveAttempts == 0 and casAttempts == 0 and mailCount() == 0)
        """)

    def test_clock_frozen_utc_does_not_stall_exhaustion_recovery(self):
        self.install_mailbox_dispatch()
        self.lua.execute("""
            local nativeGet = globalStorage.GetAndWait
            globalStorage.GetAndWait = function() getAttempts = getAttempts + 1; return 1000005, '' end
            requestMailbox()
            assert(not mailboxResponse.ok and mailboxResponse.code == 'STORAGE_READ_FAILED')
            for i = 1, 20 do requestMailbox() end
            assert(getAttempts == 1 and not mailboxResponse.ok)
            globalStorage.GetAndWait = nativeGet
            _UtilLogic.ElapsedSeconds = _UtilLogic.ElapsedSeconds + 5
            personal:OnUpdate(5)
            assert(getAttempts == 2 and mailCount() == 1, 'frozen UTC suppressed a bounded retry')
            requestMailbox()
            assert(mailboxResponse.ok and getAttempts == 2 and saveAttempts == 1 and casAttempts == 1)
        """)

    def test_clock_known_due_delivery_remains_utc_authoritative_after_forward_jump(self):
        self.install_online_driver()
        self.lua.execute("""
            local due = now + 600000
            setQueue({ delivery('utc-scheduled', due) })
            personal:TryIngestOnline(owner, 'recipient')
            assert(getAttempts == 1 and mailCount() == 0)
            now = due
            DateTime.UtcNow.Elapsed = now + _UtcSchedulePolicyLogic.UnixEpochOffsetMs
            _UtilLogic.ElapsedSeconds = _UtilLogic.ElapsedSeconds + 5
            personal:OnUpdate(5)
            assert(getAttempts == 2 and mailCount() == 1, 'due UTC delivery waited for the idle interval')
            assert(mail:GetData().mails['mail:personal:utc-scheduled'].createdAtUtcMs == due)
            assert(saveAttempts == 1 and casAttempts == 1)
        """)

    def test_clock_reconciliation_cannot_deliver_early_after_utc_rollback(self):
        self.install_online_driver()
        self.lua.execute("""
            local due = now + 10000
            setQueue({ delivery('future-after-rollback', due) })
            personal:TryIngestOnline(owner, 'recipient')
            now = now - 3600000
            DateTime.UtcNow.Elapsed = now + _UtcSchedulePolicyLogic.UnixEpochOffsetMs
            for tick = 1, 6 do advanceTime(5000); personal:OnUpdate(5) end
            assert(getAttempts == 2, 'UTC rollback stalled known-queue reconciliation')
            assert(mailCount() == 0 and saveAttempts == 0 and casAttempts == 0)
            assert(globalState().deliveries[1].deliverAtUtcMs == due)
            now = due
            DateTime.UtcNow.Elapsed = now + _UtcSchedulePolicyLogic.UnixEpochOffsetMs
            _UtilLogic.ElapsedSeconds = _UtilLogic.ElapsedSeconds + 5
            personal:OnUpdate(5)
            assert(getAttempts == 3 and mailCount() == 1 and saveAttempts == 1 and casAttempts == 1)
        """)


if __name__ == "__main__":
    unittest.main(verbosity=2)

