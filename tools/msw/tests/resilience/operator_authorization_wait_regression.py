"""Actual authorization UI and deadline SDK; no operator command or storage is available."""
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw/tests/ui'))
import operator_admin_audit_status_regression as fixture


class OperatorAuthorizationWaitTests(unittest.TestCase):
    def setUp(self):
        fixture.OperatorAdminAuditStatusTests.setUp(self)
        self.h.load_class('UIRequestWaitLogic')
        self.h.load_class('OperationsAdminUILogic', {'Open','Close','ResetSession','RefreshSnapshot','TrackAuthorizationRequest'})
        self.lua=self.h.lua
        self.lua.execute('''
          waiters=_UIRequestWaitLogic;waiters:OnEndPlay();enabled=true
          waiters:RegisterPolicyPort({enabled=function()return enabled end})
          v.ConfirmPopup={Enable=false};v.KeyInput={Text=''};wire={};shown={}
          _OperatorWorkspaceUILogic.ResetSession=function()end
          _OperatorPlayerManagementUILogic.ResetSession=function()end
          _OperatorWorkspaceUILogic.Show=function(_,page)table.insert(shown,page)end
          _GameRequestBridgeFeatureLogic.RequestGetOperatorCommands=function(_,bridge,input,id)table.insert(wire,id)end
          _DataStorageService=setmetatable({},{__index=function()error('NO_CLIENT_DB')end})
          function advance(seconds)waiters:Advance(seconds);v:OnUpdate(seconds)end
          function authReply(id,ok,code)
            v:OnAuthorizationResult({Topic='REQUEST_RESULT',Action='GetOperatorCommands',PayloadJson=_HttpService:JSONEncode({
              clientActionId=id,ok=ok~=false,code=code or 'OK',payloadJson=_HttpService:JSONEncode({
                admin=admin_snapshot('FRESH',{}),candidates=candidates()})})})
          end
        ''')

    def test_fresh_open_discards_previous_grant_and_reveals_only_neutral_shell_by_two(self):
        self.lua.execute('''
          v.CanInspectAccount=true;v.AdminSnapshot={secret='old'};v.AuthorizedCommandCandidates=candidates()
          v:Open();assert(not v.CanInspectAccount and next(v.AdminSnapshot)==nil and #v.AuthorizedCommandCandidates==0)
          assert(not v.ScreenRoot.Enable and #wire==1)
          advance(2);assert(v.ScreenRoot.Enable and not v.CanInspectAccount and entered==1)
          assert(roleState=='loading' and #wire==1 and navigated==0)
        ''')

    def test_timeout_has_two_optional_reads_and_late_old_response_never_grants(self):
        self.lua.execute('''
          v:Open();local original=wire[1];advance(10);assert(v.AuthorizationRequestId=='')
          advance(2);assert(#wire==2)
          authReply(original);assert(not v.CanInspectAccount and v.AuthorizationRequestId==wire[2])
          advance(10);advance(2);assert(#wire==3)
          advance(10);advance(100);assert(#wire==3 and v.AuthorizationRequestId=='' and not v.CanInspectAccount)
          authReply(wire[3]);assert(v.CanInspectAccount and v._T.authorizationWait==nil)
          advance(100);assert(#wire==3)
        ''')

    def test_off_cleanup_still_runs_and_same_current_late_success_can_authorize(self):
        self.lua.execute('''
          enabled=false;v:Open();advance(2);assert(v.ScreenRoot.Enable and not v.CanInspectAccount)
          advance(8);advance(100);assert(#wire==1 and v.AuthorizationRequestId=='')
          authReply(wire[1]);assert(v.CanInspectAccount and v._T.authorizationWait==nil)
          advance(100);assert(#wire==1)
        ''')

    def test_fast_success_uses_normal_one_read_and_cancels_recovery(self):
        self.lua.execute('''
          v:Open();authReply(wire[1]);assert(v.CanInspectAccount and entered==1)
          advance(100);assert(#wire==1 and v._T.authorizationWait==nil)
        ''')

    def test_refresh_retains_verified_view_and_late_success_does_not_reset_current_page(self):
        self.lua.execute('''
          v:Open();authReply(wire[1]);local before=entered
          _OperatorWorkspaceUILogic.PageId='FLAGS';v:RefreshSnapshot();local id=wire[2]
          advance(10);assert(v.CanInspectAccount and v.ScreenRoot.Enable)
          authReply(id);assert(v.CanInspectAccount and entered==before and shown[#shown]=='FLAGS')
          advance(100);assert(#wire==2)
        ''')

    def test_close_or_new_native_actor_cancels_queued_reads_and_late_grant(self):
        self.lua.execute('''
          v:Open();local old=wire[1];advance(10);v:Close();authReply(old);advance(100)
          assert(#wire==1 and not v.CanInspectAccount and v._T.authorizationWait==nil)
          v:Open();local second=wire[2];_UserService.LocalPlayer={PlayerComponent={UserId='different'}}
          advance(10);authReply(second);advance(100)
          assert(#wire==2 and not v.CanInspectAccount and v._T.authorizationWait==nil)
        ''')

    def test_confirmed_denial_clears_protected_history_and_never_auto_retries(self):
        self.lua.execute('''
          v:Open();authReply(wire[1]);v:RefreshSnapshot()
          authReply(wire[2],false,'OPERATOR_FORBIDDEN');advance(100)
          assert(#wire==2 and not _FeatureClientLogic.AdminAuthorized and not v.CanInspectAccount)
          assert(v._T.authorizationWait==nil and navigated==1)
        ''')


if __name__=='__main__':unittest.main()
