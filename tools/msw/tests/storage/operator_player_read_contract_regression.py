"""Operator account list pages and detail snapshots.

Native storage, HTTP, and Maker are ports. The authored UI request, bridge,
directory scan/sort, and detail snapshot checks run as written.
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
import sys
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness, lower_continue
sys.path.insert(0, str(ROOT / 'tools/msw/tests'))
from native_localization_test_support import install_native_localization

HANDLER = re.compile(r'^\thandler\s+(\w+)\((.*?)\)\s*\n(.*?)^\tend\s*$', re.M | re.S)


def bind_handlers(harness, name):
    matches = list((ROOT / 'RootDesk/MyDesk').rglob(name + '.mlua'))
    assert len(matches) == 1, matches
    text = matches[0].read_text(encoding='utf-8-sig')
    obj = harness.lua.globals()['_' + name]
    for method, params, body in HANDLER.findall(text):
        names = [part.strip().split()[-1] for part in params.split(',') if part.strip()]
        obj[method] = harness.lua.eval(
            'function(self' + (', ' + ', '.join(names) if names else '') + ')\n'
            + lower_continue(body) + '\nend')


class OperatorPlayerReadContractTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        for name in ['OperatorAccountFieldCatalogLogic', 'OperatorInspectionPolicyLogic',
                     'OperatorPlayerDirectoryLogic', 'OperatorPlayerDetailLogic',
                     'OperatorAccountPresenterLogic', 'OperatorPlayerManagementUILogic',
                     'OperatorWorkspaceUILogic', 'OperatorWorkspaceViewSupportLogic']:
            self.h.load_class(name)
        self.h.load_class('OperationsAdminUILogic', {'SelectRow', 'ResetSession', 'Copy'})
        bind_handlers(self.h, 'OperatorPlayerManagementUILogic')
        self.h.lua.execute(r'''
            allowRead = true
            readCount = 0
            listCalls = 0
            detailCalls = 0
            failCodes = {}
            stickyFail = ""
            forceSecondExpire = false
            db = {}
            stores = {}
            _UtilLogic.ElapsedSeconds = 100
            Environment.IsMakerPlay = function() return true end
            _EntityService = { GetEntityByPath = function() return nil end }
            _OperatorAuthorizationLogic = {
                HasCapability = function() return allowRead end,
                ResolveCapability = function() return {ok=allowRead,code=allowRead and 'OK' or 'FORBIDDEN'} end
            }
            _OperationalFlagLogic.IsFeatureEnabled = function() return true end
            _UIScreenStateLogic = { CurrentScreen = "", TransitionRetainedRoot = nil }
            _UIScreenHistoryLogic = { CaptureCurrent = function() end, Back = function() end }
            _OperatorAccountResetUILogic = { PageId = "OPS_ACCOUNT_RESET", SetVisible = function() end, Enter = function() end }
            _OperatorConnectionUILogic = {SetVisible=function()end, ResetSession=function()end}
            _UIPresentationEventBusLogic = {
                DecodePresentationEnvelope = function(_, topic, action, raw, expected)
                    return _HttpService:JSONDecode(raw)
                end,
                DecodeObject = function(_, raw, action)
                    if raw == nil or raw == "" then return nil end
                    return _HttpService:JSONDecode(raw)
                end
            }
            _GameRequestBridgeSupportLogic.AuthorizeRead = function() return "OK" end
            bridge = {
                EncodeJsonSafe = function(_, value) return _HttpService:JSONEncode(value) end,
                SendTrackedResult = function(_, action, ok, code, message, payload, version, request, user)
                    lastEnvelope = { ok = ok, code = code, clientActionId = request, payloadJson = payload }
                    lastAction = action
                end
            }
            _UserService = { LocalPlayer = { GetComponent = function() return bridge end } }
            _GameRequestBridgeFeatureLogic.RequestListOperatorPlayers = function(_, b, raw, id)
                listCalls = listCalls + 1
                _GameRequestBridgeOperatorLogic:ListPlayers(b, "operator", raw, id)
            end
            _GameRequestBridgeFeatureLogic.RequestGetOperatorPlayerDetail = function(_, b, raw, id)
                detailCalls = detailCalls + 1
                lastDetailRequest = _HttpService:JSONDecode(raw)
                if forceSecondExpire and detailCalls >= 3 then
                    lastEnvelope = { ok = false, code = "SNAPSHOT_EXPIRED", clientActionId = id, payloadJson = "{}" }
                    return
                end
                _GameRequestBridgeOperatorLogic:GetPlayerDetail(b, "operator", raw, id)
            end
            _OperatorAccountReadAdapterLogic = {
                ReadDomains = function(_, code)
                    readCount = readCount + 1
                    if failCodes[code] then return { ok = false, code = "ACCOUNT_READ_FAILED" } end
                    local summary = db[code]
                    if summary == nil then return { ok = false, code = "TARGET_NOT_VERIFIED" } end
                    return { ok = true, summary = summary, observedAtUtcMs = 100000, domains = {} }
                end,
                BuildSummary = function(_, read) return { ok = true, summary = read.summary } end,
                SectionRows = function(_, read, section, cursor, size)
                    local nextCursor = ""
                    local complete = true
                    if section == "characters" and (cursor or "") == "" then
                        nextCursor = "PAGE2"
                        complete = false
                    end
                    return { ok = true, code = "OK", rows = { read.summary }, returnedCount = 1, totalKnownCount = 1,
                        nextCursor = nextCursor, enumerationComplete = complete, section = section }
                end
            }
            _SharedStorageLogic = { ReadAccountDirectoryPages = function()
                return { code = 0, pages = { IsLastPage = true, GetCurrentPageDatas = function() return stores end,
                    LoadNextPageAndWait = function() return 0 end, MoveToNextPageAndWait = function() end } }
            end }
            ui = _OperatorPlayerManagementUILogic
            admin = _OperationsAdminUILogic
            workspace = _OperatorWorkspaceUILogic
            directory = _OperatorPlayerDirectoryLogic
            detail = _OperatorPlayerDetailLogic
            presenter = _OperatorAccountPresenterLogic
            admin.ScreenRoot = { Enable = true }
            admin.StatusText = { Text = "" }
            admin.AccountDetail = { Text = "" }
            admin.ConfirmPopup = { Enable = false }
            admin.KeyInput = { Text = "" }
            admin.ValueInput = { Text = "" }
            admin.CanInspectAccount = true
            admin.CurrentTab = "ACCOUNT"
            admin.RefreshSelection = function() end
            admin.Control = function() return nil end
            workspace.PageId = "ACCOUNTS"
            workspace.VisitId = 1
            workspace:Install({
                GetPendingSupportProfile = function() return admin.PendingSupportProfile end,
                SetPendingSupportProfile = function(value) admin.PendingSupportProfile = value end,
                CanInspect = function() return admin.CanInspectAccount end,
                SelectTab = function(tab) if admin.SelectTab ~= nil then admin:SelectTab(tab) end end,
                OpenCommandConsole = function(draft) if admin.OpenCommandConsole ~= nil then admin:OpenCommandConsole(draft) end end,
                RefreshSnapshot = function() if admin.RefreshSnapshot ~= nil then admin:RefreshSnapshot() end end,
                GetAdminSnapshot = function() return admin.AdminSnapshot end,
                NewEntry = function() if admin.NewEntry ~= nil then admin:NewEntry() end end,
                GetAuthorizationRequestId = function() return admin.AuthorizationRequestId or "" end,
                GetGridRowCount = function() return admin.GridRows ~= nil and #admin.GridRows or 0 end,
                GetCurrentTab = function() return admin.CurrentTab end,
                GetSelectedIndex = function() return admin.SelectedIndex or 0 end,
                KeyInput = admin.KeyInput,
                ValueInput = admin.ValueInput,
                UpdateTemplateSummary = function() if admin.UpdateTemplateSummary ~= nil then admin:UpdateTemplateSummary() end end,
                FormatDate = function(ms) if admin.FormatDate ~= nil then return admin:FormatDate(ms) end return tostring(ms) end })
            ui:Install({
                CanInspect = function() return admin.CanInspectAccount end,
                ScreenEnabled = function() return admin.ScreenRoot.Enable end,
                SetStatus = function(text) if admin.StatusText ~= nil then admin.StatusText.Text = text end end,
                Copy = function(key) return admin:Copy(key) end,
                ParseDate = function(text) return admin:ParseDate(text) end,
                VisitId = function() return workspace.VisitId end,
                ProfileCode = function() return workspace.ProfileCode end,
                ApplyList = function(payload, ok, code, visit) workspace:ApplyList(payload, ok, code, visit) end,
                ApplyDetail = function(payload, ok, code) workspace:ApplyDetail(payload, ok, code) end,
                ApplyPreview = function(payload, ok, code) workspace:ApplyPreview(payload, ok, code) end,
                ApplyCommit = function(payload, ok, code) workspace:ApplyAssetCommit(payload, ok, code) end,
                MarkAssetOwner = function()
                    workspace._T.assetOwnerVersion = workspace._T.pageVersion or 0
                    workspace._T.assetOwnerPage = workspace.PageId
                end,
                ApplyAudit = function(payload, ok, code) workspace:ApplyAudit(payload, ok, code) end,
                OnSnapshotExpired = function() workspace:OnSnapshotExpired() end,
                ResetGrid = function() workspace:ResetGrid() end })
            function install(count, mode)
                db = {}
                stores = {}
                failCodes = {}
                if stickyFail ~= nil and stickyFail ~= "" then failCodes[stickyFail] = true end
                readCount = 0
                local order = {}
                for index = 1, count do table.insert(order, index) end
                if mode == "reverse" then
                    for index = 1, count do order[index] = count - index + 1 end
                elseif mode == "shuffle" then
                    local sample = { 3, 1, 10, 2, 8, 5, 7, 4, 9, 6 }
                    order = {}
                    for index = 1, count do table.insert(order, sample[((index - 1) % #sample) + 1]) end
                end
                for _, index in ipairs(order) do
                    local code = string.format("PROFILE%02d", index)
                    local level = mode == "tie" and 5 or index
                    db[code] = { profileCode = code, expeditionName = "Team" .. index, progression = { level = level, xp = 0 },
                        resources = { gold = 100 * index, wallet = {}, energyStored = 10 }, facilities = {}, counts = {}, errors = {} }
                    table.insert(stores, { UserId = code })
                end
                directory.Queries = {}
                directory.NextScanAt = {}
                ui.NextCursor = ""
                ui.Filters = {}
                ui.SortField = "expeditionLevel"
                ui.SortDirection = "desc"
                ui.SnapshotId = ""
                ui.SnapshotProfileCode = ""
                ui.SelectedProfile = ""
                ui.ListRequestId = ""
                ui.DetailRequestId = ""
                workspace.Rows = {}
                workspace.Cursor = ""
                workspace.PageStack = {}
                workspace.PageId = "ACCOUNTS"
                _UtilLogic.ElapsedSeconds = 100
                allowRead = true
            end
            function expected_order(count, mode)
                local codes = {}
                for index = 1, count do
                    local code = string.format("PROFILE%02d", index)
                    if not failCodes[code] then table.insert(codes, { code = code, level = mode == "tie" and 5 or index }) end
                end
                table.sort(codes, function(a, b)
                    if a.level == b.level then return a.code < b.code end
                    if mode == "tie" then return a.code < b.code end
                    return a.level > b.level
                end)
                local result = {}
                for _, row in ipairs(codes) do table.insert(result, row.code) end
                return result
            end
            function same(left, right)
                if #left ~= #right then return false end
                for index = 1, #left do if left[index] ~= right[index] then return false end end
                return true
            end
            function deliver_list()
                ui:OnPlayerList({ Topic = "REQUEST_RESULT", Action = "ListOperatorPlayers",
                    PayloadJson = _HttpService:JSONEncode(lastEnvelope) })
            end
            function deliver_detail(envelope)
                ui:OnPlayerDetail({ Topic = "REQUEST_RESULT", Action = "GetOperatorPlayerDetail",
                    PayloadJson = _HttpService:JSONEncode(envelope or lastEnvelope) })
            end
            function walk(count, mode)
                install(count, mode)
                local emitted, progressRows = {}, 0
                local sawProgress, progressExact = false, false
                for call = 1, 40 do
                    local before = listCalls
                    if call == 1 then ui:RequestList("", "") else ui:RequestList("next", "") end
                    assert(listCalls == before + 1, "list request was not sent")
                    assert(lastEnvelope.ok, tostring(lastEnvelope.code))
                    local response = _HttpService:JSONDecode(lastEnvelope.payloadJson)
                    deliver_list()
                    local scanning = response.provisional == true or (response.coverage or {}).state == "SCAN_IN_PROGRESS"
                    if scanning then
                        sawProgress = true
                        progressRows = progressRows + #response.rows
                        progressExact = progressExact or response.exactResult == true
                        assert(#response.rows == 0, "scan published a confirmed page")
                        assert(response.exactResult ~= true, "scan was reported complete")
                        assert(string.sub(response.nextCursor or "", 1, 5) == "SCAN:", tostring(response.nextCursor))
                        assert(#workspace.Rows == 0, "scan rows were selectable")
                        local text = presenter:Coverage(response)
                        assert(string.find(text, "확인하고", 1, true) ~= nil, text)
                        assert(string.find(text, "끝났습니다", 1, true) == nil, text)
                    else
                        for _, row in ipairs(response.rows) do table.insert(emitted, row.profileCode) end
                        assert(#workspace.Rows == #response.rows)
                    end
                    if response.nextCursor == nil or response.nextCursor == "" then
                        return { emitted = emitted, progressRows = progressRows, sawProgress = sawProgress,
                            progressExact = progressExact, exact = response.exactResult, total = response.totalMatchedCount,
                            sorted = response.globalSortComplete }
                    end
                    _UtilLogic.ElapsedSeconds = _UtilLogic.ElapsedSeconds + 3
                end
                error("list walk did not finish")
            end
        ''')

        install_native_localization(self.h)

    def test_roster_unavailable_is_not_reported_as_revoked_account_access(self):
        self.h.lua.execute(r'''
            install(1, "normal")
            local request={searchField='profileCode',searchValue='PROFILE01'}
            _OperatorAuthorizationLogic.ResolveCapability=function()return {ok=false,code='OPERATOR_AUTH_UNAVAILABLE'}end
            local result=directory:List('operator',request)
            assert(result.code=='OPERATOR_AUTH_UNAVAILABLE' and readCount==0)
            result=detail:Get('operator',{targetProfileCode='PROFILE01',section='summary'})
            assert(result.code=='OPERATOR_AUTH_UNAVAILABLE' and readCount==0)
            local checks=0
            _OperatorAuthorizationLogic.ResolveCapability=function()
                checks=checks+1
                return {ok=checks==1,code=checks==1 and 'OK' or 'OPERATOR_AUTH_UNAVAILABLE'}
            end
            result=directory:List('operator',request)
            assert(result.code=='OPERATOR_AUTH_UNAVAILABLE' and result.rows==nil)
            checks=0
            result=detail:Get('operator',{targetProfileCode='PROFILE01',section='summary'})
            assert(result.code=='OPERATOR_AUTH_UNAVAILABLE' and result.rows==nil)
            _OperatorAuthorizationLogic.ResolveCapability=function()return {ok=false,code='FORBIDDEN'}end
            assert(directory:List('operator',request).code=='OPERATOR_FORBIDDEN')
        ''')

    def test_confirmed_pages_cover_each_account_once_in_sort_order(self):
        self.h.lua.execute(r'''
            for _, count in ipairs({ 8, 9, 16, 17, 51 }) do
                local walked = walk(count, "normal")
                local expected = expected_order(count, "normal")
                assert(same(walked.emitted, expected), "count " .. tostring(count))
                assert(walked.exact == true and walked.total == count and walked.sorted == true)
                assert(walked.progressRows == 0 and walked.progressExact == false)
                if count > 8 then assert(walked.sawProgress) end
            end
            local reversed = walk(10, "reverse")
            assert(same(reversed.emitted, expected_order(10, "normal")))
            local shuffled = walk(10, "shuffle")
            assert(same(shuffled.emitted, expected_order(10, "normal")))
            local tied = walk(6, "tie")
            assert(same(tied.emitted, expected_order(6, "tie")))
        ''')

    def test_scan_does_not_confirm_zero_and_keeps_the_original_sort(self):
        self.h.lua.execute(r'''
            install(10, "normal")
            local narrow = { { field = "expeditionLevel", ["operator"] = "gte", value = "9999" } }
            ui:RequestDirectory("name", "", "", narrow, "expeditionLevel", "desc", workspace.VisitId)
            local response = _HttpService:JSONDecode(lastEnvelope.payloadJson)
            deliver_list()
            assert(response.provisional == true and #response.rows == 0)
            assert(response.exactResult ~= true and response.coverage.state == "SCAN_IN_PROGRESS")
            assert(response.knownMatchedCount == 0 and #workspace.Rows == 0)
            local text = presenter:Coverage(response)
            assert(string.find(text, "끝났습니다", 1, true) == nil, text)

            install(10, "normal")
            ui:RequestList("", "")
            assert(lastEnvelope.ok)
            deliver_list()
            local query = directory.Queries["operator"]
            assert(query.sorted ~= true and query.matches[1].profileCode == "PROFILE01")
            ui.SortField = "profileCode"
            ui.SortDirection = "asc"
            _UtilLogic.ElapsedSeconds = _UtilLogic.ElapsedSeconds + 3
            ui:RequestList("next", "")
            assert(lastEnvelope.ok == false and lastEnvelope.code == "SNAPSHOT_EXPIRED")
            local calls = listCalls
            deliver_list()
            assert(listCalls == calls)
            assert(ui.NextCursor == "" and workspace.Cursor == "")
            assert(query.sorted ~= true and query.matches[1].profileCode == "PROFILE01")

            install(10, "normal")
            ui:RequestList("", "")
            deliver_list()
            ui.NextCursor = "9"
            _UtilLogic.ElapsedSeconds = _UtilLogic.ElapsedSeconds + 3
            ui:RequestList("next", "")
            assert(lastEnvelope.code == "SNAPSHOT_EXPIRED")
            assert(directory.Queries["operator"].sorted ~= true)

            stickyFail = "PROFILE05"
            local failed = walk(10, "normal")
            stickyFail = ""
            assert(failed.exact ~= true and failed.total == nil)
            local joined = table.concat(failed.emitted, ",")
            assert(string.find(joined, "PROFILE05", 1, true) == nil)
            assert(same(failed.emitted, expected_order(10, "normal")))

            install(10, "normal")
            ui:RequestList("", "")
            deliver_list()
            allowRead = false
            _UtilLogic.ElapsedSeconds = _UtilLogic.ElapsedSeconds + 3
            local before = listCalls
            ui:RequestList("next", "")
            assert(lastEnvelope.code == "OPERATOR_FORBIDDEN")
            deliver_list()
            assert(listCalls == before + 1)
        ''')

    def test_detail_snapshot_follows_the_selected_account_and_retries_once(self):
        self.h.lua.execute(r'''
            install(2, "normal")
            admin.GridRows = {
                { profileCode = "PROFILE01", label = "PROFILE01", detail = "" },
                { profileCode = "PROFILE02", label = "PROFILE02", detail = "" } }
            admin:SelectRow(1)
            assert(lastDetailRequest.snapshotId == "" and lastDetailRequest.targetProfileCode == "PROFILE01")
            deliver_detail()
            local firstSnapshot = ui.SnapshotId
            local reads = readCount
            assert(firstSnapshot ~= "" and ui.SnapshotProfileCode == "PROFILE01")
            ui:RequestDetail("PROFILE01", "characters", "")
            assert(lastDetailRequest.snapshotId == firstSnapshot and lastDetailRequest.cursor == "")
            deliver_detail()
            ui:RequestDetail("PROFILE01", "equipment", "")
            assert(lastDetailRequest.snapshotId == firstSnapshot)
            deliver_detail()
            assert(readCount == reads)

            workspace.PageId = "ACCOUNTS"
            workspace.Rows = { { profileCode = "PROFILE01" }, { profileCode = "PROFILE02" } }
            workspace:SelectVisibleRow(2)
            assert(lastDetailRequest.targetProfileCode == "PROFILE02" and lastDetailRequest.snapshotId == "")
            assert(lastDetailRequest.cursor == "")
            deliver_detail()
            local secondSnapshot = ui.SnapshotId
            assert(secondSnapshot ~= firstSnapshot and ui.SnapshotProfileCode == "PROFILE02")

            workspace.PageId = "ACCOUNTS"
            workspace.Rows = { { profileCode = "PROFILE01" }, { profileCode = "PROFILE02" } }
            workspace:SelectVisibleRow(1)
            assert(lastDetailRequest.targetProfileCode == "PROFILE01" and lastDetailRequest.snapshotId == "")
            deliver_detail()
            assert(ui.SnapshotProfileCode == "PROFILE01")

            ui.SnapshotId = firstSnapshot
            ui.SnapshotProfileCode = "PROFILE01"
            ui.SelectedProfile = "PROFILE02"
            ui:RequestDetail("PROFILE02", "summary", "PAGE2")
            assert(lastDetailRequest.snapshotId == "" and lastDetailRequest.cursor == "" and lastDetailRequest.targetProfileCode == "PROFILE02")
            deliver_detail()

            local foreign = detail:Get("operator", { targetProfileCode = "PROFILE02", section = "summary", snapshotId = firstSnapshot })
            assert(foreign.ok == false and foreign.code == "SNAPSHOT_EXPIRED")

            install(2, "normal")
            workspace:OpenAccount("PROFILE01")
            local late = lastEnvelope
            workspace.PageId = "ACCOUNTS"
            workspace.Rows = { { profileCode = "PROFILE02" } }
            workspace:SelectVisibleRow(1)
            deliver_detail()
            local currentSnapshot = ui.SnapshotId
            assert(ui.SnapshotProfileCode == "PROFILE02")
            deliver_detail(late)
            assert(ui.SnapshotId == currentSnapshot and ui.SnapshotProfileCode == "PROFILE02")

            install(2, "normal")
            admin:SelectRow(1)
            deliver_detail()
            local expiredFrom = ui.SnapshotId
            _UtilLogic.ElapsedSeconds = _UtilLogic.ElapsedSeconds + 121
            ui:RequestDetail("PROFILE01", "summary", "PAGE2")
            local expired = lastEnvelope
            assert(expired.code == "SNAPSHOT_EXPIRED" and lastDetailRequest.snapshotId == expiredFrom)
            local calls = detailCalls
            deliver_detail(expired)
            assert(detailCalls == calls + 1)
            assert(lastDetailRequest.snapshotId == "" and lastDetailRequest.cursor == "")
            deliver_detail()
            assert(ui.SnapshotProfileCode == "PROFILE01" and ui.SnapshotId ~= "" and ui.SnapshotId ~= expiredFrom)
            assert(detailCalls == calls + 1)

            install(2, "normal")
            admin:SelectRow(1)
            deliver_detail()
            _UtilLogic.ElapsedSeconds = _UtilLogic.ElapsedSeconds + 121
            forceSecondExpire = true
            ui:RequestDetail("PROFILE01", "summary", "")
            local firstExpired = lastEnvelope
            deliver_detail(firstExpired)
            local secondExpired = lastEnvelope
            assert(secondExpired.code == "SNAPSHOT_EXPIRED")
            local stopped = detailCalls
            deliver_detail(secondExpired)
            assert(detailCalls == stopped)
            assert(string.find(admin.StatusText.Text, "새로고침", 1, true) ~= nil, admin.StatusText.Text)
            forceSecondExpire = false

            install(2, "normal")
            admin:SelectRow(1)
            deliver_detail()
            allowRead = false
            local beforeDeny = detailCalls
            ui:RequestDetail("PROFILE01", "characters", "")
            assert(lastEnvelope.code == "OPERATOR_FORBIDDEN")
            deliver_detail()
            assert(detailCalls == beforeDeny + 1)
            allowRead = true

            install(2, "normal")
            failCodes = {}
            admin:SelectRow(1)
            deliver_detail()
            failCodes["PROFILE01"] = true
            _UtilLogic.ElapsedSeconds = _UtilLogic.ElapsedSeconds + 121
            ui:RequestDetail("PROFILE01", "summary", "")
            local stale = lastEnvelope
            deliver_detail(stale)
            assert(lastDetailRequest.snapshotId == "")
            local failedRead = lastEnvelope
            assert(failedRead.ok == false and failedRead.code == "ACCOUNT_READ_FAILED")
            local afterFail = detailCalls
            deliver_detail(failedRead)
            assert(detailCalls == afterFail)

            install(2, "normal")
            workspace:OpenAccount("PROFILE01")
            deliver_detail()
            workspace:RequestSection("characters", "")
            assert(lastDetailRequest.cursor == "")
            deliver_detail()
            local pageCursor = "PAGE2"
            ui:RequestDetail("PROFILE01", "characters", pageCursor)
            assert(lastDetailRequest.snapshotId == ui.SnapshotId and lastDetailRequest.cursor == pageCursor)
            deliver_detail()
            local shown = #workspace.Rows
            local beforeSnap = ui.SnapshotId
            _UtilLogic.ElapsedSeconds = _UtilLogic.ElapsedSeconds + 121
            ui:RequestDetail("PROFILE01", "characters", pageCursor)
            local pageExpired = lastEnvelope
            deliver_detail(pageExpired)
            assert(lastDetailRequest.snapshotId == "" and lastDetailRequest.cursor == "")
            deliver_detail()
            assert(#workspace.Rows == shown and ui.SnapshotId ~= beforeSnap)
            assert(ui.SnapshotProfileCode == "PROFILE01")

            install(2, "normal")
            admin:SelectRow(1)
            deliver_detail()
            local late = lastEnvelope
            admin.ScreenRoot = { Enable = true }
            admin.ConfirmPopup = { Enable = false }
            admin:ResetSession()
            assert(ui.DetailRequestId == "" and ui.SnapshotId == "" and ui.SnapshotProfileCode == "")
            deliver_detail(late)
            assert(ui.SnapshotId == "" and ui.SnapshotProfileCode == "")

            install(2, "normal")
            admin.CanInspectAccount = true
            admin.CurrentTab = "ACCOUNT"
            admin.GridRows = { { profileCode = "PROFILE01", label = "PROFILE01", detail = "" } }
            admin:SelectRow(1)
            deliver_detail()
            _UtilLogic.ElapsedSeconds = _UtilLogic.ElapsedSeconds + 121
            ui:RequestDetail("PROFILE01", "summary", "")
            local pendingExpiry = lastEnvelope
            deliver_detail(pendingExpiry)
            local retryEnvelope = lastEnvelope
            local retryId = ui.DetailRequestId
            workspace.PageId = "ACCOUNTS"
            workspace.Rows = { { profileCode = "PROFILE02" } }
            admin.CanInspectAccount = true
            workspace:SelectVisibleRow(1)
            local moved = lastEnvelope
            deliver_detail(retryEnvelope)
            assert(ui.SnapshotProfileCode ~= "PROFILE01")
            deliver_detail(moved)
            assert(ui.SnapshotProfileCode == "PROFILE02" and ui.DetailRequestId ~= retryId)
        ''')


if __name__ == '__main__':
    unittest.main()
