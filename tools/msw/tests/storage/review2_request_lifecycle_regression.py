"""Actual server request bodies across yielding IO and expired engine handles.

The component proxy rejects property access after destruction, unlike an ordinary
Lua table. This is host fault injection, not an actual network disconnect test.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
LOCAL_DEPS = ROOT / ".builder-work" / "ui-review-deps"
if LOCAL_DEPS.is_dir():
    sys.path.insert(0, str(LOCAL_DEPS))
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class RequestLifecycleRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = create_harness()
        cls.lua = cls.h.lua
        cls.h.load_class("PlayerSaveCoordinatorComponent", {"RunAccountOperation", "RunSerializedSave", "IncludeBufferedExploration"})
        cls.h.load_class("GameRequestBridgeSessionLogic", {"RequestLoad"})
        cls.h.load_class("GameRequestBridgeComponent", {"ScheduleLoadRetry", "SendLoadRecovery", "AdvanceLoadRecovery", "CancelLoadRetry",
                                                        "NoteRequestAdmission"})

    def setUp(self):
        self.lua.execute("""
            support = _GameRequestBridgeSupportLogic
            support._T = {}
            destroyed, blocked, queuedCalls = false, 0, 0
            security_error_logs = {}
            -- The queue records admission on the real bridge just before business code runs (48d8d0854).
            fields = {_T={}, NoteRequestAdmission=_GameRequestBridgeComponent.NoteRequestAdmission,
                AdmissionRow=_GameRequestBridgeComponent.AdmissionRow}
            bridge = setmetatable({}, {
                __index=function(self, key)
                    assert(not destroyed, 'read after bridge destruction: '..key)
                    return fields[key]
                end,
                __newindex=function(self, key, value)
                    assert(not destroyed, 'write after bridge destruction: '..key)
                    fields[key] = value
                end
            })
            isvalid = function(value)
                if value == bridge then return not destroyed end
                return value ~= nil
            end
            manager = {_T={},RequestReady=true,
                BlockUnsafeSaves=function(self, reason)
                    blocked = blocked + 1
                    self.RequestReady = false
                end}
            coordinator = setmetatable({_T={},OperationInProgress=false, WriteInProgress=false, Closing=false},
                {__index=_PlayerSaveCoordinatorComponent})
            coordinator.GetDirtyKeys=function() return {} end -- No exploration domain in this request/exception fixture.
            owner = {Id='review-account', PlayerComponent={UserId='review-user'},
                GetComponent=function(self, name)
                    return ({['script.GameRequestBridgeComponent']=bridge,
                        ['script.PlayerDBManagerComponent']=manager,
                        ['script.PlayerSaveCoordinatorComponent']=coordinator})[name]
                end}
            fields.Entity, coordinator.Entity = owner, owner
            _UserService = {GetUserEntityByUserId=function(self, id)
                return id == 'review-user' and owner or nil
            end}
            _PersistenceRuntimePolicyCatalogLogic.GetRequestRateLimitSpec = function()
                return {maxCalls=100, refillPerSecond=100}
            end
            _PersistenceRuntimePolicyCatalogLogic.GetInteger = function() return 100 end
            _PersistenceRuntimePolicyCatalogLogic.GetClientLoadPollPolicy = function()
                return {maxAttempts=20, delayMs=500, millisecondsPerSecond=1000}
            end
            start_request = function(throws)
                running = coroutine.create(function()
                    support:RunRequest(bridge, 'review-user', 'first', function()
                        fields._T.authorizedRequestId = 'first-request'
                        coroutine.yield()
                        if throws then error('private request payload') end
                    end)
                end)
                local ok, err = coroutine.resume(running)
                assert(ok, tostring(err))
                support:RunRequest(bridge, 'review-user', 'second', function()
                    queuedCalls = queuedCalls + 1
                end)
            end
            finish_request = function()
                local ok, err = coroutine.resume(running)
                assert(ok, tostring(err))
                assert(coroutine.status(running) == 'dead')
                assert(next(support._T.requestQueues) == nil, 'completed request leaked its account queue')
            end
        """)

    def test_operator_admission_failure_replies_without_executing(self):
        self.lua.execute("""
            local replies, calls = {}, 0
            fields.SendTrackedResult = function(self, operation, ok, code, message, payload, version, id, user)
                table.insert(replies, {operation=operation, ok=ok, code=code, id=id, user=user})
            end
            _PersistenceRuntimePolicyCatalogLogic.GetRequestRateLimitSpec = function()
                return {maxCalls=0, refillPerSecond=1}
            end
            for _, name in ipairs({'RequestListOperatorPlayers','RequestListOperatorAudit',
                'RequestExecuteOperatorForm','RequestCommitOperatorAccountReset','RequestExecuteOperatorCommand'}) do
                support:RunOperatorRequest(bridge, 'review-user', name, 'op-request', function() calls=calls+1 end)
                local r=replies[#replies]
                assert(r.operation==string.sub(name,8) and r.code=='RATE_LIMITED' and not r.ok)
                assert(r.id=='op-request' and r.user=='review-user')
            end
            assert(#replies==5 and calls==0 and blocked==0)
        """)

    def test_operator_queue_full_and_account_busy_reply_to_exact_request(self):
        self.lua.execute("""
            local replies, calls = {}, 0
            fields.SendTrackedResult = function(self, operation, ok, code, message, payload, version, id, user)
                assert(operation=='ListOperatorPlayers' and not ok and code=='ACCOUNT_BUSY' and user=='review-user')
                table.insert(replies,id)
            end
            local queued={}
            for i=1,support:GetOperationsPolicy().REQUEST_QUEUE_MAX do queued[i]={} end
            support._T.requestQueues={[owner.Id]={items=queued,dropped=0}}
            support:RunOperatorRequest(bridge,'review-user','RequestListOperatorPlayers','queue-full',function()calls=calls+1 end)
            assert(#replies==1 and replies[1]=='queue-full')
            support._T.requestQueues={}
            coordinator.RunAccountOperation=function() return {ok=false,code='ACCOUNT_BUSY'} end
            support:RunOperatorRequest(bridge,'review-user','RequestListOperatorPlayers','account-busy',function()calls=calls+1 end)
            assert(#replies==2 and replies[2]=='account-busy' and calls==0 and blocked==0)
            assert(next(support._T.requestQueues)==nil)
        """)

    def test_operator_busy_reply_does_not_target_departed_bridge_or_repeat_success(self):
        self.lua.execute("""
            local replies=0
            fields.SendTrackedResult=function()replies=replies+1 end
            support:RunOperatorRequest(bridge,'review-user','RequestListOperatorPlayers','normal',function()
                fields.SendTrackedResult()
            end)
            assert(replies==1)
            coordinator.RunAccountOperation=function() destroyed=true;return {ok=false,code='ACCOUNT_BUSY'}end
            support:RunOperatorRequest(bridge,'review-user','RequestListOperatorPlayers','departed',function()error('not entered')end)
            assert(replies==1 and next(support._T.requestQueues)==nil)
        """)

    def test_operator_exception_returns_correlated_uncertainty_and_preserves_save_block(self):
        self.lua.execute("""
            local replies, calls = {}, 0
            local observations=0
            _OperatorAccountInspectionLogic={ObserveOperations=function() observations=observations+1 end,
                CaseObserveResponse=function() observations=observations+1 end}
            fields.SendTrackedResult = _GameRequestBridgeComponent.SendTrackedResult
            fields.BuildSnapshotDomainStamp = function() return '' end
            fields.ReceiveVersionedResult = function(self, operation, ok, code, message, payload, version, id, stamp, user)
                table.insert(replies,{operation=operation,ok=ok,code=code,id=id,user=user,payload=payload})
            end
            support:RunOperatorRequest(bridge,'review-user','RequestExecuteOperatorForm','exception-1',function()
                calls=calls+1; error('private operational input')
            end)
            assert(calls==1 and #replies==1 and blocked==1)
            assert(observations==0,'emergency feedback added persisted observation work')
            assert(replies[1].operation=='ExecuteOperatorForm' and replies[1].id=='exception-1')
            assert(replies[1].code=='OPERATOR_RESULT_UNCONFIRMED' and not replies[1].ok)
            assert(_HttpService:JSONDecode(replies[1].payload).effectState=='UNCONFIRMED')
            assert(not string.find(replies[1].payload,'private',1,true))
            assert(next(support._T.requestQueues)==nil and fields._T.operatorReplyRequest=='')
        """)

    def test_operator_exception_after_response_does_not_replace_confirmed_result(self):
        self.lua.execute("""
            local replies = {}
            fields.SendTrackedResult = _GameRequestBridgeComponent.SendTrackedResult
            fields.BuildSnapshotDomainStamp = function() return '' end
            fields.ReceiveVersionedResult = function(self, operation, ok, code, message, payload, version, id)
                table.insert(replies,{code=code,id=id})
            end
            support:RunOperatorRequest(bridge,'review-user','RequestExecuteOperatorForm','confirmed-1',function()
                bridge:SendTrackedResult('ExecuteOperatorForm',true,'COMMITTED','','{}',1,'confirmed-1','review-user')
                error('failure after response')
            end)
            assert(#replies==1 and replies[1].code=='COMMITTED' and blocked==1)
            assert(fields._T.operatorReplyRequest=='' and not fields._T.operatorReplySent)
        """)

    def test_load_busy_response_retries_same_request_id_then_succeeds(self):
        self.lua.execute("""
            senderUserId = 'review-user'
            loadResponses = {}
            fields.SendTrackedResult = function(self, operation, ok, code, message, payload, version, id, user)
                assert(operation == 'Load' and user == 'review-user')
                table.insert(loadResponses, {ok=ok, code=code, payload=payload, id=id})
            end
            manager.LoadComplete, manager.LoadSucceeded = true, true
            manager.BuildBootstrapClientSnapshotJson = function() return '{"ready":true}' end
            _TransferMarketApplicationLogic = {
                ReconcileBids=function() end, ReconcileReleaseOutbox=function() end
            }
            _PersistenceRuntimePolicyCatalogLogic.GetClientLoadPollPolicy = function()
                return {maxAttempts=20, delayMs=500, millisecondsPerSecond=1000}
            end
            support.AuthorizeBootstrap = function() return 'OK' end
            local originalGetComponent = owner.GetComponent
            owner.GetComponent = function(self, name)
                if name == 'script.PlayerRunStateComponent' then
                    return {GetData=function() return {version=7} end}
                end
                return originalGetComponent(self, name)
            end
            local requestId = 'load-busy-0001'
            coordinator.OperationInProgress = true
            wait = function() end
            _GameRequestBridgeSessionLogic:RequestLoad(bridge, requestId, false)
            assert(#loadResponses == 1 and not loadResponses[1].ok)
            assert(loadResponses[1].code == 'LOAD_NOT_READY' and loadResponses[1].id == requestId)
            local policy = _HttpService:JSONDecode(loadResponses[1].payload).retryPolicy
            assert(policy.maxAttempts == 20 and policy.delayMs == 500)
            assert(not coordinator.WriteInProgress and next(support._T.requestQueues) == nil)

            _TimerService = {SetTimerOnce=function() error('NATIVE_TIMER_NOT_REQUIRED') end}
            local client = setmetatable({_T={}, RequestLoadThroughPort=function(self, id)
                _GameRequestBridgeSessionLogic:RequestLoad(bridge, id, false)
            end}, {__index=_GameRequestBridgeComponent})
            assert(client:ScheduleLoadRetry(requestId, policy))
            coordinator.OperationInProgress = false
            client:AdvanceLoadRecovery(12)
            assert(#loadResponses == 2 and loadResponses[2].ok and loadResponses[2].code == 'OK')
            assert(loadResponses[2].id == requestId)
            assert(not coordinator.OperationInProgress and next(support._T.requestQueues) == nil)
            assert(blocked == 0)
        """)

    def test_load_normal_and_invoked_failure_never_gain_busy_reply(self):
        self.lua.execute("""
            senderUserId = 'review-user'
            local responses = {}
            fields.SendTrackedResult = function(self, operation, ok, code, message, payload, version, id, user)
                table.insert(responses, {operation=operation, ok=ok, code=code, id=id})
            end
            manager.LoadComplete, manager.LoadSucceeded = true, true
            manager.BuildBootstrapClientSnapshotJson = function() return '{"ready":true}' end
            _TransferMarketApplicationLogic = {
                ReconcileBids=function() end, ReconcileReleaseOutbox=function() end
            }
            support.AuthorizeBootstrap = function() return 'OK' end
            local originalGetComponent = owner.GetComponent
            owner.GetComponent = function(self, name)
                if name == 'script.PlayerRunStateComponent' then
                    return {GetData=function() return {version=7} end}
                end
                return originalGetComponent(self, name)
            end
            _GameRequestBridgeSessionLogic:RequestLoad(bridge, 'load-normal-0001', false)
            assert(#responses == 1 and responses[1].ok and responses[1].id == 'load-normal-0001')
            manager.LoadComplete = false
            _GameRequestBridgeSessionLogic:RequestLoad(bridge, 'load-not-ready-0001', false)
            assert(#responses == 2 and not responses[2].ok)
            assert(responses[2].code == 'LOAD_NOT_READY' and responses[2].id == 'load-not-ready-0001')
            manager.LoadComplete = true
            _TransferMarketApplicationLogic.ReconcileBids = function() error('injected post-invoke failure') end
            _GameRequestBridgeSessionLogic:RequestLoad(bridge, 'load-failed-0001', false)
            assert(#responses == 2, 'executed failure must not fabricate an ACCOUNT_BUSY response')
            assert(blocked == 1 and not manager.RequestReady)
        """)

    def test_load_busy_after_bridge_destroy_sends_no_stale_result(self):
        self.lua.execute("""
            senderUserId = 'review-user'
            local responses = 0
            fields.SendTrackedResult = function() responses = responses + 1 end
            manager.LoadComplete, manager.LoadSucceeded = true, true
            coordinator.OperationInProgress = true
            local waited = false
            wait = function()
                if not waited then destroyed, waited = true, true end
            end
            _GameRequestBridgeSessionLogic:RequestLoad(bridge, 'load-stale-0001', false)
            assert(waited and responses == 0 and blocked == 0)
            assert(next(support._T.requestQueues) == nil)
        """)

    def test_load_busy_after_session_replacement_and_other_rpc_send_no_load_result(self):
        self.lua.execute("""
            senderUserId = 'review-user'
            local responses, invoked = 0, false
            fields.SendTrackedResult = function() responses = responses + 1 end
            manager.LoadComplete, manager.LoadSucceeded = true, true
            coordinator.OperationInProgress = true
            wait = function() end
            support:RunRequest(bridge, 'review-user', 'RequestSetSquad', function()
                invoked = true
            end)
            assert(not invoked and responses == 0)
            local moved = false
            wait = function()
                if not moved then
                    moved = true
                    _UserService.GetUserEntityByUserId = function() return {Id='new-session'} end
                end
            end
            _GameRequestBridgeSessionLogic:RequestLoad(bridge, 'load-replaced-0001', false)
            assert(moved and responses == 0 and blocked == 0)
            assert(next(support._T.requestQueues) == nil)
        """)

    def test_disconnect_after_yield_releases_queue_without_dereferencing_dead_bridge(self):
        self.lua.execute("""
            start_request(false)
            support:ReleaseRequestState(owner)
            destroyed = true
            finish_request()
            assert(queuedCalls == 0 and blocked == 0)
            assert(next(support._T.requestRateBuckets) == nil)
        """)

    def test_stale_waiter_is_checked_before_any_component_property_access(self):
        self.lua.execute("""
            start_request(false)
            -- Model the engine removing handles while a queued operation is waiting.
            destroyed = true
            finish_request()
            assert(queuedCalls == 0 and blocked == 0)
        """)

    def test_application_failure_during_disconnect_still_isolates_uncertain_state(self):
        self.lua.execute("""
            start_request(true)
            support:ReleaseRequestState(owner)
            destroyed = true
            finish_request()
            assert(blocked == 1 and not manager.RequestReady)
            assert(not table.concat(security_error_logs, '|'):find('private request payload', 1, true))
        """)

    def test_live_waiters_keep_fifo_and_authorized_id_is_cleared(self):
        self.lua.execute("""
            start_request(false)
            assert(queuedCalls == 0)
            finish_request()
            assert(queuedCalls == 1 and fields._T.authorizedRequestId == '')
            assert(blocked == 0)
        """)

    def test_account_exception_does_not_stringify_error_objects_or_leak_payloads(self):
        self.lua.execute("""
            local details = {"private account payload", setmetatable({}, {
                __tostring = function() error("error formatting must not run") end
            })}
            for _, detail in ipairs(details) do
                manager.RequestReady = true
                local result = coordinator:RunAccountOperation("REGRESSION", false, function()
                    error(detail)
                end)
                assert(not result.ok and result.code == "ACCOUNT_OPERATION_EXCEPTION")
                assert(not coordinator.OperationInProgress and not manager.RequestReady)
            end
            assert(blocked == 2)
            local logs = table.concat(security_error_logs, '|')
            assert(not logs:find('private account payload', 1, true))
            assert(logs:find('ACCOUNT_OPERATION_EXCEPTION reason=REGRESSION', 1, true))
        """)

    def test_operator_self_reclaim_and_restore_enter_target_boundary_once(self):
        self.lua.execute("""
            for _, request in ipairs({'RequestCommitOperatorAction', 'RequestCommitOperatorRestore', 'RequestCommitOperatorAccountReset', 'RequestResumeOperatorOperation'}) do
                local applied = false
                support:RunRequest(bridge, 'review-user', request, function()
                    assert(not coordinator.OperationInProgress, 'actor lock must not nest target lock')
                    local result = coordinator:RunAccountOperation('OPERATOR_TARGET', true, function()
                        assert(coordinator.OperationInProgress)
                        applied = true
                        return {ok=true}
                    end)
                    assert(result.ok)
                end)
                assert(applied and not coordinator.OperationInProgress)
                assert(next(support._T.requestQueues) == nil)
            end
            support:RunRequest(bridge, 'review-user', 'RequestBuyItem', function()
                assert(coordinator.OperationInProgress, 'ordinary account writes stay serialized')
            end)
        """)

    def test_operator_target_request_exception_still_blocks_unsafe_save(self):
        self.lua.execute("""
            support:RunRequest(bridge, 'review-user', 'RequestCommitOperatorAction', function()
                error('private operator request')
            end)
            assert(blocked == 1 and not manager.RequestReady)
            assert(next(support._T.requestQueues) == nil)
            assert(not table.concat(security_error_logs, '|'):find('private operator request', 1, true))
        """)

    def test_save_exception_does_not_stringify_error_objects_or_leak_payloads(self):
        self.lua.execute("""
            local details = {"private save payload", setmetatable({}, {
                __tostring = function() error("error formatting must not run") end
            })}
            manager.LoadComplete, manager.LoadSucceeded = true, true
            for _, detail in ipairs(details) do
                manager.RequestReady = true
                coordinator.WriteAtomicKeysAndWait = function() error(detail) end
                local saved = coordinator:RunSerializedSave({"Resources"}, "REGRESSION", nil, true)
                assert(not saved and not coordinator.WriteInProgress and not manager.RequestReady)
            end
            assert(blocked == 2)
            local logs = table.concat(security_error_logs, '|')
            assert(not logs:find('private save payload', 1, true))
            assert(logs:find('DE-PERSIST SAVE_EXCEPTION', 1, true))
        """)


if __name__ == '__main__':
    unittest.main(verbosity=2)
