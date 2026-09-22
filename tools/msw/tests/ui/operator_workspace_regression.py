"""Exercise the authored operator buttons, visible cells and approval lifetime.

The existing read-contract fixture supplies native UI/storage/transport ports.
These are Lua-host regressions, not Maker rendering or live account mutations.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw/tests/storage"))
import operator_player_read_contract_regression as read_contract  # noqa: E402


class OperatorWorkspaceTests(unittest.TestCase):
    def setUp(self):
        fixture = read_contract.OperatorPlayerReadContractTests()
        fixture.setUp()
        self.h = fixture.h
        self.h.load_class("OperatorOperationPresenterLogic")
        read_contract.bind_handlers(self.h, "OperatorWorkspaceUILogic")
        self.h.lua.execute(r'''
            controls = {}
            admin.Control = function(_, path)
                if controls[path] == nil then
                    controls[path] = { Enable = true, TextGUIRendererComponent = { Text = "" },
                        TextGUIRendererInputComponent = { Text = "" } }
                end
                return controls[path]
            end
            function visible_codes()
                local rows = {}
                for index = 1, 3 do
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
                    if #workspace.Rows > 0 or workspace.Cursor == "" then return end
                    click_next()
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
                workspace:SetInput("PageHost/ActionPage/Reason", "investigation")
                workspace:SetInput("PageHost/ActionPage/Quantity", "10")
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
                    if not workspace:Control("PageHost/GridPage/NextPage").Enable then break end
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

    def test_previous_crosses_batches_and_local_paging_does_not_read_storage(self):
        self.h.lua.execute(r'''
            install(26, "normal"); workspace:RequestAccounts(""); finish_scan()
            local first = table.concat(visible_codes(), ",")
            local reads = readCount
            click_next()
            assert(ui.ListRequestId == "", "local page issued a server request")
            assert(visible_codes()[1] == "PROFILE23")
            workspace:OnAction("PageHost/GridPage/PrevPage")
            assert(table.concat(visible_codes(), ",") == first and readCount == reads)
            for page = 1, 8 do click_next() end
            assert(visible_codes()[1] == "PROFILE02")
            click_next(); deliver_list()
            assert(visible_codes()[1] == "PROFILE01")
            workspace:OnAction("PageHost/GridPage/PrevPage")
            assert(visible_codes()[1] == "PROFILE02")
            click_next(); deliver_list()
            assert(visible_codes()[1] == "PROFILE01")
            _UtilLogic.ElapsedSeconds = _UtilLogic.ElapsedSeconds + 3
            workspace:OnAction("NavAccounts"); finish_scan()
            assert(visible_codes()[1] == "PROFILE26")
            assert(not workspace:Control("PageHost/GridPage/PrevPage").Enable)
        ''')

    def test_detail_buttons_page_details_and_select_the_visible_asset(self):
        self.h.lua.execute(r'''
            install(1, "normal")
            local rows = {}
            for index = 1, 4 do rows[index] = { id = "item" .. index, value = { name = "Item" .. index } } end
            show_detail("equipment", rows, "item4")
            local listBefore, detailBefore = listCalls, detailCalls
            click_next()
            assert(visible_codes()[1] == "item4", "fourth equipment row is inaccessible")
            assert(listCalls == listBefore and detailCalls == detailBefore)
            workspace:SelectVisibleRow(1)
            assert(workspace.DraftAssetId == "item4", "selected a hidden earlier asset")
            show_detail("equipment", rows, "item4")
            click_next(); click_next()
            assert(listCalls == listBefore, "detail next requested account directory")
            assert(detailCalls == detailBefore + 1 and lastDetailRequest.section == "equipment")
        ''')

    def test_resources_and_catalogs_keep_their_fourth_row(self):
        self.h.lua.execute(r'''
            install(1, "normal"); workspace:OpenAccount("PROFILE01"); deliver_detail()
            workspace:SelectSection(1); deliver_detail()
            local lists, details = listCalls, detailCalls
            click_next()
            assert(visible_codes()[1] == "dimension_crystal_fragment")
            assert(listCalls == lists and detailCalls == details)
            workspace:SelectVisibleRow(1)
            assert(workspace.DraftAssetId == "dimension_crystal_fragment")
            workspace:OpenAccount("PROFILE01"); deliver_detail()
            workspace:SelectSection(1); deliver_detail()
            workspace:Refresh()
            assert(lastDetailRequest.section == "summary", "resource refresh queried an unsupported section")
            deliver_detail()
            admin.AdminSnapshot = { events = {
                { eventId = "event1" }, { eventId = "event2" }, { eventId = "event3" }, { eventId = "event4" } } }
            workspace:ShowCatalog("EVENTS")
            click_next()
            assert(visible_codes()[1] == "event4")
            local before = listCalls; click_next()
            assert(listCalls == before, "catalog last page issued a directory request")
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
            click_next()
            assert(visible_codes()[1] == "audit4" and auditCalls == 0)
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

    def test_matching_approval_retries_with_the_same_operation_id(self):
        self.h.lua.execute(r'''
            install(1, "normal"); approve_reclaim("PROFILE01")
            workspace:CommitDraft()
            local id = sentCommitId
            assert(commitCalls == 1 and sentCommit.previewId == "approved-PROFILE01")
            workspace:CommitDraft()
            assert(commitCalls == 2 and sentCommitId == id)
            local state = workspace:CaptureState()
            workspace:RestorePageState(state)
            workspace:CommitDraft()
            assert(commitCalls == 2, "history restored a mutation authorization")
        ''')

    def test_compensation_approval_is_owned_by_the_current_draft(self):
        self.h.lua.execute(r'''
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
            assert(mailCommits == 0 and workspace.PageId == "COMPENSATION_EDIT")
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
            workspace:SetInput("PageHost/ActionPage/Reason", "investigation")
            workspace:ReviewDraft()
            assert(restorePreview.sourceOperationId == "reclaim-source")
            deliver_workspace("PreviewOperatorRestore", restorePreviewId, {
                previewId = "restore-approved", targetProfileCode = "PROFILE02", sourceOperationId = "reclaim-source" })
            workspace:CommitDraft()
            local id = restoreCommitId
            workspace:CommitDraft()
            assert(restoreCommits == 2 and restoreCommitId == id and restoreCommit.previewId == "restore-approved")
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
            assert(not workspace:Control("PageHost/GridPage/PrevPage").Enable)
        ''')

    def test_restriction_and_notice_forms_keep_their_action_kind(self):
        self.h.lua.execute(r'''
            install(1, "normal"); workspace.ProfileCode = "PROFILE01"
            _GameRequestBridgeFeatureLogic.RequestExecuteOperatorForm = function(_, b, raw, id)
                submittedForm = _HttpService:JSONDecode(raw)
            end
            workspace:BeginRestriction()
            workspace:SetInput("PageHost/ActionPage/Reason", "investigation")
            workspace:SetInput("PageHost/ActionPage/CaseId", "MARKET")
            workspace:ReviewDraft()
            assert(submittedForm.actionId == "opsrestrict" and submittedForm.fields.profileCode == "PROFILE01")
            workspace:BeginNotice()
            workspace:SetInput("PageHost/ActionPage/Reason", "announcement")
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
            assert(workspace:Input("PageHost/GridPage/SearchInput") == "")
            assert(not workspace:Control("PageHost/GridPage/FilterButton").Enable)
            assert(not workspace:Control("PageHost/GridPage/FilterEditor").Enable)
            workspace:SetInput("PageHost/GridPage/SearchInput", "operation-42")
            local lists = listCalls
            workspace:OnAction("PageHost/GridPage/SearchButton")
            assert(auditCalls == 2 and auditPayload.operationId == "operation-42" and listCalls == lists)
            assert(workspace.SearchText == "account-name")
            workspace:Refresh()
            assert(auditPayload.operationId == "operation-42")
            workspace:SetInput("PageHost/GridPage/SearchInput", "")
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
            assert(visible_codes()[1] == "audit4")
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


if __name__ == "__main__":
    unittest.main()
