"""Run authored display presence queries with explicit native instance/user ports.

Synthetic instance delivery tests are not a published multi-server playtest.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
sys.path.insert(0, str(ROOT / "tools/msw/tests/ui"))
from mlua_test_harness import create_harness
from operator_ui_fixture import bind_handlers
import operator_workspace_regression as workspace_fixture


class OperatorPresenceServerTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class("OperatorPlayerPresenceLogic")
        self.h.load_class("OperatorInspectionPolicyLogic", {"IsProfileCode"})
        self.h.load_class("OperatorProfileCodeLogic")
        bind_handlers(self.h, "OperatorPlayerPresenceLogic")
        self.h.lua.execute(r'''
            policy = _OperationsPolicyCatalogLogic:GetRules()
            presence = _OperatorPlayerPresenceLogic
            SendEventRequestResultCode = { OK = 0, ResourceExhausted = 1000005 }
            OperatorPresenceEvent = function() return { IsReply = false } end
            _OperatorFeatureGateSupportLogic = { IsEnabled = function() return featureEnabled end }
            _OperatorAuthorizationLogic = {
                ResolveCapability = function() return { ok = allowRead, code = allowRead and "OK" or "FORBIDDEN" } end }
            _GameRequestBridgeSupportLogic.AuthorizeRead = function()
                if replaceDuringAuth then currentOwner = {} end
                return "OK"
            end
            _UtcSchedulePolicyLogic = { NowUtcMs = function() return 100000 end }
            owner = {}
            -- Narrow reply capability shape built by GameRequestBridgeOperatorLogic:GetPlayerPresence.
            bridge = { Entity = owner, EncodeJsonSafe = function(_, v) return _HttpService:JSONEncode(v) end,
                IsValid = function(self) return isvalid(self) end,
                AuthorizeRead = function(_, user, id) return _GameRequestBridgeSupportLogic:AuthorizeRead(nil, user, id) end,
                SendTrackedResult = function(_, action, ok, code, message, raw, version, id, user)
                    last = { action = action, ok = ok, code = code, id = id, user = user,
                        body = raw ~= "" and _HttpService:JSONDecode(raw) or nil }
                end }
            _UserService = {
                GetUserEntityByUserId = function() return currentOwner end,
                GetUserByProfileCode = function(_, profile)
                    if localFails then error("native lookup failed") end
                    return localUsers[profile]
                end }
            _WorldInstanceService = { WorldInstanceId = "A",
                GetWorldInstanceInfoPagesAsync = function(_, callback)
                    enumCalls = enumCalls + 1
                    enumCallback = callback
                end,
                RequestSendEventToAllWorldInstancesAsync = function(_, event, callback)
                    broadcastCalls = broadcastCalls + 1
                    queryEvent, sendCallback = event, callback
                end,
                RequestSendEventToWorldInstanceAsync = function(_, event, id, callback)
                    peerReply, peerDestination = event, id
                    callback(0, event)
                end }
            Environment.IsPublishedPlay = function() return published end
            function resetPresence()
                presence:OnEndPlay()
                _UtilLogic.ElapsedSeconds = 100
                currentOwner = owner
                localUsers, localFails = {}, false
                allowRead, featureEnabled, replaceDuringAuth = true, true, false
                published = true
                last, enumCallback, queryEvent, sendCallback, peerReply = nil, nil, nil, nil, nil
                enumCalls, broadcastCalls = 0, 0
            end
            function request(id, profiles)
                presence:Request(bridge, "operator", profiles or { "PROFILE01", "PROFILE02" }, id or "presence-test")
                return presence.Pending.operator
            end
            function enumerate(groups, failMove)
                local page = 1
                local pages = { IsLastPage = #groups == 1 }
                pages.GetCurrentPageDatas = function()
                    local rows = {}
                    for _, id in ipairs(groups[page]) do table.insert(rows, { Id = id }) end
                    return rows
                end
                pages.MoveToNextPageAndWait = function()
                    if failMove == "throw" then error("native page failed") end
                    if failMove then return false end
                    page = page + 1
                    pages.IsLastPage = page == #groups
                    return true
                end
                enumCallback(true, pages)
            end
            function reply(instance, online, complete, queryId, requester)
                local states = { PROFILE01 = online == true, PROFILE02 = false }
                presence:OnPresenceEvent({ QueryId = queryId or queryEvent.QueryId,
                    RequesterInstanceId = requester or "A", ResponderInstanceId = instance,
                    IsReply = true, BodyJson = _HttpService:JSONEncode({ states = states, complete = complete ~= false }) })
            end
            function finish()
                _UtilLogic.ElapsedSeconds = 109
                presence:OnUpdate(9)
                assert(last ~= nil and last.action == "GetOperatorPlayerPresence")
                return last.body
            end
            resetPresence()
        ''')

    def test_maker_uses_local_native_membership_without_release_api(self):
        self.h.lua.execute(r'''
            published = false; localUsers.PROFILE01 = {}
            request()
            assert(enumCalls == 0 and broadcastCalls == 0 and presence.Pending.operator == nil)
            assert(last.body.coverageComplete and last.body.rows[1].presence == "ONLINE")
            assert(last.body.rows[2].presence == "OFFLINE")
            resetPresence(); published = false; localFails = true; request()
            assert(not last.body.coverageComplete and last.body.rows[1].presence == "UNCONFIRMED")
        ''')

    def test_all_native_pages_and_replies_are_required_for_offline(self):
        self.h.lua.execute(r'''
            request(); enumerate({ { "A" }, { "B", "C" } })
            assert(enumCalls == 1 and broadcastCalls == 1)
            sendCallback(SendEventRequestResultCode.OK, queryEvent)
            reply("B", true); reply("C", false)
            local result = finish()
            assert(result.coverageComplete and result.rows[1].presence == "ONLINE")
            assert(result.rows[2].presence == "OFFLINE" and result.refreshSeconds == 30)
            resetPresence(); request(); enumerate({ { "A" } }); sendCallback(0, queryEvent)
            assert(finish().rows[1].presence == "OFFLINE", "own instance must be counted")
        ''')

    def test_partial_coverage_keeps_verified_positives_and_unknown_negatives(self):
        self.h.lua.execute(r'''
            for _, failure in ipairs({ "missing", "enumeration", "move", "throw", "send", "local", "incomplete", "bound" }) do
                resetPresence(); localFails = failure == "local"; request()
                local oldLimit = policy.OPS_PRESENCE_INSTANCE_LIMIT
                if failure == "bound" then policy.OPS_PRESENCE_INSTANCE_LIMIT = 1 end
                if failure == "enumeration" then enumCallback(false, nil)
                else enumerate({ { "A" }, { "B", "C" } }, failure == "move" or (failure == "throw" and "throw")) end
                policy.OPS_PRESENCE_INSTANCE_LIMIT = oldLimit
                sendCallback(failure == "send" and 1000005 or 0, queryEvent)
                reply("B", true)
                if failure ~= "missing" then reply("C", false, failure ~= "incomplete") end
                local result = finish()
                assert(not result.coverageComplete, failure)
                assert(result.rows[1].presence == "ONLINE", failure)
                assert(result.rows[2].presence == "UNCONFIRMED", failure)
            end
        ''')

    def test_correlations_duplicates_departures_and_late_authority_changes(self):
        self.h.lua.execute(r'''
            request(); local oldEnum = enumCallback
            local old = presence.Pending.operator
            request("replacement"); oldEnum(true, nil)
            assert(broadcastCalls == 0 and presence.Pending.operator ~= old)
            enumerate({ { "A", "B" } }); sendCallback(0, queryEvent)
            reply("B", true, true, old.id)
            reply("B", true, true, nil, "other-requester")
            assert(presence.Pending.operator.replies.B == nil)
            reply("B", false); reply("B", true)
            assert(finish().rows[1].presence == "OFFLINE", "duplicate reply changed observation")
            reply("B", true); assert(last.body.rows[1].presence == "OFFLINE")
            resetPresence(); request(); enumerate({ { "A", "B" } }); sendCallback(0, queryEvent)
            reply("B", false); allowRead = false; finish()
            assert(not last.ok and last.code == "OPERATOR_FORBIDDEN")
            resetPresence(); request(); currentOwner = {}; _UtilLogic.ElapsedSeconds = 109; presence:OnUpdate(9)
            assert(last == nil and presence.Pending.operator == nil)
            resetPresence(); request(); replaceDuringAuth = true; _UtilLogic.ElapsedSeconds = 109; presence:OnUpdate(9)
            assert(last == nil, "authorization yield sent to a replacement actor")
            resetPresence(); request(); presence:OnUserLeave({UserId="operator"}); oldEnum = enumCallback
            oldEnum(true, nil); assert(presence.Pending.operator == nil and broadcastCalls == 0)
        ''')

    def test_malformed_targets_authority_and_pending_bound_are_rejected(self):
        self.h.lua.execute(r'''
            for _, profiles in ipairs({ {}, { "PROFILE01", "PROFILE01" }, { 4 }, { [2] = "PROFILE01" }, { "bad code" } }) do
                resetPresence(); request("invalid", profiles)
                assert(last and last.code == "ARGUMENT_INVALID" and enumCalls == 0)
            end
            resetPresence()
            local tooMany = {}
            for index=1, math.min(policy.OPS_PAGE_SIZE, policy.OPS_PRESENCE_TARGET_LIMIT)+1 do
                table.insert(tooMany, "PROFILE"..index)
            end
            request("too-many", tooMany); assert(last.code == "ARGUMENT_INVALID" and enumCalls == 0)
            resetPresence(); allowRead = false; request(); assert(last.code == "OPERATOR_FORBIDDEN" and enumCalls == 0)
            resetPresence(); featureEnabled = false; request(); assert(last.code == "FEATURE_DISABLED" and enumCalls == 0)
            resetPresence()
            for index=1, policy.OPS_PRESENCE_PENDING_LIMIT do presence.Pending["actor"..index] = {} end
            request(); assert(last.code == "RATE_LIMITED" and enumCalls == 0)
            presence:OnEndPlay(); assert(next(presence.Pending) == nil)
        ''')

    def test_peer_replies_use_native_targeted_event_without_db_reads(self):
        self.h.lua.execute(r'''
            localUsers.PROFILE01 = {}
            presence:OnPresenceEvent({ QueryId = "presence-peer", RequesterInstanceId = "B", IsReply = false,
                BodyJson = _HttpService:JSONEncode({ profiles = { "PROFILE01", "PROFILE02" } }) })
            assert(peerDestination == "B" and peerReply.IsReply and peerReply.ResponderInstanceId == "A")
            local body = _HttpService:JSONDecode(peerReply.BodyJson)
            assert(body.complete and body.states.PROFILE01 and not body.states.PROFILE02)
            assert(enumCalls == 0 and broadcastCalls == 0 and next(presence.Pending) == nil)
        ''')

    def test_real_rpc_adapter_rejects_invalid_json_and_target_shapes(self):
        self.h.load_class("GameRequestBridgeOperatorLogic", {"GetPlayerPresence"})
        self.h.lua.execute(r'''
            for _, raw in ipairs({ "{", "42", '{"profiles":"invalid"}', '{"profiles":[]}', '{"profiles":["PROFILE01","PROFILE01"]}' }) do
                resetPresence()
                _GameRequestBridgeOperatorLogic:GetPlayerPresence(bridge, "operator", raw, "rpc-presence")
                assert(last ~= nil and not last.ok and last.code == "ARGUMENT_INVALID" and enumCalls == 0, raw)
            end
            resetPresence(); published = false; localUsers.PROFILE01 = {}
            _GameRequestBridgeOperatorLogic:GetPlayerPresence(bridge, "operator",
                '{"profiles":["PROFILE01","PROFILE02"]}', "rpc-presence")
            assert(last.ok and last.id == "rpc-presence" and last.body.rows[1].presence == "ONLINE")
        ''')


class OperatorPresenceUITests(unittest.TestCase):
    def setUp(self):
        fixture = workspace_fixture.OperatorWorkspaceTests()
        fixture.setUp()
        self.h = fixture.h
        self.h.load_class("OperationsAdminUILogic", {"BuildPlayerContext"})
        self.h.lua.execute(r'''
            install(8, "normal"); workspace:RequestAccounts(""); finish_scan()
            admin.ScreenRoot = { Enable = true }; admin.CanInspectAccount = true
            -- The authored ScreenEnabled context also requires the admin screen to own the UI state (since 1cc6a43c).
            _UIScreenStateLogic.CurrentScreen = "OPERATIONS_ADMIN"
            ui:Install(admin:BuildPlayerContext())
            presenceCalls = 0
            _GameRequestBridgeFeatureLogic.RequestOperatorPlayerPresence = function(_, b, raw, id)
                presenceCalls = presenceCalls + 1
                presenceRequest, presenceId = _HttpService:JSONDecode(raw), id
            end
            function deliverPresence(id)
                local rows = {}
                for _, profile in ipairs(presenceRequest.profiles) do
                    table.insert(rows, { profileCode = profile, presence = "ONLINE" })
                end
                ui:OnPlayerPresence({ Topic="REQUEST_RESULT", Action="GetOperatorPlayerPresence",
                    PayloadJson=_HttpService:JSONEncode({ok=true, clientActionId=id or presenceId,
                        payloadJson=_HttpService:JSONEncode({rows=rows})}) })
            end
        ''')

    def test_visible_rows_refresh_without_rescan_and_stop_when_closed(self):
        self.h.lua.execute(r'''
            local calls, reads, cursor, history = listCalls, readCount, workspace.Cursor, workspace.PageStack
            ui:OnUpdate(0)
            assert(presenceCalls == 1 and #presenceRequest.profiles == 5)
            deliverPresence(); assert(workspace.Rows[1].presence == "ONLINE")
            ui:OnUpdate(29); assert(presenceCalls == 1)
            ui:OnUpdate(1); assert(presenceCalls == 2)
            assert(listCalls == calls and readCount == reads and workspace.Cursor == cursor and workspace.PageStack == history)
            assert(presenter:AccountCell(workspace.Rows[1], "state") == "접속 중")
            workspace.Rows[1].presence = "OFFLINE"
            assert(presenter:AccountCell(workspace.Rows[1], "state") == "미접속")
            ui:OnUpdate(10); assert(workspace.Rows[1].presence == "UNCONFIRMED")
            assert(presenter:AccountCell(workspace.Rows[1], "state") == "접속 미확인")
            ui.Context.ScreenEnabled = function() return false end
            ui:OnUpdate(60); assert(presenceCalls == 2 and ui._T.presenceRequestId == "")
            ui:OnEndPlay(); assert(ui._T.presenceTargets == nil)
        ''')

    def test_late_replies_cannot_cross_visible_windows_or_visits(self):
        self.h.lua.execute(r'''
            ui:OnUpdate(0); local old = presenceId
            workspace.RowOffset = 5
            deliverPresence(old)
            assert(workspace.Rows[6].presence ~= "ONLINE")
            ui:OnUpdate(0); assert(presenceCalls == 2 and #presenceRequest.profiles == 3)
            deliverPresence(old); assert(ui._T.presenceRequestId == presenceId)
            deliverPresence(); assert(workspace.Rows[6].presence == "ONLINE" and workspace.Rows[1].presence ~= "ONLINE")
            ui:OnUpdate(30); old = presenceId
            workspace.VisitId = workspace.VisitId + 1
            workspace.Rows[6].presence = "UNCONFIRMED"
            deliverPresence(old); assert(workspace.Rows[6].presence == "UNCONFIRMED")
            workspace.PageId = "CASE_LIST"; ui:OnUpdate(60)
            assert(ui._T.presenceRequestId == "")
            workspace.PageId = "ACCOUNTS"; ui.Context.CanInspect = function() return false end
            ui:OnUpdate(60); assert(presenceCalls == 3)
        ''')


if __name__ == "__main__":
    unittest.main()
