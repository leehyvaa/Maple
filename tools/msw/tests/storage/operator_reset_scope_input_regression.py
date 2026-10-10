"""Authored reset scope normalization and preview rejection; synthetic data, no live IO."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class ResetScopeInputTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('OperatorAccountResetScopeLogic', {'Resolve'})
        self.h.load_class('OperatorAccountResetLogic', {'Preview'})
        self.h.load_class('OperatorAccountFieldCatalogLogic')
        self.h.lua.execute('''
            scopes=_OperatorAccountResetScopeLogic
            reset=_OperatorAccountResetLogic
            reset.RequireReset=function()return {ok=true}end
            _OperatorActorIdentitySupportLogic={ResolveActor=function()return {ok=true,profileCode='actor'}end}
            _OperatorInspectionPolicyLogic={IsProfileCode=function()return true end}
            _OperatorAccountFieldCatalogLogic.SanitizeText=function(_,value)return value end
            reset.BackupMode=function()error('invalid scopes reached backup/account/storage paths')end
        ''')

    def test_object_fields_cannot_be_ignored_while_accepting_known_scope(self):
        self.h.lua.execute('''
            local request={'TUTORIAL'};request.hidden='UNSUPPORTED_SCOPE'
            local result=scopes:Resolve(request)
            assert(not result.ok and result.code=='RESET_SCOPE_INVALID' and result.scopes==nil,result.code)
            assert(request[1]=='TUTORIAL' and request.hidden=='UNSUPPORTED_SCOPE')
        ''')

    def test_sparse_and_fractional_indices_are_invalid_instead_of_partial_selection(self):
        self.h.lua.execute('''
            for _,request in ipairs({{[1]='TUTORIAL',[3]='PROFILE'}, {[1]='TUTORIAL',[1.5]='PROFILE'}})do
                local result=scopes:Resolve(request)
                assert(not result.ok and result.code=='RESET_SCOPE_INVALID' and result.scopes==nil,result.code)
                assert(request[1]=='TUTORIAL')
            end
        ''')

    def test_scalar_containers_return_scope_error_without_exception(self):
        self.h.lua.execute('''
            for _,request in ipairs({'TUTORIAL', true, 1})do
                local completed,result=pcall(function()return scopes:Resolve(request)end)
                assert(completed,'scope boundary raised instead of rejecting container')
                assert(not result.ok and result.code=='RESET_SCOPE_INVALID',result.code)
            end
        ''')

    def test_released_empty_unknown_duplicate_dependencies_and_all_remain_compatible(self):
        self.h.lua.execute('''
            assert(scopes:Resolve(nil).code=='RESET_SCOPE_EMPTY' and scopes:Resolve({}).code=='RESET_SCOPE_EMPTY')
            local unknown=scopes:Resolve({'TUTORIAL','UNSUPPORTED_SCOPE'})
            assert(unknown.code=='RESET_SCOPE_INVALID' and unknown.unknown[1]=='UNSUPPORTED_SCOPE')
            local normalized=scopes:Resolve({'ROSTER','INVENTORY','ROSTER'})
            assert(normalized.ok and table.concat(normalized.scopes,',')=='ROSTER,INVENTORY,FACILITY,RUNS')
            assert(table.concat(normalized.added,',')=='RUNS,FACILITY')
            local all=scopes:Resolve({'ALL'})
            assert(all.ok and all.all and #all.scopes==#scopes.ScopeOrder and #all.added==0)
        ''')

    def test_invalid_decoded_selection_cannot_advance_reset_preview_to_account_reads(self):
        self.h.lua.execute('''
            local selection={'TUTORIAL'};selection.hidden='PROFILE'
            local result=reset:Preview('operator',{targetProfileCode='target',reason='verified request',scopes=selection})
            assert(not result.ok and result.code=='RESET_SCOPE_INVALID',result.code)
            assert(next(reset.Previews)==nil and selection.hidden=='PROFILE')
        ''')


if __name__ == '__main__':
    unittest.main()
