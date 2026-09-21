"""Byte parity against the exact host serializer shape, not gameplay evidence."""
import json
import random
import unittest
from types import SimpleNamespace
from lupa.lua54 import LuaRuntime, lua_type
from tools.msw.balance.native_json import install, statistics


class NativeJSONTests(unittest.TestCase):
    def case(self, sort_keys=False):
        lua = LuaRuntime(unpack_returned_tuples=True)
        def plain(value):
            if lua_type(value) != "table": return value
            entries = dict(value.items())
            if entries and set(entries) == set(range(1, len(entries) + 1)):
                return [plain(entries[i]) for i in range(1, len(entries) + 1)]
            return {str(key): plain(child) for key, child in entries.items()}
        http = lua.table()
        http.JSONEncode = lambda _, v: json.dumps(plain(v), ensure_ascii=False, separators=(",", ":"), allow_nan=False, sort_keys=sort_keys)
        lua.globals()._HttpService = http
        return SimpleNamespace(lua=lua)

    def test_exact_values_and_nested_corpus(self):
        for sorted_keys in (False, True):
            case = self.case(sorted_keys)
            install(case, verify_every_encode=True)
            lua = case.lua
            rng = random.Random(32)
            for _ in range(100):
                data = {"level": rng.randint(0, 10000), "ratio": rng.random(), "text": '정수🙂\t"\\\x00',
                        "nested": [{"a": rng.uniform(-100, 100), "b": rng.randrange(100)} for _ in range(10)]}
                value = lua.table_from(data, recursive=True)
                raw = lua.globals()._HttpService.JSONEncode(lua.globals()._HttpService, value)
                self.assertEqual(json.loads(raw), data)
            self.assertGreaterEqual(statistics(case)["checked"], 100)

    def test_nonfinite_and_cycle_refused(self):
        case = self.case()
        install(case)
        lua = case.lua
        for expression in ("{v=0/0}", "{v=math.huge}", "(function() local a={} a.x=a return a end)()"):
            with self.assertRaises(Exception):
                lua.globals()._HttpService.JSONEncode(lua.globals()._HttpService, lua.eval(expression))

    def test_empty_and_sparse_table_semantics(self):
        case = self.case()
        install(case, verify_every_encode=True)
        lua = case.lua
        http = lua.globals()._HttpService
        self.assertEqual(http.JSONEncode(http, lua.eval("{}")), "{}")
        self.assertEqual(json.loads(http.JSONEncode(http, lua.eval("{[1]='a',[3]='c'}"))), {"1": "a", "3": "c"})
        self.assertEqual(http.JSONEncode(http, lua.eval("{'a','b'}")), '["a","b"]')


if __name__ == "__main__":
    unittest.main()
