"""Run authored mailbox dispatch against the native empty-table JSON failure.

The JSON port rejects empty Lua tables on encode, as observed in Maker. Storage,
authorization and networking are explicit ports; no player data is written.
"""
import json
from pathlib import Path
import sys
import unittest
from lupa import lua_type

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class MailboxJsonResponseRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class("GameRequestBridgeSupportLogic", only={
            "JsonString", "StampMailboxResponse", "DispatchRead", "DispatchMutation"})
        self.h.load_class("GameRequestBridgeGeneralMailLogic", only={"Encode"})
        self.h.load_class("GameRequestBridgeMarketLogic", only={"RequestGetMarketMailbox"})
        self.h.load_class("TransferMarketApplicationLogic", only={"MailboxResult"})
        self.lua = self.h.lua
        http = self.lua.globals()._HttpService
        original_encode = http.JSONEncode

        def reject_empty(value):
            if lua_type(value) == "table":
                entries = list(value.items())
                if not entries:
                    raise RuntimeError("LuaTableToJsonType.UnknownType")
                for _, child in entries:
                    reject_empty(child)

        def native_encode(receiver, value):
            reject_empty(value)
            return original_encode(receiver, value)

        http.JSONEncode = native_encode
        self.lua.execute("""
            support = _GameRequestBridgeSupportLogic
            authCode = "OK"
            support.AuthorizeRead = function() return authCode end
            support.AuthorizeMutation = function() return authCode end
            support.IsCallerBridge = function() return true end
            support.IsRequestEnvelope = function() return true end
            support.RunRequest = function(_, bridge, user, operation, invoke) invoke() end
            senderUserId = "recipient"
            bridge = {Entity = {}, SendApplicationResult = function(_, operation, result, user)
                response, responseOperation, responseUser = result, operation, user
            end, SendLegacyResult = function(_, operation, ok, code, message, raw, version, user)
                response = {ok=ok,code=code,payloadJson=raw,version=version}
            end}
            function dispatch(raw, operation, mutation, ok, code, requestId)
                local invoke = function() return {ok=ok,code=code,payloadJson=raw,version=2} end
                if mutation then support:DispatchMutation(bridge,operation,"recipient",requestId,invoke)
                else support:DispatchRead(bridge,operation,"recipient",requestId,invoke) end
                return response.payloadJson
            end
        """)

    def dispatch(self, raw, operation="GetGeneralMail", mutation=False,
                 ok=True, code="OK", request_id="query-1"):
        encoded = self.lua.globals().dispatch(raw, operation, mutation, ok, code, request_id)
        return json.loads(encoded), self.lua.globals().response

    def test_old_decode_encode_reproduces_native_error(self):
        raw = self.lua.eval('_GameRequestBridgeGeneralMailLogic:Encode({},"query-1")')
        http = self.lua.globals()._HttpService
        with self.assertRaisesRegex(RuntimeError, "UnknownType"):
            http.JSONEncode(http, http.JSONDecode(http, raw))
        payload, result = self.dispatch(raw, ok=False, code="FEATURE_DISABLED")
        self.assertEqual(payload["mails"], [])
        self.assertEqual(payload["requestId"], "query-1")
        self.assertFalse(result.ok)
        self.assertEqual(result.code, "FEATURE_DISABLED")
        self.assertEqual(result.payloadJson, raw)

    def test_empty_and_nested_containers_survive_reads_and_mutations(self):
        source = {"mails": [], "extra": {}, "nested": [{"array": [], "map": {}}]}
        raw = json.dumps(source, separators=(",", ":"))
        for operation in ("GetGeneralMail", "ReadGeneralMail", "ClaimGeneralMail", "ClaimAllGeneralMail"):
            with self.subTest(operation=operation):
                payload, result = self.dispatch(raw, operation, operation != "GetGeneralMail")
                self.assertTrue(result.ok)
                self.assertEqual(payload, {**source, "requestId": "query-1", "source": "GENERAL"})
                self.assertIn(raw[1:-1], result.payloadJson)

    def test_populated_mail_strings_and_existing_identity_are_preserved(self):
        source = {"mails": [{"title": '우편 "{[]}"', "message": "한글\n\\본문", "attachmentJson": '{"items":{}}'}],
                  "source": "GENERAL", "requestId": "query-1"}
        raw = json.dumps(source, ensure_ascii=False, separators=(",", ":"))
        payload, result = self.dispatch(raw)
        self.assertEqual(payload, source)
        self.assertEqual(result.payloadJson, raw)

    def test_inserted_request_identity_is_escaped_without_duplicate_keys(self):
        request_id = 'query-"\\\n\t'
        raw = ' \n{ "mails" : [], "extra": {} } \t'
        payload, result = self.dispatch(raw, request_id=request_id)
        self.assertEqual(payload["requestId"], request_id)
        self.assertEqual(payload["mails"], [])
        self.assertEqual(result.payloadJson.count('"requestId"'), 1)

    def test_missing_failure_body_preserves_failure_code_and_correlation(self):
        payload, result = self.dispatch("", ok=False, code="PERSONAL_MAIL_STATE_STALE")
        self.assertFalse(result.ok)
        self.assertEqual(result.code, "PERSONAL_MAIL_STATE_STALE")
        self.assertEqual(payload, {"source": "GENERAL", "requestId": "query-1"})

    def test_invalid_success_payload_is_a_correlated_failure(self):
        for raw in ("", "[]", "null", "not-json", '{"mails":[]} garbage'):
            with self.subTest(raw=raw):
                payload, result = self.dispatch(raw)
                self.assertFalse(result.ok)
                self.assertEqual(result.code, "MAILBOX_PAYLOAD_INVALID")
                self.assertEqual(payload["requestId"], "query-1")

    def test_existing_identity_conflict_is_rejected(self):
        for source in ({"requestId": "old"}, {"source": "MARKET"}):
            with self.subTest(source=source):
                payload, result = self.dispatch(json.dumps(source))
                self.assertFalse(result.ok)
                self.assertEqual(result.code, "MAILBOX_RESPONSE_IDENTITY_INVALID")
                self.assertEqual(payload["requestId"], "query-1")

    def test_market_producer_and_rpc_preserve_empty_mail_array(self):
        self.lua.execute("""
            _TransferMarketApplicationLogic.QueryMailbox = function(self)
                return self:MailboxResult(true,"OK",{serverNowUtcMs=1000,mails={}})
            end
            _GameRequestBridgeMarketLogic:RequestGetMarketMailbox(bridge,"market-1")
        """)
        response = self.lua.globals().response
        payload = json.loads(response.payloadJson)
        self.assertTrue(response.ok)
        self.assertEqual(payload["mailbox"]["mails"], [])
        self.assertEqual(payload["source"], "MARKET")
        self.assertEqual(payload["requestId"], "market-1")

    def test_market_read_mutation_and_authorization_failure_keep_identity(self):
        payload, result = self.dispatch('{"mailbox":{"mails":[]}}', "ReadMarketMail", True)
        self.assertTrue(result.ok)
        self.assertEqual(payload["source"], "MARKET")
        self.lua.globals().authCode = "PROFILE_NOT_LOADED"
        payload, result = self.dispatch('{"mails":[]}', mutation=True)
        self.assertFalse(result.ok)
        self.assertEqual(result.code, "PROFILE_NOT_LOADED")
        self.assertEqual(payload["requestId"], "query-1")

    def test_non_mail_dispatch_does_not_change_payload(self):
        raw = '{"empty":[]}'
        payload, result = self.dispatch(raw, "OtherRead")
        self.assertEqual(payload, {"empty": []})
        self.assertEqual(result.payloadJson, raw)


if __name__ == "__main__":
    unittest.main()
