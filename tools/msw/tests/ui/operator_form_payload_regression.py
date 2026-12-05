"""Preserve typed operator fields through the authored UI/RPC/command boundary.

The command catalog, request decoder, UI draft, authorization dispatch and
restriction/case handlers are real mLua. Native UI, RPC transport, clock, audit
storage, shared storage and announcement publication are explicit host ports.
No Maker session, live account, real announcement or external service is used.
"""
import csv
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness
sys.path.insert(0, str(ROOT / 'tools/msw/tests'))
from native_localization_test_support import install_native_localization


class OperatorFormPayloadTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        for name in ("OperatorCommandLogic", "OperatorCatalogLogic",
                     "MasterDataValueLogic", "OperatorRestrictionLogic", "OperatorOperationPresenterLogic",
                     "OperatorInspectionPolicyLogic", "OperatorCaseManagementLogic"):
            self.h.load_class(name)
        self.h.load_class("OperatorWorkspaceUILogic", {
            "OnAction", "BeginNotice", "BeginRestriction", "Input", "SetInput",
            "ReviewDraft", "ClearApproval", "ResetDraft", "SubmitForm", "SetFieldLabels", "SetEnabled",
            "GetPolicy", "ShowArchiveResult", "ShowOperationControls", "RefreshResult",
        })
        self.h.load_class("OperationsAdminUILogic", {"BuildCommandDraft", "PrepareApply", "ConfirmApply",
            "ReviewCommand", "PrepareDelete", "FindMailTemplate", "GetPolicy", "PrepareEndNew"})
        self.h.load_class("LiveOpsRuntimeCatalogSupportLogic", {"UpsertAnnouncement"})
        self.h.load_class("OperatorWorkspaceViewSupportLogic")
        self.h.load_class("GlobalMailComposeUILogic")
        # Request wait owners are separate logics since live4; SubmitForm and the read tabs go through them.
        for name in ("UIRequestWaitLogic", "OperatorReadWaitLogic", "OperatorCommandWaitLogic"):
            self.h.load_class(name)
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs/CommandDefinitionData.csv").open(
                encoding="utf-8-sig", newline="") as stream:
            self.lua.globals().commandRows = self.lua.table_from(
                list(csv.DictReader(stream)), recursive=True)
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs/LocaleOperationsData.csv").open(
                encoding="utf-8-sig", newline="") as stream:
            self.lua.globals().localeCopies = self.lua.table_from({r["Key"]: r["ko"] for r in csv.DictReader(stream)})
        self.lua.execute(r'''
            _DataService = { GetTable = function(_, name)
                assert(name == "CommandDefinitionData")
                return { GetRowCount = function() return #commandRows end,
                    GetCell = function(_, index, field) return commandRows[index][field] end }
            end }
            allowed, featureEnabled, auditOK, published = true, true, true, true
            deniedCapabilities, auditEvents, announcements, campaigns = {}, {}, {}, {}
            mutationAuth, writeFailure, writes = "OK", false, 0
            _UtilLogic.ElapsedSeconds = 0
            _UtcSchedulePolicyLogic.NowUtcMs = function() return 1000000 end
            Environment.IsPublishedPlay = function() return published end
            Environment.IsMakerPlay = function() return not published end
            _OperationalFlagLogic.IsFeatureEnabled = function() return featureEnabled end
            _OperatorAuthorizationLogic = {
                IsAuthorized = function() return allowed end,
                HasCapability = function(_, user, cap)
                    assert(user == "operator")
                    return allowed and not deniedCapabilities[cap]
                end,
                ResolveCapability = function(_, user, cap)
                    local capabilities={}
                    for _, row in ipairs(commandRows) do capabilities[row.requiredCapability]=not deniedCapabilities[row.requiredCapability] end
                    return {ok=allowed and not deniedCapabilities[cap],code='FORBIDDEN',entry={capabilities=capabilities}}
                end,
            }
            _OperatorAuditStorageLogic = { Record = function(_, user, action, target)
                table.insert(auditEvents, { action = action, target = target })
                return { ok = auditOK, recordId = "audit-" .. #auditEvents }
            end }
            _GMMessagePublishLogic = { PublishToAll = function(_, source, message, seconds)
                assert(source == "OPERATOR" and seconds == 8)
                table.insert(announcements, message)
            end }
            _GlobalMailCampaignLogic = { Register = function(_, template, campaign)
                table.insert(campaigns, { template = template, campaign = campaign })
                return { ok = true, code = "OK" }
            end }
            _LiveOpsRuntimeCatalogSupportLogic.MutateOverride = function(_, storageName, kind, id, row, remove)
                assert(kind == "announcements" and not remove)
                scheduleResult = { id = id, first = row.startUtcMs, last = row.endUtcMs,
                    priority = row.priority, interval = row.intervalSeconds, seconds = row.showSeconds, message = row.message }
                return { ok = true, code = "OK" }
            end
            stored = { ["policies:v1"] = _HttpService:JSONEncode({ schemaVersion = 1, profiles = {} }) }
            _SharedStorageLogic = {
                Get = function(_, name, key) return { ok = true, value = stored[key] or "" } end,
                CompareAndSwap = function(_, name, key, previous, raw)
                    if writeFailure then return { ok = false, code = "CAS_FAILED" } end
                    assert(stored[key] == previous, "stale write was not rejected")
                    stored[key] = raw; writes = writes + 1
                    return { ok = true, code = "OK" }
                end,
            }
            command = _OperatorCommandLogic
            command:OnBeginPlay()
            assert(_OperatorCatalogLogic:EnsureLoaded(), "actual command CSV failed to load")
            bridge = {
                EncodeJsonSafe = function(_, value) return _HttpService:JSONEncode(value) end,
                SendTrackedResult = function(_, action, ok, code, message, raw, version, id, user)
                    assert(action == "ExecuteOperatorForm" and user == "operator")
                    response = { ok = ok, code = code, id = id,
                        result = raw ~= "" and _HttpService:JSONDecode(raw) or {} }
                end,
            }
            _GameRequestBridgeSupportLogic.AuthorizeMutation = function(_, b, user, id)
                assert(b == bridge and user == "operator" and id ~= "")
                return mutationAuth
            end
            _GameRequestBridgeFeatureLogic.RequestExecuteOperatorForm = function(_, b, raw, id)
                _GameRequestBridgeOperatorLogic:ExecuteForm(b, "operator", raw, id)
                workspace._T.formRequest = "" -- this synchronous transport delivered its response above
            end
            _OperatorPlayerManagementUILogic = {
                _T = {}, CommitRequestId = "", PreviewRequestId = "",
                Bridge = function() return bridge end,
                -- Port of the authored pending query RenderDraftActions calls since 1cc6a43c.
                IsCommitPending = function(self) return self.CommitRequestId ~= "" end,
            }
            workspace, controls = _OperatorWorkspaceUILogic, {}
            _OperatorWorkspaceViewSupportLogic.Bridge = function() return bridge end
            workspace.Bridge = function() return bridge end
            workspace.ProfileCode = "PROFILE01"
            local function control(path)
                if controls[path] == nil then
                    controls[path] = { Enable = true, TextGUIRendererComponent = { Text = "" },
                        TextGUIRendererInputComponent = { Text = "" } }
                end
                return controls[path]
            end
            workspace.Control = function(_, path) return control(path) end
            local WINDOW = "/ui/OperationsAdminUI/ScreenRoot/SafeArea/Window/"
            _EntityService = _EntityService or {}
            _EntityService.GetEntityByPath = function(_, full)
                if string.sub(full, 1, #WINDOW) == WINDOW then return control(string.sub(full, #WINDOW + 1)) end
                return control(full)
            end
            workspace.SetText = function() end
            workspace.Show = function() end
            workspace.NavigatePage = function(self, page) self.PageId = page end
            function submit_notice(message)
                workspace:OnAction("PageHost/ToolsPage/NoticeNow")
                _OperatorWorkspaceViewSupportLogic:SetInput("PageHost/ActionPage/Reason", message)
                workspace:OnAction("PageHost/ActionPage/ReviewButton")
            end
            function submit_restriction(reason)
                workspace:OnAction("PageHost/ToolsPage/Restrict")
                _OperatorWorkspaceViewSupportLogic:SetInput("PageHost/ActionPage/CaseId", "MARKET")
                _OperatorWorkspaceViewSupportLogic:SetInput("PageHost/ActionPage/Reason", reason)
                workspace:OnAction("PageHost/ActionPage/ReviewButton")
            end
            admin, fields = _OperationsAdminUILogic, {}
            admin.Copy = function(_, key) return key end
            admin.Control = workspace.Control
            admin.Field = function(_, index)
                fields[index] = fields[index] or { Text = "" }
                return fields[index]
            end
            admin.ParseDate = function(_, value) return tonumber(value) or -1 end
            admin.StatusText = { Text = "" }
            admin.ConfirmPopup = { Enable = false, UITransformComponent = {} }
            controls["ConfirmPopup/Message"] = { TextGUIRendererComponent = { Text = "" } }
            _UILogic = { SetSiblingIndex = function() end }
            admin.KeyInput = admin:Field(0)
            admin.ValueInput = admin:Field(1)
            function configure_admin(tab, values, labels)
                admin.CurrentTab = tab
                admin.FieldLabels = labels
                admin.SelectedIndex = 0
                admin.PendingPlayerCommit = false
                admin.PendingCommand = ""
                admin.PendingFormAction = ""
                admin.ConfirmPopup.Enable = false
                for i, value in ipairs(values) do admin:Field(i-1).Text = value end
            end
        ''')

        install_native_localization(self.h)

    def test_restored_notice_editor_preserves_priority_interval_duration_and_literal_text(self):
        self.lua.execute(r'''
            configure_admin("MESSAGE", { "notice-1", "1000", "9000", "900", "8", "10", '보상 "두 개" | 확인' },
                { "message_id", "start", "end", "interval", "duration", "priority", "message_text" })
            admin:PrepareApply()
            assert(admin.ConfirmPopup.Enable and scheduleResult == nil, "review executed a mutation")
            assert(admin.PendingFormFields.schedule == '1000|9000|900|8|10|보상 "두 개" | 확인')
            admin:Field(3).Text = "changed after review"
            admin:ConfirmApply()
            assert(response.ok and scheduleResult.priority == 10 and scheduleResult.interval == 900 and scheduleResult.seconds == 8)
            assert(scheduleResult.message == '보상 "두 개" | 확인')
            local audits = #auditEvents
            admin:ConfirmApply()
            assert(#auditEvents == audits, "confirmation submitted twice")
        ''')

    def test_admin_wire_payload_preserves_reward_amount_for_review(self):
        self.h.load_class("GameRequestBridgeOperatorLogic", {"EncodeAdminArray"})
        self.lua.execute(r'''
            local attachment = '{"items":{"gold":1000}}'
            local raw = _GameRequestBridgeOperatorLogic:EncodeAdminArray("mailTemplates", {
                { templateId = "welcome", title = "지원", attachmentJson = attachment, retentionDays = 30 } })
            local decoded = _HttpService:JSONDecode(raw)
            assert(decoded[1].attachmentJson == attachment)
            local summary = _OperatorOperationPresenterLogic:MailAttachments(decoded[1].attachmentJson)
            assert(summary:find("1000"), "review silently dropped the actual reward")
        ''')

    def test_restored_mail_editor_uses_selected_template_and_campaign_as_separate_fields(self):
        self.lua.execute(r'''
            admin.AdminSnapshot = { mailTemplates = { { templateId = "welcome", title = "환영 우편" } } }
            configure_admin("MAIL", { "campaign-2026", "welcome" }, { "campaign_id", "template_id" })
            local compose = _GlobalMailComposeUILogic
            compose:Reset()
            -- No recipient box checked: nothing is reviewed or sent.
            admin:PrepareApply()
            assert(not admin.ConfirmPopup.Enable and admin.PendingFormAction == "" and #campaigns == 0)
            -- Both boxes are the released every-account campaign.
            compose:ToggleAudience("EXISTING") compose:ToggleAudience("NEW")
            admin:PrepareApply()
            assert(admin.ConfirmPopup.Enable and #campaigns == 0)
            assert(admin.PendingFormFields.audience == "ALL" and admin.PendingFormFields.contentJson == nil)
            admin:ConfirmApply()
            assert(response.ok and #campaigns == 1)
            assert(campaigns[1].template == "welcome" and campaigns[1].campaign == "campaign-2026")
            configure_admin("MAIL", { "campaign-2", "missing" }, { "campaign_id", "template_id" })
            admin:PrepareApply(); admin:ConfirmApply()
            assert(#campaigns == 1 and not admin.ConfirmPopup.Enable)
        ''')

    def test_hand_written_global_mail_sends_title_body_items_and_existing_only_audience(self):
        self.lua.execute(r'''
            local registered, built = {}, {}
            _GlobalMailCampaignLogic.RegisterWithOptions = function(_, template, campaign, audience, snapshot)
                table.insert(registered, { template = template, campaign = campaign, audience = audience })
                return { ok = true, code = "OK" }
            end
            _OperatorCompensationMailLogic = { BuildGlobalCampaignSnapshot = function(_, template, content)
                built = _HttpService:JSONDecode(content)
                return { ok = true, snapshot = {} }
            end }
            admin.AdminSnapshot = { mailTemplates = {} }
            configure_admin("MAIL", { "ticket-gift", "" }, { "campaign_id", "template_id" })
            local compose = _GlobalMailComposeUILogic
            compose:Reset()
            compose.Editing = true
            compose:ToggleAudience("EXISTING")
            _OperatorWorkspaceViewSupportLogic:SetInput("Content/Editor/MailCompose/Custom/TitleInput", '외형 변경권 "선물"')
            _OperatorWorkspaceViewSupportLogic:SetInput("Content/Editor/MailCompose/Custom/MessageInput", "첫 줄\n둘째 줄")
            -- Without items the review is refused before any request.
            admin:PrepareApply()
            assert(not admin.ConfirmPopup.Enable and #registered == 0)
            compose:AddAsset("WALLET", "appearance_token", 1, "외형 변경권")
            compose:AddAsset("WALLET", "scout_ticket_free", 2, "무료 스카우트권")
            compose:AddAsset("WALLET", "scout_ticket_free", 3, "무료 스카우트권")
            admin:PrepareApply()
            assert(admin.ConfirmPopup.Enable and admin.PendingFormFields.templateId == "OPERATOR_GLOBAL_CUSTOM")
            assert(admin.PendingFormFields.audience == "EXISTING")
            admin:ConfirmApply()
            assert(response.ok, tostring(response.code))
            assert(#registered == 1 and registered[1].campaign == "ticket-gift" and registered[1].audience == "EXISTING")
            assert(built.title == '외형 변경권 "선물"' and built.message == "첫 줄\n둘째 줄")
            assert(#built.assets == 2 and built.assets[2].id == "scout_ticket_free" and built.assets[2].quantity == "3",
                "re-picking an item must replace its quantity")
        ''')

    def test_end_new_reviews_the_selected_active_campaign_and_sends_only_its_id(self):
        self.lua.execute(r'''
            local ended = {}
            _GlobalMailCampaignLogic.EndNewAccounts = function(_, campaign)
                table.insert(ended, campaign)
                return { ok = true, code = "OK" }
            end
            configure_admin("MAIL", { "", "" }, { "campaign_id", "template_id" })
            admin.GridRows = { { key = "spring", revoked = false, ended = false },
                { key = "closed", revoked = false, ended = true }, { key = "gone", revoked = true } }
            -- Ended and revoked rows cannot be reviewed again; nothing is sent.
            for _, index in ipairs({ 2, 3 }) do
                admin.SelectedIndex = index
                admin:PrepareEndNew()
                assert(not admin.ConfirmPopup.Enable and admin.PendingFormAction == "")
            end
            admin.SelectedIndex = 1
            admin:PrepareEndNew()
            assert(admin.ConfirmPopup.Enable and admin.PendingFormAction == "mailendnew")
            assert(admin.PendingFormFields.campaignId == "spring")
            admin:ConfirmApply()
            assert(response.ok, tostring(response.code))
            assert(#ended == 1 and ended[1] == "spring")
        ''')

    def test_invalid_schedule_stays_in_editor_without_mutation(self):
        self.lua.execute(r'''
            configure_admin("MESSAGE", { "notice-1", "9000", "1000", "900", "8", "10", "message" },
                { "message_id", "start", "end", "interval", "duration", "priority", "message_text" })
            admin:PrepareApply(); admin:ConfirmApply()
            assert(not admin.ConfirmPopup.Enable and scheduleResult == nil and #auditEvents == 0)
        ''')

    def test_ui_notice_preserves_quotes_spaces_and_unicode_through_actual_rpc(self):
        self.lua.execute(r'''
            local text = '보상 "상자 두 개"를 우편에서 받아 주세요.'
            submit_notice(text)
            assert(response.ok, "notice form rejected: " .. response.code)
            assert(#announcements == 1 and announcements[1] == text, "notice text changed")
            assert(auditEvents[1].action == "COMMAND_ATTEMPT")
            assert(auditEvents[2].action == "COMMAND_RESULT")
        ''')

    def test_ui_notice_preserves_an_unpaired_quote_as_literal_text(self):
        self.lua.execute(r'''
            local text = 'The character " is part of this notice.'
            submit_notice(text)
            assert(response.ok and announcements[1] == text, "literal quote became command syntax")
        ''')

    def test_ui_restriction_preserves_free_text_reason_in_durable_policy(self):
        self.lua.execute(r'''
            local reason = '문의 CASE-123 확인 후 "시장" 거래 제한'
            submit_restriction(reason)
            assert(response.ok, "restriction form rejected: " .. response.code)
            local rule = _HttpService:JSONDecode(stored["policies:v1"]).profiles.PROFILE01.rules.MARKET
            assert(rule.reason == reason and rule.untilUtcMs == 1000000 + 24 * 3600000)
            assert(writes == 1)
        ''')

    def test_missing_template_does_not_take_tokens_from_campaign_field(self):
        self.lua.execute(r'''
            local result = command:ExecuteStructured("operator", { actionId = "mailglobal",
                fields = { templateId = "", campaignId = "other-template campaign-123" } })
            assert(not result.ok and result.code == "ARGUMENT_INVALID", "missing template was accepted")
            assert(#campaigns == 0, "a different template was registered from campaign text")
        ''')

    def test_global_mail_audience_and_written_content_reach_registration_as_fields(self):
        self.lua.execute(r'''
            local options, built = {}, {}
            _GlobalMailCampaignLogic.RegisterWithOptions = function(_, template, campaign, audience, snapshot)
                table.insert(options, { template = template, campaign = campaign, audience = audience, snapshot = snapshot })
                return { ok = true, code = "OK" }
            end
            _OperatorCompensationMailLogic = { BuildGlobalCampaignSnapshot = function(_, template, content)
                table.insert(built, content)
                return { ok = true, snapshot = { templateId = template } }
            end }
            -- Spaces, quotes and a line break stay inside one field; the console tokenizer never sees them.
            local content = '{"title":"Gift \"A\"","message":"one\ntwo","assets":[]}'
            local written = command:ExecuteStructured("operator", { actionId = "mailglobal", fields = {
                templateId = "OPERATOR_GLOBAL_CUSTOM", campaignId = "gift-1", audience = "EXISTING", contentJson = content } })
            assert(written.ok, tostring(written.code))
            assert(#options == 1 and options[1].audience == "EXISTING" and options[1].snapshot.templateId == "OPERATOR_GLOBAL_CUSTOM")
            assert(built[1] == content, "content changed between the form and the snapshot builder")
            local template = command:ExecuteStructured("operator", { actionId = "mailglobal", fields = {
                templateId = "TEMPLATE", campaignId = "new-only", audience = "NEW" } })
            assert(template.ok and options[2].audience == "NEW" and options[2].snapshot == nil and #built == 1)
            -- Both boxes (ALL) without content keeps the released two-argument registration.
            assert(command:ExecuteStructured("operator", { actionId = "mailglobal", fields = {
                templateId = "TEMPLATE", campaignId = "everyone", audience = "ALL" } }).ok)
            assert(#campaigns == 1 and campaigns[1].campaign == "everyone" and #options == 2)
            local audit = auditEvents[#auditEvents - 1].target
            assert(string.find(audit, "mailglobal:TEMPLATE", 1, true) ~= nil)
            assert(string.find(auditEvents[1].target, "gift-1:EXISTING", 1, true) ~= nil, auditEvents[1].target)
        ''')

    def test_case_update_passes_the_value_without_erasing_resolution(self):
        self.lua.execute(r'''
            stored["case:case-test-1234"] = _HttpService:JSONEncode({ schemaVersion = 1,
                id = "case-test-1234", revision = 1, status = "OPEN", resolution = "prior finding",
                history = {}, omittedHistory = 0 })
            local result = command:ExecuteStructured("operator", { actionId = "opscase",
                fields = { verb = "update", arg1 = "case-test-1234", arg2 = "1",
                    arg3 = "resolution", arg4 = 'verified "mail delivery" fix' } })
            assert(result.ok, result.code)
            local case = _HttpService:JSONDecode(stored["case:case-test-1234"])
            assert(case.resolution == 'verified "mail delivery" fix', "resolution value was lost")
            assert(case.revision == 2 and case.history[1].previous == "prior finding")
        ''')

    def test_scheduled_announcement_preserves_message_quotes(self):
        self.lua.execute(r'''
            local result = command:ExecuteStructured("operator", { actionId = "messageupsert",
                fields = { messageId = "scheduled-123", schedule = '1000|2000|1|60|8|Use "reward box" now' } })
            assert(result.ok, result.code)
            assert(scheduleResult.message == 'Use "reward box" now')
            assert(scheduleResult.first == 1000 and scheduleResult.last == 2000)
        ''')

    def test_non_table_fields_are_rejected_without_exception_or_side_effect(self):
        self.lua.execute(r'''
            for _, fields in ipairs({ 7, true, "not-an-object" }) do
                local ok, result = pcall(function()
                    return command:ExecuteStructured("operator", { actionId = "notice", fields = fields })
                end)
                assert(ok and not result.ok and result.code == "ARGUMENT_INVALID", "malformed fields escaped validation")
            end
            assert(#announcements == 0 and writes == 0)
        ''')

    def test_composite_field_values_are_not_published_as_lua_object_strings(self):
        self.lua.execute(r'''
            for _, value in ipairs({{}, {message='nested'}, {'array'}}) do
                local result=command:ExecuteStructured('operator',{actionId='notice',fields={message=value}})
                assert(not result.ok and result.code=='ARGUMENT_INVALID', 'composite notice field became published object text')
            end
            assert(#announcements==0 and #auditEvents==0)
        ''')

    def test_console_empty_quoted_argument_preserves_position_and_is_rejected(self):
        self.lua.execute(r'''
            local tokens=command:Tokenize('notice "" "unintended replacement"')
            assert(#tokens==3 and tokens[2]=='' and tokens[3]=='unintended replacement', 'empty quoted argument was silently discarded')
            published=false
            assert(command:ExecuteForUser('operator','notice "" "unintended replacement"').code=='ARGUMENT_INVALID')
            assert(#announcements==0)
        ''')

    def test_maker_tools_cannot_be_forged_in_non_maker_non_published_play(self):
        self.lua.execute(r'''
            published=false; Environment.IsMakerPlay=function()return false end
            local effects=0
            for _, id in ipairs({'INTRO_REPLAY','INVASION_NEXT','LEAGUE_TICKET_RECHARGE','RELOAD_FEATURE_CATALOG'}) do
                command.ServerHandlers[id]=function()effects=effects+1; return {ok=true,code='OK'}end
            end
            for _, action in ipairs({'intro','invasion','leagueticket','reloadcatalog'}) do
                local result=command:ExecuteStructured('operator',{actionId=action})
                assert(not result.ok and result.code=='MAKER_COMMAND_FORBIDDEN', 'Maker-only tool ran outside Maker')
            end
            assert(effects==0)
            for _, row in ipairs(command:GetCandidateRows('operator','')) do
                assert(row.keyword~='intro' and row.keyword~='invasion'
                    and row.keyword~='leagueticket' and row.keyword~='reloadcatalog', 'Maker-only metadata leaked outside Maker')
            end
            Environment.IsMakerPlay=function()return true end
            assert(command:ExecuteStructured('operator',{actionId='intro'}).ok)
            assert(effects==1)
        ''')

    def test_maker_tool_leaf_methods_also_enforce_the_environment(self):
        self.lua.execute(r'''
            published=false; Environment.IsMakerPlay=function()return false end
            for _, method in ipairs({'ExecuteIntroReplay','ExecuteLeagueTicketRecharge','ExecuteInvasionNext'}) do
                local result=command[method](command,nil,{})
                assert(result.code=='MAKER_COMMAND_FORBIDDEN', 'leaf execution bypassed the Maker guard')
            end
            Environment.IsMakerPlay=function()return true end
            assert(command:ExecuteIntroReplay(nil).code=='OWNER_NOT_FOUND')
        ''')

    def test_empty_required_fields_are_not_executed(self):
        self.lua.execute(r'''
            for _, request in ipairs({
                { actionId = "notice", fields = { message = "" } },
                { actionId = "mailglobal", fields = { templateId = "template", campaignId = "" } },
                { actionId = "flag", fields = { flagId = "", value = "true" } },
            }) do
                local result = command:ExecuteStructured("operator", request)
                assert(not result.ok and result.code == "ARGUMENT_INVALID")
            end
            assert(#announcements == 0 and #campaigns == 0)
        ''')

    def test_optional_read_and_help_arguments_remain_optional(self):
        self.lua.execute(r'''
            local read = command:ExecuteStructured("operator", { actionId = "opsrestrict",
                fields = { profileCode = "PROFILE01" } })
            assert(read.ok and read.report.revision == 0, read.code)
            local help = command:ExecuteStructured("operator", { actionId = "opscase" })
            assert(help.ok and #help.report.commands == 4, help.code)
            assert(writes == 0)
        ''')

    def test_shared_authorization_feature_and_audit_gates_still_block_execution(self):
        self.lua.execute(r'''
            local request = { actionId = "notice", fields = { message = 'test "literal" notice' } }
            allowed = false
            assert(command:ExecuteStructured("operator", request).code == "FORBIDDEN")
            allowed = true; deniedCapabilities.LIVEOPS_MESSAGE_WRITE = true
            assert(command:ExecuteStructured("operator", request).code == "CAPABILITY_FORBIDDEN")
            deniedCapabilities = {}; featureEnabled = false
            assert(command:ExecuteStructured("operator", request).code == "FEATURE_DISABLED")
            featureEnabled = true; auditOK = false
            assert(command:ExecuteStructured("operator", request).code == "AUDIT_UNAVAILABLE")
            assert(#announcements == 0)
        ''')

    def test_published_maker_command_and_unknown_action_remain_blocked(self):
        self.lua.execute(r'''
            assert(command:ExecuteStructured("operator", { actionId = "intro" }).code == "PUBLISHED_COMMAND_FORBIDDEN")
            -- 2026-10-10: the tutorial reset tool was retired; operator account reset (TUTORIAL scope) replaces it.
            assert(command:ExecuteStructured("operator", { actionId = "tutorialreset" }).code == "COMMAND_NOT_ALLOWED")
            assert(command:ExecuteStructured("operator", { actionId = "not-allowed" }).code == "COMMAND_NOT_ALLOWED")
            assert(command:ExecuteStructured("operator", { actionId = 'notice other', fields = {} }).code == "COMMAND_NOT_ALLOWED")
            assert(writes == 0 and #announcements == 0)
        ''')

    def test_bulk_archive_button_uses_the_published_form_path_with_server_policy_limit(self):
        # 2026-10-10: the tools-page bulk export left the Maker-only console; live operators start it here.
        self.lua.execute(r'''
            calls = {}
            command.GetPolicy = function() return { OPS_SCAN_LIMIT_MAX = 1000 } end
            command.ServerHandlers.ACCOUNT_DIRECTORY = function(tokens, user)
                assert(user == "operator")
                table.insert(calls, table.concat(tokens, " "))
                return { ok = true, code = "OK", report = { kind = "DE_ACCOUNT_SCAN", status = "READY", scanId = "scan-1" } }
            end
            workspace.PageId = "TOOLS"
            workspace:OnAction("PageHost/ToolsPage/Tests")
            assert(response.ok, response.code)
            assert(calls[1] == "accounts archive 1000", calls[1])
            local function run(fields) return command:ExecuteStructured("operator", { actionId = "accountarchive", fields = fields }) end
            assert(run({ verb = "status" }).ok and calls[2] == "accounts scan-status")
            assert(run({ verb = "more", scanId = "scan-1" }).ok and calls[3] == "accounts scan-more scan-1 1000")
            assert(run({ verb = "start", scanId = "scan-1" }).ok and calls[4] == "accounts archive 1000 scan-1")
            assert(run({ verb = "more" }).code == "ARGUMENT_INVALID")
            assert(run({ verb = "archive" }).code == "ARGUMENT_INVALID")
            assert(run({ verb = "status", storeLimit = 5000 }).ok and calls[5] == "accounts scan-status")
            assert(run({ verb = "skip", scanId = "scan-1", scanned = 7 }).ok and calls[6] == "accounts scan-skip scan-1 7")
            assert(run({ verb = "skip", scanId = "scan-1", scanned = 1.5 }).code == "ARGUMENT_INVALID")
            assert(run({ verb = "skip", scanId = "scan-1" }).code == "ARGUMENT_INVALID")
            assert(run({ verb = "skip", scanned = 7 }).code == "ARGUMENT_INVALID")
            assert(#calls == 6, "an invalid archive form reached the explorer")
            for _, line in ipairs(calls) do assert(not string.find(line, "5000"), "a client number reached the scan limit") end
        ''')

    def test_archive_result_keeps_the_job_actions_through_a_transient_refusal(self):
        self.lua.execute(r'''
            local function report(status) return { kind = "DE_ACCOUNT_SCAN", status = status, scanId = "scan-1",
                scanned = 3, exported = 2, failed = 1, limit = 1000 } end
            workspace._T = workspace._T or {}
            workspace:ShowArchiveResult({ report = report("PAUSED") }, true, "OK")
            assert(controls["PageHost/ResultPage/StatusButton"].Enable == true)
            assert(controls["PageHost/ResultPage/BulkRun"].Enable == true and workspace._T.archiveNext.verb == "start"
                and workspace._T.archiveNext.scanId == "scan-1")
            workspace._T.archiveResult = false -- Show() clears it when the next request opens the page
            workspace:ShowArchiveResult(nil, false, "EXPLORER_STORAGE_COOLDOWN")
            assert(controls["PageHost/ResultPage/BulkRun"].Enable == true, "a cooldown stranded the retry action")
            assert(controls["PageHost/ResultPage/StatusButton"].Enable == true)
            workspace:ShowArchiveResult({ report = report("LIMIT_REACHED") }, true, "OK")
            assert(workspace._T.archiveNext.verb == "more")
            workspace:ShowArchiveResult({ report = report("COMPLETE") }, true, "OK")
            assert(controls["PageHost/ResultPage/BulkRun"].Enable == false and workspace._T.archiveNext == nil)
            workspace:ShowArchiveResult(nil, false, "TRANSPORT_DISABLED")
            assert(controls["PageHost/ResultPage/StatusButton"].Enable == false and controls["PageHost/ResultPage/BulkRun"].Enable == false)
        ''')

    def test_paused_read_failure_offers_a_skip_and_an_unfinished_job_keeps_its_actions(self):
        self.lua.execute(r'''
            workspace._T = workspace._T or {}
            local paused = { kind = "DE_ACCOUNT_SCAN", status = "PAUSED", scanId = "scan-1", scanned = 4,
                exported = 3, failed = 0, limit = 1000, pendingReadFailure = "profile-x" }
            workspace:ShowArchiveResult({ report = paused }, false, "ARCHIVE_UNFINISHED")
            assert(controls["PageHost/ResultPage/BulkRun"].Enable == true and workspace._T.archiveNext.verb == "start")
            assert(controls["PageHost/ResultPage/BulkPause"].Enable == true, "a repeatable read failure had no way past it")
            assert(workspace._T.archiveSkip.scanId == "scan-1" and workspace._T.archiveSkip.scanned == 4)
            local submitted = nil
            local submit = workspace.SubmitForm
            workspace.SubmitForm = function(self, actionId, fields) submitted = { actionId = actionId, fields = fields } end
            workspace:OnAction("PageHost/ResultPage/BulkPause")
            workspace.SubmitForm = submit
            assert(submitted.actionId == "accountarchive" and submitted.fields.verb == "skip"
                and submitted.fields.scanId == "scan-1" and submitted.fields.scanned == 4)
            paused.pendingReadFailure = nil
            workspace:ShowArchiveResult({ report = paused }, true, "OK")
            assert(controls["PageHost/ResultPage/BulkPause"].Enable == false and workspace._T.archiveSkip == nil,
                "a pause without a failed read must not offer a skip")
            -- A running job offers no action until the server reports it stalled; then [Retry] restarts it under its ID.
            local running = { kind = "DE_ACCOUNT_SCAN", status = "READY", scanId = "scan-2", scanned = 9, exported = 9,
                failed = 0, limit = 1000, lastFailure = { code = "ACCOUNT_LIST_FAILED" } }
            workspace:ShowArchiveResult({ report = running }, true, "OK")
            assert(controls["PageHost/ResultPage/BulkRun"].Enable == false and workspace._T.archiveNext == nil)
            running.stalled = true
            workspace:ShowArchiveResult({ report = running }, true, "OK")
            assert(controls["PageHost/ResultPage/BulkRun"].Enable == true and workspace._T.archiveNext.verb == "start"
                and workspace._T.archiveNext.scanId == "scan-2", "a stalled job had no way to restart")
        ''')

    def test_advanced_console_keeps_its_existing_quoting_and_alias_contract(self):
        self.lua.execute(r'''
            published = false
            local result = command:ExecuteForUser("operator", 'announce "ordinary console message"')
            assert(result.ok and announcements[1] == "ordinary console message")
            assert(command:ExecuteForUser("operator", 'notice "unfinished').code == "COMMAND_NOT_ALLOWED")
            assert(#announcements == 1)
        ''')

    def test_actual_rpc_owner_rejection_precedes_publication(self):
        self.lua.execute(r'''
            mutationAuth = "FORBIDDEN"
            submit_notice('A "quoted" notice')
            assert(not response.ok and response.code == "FORBIDDEN")
            assert(#announcements == 0 and #auditEvents == 0)
        ''')

    def test_failed_policy_save_then_retry_preserves_original_reason(self):
        self.lua.execute(r'''
            local before = stored["policies:v1"]
            local reason = 'CASE-123 verified restriction'
            writeFailure = true; submit_restriction(reason)
            assert(not response.ok and response.code == "CAS_FAILED", response.code)
            assert(stored["policies:v1"] == before and writes == 0)
            writeFailure = false; submit_restriction(reason)
            assert(response.ok and writes == 1)
            local policy = _HttpService:JSONDecode(stored["policies:v1"]).profiles.PROFILE01
            assert(policy.revision == 1 and policy.rules.MARKET.reason == reason)
        ''')


if __name__ == "__main__":
    unittest.main()
