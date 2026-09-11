"""Actual server request bodies across yielding IO and expired engine handles.

The component proxy rejects property access after destruction, unlike an ordinary
Lua table. This is host fault injection, not an actual network disconnect test.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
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
        cls.h.load_class("PlayerSaveCoordinatorComponent", {"RunAccountOperation"})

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


if __name__ == '__main__':
    unittest.main(verbosity=2)
