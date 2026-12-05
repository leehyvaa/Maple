"""Authored profile/energy waits with explicit UI and RPC ports; no live writes."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness, method_bodies, lower_compound_assignments


class PaidPopupTimeoutRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('ExpeditionProfileUILogic')
        self.h.load_class('HeadquartersEnergyPurchaseUILogic')
        self.h.load_class('UIRequestWaitLogic')
        for cls, name in [('ExpeditionProfileUILogic', 'OnProfileRequestResult'),
                          ('HeadquartersEnergyPurchaseUILogic', 'OnPurchaseResult')]:
            p = next((ROOT / 'RootDesk/MyDesk').rglob(cls + '.mlua'))
            source = p.read_text(encoding='utf-8-sig').replace('handler '+name+'(', 'method void '+name+'(')
            body = next(b for n, _, b in method_bodies(source) if n == name)
            self.h.classes[cls][name] = self.h.lua.eval('function(self,event)\n'+lower_compound_assignments(body)+'\nend')
        self.lua = self.h.lua
        self.lua.execute('''
            p=_ExpeditionProfileUILogic; e=_HeadquartersEnergyPurchaseUILogic
            function isvalid(value)return type(value)=='table' end
            _UIScreenRequestSessionLogic={GetOperationsPolicy=function()return {UI_REQUEST_TIMEOUT_SECONDS=10}end}
            _PresentationCopyCatalogLogic={Text=function(_,key)return key end, FormatText=function(_,key)return key end}
            _UIPresentationEventBusLogic={DecodePresentationEnvelope=function(_,t,a,v)return v end,
                DecodeObject=function(_,v)return v end}
            _UIScreenStateLogic={Navigate=function()end}
            _ToastPresenterLogic={ShowLocalized=function()end}
            _NoticePopupLogic={Show=function()end}
            _UILogic={SetSiblingIndex=function()end}
            calls={};bridge={}
            _UserService={LocalPlayer={GetComponent=function()return bridge end}}
            _GameRequestBridgeProfileLogic={
                RequestGetExpeditionProfile=function(_,b,id)table.insert(calls,{op='GET',id=id})end,
                RequestSetExpeditionProfile=function(_,b,name,mark,id)table.insert(calls,{op='SET',id=id,name=name,mark=mark})end}
            _GameRequestBridgeSessionLogic={RequestPurchaseEnergy=function(_,b,n,id)table.insert(calls,{op='ENERGY',id=id,n=n})end}
            p.ScreenRoot={Enable=true,GetChildByName=function()end}
            p.ConfirmButton={Enable=true};p.NameInput={Text='Original'}
            p.StatusText={Text=''};p.SessionActive=true;p.ProfileLoaded=true;p.SelectedEmblemId='mark'
            p.RenderRenameCost=function()end;p.RenderSelection=function()end
            e.PopupRoot={Enable=true,UITransformComponent={}}
            e.ConfirmButton={Enable=true,Entity={}};e.CancelButton={Enable=true,Entity={}};e.StatusText={Text=''}
            e.MinusButton={};e.PlusButton={};e.Bundles=2;e.BundleAmount=10;e.CrystalCost=5
            e.EnergyCurrent=10;e.HoldMax=100;e.Crystals=100;e.PurchaseMaxBundles=10
            function tick(ui,seconds)_UIRequestWaitLogic:Advance(seconds);if ui.OnUpdate then ui:OnUpdate(seconds)end end
            function profileReply(id,ok,payload)
                p:OnProfileRequestResult({Topic='REQUEST_RESULT',Action='SetExpeditionProfile',
                    PayloadJson={clientActionId=id,ok=ok,code='FAIL',payloadJson=payload}})
            end
            function energyReply(id,ok,payload)
                e:OnPurchaseResult({Topic='REQUEST_RESULT',Action='PurchaseEnergy',
                    PayloadJson={clientActionId=id,ok=ok,code='FAIL',payloadJson=payload}})
            end
        ''')

    def test_profile_lost_set_expiry_preserves_frozen_identity_without_manual_replay(self):
        self.lua.execute('''
            p:Confirm();local id=calls[1].id
            tick(p,11);assert(not p.ScreenRoot.Enable and not p.Submitting)
            p.NameInput.Text='Changed';p.SelectedEmblemId='other'
            p:Confirm();assert(#calls==1 and p.PendingRequestId==id and p._T.profileRequest.name=='Original' and p._T.profileRequest.emblemId=='mark')
            for i=1,100 do tick(p,11)end
            assert(#calls==1,'timeout automatically replayed a paid mutation')
        ''')

    def test_profile_reopen_keeps_uncertain_set_and_closed_reply_can_complete_it(self):
        self.lua.execute('''
            p:Confirm();local id=calls[1].id;p:ResetSession();p:Open();tick(p,11);p:Confirm()
            assert(#calls==1 and p.PendingRequestId==id and not p.ScreenRoot.Enable)
            p:ResetSession();profileReply(id,true,{profile={name='Original',emblemId='mark',configured=true}})
            assert(p.PendingRequestId=='');p:Open();assert(calls[#calls].op=='GET')
        ''')

    def test_profile_lost_initial_read_releases_controls_without_manual_retry(self):
        self.lua.execute('''
            p:Open();local id=calls[1].id;tick(p,11);p:Confirm()
            assert(#calls==1 and p.PendingRequestId==id and not p.Submitting)
        ''')

    def test_profile_invalid_success_cannot_clear_unknown_paid_identity(self):
        self.lua.execute('''
            p:Confirm();local id=calls[1].id;profileReply(id,true,{})
            assert(p.PendingRequestId==id);p:Confirm();assert(#calls==1)
        ''')

    def test_profile_save_returns_home_silently_after_first_setup_or_rename(self):
        self.lua.execute('''
            _ToastPresenterLogic={ShowLocalized=function() error('unexpected profile save toast') end}
            local navigations=0
            _UIScreenStateLogic.Navigate=function(_,action) assert(action=='OPEN_PRODUCT_HOME');navigations=navigations+1 end
            for _,configured in ipairs({false,true}) do
                p.SessionActive=true;p.ScreenRoot.Enable=true;p.Configured=configured
                p:Confirm();local id=calls[#calls].id
                profileReply(id,true,{profile={name='Saved',emblemId='mark',configured=true}})
                assert(p.Configured and p.NameInput.Text=='Saved' and p.SelectedEmblemId=='mark')
                assert(not p.SessionActive and not p.ScreenRoot.Enable and p.PendingRequestId=='')
                profileReply(id,true,{profile={name='Stale',emblemId='other',configured=true}})
                assert(p.NameInput.Text=='Saved')
            end
            assert(navigations==2)
        ''')

    def test_energy_lost_reply_preserves_captured_quantity_without_manual_replay(self):
        self.lua.execute('''
            e:Confirm();local id=calls[1].id;e:ResetSession();e:Open();tick(e,11)
            assert(not e.PopupRoot.Enable and e.PendingActionId==id)
            e.Bundles=1;e:Confirm();assert(#calls==1 and e._T.energyRequest.bundles==2)
            for i=1,100 do tick(e,11)end
            assert(#calls==1,'timeout automatically purchased again')
        ''')

    def test_energy_invalid_success_and_foreign_reply_preserve_pending(self):
        self.lua.execute('''
            e:Confirm();local id=calls[1].id;energyReply('foreign',true,{})
            assert(e.PendingActionId==id);energyReply(id,true,nil)
            assert(e.PendingActionId==id);e:Confirm();assert(#calls==1)
        ''')

    def test_energy_late_result_does_not_dismiss_league_confirmation(self):
        self.lua.execute('''
            e:Confirm();local id=calls[1].id;e.Mode='LEAGUE_TICKET';e.LeagueTicket={}
            energyReply(id,true,{granted=20})
            assert(e.PendingActionId=='' and e.PopupRoot.Enable and e.Mode=='LEAGUE_TICKET')
        ''')

    def test_paid_failure_releases_pending_and_next_press_is_a_new_action(self):
        self.lua.execute('''
            e:Confirm();local id=calls[1].id;energyReply(id,false,{})
            assert(e.PendingActionId=='');e:Confirm();assert(calls[2].id~=id)
            p:Confirm();id=calls[3].id;profileReply(id,false,{})
            assert(p.PendingRequestId=='' and p.ConfirmButton.Enable)
        ''')


if __name__ == '__main__':
    unittest.main()
