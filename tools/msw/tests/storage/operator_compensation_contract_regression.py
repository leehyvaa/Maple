"""Frozen operator compensation keeps one confirmed reward per recipient delivery.

Executes authored command, payload, queue, and mailbox staging methods.
Native storage, authorization, and audit ports are in-memory. The gold JSON
values are synthetic fixtures, not authored balance rewards.
"""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class OperatorCompensationContractRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        for name in ("OperatorCompensationMailLogic", "PersonalMailQueueStorageLogic",
                     "OperatorOperationStorageLogic", "OperatorOperationReceiptLogic",
                     "OperatorAccountFieldCatalogLogic", "GeneralMailLogic", "PersonalMailDeliveryLogic"):
            self.h.load_class(name)
        self.h.load_class("MasterDataValueLogic", {"CopyJsonSafe", "CopyValue"})
        source = (ROOT / "RootDesk/MyDesk/Operator/Application/OperatorCompensationMailLogic.mlua").read_text(encoding="utf-8")
        self.assertNotIn("OPERATOR_SELF_COMPENSATION_ENABLED", source)
        self.lua = self.h.lua
        self.lua.execute(r"""
            _PersistenceDomainRegistryLogic = { GeneralMailKey = "GeneralMail",
                GetDescriptor = function() return { warnBytes = 48000 } end }
            memory, audits, logs, flagReads = {}, {}, {}, {}
            nativeWrites, casWrites, sequence = 0, 0, 0
            hideQueueReads, dropQueueAck = 0, false
            flags = {OPERATOR_COMPENSATION_MAIL_ENABLED=true, GENERAL_MAIL_ENABLED=true}
            compensation = _OperatorCompensationMailLogic
			_PersonalMailDeliveryLogic.NotifyDeliveryRevision=function()end
            queue = _PersonalMailQueueStorageLogic
            operations = _OperatorOperationStorageLogic
            _OperationalFlagLogic = {IsFeatureEnabled=function(_, flag)
                table.insert(flagReads, flag)
                return flags[flag] == true
            end}
            _OperatorAuthorizationLogic = {HasCapability=function(_, id, cap)
                return (id == "operator-user" or id == "other-operator") and cap == "GENERAL_MAIL_WRITE"
            end}
            _OperatorAccountAuditStorageLogic = {
                ResolveActor=function(_, id)
                    if id == "operator-user" then return {ok=true, profileCode="operator-profile", userId=id} end
                    if id == "other-operator" then return {ok=true, profileCode="other-profile", userId=id} end
                    return {ok=false, code="OPERATOR_FORBIDDEN"}
                end,
                EventKey=function(_, id, phase, suffix) return id .. ":" .. phase .. ":" .. suffix end,
                Append=function(_, profile, key, record)
                    table.insert(audits, _MasterDataValueLogic:CopyValue(record))
                    return {ok=true, code="OK"}
                end}
            _OperatorActorIdentitySupportLogic.ResolveActor = _OperatorAccountAuditStorageLogic.ResolveActor
            _UtcSchedulePolicyLogic = {NowUtcMs=function() return 1000000 end}
            _UtilLogic = {NewGuid=function() sequence = sequence + 1; return "review-operation-" .. tostring(sequence) end}
            users = {
                ["operator-user"]={PlayerComponent={UserId="operator-user", ProfileCode="operator-profile"}},
                ["recipient-user"]={PlayerComponent={UserId="recipient-user", ProfileCode="recipient-profile"}},
                ["other-operator"]={PlayerComponent={UserId="other-operator", ProfileCode="other-profile"}}}
            _UserService = {GetUserEntityByUserId=function(_, id) return users[id] end}
            _MailCatalogLogic = {EnsureLoaded=function() return true end, MailTemplates={
                FIXTURE_A={enabled=true, title="fixture A", message="test", sender="test", retentionDays=7, attachmentJson='{"gold":10}'},
                FIXTURE_B={enabled=true, title="fixture B", message="test", sender="test", retentionDays=7, attachmentJson='{"gold":20}'}}}
            _SharedStoragePolicyCatalogLogic = {WaitBeforeCasRetry=function() end}
            DataStorageKeyInfo = function(key, version, tag) return {Key=key, Tag=tag} end
            function log(message) table.insert(logs, tostring(message)) end
            _SharedStorageLogic = {
                Get=function(_, name, key)
                    if hideQueueReads > 0 and name == "DE_GENERAL_MAIL_DELIVERY_V1" then
                        hideQueueReads = hideQueueReads - 1
                        return {ok=true, code="OK", stale=false, value=""}
                    end
                    return {ok=true, code="OK", stale=false, value=memory[name .. "/" .. key] or ""}
                end,
                InitializeMailDocument=function(_, name, key, value)
                    local storageKey = name .. "/" .. key
                    if (memory[storageKey] or "") ~= "" then
                        return {ok=false, code="MAIL_INITIALIZATION_PENDING", retryable=false}
                    end
                    memory[storageKey] = value
                    casWrites = casWrites + 1
                    if dropQueueAck and name == "DE_GENERAL_MAIL_DELIVERY_V1" then
                        dropQueueAck = false
                        return {ok=false, conflict=true, retryable=true}
                    end
                    return {ok=true, code="OK"}
                end,
                CompareAndSwap=function(_, name, key, old, new)
                    local storageKey = name .. "/" .. key
                    if (memory[storageKey] or "") ~= old then return {ok=false, conflict=true, retryable=true} end
                    memory[storageKey] = new
                    casWrites = casWrites + 1
                    if dropQueueAck and name == "DE_GENERAL_MAIL_DELIVERY_V1" then
                        dropQueueAck = false
                        return {ok=false, conflict=true, retryable=true}
                    end
                    return {ok=true, code="OK"}
                end}
            _DataStorageService = {GetGlobalDataStorage=function(_, name)
                return {SetByInfoAndWait=function(_, key, raw)
                    memory[name .. "/" .. key.Key] = raw
                    nativeWrites = nativeWrites + 1
                    return 0
                end}
            end}
            function resetPorts()
                memory, audits, logs, flagReads = {}, {}, {}, {}
                nativeWrites, casWrites, sequence = 0, 0, 0
                hideQueueReads, dropQueueAck = 0, false
                flags.OPERATOR_COMPENSATION_MAIL_ENABLED = true
                flags.GENERAL_MAIL_ENABLED = true
            end
            function confirmed(operationId)
                local count = 0
                for _, record in ipairs(audits) do
                    if record.effectState == "QUEUE_CONFIRMED" and (operationId == nil or record.operationId == operationId) then
                        count = count + 1
                    end
                end
                return count
            end
            function queueState(userId)
                return queue:LoadState(userId)
            end
            function seedQueue(userId, state)
                memory["DE_GENERAL_MAIL_DELIVERY_V1/recipient:" .. userId] = _HttpService:JSONEncode(state)
            end
            function seedPayload(operationId, payload)
                memory["DE_OPERATOR_OPERATIONS_V1/" .. operations:MailKey(operationId)] = _HttpService:JSONEncode(payload)
            end
            -- The template-to-frozen-mail steps the retired `mailuser` command ran (2026-10-10); QueueFrozen is the contract.
            function command(operatorId, userId, templateId, deliveryId)
                local snapshot = compensation:SnapshotTemplate(templateId)
                if not snapshot.ok then return snapshot end
                return compensation:QueueFrozen(operatorId, userId, "", snapshot.payload, deliveryId)
            end
        """)

    def test_recipient_leaving_during_payload_read_returns_without_staging(self):
        self.lua.execute("""
            local owner=users["recipient-user"]
            local valid=isvalid
            isvalid=function(entity) return entity==owner and owner.PlayerComponent~=nil or entity~=owner and valid(entity) end
            operations.Read=function()
                owner.PlayerComponent=nil
                return {ok=true,data={targetUserId="recipient-user",targetProfileCode="recipient-profile"}}
            end
            local ok,result=pcall(function() return _PersonalMailDeliveryLogic:LoadFrozenPayload(owner,{operationId="departing-user"}) end)
            assert(ok, "disconnected owner was dereferenced after storage yield")
            assert(not result.ok and result.code=="OWNER_NOT_FOUND")
        """)

    def test_confirmed_queue_notifies_recipient_with_durable_revision(self):
        self.lua.execute('''
            local hints={}
            _PersonalMailDeliveryLogic.NotifyDeliveryRevision=function(_,userId,revision)
                local state=queueState(userId)
                assert(state.ok and state.data.revision==revision and #state.data.deliveries==1)
                table.insert(hints,{userId=userId,revision=revision})
            end
            local result=command('operator-user','recipient-user','FIXTURE_A','notify-confirmed')
            assert(result.ok and #hints==1 and hints[1].userId=='recipient-user')
            assert(command('operator-user','recipient-user','FIXTURE_A','notify-confirmed').ok)
            assert(#queueState('recipient-user').data.deliveries==1)
        ''')

    def test_notification_failure_does_not_turn_committed_queue_into_failed_send(self):
        self.lua.execute('''
            _PersonalMailDeliveryLogic.NotifyDeliveryRevision=function()error('unavailable hint port')end
            local result=command('operator-user','recipient-user','FIXTURE_A','notify-lost')
            assert(result.ok and result.code=='QUEUE_CONFIRMED')
            assert(#queueState('recipient-user').data.deliveries==1)
        ''')

    def test_rejected_queue_emits_no_recipient_hint(self):
        self.lua.execute('''
            local hints=0
            _PersonalMailDeliveryLogic.NotifyDeliveryRevision=function()hints=hints+1 end
            queue.QueueFrozen=function()return {ok=false,code='STORAGE_WRITE_FAILED',retryable=false}end
            local result=command('operator-user','recipient-user','FIXTURE_A','notify-rejected')
            assert(not result.ok and result.code=='STORAGE_WRITE_FAILED')
            assert(#queueState('recipient-user').data.deliveries==0 and hints==0)
        ''')

    def test_custom_quantity_is_frozen_and_commit_does_not_accept_replacement(self):
        self.h.load_class('DimensionCrystalSplitLogic', {'AttachmentCrystal','RegradeAttachment'})
        self.lua.execute('''
            resetPorts()
            compensation.ResolveProfile=function() return {ok=true,userId='recipient-user',profileCode='recipient-profile'} end
            _ResourceLedgerCatalogLogic={GetStore=function(_,id) return id=='gold' and 'GOLD' or '' end,
                DynamicStackableSkillId=function() return '' end}
            local request={targetProfileCode='recipient-profile',reason='test review',assets={{kind='GOLD',id='gold',quantity='37'}}}
            local reviewed=compensation:PreviewForProfile('operator-user',request)
            assert(reviewed.ok and _HttpService:JSONDecode(reviewed.attachmentJson).items.gold==37)
            request.assets[1].quantity='999'
            local result=compensation:CommitPreview('operator-user',{previewId=reviewed.previewId,clientActionId='commit-custom-fixture',assets=request.assets})
            assert(result.ok)
            local stored=operations:Read(operations:MailKey(result.operationId)).data
            assert(_HttpService:JSONDecode(stored.attachmentJson).items.gold==37)
            assert(stored.sourceTemplateId=='OPERATOR_CUSTOM' and confirmed(result.operationId)==1)
        ''')

    def test_disabled_general_mail_blocks_review_before_creating_an_approval(self):
        self.lua.execute(r'''
            resetPorts()
            compensation.ResolveProfile = function() error("disabled mail resolved a recipient") end
            flags.GENERAL_MAIL_ENABLED = false
            local result = compensation:PreviewForProfile("operator-user", {
                targetProfileCode = "recipient-profile", templateId = "FIXTURE_A", reason = "test review" })
            assert(not result.ok and result.code == "GENERAL_MAIL_DISABLED")
            assert(next(compensation.Previews) == nil and nativeWrites == 0 and casWrites == 0)
        ''')

    def test_new_recipient_queues_matching_payload_and_stages_mail(self):
        self.lua.execute(r"""
            resetPorts()
            local first = command("operator-user", "recipient-user", "FIXTURE_A", "review-delivery-1")
            local state = queueState("recipient-user")
            local stored = operations:Read(operations:MailKey(first.operationId))
            local mailbox = {mails={}, delivered={}, claimed={}}
            local staged = compensation:StageFrozen(users["recipient-user"], mailbox, state.data.deliveries[1])
            local mail = mailbox.mails["mail:review-delivery-1"]
            assert(first.ok and first.code == "QUEUE_CONFIRMED" and first.operationId == "review-operation-1")
            assert(stored.data.operationId == first.operationId and stored.data.attachmentJson == '{"gold":10}')
            assert(#state.data.deliveries == 1 and state.data.deliveries[1].operationId == first.operationId)
            assert(staged.ok and mail.operatorOperationId == first.operationId and mail.attachmentJson == '{"gold":10}')
            assert(confirmed(first.operationId) == 1 and #audits == 2 and audits[1].phase == "INTENT")
            assert(casWrites == 1 and nativeWrites == 1)
            local described = compensation:DescribeDelivery("recipient-user", "review-delivery-1", nil)
            assert(described.stage == "QUEUED")
        """)

    def test_payload_save_rechecks_authority_before_new_queue_registration(self):
        for boundary, expected in (("REVOKE", "OPERATOR_FORBIDDEN"),
                                   ("DISABLE", "FEATURE_DISABLED")):
            with self.subTest(boundary=boundary):
                self.lua.globals().lateBoundary = boundary
                self.lua.globals().lateExpected = expected
                self.lua.execute(r'''
                    resetPorts()
                    local originalOpen = _DataStorageService.GetGlobalDataStorage
                    local originalCapability = _OperatorAuthorizationLogic.HasCapability
                    _DataStorageService.GetGlobalDataStorage = function(service, name)
                        local storage = originalOpen(service, name)
                        local originalSet = storage.SetByInfoAndWait
                        storage.SetByInfoAndWait = function(target, key, raw)
                            local code = originalSet(target, key, raw)
                            if lateBoundary == "REVOKE" then
                                _OperatorAuthorizationLogic.HasCapability = function() return false end
                            else
                                flags.OPERATOR_COMPENSATION_MAIL_ENABLED = false
                            end
                            return code
                        end
                        return storage
                    end
                    local result = command("operator-user", "recipient-user", "FIXTURE_A", "review-late-authority-1")
                    assert(not result.ok and result.code == lateExpected)
                    assert(result.effectState == "UNCONFIRMED" and result.operationId == "review-operation-1")
                    assert(nativeWrites == 1 and casWrites == 0 and confirmed() == 0)
                    assert(#queueState("recipient-user").data.deliveries == 0)
                    assert(not operations:Read(operations:MailKey(result.operationId)).missing)
                    assert(#audits == 2 and audits[2].effectState == "UNCONFIRMED")
                    _DataStorageService.GetGlobalDataStorage = originalOpen
                    _OperatorAuthorizationLogic.HasCapability = originalCapability
                ''')

    def test_identical_retry_and_key_order_converge_on_the_original_operation(self):
        self.lua.execute(r"""
            resetPorts()
            local first = command("operator-user", "recipient-user", "FIXTURE_A", "review-delivery-1")
            local writes, auditsBefore = nativeWrites, #audits
            local retry = command("operator-user", "recipient-user", "FIXTURE_A", "review-delivery-1")
            assert(retry.ok and retry.idempotent and retry.operationId == first.operationId)
            assert(nativeWrites == writes and casWrites == 1 and #audits == auditsBefore)
            assert(confirmed(first.operationId) == 1 and #queueState("recipient-user").data.deliveries == 1)

            local payload = compensation:SnapshotTemplate("FIXTURE_A").payload
            payload.attachmentJson = '{"gold":10,"note":"a"}'
            local ordered = compensation:QueueFrozen("operator-user", "recipient-user", "", payload, "review-order-1")
            local reordered = compensation:SnapshotTemplate("FIXTURE_A").payload
            reordered.attachmentJson = '{"note":"a","gold":10}'
            local same = compensation:QueueFrozen("operator-user", "recipient-user", "", reordered, "review-order-1")
            local stored = operations:Read(operations:MailKey(ordered.operationId))
            assert(same.ok and same.operationId == ordered.operationId and same.idempotent)
            assert(stored.data.attachmentJson == '{"gold":10,"note":"a"}')
        """)

    def test_different_reward_actor_or_template_does_not_become_a_new_success(self):
        self.lua.execute(r"""
            resetPorts()
            local first = command("operator-user", "recipient-user", "FIXTURE_A", "review-delivery-1")
            local conflict = command("operator-user", "recipient-user", "FIXTURE_B", "review-delivery-1")
            local state = queueState("recipient-user")
            local mailbox = {mails={}, delivered={}, claimed={}}
            local staged = compensation:StageFrozen(users["recipient-user"], mailbox, state.data.deliveries[1])
            assert(not conflict.ok and conflict.code == "DELIVERY_ID_CONFLICT")
            assert(conflict.operationId == first.operationId and confirmed() == 1)
            assert(staged.ok and mailbox.mails["mail:review-delivery-1"].attachmentJson == '{"gold":10}')
            assert(#state.data.deliveries == 1 and state.data.deliveries[1].operationId == first.operationId)
            assert(confirmed() == 1 and nativeWrites == 1)

            local other = command("other-operator", "recipient-user", "FIXTURE_A", "review-delivery-1")
            assert(not other.ok and other.code == "DELIVERY_ID_CONFLICT" and confirmed() == 1)

            resetPorts()
            seedQueue("recipient-user", {schemaVersion=2, revision=1, receipts={schemaVersion=1}, deliveries={
                {deliveryId="review-delivery-1", templateId="FIXTURE_A", deliverAtUtcMs=1000000}}})
            local mixed = command("operator-user", "recipient-user", "FIXTURE_A", "review-delivery-1")
            assert(not mixed.ok and mixed.code == "DELIVERY_ID_CONFLICT")
            assert(nativeWrites == 0 and confirmed() == 0)
            assert(queueState("recipient-user").data.deliveries[1].templateId == "FIXTURE_A")
        """)

    def test_cas_race_returns_the_verified_original_or_an_explicit_conflict(self):
        self.lua.execute(r"""
            resetPorts()
            seedPayload("existing-operation", {title="fixture A", message="test", sender="test", retentionDays=7,
                attachmentJson='{"gold":10}', sourceTemplateId="FIXTURE_A", targetUserId="recipient-user",
                targetProfileCode="recipient-profile", actorProfileCode="operator-profile", operationId="existing-operation"})
            seedQueue("recipient-user", {schemaVersion=2, revision=1, receipts={schemaVersion=1}, deliveries={
                {deliveryId="review-delivery-1", operationId="existing-operation", payloadKind="FROZEN",
                    targetProfileCode="recipient-profile", deliverAtUtcMs=1000000}}})
            hideQueueReads = 1
            local raced = command("operator-user", "recipient-user", "FIXTURE_A", "review-delivery-1")
            assert(raced.ok and raced.idempotent and raced.operationId == "existing-operation")
            assert(confirmed("review-operation-1") == 0)
            assert(audits[2].operationId == "review-operation-1" and audits[2].effectState == "UNCONFIRMED")
            assert(#queueState("recipient-user").data.deliveries == 1)
            assert(queueState("recipient-user").data.deliveries[1].operationId == "existing-operation")

            resetPorts()
            seedPayload("existing-operation", {title="fixture A", message="test", sender="test", retentionDays=7,
                attachmentJson='{"gold":99}', sourceTemplateId="FIXTURE_A", targetUserId="recipient-user",
                targetProfileCode="recipient-profile", actorProfileCode="operator-profile", operationId="existing-operation"})
            seedQueue("recipient-user", {schemaVersion=2, revision=1, receipts={schemaVersion=1}, deliveries={
                {deliveryId="review-delivery-1", operationId="existing-operation", payloadKind="FROZEN",
                    targetProfileCode="recipient-profile", deliverAtUtcMs=1000000}}})
            hideQueueReads = 1
            local blocked = command("operator-user", "recipient-user", "FIXTURE_A", "review-delivery-1")
            assert(not blocked.ok and blocked.code == "DELIVERY_ID_CONFLICT" and blocked.effectState == "UNCONFIRMED")
            assert(confirmed() == 0)
            assert(operations:Read(operations:MailKey("existing-operation")).data.attachmentJson == '{"gold":99}')
            assert(queueState("recipient-user").data.deliveries[1].operationId == "existing-operation")
        """)

    def test_unverified_receipt_and_missing_payload_do_not_send(self):
        self.lua.execute(r"""
            resetPorts()
            seedQueue("recipient-user", {schemaVersion=2, revision=2, deliveries={}, receipts={schemaVersion=1, ["review-delivery-1"]=1000000}})
            local unverified = command("operator-user", "recipient-user", "FIXTURE_B", "review-delivery-1")
            assert(not unverified.ok and unverified.code == "DELIVERY_BINDING_UNVERIFIED")
            assert(nativeWrites == 0 and casWrites == 0 and confirmed() == 0 and #audits == 0)
            local described = compensation:DescribeDelivery("recipient-user", "review-delivery-1", nil)
            assert(described.stage == "DELIVERED")

            resetPorts()
            seedQueue("recipient-user", {schemaVersion=2, revision=1, receipts={schemaVersion=1}, deliveries={
                {deliveryId="review-delivery-1", operationId="missing-operation", payloadKind="FROZEN",
                    targetProfileCode="recipient-profile", deliverAtUtcMs=1000000}}})
            local missing = command("operator-user", "recipient-user", "FIXTURE_A", "review-delivery-1")
            assert(not missing.ok and missing.code == "MAIL_PAYLOAD_UNAVAILABLE")
            assert(nativeWrites == 0 and confirmed() == 0)
            assert(queueState("recipient-user").data.deliveries[1].operationId == "missing-operation")
        """)

    def test_lost_queue_acknowledgement_retries_as_the_same_operation(self):
        self.lua.execute(r"""
            resetPorts()
            dropQueueAck = true
            local first = command("operator-user", "recipient-user", "FIXTURE_A", "review-delivery-1")
            assert(first.ok and first.operationId == "review-operation-1" and confirmed(first.operationId) == 1)
            assert(#queueState("recipient-user").data.deliveries == 1)
            assert(queueState("recipient-user").data.deliveries[1].operationId == first.operationId)
            local retry = command("operator-user", "recipient-user", "FIXTURE_A", "review-delivery-1")
            assert(retry.ok and retry.operationId == first.operationId and confirmed(first.operationId) == 1)
        """)

    def test_self_compensation_is_audited_like_any_reward(self):
        self.lua.execute(r"""
            resetPorts()
            local commanded = command("operator-user", "operator-user", "FIXTURE_A", "review-self-command")
            local state = queueState("operator-user")
            local mailbox = {mails={}, delivered={}, claimed={}}
            local staged = compensation:StageFrozen(users["operator-user"], mailbox, state.data.deliveries[1])
            assert(commanded.ok and commanded.code == "QUEUE_CONFIRMED")
            assert(state.data.deliveries[1].targetProfileCode == "operator-profile")
            assert(staged.ok and mailbox.mails["mail:review-self-command"].operatorOperationId == commanded.operationId)
            assert(#audits == 2 and audits[1].phase == "INTENT" and audits[1].target.userId == "operator-user")
            assert(audits[2].effectState == "QUEUE_CONFIRMED" and audits[2].operationId == commanded.operationId)
            assert(string.find(logs[#logs], "COMPENSATION_QUEUED", 1, true) ~= nil)
            assert(string.find(logs[#logs], "delivery=review-self-command", 1, true) ~= nil)
            for _, flag in ipairs(flagReads) do assert(flag ~= "OPERATOR_SELF_COMPENSATION_ENABLED") end

            local payload = compensation:SnapshotTemplate("FIXTURE_A").payload
            local explicit = compensation:QueueFrozen("operator-user", "operator-user", "operator-profile", payload, "review-self-explicit")
            assert(explicit.ok and explicit.code == "QUEUE_CONFIRMED" and confirmed(explicit.operationId) == 1)
            assert(string.find(logs[#logs], "delivery=review-self-explicit", 1, true) ~= nil)

            local bulkPayload = compensation:SnapshotTemplate("FIXTURE_A").payload
            local bulk = compensation:QueueFrozen("operator-user", "operator-user", "", bulkPayload, "review-self-bulk")
            assert(bulk.ok and bulk.operationId ~= explicit.operationId)
            assert(queueState("operator-user").data.deliveries[3].targetProfileCode == "operator-profile")
            assert(confirmed(bulk.operationId) == 1)
        """)

    def test_identity_mismatch_and_withdrawn_authority_do_not_queue(self):
        self.lua.execute(r"""
            resetPorts()
            local payload = compensation:SnapshotTemplate("FIXTURE_A").payload
            local mismatch = compensation:QueueFrozen("operator-user", "recipient-user", "wrong-profile", payload, "review-mismatch-1")
            assert(not mismatch.ok and mismatch.code == "TARGET_IDENTITY_MISMATCH")
            assert(nativeWrites == 0 and casWrites == 0 and #audits == 0)

            local checks = 0
            _OperationalFlagLogic.IsFeatureEnabled = function(_, flag)
                table.insert(flagReads, flag)
                if flag == "OPERATOR_COMPENSATION_MAIL_ENABLED" then
                    checks = checks + 1
                    -- QueueFrozen's own recheck (the retired command used to add one check in front of it).
                    if checks >= 2 then return false end
                end
                return flags[flag] == true
            end
            local withdrawn = command("operator-user", "recipient-user", "FIXTURE_A", "review-delivery-1")
            assert(not withdrawn.ok and withdrawn.code == "FEATURE_DISABLED")
            assert(nativeWrites == 0 and casWrites == 0 and #audits == 0)
        """)

    def test_delivery_stage_reports_only_the_confirmed_stage(self):
        self.lua.execute(r"""
            resetPorts()
            local queued = command("operator-user", "recipient-user", "FIXTURE_A", "review-delivery-1")
            local waiting = compensation:DescribeDelivery("recipient-user", "review-delivery-1", nil)
            local state = queueState("recipient-user")
            local mailbox = {mails={}, delivered={}, claimed={}}
            assert(compensation:StageFrozen(users["recipient-user"], mailbox, state.data.deliveries[1]).ok)
            local delivered = compensation:DescribeDelivery("recipient-user", "review-delivery-1", mailbox)
            mailbox.mails["mail:review-delivery-1"].claimed = true
            local claimed = compensation:DescribeDelivery("recipient-user", "review-delivery-1", mailbox)
            assert(waiting.stage == "QUEUED" and delivered.stage == "DELIVERED" and claimed.stage == "CLAIMED")
            assert(queued.effectState == "QUEUE_CONFIRMED")
            assert(delivered.stage ~= "QUEUED" and claimed.stage ~= "DELIVERED" and claimed.stage ~= "QUEUED")
        """)

    def test_status_rechecks_mail_authority_after_profile_and_queue_reads(self):
        self.lua.execute(r'''
            local originalGet = _SharedStorageLogic.Get
            local originalCapability = _OperatorAuthorizationLogic.HasCapability
            for _, boundary in ipairs({'PROFILE', 'QUEUE'}) do
                for _, cause in ipairs({'REVOKE', 'DISABLE'}) do
                    resetPorts()
                    _SharedStorageLogic.Get = originalGet
                    _OperatorAuthorizationLogic.HasCapability = originalCapability
                    local queued = command('operator-user', 'recipient-user', 'FIXTURE_A', 'review-status-1')
                    assert(queued.ok)
                    local writesBefore, casBefore, auditsBefore = nativeWrites, casWrites, #audits
                    local persistedQueue = memory['DE_GENERAL_MAIL_DELIVERY_V1/recipient:recipient-user']
                    local function withdraw()
                        if cause == 'REVOKE' then
                            _OperatorAuthorizationLogic.HasCapability = function() return false end
                        else flags.OPERATOR_COMPENSATION_MAIL_ENABLED = false end
                    end
                    _UserService.GetUserByProfileCode = function(_, profile)
                        assert(profile == 'recipient-profile')
                        if boundary == 'PROFILE' then withdraw() end
                        return {ProfileCode=profile, UserId='recipient-user'}
                    end
                    _SharedStorageLogic.Get = function(service, storage, key)
                        local loaded = originalGet(service, storage, key)
                        if boundary == 'QUEUE' and storage == 'DE_GENERAL_MAIL_DELIVERY_V1' then withdraw() end
                        return loaded
                    end
                    local result = compensation:StatusForActor('operator-user', 'recipient-profile', 'review-status-1')
                    assert(not result.ok and result.code == (cause == 'REVOKE' and 'OPERATOR_FORBIDDEN' or 'FEATURE_DISABLED'),
                        'status read returned a delivery after authority or feature was withdrawn')
                    assert(result.stage == nil and result.deliveryId == nil and result.targetProfileCode == nil)
                    assert(memory['DE_GENERAL_MAIL_DELIVERY_V1/recipient:recipient-user'] == persistedQueue)
                    assert(nativeWrites == writesBefore and casWrites == casBefore and #audits == auditsBefore)
                end
            end
            _SharedStorageLogic.Get = originalGet
            _OperatorAuthorizationLogic.HasCapability = originalCapability
        ''')

    def test_authorized_status_and_queue_failure_keep_existing_response_contract(self):
        self.lua.execute(r'''
            resetPorts()
            _UserService.GetUserByProfileCode = function(_, profile)
                return {ProfileCode=profile, UserId='recipient-user'}
            end
            local queued = command('operator-user', 'recipient-user', 'FIXTURE_A', 'review-status-1')
            local before = memory['DE_GENERAL_MAIL_DELIVERY_V1/recipient:recipient-user']
            local result = compensation:StatusForActor('operator-user', 'recipient-profile', 'review-status-1')
            assert(result.ok and result.stage == 'QUEUED' and result.deliveryId == 'review-status-1')
            assert(result.targetProfileCode == 'recipient-profile')
            assert(nativeWrites == 1 and casWrites == 1 and #audits == 2)
            assert(memory['DE_GENERAL_MAIL_DELIVERY_V1/recipient:recipient-user'] == before)
            _SharedStorageLogic.Get = function() return {ok=false,code='STORAGE_READ_FAILED',nativeCode=1000005} end
            local failed = compensation:StatusForActor('operator-user', 'recipient-profile', 'review-status-1')
            assert(not failed.ok and failed.code == 'STORAGE_READ_FAILED' and failed.stage == nil)
            assert(memory['DE_GENERAL_MAIL_DELIVERY_V1/recipient:recipient-user'] == before)
        ''')


if __name__ == "__main__":
    unittest.main()
