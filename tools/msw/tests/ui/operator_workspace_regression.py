"""Exercise the authored operator buttons, visible cells and approval lifetime.

The dedicated UI fixture supplies isolated UI/transport/public endpoint ports.
These are Lua-host regressions, not Maker rendering or live account mutations.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw/tests/storage"))
import operator_ui_fixture as read_contract  # noqa: E402


class OperatorWorkspaceTests(unittest.TestCase):
    def setUp(self):
        fixture = read_contract.OperatorUIFixture()
        fixture.setUp()
        self.h = fixture.h
        self.h.load_class("OperatorOperationPresenterLogic")
        self.h.load_class("OperatorWorkspaceViewSupportLogic")
        self.h.load_class("OperatorConnectionUILogic")
        read_contract.bind_handlers(self.h, "OperatorWorkspaceUILogic")
        self.h.lua.execute(r'''
            _EntityService = _EntityService or {}
            _FeatureClientLogic = { IsEnabled = function() return true end }
            controls = {}
            local WINDOW = "/ui/OperationsAdminUI/ScreenRoot/SafeArea/Window/"
            local function control(path)
                if controls[path] == nil then
                    controls[path] = { Enable = true, TextGUIRendererComponent = { Text = "" },
                        TextGUIRendererInputComponent = { Text = "" }, ButtonComponent = { Enable = true },
                        ConnectEvent = function(_, event, callback) return callback end,
                        DisconnectEvent = function() end }
                end
                return controls[path]
            end
            admin.Control = function(_, path) return control(path) end
            -- Native DateTime formatting is a UI port; source timestamps remain exact in metadata.
            admin.FormatDate = function(_, utcMs) return tostring(utcMs) end
            _EntityService.GetEntityByPath = function(_, full)
                if string.sub(full, 1, #WINDOW) == WINDOW then return control(string.sub(full, #WINDOW + 1)) end
                return control(full)
            end
            function visible_codes()
                local rows = {}
                for index = 1, workspace.VisibleRows do
                    local path = "PageHost/GridPage/Row" .. index
                    if controls[path] ~= nil and controls[path].Enable then
                        table.insert(rows, controls[path .. "/Code"].TextGUIRendererComponent.Text)
                    end
                end
                return rows
            end
            function click_next()
                _UtilLogic.ElapsedSeconds = _UtilLogic.ElapsedSeconds + 3
                workspace:OnAction("PageHost/GridPage/NextPage")
            end
            function finish_scan()
                for attempt = 1, 30 do
                    if ui.ListRequestId ~= "" then deliver_list() end
                    local state=(workspace._T.viewMeta or {}).refreshState
                    if (workspace._T.accountScanCursor or "") == "" and state~="LOADING" and (#workspace.Rows > 0 or workspace.Cursor == "") then return end
                    if (workspace._T.viewMeta or {}).hasData and state=="LOADING" then
                        workspace:RequestAccountsMode("", "AUTO")
                    else click_next() end
                end
                error("scan failed to finish")
            end
            function show_detail(section, rows, cursor)
                workspace.Section = section
                workspace.PageId = "ACCOUNT_" .. string.upper(section)
                workspace.ProfileCode = "PROFILE01"
                ui._T.detailVisit = workspace.VisitId
                ui._T.detailPage = workspace.PageId
                ui._T.detailSection = section
                -- This synthetic DTO is delivered under the current immutable public detail owner.
                ui._T.detailAbandoned = false
                ui._T.detailOwner = workspace:ReadOwner("")
                workspace._T.viewReadKey = workspace:CurrentReadKey()
                workspace:ApplyDetail({ targetProfileCode = "PROFILE01", section = section,
                    rows = rows, nextCursor = cursor or "", returnedCount = #rows,
                    totalKnownCount = #rows, enumerationComplete = (cursor or "") == "" }, true, "OK")
            end
            commitCalls, previewCalls = 0, 0
            _GameRequestBridgeFeatureLogic.RequestPreviewOperatorAssetAction = function(_, b, raw, id)
                previewCalls = previewCalls + 1
                previewRequest = _HttpService:JSONDecode(raw)
                previewRequestId = id
            end
            _GameRequestBridgeFeatureLogic.RequestCommitOperatorAction = function(_, b, raw, id)
                commitCalls = commitCalls + 1
                sentCommit = _HttpService:JSONDecode(raw)
                sentCommitId = id
            end
            function open_reclaim(profile)
                workspace:OpenAccount(profile)
                deliver_detail()
                workspace:SelectSection(1)
                deliver_detail()
                workspace:SelectVisibleRow(1)
                _OperatorWorkspaceViewSupportLogic:SetInput("PageHost/ActionPage/Reason", "investigation")
                _OperatorWorkspaceViewSupportLogic:SetInput("PageHost/ActionPage/Quantity", "10")
            end
            function preview_envelope(id, target, preview, ok)
                return { ok = ok ~= false, code = ok == false and "ACCOUNT_READ_FAILED" or "OK",
                    clientActionId = id, payloadJson = _HttpService:JSONEncode({
                        previewId = preview, targetProfileCode = target, changes = {}, highRisk = false }) }
            end
            function deliver_preview(envelope)
                ui:OnPreview({ Topic = "REQUEST_RESULT", Action = "PreviewOperatorAssetAction",
                    PayloadJson = _HttpService:JSONEncode(envelope) })
            end
            function approve_reclaim(profile)
                open_reclaim(profile)
                workspace:OnAction("PageHost/ActionPage/ReviewButton")
                deliver_preview(preview_envelope(previewRequestId, profile, "approved-" .. profile))
            end
            function deliver_workspace(action, id, payload, ok)
                workspace:OnWorkspaceResult({ Topic = "REQUEST_RESULT", Action = action,
                    PayloadJson = _HttpService:JSONEncode({ ok = ok ~= false, code = "OK",
                        clientActionId = id, payloadJson = _HttpService:JSONEncode(payload) }) })
            end
        ''')

    def test_case_frontend_create_update_and_bulk_link_need_no_console(self):
        self.h.lua.execute(r'''
            install(1, "normal")
            local calls = 0
            _GameRequestBridgeFeatureLogic.RequestExecuteOperatorForm = function(_, b, raw, id)
                calls = calls + 1
                submittedForm, submittedId = _HttpService:JSONDecode(raw), id
            end
            workspace:OnAction("NavCases")
            assert(workspace.PageId == "CASE_LIST" and submittedForm.fields.verb == "list")
            deliver_workspace("ExecuteOperatorForm", submittedId, { report = { rows = {}, cursor = "" } })
            workspace:OnAction("CATEGORY3")
            _OperatorWorkspaceViewSupportLogic:SetInput("PageHost/ActionPage/Reason", "QA 사건 | 공백 보존")
            _OperatorWorkspaceViewSupportLogic:SetInput("PageHost/ActionPage/CaseId", "QA reference")
            workspace:OnAction("PageHost/ActionPage/ReviewButton")
            assert(submittedForm.fields.verb == "create" and submittedForm.fields.arg3 == "QA 사건 | 공백 보존")
            local count = calls
            deliver_workspace("ExecuteOperatorForm", submittedId, { report = { id = "case-12345", record = {
                id = "case-12345", title = "QA 사건 | 공백 보존", status = "OPEN", severity = "NORMAL", revision = 1 } } })
            assert(calls == count, "creation caused an unnecessary immediate detail RPC")
            assert(workspace.PageId == "CASE_FIELDS" and #workspace.Rows == 10)
            workspace:OnAction("ROW1")
            workspace:OnAction("MAIL_TEMPLATE_PICK")
            assert(_OperatorWorkspaceViewSupportLogic:Input("PageHost/ActionPage/Reason") == "INVESTIGATING")
            workspace:OnAction("PageHost/ActionPage/ReviewButton")
            assert(submittedForm.fields.arg2 == "1" and submittedForm.fields.arg3 == "status")
            deliver_workspace("ExecuteOperatorForm", submittedId, { report = { id = "case-12345", revision = 2, status = "INVESTIGATING" } })
            assert(workspace._T.caseRecord.revision == 2 and workspace._T.caseRecord.status == "INVESTIGATING")
            workspace:OnAction("PrimaryAction")
            assert(workspace.PageId == "BULK_EDIT")
            assert(_OperatorWorkspaceViewSupportLogic:Input("PageHost/ActionPage/CaseId") == "case-12345")
        ''')

    def test_case_fields_are_all_accessible_with_full_values(self):
        self.h.lua.execute(r'''
            install(1, "normal")
            local evidence = string.rep("x", 1500)
            workspace:ShowCase({ id = "case-12345", title = "QA", status = "OPEN", severity = "HIGH", revision = 7, evidence = evidence })
            local fields = {}
            for _, row in ipairs(workspace.Rows) do fields[row.id] = true end
            for _, field in ipairs({"status","severity","category","assignee","incidentId","affectedProfiles","evidence","resolution","prevention","note"}) do assert(fields[field]) end
            workspace:OnAction("PageHost/GridPage/NextPage")
            workspace:OnAction("ROW2")
            assert(workspace.PageId == "CASE_EDIT" and workspace._T.caseField == "evidence")
            assert(_OperatorWorkspaceViewSupportLogic:Input("PageHost/ActionPage/Reason") == evidence)
            assert(_OperatorWorkspaceViewSupportLogic:Control("PageHost/ActionPage/Reason").TextGUIRendererInputComponent.CharacterLimit == 1800)
            workspace:BeginCase()
            assert(workspace._T.caseRecord == nil, "new case retained previous identity")
        ''')

    def test_case_rows_show_human_labels_and_stale_list_cannot_replace_an_editor(self):
        self.h.lua.execute(r'''
            install(1, "normal")
            _GameRequestBridgeFeatureLogic.RequestExecuteOperatorForm = function(_, b, raw, id) submittedId = id end
            workspace:OnAction("NavCases")
            local old = submittedId
            workspace:OnAction("CATEGORY3")
            deliver_workspace("ExecuteOperatorForm", old, { report = { rows = {{ id = "old" }}, cursor = "" } })
            assert(workspace.PageId == "CASE_CREATE" and #workspace.Rows == 0)
            workspace.PageId = "CASE_LIST"
            local cells = _OperatorWorkspaceViewSupportLogic:DetailCells(workspace.PageId, { id = "case-12345", title = "QA", kind = "INCIDENT", status = "INVESTIGATING", severity = "HIGH", revision = 2 })
            assert(cells[3] == "장애" and cells[4] == "조사 중" and cells[5] == "높음")
        ''')

    def test_bulk_jobs_can_be_reopened_and_run_with_the_observed_revision(self):
        self.h.lua.execute(r'''
            install(1, "normal")
            _GameRequestBridgeFeatureLogic.RequestExecuteOperatorForm = function(_, b, raw, id)
                submittedForm, submittedId = _HttpService:JSONDecode(raw), id
            end
            workspace:NavigatePage("BULK_JOBS"); workspace:RequestBulkJobs("")
            assert(submittedForm.actionId == "opsbulk" and submittedForm.fields.verb == "list")
            deliver_workspace("ExecuteOperatorForm", submittedId, { report = {
                kind = "DE_BULK_MAIL_JOBS", rows = { { id = "job1", templateId = "mail", revision = 3, status = "READY", counts = {} } }, cursor = "" } })
            assert(visible_codes()[1] == "job1")
            workspace:SelectVisibleRow(1)
            assert(submittedForm.fields.verb == "status" and submittedForm.fields.arg1 == "job1")
            deliver_workspace("ExecuteOperatorForm", submittedId, { report = {
                id = "job1", templateId = "mail", revision = 4, status = "READY", targets = { { status = "PENDING" } } } })
            assert(_OperatorWorkspaceViewSupportLogic:Control("PageHost/ResultPage/BulkRun").Enable)
            workspace:OnAction("PageHost/ResultPage/BulkRun")
            assert(submittedForm.fields.verb == "run" and submittedForm.fields.arg1 == "job1" and submittedForm.fields.arg2 == "4")
            deliver_workspace("ExecuteOperatorForm", submittedId, { report = {
                id = "job1", templateId = "mail", revision = 5, status = "READY", targets = { { status = "UNKNOWN" } } } })
            assert(not _OperatorWorkspaceViewSupportLogic:Control("PageHost/ResultPage/BulkRun").Enable, "uncertain targets offered blind execution")
            assert(_OperatorWorkspaceViewSupportLogic:Control("PageHost/ResultPage/BulkStatus").Enable)
        ''')

    def test_bulk_template_selection_preserves_recipients_and_case(self):
        self.h.lua.execute(r'''
            install(1, "normal")
            admin.AdminSnapshot = { mailTemplates = { { templateId = "mail", title = "Mail" } } }
            admin.KeyInput = { Text = "" }
            workspace:BeginBulk()
            _OperatorWorkspaceViewSupportLogic:SetInput("PageHost/ActionPage/Reason", "PROFILE01,PROFILE02")
            _OperatorWorkspaceViewSupportLogic:SetInput("PageHost/ActionPage/CaseId", "case-123")
            workspace:OnAction("MAIL_TEMPLATE_PICK")
            assert(workspace.PageId == "MAIL_TEMPLATE_PICK" and #workspace.Rows == 1)
            workspace:OnAction("ROW1")
            assert(workspace.PageId == "BULK_EDIT")
            assert(_OperatorWorkspaceViewSupportLogic:Input("PageHost/ActionPage/Quantity") == "mail")
            assert(_OperatorWorkspaceViewSupportLogic:Input("PageHost/ActionPage/Reason") == "PROFILE01,PROFILE02")
            assert(_OperatorWorkspaceViewSupportLogic:Input("PageHost/ActionPage/CaseId") == "case-123")
        ''')

    def test_visible_account_pages_cover_all_rows_including_server_boundaries(self):
        self.h.lua.execute(r'''
            for _, count in ipairs({ 0, 1, 3, 4, 8, 25, 26, 51 }) do
                install(count, "normal")
                workspace:RequestAccounts("")
                finish_scan()
                local shown, seen = {}, {}
                for step = 1, 80 do
                    for _, code in ipairs(visible_codes()) do
                        assert(not seen[code], "visible account repeated: " .. code)
                        seen[code] = true
                        table.insert(shown, code)
                    end
                    if not _OperatorWorkspaceViewSupportLogic:Control("PageHost/GridPage/NextPage").Enable then break end
                    click_next()
                    if ui.ListRequestId ~= "" then deliver_list() end
                end
                assert(same(shown, expected_order(count, "normal")),
                    "visible rows lost for count " .. count .. ": " .. #shown)
                local before = listCalls
                click_next()
                assert(listCalls == before, "last page restarted discovery")
            end
        ''')

    def test_account_code_chip_selects_the_code_without_opening_the_account(self):
        self.h.lua.execute(r'''
            install(3, "normal"); workspace:RequestAccounts(""); finish_scan()
            local code = workspace.Rows[1].profileCode
            local chip = _OperatorWorkspaceViewSupportLogic:Control("PageHost/GridPage/Row1/CodeCopy")
            assert(chip.Enable == true, "account rows show the copy chip")
            assert(controls["PageHost/GridPage/Row1/CodeCopy/Label"].TextGUIRendererComponent.Text == code)
            assert(controls["PageHost/GridPage/Row1/Code"].TextGUIRendererComponent.Text == code, "Code cell stays filled")
            local field = _OperatorWorkspaceViewSupportLogic:Control("PageHost/GridPage/Row1/CodeCopy/Field")
            assert(field.Enable == false, "copy field starts hidden")
            local activated = 0
            field.TextGUIRendererInputComponent.ActivateInputField = function() activated = activated + 1 end
            workspace:WireCodeField(1)
            workspace:OnAction("CODE_COPY1")
            assert(workspace.PageId == "ACCOUNTS", "the chip must not open account detail")
            assert(field.Enable == true and field.TextGUIRendererInputComponent.Text == code and activated == 1)
            workspace.CodeFieldHandlers[1].connection()
            assert(field.Enable == false and field.TextGUIRendererInputComponent.Text == "", "end edit hides the field")
            show_detail("characters", { { id = "C1", name = "Luna" } })
            assert(chip.Enable == false, "detail grids hide the chip")
            workspace:OnAction("CODE_COPY1")
            assert(activated == 1, "a hidden chip cannot select a non-account cell")
        ''')

    def test_previous_crosses_batches_and_local_paging_does_not_read_storage(self):
        self.h.lua.execute(r'''
            install(26, "normal"); workspace:RequestAccounts(""); finish_scan()
            local first = table.concat(visible_codes(), ",")
            local reads = readCount
            click_next()
            assert(ui.ListRequestId == "", "local page issued a server request")
            assert(visible_codes()[1] == "PROFILE21")
            workspace:OnAction("PageHost/GridPage/PrevPage")
            assert(table.concat(visible_codes(), ",") == first and readCount == reads)
            for page = 1, 4 do click_next() end
            assert(visible_codes()[1] == "PROFILE06")
            click_next(); deliver_list()
            assert(visible_codes()[1] == "PROFILE01")
            workspace:OnAction("PageHost/GridPage/PrevPage")
            assert(visible_codes()[1] == "PROFILE06")
            click_next(); deliver_list()
            assert(visible_codes()[1] == "PROFILE01")
            _UtilLogic.ElapsedSeconds = _UtilLogic.ElapsedSeconds + 3
            workspace:OnAction("NavAccounts")
            assert(visible_codes()[1] == "PROFILE01", "selected navigation must not restart the list")
            workspace:Refresh(); finish_scan()
            assert(visible_codes()[1] == "PROFILE26")
            assert(not _OperatorWorkspaceViewSupportLogic:Control("PageHost/GridPage/PrevPage").Enable)
        ''')

    def test_detail_buttons_page_details_and_select_the_visible_asset(self):
        self.h.lua.execute(r'''
            install(1, "normal")
            local rows = {}
            for index = 1, 6 do rows[index] = { id = "item" .. index, value = { name = "Item" .. index } } end
            show_detail("equipment", rows, "item6")
            local listBefore, detailBefore = listCalls, detailCalls
            click_next()
            assert(visible_codes()[1] == "item6", "sixth equipment row is inaccessible")
            assert(listCalls == listBefore and detailCalls == detailBefore)
            workspace:SelectVisibleRow(1)
            assert(workspace.DraftAssetId == "item6", "selected a hidden earlier asset")
            show_detail("equipment", rows, "item6")
            click_next(); click_next()
            assert(listCalls == listBefore, "detail next requested account directory")
            assert(detailCalls == detailBefore + 1 and lastDetailRequest.section == "equipment")
        ''')

    def test_argumentless_tools_do_not_encode_empty_native_tables(self):
        self.h.lua.execute(r'''
            install(1, "normal")
            _GameRequestBridgeFeatureLogic.RequestExecuteOperatorForm = function(_, b, raw, id)
                submittedForm = _HttpService:JSONDecode(raw)
            end
            local encode = _HttpService.JSONEncode
            _HttpService.JSONEncode = function(self, value)
                assert(value.fields == nil or next(value.fields) ~= nil,
                    "native JSONEncode cannot infer empty fields")
                return encode(self, value)
            end
            workspace:SubmitForm("reloadcatalog", {})
            assert(submittedForm.actionId == "reloadcatalog" and submittedForm.fields == nil)
            -- Case A: unsubmitted draft reset leaves inFlight false and unlocks later drafts
            workspace.DraftKind = "RESTORE"
            workspace.DraftAssetId = "item1"
            workspace:ResetDraft()
            assert(workspace.DraftKind == "" and workspace.DraftAssetId == "")
            assert(not workspace._T.restoreInFlight, "unsubmitted draft reset must leave inFlight false")

            -- Case B: in-flight intent persists across draft reset until response/completion
            workspace._T.restoreInFlight = true
            workspace:ResetDraft()
            assert(workspace._T.restoreInFlight == true, "in-flight intent must persist across draft reset until completion")
            workspace._T.restoreInFlight = false
            assert(not workspace._T.restoreInFlight, "completion clears inFlight")
        ''')

    def test_catalog_response_does_not_refresh_again_or_replace_another_form(self):
        # OnAuthorizationResult now routes the admin payload through the authored audit projection.
        self.h.load_class("OperationsAdminUILogic", {"ApplyAdminSnapshot", "AdminAuditWarning"})
        read_contract.bind_handlers(self.h, "OperationsAdminUILogic")
        self.h.lua.execute(r'''
            install(1, "normal")
            _UIPresentationEventBusLogic.DecodePresentationEnvelope = function()
                return { clientActionId = "refresh-test", ok = true, payloadJson = "snapshot" }
            end
            _UIPresentationEventBusLogic.DecodeObject = function()
                return { admin = { events = {} }, candidates = {} }
            end
            admin.AccountTab = { Entity = {} }; admin.ScreenRoot = {}
            local shown = ""
            workspace.Show = function(_, page) shown = page end
            workspace.ShowCatalog = function() error("response requested another refresh") end
            for _, page in ipairs({ "EVENTS", "CASE_EDIT" }) do
                shown = ""; workspace.PageId = page
                admin.AuthorizationRequestId = "refresh-test"; admin.SnapshotRefresh = true
                admin:OnAuthorizationResult({ Topic = "REQUEST_RESULT", Action = "GetOperatorCommands" })
                assert(shown == (page == "EVENTS" and "EVENTS" or ""))
                assert(admin.AuthorizationRequestId == "" and not admin.SnapshotRefresh)
            end
        ''')

    def test_global_template_return_preserves_new_campaign_without_refresh(self):
        self.h.lua.execute(r'''
            install(1, "normal")
            admin.KeyInput.Text = "old-campaign"; admin.ValueInput.Text = ""
            admin.SelectTab = function(self, tab) self.CurrentTab = tab end
            admin.NewEntry = function(self) self.KeyInput.Text = ""; self.ValueInput.Text = "" end
            admin.UpdateTemplateSummary = function() end
            admin.RefreshSnapshot = function() error("template return must not refresh and erase draft") end
            workspace._T.mailPickerKind = "GLOBAL"
            workspace._T.mailCampaignDraft = "new-campaign"
            workspace:UseMailTemplate({ templateId = "welcome" })
            assert(workspace.PageId == "GLOBAL_MAIL")
            assert(admin.KeyInput.Text == "new-campaign" and admin.ValueInput.Text == "welcome")
        ''')

    def test_resources_and_catalogs_keep_their_fourth_row(self):
        self.h.lua.execute(r'''
            install(1, "normal")
            db.PROFILE01.resources.wallet={dimension_crystal=10,expedition_token=20,dimension_crystal_fragment=30}
            workspace:OpenAccount("PROFILE01"); deliver_detail()
            workspace:SelectSection(1); deliver_detail()
            local lists, details = listCalls, detailCalls
            assert(_OperatorWorkspaceViewSupportLogic:Control("PageHost/GridPage/Row4").Enable)
            assert(listCalls == lists and detailCalls == details)
            workspace:SelectVisibleRow(4)
            assert(workspace.DraftAssetId == "dimension_crystal_fragment")
            workspace:OpenAccount("PROFILE01"); deliver_detail()
            workspace:SelectSection(1); deliver_detail()
            workspace:Refresh()
            assert(lastDetailRequest.section == "summary", "resource refresh queried an unsupported section")
            deliver_detail()
            admin.SelectTab = function(self, tab) self.CurrentTab = tab; self.GridRows = self.AdminSnapshot.events end
            local snapshotRequests = 0
            admin.RefreshSnapshot = function(self) snapshotRequests = snapshotRequests + 1 end
            admin.AdminSnapshot = { events = {
                { eventId = "event1" }, { eventId = "event2" }, { eventId = "event3" }, { eventId = "event4" } } }
            workspace:ShowCatalog("EVENTS")
            assert(snapshotRequests == 1, "catalog re-entry must request fresh saved state")
            assert(admin.CurrentTab == "EVENT" and #admin.GridRows == 4)
            assert(controls.Content.Enable and not controls.PageHost.Enable, "catalog editor was not restored")
        ''')

    def test_audit_paging_does_not_request_accounts(self):
        self.h.lua.execute(r'''
            install(1, "normal")
            workspace:NavigatePage("AUDIT")
            workspace:ApplyAudit({ rows = { { id = "audit1" }, { id = "audit2" },
                { id = "audit3" }, { id = "audit4" } }, nextCursor = "audit-next" }, true, "OK")
            local lists = listCalls
            auditCalls = 0
            _GameRequestBridgeFeatureLogic.RequestListOperatorAudit = function(_, b, raw, id)
                auditCalls = auditCalls + 1; auditPayload = _HttpService:JSONDecode(raw)
            end
            assert(visible_codes()[4] == "audit4" and auditCalls == 0)
            click_next()
            assert(listCalls == lists and auditCalls == 1 and auditPayload.cursor == "audit-next")
        ''')

    def test_detail_response_cannot_overwrite_a_different_page(self):
        self.h.lua.execute(r'''
            install(1, "normal"); workspace:OpenAccount("PROFILE01"); deliver_detail()
            workspace:SelectSection(4)
            local late = lastEnvelope
            workspace:NavigatePage("ACCOUNTS"); workspace:RequestAccounts(""); finish_scan()
            local before = table.concat(visible_codes(), ",")
            deliver_detail(late)
            assert(table.concat(visible_codes(), ",") == before, "late detail overwrote account grid")
        ''')

    def test_new_target_cannot_execute_the_old_reclaim_approval(self):
        self.h.lua.execute(r'''
            install(2, "normal"); approve_reclaim("PROFILE01")
            open_reclaim("PROFILE02")
            workspace:OnAction("PageHost/ActionPage/CommitButton")
            assert(commitCalls == 0, "new target sent the previous target's approved preview")
        ''')

    def test_same_target_new_asset_and_closed_screen_do_not_reuse_approval(self):
        self.h.lua.execute(r'''
            install(1, "normal"); approve_reclaim("PROFILE01")
            workspace.PageId = "ACCOUNT_RESOURCES"
            workspace:OpenSectionRow({ kind = "WALLET", id = "dimension_crystal", quantity = 100 })
            workspace:CommitDraft()
            assert(commitCalls == 0, "different asset reused gold approval")
            approve_reclaim("PROFILE01")
            workspace:Invalidate()
            workspace:CommitDraft()
            assert(commitCalls == 0, "closed screen retained approval")
        ''')

    def test_late_preview_cannot_approve_a_replacement_draft(self):
        self.h.lua.execute(r'''
            install(2, "normal"); open_reclaim("PROFILE01")
            workspace:ReviewDraft()
            local late = preview_envelope(previewRequestId, "PROFILE01", "old-preview")
            open_reclaim("PROFILE02")
            deliver_preview(late)
            assert(workspace.PageId == "RECLAIM_EDIT", "late preview replaced current draft")
            workspace:CommitDraft()
            assert(commitCalls == 0)
        ''')

    def test_failed_revalidation_clears_old_approval(self):
        self.h.lua.execute(r'''
            install(1, "normal"); approve_reclaim("PROFILE01")
            workspace:ReviewDraft()
            deliver_preview(preview_envelope(previewRequestId, "PROFILE01", "", false))
            workspace:CommitDraft()
            assert(commitCalls == 0, "failed review retained an executable old approval")
        ''')

    def test_reclaim_preview_preserves_case_id(self):
        self.h.lua.execute(r'''
            install(1, "normal"); open_reclaim("PROFILE01")
            ui:RequestPreview("PROFILE01", "GOLD", "gold", "5", "legacy reason")
            assert(previewRequest.caseId == "" and previewRequest.assets[1].id == "gold" and previewRequest.assets[1].quantity == "5",
                "legacy reclaim preview compatibility changed")
            _OperatorWorkspaceViewSupportLogic:SetInput("PageHost/ActionPage/CaseId", "case-12345")
            -- The native input value-change event calls this handler; the text port does not dispatch events.
            workspace:InvalidateAssetReview()
            workspace:ReviewDraft()
            assert(previewRequest.caseId == "case-12345", "reclaim preview dropped the operator case id")
        ''')

    def test_matching_approval_retains_original_id_without_replaying_unknown_effect(self):
        self.h.lua.execute(r'''
            install(1, "normal"); approve_reclaim("PROFILE01")
            workspace:CommitDraft()
            local id = sentCommitId
            assert(commitCalls == 1 and sentCommit.previewId == "approved-PROFILE01")
            workspace:CommitDraft()
            assert(commitCalls == 1, "in-flight click submitted the same mutation twice")
            ui.CommitRequestId = ""
            workspace:CommitDraft()
            assert(commitCalls == 1 and sentCommitId == id and _OperatorAssetActionUILogic:HasInFlight())
            local state = workspace:CaptureState()
            workspace:RestorePageState(state)
            workspace:CommitDraft()
            assert(commitCalls == 1, "history restored a mutation authorization")
        ''')

    def test_compensation_approval_is_owned_by_the_current_draft(self):
        self.h.lua.execute(r'''
            admin.AdminSnapshot = { mailTemplates = { { templateId = "template", title = "Mail" } } }
            install(2, "normal"); approve_reclaim("PROFILE01")
            workspace:BeginCompensation()
            mailCommits = 0
            _GameRequestBridgeFeatureLogic.RequestCommitOperatorCompensation = function() mailCommits = mailCommits + 1 end
            workspace:CommitDraft()
            assert(mailCommits == 0, "compensation reused a reclaim approval")
            _GameRequestBridgeFeatureLogic.RequestPreviewOperatorCompensation = function(_, b, raw, id) mailPreviewId = id end
            workspace:RequestCompensationPreview("template", "reason", "case")
            local old = mailPreviewId
            workspace:OpenAccount("PROFILE02"); deliver_detail(); workspace:BeginCompensation()
            deliver_workspace("PreviewOperatorCompensation", old,
                { previewId = "old-mail", targetProfileCode = "PROFILE01", title = "Old" })
            workspace:CommitDraft()
            assert(mailCommits == 0 and workspace.PageId == "COMPENSATION_PICK")
            workspace:OpenCompensationTemplate({ templateId = "template", title = "New" })
            workspace:RequestCompensationPreview("template", "reason", "case")
            deliver_workspace("PreviewOperatorCompensation", mailPreviewId,
                { previewId = "new-mail", targetProfileCode = "PROFILE02", title = "New" })
            workspace:CommitDraft()
            assert(mailCommits == 1)
        ''')

    def test_restore_requires_its_own_review_and_uses_the_audited_target(self):
        self.h.lua.execute(r'''
            install(2, "normal"); approve_reclaim("PROFILE01")
            restoreCommits = 0
            _GameRequestBridgeFeatureLogic.RequestPreviewOperatorRestore = function(_, b, raw, id)
                restorePreviewId = id; restorePreview = _HttpService:JSONDecode(raw)
            end
            _GameRequestBridgeFeatureLogic.RequestCommitOperatorRestore = function(_, b, raw, id)
                restoreCommits = restoreCommits + 1; restoreCommitId = id
                restoreCommit = _HttpService:JSONDecode(raw)
            end
            workspace._T.auditDetailRequest = "audit-detail"
            deliver_workspace("GetOperatorAuditDetail", "audit-detail", {
                operationId = "reclaim-source", intent = { action = "RECLAIM_ASSETS", target = { profileCode = "PROFILE02" } },
                result = { effectState = "COMMITTED" } })
            workspace:CommitDraft()
            assert(restoreCommits == 0, "restore reused reclaim approval")
            assert(workspace.ProfileCode == "PROFILE02", "restore retained unrelated selected account")
            _OperatorWorkspaceViewSupportLogic:SetInput("PageHost/ActionPage/Reason", "investigation")
            workspace:ReviewDraft()
            assert(restorePreview.sourceOperationId == "reclaim-source")
            deliver_workspace("PreviewOperatorRestore", restorePreviewId, {
                previewId = "restore-approved", targetProfileCode = "PROFILE02", sourceOperationId = "reclaim-source" })
            workspace:CommitDraft()
            local id = restoreCommitId
            workspace:CommitDraft()
            assert(restoreCommits == 1, "duplicate click sent a second in-flight restore")
            workspace._T.restoreInFlight = false
            workspace:CommitDraft()
            assert(restoreCommits == 1 and restoreCommitId == id and restoreCommit.previewId == "restore-approved")
            assert(_OperatorAssetActionUILogic:HasInFlight(),"display flag cannot settle the unknown restore")
        ''')

    def test_account_reclick_does_not_clear_rows_or_request_again(self):
        self.h.lua.execute(r'''
            install(1, "normal"); workspace:RequestAccounts(""); finish_scan()
            local before = table.concat(visible_codes(), ",")
            local calls = listCalls
            workspace:OnAction("NavAccounts")
            workspace:OnAction("NavAccounts")
            workspace._T.category = "ACCOUNTS"
            workspace:CategoryAction(1)
            assert(listCalls == calls and table.concat(visible_codes(), ",") == before)
        ''')

    def test_other_operator_list_refreshes_keep_rows_and_coalesce_reads(self):
        self.h.lua.execute(r'''
            for _, page in ipairs({"AUDIT", "CASE_LIST", "BULK_JOBS"}) do
                workspace:NavigatePage(page)
                if page == "AUDIT" then workspace._T.auditQueryText = workspace.AuditSearchText end
                workspace:AcceptGridRows({{operationId="old", id="old", title="kept"}}, "")
                local calls=0
                _GameRequestBridgeFeatureLogic.RequestExecuteOperatorForm=function()calls=calls+1 end
                _GameRequestBridgeFeatureLogic.RequestListOperatorAudit=function()calls=calls+1 end
                workspace:Refresh(); workspace:Refresh()
                assert(#workspace.Rows==1 and calls==1,page..' refresh cleared rows or repeated the read')
            end
        ''')

    def test_account_refresh_failure_and_timeout_keep_confirmed_rows(self):
        self.h.lua.execute(r'''
            install(1, "normal"); workspace:RequestAccounts(""); finish_scan()
            local before = table.concat(visible_codes(), ",")
            for _, code in ipairs({"RATE_LIMITED", "ACCOUNT_READ_FAILED", "READ_TIMEOUT"}) do
                workspace:Refresh()
                assert(table.concat(visible_codes(), ",") == before, "refresh cleared confirmed rows")
                local calls, id = listCalls, ui.ListRequestId
                workspace:Refresh()
                assert(listCalls == calls and ui.ListRequestId == id, "duplicate refresh replaced the request")
                lastEnvelope = {ok=false, code=code, clientActionId=id, payloadJson="{}"}
                deliver_list()
                assert(table.concat(visible_codes(), ",") == before, code)
            end
            _UtilLogic.ElapsedSeconds = _UtilLogic.ElapsedSeconds + 3
            workspace:Refresh(); deliver_list()
            assert(table.concat(visible_codes(), ",") == before and ui.ListRequestId == "")
        ''')

    def test_account_refresh_scan_retains_rows_until_confirmed_result(self):
        self.h.lua.execute(r'''
            install(1, "normal"); workspace:RequestAccounts(""); finish_scan()
            local before = table.concat(visible_codes(), ",")
            workspace:Refresh()
            lastEnvelope = {ok=true, code="OK", clientActionId=ui.ListRequestId,
                payloadJson=_HttpService:JSONEncode({provisional=true,querySnapshotId="scan-new",nextCursor="SCAN:scan-new:1",rows={}})}
            deliver_list()
            assert(table.concat(visible_codes(), ",") == before)
            assert(not controls['PageHost/GridPage/Empty'].Enable)
            assert(workspace.SnapshotId ~= "scan-new", "refresh progress changed the immutable displayed snapshot")
            workspace:RequestAccountsMode("", "AUTO")
            assert(ui.ListRequestId ~= "")
            lastEnvelope = {ok=true, code="OK", clientActionId=ui.ListRequestId,
                payloadJson=_HttpService:JSONEncode({provisional=false,querySnapshotId="scan-new",nextCursor="",rows={}})}
            deliver_list()
            assert(#workspace.Rows == 0 and controls['PageHost/GridPage/Empty'].Enable)
        ''')

    def test_changed_account_query_and_confirmed_denial_drop_old_rows(self):
        self.h.lua.execute(r'''
            install(1, "normal"); workspace:RequestAccounts(""); finish_scan()
            workspace.SearchText = "different account"
            workspace:RequestAccounts("")
            assert(#visible_codes() == 0, "old query leaked under new search")
            ui.ListRequestId = ""
            workspace.SearchText = ""
            _UtilLogic.ElapsedSeconds = _UtilLogic.ElapsedSeconds + 3
            workspace:RequestAccounts(""); deliver_list()
            assert(#visible_codes() == 1)
            workspace:Refresh()
            lastEnvelope = {ok=false, code="OPERATOR_FORBIDDEN", clientActionId=ui.ListRequestId, payloadJson="{}"}
            deliver_list()
            assert(#visible_codes() == 0, "confirmed revocation retained account rows")
        ''')

    def test_failed_next_page_preserves_the_visible_batch_for_retry(self):
        self.h.lua.execute(r'''
            install(26, "normal"); workspace:RequestAccounts(""); finish_scan()
            for page = 1, 8 do click_next() end
            local before = table.concat(visible_codes(), ",")
            click_next()
            local success = lastEnvelope
            lastEnvelope = { ok = false, code = "ACCOUNT_READ_FAILED", clientActionId = ui.ListRequestId, payloadJson = "{}" }
            deliver_list()
            assert(table.concat(visible_codes(), ",") == before)
            click_next(); deliver_list()
            assert(visible_codes()[1] == "PROFILE01")
            workspace:PreviousPage()
            assert(table.concat(visible_codes(), ",") == before)
        ''')

    def test_expired_detail_snapshot_discards_old_page_history(self):
        self.h.lua.execute(r'''
            install(1, "normal"); workspace:OpenAccount("PROFILE01"); deliver_detail()
            workspace:SelectSection(2); deliver_detail()
            click_next(); deliver_detail()
            assert(#workspace.PageStack == 1)
            workspace.Cursor = "PAGE2"
            _UtilLogic.ElapsedSeconds = _UtilLogic.ElapsedSeconds + 121
            click_next()
            assert(lastEnvelope.code == "SNAPSHOT_EXPIRED")
            deliver_detail(); deliver_detail()
            assert(#workspace.PageStack == 0, "fresh snapshot retained old batch history")
            assert(not _OperatorWorkspaceViewSupportLogic:Control("PageHost/GridPage/PrevPage").Enable)
        ''')

    def test_restriction_and_notice_forms_keep_their_action_kind(self):
        self.h.lua.execute(r'''
            install(1, "normal"); workspace.ProfileCode = "PROFILE01"
            _GameRequestBridgeFeatureLogic.RequestExecuteOperatorForm = function(_, b, raw, id)
                submittedForm = _HttpService:JSONDecode(raw)
            end
            workspace:BeginRestriction()
            _OperatorWorkspaceViewSupportLogic:SetInput("PageHost/ActionPage/Reason", "investigation")
            _OperatorWorkspaceViewSupportLogic:SetInput("PageHost/ActionPage/CaseId", "MARKET")
            workspace:ReviewDraft()
            assert(submittedForm.actionId == "opsrestrict" and submittedForm.fields.profileCode == "PROFILE01")
            deliver_workspace("ExecuteOperatorForm", workspace._T.formRequest, { code = "OK" }, true)
            workspace:BeginNotice()
            _OperatorWorkspaceViewSupportLogic:SetInput("PageHost/ActionPage/Reason", "announcement")
            workspace:ReviewDraft()
            assert(submittedForm.actionId == "notice")
        ''')

    def test_account_only_controls_do_not_clear_a_detail_grid(self):
        self.h.lua.execute(r'''
            install(1, "normal")
            show_detail("equipment", { { id = "item1" } }, "")
            local before = listCalls
            workspace:OnAction("PageHost/GridPage/HeadLevel")
            workspace:OnAction("PageHost/GridPage/SearchButton")
            assert(listCalls == before and visible_codes()[1] == "item1")
        ''')

    def test_audit_search_uses_operation_id_and_does_not_reuse_account_filters(self):
        self.h.lua.execute(r'''
            install(1, "normal")
            auditCalls = 0
            _GameRequestBridgeFeatureLogic.RequestListOperatorAudit = function(_, b, raw, id)
                auditCalls = auditCalls + 1; auditPayload = _HttpService:JSONDecode(raw)
            end
            workspace.SearchText = "account-name"
            workspace:OnAction("NavAudit")
            assert(_OperatorWorkspaceViewSupportLogic:Input("PageHost/GridPage/SearchInput") == "")
            assert(not _OperatorWorkspaceViewSupportLogic:Control("PageHost/GridPage/FilterButton").Enable)
            assert(not _OperatorWorkspaceViewSupportLogic:Control("PageHost/GridPage/FilterEditor").Enable)
            _OperatorWorkspaceViewSupportLogic:SetInput("PageHost/GridPage/SearchInput", "operation-42")
            local lists = listCalls
            workspace:OnAction("PageHost/GridPage/SearchButton")
            assert(auditCalls == 2 and auditPayload.operationId == "operation-42" and listCalls == lists)
            assert(workspace.SearchText == "account-name")
            workspace:Refresh()
            assert(auditPayload.operationId == "operation-42")
            _OperatorWorkspaceViewSupportLogic:SetInput("PageHost/GridPage/SearchInput", "")
            workspace:OnAction("PageHost/GridPage/SearchButton")
            assert(auditPayload.operationId == "")
        ''')

    def test_audit_previous_then_next_reuses_the_consumed_cursor_result(self):
        self.h.lua.execute(r'''
            install(1, "normal")
            auditCalls = 0
            _GameRequestBridgeFeatureLogic.RequestListOperatorAudit = function(_, b, raw, id)
                auditCalls = auditCalls + 1; auditPayload = _HttpService:JSONDecode(raw)
            end
            function audit_response(rows, cursor)
                ui:OnAudit({ Topic = "REQUEST_RESULT", Action = "ListOperatorAudit",
                    PayloadJson = _HttpService:JSONEncode({ ok = true, code = "OK", clientActionId = ui.AuditRequestId,
                        payloadJson = _HttpService:JSONEncode({ rows = rows, nextCursor = cursor, knownCount = #rows }) }) })
            end
            workspace:OnAction("NavAudit")
            audit_response({ { operationId = "audit1" }, { operationId = "audit2" },
                { operationId = "audit3" }, { operationId = "audit4" } }, "single-use-cursor")
            click_next(); click_next()
            assert(auditCalls == 2 and auditPayload.cursor == "single-use-cursor")
            audit_response({ { operationId = "audit5" } }, "")
            workspace:PreviousPage()
            assert(visible_codes()[1] == "audit1")
            click_next()
            assert(visible_codes()[1] == "audit5" and auditCalls == 2, "consumed audit cursor was sent again")
            local state = workspace:CaptureState()
            workspace:RestorePageState(state)
            assert(auditCalls == 3 and workspace.PageId == "AUDIT", "audit history restored an empty grid without a read")
        ''')

    def test_history_restores_editable_input_but_requires_a_new_approval(self):
        self.h.lua.execute(r'''
            install(2, "normal"); approve_reclaim("PROFILE01")
            local state = workspace:CaptureState()
            open_reclaim("PROFILE02")
            workspace:RestorePageState(state)
            assert(workspace.PageId == "RECLAIM_EDIT" and workspace.ProfileCode == "PROFILE01")
            workspace:CommitDraft()
            assert(commitCalls == 0)
            workspace:ReviewDraft()
            assert(previewRequest.targetProfileCode == "PROFILE01" and previewRequest.assets[1].id == "gold")
            assert(previewRequest.assets[1].quantity == "10" and previewRequest.reason == "investigation")
            deliver_preview(preview_envelope(previewRequestId, "PROFILE01", "reviewed-again"))
            workspace:CommitDraft()
            assert(commitCalls == 1 and sentCommit.previewId == "reviewed-again")
        ''')

    def test_empty_audit_scan_batches_do_not_erase_previous_visible_rows(self):
        self.h.lua.execute(r'''
            install(1, "normal"); workspace:NavigatePage("AUDIT")
            _GameRequestBridgeFeatureLogic.RequestListOperatorAudit = function() end
            workspace:ApplyAudit({ rows = { { operationId = "audit1" } }, nextCursor = "c1" }, true, "OK")
            click_next(); ui.AuditRequestId = ""
            workspace:ApplyAudit({ rows = {}, nextCursor = "c2" }, true, "OK")
            click_next(); ui.AuditRequestId = ""
            workspace:ApplyAudit({ rows = {}, nextCursor = "" }, true, "OK")
            workspace:PreviousPage()
            assert(visible_codes()[1] == "audit1", "empty filtered audit pages erased navigation history")
        ''')


    def test_filters_are_reversible_and_reject_reversed_ranges(self):
        self.h.lua.execute(r'''
            install(1, "normal")
            workspace.PageId = "ACCOUNTS"
            workspace:OnAction("PageHost/GridPage/FilterEditor/ChooseField")
            _OperatorWorkspaceViewSupportLogic:SetInput("PageHost/GridPage/FilterEditor/Value", "0")
            workspace:ApplyFilter()
            assert(#workspace.Filters == 1)
            workspace:OnAction("PageHost/GridPage/FilterEditor/Clear")
            assert(#workspace.Filters == 0 and _OperatorWorkspaceViewSupportLogic:Control("PageHost/GridPage/FilterChip").TextGUIRendererComponent.Text == "")
            workspace.FilterOp = "between"
            _OperatorWorkspaceViewSupportLogic:SetInput("PageHost/GridPage/FilterEditor/Value", "20,10")
            workspace:ApplyFilter()
            assert(#workspace.Filters == 0, "invalid interval became an active filter")
        ''')

    def test_export_exposes_every_part_and_ignores_late_results(self):
        self.h.lua.execute(r'''
            install(1, "normal"); workspace.ProfileCode = "PROFILE01"
            _GameRequestBridgeFeatureLogic.RequestBeginOperatorAccountExport = function(_, b, raw, id) exportId = id end
            _GameRequestBridgeFeatureLogic.RequestGetOperatorAccountExportPart = function(_, b, raw, id)
                partRequest = _HttpService:JSONDecode(raw); exportId = id
            end
            workspace:BeginExport()
            assert(workspace.PageId == "ACCOUNT_EXPORT")
            deliver_workspace("BeginOperatorAccountExport", exportId, { report = { exportId = "export1", page = 1, total = 2, data = "6162" } })
            assert(_OperatorWorkspaceViewSupportLogic:Input("PageHost/ExportPage/Data"):find("6162"))
            workspace:OnAction("PageHost/ExportPage/Next")
            assert(partRequest.page == 2 and partRequest.exportId == "export1")
            deliver_workspace("GetOperatorAccountExportPart", exportId, { report = { exportId = "export1", page = 2, total = 2, data = "6364" } })
            assert(not _OperatorWorkspaceViewSupportLogic:Control("PageHost/ExportPage/Next").Enable)
            assert(_OperatorWorkspaceViewSupportLogic:Control("PageHost/ExportPage/Prev").Enable)
            _UtilLogic.ElapsedSeconds = _UtilLogic.ElapsedSeconds + 2
            workspace:OnAction("PageHost/ExportPage/Prev")
            local late = exportId
            workspace:NavigatePage("TOOLS")
            deliver_workspace("GetOperatorAccountExportPart", late, { report = { page = 1, total = 2, data = "bad" } })
            assert(workspace.PageId == "TOOLS" and not _OperatorWorkspaceViewSupportLogic:Input("PageHost/ExportPage/Data"):find("bad"))
        ''')

    def test_export_dropped_read_can_be_retried_without_losing_copy_data(self):
        self.h.lua.execute(r'''
            install(1, "normal"); workspace.ProfileCode = "PROFILE01"
            workspace.PageId = "ACCOUNT_EXPORT"
            workspace:ShowExportPart({ exportId = "export1", page = 1, total = 3, data = "keep-me" })
            partCalls = 0
            _GameRequestBridgeFeatureLogic.RequestGetOperatorAccountExportPart = function(_, b, raw, id)
                partCalls = partCalls + 1; submittedPartId = id
            end
            workspace:OnAction("PageHost/ExportPage/Next")
            local dropped = submittedPartId
            workspace:OnAction("PageHost/ExportPage/Next")
            assert(partCalls == 1)
            _UIRequestWaitLogic:Advance(10)
            assert(workspace._T.exportRequest == "" and _OperatorWorkspaceViewSupportLogic:Input("PageHost/ExportPage/Data"):find("keep%-me"))
            _UtilLogic.ElapsedSeconds = _UtilLogic.ElapsedSeconds + 16
            workspace:OnAction("PageHost/ExportPage/Next")
            assert(partCalls == 2 and submittedPartId ~= dropped)
            deliver_workspace("GetOperatorAccountExportPart", dropped, { report = { page = 2, total = 3, data = "stale" } })
            assert(workspace._T.exportRequest == submittedPartId)
            deliver_workspace("GetOperatorAccountExportPart", submittedPartId, { report = { exportId = "export1", page = 2, total = 3, data = "fresh" } })
            workspace:OnAction("PageHost/ExportPage/Next")
            assert(partCalls == 2, "rapid completed reads exceeded the local limiter")
        ''')

    def test_restriction_read_does_not_submit_the_draft(self):
        self.h.lua.execute(r'''
            install(1, "normal"); workspace.ProfileCode = "PROFILE01"
            _GameRequestBridgeFeatureLogic.RequestExecuteOperatorForm = function(_, b, raw, id)
                submittedForm, submittedId = _HttpService:JSONDecode(raw), id
            end
            workspace:BeginRestriction()
            workspace:OnAction("PageHost/ActionPage/ReadRestriction")
            assert(submittedForm.fields.scope == "read" and submittedForm.fields.hours == nil)
            deliver_workspace("ExecuteOperatorForm", submittedId, { report = { revision = 2, rules = {} } })
            assert(workspace.PageId == "RESTRICT_EDIT" and workspace.DraftKind == "RESTRICT")
            assert(_OperatorWorkspaceViewSupportLogic:Control("PageHost/ActionPage/Body").TextGUIRendererComponent.Text:find("MARKET"))
        ''')

    def test_bulk_refresh_queries_bulk_jobs(self):
        self.h.lua.execute(r'''
            install(1, "normal")
            _GameRequestBridgeFeatureLogic.RequestExecuteOperatorForm = function(_, b, raw, id)
                submittedForm = _HttpService:JSONDecode(raw)
            end
            workspace:NavigatePage("BULK_JOBS")
            workspace:Refresh()
            assert(submittedForm.actionId == "opsbulk" and submittedForm.fields.verb == "list")
        ''')

    def test_delivery_status_and_pending_cancel_use_the_result_identity(self):
        self.h.lua.execute(r'''
            install(1, "normal"); workspace.ProfileCode = "PROFILE01"
            _GameRequestBridgeFeatureLogic.RequestGetOperatorCompensationStatus = function(_, b, raw, id)
                deliveryStatus = _HttpService:JSONDecode(raw)
            end
            _GameRequestBridgeFeatureLogic.RequestCancelOperatorOperation = function(_, b, id, reason, request)
                canceledOperation = id
            end
            workspace:ApplyCommit({ operationId = "op1", deliveryId = "delivery1", effectState = "QUEUE_CONFIRMED" }, true, "QUEUE_CONFIRMED")
            workspace:OnAction("PageHost/ResultPage/StatusButton")
            assert(deliveryStatus.targetProfileCode == "PROFILE01" and deliveryStatus.deliveryId == "delivery1")
            workspace:OnAction("PageHost/ResultPage/CancelPending")
            assert(canceledOperation == nil)
            workspace:ApplyCommit({ operationId = "op2", effectState = "WAITING_TARGET" }, true, "WAITING_TARGET")
            assert(_OperatorWorkspaceViewSupportLogic:Control("PageHost/ResultPage/CancelPending").Enable)
            workspace:OnAction("PageHost/ResultPage/CancelPending")
            assert(canceledOperation == "op2")
        ''')

    def test_restore_reinitializes_hidden_fields_and_buttons(self):
        self.h.lua.execute(r'''
            install(1, "normal")
            workspace:BeginNotice()
            workspace._T.auditDetailRequest = "audit-detail"
            deliver_workspace("GetOperatorAuditDetail", "audit-detail", {
                operationId = "reclaim-source", intent = { action = "RECLAIM_ASSETS", target = { profileCode = "PROFILE01" } },
                result = { effectState = "COMMITTED" } })
            assert(_OperatorWorkspaceViewSupportLogic:Control("PageHost/ActionPage/Reason").Enable)
            assert(_OperatorWorkspaceViewSupportLogic:Control("PageHost/ActionPage/CommitButton").Enable)
            assert(not _OperatorWorkspaceViewSupportLogic:Control("PageHost/ActionPage/Quantity").Enable)
            assert(_OperatorWorkspaceViewSupportLogic:Input("PageHost/ActionPage/Reason") == "")
        ''')


if __name__ == "__main__":
    unittest.main()
