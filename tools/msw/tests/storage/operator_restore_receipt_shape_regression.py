"""Authored restore receipt consumers; native decoding/storage are explicit synthetic ports."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class RestoreReceiptShapeTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('OperatorOperationLogic', {'ReadRestoreReceipt'})
        self.h.load_class('OperatorAccountFieldCatalogLogic', {'AssetPolicy', 'MaxAssetsPerOperation'})
        self.h.lua.execute('''
            ops=_OperatorOperationLogic
            reads,decodes=0,0
            storedRaw='original-native-receipt'
            document={kind='DE_OPERATOR_RECEIPT',schemaVersion=1,operationId='source-op',
                ownerProfileCode='target',actorProfileCode='actor',effectKind='RECLAIM',extension=false,
                changes={{kind='GOLD',id='gold',quantity=5}}}
            _OperatorActorIdentitySupportLogic={ResolveActor=function()return{ok=true,profileCode='actor'}end}
            _OperatorOperationReceiptLogic={Key=function()return'opsreceipt:v1:source-op:RECLAIM'end,
                Read=function(_,profile,key)
                    assert(profile=='target' and key=='opsreceipt:v1:source-op:RECLAIM')
                    reads=reads+1
                    if unavailable then return {ok=false,code='OPERATION_OUTCOME_UNKNOWN'}end
                    return {ok=true,value=storedRaw}
                end}
            -- Supply the decoded boundary shape explicitly; this is not an assertion about Maker JSON null handling.
            _HttpService.JSONDecode=function(_,raw)
                assert(raw==storedRaw);decodes=decodes+1;return document
            end
            function read()return ops:ReadRestoreReceipt('operator','target','source-op')end
        ''')

    def test_envelope_is_decoded_once_and_its_validated_record_is_reused(self):
        self.h.lua.execute('''local result=read()
            assert(result.ok and reads==1 and decodes==1,'duplicate receipt decoding')
            assert(result.data==document and result.changes==document.changes and document.extension==false)
            assert(storedRaw=='original-native-receipt')
        ''')

    def test_unknown_object_field_cannot_be_dropped_from_committed_changes(self):
        self.h.lua.execute('''document.changes.hidden={kind='WALLET',id='token',quantity=2}
            local result=read();assert(not result.ok and result.code=='RECEIPT_INVALID',result.code)
            assert(document.changes.hidden.quantity==2 and document.changes[1].quantity==5)
            assert(storedRaw=='original-native-receipt' and reads==1)
        ''')

    def test_sparse_changes_cannot_be_partially_restored(self):
        self.h.lua.execute('''document.changes[3]={kind='WALLET',id='token',quantity=2}
            local result=read();assert(not result.ok and result.code=='RECEIPT_INVALID',result.code)
            assert(document.changes[2]==nil and document.changes[3].quantity==2)
            assert(storedRaw=='original-native-receipt' and reads==1)
        ''')

    def test_released_dense_mixed_changes_and_extensions_remain_unchanged(self):
        self.h.lua.execute('''document.changes[2]={kind='WALLET',id='token',quantity=2}
            document.changes[3]={kind='EQUIPMENT',id='sword',quantity=1,snapshot={locked=true,extension=false}}
            local result=read();assert(result.ok and #result.changes==3,result.code)
            assert(result.data.extension==false and result.changes[3].snapshot.extension==false)
            assert(result.changes[3].snapshot.locked and storedRaw=='original-native-receipt')
        ''')

    def test_native_failure_never_decodes_or_treats_original_as_missing(self):
        self.h.lua.execute('''unavailable=true
            local result=read();assert(not result.ok and result.code=='OPERATION_OUTCOME_UNKNOWN')
            assert(reads==1 and decodes==0 and storedRaw=='original-native-receipt')
        ''')


if __name__ == '__main__':
    unittest.main()
