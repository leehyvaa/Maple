"""Execute authored validation bodies; model ExecSpace suppression, not Maker dispatch."""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / '.builder-work/ui-review-deps'))
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import method_bodies, property_initializers
from lupa.lua54 import LuaRuntime


class ValidationResultExecSpaceRegression(unittest.TestCase):
    def setUp(self):
        # Avoid the broad harness bootstrap: only these authored classes are needed.
        self.lua = LuaRuntime(unpack_returned_tuples=True)
        helper = (ROOT / 'RootDesk/MyDesk/Shared/Common/ValidationResultLogic.mlua').read_text(
            encoding='utf-8-sig')
        caller = (ROOT / 'RootDesk/MyDesk/Shared/Presentation/Catalog/UIPresentationRuleCatalogLogic.mlua').read_text(
            encoding='utf-8-sig')
        # f9e6f4e3a: the catalog reads its dataset through the authored repository boundary.
        repository = (ROOT / 'RootDesk/MyDesk/Shared/Compat/GameDataRepositoryLogic.mlua').read_text(
            encoding='utf-8-sig')
        for name, source in (('ValidationResultLogic', helper), ('UIPresentationRuleCatalogLogic', caller),
                             ('GameDataRepositoryLogic', repository)):
            obj = self.lua.table()
            self.lua.globals()['_' + name] = obj
            for field, expression in property_initializers(source):
                obj[field] = self.lua.eval(expression)
            for method, params, body in method_bodies(source):
                names = [param.strip().split()[-1] for param in params.split(',') if param.strip()]
                signature = 'self' + (', ' + ', '.join(names) if names else '')
                obj[method] = self.lua.eval('function(' + signature + ')\n' + body + '\nend')
        self.lua.execute('''
            observedLogs = {}
            log_error = function(text) table.insert(observedLogs, text) end
            _DataService = { GetTable = function() return nil end }
            observedSide = 'Server'
        ''')
        # The Lua parser strips annotations. Model the documented ServerOnly no-op
        # on a client while retaining the actual body for every permitted call.
        for method in ('Fail', 'FailFalse'):
            pattern = r'@ExecSpace\("ServerOnly"\)\s+method\s+\w+\s+' + method + r'\('
            if re.search(pattern, helper):
                self.lua.execute(f'''
                    local original = _ValidationResultLogic.{method}
                    _ValidationResultLogic.{method} = function(self, ...)
                        if observedSide == 'Client' then return nil end
                        return original(self, ...)
                    end
                ''')

    def test_table_failure_contract_and_single_normalized_diagnostic_on_both_sides(self):
        for side in ('Client', 'Server'):
            for code in ('BROKEN', 'DE-DATA BROKEN'):
                with self.subTest(side=side, code=code):
                    self.lua.globals().observedSide = side
                    self.lua.globals().inputCode = code
                    self.lua.execute('''
                        observedLogs = {}
                        local result = _ValidationResultLogic:Fail(inputCode, 'TestData', 4, 'value')
                        assert(type(result) == 'table' and result.ok == false)
                        assert(result.code == 'BROKEN' and result.dataSet == 'TestData')
                        assert(result.row == 4 and result.column == 'value')
                        assert(#observedLogs == 1)
                        assert(observedLogs[1] == 'DE-DATA BROKEN dataSet=TestData row=4 column=value')
                    ''')

    def test_boolean_failure_is_false_and_logs_once_on_both_sides(self):
        for side in ('Client', 'Server'):
            with self.subTest(side=side):
                self.lua.globals().observedSide = side
                self.lua.execute('''
                    observedLogs = {}
                    assert(_ValidationResultLogic:FailFalse('DE-DATA BROKEN', 'TestData', 4, 'value') == false)
                    assert(#observedLogs == 1)
                ''')

    def test_missing_and_malformed_client_server_datasets_do_not_publish_partial_rules(self):
        for side in ('Client', 'Server'):
            for malformed in (False, True):
                with self.subTest(side=side, malformed=malformed):
                    self.lua.globals().observedSide = side
                    self.lua.globals().malformed = malformed
                    self.lua.execute('''
                        observedLogs = {}
                        _DataService.GetTable = function()
                            if not malformed then return nil end
                            return { GetRowCount = function() return 1 end,
                                GetCell = function() return 'invalid' end }
                        end
                        local catalog = _UIPresentationRuleCatalogLogic
                        assert(catalog:EnsureLoaded() == false)
                        assert(catalog.IsReady == false and catalog.Rules == nil)
                        assert(#observedLogs == 1)
                        assert(string.find(observedLogs[1], 'UIPRESENTATION_RULE_CATALOG_INVALID', 1, true) ~= nil)
                    ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
