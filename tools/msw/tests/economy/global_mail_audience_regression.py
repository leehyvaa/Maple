"""Global mail audience (existing/new accounts) and operator-written campaign content.

Authored campaign registration, audience resolution, delivery, mailbox save/reload,
claim and ledger grant run in Lua through the campaign revoke fixture. The operator
content builder and attachment catalog are the authored methods; storage, clock,
JSON and entities are the fixture's detached ports. No live DB is accessed.
"""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import campaign_revoke_regression as campaign_fixture


class GlobalMailAudienceRegression(unittest.TestCase):
    def setUp(self):
        self.fixture = campaign_fixture.CampaignRevokeRegression(methodName="runTest")
        self.fixture.setUp()
        self.h, self.lua = self.fixture.h, self.fixture.lua
        self.h.load_class("OperatorAccountFieldCatalogLogic", {"MailAttachment", "AssetPolicy",
            "MaxAssetsPerOperation", "ParseQuantity", "GetPolicy"})
        self.h.load_class("OperatorCompensationMailLogic", {"CleanMailText", "BuildGlobalCampaignSnapshot", "GetPolicy"})
        self.h.load_class("OperatorCommandLogic", {"ExecuteGlobalMail"})
        self.lua.execute("""
            _UserService.UserEntities.Values = {}
            -- Port of PlayerCoreDataComponent: only the account creation time is read.
            coreData = {createdAtUtcMs = now - 1000}
            components["script.PlayerCoreDataComponent"] = {GetData = function() return coreData end}
            _OperatorAccountFieldCatalogLogic.PolicyRules = {OPS_ASSET_SELECTION_MAX = 20,
                OPS_RECLAIM_CURRENCY_MAX = 1000000000000, OPS_RECLAIM_CRYSTAL_MAX = 1000000000, OPS_RECLAIM_ITEM_MAX = 1000000}
            _OperatorCompensationMailLogic.PolicyRules = {OPS_MAIL_RETENTION_DAYS = 30}
            _EquipmentCatalogLogic = {Get = function() return nil end}
            function row(id)
                for _, item in ipairs(campaign:LoadCampaignState().data.campaigns) do
                    if item.campaignId == id then return item end
                end
            end
            function reconcile() return campaign:ReconcileCampaigns(owner, campaign:LoadCampaignState().data) end
            function freshMailbox() mail:Hydrate(mail:BuildDefaultPayload()) end
            function delivered(id) return mail:GetData().mails['mail:campaign:' .. id] ~= nil end
            function custom(title, message, assets)
                return _HttpService:JSONEncode({title = title, message = message, assets = assets})
            end
        """)

    def test_existing_only_reaches_older_and_legacy_accounts_but_not_later_ones(self):
        self.lua.execute("""
            assert(campaign:RegisterWithOptions('TEST', 'existing', 'EXISTING', nil).ok)
            assert(row('existing').audience == 'EXISTING' and row('existing').createdAtUtcMs == now)
            assert(reconcile().complete and delivered('existing'))
            -- Accounts saved before createdAtUtcMs existed have no field and are existing accounts.
            freshMailbox() coreData = {initialized = true}
            assert(reconcile().complete and delivered('existing'))
            freshMailbox() coreData = {createdAtUtcMs = now + 1}
            local result = reconcile()
            assert(result.complete and not delivered('existing'), 'a later account received an existing-only campaign')
            assert(mail:GetData().delivered['campaign:existing'] == nil, 'a skipped audience must not burn the receipt')
        """)

    def test_new_only_reaches_later_accounts_and_skips_existing_ones(self):
        self.lua.execute("""
            assert(campaign:RegisterWithOptions('TEST', 'welcome', 'NEW', nil).ok)
            coreData = {createdAtUtcMs = now - 1}
            assert(reconcile().complete and not delivered('welcome'))
            coreData = {}
            assert(reconcile().complete and not delivered('welcome'), 'a legacy account counted as new')
            coreData = {createdAtUtcMs = now}
            assert(reconcile().complete and delivered('welcome'))
            local once = mail.PayloadJson
            assert(reconcile().complete and mail.PayloadJson == once, 'reconnect redelivered the campaign')
        """)

    def test_all_keeps_the_released_row_shape_and_both_groups_receive(self):
        self.lua.execute("""
            assert(campaign:RegisterWithOptions('TEST', 'everyone', 'ALL', nil).ok)
            assert(row('everyone').audience == nil, 'ALL must stay readable by the previous build')
            coreData = {createdAtUtcMs = now - 1}
            assert(reconcile().complete and delivered('everyone'))
            freshMailbox() coreData = {createdAtUtcMs = now + 1}
            assert(reconcile().complete and delivered('everyone'))
        """)

    def test_missing_core_retries_and_unknown_audience_fails_closed_without_breaking_the_registry(self):
        self.lua.execute("""
            assert(campaign:RegisterWithOptions('TEST', 'existing', 'EXISTING', nil).ok)
            coreData = nil
            local result = reconcile()
            assert(not result.complete and not delivered('existing'), 'unknown account age must retry, not guess')
            coreData = {createdAtUtcMs = 1}
            assert(reconcile().complete and delivered('existing'))
            -- A value from a newer build: skipped here, registry still loads and other campaigns still deliver.
            local state = _HttpService:JSONDecode(globalRaw)
            state.campaigns[#state.campaigns].audience = 'VIP_ONLY'
            table.insert(state.campaigns, {campaignId = 'plain', templateId = 'TEST', createdAtUtcMs = now, revoked = false})
            globalRaw = _HttpService:JSONEncode(state)
            freshMailbox()
            local loaded = campaign:LoadCampaignState()
            assert(loaded.ok, loaded.code)
            assert(reconcile().complete and not delivered('existing') and delivered('plain'))
            assert(campaign:RegisterWithOptions('TEST', 'bad', 'VIP_ONLY', nil).code == 'MAIL_AUDIENCE_INVALID')
            state.campaigns[1].audience = 7
            globalRaw = _HttpService:JSONEncode(state)
            assert(campaign:LoadCampaignState().code == 'MAIL_CAMPAIGN_SCHEMA_INVALID')
        """)

    def advance(self, ms):
        self.lua.execute(f"""
            now = now + {ms}
            DateTime.UtcNow.Elapsed = now + _UtcSchedulePolicyLogic.UnixEpochOffsetMs
        """)

    def test_ending_new_accounts_keeps_older_accounts_and_delivered_mail(self):
        self.lua.execute("""
            assert(campaign:Register('TEST', 'everyone').ok)
            coreData = {createdAtUtcMs = now - 1}
            assert(reconcile().complete and delivered('everyone'))
        """)
        self.advance(60000)
        self.lua.execute("""
            local before = globalRaw
            local activeBefore = campaign:CountActiveCampaigns(campaign:LoadCampaignState().data.campaigns)
            local ended = campaign:EndNewAccounts('everyone')
            assert(ended.ok and ended.code == 'OK', tostring(ended.code))
            local item = row('everyone')
            assert(item.newAccountsEndedAtUtcMs == now and item.audience == nil and not item.revoked)
            -- The end is one additive field: every released field keeps its value.
            local old = nil
            for _, campaignRow in ipairs(_HttpService:JSONDecode(before).campaigns) do
                if campaignRow.campaignId == 'everyone' then old = campaignRow end
            end
            for key, value in pairs(old) do
                if type(value) ~= 'table' then assert(item[key] == value, key) end
            end
            -- Already delivered mail stays, unclaimed and not revoked.
            assert(reconcile().complete and delivered('everyone'))
            local kept = mail:GetData().mails['mail:campaign:everyone']
            assert(not kept.revoked and not kept.claimed)
            -- An account created before the end that has not logged in yet still receives it.
            freshMailbox() coreData = {createdAtUtcMs = now - 1}
            assert(reconcile().complete and delivered('everyone'))
            -- Accounts saved before createdAtUtcMs existed are older accounts.
            freshMailbox() coreData = {initialized = true}
            assert(reconcile().complete and delivered('everyone'))
            freshMailbox() coreData = {createdAtUtcMs = now}
            local result = reconcile()
            assert(result.complete and not delivered('everyone'), 'an account created after the end received the campaign')
            assert(mail:GetData().delivered['campaign:everyone'] == nil, 'a skipped account must not burn the receipt')
            -- Unknown account age retries instead of guessing.
            freshMailbox() coreData = nil
            assert(not reconcile().complete and not delivered('everyone'))
            local writes = casCalls
            assert(campaign:EndNewAccounts('everyone').code == 'ALREADY_ENDED' and casCalls == writes)
            assert(campaign:EndNewAccounts('missing').code == 'MAIL_CAMPAIGN_NOT_FOUND')
            assert(campaign:CountActiveCampaigns(campaign:LoadCampaignState().data.campaigns) == activeBefore,
                'an ended campaign still delivers to older accounts and keeps its slot')
        """)

    def test_ending_a_new_only_campaign_closes_its_signup_window(self):
        self.lua.execute("""
            assert(campaign:RegisterWithOptions('TEST', 'welcome', 'NEW', nil).ok)
            registeredAt = now
        """)
        self.advance(60000)
        self.lua.execute("""
            assert(campaign:EndNewAccounts('welcome').ok)
            coreData = {createdAtUtcMs = registeredAt + 1}
            assert(reconcile().complete and delivered('welcome'), 'a signup inside the window lost its gift')
            freshMailbox() coreData = {createdAtUtcMs = now + 1}
            assert(reconcile().complete and not delivered('welcome'))
            freshMailbox() coreData = {createdAtUtcMs = registeredAt - 1}
            assert(reconcile().complete and not delivered('welcome'), 'an existing account received a new-only campaign')
        """)

    def test_revoked_campaign_cannot_be_ended_and_bad_end_fails_closed(self):
        self.lua.execute("""
            assert(campaign:Register('TEST', 'gone').ok)
            assert(campaign:Revoke('gone').ok)
            local writes = casCalls
            assert(campaign:EndNewAccounts('gone').code == 'MAIL_CAMPAIGN_REVOKED' and casCalls == writes)
            local state = _HttpService:JSONDecode(globalRaw)
            state.campaigns[1].newAccountsEndedAtUtcMs = 'soon'
            globalRaw = _HttpService:JSONEncode(state)
            assert(campaign:LoadCampaignState().code == 'MAIL_CAMPAIGN_SCHEMA_INVALID')
        """)

    def test_operator_written_tickets_are_frozen_paid_once_and_survive_reload(self):
        self.lua.execute("""
            local content = custom('  Appearance gift  ', 'Line one\\nLine <two>',
                {{kind = 'WALLET', id = 'appearance_token', quantity = '1'},
                 {kind = 'WALLET', id = 'scout_ticket_free', quantity = '3'}})
            local result = _OperatorCommandLogic:ExecuteGlobalMail({'mailglobal', 'OPERATOR_GLOBAL_CUSTOM', 'gift-1', 'EXISTING', content})
            assert(result.ok and result.code == 'OK', tostring(result.code))
            local snapshot = row('gift-1').templateSnapshot
            assert(snapshot.templateId == 'OPERATOR_GLOBAL_CUSTOM' and snapshot.title == 'Appearance gift')
            assert(snapshot.message == 'Line one\\nLine  two ' or snapshot.message == 'Line one\\nLine  two', snapshot.message)
            assert(snapshot.sender == 'mail.operator.sender' and snapshot.retentionDays == 30)
            -- Later catalog edits cannot reach operator-written content: there is no catalog row for it.
            _MailCatalogLogic.MailTemplates.TEST = nil
            assert(reconcile().complete and delivered('gift-1'))
            -- A released account that already holds both tickets and an unknown extension field.
            local saved = resources:CreateWorkingCopy()
            saved.wallet = {schemaVersion = 1, appearance_token = 4, scout_ticket_free = 5}
            saved.legacyExtension = {keep = 'existing-account'}
            resources:ReplaceData(saved)
            persisted.Resources = resources.PayloadJson
            local tokens, tickets = 4, 5
            local claim = _GeneralMailLogic:Claim(owner, 'mail:campaign:gift-1', 'claim-1')
            assert(claim.ok, tostring(claim.code))
            local wallet = resources:GetData().wallet
            assert(wallet.appearance_token == tokens + 1 and wallet.scout_ticket_free == tickets + 3,
                'wallet ' .. tostring(wallet.appearance_token) .. '/' .. tostring(wallet.scout_ticket_free))
            assert(resources:GetData().legacyExtension.keep == 'existing-account')
            assert(campaign:SaveOnlineMail(owner, 'AUDIENCE_RELOAD', 2))
            mail:Hydrate(persisted.GeneralMail)
            assert(_GeneralMailLogic:Claim(owner, 'mail:campaign:gift-1', 'claim-2').code == 'ALREADY_CLAIMED')
            assert(reconcile().complete)
            assert(resources:GetData().wallet.appearance_token == tokens + 1, 'reconnect paid the gift twice')
            local again = _OperatorCommandLogic:ExecuteGlobalMail({'mailglobal', 'OPERATOR_GLOBAL_CUSTOM', 'gift-1', 'EXISTING', content})
            assert(again.ok and again.code == 'ALREADY_REGISTERED')
        """)

    def test_operator_content_is_rejected_before_any_registry_write(self):
        self.lua.execute("""
            local before, calls = globalRaw, casCalls
            local item = {{kind = 'WALLET', id = 'appearance_token', quantity = '1'}}
            for _, case in ipairs({
                {'OPERATOR_GLOBAL_CUSTOM', 'ALL', custom('   ', '', item), 'MAIL_CONTENT_INVALID'},
                {'OPERATOR_GLOBAL_CUSTOM', 'ALL', custom(string.rep('a', 161), '', item), 'MAIL_CONTENT_INVALID'},
                {'OPERATOR_GLOBAL_CUSTOM', 'ALL', custom('t', string.rep('b', 1201), item), 'MAIL_CONTENT_INVALID'},
                {'OPERATOR_GLOBAL_CUSTOM', 'ALL', 'not json', 'MAIL_CONTENT_INVALID'},
                {'OPERATOR_GLOBAL_CUSTOM', 'ALL', custom('t', '', {}), 'ARGUMENT_INVALID'},
                {'OPERATOR_GLOBAL_CUSTOM', 'ALL', custom('t', '', {{kind = 'ENERGY', id = 'energy', quantity = '5'}}), 'MAIL_ATTACHMENT_ITEM_INVALID'},
                {'OPERATOR_GLOBAL_CUSTOM', 'ALL', custom('t', '', {{kind = 'WALLET', id = 'appearance_token', quantity = '0'}}), 'ARGUMENT_INVALID'},
                {'TEST', 'ALL', custom('t', '', item), 'MAIL_CAMPAIGN_INVALID'},
                {'OPERATOR_GLOBAL_CUSTOM', 'SOME', custom('t', '', item), 'MAIL_AUDIENCE_INVALID'},
            }) do
                local result = _OperatorCommandLogic:ExecuteGlobalMail({'mailglobal', case[1], 'rejected', case[2], case[3]})
                assert(not result.ok and result.code == case[4], tostring(result.code) .. ' expected ' .. case[4])
            end
            assert(globalRaw == before and casCalls == calls)
            -- A frozen snapshot must name the same template id as the row that carries it.
            local snapshot = {schemaVersion = 1, templateId = 'OTHER', title = 't', message = '', sender = 's',
                retentionDays = 7, attachmentJson = '{}'}
            assert(campaign:RegisterWithOptions('OPERATOR_GLOBAL_CUSTOM', 'mismatch', 'ALL', snapshot).code == 'MAIL_CAMPAIGN_INVALID')
            -- The legacy two-argument form still freezes the catalog template for every account.
            assert(_OperatorCommandLogic:ExecuteGlobalMail({'mailglobal', 'TEST', 'legacy'}).ok)
            assert(row('legacy').audience == nil and row('legacy').templateSnapshot.title == 'Campaign')
        """)


if __name__ == "__main__":
    unittest.main()
