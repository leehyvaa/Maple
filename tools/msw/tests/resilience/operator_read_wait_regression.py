"""Actual operator read entry points and deadline SDK; no server mutation or live storage."""
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw/tests/ui'))
import operator_workspace_regression as fixture


class OperatorReadWaitTests(unittest.TestCase):
    def setUp(self):
        base=fixture.OperatorWorkspaceTests();base.setUp();self.h=base.h;self.lua=self.h.lua
        self.lua.execute('''
          install(1,'normal');waiters=_UIRequestWaitLogic;waiters:OnEndPlay();calls={}
          _DataStorageService=setmetatable({},{__index=function()error('NO_CLIENT_DB')end})
          function port(name)
            _GameRequestBridgeFeatureLogic[name]=function(_,bridge,input,id)table.insert(calls,{name=name,id=id,input=input})end
          end
          for _,name in ipairs({'RequestExecuteOperatorForm','RequestPreviewOperatorRestore','RequestPreviewOperatorCompensation',
            'RequestGetOperatorAuditDetail','RequestBeginOperatorAccountExport','RequestGetOperatorAccountExportPart',
            'RequestGetOperatorOperation','RequestGetOperatorCompensationStatus','RequestListOperatorPlayers',
            'RequestGetOperatorPlayerDetail','RequestListOperatorAudit','RequestPreviewOperatorAssetAction','RequestOperatorPlayerPresence'})do port(name)end
          _GameRequestBridgeFeatureLogic.RequestCommitOperatorAction=function()error('NO_MUTATION_REPLAY')end
          _GameRequestBridgeFeatureLogic.RequestCommitOperatorCompensation=function()error('NO_MUTATION_REPLAY')end
          function resetRead(page)
            workspace:ResetGrid();workspace:ClearApproval();ui:ClearRequests();waiters:OnEndPlay();calls={}
            workspace.PageId=page;workspace.ProfileCode='PROFILE01';workspace._T.pageVersion=(workspace._T.pageVersion or 0)+1
            workspace._T.archiveResult=false;workspace._T.deliveryId='';workspace._T.operationId=''
          end
          function verifyWorkspace(key,run)
            run();local id=workspace._T[key];assert(type(id)=='string' and id~='' and #calls==1,key..' dispatch')
            local original=calls[1].input
            waiters:Advance(2);assert(workspace._T[key]==id and waiters.Entries[id].owner.nonblocking,key..' visual')
            waiters:Advance(8);assert(workspace._T[key]=='' and #calls==1,key..' hard')
            waiters:Advance(100);assert(#calls==1 and calls[1].input==original,key..' replay')
          end
        ''')

    def test_actual_case_bulk_audit_restriction_and_operation_reads_have_zero_replay(self):
        self.lua.execute('''
          resetRead('CASE_LIST');verifyWorkspace('caseListRequest',function()workspace:RequestCases('')end)
          resetRead('CASE_LIST');verifyWorkspace('caseReadRequest',function()workspace:RequestCase('case-original')end)
          resetRead('BULK_JOBS');verifyWorkspace('bulkListRequest',function()workspace:RequestBulkJobs('')end)
          resetRead('AUDIT');verifyWorkspace('auditDetailRequest',function()workspace:OpenAudit('operation-original')end)
          resetRead('RESTRICT_EDIT');verifyWorkspace('restrictionRequest',function()workspace:ReadRestriction()end)
          resetRead('OPERATION_RESULT');workspace._T.operationId='operation-original'
          verifyWorkspace('statusRequest',function()workspace:RefreshResult()end)
          assert(workspace._T.operationId=='operation-original')
          resetRead('OPERATION_RESULT');workspace._T.deliveryId='delivery-original';workspace._T.resultProfile='PROFILE01'
          verifyWorkspace('deliveryRequest',function()workspace:RefreshResult()end)
          assert(workspace._T.deliveryId=='delivery-original')
        ''')

    def test_actual_previews_and_export_queries_end_without_recreating_job_or_grant(self):
        self.lua.execute('''
          resetRead('RESTORE_REVIEW');workspace.DraftKind='RESTORE';workspace._T.restoreSource='operation-original'
          _OperatorWorkspaceViewSupportLogic:SetInput('PageHost/ActionPage/Reason','synthetic approved reason')
          verifyWorkspace('restorePreviewRequest',function()workspace:ReviewDraft()end)
          assert(workspace._T.restoreSource=='operation-original' and workspace._T.previewId=='')
          resetRead('COMPENSATION_EDIT');workspace.DraftKind='COMPENSATION';workspace._T.customMailAsset=nil
          verifyWorkspace('mailRequest',function()workspace:RequestCompensationPreview('synthetic-template','synthetic reason','case-original')end)
          assert(workspace._T.previewId=='')
          resetRead('ACCOUNT_OVERVIEW');verifyWorkspace('exportRequest',function()workspace:BeginExport()end)
          resetRead('ACCOUNT_EXPORT');workspace._T.exportNextAllowed=0
          workspace._T.exportPart={exportId='export-original',page=1,total=2}
          verifyWorkspace('exportRequest',function()workspace:ExportPart(1)end)
          assert(workspace._T.exportPart.exportId=='export-original')
        ''')

    def test_actual_player_list_detail_audit_preview_and_presence_share_finite_display_lifetime(self):
        self.lua.execute('''
          local function verify(kind,field,run)
            resetRead('ACCOUNTS');run();local id=kind=='presence' and ui._T.presenceRequestId or ui[field]
            assert(id~='' and #calls==1,kind..' dispatch')
            waiters:Advance(2);assert(waiters.Entries[id].owner.nonblocking,kind..' visual')
            waiters:Advance(8);assert((kind=='presence' and ui._T.presenceRequestId or ui[field])=='',kind..' hard')
            waiters:Advance(100);assert(#calls==1,kind..' replay')
          end
          verify('list','ListRequestId',function()ui:RequestDirectory('name','','',{},'profileCode','asc',workspace.VisitId)end)
          verify('detail','DetailRequestId',function()ui:RequestDetailWithContext('PROFILE01','summary','',workspace.VisitId,'ACCOUNTS')end)
          verify('audit','AuditRequestId',function()ui:RequestAudit('','')end)
          verify('preview','PreviewRequestId',function()ui:RequestPreviewWithCase('PROFILE01','CURRENCY','gold','1','synthetic reason','case-original')end)
          ui.Context.PresenceTargets=function()return {key='presence-original',profiles={'PROFILE01'}}end
          local presenceUpdates=0;ui.Context.ApplyPresence=function(payload,key)assert(payload==nil and key=='presence-original');presenceUpdates=presenceUpdates+1 end
          verify('presence','',function()ui:PollPresence(30)end)
          assert(presenceUpdates==1)
        ''')

    def test_abandoned_query_and_foreign_id_never_render_or_clear_new_owner(self):
        self.lua.execute('''
          resetRead('CASE_LIST');workspace:RequestCases('');local old=workspace._T.caseListRequest
          workspace:NavigatePage('TOOLS');waiters:Advance(2);waiters:Advance(8)
          deliver_workspace('ExecuteOperatorForm',old,{report={rows={{id='old-private'}},cursor=''}})
          assert(workspace.PageId=='TOOLS' and #workspace.Rows==0)
          resetRead('CASE_LIST');workspace:RequestCases('');local current=workspace._T.caseListRequest
          deliver_workspace('ExecuteOperatorForm',old,{report={rows={{id='old-private'}},cursor=''}})
          assert(workspace._T.caseListRequest==current)
          deliver_workspace('ExecuteOperatorForm',current,{report={rows={{id='current',title='known'}},cursor=''}})
          waiters:Advance(100);assert(workspace._T.caseListRequest=='' and #workspace.Rows==1 and workspace.Rows[1].id=='current')
        ''')

    def test_failing_display_cleanup_callback_cannot_retain_observer_or_schedule_replay(self):
        self.lua.execute('''
          local scope={};local owner=nil
          _OperatorReadWaitLogic:Begin(scope,'read','GetOperatorPlayerDetail','held',{current=function()return true end,
            visual=function()error('synthetic display failure')end,expired=function()error('synthetic cleanup failure')end})
          owner=scope.operatorReadWait.read.owner
          waiters:Advance(2);assert(owner.nonblocking)
          waiters:Advance(8);assert(scope.operatorReadWait.read==nil and owner.active==false and #calls==0)
        ''')


if __name__=='__main__':unittest.main()
