"""Operator UI fixture with isolated server/transport/UI ports.

Authored client requests, event handlers, workspace state and presenters execute unchanged.
The list/detail endpoint ports deliberately model deterministic public paging responses;
server storage/refresh/codec correctness is covered separately by A's storage regressions.
This helper no longer imports a concurrent storage regression's setUp/handler implementation.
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


class OperatorUIFixture(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        for name in ['UIRequestWaitLogic', 'OperatorReadWaitLogic', 'OperatorCommandWaitLogic', 'OperatorAssetActionUILogic', 'OperatorAccountFieldCatalogLogic', 'OperatorInspectionPolicyLogic',
                     'OperatorPlayerDirectoryLogic', 'OperatorPlayerDetailLogic',
                     'OperatorAccountPresenterLogic', 'OperatorPlayerManagementUILogic',
                     'OperatorWorkspaceUILogic', 'OperatorWorkspaceViewSupportLogic', 'GlobalMailComposeUILogic',
                     'PaidRandomConsumablePolicyLogic']:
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
            -- Isolated native formatting port; exact source timestamps remain visible in legacy assertions.
            DateTime=setmetatable({UtcNow={Elapsed=100000}}, {__call=function(_,value,month,day)
                if day then return {Elapsed=0} end
                return {Elapsed=value,ToFormattedString=function()return tostring(value-32400000)end}
            end})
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
            admin.ConfirmPopup = { Enable = false }
            admin.KeyInput = { Text = "" }
            admin.ValueInput = { Text = "" }
            admin.CanInspectAccount = true
            admin.RefreshSelection = function() end
            admin.Control = function() return nil end
            workspace.PageId = "ACCOUNTS"
            workspace.VisitId = 1
            workspace:Install({
                GetPendingSupportProfile = function() return admin.PendingSupportProfile end,
                SetPendingSupportProfile = function(value) admin.PendingSupportProfile = value end,
                CanInspect = function() return admin.CanInspectAccount end,
                ReadVisible = function() return admin.ScreenRoot.Enable and admin._T.authUnavailable~=true end,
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
        ''')

        self.h.lua.execute(ENDPOINT_PORTS)
        install_native_localization(self.h)


ENDPOINT_PORTS = r'''
    -- Pure public endpoint ports: never invoke storage, mail, mutations or the production refresh worker.
    ui.IdentityText={Entity={Enable=false},Text=''} ui.ColumnText={Entity={Enable=false},Text=''}
    local originalInstall=install
    function install(count,mode)
        originalInstall(count,mode)
        workspace:ClearReadCache()
        workspace.RowOffset=0 workspace.ForwardPages={} workspace.Section='summary' workspace.ProfileCode=''
        workspace._T.accountScanCursor='' workspace._T.detailQueryKey='' workspace._T.accountQueryKey=''
        workspace._T.actionPresentationKey=nil
        ui:ClearRequests()
    end
    function endpoint_envelope(id, result)
        lastEnvelope={ok=result.ok~=false,code=result.code or 'OK',clientActionId=id,payloadJson=_HttpService:JSONEncode(result)}
    end
    function endpoint_signature(request)
        return _HttpService:JSONEncode({request.searchField,request.searchValue,request.sortField,request.sortDirection,request.filters})
    end
    function endpoint_list(request)
        if not allowRead then return {ok=false,code='OPERATOR_FORBIDDEN'} end
        local signature=endpoint_signature(request)
        local q=directory.Queries.operator
        local cursor=request.cursor or ''
        local first=1
        if cursor=='' and request.refreshMode=='AUTO' and q~=nil and q.signature==signature and not q.complete then
            -- A bounded refresh candidate continues without changing the displayed PAGE snapshot.
        elseif cursor=='' then
            q={snapshotId=_UtilLogic:NewGuid(),signature=signature,request=request,matches={},discovered=0,complete=false}
            for code,summary in pairs(db) do
                if not failCodes[code] and directory:Matches(summary,request) then table.insert(q.matches,summary) end
            end
            directory:SortMatches(q.matches,request.sortField or 'expeditionLevel',request.sortDirection or 'desc')
            directory.Queries.operator=q
        elseif q==nil or q.signature~=signature then return {ok=false,code='SNAPSHOT_EXPIRED'}
        elseif cursor:sub(1,5)=='PAGE:' then
            local snap,index=cursor:match('^PAGE:([^:]+):(%d+)$')
            if snap~=q.snapshotId then return {ok=false,code='SNAPSHOT_EXPIRED'} end
            first=tonumber(index) or 1
        elseif cursor~=q.scanCursor then return {ok=false,code='SNAPSHOT_EXPIRED'} end
        if not q.complete then
            local before=q.discovered
            q.discovered=math.min(#stores,q.discovered+8)
            readCount=readCount+q.discovered-before
            q.complete=q.discovered>=#stores
            if not q.complete then
                q.scanCursor='SCAN:'..q.snapshotId..':'..q.discovered
                return {ok=true,rows={},querySnapshotId=q.snapshotId,nextCursor=q.scanCursor,provisional=true,
                    knownMatchedCount=0,exactResult=false,coverage={state='SCAN_IN_PROGRESS',enumerationComplete=false,readFailures=0,discoveredStores=q.discovered}}
            end
        end
        local rows={}
        local size=request.pageSize or 25
        for index=first,math.min(#q.matches,first+size-1) do table.insert(rows,directory:PublicRow(q.matches[index])) end
        local nextCursor=first+size<=#q.matches and ('PAGE:'..q.snapshotId..':'..(first+size)) or ''
        return {ok=true,rows=rows,querySnapshotId=q.snapshotId,nextCursor=nextCursor,provisional=false,
            globalSortComplete=true,exactResult=true,totalMatchedCount=#q.matches,knownMatchedCount=#q.matches,
            coverage={state='SCAN_COMPLETE',enumerationComplete=true,readFailures=0,verifiedAccounts=#stores}}
    end
    function endpoint_detail(request)
        if not allowRead then return {ok=false,code='OPERATOR_FORBIDDEN'} end
        local profile=request.targetProfileCode
        local bucket=detail.Snapshots.operator
        local snapshot=request.snapshotId or ''
        if snapshot~='' and (bucket==nil or bucket.snapshotId~=snapshot or bucket.profile~=profile or bucket.expires<_UtilLogic.ElapsedSeconds) then
            return {ok=false,code='SNAPSHOT_EXPIRED'}
        end
        if snapshot=='' or request.refreshMode=='FORCE' then
            local read=_OperatorAccountReadAdapterLogic:ReadDomains(profile)
            if not read.ok then return read end
            bucket={read=read,profile=profile,snapshotId=_UtilLogic:NewGuid(),expires=_UtilLogic.ElapsedSeconds+120}
            detail.Snapshots.operator=bucket
        end
        local result=_OperatorAccountReadAdapterLogic:SectionRows(bucket.read,request.section or 'summary',request.cursor or '',request.pageSize or 25)
        result.snapshotId=bucket.snapshotId result.targetProfileCode=profile
        result.observedAtUtcMs=bucket.read.observedAtUtcMs
        return result
    end
    _GameRequestBridgeFeatureLogic.RequestListOperatorPlayers=function(_,b,raw,id)
        listCalls=listCalls+1
        endpoint_envelope(id,endpoint_list(_HttpService:JSONDecode(raw)))
    end
    _GameRequestBridgeFeatureLogic.RequestGetOperatorPlayerDetail=function(_,b,raw,id)
        detailCalls=detailCalls+1
        lastDetailRequest=_HttpService:JSONDecode(raw)
        if forceSecondExpire and detailCalls>=3 then endpoint_envelope(id,{ok=false,code='SNAPSHOT_EXPIRED'}) return end
        endpoint_envelope(id,endpoint_detail(lastDetailRequest))
    end
'''
