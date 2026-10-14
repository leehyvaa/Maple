"""Shared mail initialization must recover only from a proven rejected first create.

The authored SharedStorage/PersonalMailQueue methods run in Lua. Native storage is
ported in memory so the test can distinguish ResourceExhausted/no-write from an
ambiguous timeout, exact committed readback, and a newer different target value.
"""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))

from mlua_test_harness import create_harness


class MailInitializationRecoveryRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class("SharedStorageLogic")
        self.h.load_class("PersonalMailQueueStorageLogic")
        self.h.load_class("GlobalMailCampaignLogic")
        self.lua = self.h.lua
        self.lua.execute(r'''
            shared = _SharedStorageLogic
            queue = _PersonalMailQueueStorageLogic
            raw = ""
            election = 0
            targetSetCalls = 0
            resetCalls = 0
            readCalls = 0
            targetMode = "ok"
            forcedReadCode = 0
            resetCode = 0

            _OperationalFlagLogic = {IsFeatureEnabled=function() return true end}
            _MailCatalogLogic = {EnsureLoaded=function() return true end,
                MailTemplates={TEST={enabled=true,title='Test',message='Body',sender='System',
                    retentionDays=7,attachmentJson='{}'}, OTHER={enabled=true}}}
            _SharedStoragePolicyCatalogLogic = {
                EnsureLoaded=function() return true end,
                GetInteger=function(_, key) return 30720 end,
                GetString=function() return "" end,
                WaitBeforeCasRetry=function() end}
            -- Diagnostics are an output port; the policy catalog still installs its validated rules.
            _DiagnosticLogLogic = {InstallPolicy=function()end}

            globalStorage = {
                GetAndWait=function()
                    readCalls = readCalls + 1
                    if forcedReadCode ~= 0 then return forcedReadCode, nil end
                    if raw == "" then return 1000002, nil end
                    return 0, raw
                end,
                SetAndWait=function(_, key, value)
                    targetSetCalls = targetSetCalls + 1
                    if targetMode == "resource_once" then
                        targetMode = "ok"
                        return 1000005
                    elseif targetMode == "resource" then
                        return 1000005
                    elseif targetMode == "resource_yield" then
                        targetMode = "resource"
                        coroutine.yield("TARGET_SET_INFLIGHT")
                        return 1000005
                    elseif targetMode == "lost_exact" then
                        raw = value
                        return 1000004
                    elseif targetMode == "timeout_once" then
                        targetMode = "ok"
                        return 1000004
                    elseif targetMode == "unknown" then
                        return 2147483647
                    elseif targetMode == "timeout_newer" then
                        raw = '{"schemaVersion":2,"revision":99,"deliveries":[],"receipts":{"schemaVersion":1}}'
                        return 1000004
                    end
                    raw = value
                    return 0
                end,
                UpdateAndWait=function(_, key, expected, replacement)
                    if raw ~= expected then return 2000000, raw end
                    raw = replacement
                    return 0, raw
                end}

            sortable = {
                IncreaseAndWait=function(_, key, delta)
                    election = election + delta
                    return 0, election
                end,
                SetAndWait=function(_, key, value)
                    resetCalls = resetCalls + 1
                    if resetCode == 0 then election = value end
                    return resetCode
                end}
            _DataStorageService = {
                GetGlobalDataStorage=function() return globalStorage end,
                GetSortableDataStorage=function() return sortable end}
            _UtcSchedulePolicyLogic.NowUtcMs = function() return 1000 end
            _UserService = {UserEntities={Values={}}}

            function resetFixture()
                raw = ""
                election = 0
                targetSetCalls = 0
                resetCalls = 0
                readCalls = 0
                targetMode = "ok"
                forcedReadCode = 0
                resetCode = 0
                shared.LastKnownGood = {}
            end
        ''')

    def test_resource_exhausted_no_write_releases_only_for_later_external_retry(self):
        self.lua.execute(r'''
            resetFixture()
            targetMode = "resource_once"
            local first = queue:Queue("recipient", "TEST", "delivery-1", 1000)
            assert(not first.ok and first.code == "MAIL_INITIALIZATION_UNCONFIRMED")
            assert(first.resourceExhausted and first.retryable == false)
            assert(raw == "" and election == 0 and targetSetCalls == 1 and resetCalls == 1)

            local second = queue:Queue("recipient", "TEST", "delivery-1", 1000)
            assert(second.ok and second.code == "OK")
            assert(election == 1 and targetSetCalls == 2 and resetCalls == 1)
            local duplicate = queue:Queue("recipient", "TEST", "delivery-1", 1000)
            assert(duplicate.ok and duplicate.code == "ALREADY_QUEUED")
            assert(targetSetCalls == 2 and resetCalls == 1)
        ''')

    def test_timeout_or_unknown_no_write_stays_blocked_without_reset(self):
        self.lua.execute(r'''
            resetFixture()
            targetMode = "timeout_once"
            local first = queue:Queue("recipient", "TEST", "delivery-timeout", 1000)
            assert(not first.ok and first.nativeCode == 1000004 and first.retryable == false)
            assert(raw == "" and election == 1 and targetSetCalls == 1 and resetCalls == 0)
            local second = queue:Queue("recipient", "TEST", "delivery-timeout", 1000)
            assert(not second.ok and second.code == "MAIL_INITIALIZATION_PENDING")
            assert(targetSetCalls == 1 and resetCalls == 0 and raw == "")

            resetFixture()
            targetMode = "unknown"
            local unknown = queue:Queue("recipient", "TEST", "delivery-unknown", 1000)
            assert(not unknown.ok and unknown.nativeCode == 2147483647 and unknown.retryable == false)
            assert(election == 1 and targetSetCalls == 1 and resetCalls == 0 and raw == "")
        ''')

    def test_lost_create_response_with_exact_fresh_readback_is_success_without_rewrite(self):
        self.lua.execute(r'''
            resetFixture()
            targetMode = "lost_exact"
            local value = '{"schemaVersion":2,"revision":1,"deliveries":[],"receipts":{"schemaVersion":1}}'
            local result = shared:InitializeMailDocument("DE_GENERAL_MAIL_DELIVERY_V1", "recipient:recipient", value)
            assert(result.ok and result.code == "OK" and result.reconciled)
            assert(raw == value and election == 1 and targetSetCalls == 1 and resetCalls == 0)
        ''')

    def test_ambiguous_timeout_with_different_target_never_resets_or_rewrites(self):
        self.lua.execute(r'''
            resetFixture()
            targetMode = "timeout_newer"
            local requested = '{"schemaVersion":2,"revision":1,"deliveries":[],"receipts":{"schemaVersion":1}}'
            local result = shared:InitializeMailDocument("DE_GENERAL_MAIL_DELIVERY_V1", "recipient:recipient", requested)
            local newer = raw
            assert(not result.ok and result.code == "MAIL_INITIALIZATION_UNCONFIRMED")
            assert(result.nativeCode == 1000004 and result.retryable == false)
            assert(resetCalls == 0 and election == 1 and targetSetCalls == 1 and raw == newer and raw ~= requested)
        ''')

    def test_resource_exhausted_without_fresh_missing_proof_remains_fail_closed(self):
        self.lua.execute(r'''
            resetFixture()
            targetMode = "resource"
            forcedReadCode = 1000004
            local requested = '{"schemaVersion":2,"revision":1,"deliveries":[],"receipts":{"schemaVersion":1}}'
            local result = shared:InitializeMailDocument("DE_GENERAL_MAIL_DELIVERY_V1", "recipient:recipient", requested)
            assert(not result.ok and result.resourceExhausted and result.retryable == false)
            assert(resetCalls == 0 and election == 1 and targetSetCalls == 1 and raw == "")

            resetFixture()
            targetMode = "resource"
            shared.LastKnownGood[shared:CacheKey("DE_GENERAL_MAIL_DELIVERY_V1", "recipient:recipient")] = ""
            forcedReadCode = 1000004
            local stale = shared:InitializeMailDocument("DE_GENERAL_MAIL_DELIVERY_V1", "recipient:recipient", requested)
            assert(not stale.ok and stale.resourceExhausted and stale.retryable == false)
            assert(resetCalls == 0 and election == 1 and targetSetCalls == 1 and raw == "")
        ''')

    def test_reset_failure_and_ticket_two_contender_cannot_write_or_overwrite(self):
        self.lua.execute(r'''
            resetFixture()
            targetMode = "resource_yield"
            local requested = '{"schemaVersion":2,"revision":1,"deliveries":[],"receipts":{"schemaVersion":1}}'
            local first = nil
            local task = coroutine.create(function()
                first = shared:InitializeMailDocument("DE_GENERAL_MAIL_DELIVERY_V1", "recipient:recipient", requested)
            end)
            local resumed, marker = coroutine.resume(task)
            assert(resumed and marker == "TARGET_SET_INFLIGHT" and election == 1 and targetSetCalls == 1)

            local contender = shared:InitializeMailDocument("DE_GENERAL_MAIL_DELIVERY_V1", "recipient:recipient", '{"other":true}')
            assert(not contender.ok and contender.code == "MAIL_INITIALIZATION_PENDING")
            assert(election == 2 and targetSetCalls == 1 and raw == "")

            assert(coroutine.resume(task) and coroutine.status(task) == "dead")
            assert(not first.ok and first.resourceExhausted and first.initializerReset)
            assert(election == 0 and raw == "" and targetSetCalls == 1)
            targetMode = "ok"
            local later = shared:InitializeMailDocument("DE_GENERAL_MAIL_DELIVERY_V1", "recipient:recipient", requested)
            assert(later.ok and raw == requested and targetSetCalls == 2)

            resetFixture()
            targetMode = "resource"
            resetCode = 1000004
            local blocked = shared:InitializeMailDocument("DE_GENERAL_MAIL_DELIVERY_V1", "recipient:recipient", requested)
            assert(not blocked.ok and blocked.resourceExhausted and not blocked.initializerReset)
            assert(blocked.initializerResetNativeCode == 1000004 and election == 1 and raw == "")
            local stillBlocked = shared:InitializeMailDocument("DE_GENERAL_MAIL_DELIVERY_V1", "recipient:recipient", requested)
            assert(not stillBlocked.ok and stillBlocked.code == "MAIL_INITIALIZATION_PENDING")
            assert(targetSetCalls == 1 and raw == "")
        ''')

    def test_scope_guards_stay_narrow_and_global_campaign_scope_still_initializes(self):
        self.lua.execute(r'''
            resetFixture()
            local invalid = shared:InitializeMailDocument("OTHER", "campaigns", "{}")
            assert(not invalid.ok and invalid.code == "MAIL_INITIALIZER_SCOPE_INVALID" and targetSetCalls == 0)
            local campaign = shared:InitializeMailDocument("DE_GLOBAL_MAIL_V1", "campaigns", '{"schemaVersion":2}')
            assert(campaign.ok and raw == '{"schemaVersion":2}' and election == 1 and targetSetCalls == 1)
        ''')

    def test_frozen_queue_and_global_campaign_retry_only_on_later_external_call(self):
        self.lua.execute(r'''
            resetFixture()
            targetMode = "resource_once"
            local frozen1 = queue:QueueFrozen("recipient", "operation-1", "delivery-frozen", "profile-1", 1000)
            assert(not frozen1.ok and frozen1.resourceExhausted and frozen1.retryable == false)
            assert(targetSetCalls == 1 and resetCalls == 1 and election == 0 and raw == "")
            local frozen2 = queue:QueueFrozen("recipient", "operation-1", "delivery-frozen", "profile-1", 1000)
            assert(frozen2.ok and frozen2.code == "OK" and frozen2.effectState == "QUEUED")
            assert(targetSetCalls == 2 and resetCalls == 1 and election == 1)

            resetFixture()
            targetMode = "resource_once"
            local campaign = _GlobalMailCampaignLogic
            local campaign1 = campaign:Register("TEST", "campaign-1")
            assert(not campaign1.ok and campaign1.resourceExhausted and campaign1.retryable == false)
            assert(targetSetCalls == 1 and resetCalls == 1 and election == 0 and raw == "")
            local campaign2 = campaign:Register("TEST", "campaign-1")
            assert(campaign2.ok and campaign2.code == "OK")
            assert(targetSetCalls == 2 and resetCalls == 1 and election == 1)
        ''')


if __name__ == "__main__":
    unittest.main(verbosity=2)
