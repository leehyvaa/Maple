"""Mail commands must use the same legacy normalization as mailbox reads.

Runs authored mail, UTC, resource-ledger/gold writer and UoW methods with Lua 5.4.
JSON, Entity lookup, clock, enabled flags, catalog hydration and atomic storage are
explicit local ports. The save port captures participant bytes or rejects the
whole write; it does not test native DataStorage, networking, equipment or Maker.
"""
import csv
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class MailWorkingCopyRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class("MailCatalogLogic")
        for name in ("GeneralMailLogic", "PlayerGeneralMailComponent", "UtcSchedulePolicyLogic",
                     "ResourceLedgerCatalogLogic", "ResourceLedgerDomainLogic", "ResourceLedgerSupportLogic",
                     "GameRequestBridgeNotificationLogic", "NotificationBadgeProjectionLogic"):
            self.h.load_class(name)
        self.lua = self.h.lua
        # Hydrate the actual catalog reader from the current authored resource map.
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs/ResourceLedgerData.csv").open(
                encoding="utf-8-sig", newline="") as source:
            entries = {row["itemId"]: {"store": row["store"]}
                       for row in csv.DictReader(source) if row["enabled"] == "true"}
        catalog = self.lua.globals()._ResourceLedgerCatalogLogic
        catalog.EntriesById = self.lua.table_from(entries, recursive=True)
        catalog.OrderedIds = self.lua.table_from(list(entries))
        catalog.IdsByStore = self.lua.table()
        catalog.IsReady = True
        self.lua.execute("""
            now = 1800000000000
            epochOffset = _UtcSchedulePolicyLogic.UnixEpochOffsetMs
            DateTime.UtcNow.Elapsed = now + epochOffset
            _OperationalFlagLogic = { IsFeatureEnabled = function() return true end }
            -- Receipt trimming is outside this small fixture's scope.
            _PersistenceRuntimePolicyCatalogLogic.GetInteger = function() return 64 end
            _PersistenceDomainRegistryLogic.GeneralMailKey = "GeneralMail"
            mail = _PlayerGeneralMailComponent
            resources = _PlayerResourceComponent
            -- _T is the engine per-instance table every component has; the UoW request-unit port writes to it.
            coordinator = { _T = {}, WriteInProgress = false, MarkDomainDirty = function() end }
            manager = { LoadComplete = true, LoadSucceeded = true, MarkDomainsDirty = function() end }
            owner = { GetComponent = function(self, name)
                if name == "script.PlayerGeneralMailComponent" then return mail end
                if name == "script.PlayerResourceComponent" then return resources end
                if name == "script.PlayerDBManagerComponent" then return manager end
                if name == "script.PlayerSaveCoordinatorComponent" then return coordinator end
            end }
            mail.Entity, resources.Entity = owner, owner
            function manager:SaveDomainsAtomicAndWait(keys, reason)
                saveAttempts = saveAttempts + 1
                if saveFails then return false end
                local pending = {}
                for _, key in ipairs(keys) do
                    local descriptor = _PersistenceDomainRegistryLogic:GetDescriptor(key)
                    pending[key] = owner:GetComponent(descriptor.componentType).PayloadJson
                end
                for key, value in pairs(pending) do saved[key] = value end
                return true
            end
            _MailCatalogLogic = { FindInvalidEquipmentAttachment = _MailCatalogLogic.FindInvalidEquipmentAttachment,
                EnsureLoaded = function() return true end, MailTemplates = {
                TEST = { enabled = true, title = "Test", message = "Test", sender = "System",
                    attachmentJson = '{"items":{"gold":25}}', retentionDays = 7 }
            } }
            function entry(id, expires, legacyEpoch)
                return { mailId = id, createdAtUtcMs = now - 100000,
                    expiresAtUtcMs = expires + (legacyEpoch and epochOffset or 0),
                    attachmentJson = '{"items":{"gold":25}}',
                    read = false, claimed = false, revoked = false }
            end
            function fixture(rows, omitLedgers)
                local data = { schemaVersion = 1, mails = rows }
                if not omitLedgers then
                    data.delivered = { schemaVersion = 1 }
                    data.claimed = { schemaVersion = 1 }
                end
                mail:Hydrate(_HttpService:JSONEncode(data))
                resources:Hydrate('{"schemaVersion":1,"dataVersion":1,"gold":0,"appliedOps":{"schemaVersion":1}}')
                saveAttempts, saveFails = 0, false
                saved = { GeneralMail = mail.PayloadJson, Resources = resources.PayloadJson }
                assert(mail:ValidatePayload(), "fixture must be accepted by the real load validator")
            end
            function balance() return resources:GetData().gold end
            function state(id)
                for _, row in ipairs(_GeneralMailLogic:BuildSnapshot(owner)) do
                    if row.mailId == id then return row.state end
                end
            end
        """)

    def test_expired_mail_is_rejected_by_read_and_claim_in_both_epochs(self):
        for method in ("Read", "Claim"):
            for legacy in (False, True):
                with self.subTest(method=method, legacy_epoch=legacy):
                    self.lua.globals().legacy = legacy
                    self.lua.globals().command = method
                    self.lua.execute("""
                        fixture({ expired = entry("expired", now - 1, legacy) })
                        assert(state("expired") == "EXPIRED")
                        local before = mail.PayloadJson
                        local result = _GeneralMailLogic[command](_GeneralMailLogic, owner, "expired", "action")
                        assert(not result.ok and result.code == "MAIL_NOT_FOUND",
                            command .. " accepted expired mail")
                        assert(mail.PayloadJson == before and balance() == 0 and saveAttempts == 0)
                    """)

    def test_claim_all_skips_expired_boundary_revoked_and_claimed_mail(self):
        self.lua.execute("""
            local rows = { schemaVersion = 1,
                expired = entry("expired", now - 1, true),
                boundary = entry("boundary", now, true),
                live = entry("live", now + 1, true),
                revoked = entry("revoked", now + 1, true),
                claimed = entry("claimed", now + 1, true) }
            rows.revoked.revoked, rows.claimed.claimed = true, true
            fixture(rows)
            local result = _GeneralMailLogic:ClaimAll(owner, "all")
            assert(result.ok and result.claimedCount == 1, "ClaimAll included terminal mail")
            assert(balance() == 25)
            local stored = _HttpService:JSONDecode(saved.GeneralMail)
            assert(stored.claimed.live == now and stored.claimed.expired == nil
                and stored.claimed.boundary == nil)
        """)

    def test_expired_legacy_mail_does_not_block_delivery_capacity(self):
        self.lua.execute("""
            local rows = { schemaVersion = 1 }
            for i = 1, _GeneralMailLogic:GetOperationsPolicy().MAILBOX_ENTRIES_MAX do
                rows["old:" .. i] = entry("old:" .. i, now - 1, true)
            end
            fixture(rows)
            assert(_GeneralMailLogic:DeliverTemplate(owner, "TEST", "new"),
                "expired legacy rows filled the active mailbox")
            local data = mail:GetData()
            assert(data.mails["mail:new"] ~= nil and data.delivered.new == now)
            assert(_GeneralMailLogic:DeliverTemplate(owner, "TEST", "new"))
            assert(mail:GetData().mails["mail:new"].expiresAtUtcMs == now + 7 * 86400000)
        """)

    def test_draft_normalizes_legacy_shape_without_aliasing_cache_or_bytes(self):
        self.lua.execute("""
            local row = entry("legacy", now + 1000, true)
            row.createdAtUtcMs = now - 100000 + epochOffset
            fixture({ row }, true)
            local before = mail.PayloadJson
            local cached = mail:GetData()
            local draft = mail:CreateWorkingCopy()
            assert(draft.mails.legacy ~= nil and draft.mails[1] == nil,
                "draft did not normalize the legacy array")
            assert(draft.mails.legacy.expiresAtUtcMs == now + 1000)
            assert(draft.mails.legacy.createdAtUtcMs == now - 100000)
            assert(draft.delivered.schemaVersion == 1 and draft.claimed.schemaVersion == 1)
            draft.mails.legacy.claimed = true
            draft.claimed.legacy = now
            assert(not cached.mails.legacy.claimed and cached.claimed.legacy == nil)
            cached.mails.legacy.expiresAtUtcMs = 0
            local fresh = mail:CreateWorkingCopy()
            assert(fresh.mails.legacy.expiresAtUtcMs == now + 1000,
                "command copied a mutated read cache")
            assert(mail.PayloadJson == before and saveAttempts == 0)
        """)

    def test_single_claim_restores_missing_ledgers_and_remains_idempotent(self):
        self.lua.execute("""
            fixture({ entry("legacy", now + 1000, true) }, true)
            assert(_GeneralMailLogic:Claim(owner, "legacy", "first").ok)
            assert(balance() == 25 and mail:GetData().claimed.legacy == now)
            mail:Hydrate(saved.GeneralMail)
            resources:Hydrate(saved.Resources)
            local result = _GeneralMailLogic:Claim(owner, "legacy", "different")
            assert(result.ok and result.code == "ALREADY_CLAIMED")
            assert(balance() == 25 and saveAttempts == 1)
            local receipts=resources:GetData().supportReceipts
            assert(#receipts==1 and receipts[1].kind=='MAIL_GRANT' and receipts[1].requestId=='mail:legacy:first')
            assert(string.find(receipts[1].items,'gold=25',1,true))
        """)

    def test_array_claim_all_records_real_mail_id_and_survives_reload(self):
        self.lua.execute("""
            fixture({ entry("legacy", now + 1000, false) })
            local result = _GeneralMailLogic:ClaimAll(owner, "all")
            assert(result.ok and result.claimedCount == 1 and balance() == 25)
            local persisted = _HttpService:JSONDecode(saved.GeneralMail)
            assert(persisted.claimed.legacy == now,
                "ClaimAll used an array index as the durable mail id")
            assert(persisted.mails.legacy.claimed)
            local operations = resources:GetData().appliedOps
            assert(operations["mail-all:legacy:all:gold"] == true)
            mail:Hydrate(saved.GeneralMail)
            resources:Hydrate(saved.Resources)
            assert(_GeneralMailLogic:ClaimAll(owner, "retry").claimedCount == 0)
            assert(balance() == 25)
        """)

    def test_save_failure_restores_exact_legacy_bytes_then_retry_pays_once(self):
        for method in ("Claim", "ClaimAll"):
            with self.subTest(method=method):
                self.lua.globals().command = method
                self.lua.execute("""
                    fixture({ entry("legacy", now + 1000, true) })
                    local originalMail, originalResources = mail.PayloadJson, resources.PayloadJson
                    saveFails = true
                    local function claim()
                        if command == "Claim" then
                            return _GeneralMailLogic:Claim(owner, "legacy", "retry")
                        end
                        return _GeneralMailLogic:ClaimAll(owner, "retry")
                    end
                    local failed = claim()
                    assert(not failed.ok and failed.code == "SAVE_FAILED")
                    assert(mail.PayloadJson == originalMail and resources.PayloadJson == originalResources)
                    assert(saved.GeneralMail == originalMail and saved.Resources == originalResources)
                    assert(mail.CachedData == nil, "rollback retained a stale cache")
                    assert(balance() == 0 and not mail:GetData().mails.legacy.claimed)
                    saveFails = false
                    assert(claim().ok and balance() == 25)
                    assert(#resources:GetData().supportReceipts==1)
                    mail:Hydrate(saved.GeneralMail)
                    resources:Hydrate(saved.Resources)
                    assert(claim().ok and balance() == 25)
                    assert(#resources:GetData().supportReceipts==1)
                """)

    def test_operator_energy_claim_and_save_failure_retry_are_once_only(self):
        self.h.load_class('OperatorOperationReceiptLogic')
        self.lua.execute('''
            owner.PlayerComponent={ProfileCode='recipient-profile'}
            manager.SaveOperatorReceiptAndWait=function(self,keys,reason,receipt)
                assert(receipt.key=='opsreceipt:v1:operator-energy-123:CLAIMED')
                return self:SaveDomainsAtomicAndWait(keys,reason)
            end
            local reward=entry('energy-mail',now+1000,false)
            reward.attachmentJson='{"energy":9}'
            reward.payloadKind='FROZEN' reward.operatorOperationId='operator-energy-123'
            fixture({reward})
            local data=resources:CreateWorkingCopy()
            data.energy={current=7,max=30,rechargeIntervalMs=360000,nextRechargeAtUtcMs=0}
            resources:RestorePayload(_HttpService:JSONEncode(data))
            saved.Resources=resources.PayloadJson
            local before=resources.PayloadJson
            saveFails=true
            local failed=_GeneralMailLogic:Claim(owner,'energy-mail','energy-claim')
            assert(not failed.ok and resources.PayloadJson==before)
            saveFails=false
            assert(_GeneralMailLogic:Claim(owner,'energy-mail','energy-claim').ok)
            assert(resources:GetData().energy.current==16)
            mail:Hydrate(saved.GeneralMail) resources:Hydrate(saved.Resources)
            assert(_GeneralMailLogic:Claim(owner,'energy-mail','another-action').code=='ALREADY_CLAIMED')
            assert(resources:GetData().energy.current==16)
        ''')

    def test_non_operator_energy_attachment_cannot_grant_gold_first(self):
        self.lua.execute('''
            fixture({entry('energy-mail',now+1000,false)})
            local before=resources.PayloadJson
            local rejected=_GeneralMailLogic:GrantAttachment(owner,{energy=9,items={gold=25}},'forged',false)
            assert(not rejected.ok and resources.PayloadJson==before)
        ''')

    def prepare_league(self):
        # League passes live on the League aggregate; the claim must enlist it so both writes commit together.
        self.h.load_class('OperatorOperationReceiptLogic')
        self.h.load_class('PlayerLeagueComponent')
        self.h.load_class('LeagueTicketPolicyLogic')
        self.lua.execute('''
            league = _PlayerLeagueComponent
            league.Entity = owner
            _PersistenceDomainRegistryLogic.LeagueKey = "League"
            local describe = _PersistenceDomainRegistryLogic.GetDescriptor
            _PersistenceDomainRegistryLogic.GetDescriptor = function(self, key)
                if key == "League" then return { componentType = "script.PlayerLeagueComponent" } end
                return describe(self, key)
            end
            local previous = owner.GetComponent
            owner.GetComponent = function(self, name)
                if name == "script.PlayerLeagueComponent" then return league end
                return previous(self, name)
            end
            owner.PlayerComponent = {ProfileCode='recipient-profile'}
            manager.SaveOperatorReceiptAndWait = function(self, keys, reason, receipt)
                return self:SaveDomainsAtomicAndWait(keys, reason)
            end
            function leagueFixture(balance)
                local data = _HttpService:JSONDecode(league:BuildDefaultPayload())
                data.ticket = { balance = balance, grantCycleId = "", rechargeCycleId = "", rechargeCount = 0 }
                league:Hydrate(_HttpService:JSONEncode(data))
                saved.League = league.PayloadJson
            end
            function passes() return league:GetData().ticket.balance end
            function passMail(id, amount, operator)
                local reward = entry(id, now + 1000, false)
                reward.attachmentJson = '{"leagueTicket":' .. tostring(amount) .. ',"items":{"gold":25}}'
                if operator then reward.payloadKind = 'FROZEN' reward.operatorOperationId = 'operator-' .. id end
                return reward
            end
        ''')

    def test_operator_league_ticket_claim_commits_with_league_and_retry_is_once_only(self):
        self.prepare_league()
        self.lua.execute('''
            fixture({passMail('pass-mail', 3, true)})
            leagueFixture(4)
            local before = league.PayloadJson
            saveFails = true
            local failed = _GeneralMailLogic:Claim(owner, 'pass-mail', 'pass-claim')
            assert(not failed.ok and league.PayloadJson == before and balance() == 0, 'a failed save must restore the League aggregate')
            saveFails = false
            assert(_GeneralMailLogic:Claim(owner, 'pass-mail', 'pass-claim').ok)
            assert(passes() == 7 and balance() == 25)
            assert(saved.League ~= before, 'the League aggregate must be saved in the claim transaction')
            mail:Hydrate(saved.GeneralMail) resources:Hydrate(saved.Resources) league:Hydrate(saved.League)
            assert(_GeneralMailLogic:Claim(owner, 'pass-mail', 'another-action').code == 'ALREADY_CLAIMED')
            assert(passes() == 7 and balance() == 25)
        ''')

    def test_claim_all_enlists_league_only_when_a_mail_pays_passes(self):
        self.prepare_league()
        self.lua.execute('''
            fixture({passMail('pass-a', 2, true), passMail('pass-b', 5, true), entry('gold-only', now + 1000, false)})
            leagueFixture(1)
            local result = _GeneralMailLogic:ClaimAll(owner, 'claim-all')
            assert(result.ok and result.claimedCount == 3, tostring(result.code))
            assert(passes() == 8 and balance() == 75)
            league:Hydrate(saved.League)
            assert(passes() == 8, 'claim all must persist the League aggregate')
        ''')

    def test_claim_all_enlists_league_for_a_pass_mail_that_arrives_during_the_campaign_read(self):
        self.prepare_league()
        self.lua.execute('''
            fixture({['mail:campaign:spring'] = entry('mail:campaign:spring', now + 1000, false)})
            leagueFixture(1)
            local arrived = passMail('late-pass', 4, true)
            _GlobalMailCampaignStateStorageLogic = { LoadClaimableCampaigns = function()
                -- The storage read yields; an operator delivery commits meanwhile.
                local data = mail:GetData()
                local copy = _HttpService:JSONDecode(_HttpService:JSONEncode(data))
                copy.mails['late-pass'] = arrived
                mail:Hydrate(_HttpService:JSONEncode(copy))
                saved.GeneralMail = mail.PayloadJson
                return { ok = true, active = { ['mail:campaign:spring'] = true } }
            end }
            local result = _GeneralMailLogic:ClaimAll(owner, 'claim-all')
            assert(result.ok and result.claimedCount == 2, tostring(result.code) .. ' ' .. tostring(result.claimedCount))
            assert(passes() == 5 and balance() == 50)
            league:Hydrate(saved.League)
            assert(passes() == 5, 'the late pass mail must be saved with the League aggregate')
        ''')

    def test_claim_all_refuses_a_pass_mail_that_appears_after_league_enlistment(self):
        self.prepare_league()
        self.lua.execute('''
            fixture({entry('gold-only', now + 1000, false)})
            leagueFixture(2)
            local begin = _PersistenceUnitOfWorkLogic.Begin
            _PersistenceUnitOfWorkLogic.Begin = function(self, target, participants)
                local data = _HttpService:JSONDecode(mail.PayloadJson)
                data.mails['late-pass'] = passMail('late-pass', 3, true)
                mail:Hydrate(_HttpService:JSONEncode(data))
                return begin(self, target, participants)
            end
            local resourcesBefore, leagueBefore = resources.PayloadJson, league.PayloadJson
            local result = _GeneralMailLogic:ClaimAll(owner, 'claim-all')
            _PersistenceUnitOfWorkLogic.Begin = begin
            assert(not result.ok and result.code == 'MAIL_STATE_CHANGED', tostring(result.code))
            assert(resources.PayloadJson == resourcesBefore and league.PayloadJson == leagueBefore and passes() == 2)
        ''')

    def test_league_ticket_claim_keeps_unknown_ticket_fields(self):
        self.prepare_league()
        self.lua.execute('''
            fixture({passMail('pass-mail', 2, true)})
            local data = _HttpService:JSONDecode(league:BuildDefaultPayload())
            data.ticket = { balance = 1, grantCycleId = "", rechargeCycleId = "", rechargeCount = 0, futureField = "kept" }
            league:Hydrate(_HttpService:JSONEncode(data))
            saved.League = league.PayloadJson
            assert(_GeneralMailLogic:Claim(owner, 'pass-mail', 'claim').ok)
            league:Hydrate(saved.League)
            assert(passes() == 3 and league:GetData().ticket.futureField == "kept", 'a newer ticket field must survive the grant')
        ''')

    def test_non_operator_league_ticket_is_rejected_before_any_grant(self):
        self.prepare_league()
        self.lua.execute('''
            fixture({passMail('forged', 3, false)})
            leagueFixture(2)
            local resourcesBefore, leagueBefore = resources.PayloadJson, league.PayloadJson
            local rejected = _GeneralMailLogic:GrantAttachment(owner, {leagueTicket = 3, items = {gold = 25}}, 'forged', false)
            assert(not rejected.ok and resources.PayloadJson == resourcesBefore and league.PayloadJson == leagueBefore)
            assert(not _GeneralMailLogic:Claim(owner, 'forged', 'forged-claim').ok and passes() == 2 and balance() == 0)
        ''')

    def test_terminal_history_and_acknowledged_receipts_are_compacted_without_regrant_gap(self):
        self.lua.execute("""
            local rows = { schemaVersion = 1,
                active = entry("active", now + 86400000, false) }
            local delivered = { schemaVersion = 1,
                ["welcome:v1"] = now - 100,
                ["campaign:season-1"] = now - 100,
                ["personal:pending"] = now - 100,
                ["personal:acked"] = now - 100,
                ["mail-frozen-acked"] = now - 100 }
            local claimed = { schemaVersion = 1 }
            for i = 1, 40 do
                local id = "claimed:" .. tostring(i)
                rows[id] = entry(id, now + 86400000, false)
                rows[id].claimed = true
                claimed[id] = now - i * 1000
            end
            local old = entry("old-expired", now - 31 * 86400000, false)
            rows["old-expired"] = old
            fixture(rows)
            local data = mail:CreateWorkingCopy()
            data.delivered, data.claimed = delivered, claimed
            local receiptReport = _GeneralMailLogic:CompactAcknowledgedDeliveryReceipts(data,
                { { deliveryId = "pending" } })
            local report = _GeneralMailLogic:CompactData(data, now)
            assert(receiptReport.removedDeliveryReceipts == 2)
            assert(data.delivered["welcome:v1"] ~= nil and data.delivered["campaign:season-1"] ~= nil
                and data.delivered["personal:pending"] ~= nil)
            assert(data.delivered["personal:acked"] == nil and data.delivered["mail-frozen-acked"] == nil)
            assert(data.mails.active ~= nil and data.mails["old-expired"] == nil)
            local terminalCount = 0
            for id, row in pairs(data.mails) do
                if id ~= "schemaVersion" and (row.claimed or row.revoked or row.expiresAtUtcMs <= now) then
                    terminalCount = terminalCount + 1
                end
            end
            assert(terminalCount == _GeneralMailLogic:GetOperationsPolicy().MAIL_TERMINAL_HISTORY_MAX)
            assert(report.ok and _GeneralMailLogic:FitsPersistenceBudget(data))
        """)


if __name__ == "__main__":
    unittest.main(verbosity=2)

