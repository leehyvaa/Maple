"""Authored headquarters purchases: finite display, frozen intent and exact metadata proof."""
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw/tests/economy'))
sys.path.insert(0,str(ROOT/'tools/msw/tests/ui'))
import energy_purchase_clock_regression as energy_fixture
from ui_request_ownership_regression import load_authored_handler


class HeadquartersPurchaseWaitTests(unittest.TestCase):
    def setUp(self):
        energy_fixture.EnergyPurchasePopupLifetimeRegression.setUp(self)
        self.h.load_class('UIRequestWaitLogic')
        for name in ('OnEnergyObserved','OnEnergyWriteConfirmed','OnEnergyRecoveryHud'):
            load_authored_handler(self.h,'HeadquartersEnergyPurchaseUILogic',name)
        self.lua.execute('''
            view=purchaseView;enabled=true;proofs={};hudReads={}
            _UIRequestWaitLogic:RegisterPolicyPort({enabled=function()return enabled end})
            _GameRequestBridgeObservedResultLogic={RequestObservedResult=function(_,b,op,id,q)
                proofs[#proofs+1]={operation=op,id=id,query=q}end}
            _GameRequestBridgeSessionLogic.RequestScreenData=function(_,b,scope,id)
                assert(scope=='RESOURCE_HUD');hudReads[#hudReads+1]=id end
            function advance(n)_UIRequestWaitLogic:Advance(n);view:OnUpdate(n)end
            function proof(known,ok)
                local q=proofs[#proofs]
                view:OnEnergyObserved({Operation=q.operation,RequestId=q.id,QueryId=q.query,Known=known,Ok=ok})
            end
            function hud(id)
                view:OnEnergyRecoveryHud({Topic='REQUEST_RESULT',Action='GetResourceHud',PayloadJson={
                    clientActionId=id,ok=true,payloadJson={gold=1,energy={current=150},wallet={dimension_crystal=4}}}})
            end
        ''')

    def test_energy_silent_reply_releases_popup_and_never_replays_purchase(self):
        self.lua.execute('''
            view:Open();view:Confirm();local id=purchaseRequests[1]
            advance(2);assert(not view.PopupRoot.Enable and view.PendingActionId==id)
            advance(8);advance(2);assert(#proofs==1 and proofs[1].id==id)
            for i=1,10 do view:Open();view:Confirm();view:DispatchEnergyRequest();advance(30)end
            assert(#purchaseRequests==1 and #proofs==1 and #hudReads==0 and not view.PopupRoot.Enable)
        ''')

    def test_energy_unknown_metadata_retains_id_then_proof_releases_and_refreshes_once(self):
        self.lua.execute('''
            view:Open();view:Confirm();local id=purchaseRequests[1]
            purchase_reply(id,false,'ATOMIC_COMMIT_UNCERTAIN')
            advance(2);proof(false,false);advance(30)
            assert(view.PendingActionId==id and #proofs==1 and #purchaseRequests==1)
            proof(true,true);assert(view.PendingActionId=='')
            advance(2);assert(#hudReads==1 and #purchaseRequests==1 and purchaseNotices==0)
            hud(hudReads[1]);assert(hudApplies==1)
            proof(true,true);advance(30);assert(#hudReads==1 and hudApplies==1)
        ''')

    def test_energy_closed_late_result_discards_old_hud_and_new_purchase_supersedes_refresh(self):
        self.lua.execute('''
            view:Open();view:Confirm();local id=purchaseRequests[1];view:Cancel()
            purchase_reply(id,true,'OK',{granted=100,hud={gold=999,energy={},wallet={}}})
            assert(view.PendingActionId=='' and hudApplies==0 and purchaseNotices==0)
            advance(2);assert(#hudReads==1)
            view:Open();view:Confirm();local nextId=purchaseRequests[2]
            assert(nextId~=id)
            hud(hudReads[1]);assert(hudApplies==0 and view.PendingActionId==nextId)
        ''')

    def test_energy_fast_success_and_definite_rejection_keep_single_action_behavior(self):
        self.lua.execute('''
            view:Open();view:Confirm();local id=purchaseRequests[1]
            purchase_reply(id,true,'OK',{granted=100,hud={gold=1,energy={},wallet={}}})
            assert(view.PendingActionId=='' and purchaseNotices==1 and hudApplies==1)
            advance(30);assert(#proofs==0 and #hudReads==0)
            view:Open();view:Confirm();purchase_reply(purchaseRequests[2],false,'RESOURCE_LOW_dimension_crystal',{})
            assert(view.PendingActionId=='' and #purchaseRequests==2)
        ''')

    def test_energy_off_preserves_mandatory_expiry_and_exact_account_confirmation(self):
        self.lua.execute('''
            enabled=false;view:Open();view:Confirm();local id=purchaseRequests[1]
            advance(30);assert(not view.PopupRoot.Enable and view.PendingActionId==id and #proofs==0)
            view:OnEnergyWriteConfirmed({RequestId=id,RequestOperation='RequestPurchaseEnergy',StorageOperation='OTHER'})
            assert(view.PendingActionId==id)
            view:OnEnergyWriteConfirmed({RequestId=id,RequestOperation='RequestPurchaseEnergy',StorageOperation='ENERGY_PURCHASE'})
            assert(view.PendingActionId=='' and #hudReads==0)
            enabled=true;view:OnUpdate(0);advance(2)
            assert(#hudReads==1 and #proofs==0 and #purchaseRequests==1)
        ''')

    def prepare_league(self):
        self.h.load_class('HeadquartersLeagueRequestLogic')
        self.h.load_class('HeadquartersLeaguePresenterLogic', {'Install','RefreshLeague','SubmitTicketRecharge','OnUpdate'})
        self.h.load_class('HeadquartersUILogic', set())
        load_authored_handler(self.h,'HeadquartersUILogic','OnHeadquartersRequestResult')
        for name in ('OnRechargeObserved','OnRechargeConfirmed'):
            load_authored_handler(self.h,'HeadquartersLeagueRequestLogic',name)
        self.lua.execute('''
            presenter=_HeadquartersLeaguePresenterLogic; recovery=_HeadquartersLeagueRequestLogic
            leagueScreen='HOME';leagueRoot={Enable=true};leagueTemp={};leagueCalls={};leagueRenders=0;leagueToasts=0
            leagueState='CONTENT'
            local context={ScreenRoot=leagueRoot,GetCurrentScreen=function()return leagueScreen end,
                GetTemp=function()return leagueTemp end,GetBridge=function()return {}end,
                GetLatestLeague=function()return {ticket={balance=0,maximum=5,rechargeRemaining=3}}end,
                SetState=function(state)leagueState=state end,FormatErrorMessage=function(code)return code end,
                ShowToast=function()leagueToasts=leagueToasts+1 end}
            presenter.RenderButtons=function()end;presenter.RenderLeague=function()leagueRenders=leagueRenders+1 end
            presenter.IsLeagueUnlocked=function()return true end;presenter.UpdateLeagueWelcome=function()end
            presenter:Install('default',context)
            _GameRequestBridgeLeagueLogic={RequestGetLeague=function(_,b,id)leagueCalls[#leagueCalls+1]={op='READ',id=id}end,
                RequestRechargeLeagueTicket=function(_,b,id)leagueCalls[#leagueCalls+1]={op='BUY',id=id}end}
            function leagueReply(op,id,ok,payload,code)
                _HeadquartersUILogic:OnHeadquartersRequestResult({Topic='REQUEST_RESULT',Action=op,
                    PayloadJson={clientActionId=id,ok=ok,payloadJson=payload or {league={}},code=code or 'OK'}})
            end
            function leagueTick(n)_UIRequestWaitLogic:Advance(n);presenter:OnUpdate(n)end
            function leagueProof(known,ok)
                local q=proofs[#proofs]
                recovery:OnRechargeObserved({Operation=q.operation,RequestId=q.id,QueryId=q.query,Known=known,Ok=ok})
            end
        ''')

    def test_league_arbitrary_read_never_unlocks_unknown_recharge(self):
        self.prepare_league()
        self.lua.execute('''
            presenter:SubmitTicketRecharge('default');local id=leagueCalls[1].id
            assert(leagueState=='SUBMITTING')
            leagueTick(2);assert(leagueState=='CONTENT' and recovery:HasPending())
            presenter:RefreshLeague('default');local read=leagueCalls[2].id
            leagueReply('GetLeague',read,true,{league={ticket={balance=1}}})
            assert(recovery:HasPending() and leagueTemp.hqMutationIds.RechargeLeagueTicket==id)
            presenter:SubmitTicketRecharge('default');assert(#leagueCalls==2)
            leagueTick(8);leagueTick(2);assert(#proofs==1 and proofs[1].id==id)
            leagueProof(false,false);leagueTick(30);assert(recovery:HasPending() and #leagueCalls==2)
        ''')

    def test_league_exact_metadata_proof_refreshes_once_without_toast_or_charge(self):
        self.prepare_league()
        self.lua.execute('''
            presenter:SubmitTicketRecharge('default');local id=leagueCalls[1].id
            leagueReply('RechargeLeagueTicket',id,false,nil,'ATOMIC_COMMIT_UNCERTAIN')
            leagueTick(2);leagueProof(true,true);leagueTick(2)
            assert(not recovery:HasPending() and #leagueCalls==2 and leagueCalls[2].op=='READ')
            leagueReply('GetLeague',leagueCalls[2].id,true,{league={ticket={balance=1}}})
            assert(leagueRenders==1 and leagueToasts==0)
            leagueProof(true,true);leagueTick(30);assert(#leagueCalls==2)
        ''')

    def test_league_navigation_temp_reset_does_not_forget_purchase_or_apply_late_payload(self):
        self.prepare_league()
        self.lua.execute('''
            presenter:SubmitTicketRecharge('default');local id=leagueCalls[1].id
            leagueScreen='OTHER';leagueRoot.Enable=false;leagueTemp.hqMutationIds={}
            presenter:OnUpdate(0);presenter:SubmitTicketRecharge('default');assert(#leagueCalls==1)
            leagueReply('RechargeLeagueTicket',id,true,{league={ticket={balance=999}}})
            assert(not recovery:HasPending() and leagueRenders==0 and leagueToasts==0)
            leagueTick(30);assert(#leagueCalls==1)
            leagueScreen='HOME';leagueRoot.Enable=true;presenter:OnUpdate(0);leagueTick(2)
            assert(#leagueCalls==2 and leagueCalls[2].op=='READ')
        ''')

    def test_league_normal_fast_success_renders_once_and_exact_account_proof_works_off(self):
        self.prepare_league()
        self.lua.execute('''
            presenter:SubmitTicketRecharge('default');local id=leagueCalls[1].id
            leagueReply('RechargeLeagueTicket',id,true,{league={ticket={balance=1}}})
            leagueReply('RechargeLeagueTicket',id,true,{league={ticket={balance=999}}})
            assert(leagueRenders==1 and leagueToasts==1 and not recovery:HasPending())
            enabled=false;presenter:SubmitTicketRecharge('default');id=leagueCalls[2].id
            leagueTick(30);assert(leagueState=='CONTENT' and #proofs==0 and recovery:HasPending())
            recovery:OnRechargeConfirmed({RequestId=id,RequestOperation='RequestRechargeLeagueTicket',StorageOperation='OTHER'})
            assert(recovery:HasPending())
            recovery:OnRechargeConfirmed({RequestId=id,RequestOperation='RequestRechargeLeagueTicket',StorageOperation='LEAGUE_TICKET_RECHARGE'})
            assert(not recovery:HasPending() and #leagueCalls==2)
            enabled=true;presenter:OnUpdate(0);leagueTick(2)
            assert(#leagueCalls==3 and leagueCalls[3].op=='READ')
        ''')

    def test_league_read_silence_is_bounded_and_cannot_hold_home_loading(self):
        self.prepare_league()
        self.lua.execute('''
            leagueState='LOADING';presenter:RefreshLeague('default')
            for i=1,8 do leagueTick(10);leagueTick(2)end
            assert(leagueState=='CONTENT' and #leagueCalls==3 and leagueRenders==0)
        ''')


if __name__=='__main__':unittest.main()
