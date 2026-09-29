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

    def setUp(self):
        self.lua.execute("""
            support = _GameRequestBridgeSupportLogic
            support._T = {}
            destroyed, blocked, queuedCalls = false, 0, 0
            security_error_logs = {}
            fields = {_T={}}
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
            manager = {RequestReady=true,
                BlockUnsafeSaves=function(self, reason)
                    blocked = blocked + 1
                    self.RequestReady = false
                end}
            coordinator = setmetatable({OperationInProgress=false, WriteInProgress=false, Closing=false},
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
            for _, request in ipairs({'RequestCommitOperatorAction', 'RequestCommitOperatorRestore', 'RequestResumeOperatorOperation'}) do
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
