"""Read-only typed effect observations using released actor bindings and exact target receipts."""
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw'))
from mlua_test_harness import create_harness
sys.path.insert(0,str(ROOT/'tools/msw/tests/ui'))
from operator_ui_fixture import bind_handlers


class OperatorEffectObservationTests(unittest.TestCase):
    def setUp(self):
        self.h=create_harness();self.lua=self.h.lua
        for name in ['OperatorEffectObservationLogic','OperatorProfileCodeLogic']:
            self.h.load_class(name)
        self.h.load_class('OperatorOperationLogic', {'ResolveAuditRead','ReadEffectReceipt','ReadRestoreReceipt'})
        self.h.load_class('OperatorAccountFieldCatalogLogic', {'IsOperationId','AssetPolicy','MaxAssetsPerOperation'})
        self.h.load_class('OperatorAccountAuditStorageLogic', {'EventKey'})
        self.h.load_class('OperatorOperationReceiptLogic', {'Key'})
        self.h.load_class('GameRequestBridgeOperatorLogic', {'GetOperation'})
        self.lua.execute('''
          observer=_OperatorEffectObservationLogic;ledger={};receipts={};reads=0;bytes=0;credits=0;allowed=true
          localProfile='ACTOR1';revokeAt=0
          _DataStorageService=setmetatable({},{__index=function()error('UNEXPECTED_STORAGE_PATH')end})
          _OperatorActorIdentitySupportLogic={ResolveActor=function(userId)return{ok=true,profileCode=localProfile}end}
          _OperatorAuthorizationLogic={ResolveCapability=function()return{ok=allowed,code='FORBIDDEN',entry={capabilities={OPERATOR_AUDIT_SELF_READ=true}}}end}
          function charge(value)
            reads=reads+1;bytes=bytes+#(value or '');credits=credits+math.max(1,math.ceil(#(value or '')/4000))
            if revokeAt==reads then allowed=false end
          end
          _OperatorAccountAuditStorageLogic.ReadKey=function(_,profile,key)
            assert(profile=='ACTOR1');local value=ledger[key];charge(value)
            if failing then return{ok=false,code='AUDIT_UNAVAILABLE'}end
            return{ok=true,missing=value==nil,value=value}
          end
          _OperatorAccountAuditStorageLogic.Append=function()error('NO_AUDIT_WRITE')end
          _OperatorOperationLogic.Restore=function()error('NO_EFFECT_REPLAY')end
          _OperatorOperationLogic.FinishRestore=function()error('NO_AUDIT_RECONCILIATION')end
          _OperatorOperationReceiptLogic.Read=function(_,profile,key)
            assert(profile=='TARGET1');local value=receipts[key];charge(value)
            if failing then return{ok=false,code='OPERATION_OUTCOME_UNKNOWN'}end
            return{ok=true,missing=value==nil,value=value}
          end
          source='source-operation';restored='restore-operation'
          function audit(id,phase,suffix,value)ledger[_OperatorAccountAuditStorageLogic:EventKey(id,phase,suffix)]=_HttpService:JSONEncode(value)end
          function receipt(id,kind,changes)
            receipts[_OperatorOperationReceiptLogic:Key(id,kind)]=_HttpService:JSONEncode({kind='DE_OPERATOR_RECEIPT',schemaVersion=1,
              operationId=id,effectKind=kind,ownerProfileCode='TARGET1',actorProfileCode='ACTOR1',changes=changes})
          end
          changes={{kind='GOLD',id='gold',quantity=5}}
          audit(source,'INTENT','',{kind='DE_OPERATOR_AUDIT',schemaVersion=1,phase='INTENT',action='RECLAIM_ASSETS',operationId=source,
            actor={profileCode='ACTOR1',userId='operator'},target={profileCode='TARGET1'},changes=changes})
          audit('','BIND','restore-'..source,{kind='DE_OPERATOR_AUDIT',schemaVersion=1,phase='BIND',operationId=restored,
            correctionOf=source,clientActionId='restore-'..source})
          audit(restored,'INTENT','',{kind='DE_OPERATOR_AUDIT',schemaVersion=1,phase='INTENT',action='RESTORE_ASSETS',operationId=restored,
            correctionOf=source,actor={profileCode='ACTOR1',userId='operator'},target={profileCode='TARGET1'}})
          receipt(source,'RECLAIM',changes);receipt(restored,'RESTORE',changes)
          function observe(kind)
            return observer:Observe('operator',{kind=kind or 'OBSERVE_RESTORE',sourceOperationId=source,operationId=source,targetProfileCode='TARGET1'})
          end
        ''')

    def test_released_v1_restore_binding_and_matching_receipt_prove_effect_without_audit_write(self):
        self.lua.execute('''
          local result=observe();assert(result.ok and result.effectState=='COMMITTED' and result.operationId==restored)
          assert(result.auditState=='UNOBSERVED' and result.sourceOperationId==source and reads==5)
          assert(result.changes==nil and result.payload==nil)
          measured={bytes=bytes,credits=credits,reads=reads}
        ''')
        m=self.lua.globals().measured
        print(f"synthetic restore proof: reads={m.reads}, bytes={m.bytes}, credits={m.credits}; authority cache isolated")

    def test_reclaim_uses_original_operation_and_two_reads_without_guessing_current_balances(self):
        self.lua.execute('''
          local result=observe('OBSERVE_RECLAIM');assert(result.effectState=='COMMITTED' and result.operationId==source and reads==2)
        ''')

    def test_missing_binding_or_receipt_and_read_failure_never_prove_not_started(self):
        self.lua.execute('''
          local key=_OperatorAccountAuditStorageLogic:EventKey('','BIND','restore-'..source);local value=ledger[key];ledger[key]=nil
          assert(observe().effectState=='UNCONFIRMED');ledger[key]=value
          receipts[_OperatorOperationReceiptLogic:Key(restored,'RESTORE')]=nil
          assert(observe().effectState=='UNCONFIRMED')
          failing=true;assert(observe().effectState=='UNCONFIRMED')
        ''')

    def test_forged_source_target_binding_and_partial_or_changed_receipt_are_rejected(self):
        self.lua.execute('''
          assert(observer:Observe('operator',{kind='OBSERVE_RESTORE',sourceOperationId=source,targetProfileCode='OTHER1'}).effectState=='UNCONFIRMED')
          assert(observer:Observe('operator',{kind='OBSERVE_RESTORE',sourceOperationId='another-source',targetProfileCode='TARGET1'}).effectState=='UNCONFIRMED')
          receipt(restored,'RESTORE',{{kind='GOLD',id='gold',quantity=4}})
          assert(observe().effectState=='UNCONFIRMED')
          receipt(restored,'RESTORE',{})
          assert(observe().effectState=='UNCONFIRMED')
          receipt(restored,'RESTORE',changes)
          audit('','BIND','restore-'..source,{phase='BIND',operationId=restored,correctionOf='different',clientActionId='restore-'..source})
          assert(observe().effectState=='UNCONFIRMED')
        ''')

    def test_authority_revocation_after_read_never_exposes_confirmation(self):
        self.lua.execute('''
          revokeAt=5;local result=observe();assert(not result.ok and result.code=='OPERATOR_FORBIDDEN')
          assert(result.operationId==nil and result.targetProfileCode==nil)
        ''')

    def test_future_or_malformed_audit_bytes_stay_unknown_and_unchanged(self):
        self.lua.execute('''
          local key=_OperatorAccountAuditStorageLogic:EventKey(source,'INTENT','')
          local future=_HttpService:JSONDecode(ledger[key]);future.schemaVersion=2;ledger[key]=_HttpService:JSONEncode(future)
          local raw=ledger[key];assert(observe().effectState=='UNCONFIRMED' and ledger[key]==raw)
          ledger[key]='not-json';assert(observe().effectState=='UNCONFIRMED' and ledger[key]=='not-json')
        ''')

    def test_plain_operation_rpc_retains_old_contract_and_typed_query_never_calls_mutator(self):
        self.lua.execute('''
          plain=0;reply=nil
          _GameRequestBridgeSupportLogic={AuthorizeRead=function()return'OK'end,DecodeRequestJson=function(_,raw)return _HttpService:JSONDecode(raw)end}
          _OperatorOperationLogic.GetOperation=function(_,userId,id)plain=plain+1;assert(id==source);return{ok=true,code='OK',operation={id=id,state='READY'}}end
          local bridge={EncodeJsonSafe=function(_,value)return _HttpService:JSONEncode(value)end,
            SendTrackedResult=function(_,op,ok,code,message,payload,version,id,uid)reply=_HttpService:JSONDecode(payload)end}
          _GameRequestBridgeOperatorLogic:GetOperation(bridge,'operator',source,'original-query');assert(plain==1 and reply.operation.state=='READY' and reads==0)
          _GameRequestBridgeOperatorLogic:GetOperation(bridge,'operator',_HttpService:JSONEncode({kind='OBSERVE_RESTORE',sourceOperationId=source,targetProfileCode='TARGET1'}),'proof-query')
          assert(plain==1 and reply.effectState=='COMMITTED' and reads==5)
        ''')

    def test_actual_server_restore_proof_is_accepted_by_actual_client_without_new_effect(self):
        self.h.load_class('UIRequestWaitLogic');self.h.load_class('OperatorAssetActionUILogic')
        bind_handlers(self.h,'OperatorAssetActionUILogic')
        self.lua.execute('''
          local result=observe();assert(result.effectState=='COMMITTED')
          local actor={GetComponent=function()return {}end};_UserService.LocalPlayer=actor
          _UIPresentationEventBusLogic={Publish=function()end,
            DecodePresentationEnvelope=function(_,topic,action,raw)return _HttpService:JSONDecode(raw)end,
            DecodeObject=function(_,raw)return _HttpService:JSONDecode(raw)end}
          local client=_OperatorAssetActionUILogic
          local id=client:PrepareActionId('RESTORE','TARGET1','preview-original')
          client:BindReference({sourceOperationId=source});client:MarkInFlight(id,'frozen-original')
          client._T.mutationWait.queryIds['exact-query']='GetOperatorOperation'
          client:OnObservation({Topic='REQUEST_RESULT',Action='GetOperatorOperation',PayloadJson=_HttpService:JSONEncode({
            ok=true,clientActionId='exact-query',payloadJson=_HttpService:JSONEncode(result)})})
          assert(client.CurrentState=='ACKNOWLEDGED' and client.OperationId==restored and not client:HasInFlight())
          assert(reads==5)
        ''')


if __name__=='__main__':unittest.main()
