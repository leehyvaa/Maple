"""Frozen global campaign content and active capacity preserve shipped v1 data.

Authored registration, delivery, CAS, mailbox save/reload and claim methods run in
Lua. Native Entity/JSON/storage/clock ports are detached; no live DB is accessed.
The v1 fixture represents the released envelope without template snapshots.
"""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import campaign_revoke_regression as campaign_fixture


class GlobalMailSnapshotRegression(unittest.TestCase):
    def setUp(self):
        self.fixture = campaign_fixture.CampaignRevokeRegression(methodName="runTest")
        self.fixture.setUp()
        self.h, self.lua = self.fixture.h, self.fixture.lua
        self.lua.execute("""
            _UserService.UserEntities.Values = {}
            function registeredSnapshot(id)
                local state = campaign:LoadCampaignState()
                assert(state.ok, state.code)
                for _, row in ipairs(state.data.campaigns) do
                    if row.campaignId == id then return row.templateSnapshot end
                end
                error('missing campaign ' .. id)
            end
            function changedTemplate()
                local t = _MailCatalogLogic.MailTemplates.TEST
                t.title, t.message, t.sender = 'Changed', 'Later content', 'Later sender'
                t.attachmentJson, t.retentionDays = '{"items":{"gold":99}}', 42
            end
        """)

    def test_late_recipient_gets_registered_content_after_template_edit_and_cold_reload(self):
        self.lua.execute("""
            assert(campaign:Register('TEST', 'frozen').ok)
            local accepted = registeredSnapshot('frozen')
            assert(accepted.schemaVersion == 1 and accepted.templateId == 'TEST')
            assert(campaign:ReconcileCampaigns(owner, campaign:LoadCampaignState().data).complete)
            local early = mail:GetData().mails['mail:campaign:frozen']
            assert(early.title == 'Campaign' and early.message == 'Original' and early.sender == 'System')
            assert(early.attachmentJson == '{"items":{"gold":25}}')
            changedTemplate()
            local unchanged = registeredSnapshot('frozen')
            for key, value in pairs(accepted) do assert(unchanged[key] == value) end

            now = now + 30 * 86400000
            DateTime.UtcNow.Elapsed = now + _UtcSchedulePolicyLogic.UnixEpochOffsetMs
            mail:Hydrate(mail:BuildDefaultPayload())
            owner.PlayerComponent.UserId = 'joined-after-registration'
            assert(campaign:ReconcileCampaigns(owner, campaign:LoadCampaignState().data).complete)
            local late = mail:GetData().mails['mail:campaign:frozen']
            assert(late.title == early.title and late.message == early.message and late.sender == early.sender)
            assert(late.attachmentJson == early.attachmentJson)
            assert(late.createdAtUtcMs == now and late.expiresAtUtcMs == now + 7 * 86400000)
            assert(campaign:SaveOnlineMail(owner, 'SNAPSHOT_RELOAD', 2))
            mail:Hydrate(persisted.GeneralMail)
            assert(mail:GetData().mails['mail:campaign:frozen'].attachmentJson == early.attachmentJson)
        """)

    def test_template_retirement_does_not_change_accepted_delivery_or_idempotent_registration(self):
        self.lua.execute("""
            assert(campaign:Register('TEST', 'frozen').ok)
            local before, writes = globalRaw, casCalls
            local snapshot = registeredSnapshot('frozen')
            _MailCatalogLogic.MailTemplates.TEST.enabled = false
            assert(_GeneralMailLogic:TryDeliverTemplateSnapshot(owner, 'TEST', 'campaign:frozen', snapshot).ok)
            assert(campaign:Register('TEST', 'disabled-new').code == 'MAIL_CAMPAIGN_INVALID')
            _MailCatalogLogic.MailTemplates.TEST = nil
            _MailCatalogLogic.EnsureLoaded = function() return false end
            local retry = campaign:Register('TEST', 'frozen')
            assert(retry.ok and retry.code == 'ALREADY_REGISTERED')
            assert(globalRaw == before and casCalls == writes)
            assert(_GeneralMailLogic:TryDeliverTemplateSnapshot(owner, 'TEST', 'campaign:frozen', snapshot).code == 'ALREADY_DELIVERED')
            assert(_GeneralMailLogic:TryDeliverTemplateSnapshot(owner, 'TEST', 'campaign:second-recipient', snapshot).ok)
            assert(mail:GetData().mails['mail:campaign:second-recipient'].attachmentJson == '{"items":{"gold":25}}')
        """)

    def test_cas_retry_keeps_first_snapshot_and_preserves_peer_changes(self):
        self.lua.execute("""
            local update = globalStore.UpdateAndWait
            local attempts = 0
            globalStore.UpdateAndWait = function(storage, key, expected, replacement)
                attempts = attempts + 1
                if attempts == 1 then
                    changedTemplate()
                    local peer = _HttpService:JSONDecode(globalRaw)
                    peer.peerField, peer.revision = 'preserved', peer.revision + 1
                    globalRaw = _HttpService:JSONEncode(peer)
                    return 2000000, globalRaw
                end
                return update(storage, key, expected, replacement)
            end
            assert(campaign:Register('TEST', 'frozen').ok and attempts == 2)
            local state = campaign:LoadCampaignState().data
            assert(state.peerField == 'preserved' and state.revision == 3)
            local snapshot = registeredSnapshot('frozen')
            assert(snapshot.title == 'Campaign' and snapshot.retentionDays == 7)
            assert(snapshot.attachmentJson == '{"items":{"gold":25}}')
        """)

    def test_revoked_history_does_not_consume_slots_and_ids_cannot_be_reused(self):
        self.lua.execute("""
            local state = {schemaVersion=1, revision=64, campaigns={}, unknown='preserved'}
            for i=1,64 do table.insert(state.campaigns, {campaignId='old-'..i, templateId='TEST',
                createdAtUtcMs=now, revoked=true, unknown=i}) end
            globalRaw = _HttpService:JSONEncode(state)
            assert(campaign:Register('TEST', 'new').ok)
            local cold = campaign:LoadCampaignState().data
            assert(#cold.campaigns == 65 and campaign:CountActiveCampaigns(cold.campaigns) == 1)
            assert(cold.unknown == 'preserved')
            for i=1,64 do assert(cold.campaigns[i].revoked and cold.campaigns[i].unknown == i) end
            local before = globalRaw
            assert(campaign:Register('TEST', 'old-1').code == 'ALREADY_REGISTERED')
            assert(globalRaw == before)
            assert(campaign:Revoke('new').ok)
            assert(campaign:Register('TEST', 'next').ok)
            cold = campaign:LoadCampaignState().data
            assert(#cold.campaigns == 66 and campaign:CountActiveCampaigns(cold.campaigns) == 1)
        """)

    def test_active_limit_still_blocks_until_a_campaign_is_revoked(self):
        self.lua.execute("""
            local state = {schemaVersion=1, revision=64, campaigns={}}
            for i=1,80 do table.insert(state.campaigns, {campaignId='existing-'..i, templateId='TEST',
                createdAtUtcMs=now, revoked=i>64}) end
            globalRaw = _HttpService:JSONEncode(state)
            local before, calls = globalRaw, casCalls
            assert(campaign:Register('TEST', 'new').code == 'MAIL_CAMPAIGN_LIMIT')
            assert(globalRaw == before and casCalls == calls)
            assert(campaign:Revoke('existing-1').ok)
            assert(campaign:Register('TEST', 'new').ok)
            local cold = campaign:LoadCampaignState().data
            assert(#cold.campaigns == 81 and campaign:CountActiveCampaigns(cold.campaigns) == 64)
        """)

    def test_released_v1_roundtrip_preserves_history_pending_mail_and_receipts(self):
        self.lua.globals().globalRaw = (ROOT / "tools/msw/fixtures/global_mail_campaign_v1.json").read_text(encoding="utf-8")
        self.lua.execute("""
            local original = globalRaw
            local loaded = campaign:LoadCampaignState()
            assert(loaded.ok and globalRaw == original and casCalls == 0)
            assert(loaded.data.campaigns[1].templateSnapshot == nil)
            local mailbox = mail:CreateWorkingCopy()
            mailbox.unknown = {keep='account'}
            mailbox.delivered['welcome:existing'] = now - 100
            mailbox.claimed['previously-claimed'] = now - 200
            mail:Store(mailbox)
            assert(campaign:Register('TEST', 'new').ok)
            assert(campaign:Revoke('legacy-revoked').code == 'ALREADY_REVOKED')
            local cold = campaign:LoadCampaignState().data
            assert(cold.schemaVersion == 1 and cold.revision == 8 and #cold.campaigns == 4)
            assert(cold.legacyMetadata.keep == 'registry')
            for i=1,3 do assert(cold.campaigns[i].templateSnapshot == nil and cold.campaigns[i].legacyMetadata ~= nil) end
            assert(cold.campaigns[3].revoked and cold.campaigns[4].templateSnapshot ~= nil)
            assert(campaign:ReconcileCampaigns(owner, cold).complete)
            assert(campaign:SaveOnlineMail(owner, 'V1_COMPATIBILITY', cold.revision))
            mail:Hydrate(persisted.GeneralMail)
            local saved = mail:GetData()
            assert(saved.unknown.keep == 'account' and saved.delivered['campaign:first'] == now)
            assert(saved.delivered['welcome:existing'] == now - 100)
            assert(saved.claimed['previously-claimed'] == now - 200)
            assert(saved.mails['mail:campaign:legacy-pending'] ~= nil)
            assert(saved.mails['mail:campaign:legacy-revoked'] == nil)
            local before = mail.PayloadJson
            assert(campaign:ReconcileCampaigns(owner, campaign:LoadCampaignState().data).complete)
            assert(mail.PayloadJson == before, 'reconnect redelivered an accepted campaign')
        """)

    def test_corrupt_or_future_snapshot_blocks_mutations_without_catalog_fallback(self):
        self.lua.execute("""
            assert(campaign:Register('TEST', 'frozen').ok)
            local valid = globalRaw
            for _, mutation in ipairs({
                function(row) row.templateSnapshot=false end,
                function(row) row.templateSnapshot={} end,
                function(row) row.templateSnapshot.schemaVersion=2 end,
                function(row) row.templateSnapshot.templateId='OTHER' end,
                function(row) row.templateSnapshot.retentionDays=0 end,
                function(row) row.templateSnapshot.retentionDays=1.5 end,
                function(row) row.templateSnapshot.attachmentJson='invalid' end,
                function(row) row.templateSnapshot.title='' end
            }) do
                local data = _HttpService:JSONDecode(valid)
                mutation(data.campaigns[2])
                globalRaw = _HttpService:JSONEncode(data)
                local before, calls, mailbox = globalRaw, casCalls, mail.PayloadJson
                assert(campaign:LoadCampaignState().code == 'MAIL_CAMPAIGN_SCHEMA_INVALID')
                assert(campaign:Register('TEST', 'another').code == 'MAIL_CAMPAIGN_SCHEMA_INVALID')
                assert(campaign:Revoke('first').code == 'MAIL_CAMPAIGN_SCHEMA_INVALID')
                assert(globalRaw == before and casCalls == calls and mail.PayloadJson == mailbox)
                assert(_SharedStorageLogic.Quarantine['DE_GLOBAL_MAIL_V1|campaigns'] ~= nil)
            end
        """)

    def test_failed_account_save_then_reload_keeps_frozen_payout_exactly_once(self):
        self.lua.execute("""
            _UserService.UserEntities.Values = {owner}
            accountCode = 1000001
            assert(campaign:Register('TEST', 'frozen').ok)
            -- An uncertain account write keeps login available but blocks the mailbox until it is confirmed.
            assert(manager.RequestReady and coordinator:IsDirty() and coordinator:GetBlockedDomains().GeneralMail ~= nil)
            assert(storedMail().mails['mail:campaign:frozen'] == nil)
            changedTemplate()
            accountCode = 0
            finishLogin()
            assert(manager.RequestReady)
            assert(mail:GetData().mails['mail:campaign:frozen'].attachmentJson == '{"items":{"gold":25}}')
            assert(_GeneralMailLogic:Claim(owner, 'mail:campaign:frozen', 'claim').ok)
            assert(balance() == 25)
            finishLogin()
            assert(_GeneralMailLogic:Claim(owner, 'mail:campaign:frozen', 'retry').code == 'ALREADY_CLAIMED')
            assert(balance() == 25 and storedMail().delivered['campaign:frozen'] ~= nil)
        """)

    def test_legacy_template_retirement_still_waits_but_frozen_campaign_delivers(self):
        self.lua.execute("""
            assert(campaign:Register('TEST', 'frozen').ok)
            local state = campaign:LoadCampaignState().data
            table.insert(state.campaigns, {campaignId='legacy-pending',templateId='TEST',createdAtUtcMs=now,revoked=false})
            _MailCatalogLogic.MailTemplates.TEST.enabled = false
            local result = campaign:ReconcileCampaigns(owner, state)
            assert(not result.complete and result.waitCatalogRevision == _MailCatalogLogic.Revision)
            assert(mail:GetData().mails['mail:campaign:frozen'] ~= nil)
            assert(mail:GetData().mails['mail:campaign:legacy-pending'] == nil)
        """)

    def test_registry_byte_limit_preserves_existing_history_without_retrying_as_conflict(self):
        self.lua.execute("""
            local state = _HttpService:JSONDecode(globalRaw)
            state.unknown = string.rep('x', 30720)
            globalRaw = _HttpService:JSONEncode(state)
            local before, reads, calls = globalRaw, globalReads, casCalls
            local result = campaign:Register('TEST', 'too-large')
            assert(not result.ok and result.code == 'PAYLOAD_TOO_LARGE' and result.retryable == false)
            assert(globalRaw == before and casCalls == calls and globalReads == reads + 1)
            assert(mail:GetData().delivered['campaign:too-large'] == nil)
        """)

    def test_revocation_still_blocks_frozen_payout_after_template_removal(self):
        self.lua.execute("""
            _UserService.UserEntities.Values = {owner}
            assert(campaign:Register('TEST', 'frozen').ok)
            _MailCatalogLogic.MailTemplates.TEST = nil
            _UserService.UserEntities.Values = {}
            assert(campaign:Revoke('frozen').ok)
            assert(_GeneralMailLogic:Claim(owner, 'mail:campaign:frozen', 'after-revoke').code == 'MAIL_NOT_FOUND')
            assert(balance() == 0)
            finishLogin()
            assert(manager.RequestReady and mail:GetData().mails['mail:campaign:frozen'].revoked)
            assert(mail:GetData().delivered['campaign:frozen'] ~= nil)
        """)

    def test_admin_selected_campaign_displays_snapshot_and_new_draft_uses_current_template(self):
        self.h.load_class("OperationsAdminUILogic", {"SelectTab", "UpdateTemplateSummary", "ApplyMailMode"})
        self.lua.execute("""
            assert(campaign:Register('TEST', 'frozen').ok)
            changedTemplate()
            local view = _OperationsAdminUILogic
            local summary = {TextGUIRendererComponent={Text=''}}
            -- Port of the hand-written compose leaf: only the mode switch and the audience label are observed.
            composeShown = {}
            _GlobalMailComposeUILogic = {Show=function(_, editing, custom) composeShown = {editing, custom} end,
                AudienceText=function(_, audience) return 'audience:' .. audience end}
            view.Control = function() return summary end
            view.Copy = function(_, key) return key end
            view.ConfigureForm = function() end
            view.SelectRow = function() end
            view.GridRecyclerEntity = {RecycleScrollView={SetTotalCount=function() end}}
            _OperatorPlayerManagementUILogic = {HideTable=function() end}
            _PresentationCopyCatalogLogic = {FormatLegacy=function(_, text, values) return table.concat(values, '|') end}
            _OperatorOperationPresenterLogic = {MailAttachments=function(_, json) return json end}
            _MailCatalogLogic.MailTemplates.TEST.templateId = 'TEST'
            view.AdminSnapshot = {campaigns=campaign:LoadCampaignState().data.campaigns,
                mailTemplates={_MailCatalogLogic.MailTemplates.TEST}}
            view:SelectTab('MAIL')
            view.SelectedIndex = 2
            view.KeyInput, view.ValueInput = {Text='frozen'}, {Text='TEST', Entity={Enable=true}}
            view:UpdateTemplateSummary()
            -- A campaign registered without an audience is the legacy every-account send; viewing it is read-only.
            assert(summary.TextGUIRendererComponent.Text:find('audience:ALL', 1, true))
            assert(composeShown[1] == false and summary.Enable == true)
            assert(summary.TextGUIRendererComponent.Text:find('Campaign|System|7', 1, true))
            assert(summary.TextGUIRendererComponent.Text:find('25', 1, true))
            assert(not summary.TextGUIRendererComponent.Text:find('99', 1, true))
            view.AdminSnapshot.mailTemplates = {}
            view:UpdateTemplateSummary()
            assert(summary.TextGUIRendererComponent.Text:find('Original', 1, true))
            view.AdminSnapshot.mailTemplates = {_MailCatalogLogic.MailTemplates.TEST}
            view.SelectedIndex, view.KeyInput.Text = 0, 'new'
            view:UpdateTemplateSummary()
            assert(summary.TextGUIRendererComponent.Text:find('Changed|Later sender|42', 1, true))
            assert(summary.TextGUIRendererComponent.Text:find('99', 1, true))
            assert(composeShown[1] == true and composeShown[2] == false, 'a chosen template is not the hand-written form')
            view.ValueInput.Text = ''
            view:ApplyMailMode()
            assert(composeShown[1] == true and composeShown[2] == true and view.ValueInput.Entity.Enable == false)
        """)


    def use_ticket_gift_fixture(self):
        """A hypothetical template in isolated RAM; production catalogs and mail are untouched."""
        self.h.load_class("ScoutTicketPolicyLogic")
        self.lua.execute("""
            local attachment = {items={appearance_token=2,scout_ticket_free=3}}
            assert(_ResourceLedgerCatalogLogic:FindInvalidAttachmentEntry(attachment) == '')
            _MailCatalogLogic.MailTemplates.TICKET_GIFT = {enabled=true,title='Ticket gift fixture',
                message='Local regression only',sender='Fixture',retentionDays=7,
                attachmentJson=_HttpService:JSONEncode(attachment)}
            local saved = resources:CreateWorkingCopy()
            saved.wallet = saved.wallet or {schemaVersion=1}
            saved.wallet.appearance_token, saved.wallet.scout_ticket_free, saved.wallet.scout_ticket = 4, 5, 6
            saved.legacyExtension = {keep='existing-account'}
            saved.appliedOps['prior-ticket-payout'] = true
            resources:ReplaceData(saved)
            persisted.Resources = resources.PayloadJson
            function assertTicketWallet(appearance, free, paid)
                local data=resources:GetData()
                assert(data.wallet.appearance_token==appearance and data.wallet.scout_ticket_free==free
                    and data.wallet.scout_ticket==paid, 'mail granted tickets into the wrong store or amount')
                assert(data.legacyExtension.keep=='existing-account' and data.appliedOps['prior-ticket-payout'])
            end
        """)

    def test_appearance_and_free_scout_gift_survive_reload_without_duplicate_payment(self):
        self.use_ticket_gift_fixture()
        self.lua.execute("""
            _UserService.UserEntities.Values={owner}
            assert(campaign:Register('TICKET_GIFT','ticket-gift').ok)
            assertTicketWallet(4,5,6)
            assert(_GeneralMailLogic:Claim(owner,'mail:campaign:ticket-gift','first-claim').ok)
            assertTicketWallet(6,8,6)
            local writes=accountWrites
            assert(_GeneralMailLogic:Claim(owner,'mail:campaign:ticket-gift','different-request').code=='ALREADY_CLAIMED')
            assert(accountWrites==writes)
            finishLogin()
            assert(manager.RequestReady)
            assert(_GeneralMailLogic:Claim(owner,'mail:campaign:ticket-gift','after-reconnect').code=='ALREADY_CLAIMED')
            assertTicketWallet(6,8,6)
            local cost=_ScoutTicketPolicyLogic:SelectCost(resources:GetData().wallet,{scout_ticket=1},false)
            assert(cost.ok and cost.costs.scout_ticket_free==1 and cost.costs.scout_ticket==nil)
        """)

    def test_ticket_gift_failed_claim_restores_both_balances_and_mail_before_retry(self):
        self.use_ticket_gift_fixture()
        self.lua.execute("""
            _UserService.UserEntities.Values={owner}
            assert(campaign:Register('TICKET_GIFT','ticket-gift').ok)
            local beforeMail,beforeResources=persisted.GeneralMail,persisted.Resources
            accountCode=1000001
            local result=_GeneralMailLogic:Claim(owner,'mail:campaign:ticket-gift','failed-claim')
            assert(not result.ok)
            assert(persisted.GeneralMail==beforeMail and persisted.Resources==beforeResources)
            assertTicketWallet(4,5,6)
            assert(not mail:GetData().mails['mail:campaign:ticket-gift'].claimed)
            accountCode=0;finishLogin()
            assert(manager.RequestReady)
            assert(_GeneralMailLogic:Claim(owner,'mail:campaign:ticket-gift','retry-claim').ok)
            finishLogin();assertTicketWallet(6,8,6)
            assert(_GeneralMailLogic:Claim(owner,'mail:campaign:ticket-gift','retry-again').code=='ALREADY_CLAIMED')
        """)

    def test_offline_existing_account_receives_ticket_gift_and_claim_all_only_once(self):
        self.use_ticket_gift_fixture()
        self.lua.execute("""
            _UserService.UserEntities.Values={}
            assert(campaign:Register('TICKET_GIFT','ticket-gift').ok)
            assert(storedMail().mails['mail:campaign:ticket-gift']==nil)
            _MailCatalogLogic.MailTemplates.TICKET_GIFT.attachmentJson='{"items":{"appearance_token":99}}'
            now=now+2*86400000
            DateTime.UtcNow.Elapsed=now+_UtcSchedulePolicyLogic.UnixEpochOffsetMs
            finishLogin()
            assert(manager.RequestReady and mail:GetData().mails['mail:campaign:ticket-gift']~=nil)
            assertTicketWallet(4,5,6)
            local claim=_GeneralMailLogic:ClaimAll(owner,'all-gifts')
            assert(claim.ok and claim.claimedCount==2)
            assertTicketWallet(6,8,6)
            finishLogin()
            assert(_GeneralMailLogic:ClaimAll(owner,'all-gifts-again').claimedCount==0)
            assertTicketWallet(6,8,6)
        """)


if __name__ == "__main__":
    unittest.main(verbosity=2)
