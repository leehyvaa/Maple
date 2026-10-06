"""Frozen body read failures must remain failures through mailbox refresh throttling.

Runs actual mailbox RPC projection, personal ingestion, frozen staging, shared reads,
receipt generation and UoW rollback/commit in the installed Lupa host harness.
Authenticated dispatch, native storage/atomic saves, entity and catalog services are
fixture ports; this does not exercise Maker, connection lifetime or live storage.
"""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw/tests/economy"))
import personal_mail_ack_regression as mail_fixture


class FrozenMailReadFailureRegression(unittest.TestCase):
    def setUp(self):
        self.fixture = mail_fixture.PersonalMailAckRegression()
        self.fixture.setUp()
        self.fixture.install_online_driver()
        self.fixture.install_frozen_delivery()
        self.h, self.lua = self.fixture.h, self.fixture.lua
        self.h.load_class("OperationalFlagBridgeValidatorLogic")
        self.h.load_class("GameRequestBridgeGeneralMailLogic")
        self.lua.execute("""
            bridge.Entity = owner
            _GameRequestBridgeSupportLogic.DispatchRead = function(_, requestBridge, kind, userId, requestId, invoke)
                assert(requestBridge == bridge and kind == 'GetGeneralMail' and userId == 'recipient')
                assert(manager.RequestReady and coordinator.OperationInProgress)
                mailboxResponse = invoke()
            end
            function requestMailbox()
                coordinator.OperationInProgress = true
                _GameRequestBridgeGeneralMailLogic:GetGeneralMail(bridge, 'recipient', 'frozen-read-request')
                coordinator.OperationInProgress = false
            end
            bodyReadFails, bodyReadAttempts = false, 0
            local nativeGet = globalStorage.GetAndWait
            globalStorage.GetAndWait = function(self, key)
                if string.sub(key, 1, 7) == 'opmail:' then
                    bodyReadAttempts = bodyReadAttempts + 1
                    if bodyReadFails then return 1000005, '' end
                end
                return nativeGet(self, key)
            end
            queuedDelivery = frozenDelivery('frozen-read')
            setQueue({queuedDelivery})
            originalMailbox, originalQueue = persistedMail, globalRaw
        """)

    def assert_failed_without_effects(self):
        response = self.lua.globals().mailboxResponse
        self.assertFalse(response.ok, "frozen body read error was returned as successful mailbox refresh")
        self.assertEqual(response.code, "MAIL_PAYLOAD_UNAVAILABLE")
        self.assertEqual(response.payloadJson, "")
        self.lua.execute("""
            assert(manager.RequestReady, 'read failure must not manufacture an unsafe account write')
            assert(mailCount() == 0 and saveAttempts == 0 and casAttempts == 0)
            assert(mail.PayloadJson == originalMailbox and persistedMail == originalMailbox)
            assert(globalRaw == originalQueue and #globalState().deliveries == 1)
            assert(globalState().receipts['frozen-read'] == nil and next(operatorReceipts) == nil)
            assert(mail._T.deliveryRefreshFailure.code == 'MAIL_PAYLOAD_UNAVAILABLE')
            assert(mail._T.deliveryRevision == nil, 'failed body read certified queue revision')
            assert(mail._T.deliveryNextReadElapsedSeconds == 0, 'failed refresh installed idle deadline')
        """)

    def test_body_resource_exhaustion_and_immediate_retry_remain_failures(self):
        self.lua.execute("bodyReadFails = true; requestMailbox()")
        self.assert_failed_without_effects()
        self.lua.execute("assert(getAttempts == 1 and bodyReadAttempts == 1)")
        for _ in range(3):
            self.lua.execute("requestMailbox()")
            self.assert_failed_without_effects()
        self.lua.execute("""
            assert(getAttempts == 1 and bodyReadAttempts == 1, 'immediate retry repeated storage reads')
            advanceTime(5000)
            requestMailbox()
            assert(getAttempts == 2 and bodyReadAttempts == 2)
        """)
        self.assert_failed_without_effects()

    def test_fresh_recovery_clears_failure_and_delivers_once(self):
        self.lua.execute("bodyReadFails = true; requestMailbox()")
        self.assert_failed_without_effects()
        self.lua.execute("""
            bodyReadFails = false
            advanceTime(4999)
            requestMailbox()
            assert(getAttempts == 1 and bodyReadAttempts == 1)
        """)
        self.assert_failed_without_effects()
        self.lua.execute("advanceTime(1); requestMailbox()")
        self.assert_normal_delivery()
        self.lua.execute("""
            assert(getAttempts == 2 and bodyReadAttempts == 2)
            assert(mail._T.deliveryRefreshFailure == nil)
            requestMailbox()
            assert(mailboxResponse.ok and getAttempts == 2 and bodyReadAttempts == 2)
            assert(mailCount() == 1 and saveAttempts == 1 and casAttempts == 1)
        """)

    def assert_normal_delivery(self):
        response = self.lua.globals().mailboxResponse
        self.assertTrue(response.ok)
        self.assertEqual(response.code, "OK")
        self.lua.execute("""
            local shown = _HttpService:JSONDecode(mailboxResponse.payloadJson)
            assert(#shown.mails == 1 and shown.mails[1].mailId == 'mail:frozen-read')
            assert(shown.mails[1].title == 'Frozen reward' and shown.mails[1].state == 'UNREAD')
            assert(mailCount() == 1 and saveAttempts == 1 and casAttempts == 1)
            assert(mail.PayloadJson == persistedMail and #globalState().deliveries == 0)
            assert(globalState().receipts['frozen-read'] ~= nil)
            assert(operatorReceipts['opsreceipt:v1:operation-frozen-read:MAIL_DELIVERED'] ~= nil)
        """)

    def test_normal_delivery_and_duplicate_queue_do_not_save_or_deliver_twice(self):
        self.lua.execute("requestMailbox()")
        self.assert_normal_delivery()
        self.lua.execute("""
            requestMailbox()
            assert(mailboxResponse.ok and getAttempts == 1 and bodyReadAttempts == 1)
            setQueue({queuedDelivery})
            advanceTime(5000)
            requestMailbox()
            assert(mailboxResponse.ok and getAttempts == 2 and bodyReadAttempts == 2)
            assert(mailCount() == 1 and saveAttempts == 1 and casAttempts == 2)
            assert(#globalState().deliveries == 0 and globalState().receipts['frozen-read'] ~= nil)
            assert(mail.PayloadJson == persistedMail)
        """)


if __name__ == "__main__":
    unittest.main(verbosity=2)
