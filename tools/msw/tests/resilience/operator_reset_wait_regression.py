"""Reset display deadlines never replay reset, resume, cancel or clear a server fence."""
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw/tests/ui'))
import operator_workspace_regression as fixture
from operator_ui_fixture import bind_handlers


class OperatorResetWaitTests(unittest.TestCase):
    def setUp(self):
        base=fixture.OperatorWorkspaceTests();base.setUp();self.h=base.h;self.lua=self.h.lua
        self.h.load_class('OperatorAccountResetUILogic');bind_handlers(self.h,'OperatorAccountResetUILogic')
        self.h.load_class('AccountMaintenanceOverlayLogic')
        self.lua.execute('''
          install(1,'normal');reset=_OperatorAccountResetUILogic;waiters=_UIRequestWaitLogic;waiters:OnEndPlay()
          waiters:RegisterPolicyPort({enabled=function()return recoveryOn~=false end})
          Color=setmetatable({white={r=1,g=1,b=1,a=1}},{__call=function(_,r,g,b,a)return{r=r,g=g,b=b,a=a}end})
          local nativeControl=_OperatorWorkspaceViewSupportLogic.Control
          _OperatorWorkspaceViewSupportLogic.Control=function(s,path)
            local c=nativeControl(s,path);c.SpriteGUIRendererComponent=c.SpriteGUIRendererComponent or {};return c end
          reset.C=function(_,key)return key end
          _ToastPresenterLogic={Clear=function()end,ShowText=function()end,ShowLocalized=function()end}
          _UIPresentationOverlayOrderLogic={EnsureGlobalOrder=function()end}
          overlay=_AccountMaintenanceOverlayLogic;overlay.Blocker={Enable=false};overlay.Message={Text=''};overlay.RetryButton=nil;overlay.RetryLabel=nil
          _UserService.LocalPlayer.PlayerComponent={ProfileCode='TARGET1'}
          _DataStorageService=setmetatable({},{__index=function()error('NO_CLIENT_DB')end})
          serverFence={active=true};mutations={};queries={};previews={}
          _GameRequestBridgeFeatureLogic.RequestPreviewOperatorAccountReset=function(_,b,raw,id)table.insert(previews,{id=id,raw=raw})end
          for _,name in ipairs({'RequestCommitOperatorAccountReset','RequestResumeOperatorOperation','RequestCancelOperatorOperation'})do
            _GameRequestBridgeFeatureLogic[name]=function(_,b,input,id,last)table.insert(mutations,{name=name,id=last or id,input=input})end
          end
          _GameRequestBridgeFeatureLogic.RequestGetOperatorOperation=function(_,b,op,id)table.insert(queries,{id=id,operationId=op})end
          function enter()
            reset:Enter();reset:SetVisible(true);reset.Selected={TUTORIAL=true}
            _OperatorWorkspaceViewSupportLogic:SetInput(reset.Root..'Target','TARGET1')
            _OperatorWorkspaceViewSupportLogic:SetInput(reset.Root..'Reason','synthetic reason')
          end
          function reply(action,id,payload,ok,code)
            reset:OnResetResult({Topic='REQUEST_RESULT',Action=action,PayloadJson=_HttpService:JSONEncode({
              ok=ok~=false,code=code or 'OK',clientActionId=id,payloadJson=_HttpService:JSONEncode(payload)})})
          end
          function approve()
            enter();reset:Review();reply('PreviewOperatorAccountReset',reset.PreviewRequest,
              {previewId='preview-original',operationId='reset-original',targetProfileCode='TARGET1',scopes={'TUTORIAL'},impact={}})
            _OperatorWorkspaceViewSupportLogic:SetInput(reset.Root..'Confirm','TARGET1')
          end
          function job(query,state,target,operationId)
            reset:OnResetJobObserved({Topic='REQUEST_RESULT',Action='GetOperatorOperation',PayloadJson=_HttpService:JSONEncode({
              ok=true,clientActionId=query.id,payloadJson=_HttpService:JSONEncode({operation={id=operationId or 'reset-original',
              targetProfileCode=target or 'TARGET1',state=state,action='RESET_ACCOUNT'}})})})
          end
        ''')

    def test_preview_wait_ends_by_ten_without_reset_or_accepting_late_approval(self):
        self.lua.execute('''
          enter();reset:Review();local id=reset.PreviewRequest
          waiters:Advance(2);assert(waiters.Entries[id].owner.nonblocking)
          waiters:Advance(8);assert(reset.PreviewRequest=='' and #previews==1 and #mutations==0)
          reply('PreviewOperatorAccountReset',id,{previewId='late',operationId='late-job',targetProfileCode='TARGET1'})
          assert(reset.PreviewId=='' and #queries==0 and serverFence.active)
        ''')

    def test_commit_ack_loss_retains_original_intent_and_only_reads_original_preview_job(self):
        self.lua.execute('''
          approve();reset:Commit();local id=reset.CommitRequest
          waiters:Advance(2);waiters:Advance(2);waiters:Advance(6)
          assert(reset.CommitRequest=='' and #queries==1 and queries[1].operationId=='reset-original')
          reset:Commit();reset:Review();assert(#mutations==1 and #previews==1)
          waiters:Advance(4);waiters:Advance(2);waiters:Advance(100)
          assert(#queries==2 and #mutations==1 and serverFence.active)
          assert(_OperatorCommandWaitLogic:Current(reset.RequestWaitScope,'CommitRequest').id==id)
        ''')

    def test_published_job_acknowledges_acceptance_without_claiming_reset_completion(self):
        self.lua.execute('''
          approve();reset:Commit();waiters:Advance(2);waiters:Advance(2)
          job(queries[1],'BACKUP_PENDING','OTHER');assert(reset:HasPendingMutation())
          job(queries[1],'BACKUP_PENDING');assert(not reset:HasPendingMutation() and reset.OperationId=='reset-original')
          assert(reset.PreviewId=='' and serverFence.active and #mutations==1)
          local body=_OperatorWorkspaceViewSupportLogic:Control(reset.Root..'Body').TextGUIRendererComponent.Text
          assert(not body:find('state_completed',1,true))
        ''')

    def test_closed_and_reopened_visit_never_accepts_old_approval_or_repaints_old_result(self):
        self.lua.execute('''
          approve();reset:Commit();local id=reset.CommitRequest;waiters:Advance(2);waiters:Advance(2)
          reset:SetVisible(false);enter();local body=_OperatorWorkspaceViewSupportLogic:Control(reset.Root..'Body').TextGUIRendererComponent.Text
          job(queries[1],'COMPLETED');assert(not reset:HasPendingMutation() and reset.OperationId=='')
          assert(_OperatorWorkspaceViewSupportLogic:Control(reset.Root..'Body').TextGUIRendererComponent.Text==body)
          reply('CommitOperatorAccountReset',id,{operationId='reset-original',effectState='COMPLETED'})
          assert(reset.OperationId=='' and #mutations==1 and serverFence.active)
        ''')

    def test_resume_cancel_lost_replies_require_exact_job_terminal_state_without_replay(self):
        self.lua.execute('''
          enter();reset.OperationId='reset-original';reset._T.operationTarget='TARGET1';reset:RequestStatus()
          waiters:Advance(2);waiters:Advance(2);job(queries[1],'BACKUP_PENDING')
          assert(reset:HasPendingMutation());job(queries[1],'COMPLETED');assert(not reset:HasPendingMutation())
          reset:RequestCancel();waiters:Advance(2);waiters:Advance(2)
          job(queries[#queries],'WAITING_TARGET');assert(reset:HasPendingMutation())
          job(queries[#queries],'CANCELED');assert(not reset:HasPendingMutation() and #mutations==2 and serverFence.active)
        ''')

    def test_off_and_same_progress_never_renew_target_blocker_or_clear_server_fence(self):
        self.lua.execute('''
          recoveryOn=false;enter();reset:ReceiveProgress('reset-original','TARGET1','BACKUP_IN_PROGRESS','')
          assert(overlay.Blocker.Enable);overlay:OnUpdate(2);assert(not overlay.Blocker.Enable)
          overlay:OnUpdate(8);assert(overlay.Claims.RESET==nil)
          reset:ReceiveProgress('reset-original','TARGET1','BACKUP_READY','');overlay:OnUpdate(1)
          assert(not overlay.Blocker.Enable and overlay.Claims.RESET==nil and serverFence.active)
          assert(#queries==0 and #mutations==0)
        ''')

    def test_native_actor_change_discards_private_observation_without_using_old_ids(self):
        self.lua.execute('''
          approve();reset:Commit();waiters:Advance(2)
          _UserService.LocalPlayer={PlayerComponent={ProfileCode='OTHER'},GetComponent=function()return bridge end}
          reset:OnUpdate(1);waiters:Advance(100)
          assert(reset.CommitRequest=='' and not reset:HasPendingMutation() and #queries==0 and #mutations==1 and serverFence.active)
        ''')

    def test_fast_ack_adds_zero_reads_and_normal_preview_still_requires_signature_and_confirmation(self):
        self.lua.execute('''
          approve();_OperatorWorkspaceViewSupportLogic:SetInput(reset.Root..'Confirm','WRONG');reset:Commit();assert(#mutations==0)
          _OperatorWorkspaceViewSupportLogic:SetInput(reset.Root..'Confirm','TARGET1');reset:Commit()
          reply('CommitOperatorAccountReset',reset.CommitRequest,{operationId='reset-original',effectState='BACKUP_PENDING'},true,'BACKUP_PENDING')
          waiters:Advance(100);assert(#mutations==1 and #queries==0 and not reset:HasPendingMutation() and serverFence.active)
        ''')

    def test_copy_failure_still_releases_owned_display_controls_at_hard_deadline(self):
        self.lua.execute('''
          enter();reset:Review();local id=reset.PreviewRequest
          _PresentationCopyCatalogLogic.Text=function()error('synthetic copy failure')end
          waiters:Advance(2);waiters:Advance(8)
          assert(reset.PreviewRequest=='' and #mutations==0 and #previews==1)
          assert(_OperatorWorkspaceViewSupportLogic:Control(reset.Root..'Target').TextGUIRendererInputComponent.Enable)
          assert(serverFence.active)
        ''')

    def test_older_preview_without_operation_id_uses_only_original_request_metadata(self):
        self.lua.execute('''
          approve();reset._T.previewOperationId=nil;local metadata={}
          _GameRequestBridgeObservedResultLogic.RequestObservedResult=function(_,b,operation,id,q)
            table.insert(metadata,{operation=operation,id=id,query=q})end
          reset:Commit();local id=reset.CommitRequest;waiters:Advance(2);waiters:Advance(2)
          assert(#queries==0 and #metadata==1 and metadata[1].id==id and metadata[1].operation=='CommitOperatorAccountReset')
          reset:OnResetObserved({QueryId=metadata[1].query,Operation=metadata[1].operation,RequestId=id,Known=false,Ok=false,Code='UNKNOWN'})
          assert(reset:HasPendingMutation() and #mutations==1 and serverFence.active)
        ''')


if __name__=='__main__':unittest.main()
