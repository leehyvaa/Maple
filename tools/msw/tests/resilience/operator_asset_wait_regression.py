"""Actual operator intent/UI observer, synthetic authenticated transport only."""
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw/tests/ui'))
import operator_workspace_regression as fixture
from operator_ui_fixture import bind_handlers


class OperatorAssetWaitTests(unittest.TestCase):
    def setUp(self):
        base=fixture.OperatorWorkspaceTests();base.setUp();self.h=base.h;self.lua=self.h.lua
        self.h.load_class('OperatorAssetActionUILogic');bind_handlers(self.h,'OperatorAssetActionUILogic')
        self.lua.execute('''
          install(1,'normal');waiters=_UIRequestWaitLogic;waiters:OnEndPlay()
          waiters:RegisterPolicyPort({enabled=function()return recoveryOn~=false end})
          intent=_OperatorAssetActionUILogic;events={};queries={};mutations=0
          _DataStorageService=setmetatable({},{__index=function()error('NO_CLIENT_DB')end})
          _UIPresentationEventBusLogic.Publish=function(_,topic,action,raw)
            table.insert(events,{topic=topic,action=action,raw=raw})
            workspace:OnWorkspaceResult({Topic=topic,Action=action,PayloadJson=raw})
          end
          _GameRequestBridgeFeatureLogic.RequestGetOperatorOperation=function(_,b,raw,id)
            table.insert(queries,{action='GetOperatorOperation',raw=raw,id=id})end
          _GameRequestBridgeFeatureLogic.RequestGetOperatorCompensationStatus=function(_,b,raw,id)
            table.insert(queries,{action='GetOperatorCompensationStatus',raw=raw,id=id})end
          for _,name in ipairs({'RequestCommitOperatorAction','RequestCommitOperatorRestore','RequestCommitOperatorCompensation','RequestRestoreOperatorAssets'})do
            _GameRequestBridgeFeatureLogic[name]=function(_,b,raw,id)mutations=mutations+1;mutationId=id end
          end
          function begin(kind,reference)
            local id=intent:PrepareActionId(kind,'PROFILE01','preview-original')
            intent:BindReference(reference);intent:MarkInFlight(id,'{"previewId":"preview-original"}')
            return id
          end
          function proof(query,payload,ok)
            intent:OnObservation({Topic='REQUEST_RESULT',Action=query.action,PayloadJson=_HttpService:JSONEncode({
              clientActionId=query.id,ok=ok~=false,code='OK',payloadJson=_HttpService:JSONEncode(payload)})})
          end
        ''')

    def test_deadlines_keep_original_intent_and_bound_restore_reads_to_two(self):
        self.lua.execute('''
          local id=begin('RESTORE',{sourceOperationId='source-original'})
          waiters:Advance(2);assert(intent.TimedOut and intent:HasInFlight() and #events==1)
          waiters:Advance(2);assert(#queries==1)
          local req=_HttpService:JSONDecode(queries[1].raw)
          assert(req.kind=='OBSERVE_RESTORE' and req.sourceOperationId=='source-original' and req.targetProfileCode=='PROFILE01')
          waiters:Advance(6);assert(intent._T.mutationWait.owner.nonblocking and intent.CurrentActionId==id)
          waiters:Advance(2);assert(#queries==2)
          waiters:Advance(100);assert(#queries==2 and mutations==0)
          assert(intent:PrepareActionId('COMPENSATION','OTHER','new-preview')==id)
          intent:ClearTerminalIntent();assert(intent.CurrentActionId==id)
        ''')

    def test_missing_foreign_and_failed_proof_cannot_release_an_uncertain_effect(self):
        self.lua.execute('''
          local id=begin('RECLAIM',{operationId='operation-original'});waiters:Advance(4);waiters:Advance(2)
          local q=queries[1];assert(q~=nil)
          proof(q,{effectState='COMMITTED',targetProfileCode='OTHER',operationId='operation-original'})
          assert(intent:HasInFlight());proof(q,{effectState='UNCONFIRMED',targetProfileCode='PROFILE01',operationId='operation-original'})
          intent:RecordResult(id,false,'SCRIPT_EXCEPTION',nil)
          assert(intent:HasInFlight() and intent.CurrentState=='UNCONFIRMED')
        ''')

    def test_exact_restore_receipt_clears_only_matching_intent_without_reopening_screen(self):
        self.lua.execute('''
          local id=begin('RESTORE',{sourceOperationId='source-original'});workspace._T.restoreActionId=id
          workspace._T.restoreInFlight=true;workspace._T.assetOwnerVersion=workspace._T.pageVersion
          workspace._T.assetOwnerPage=workspace.PageId;waiters:Advance(2);waiters:Advance(2)
          workspace:NavigatePage('TOOLS')
          proof(queries[1],{effectState='COMMITTED',referenceKind='RESTORE',targetProfileCode='PROFILE01',sourceOperationId='source-original',operationId='restore-confirmed'})
          assert(not intent:HasInFlight() and intent.OperationId=='restore-confirmed' and workspace.PageId=='TOOLS')
          assert(workspace._T.restoreInFlight==false and mutations==0)
          waiters:Advance(100);assert(#queries==1)
        ''')

    def test_mail_stage_proof_preserves_queued_not_claimed_semantics_and_original_delivery(self):
        self.lua.execute('''
          begin('COMPENSATION',{deliveryId='delivery-original'});waiters:Advance(2);waiters:Advance(2)
          proof(queries[1],{targetProfileCode='PROFILE01',deliveryId='other',stage='CLAIMED'})
          assert(intent:HasInFlight())
          proof(queries[1],{targetProfileCode='PROFILE01',deliveryId='delivery-original',stage='QUEUED'})
          assert(not intent:HasInFlight() and intent.LastResult.stage=='QUEUED' and intent.LastResult.effectState=='QUEUE_CONFIRMED')
        ''')

    def test_switch_off_and_actor_change_never_remove_protection_or_apply_old_private_result(self):
        self.lua.execute('''
          recoveryOn=false;local id=begin('RESTORE',{sourceOperationId='source-original'})
          waiters:Advance(2);waiters:Advance(8);waiters:Advance(100)
          assert(#queries==0 and intent.TimedOut and intent:HasInFlight() and intent.CurrentActionId==id)
          recoveryOn=true;intent:OnEndPlay();begin('RECLAIM',{operationId='operation-original'})
          waiters:Advance(2);waiters:Advance(2);local q=queries[1]
          _UserService.LocalPlayer={GetComponent=function()return bridge end}
          proof(q,{effectState='COMMITTED',targetProfileCode='PROFILE01',operationId='operation-original'})
          assert(intent.CurrentState~='ACKNOWLEDGED');intent:OnUpdate(1)
          assert(intent.CurrentActionId=='' and intent._T.mutationWait==nil and mutations==0)
        ''')

    def test_actual_preview_reference_is_frozen_before_each_of_three_commit_paths(self):
        self.lua.execute('''
          approve_reclaim('PROFILE01');ui._T.previewOperationId='reclaim-original'
          ui:RequestCommit(ui._T.previewId,false);assert(mutations==1 and intent._T.reference.operationId=='reclaim-original')
          intent:OnEndPlay();ui.CommitRequestId=''
          workspace.ProfileCode='PROFILE01';workspace._T.previewId='mail-preview';workspace._T.previewDeliveryId='mail-original'
          workspace:CommitCompensation();assert(mutations==2 and intent._T.reference.deliveryId=='mail-original')
          intent:OnEndPlay();workspace._T.mailRequestInFlight=false
          workspace._T.previewId='restore-preview';workspace._T.restoreSource='source-original'
          workspace:CommitRestore();assert(mutations==3 and intent._T.reference.sourceOperationId=='source-original')
        ''')

    def test_normal_ack_adds_zero_reads_and_unknown_ok_does_not_remove_barrier(self):
        self.lua.execute('''
          local id=begin('RECLAIM',{operationId='operation-original'})
          intent:RecordResult(id,true,'OPERATION_OUTCOME_UNKNOWN',{effectState='UNKNOWN',operationId='operation-original'})
          assert(intent:HasInFlight() and intent.CurrentState=='UNCONFIRMED')
          intent:RecordResult(id,true,'OK',{effectState='COMMITTED',operationId='operation-original'})
          waiters:Advance(100);assert(#queries==0 and not intent:HasInFlight())
          intent:OnEndPlay();id=begin('COMPENSATION',{deliveryId='delivery-original'})
          intent:RecordResult(id,true,'QUEUE_CONFIRMED',{effectState='QUEUE_CONFIRMED',deliveryId='delivery-original'})
          waiters:Advance(100);assert(#queries==0 and mutations==0)
        ''')

    def test_timeout_and_confirmed_status_consumer_exceptions_preserve_exact_economic_intent(self):
        self.lua.execute('''
          local id=begin('RECLAIM',{operationId='operation-original'})
          _UIPresentationEventBusLogic.Publish=function()error('ASSET_CONSUMER_FAILURE')end
          waiters:Advance(2);waiters:Advance(2)
          assert(intent.CurrentActionId==id and intent:HasInFlight() and #queries==1)
          assert(pcall(function()
            proof(queries[1],{effectState='COMMITTED',targetProfileCode='PROFILE01',operationId='operation-original'})
          end))
          assert(not intent:HasInFlight() and intent.CurrentState=='ACKNOWLEDGED')
          assert(intent.OperationId=='operation-original' and intent.LastResult.effectState=='COMMITTED')
          waiters:Advance(100);assert(#queries==1 and mutations==0)
        ''')


if __name__=='__main__':unittest.main()
