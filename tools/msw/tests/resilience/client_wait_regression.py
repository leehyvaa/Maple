"""Presentation deadlines run authored code; no synthetic success or mutation replay."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class ClientWaitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = create_harness()
        cls.lua = cls.h.lua
        for name in ('UIRequestWaitLogic', 'UIScreenRequestSessionLogic', 'AccountMaintenanceOverlayLogic'):
            cls.h.load_class(name)
        cls.h.load_class('LiveOpsEventBoardUILogic', {'TrackBoardRead', 'Refresh'})
        cls.h.load_class('ShopUILogic', {'TrackShopRead', 'TrackShopOrder', 'AcceptShopWriteConfirmation', 'QueryPurchaseRecovery', 'Refresh'})
        cls.h.load_class('IllustratedLoadingLogic', {'OnUpdate', 'CancelSafely', 'ReleaseWaitVisual'})

    def setUp(self):
        self.lua.execute('''
          log=function()end; log_warning=function()end
          isvalid=function(v)return type(v)=='table' end
          enabled=true; toasts=0; mutations=0
          _ResiliencePolicyLogic={IsClientWaitRecoveryEnabled=function()return enabled end}
          _ToastPresenterLogic={ShowLocalized=function()toasts=toasts+1 end}
          _PresentationCopyCatalogLogic={Text=function(_,key)return key end}
          waiters=_UIRequestWaitLogic; waiters:OnEndPlay()
          sessions=_UIScreenRequestSessionLogic
          sessions.OperationsPolicy={UI_REQUEST_TIMEOUT_SECONDS=12}
          _UIScreenStateLogic={AccountMaintenanceBlocked=false}
          _UIPresentationOverlayOrderLogic={EnsureGlobalOrder=function()end}
          overlay=_AccountMaintenanceOverlayLogic
          overlay.Claims,overlay.Retired,overlay.RetiredOrder={},{},{}
          overlay.Blocker={Enable=false};overlay.Message={Text=''};overlay.RetryButton={Enable=false}
          overlay.RetryLabel=nil;overlay.PendingRecoveryId='';overlay.RetryChecking=false
        ''')

    def check(self, code):
        self.lua.execute(code)

    def test_session_two_second_feedback_ten_second_expiry_without_replay(self):
        self.check('''
          local state=sessions:Begin();assert(sessions:Track(state,'PurchaseShop','r1'))
          waiters:Advance(1.999);assert(toasts==0 and state.actionId=='r1')
          waiters:Advance(.001);assert(toasts==1 and state.nonblocking)
          waiters:Advance(8);assert(state.actionId=='' and state.recovering and state.timeoutPending)
          assert(sessions:AdvanceTimeout(state,0));assert(not sessions:AdvanceTimeout(state,0))
          assert(mutations==0)
        ''')

    def test_fast_response_remains_in_matured_denominator_without_timeout(self):
        self.check('''
          local state=sessions:Begin();sessions:Track(state,'GetShop','fast')
          assert(sessions:Accept(state,'GetShop','fast'));waiters:Advance(10)
          assert(waiters.Counters['GetShop:VISUAL'].eligible==1)
          assert(waiters.Counters['GetShop:VISUAL'].timedOut==0)
          assert(waiters.Counters['GetShop:HARD'].eligible==1)
          assert(waiters.Counters['GetShop:HARD'].timedOut==0)
        ''')

    def test_late_response_only_marks_original_live_visit(self):
        self.check('''
          local state=sessions:Begin();sessions:Track(state,'GetShop','late');waiters:Advance(10)
          assert(not sessions:Accept(state,'GetShop','late'))
          assert(state.lateResultReceived and state.recovering)
          local closed=sessions:Begin();sessions:Track(closed,'GetShop','closed');waiters:Advance(10)
          sessions:Close(closed);sessions:Accept(closed,'GetShop','closed')
          assert(not closed.lateResultReceived)
        ''')

    def test_switch_off_keeps_all_finite_cleanup_and_disables_new_reads(self):
        self.check('''
          local state=sessions:Begin();sessions:Track(state,'GetShop','armed');enabled=false
          waiters:Advance(10);assert(state.timeoutPending and state.actionId=='')
          local protected=sessions:Begin();sessions:Track(protected,'GetShop','protected')
          assert(protected.remaining==10 and waiters.Entries.protected~=nil)
          assert(not waiters:DeferRead(protected,{read=function()error('OFF_READ')end}))
        ''')

    def test_callback_exception_does_not_block_other_owners(self):
        self.check('''
          local a={active=true};local b={active=true};local done=0
          waiters:Track(a,'A','a',{expired=function()error('synthetic')end})
          waiters:Track(b,'B','b',{expired=function()done=done+1 end})
          waiters:Advance(10);assert(done==1 and next(waiters.Entries)==nil)
        ''')

    def test_overlay_releases_only_visual_claim_and_keeps_other_owner(self):
        self.check('''
          overlay:SetClaim('PERSISTENCE','a','waiting',100);assert(overlay.Blocker.Enable)
          overlay:OnUpdate(2);assert(not overlay.Blocker.Enable and overlay.Claims.PERSISTENCE~=nil)
          overlay:OnUpdate(7.9)
          enabled=false;overlay:SetClaim('RESET','b','reset',150)
          overlay:OnUpdate(.1);assert(overlay.Claims.PERSISTENCE==nil and overlay.Claims.RESET~=nil)
          assert(overlay.Blocker.Enable)
        ''')

    def test_server_telemetry_auth_bounds_dedup_and_never_mutates_account(self):
        self.check('''
          senderUserId='u';local bridge={_T={}};local recorded={}
          _UtilLogic={ElapsedSeconds=100}
          _UserService={GetUserEntityByUserId=function()return {PlayerComponent={UserId='u'},GetComponent=function()return bridge end}end}
          _ResilienceReportLogic={RecordCounter=function(_,metric,operation,n)table.insert(recorded,{metric,operation,n})end}
          waiters:ReportWindow(1,{{operation='GetShop',deadline='HARD',eligible=4,timedOut=2}})
          assert(#recorded==2 and recorded[1][2]=='CLIENT:GetShop:HARD')
          waiters:ReportWindow(1,{{operation='GetShop',deadline='HARD',eligible=4,timedOut=2}})
          assert(#recorded==2)
          _UtilLogic.ElapsedSeconds=200
          waiters:ReportWindow(2,{{operation='GetShop',deadline='HARD',eligible=4,timedOut=5}})
          assert(#recorded==2)
        ''')

    def test_overlay_copy_exception_cannot_keep_expired_input_blocker(self):
        self.check('''
          overlay:SetClaim('PERSISTENCE','a','waiting',100)
          local render=overlay.Render;overlay.Render=function()error('synthetic-copy-failure')end
          overlay:OnUpdate(2)
          assert(not overlay.Blocker.Enable and not _UIScreenStateLogic.AccountMaintenanceBlocked)
          overlay:OnUpdate(8)
          assert(overlay.Claims.PERSISTENCE==nil)
          overlay.Render=render
        ''')

    def test_deferred_read_is_coalesced_bounded_and_closed_visit_does_not_run(self):
        self.check('''
          local owner={active=true};local reads=0;local ports={read=function()reads=reads+1 end}
          assert(waiters:DeferRead(owner,ports));assert(waiters:DeferRead(owner,ports))
          waiters:Advance(2);assert(reads==1)
          assert(waiters:DeferRead(owner,ports));waiters:Advance(2);assert(reads==2)
          assert(not waiters:DeferRead(owner,ports))
          local closed={active=true};waiters:DeferRead(closed,ports);waiters:Close(closed)
          waiters:Advance(2);assert(reads==2)
        ''')

    def test_event_board_missing_reply_finishes_with_finite_background_reads(self):
        self.check('''
          local board=_LiveOpsEventBoardUILogic;local reads=0;local serial=0
          board._T={};board.ScreenRoot={Enable=true};board.StatusText={Text=''};board.EnterButton={Entity={Enable=true}}
          _UtilLogic={NewGuid=function()serial=serial+1 return tostring(serial)end}
          _UserService={LocalPlayer={GetComponent=function()return {}end}}
          _GameRequestBridgeFeatureLogic={RequestGetLiveOps=function()reads=reads+1 end}
          board:Refresh();waiters:Advance(2);assert(board.StatusText.Text=='ui.support.loading')
          waiters:Advance(8);assert(board.LatestRequestId=='')
          waiters:Advance(2);waiters:Advance(10)
          waiters:Advance(2);waiters:Advance(10)
          assert(reads==3 and board.LatestRequestId=='')
          assert(board.StatusText.Text=='ui.support.domain_unavailable' and not board.EnterButton.Entity.Enable)
          assert(next(waiters.PendingReads)==nil)
        ''')

    def test_shop_unknown_order_never_replays_and_matching_account_proof_refreshes(self):
        self.check('''
          local shop=_ShopUILogic;local reads=0;local serial=0
          shop._T={waitOwner={active=true},shopOrder={requestId='order',productId='item',quantity=1}}
          shop.ScreenRoot={Enable=true};shop.StatusText={Text=''};shop.ConfirmPopup={Enable=true}
          shop.PurchaseInFlight=true;shop.PendingGetShopId='';shop.PendingPurchaseId='order'
          shop.Render=function()end;shop.CloseConfirmPopup=function()shop.ConfirmPopup.Enable=false end
          _UtilLogic={NewGuid=function()serial=serial+1 return tostring(serial)end}
          _UserService={LocalPlayer={GetComponent=function()return {}end}}
          _GameRequestBridgeSeasonLogic={RequestGetShop=function()reads=reads+1 end,
            RequestPurchaseShopProduct=function()error('MUTATION_REPLAY')end}
          shop:TrackShopOrder();waiters:Advance(2)
          assert(not shop.PurchaseInFlight and not shop.ConfirmPopup.Enable)
          waiters:Advance(8);assert(shop._T.shopOrder~=nil and shop.PendingPurchaseId=='order')
          waiters:Advance(2);waiters:Advance(10)
          assert(reads==1 and next(waiters.PendingReads)==nil)
          shop:AcceptShopWriteConfirmation('order','RequestPurchaseShopProduct','MARKET_BID_DEBIT')
          assert(shop._T.shopOrder~=nil)
          shop:AcceptShopWriteConfirmation('different','RequestPurchaseShopProduct','SHOP_PURCHASE')
          assert(shop._T.shopOrder~=nil)
          shop:AcceptShopWriteConfirmation('order','RequestPurchaseShopProduct','SHOP_PURCHASE')
          assert(shop._T.shopOrder==nil and shop.PendingPurchaseId=='')
          waiters:Advance(2);assert(reads==2 and not shop.PurchaseInFlight)
        ''')

    def test_shop_confirmation_while_closed_does_not_reopen_or_issue_read(self):
        self.check('''
          local shop=_ShopUILogic
          shop._T={waitOwner={active=false},shopOrder={requestId='closed-order'}}
          shop.ScreenRoot={Enable=false};shop.PendingGetShopId='old';shop.PendingPurchaseId='closed-order'
          shop:AcceptShopWriteConfirmation('closed-order','RequestPurchaseShopProduct','SHOP_PURCHASE')
          assert(shop._T.shopOrder==nil and shop._T.shopNeedsRefresh and not shop.ScreenRoot.Enable)
          assert(next(waiters.PendingReads)==nil)
        ''')

    def loading_fixture(self):
        self.check('''
          loading=_IllustratedLoadingLogic;loading._T={};loading.Mode='STARTUP';loading.Generation=1
          loading.Elapsed=0;loading.AssetsReady=false;loading.ContentReady=false;loading.UIWarmReady=false
          loading.Root={Enable=true};loading.Canvas={BlocksRaycasts=true}
          loading.StartupBlackout={Enable=true};loading.StartupBlackoutCanvas={BlocksRaycasts=true}
          loading.AdvanceStartupProgress=function()return 0 end
          loading.SetProgress=function()end
          loading.TickStartupWarmup=function()end;loading.TickArtworkResolution=function()end
          _UIViewportLayoutLogic={InitialLayoutPending=false,StopLoadingLayout=function()end}
          _UILargeScreenLayoutLogic={FreezeSessionLayout=function()return true end}
          _UILogic={ScreenWidth=1920,ScreenHeight=1080}
          busy=true
          _UITransitionStatusLogic={SetBusy=function(_,name,value)busy=value end,SetCoverSettling=function()end,IsBusy=function()return false end}
          _UtilLogic={NewGuid=function()return 'loading' end}
        ''')

    def test_loading_warmup_exception_and_cancel_exception_release_input(self):
        self.loading_fixture()
        self.check('''
          loading.TickStartupWarmup=function()error('synthetic-warmup')end
          _UILargeScreenLayoutLogic.FreezeSessionLayout=function()error('synthetic-layout')end
          loading:OnUpdate(.1)
          assert(loading.Mode=='' and not loading.Root.Enable and not loading.StartupBlackout.Enable)
          assert(not loading.Canvas.BlocksRaycasts and not loading.StartupBlackoutCanvas.BlocksRaycasts and not busy)
        ''')

    def test_loading_two_second_cover_release_does_not_confirm_account(self):
        self.loading_fixture()
        self.check('''
          loading:OnUpdate(.1);waiters:Advance(2)
          assert(not loading.Root.Enable and not loading.StartupBlackout.Enable and not busy)
          assert(not loading.ContentReady and loading.Mode=='STARTUP')
          waiters:Advance(8)
          assert(loading.Mode=='' and not loading.ContentReady)
        ''')

    def test_ready_loading_animation_is_not_counted_as_server_wait(self):
        self.loading_fixture()
        self.check('''
          loading.AssetsReady=true;loading.ContentReady=true;loading.UIWarmReady=true
          loading:OnUpdate(.1);waiters:Advance(2)
          assert(loading.Root.Enable and toasts==0)
          assert(waiters.Counters['IllustratedLoading:VISUAL'].timedOut==0)
        ''')


if __name__ == '__main__':
    unittest.main()
