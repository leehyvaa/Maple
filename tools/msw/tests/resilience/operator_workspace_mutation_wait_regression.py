"""Typed form/resume/cancel authored clients with fake metadata/job-read ports."""
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw/tests/ui'))
import operator_workspace_regression as fixture


class OperatorWorkspaceMutationWaitTests(unittest.TestCase):
    def setUp(self):
        base=fixture.OperatorWorkspaceTests();base.setUp();self.h=base.h;self.lua=self.h.lua
        self.lua.execute('''
          install(1,'normal');waiters=_UIRequestWaitLogic;waiters:OnEndPlay()
          waiters:RegisterPolicyPort({enabled=function()return recoveryOn~=false end})
          mutations={};queries={}
          _DataStorageService=setmetatable({},{__index=function()error('NO_CLIENT_DB')end})
          for _,name in ipairs({'RequestExecuteOperatorForm','RequestResumeOperatorOperation','RequestCancelOperatorOperation'})do
            _GameRequestBridgeFeatureLogic[name]=function(_,b,input,id,last)
              table.insert(mutations,{name=name,id=last or id,input=input})end
          end
          _GameRequestBridgeObservedResultLogic.RequestObservedResult=function(_,b,operation,id,queryId)
            table.insert(queries,{operation=operation,id=id,queryId=queryId})end
          _GameRequestBridgeFeatureLogic.RequestGetOperatorOperation=function(_,b,operationId,queryId)
            table.insert(queries,{operationId=operationId,queryId=queryId})end
          function startJob(slot)
            workspace:NavigatePage('OPERATION_RESULT');workspace._T.operationId='job-original'
            workspace._T.resultProfile='PROFILE01';workspace._T.resultEffect='WAITING_TARGET';workspace._T.operationResumeVisible=true
            if slot=='resumeRequest' then workspace:ResumeOperation() else workspace:CancelPending() end
            return workspace._T[slot]
          end
          function jobReply(query,job)
            workspace:OnMutationStatus({Topic='REQUEST_RESULT',Action='GetOperatorOperation',PayloadJson=_HttpService:JSONEncode({
              ok=true,clientActionId=query.queryId,payloadJson=_HttpService:JSONEncode({operation=job})})})
          end
        ''')

    def test_typed_form_two_second_return_ten_second_slot_release_keeps_private_id_and_two_reads(self):
        self.lua.execute('''
          workspace:SubmitForm('flag',{flagId='FLAG',value='off'});local id=workspace._T.formRequest
          assert(#mutations==1);waiters:Advance(2);assert(waiters.Entries[id].owner.nonblocking)
          waiters:Advance(2);waiters:Advance(6);assert(workspace._T.formRequest=='')
          waiters:Advance(4);waiters:Advance(2);assert(#queries==2 and queries[1].id==id and queries[2].id==id)
          workspace:SubmitForm('flag',{flagId='OTHER',value='on'});assert(#mutations==1)
          waiters:Advance(100);assert(#queries==2)
        ''')

    def test_metadata_unknown_and_foreign_request_never_complete_or_recreate_form(self):
        self.lua.execute('''
          workspace:SubmitForm('notice',{message='synthetic'});local id=workspace._T.formRequest
          waiters:Advance(2);waiters:Advance(2);local q=queries[1]
          workspace:OnMutationObserved({QueryId=q.queryId,Operation='ExecuteOperatorForm',RequestId='foreign',Known=true,Ok=true,Code='OK'})
          workspace:OnMutationObserved({QueryId=q.queryId,Operation='ExecuteOperatorForm',RequestId=id,Known=false,Ok=false,Code='UNKNOWN'})
          assert(_OperatorCommandWaitLogic:Current(workspace.RequestWaitScope,'formRequest')~=nil and #mutations==1)
        ''')

    def test_known_form_metadata_confirms_request_only_and_does_not_reopen_changed_page(self):
        self.lua.execute('''
          workspace:SubmitForm('opsbulk',{verb='prepare-profiles'});local id=workspace._T.formRequest
          waiters:Advance(2);waiters:Advance(2);local q=queries[1];workspace:NavigatePage('TOOLS')
          workspace:OnMutationObserved({QueryId=q.queryId,Operation='ExecuteOperatorForm',RequestId=id,Known=true,Ok=true,Code='OK'})
          assert(_OperatorCommandWaitLogic:Current(workspace.RequestWaitScope,'formRequest')==nil and workspace.PageId=='TOOLS')
          assert(workspace._T.formRequest=='' and #mutations==1 and workspace._T.bulkJob==nil)
        ''')

    def test_late_original_reply_uses_current_owner_but_never_repaints_a_different_visit(self):
        self.lua.execute('''
          workspace:SubmitForm('flag',{flagId='FLAG',value='off'});local id=workspace._T.formRequest
          waiters:Advance(2);waiters:Advance(8);workspace:NavigatePage('TOOLS')
          deliver_workspace('ExecuteOperatorForm',id,{effectState='COMMITTED',operationId='original'})
          assert(workspace.PageId=='TOOLS' and _OperatorCommandWaitLogic:Current(workspace.RequestWaitScope,'formRequest')==nil)
          assert(#mutations==1)
        ''')

    def test_resume_and_cancel_read_only_original_job_and_require_exact_terminal_state(self):
        self.lua.execute('''
          local id=startJob('resumeRequest');waiters:Advance(2);waiters:Advance(2)
          assert(queries[1].operationId=='job-original')
          jobReply(queries[1],{id='other',state='COMPLETED',targetProfileCode='PROFILE01'})
          jobReply(queries[1],{id='job-original',state='WAITING_TARGET',targetProfileCode='PROFILE01'})
          assert(_OperatorCommandWaitLogic:Current(workspace.RequestWaitScope,'resumeRequest')~=nil)
          jobReply(queries[1],{id='job-original',state='COMPLETED',targetProfileCode='PROFILE01'})
          assert(_OperatorCommandWaitLogic:Current(workspace.RequestWaitScope,'resumeRequest')==nil and #mutations==1)
          startJob('cancelRequest');waiters:Advance(2);waiters:Advance(2);local q=queries[#queries]
          jobReply(q,{id='job-original',state='UNKNOWN',targetProfileCode='PROFILE01'})
          assert(_OperatorCommandWaitLogic:Current(workspace.RequestWaitScope,'cancelRequest')~=nil)
          jobReply(q,{id='job-original',state='CANCELED',targetProfileCode='PROFILE01'})
          assert(_OperatorCommandWaitLogic:Current(workspace.RequestWaitScope,'cancelRequest')==nil and #mutations==2)
        ''')

    def test_unrecognized_failure_cannot_clear_effect_barrier_but_explicit_not_started_can(self):
        self.lua.execute('''
          workspace:SubmitForm('mailglobal',{campaignId='original'});local id=workspace._T.formRequest
          deliver_workspace('ExecuteOperatorForm',id,{effectState='UNCONFIRMED'},false)
          assert(_OperatorCommandWaitLogic:Current(workspace.RequestWaitScope,'formRequest')~=nil)
          deliver_workspace('ExecuteOperatorForm',id,{effectState='NOT_STARTED'},false)
          assert(_OperatorCommandWaitLogic:Current(workspace.RequestWaitScope,'formRequest')==nil and #mutations==1)
        ''')

    def test_flag_off_still_cleans_display_without_reads_or_server_fence_changes(self):
        self.lua.execute('''
          recoveryOn=false;local id=startJob('cancelRequest');waiters:Advance(2);waiters:Advance(8)
          assert(workspace._T.cancelRequest=='' and #queries==0 and #mutations==1)
          workspace:CancelPending();assert(#mutations==1)
          assert(_OperatorCommandWaitLogic:Current(workspace.RequestWaitScope,'cancelRequest').id==id)
        ''')

    def test_actual_mutation_display_exception_still_observes_original_and_completes_once(self):
        self.lua.execute('''
          workspace:SubmitForm('notice',{message='synthetic'});local id=workspace._T.formRequest
          _OperatorWorkspaceViewSupportLogic.SetText=function()error('NATIVE_TEXT_FAILURE')end
          waiters:Advance(2);waiters:Advance(2)
          assert(#queries==1 and queries[1].id==id,'view consumer suppressed proof observation')
          waiters:Advance(6);assert(workspace._T.formRequest=='')
          local q=queries[1]
          assert(pcall(function()
            workspace:OnMutationObserved({QueryId=q.queryId,Operation='ExecuteOperatorForm',RequestId=id,Known=true,Ok=true,Code='OK'})
          end))
          assert(_OperatorCommandWaitLogic:Current(workspace.RequestWaitScope,'formRequest')==nil)
          assert(workspace._T.formRequest=='' and #mutations==1)
          waiters:Advance(100);assert(#mutations==1 and #queries==1)
        ''')


if __name__=='__main__':unittest.main()
