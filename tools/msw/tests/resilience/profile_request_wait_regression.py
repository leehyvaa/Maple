"""Profile paid rename intent remains immutable over finite UI waits and bounded proof reads."""
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw/tests/ui'))
import paid_popup_timeout_regression as ui_fixture
from ui_request_ownership_regression import load_authored_handler


class ProfileRequestWaitTests(unittest.TestCase):
    def setUp(self):
        ui_fixture.PaidPopupTimeoutRegression.setUp(self)
        for name in ('OnProfileObserved','OnProfileWriteConfirmed'):
            load_authored_handler(self.h,'ExpeditionProfileUILogic',name)
        self.lua.execute('''
            enabled=true;proofs={};navigations=0
            _UIRequestWaitLogic:RegisterPolicyPort({enabled=function()return enabled end})
            _GameRequestBridgeObservedResultLogic={RequestObservedResult=function(_,b,op,id,q)
                proofs[#proofs+1]={operation=op,id=id,q=q}end}
            _UIScreenStateLogic.Navigate=function(_,action)assert(action=='OPEN_PRODUCT_HOME');navigations=navigations+1 end
            function advance(n)_UIRequestWaitLogic:Advance(n);p:OnUpdate(n)end
            function observed(known,ok)
                local q=proofs[#proofs]
                p:OnProfileObserved({Operation=q.operation,RequestId=q.id,QueryId=q.q,Known=known,Ok=ok})
            end
            function reply(op,id,ok,payload,code)
                p:OnProfileRequestResult({Topic='REQUEST_RESULT',Action=op,PayloadJson={clientActionId=id,
                    ok=ok,payloadJson=payload,code=code or 'OK'}})
            end
        ''')

    def test_rename_silence_returns_home_but_never_resubmits_original_name(self):
        self.lua.execute('''
            p:Confirm();local pending=p._T.profileRequest;local id=calls[1].id
            advance(2);assert(not p.ScreenRoot.Enable and not p.Submitting and navigations==1)
            p.NameInput.Text='Changed';p.SelectedEmblemId='other';p:Open();p:Confirm()
            advance(2);advance(30);p:DispatchProfileRequest()
            assert(#calls==1 and #proofs==1 and proofs[1].id==id)
            assert(pending.name=='Original' and pending.emblemId=='mark' and p.PendingRequestId==id)
        ''')

    def test_unknown_metadata_keeps_rename_and_hidden_completion_never_reopens(self):
        self.lua.execute('''
            p:Confirm();local id=calls[1].id
            reply('SetExpeditionProfile',id,false,nil,'ATOMIC_COMMIT_UNCERTAIN')
            advance(2);observed(false,false);advance(30)
            assert(p.PendingRequestId==id and #calls==1)
            observed(true,true)
            assert(p.PendingRequestId=='' and not p.ScreenRoot.Enable and #calls==1)
            local before=navigations;p:Open()
            assert(#calls==2 and calls[2].op=='GET' and navigations==before)
        ''')

    def test_read_loss_has_two_automatic_queries_and_preserves_user_draft_on_late_read(self):
        self.lua.execute('''
            p:Open();local old=calls[1].id
            p.NameInput.Text='Draft';p.SelectedEmblemId='other'
            advance(10);advance(2);assert(#calls==2 and calls[2].id~=old)
            reply('GetExpeditionProfile',old,true,{profile={name='Stale',emblemId='mark',configured=true}})
            assert(p.NameInput.Text=='Draft')
            reply('GetExpeditionProfile',calls[2].id,true,{profile={name='Saved',emblemId='mark',configured=true}})
            assert(p.NameInput.Text=='Draft' and p.SelectedEmblemId=='other' and p.ProfileLoaded)
        ''')

    def test_persistent_read_loss_is_finite_and_off_still_releases_controls(self):
        self.lua.execute('''
            p:Open();for i=1,8 do advance(10);advance(2)end
            assert(#calls==3 and not p.Submitting)
            p:Confirm();assert(#calls==3)
            p:Close();enabled=false;p:Open();local count=#calls
            advance(30);assert(#calls==count and not p.Submitting)
        ''')

    def test_only_exact_account_proof_clears_rename_and_stale_reply_cannot_overwrite(self):
        self.lua.execute('''
            p:Confirm();local id=calls[1].id;p:Close()
            p:OnProfileWriteConfirmed({RequestId=id,RequestOperation='RequestSetExpeditionProfile',StorageOperation='OTHER'})
            assert(p.PendingRequestId==id)
            p:OnProfileWriteConfirmed({RequestId=id,RequestOperation='RequestSetExpeditionProfile',StorageOperation='EXPEDITION_PROFILE_SET'})
            assert(p.PendingRequestId=='')
            p:Open();local current=calls[2].id
            reply('SetExpeditionProfile',id,true,{profile={name='Stale',emblemId='stale',configured=true}})
            assert(p.PendingRequestId==current and p.NameInput.Text~='Stale')
        ''')

    def test_fast_success_and_definitive_failure_preserve_normal_profile_flow(self):
        self.lua.execute('''
            p:Confirm();local id=calls[1].id
            reply('SetExpeditionProfile',id,true,{profile={name='Saved',emblemId='mark',configured=true}})
            assert(p.Configured and p.PendingRequestId=='' and not p.ScreenRoot.Enable and navigations==1)
            p.SessionActive=true;p.ScreenRoot.Enable=true;p:Confirm();id=calls[2].id
            reply('SetExpeditionProfile',id,false,nil,'EXPEDITION_NAME_RESERVED')
            assert(p.PendingRequestId=='' and not p.Submitting and p.ScreenRoot.Enable)
        ''')


if __name__=='__main__':unittest.main()
