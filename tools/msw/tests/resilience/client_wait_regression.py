"""Presentation deadlines run authored code; no synthetic success or mutation replay."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness
sys.path.insert(0, str(ROOT / 'tools/msw/tests/ui'))
from ui_request_ownership_regression import load_authored_handler


class ClientWaitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = create_harness()
        cls.lua = cls.h.lua
        cls.native_json_encode = cls.lua.globals()._HttpService.JSONEncode
        for name in ('UIRequestWaitLogic', 'UIScreenRequestSessionLogic', 'AccountMaintenanceOverlayLogic'):
            cls.h.load_class(name)
        cls.h.load_class('ResilienceClientMetricBridgeLogic')
        cls.h.load_class('UIScreenCoordinatorLogic', {'InstallResilienceWaitPorts'})
        cls.h.load_class('ServerApplicationCompositionLogic', {'InstallResilienceClientMetricPorts'})
        cls.h.load_class('GameRequestBridgeSupportLogic', {'ApplyResult'})
        cls.h.load_class('AccountAvailabilityPresentationLogic')
        cls.h.load_class('UIScreenCoordinatorLogic', {'InstallClientAvailabilityPorts'})
        cls.h.load_class('LiveOpsEventBoardUILogic', {'TrackBoardRead', 'Refresh'})
        cls.h.load_class('ShopUILogic', {'TrackShopRead', 'TrackShopOrder', 'AcceptShopWriteConfirmation', 'QueryPurchaseRecovery', 'Refresh'})
        cls.h.load_class('IllustratedLoadingLogic', {'OnUpdate', 'CancelSafely', 'ReleaseWaitVisual'})
        cls.h.load_class('GameRequestBridgeComponent', {'RequestLoadThroughPort', 'ScheduleLoadRetry', 'SendLoadRecovery', 'AdvanceLoadRecovery', 'ResumeBootstrapRead', 'CancelLoadRetry'})
        cls.h.load_class('ExpeditionMaintenanceUILogic', {'TrackMaintenanceWait', 'ScheduleMaintenanceRead', 'TrackMaintenanceMutation', 'AcceptMaintenanceMutation', 'ObserveMaintenanceWriteConfirmation'})
        cls.h.load_class('HeadquartersAlliancePresenterLogic', {'IsAllianceOperation', 'BeginRequest', 'TrackAllianceWait', 'OwnsResponse', 'ConsumeResponse', 'RecoverResponseView', 'ObserveAllianceBusinessConfirmation', 'DonateAlliance', 'FinishDonation', 'ResolveTarget', 'EnsureAllianceInput'})
        cls.h.load_class('PostSettlementGrowthQueueLogic', {'GetBridge', 'SendAcknowledgement', 'ScheduleAcknowledgementRead', 'ConfirmAcknowledgement'})
        cls.h.load_class('HeadquartersExplorationEntryLogic')
        load_authored_handler(cls.h, 'HeadquartersExplorationEntryLogic', 'OnRequestResult')

    def setUp(self):
        self.lua.execute('''
          log=function()end; log_warning=function()end
          isvalid=function(v)return type(v)=='table' end
          enabled=true; toasts=0; mutations=0
          _ResiliencePolicyLogic={IsClientWaitRecoveryEnabled=function()return enabled end}
          _ToastPresenterLogic={ShowLocalized=function()toasts=toasts+1 end}
          _PresentationCopyCatalogLogic={Text=function(_,key)return key end}
          waiters=_UIRequestWaitLogic; waiters:OnEndPlay()
          _UIScreenCoordinatorLogic:InstallResilienceWaitPorts()
          _ResilienceClientMetricBridgeLogic:OnEndPlay()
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

    def bootstrap_fixture(self):
        self.check('''
          reads={}; client=setmetatable({_T={bootstrapReadId='boot'},LoadPort=function(id)table.insert(reads,id)end,
            RunWhenWired=function(_,callback)callback()end},{__index=_GameRequestBridgeComponent})
          policy={maxAttempts=20,delayMs=500,millisecondsPerSecond=1000}
          _TimerService={SetTimerOnce=function()error('NO_NATIVE_TIMER_REQUIRED')end}
        ''')

    def test_maintenance_silent_read_has_finite_queries_and_retains_snapshot(self):
        self.check('''
          local view=_ExpeditionMaintenanceUILogic;local reads=0;local serial=0
          view._T={waitOwner={active=true},maintenanceLoadId='initial',snapshot={gold=17}}
          view.ScreenRoot={Enable=true};view.StatusText={Text=''}
          _UtilLogic={NewGuid=function()serial=serial+1 return tostring(serial)end}
          view.Bridge={RequestLoadCached=function()reads=reads+1 end}
          view:TrackMaintenanceWait('Load','initial',true);waiters:Advance(2)
          assert(view.StatusText.Text=='ui.support.loading' and view._T.snapshot.gold==17)
          waiters:Advance(8);waiters:Advance(2);waiters:Advance(10)
          waiters:Advance(2);waiters:Advance(10)
          assert(reads==2 and view._T.maintenanceLoadId=='' and view._T.snapshot.gold==17)
          assert(view.StatusText.Text=='ui.support.domain_unavailable')
        ''')

    def entry_fixture(self):
        self.check('''
          entry=_HeadquartersExplorationEntryLogic;entry._T={};entry.RequestId='';entry.Phase='IDLE';entry.TimeoutId=0
          entryReads={};entryProofReads={};entryFullReads={};entryRoutes={};entryButton={Enable=false};local serial=0
          entryBridge={RequestLoadCached=function(_,id)table.insert(entryFullReads,id)end}
          _UtilLogic={ElapsedSeconds=0,NewGuid=function()serial=serial+1 return tostring(serial)end}
          _TimerService={ClearTimer=function()error('NATIVE_TIMER_UNAVAILABLE')end,SetTimerOnce=function()error('NO_TIMER')end}
          _UIScreenStateLogic.CurrentScreen='PRODUCT_HOME';_UIScreenStateLogic.Navigate=function(_,action)table.insert(entryRoutes,action)end
          _GameRequestBridgeSessionLogic={RequestScreenData=function(_,bridge,scope,id)table.insert(entryReads,id)end}
          _GameRequestBridgeObservedResultLogic={RequestObservedResult=function(_,bridge,operation,id,query)
            table.insert(entryProofReads,{operation=operation,id=id,query=query})end}
          _UIPresentationEventBusLogic={DecodePresentationEnvelope=function(_,topic,action,raw)return raw end,
            DecodeObject=function(_,raw)return raw end}
          _PostSettlementGrowthQueueLogic.Active=false
          _NoticePopupLogic={Show=function()end}
          _PresentationCopyCatalogLogic.FormatLegacy=function(_,text)return text end
          entry.RegisteredContexts={default={ScreenRoot={Enable=true},GetCurrentScreen=function()return 'HOME' end,
            ManualButton=entryButton,GetBridge=function()return entryBridge end}}
          entry._T.entryRunId='old-run';entry._T.entryJobId=''
        ''')

    def test_entry_missing_mutation_releases_display_and_reserves_post_proof_read(self):
        self.entry_fixture()
        self.check('''
          entry:BeginRequest('ABANDON');local original=entry.RequestId
          waiters:Advance(2);assert(entryButton.Enable)
          waiters:Advance(8);assert(entry.RequestId=='' and entry._T.entryPending.id==original)
          waiters:Advance(2);local first=entry.RequestId
          assert(#entryReads==0 and #entryProofReads==1 and entry.Phase=='PROOF_RECOVERY')
          entry:ObserveEntryResult(first,'ManualCommand',original,false,false,'UNKNOWN')
          assert(entry.Phase=='RECOVERING' and entry._T.entryPending.id==original and #entryRoutes==0)
          entry:OnUpdate(100);waiters:Advance(100);assert(#entryProofReads==1 and #entryReads==0)
          entry:ObserveEntryConfirmation('wrong');assert(not entry._T.entryPending.confirmed)
          entry:ObserveEntryConfirmation(original);waiters:Advance(2);assert(#entryReads==1)
          entry:OnRequestResult({Topic='REQUEST_RESULT',Action='GetDispatchData',PayloadJson={clientActionId=entry.RequestId,ok=true,payloadJson={}}})
          assert(entry.Phase=='IDLE' and entry._T.entryPending==nil and #entryRoutes==1)
        ''')

    def test_entry_navigation_keeps_intent_and_late_proof_never_reopens_other_screen(self):
        self.entry_fixture()
        self.check('''
          entry:BeginRequest('ABANDON');local original=entry.RequestId
          entry:ResetSession();assert(entry._T.entryPending.id==original and entry.Phase=='RECOVERING')
          _UIScreenStateLogic.CurrentScreen='SHOP'
          entry:ObserveEntryConfirmation(original);entry:OnUpdate(100);waiters:Advance(100)
          assert(#entryReads==0 and #entryRoutes==0 and entry._T.entryPending.confirmed)
          entry:OnEndPlay();assert(entry._T.entryPending==nil and entry.Phase=='IDLE')
        ''')

    def test_entry_unknown_failure_keeps_original_intent_and_preproof_read_cannot_finish(self):
        self.entry_fixture()
        self.check('''
          entry:BeginRequest('ACK_CLOSURE');local original=entry.RequestId
          entry:OnRequestResult({Topic='REQUEST_RESULT',Action='AcknowledgeExplorationClosure',
            PayloadJson={clientActionId=original,ok=false,code='SAVE_FAILED'}})
          assert(entry.Phase=='RECOVERING' and entryButton.Enable and entry._T.entryPending.id==original)
          waiters:Advance(2);local stale=entry.RequestId;assert(#entryProofReads==1 and #entryReads==0)
          entry:ObserveEntryConfirmation(original)
          entry:OnRequestResult({Topic='REQUEST_RESULT',Action='GetDispatchData',PayloadJson={clientActionId=stale,ok=true,payloadJson={}}})
          assert(#entryRoutes==0)
          waiters:Advance(2);assert(#entryReads==1 and entry.RequestId~=stale)
        ''')

    def test_entry_lost_success_proof_and_later_push_finish_only_original_live_home(self):
        self.entry_fixture()
        self.check('''
          entry:BeginRequest('ABANDON');local original=entry.RequestId
          waiters:Advance(10);waiters:Advance(2);local query=entry.RequestId
          entry:ObserveEntryResult(query,'ManualCommand',original,false,false,'UNKNOWN')
          assert(entry.Phase=='RECOVERING' and #entryReads==0)
          entry:ObserveEntryResult(query,'ClaimResult',original,true,true,'OK')
          assert(not entry._T.entryPending.confirmed)
          _UIScreenStateLogic.CurrentScreen='SHOP';entry:ResetSession()
          entry:ObserveEntryResult(query,'ManualCommand',original,true,true,'OK')
          waiters:Advance(20);assert(#entryReads==0 and #entryRoutes==0)
          _UIScreenStateLogic.CurrentScreen='PRODUCT_HOME';entry:OnUpdate(.1);waiters:Advance(2)
          local latest=entry.RequestId;assert(#entryReads==1 and #entryProofReads==1)
          entry:ObserveEntryResult(query,'ManualCommand',original,true,true,'OK')
          assert(entry.RequestId==latest)
          entry:OnRequestResult({Topic='REQUEST_RESULT',Action='GetDispatchData',PayloadJson={clientActionId=latest,ok=true,payloadJson={}}})
          assert(entry.Phase=='IDLE' and #entryRoutes==1)
        ''')

    def test_entry_unanswered_proof_is_requeried_every_thirty_seconds_and_known_failure_releases_home(self):
        # The server observer can expire without a push; HOME must not stay RECOVERING for the session.
        self.entry_fixture()
        self.check('''
          _UtilLogic.ElapsedSeconds=100
          entry:BeginRequest('ABANDON');local original=entry.RequestId
          waiters:Advance(10);waiters:Advance(2);local first=entry.RequestId
          entry:ObserveEntryResult(first,'ManualCommand',original,false,false,'UNKNOWN')
          _UtilLogic.ElapsedSeconds=129;entry:OnUpdate(.1);assert(#entryProofReads==1)
          _UtilLogic.ElapsedSeconds=130;entry:OnUpdate(.1);assert(#entryProofReads==2 and entryProofReads[2].id==original)
          entry:OnUpdate(.1);assert(#entryProofReads==2)
          local second=entry.RequestId
          entry:ObserveEntryResult(second,'ManualCommand',original,true,false,'REQUEST_NOT_STARTED')
          assert(entry.Phase=='IDLE' and entry._T.entryPending==nil and entryButton.Enable and #entryRoutes==0)
        ''')

    def test_entry_spent_budget_without_any_proof_sends_one_now(self):
        # A pre-proof read could spend the budget before any proof went out; nil proofAt used to mean "never".
        self.entry_fixture()
        self.check('''
          _UtilLogic.ElapsedSeconds=100
          entry:BeginRequest('ABANDON');local original=entry.RequestId
          waiters:Advance(10);entry.RequestId='';entry.Phase='RECOVERING'
          entry._T.entryWaitOwner.waitReads=1;entry._T.entryPending.proofAt=nil
          entry:ScheduleEntryRecovery();assert(#entryProofReads==1 and entryProofReads[1].id==original)
          entry.RequestId='';entry:ScheduleEntryRecovery();assert(#entryProofReads==1,'then the 30 s spacing applies')
        ''')

    def test_entry_late_definite_rejection_of_original_mutation_is_final(self):
        self.entry_fixture()
        self.check('''
          entry:BeginRequest('ABANDON');local original=entry.RequestId
          waiters:Advance(10);waiters:Advance(2);assert(entry.Phase=='PROOF_RECOVERY')
          entry:OnRequestResult({Topic='REQUEST_RESULT',Action='ManualCommand',PayloadJson={clientActionId=original,ok=false,code='SAVE_FAILED'}})
          assert(entry._T.entryPending~=nil)
          entry:OnRequestResult({Topic='REQUEST_RESULT',Action='ManualCommand',PayloadJson={clientActionId=original,ok=false,code='RUN_VERSION_CONFLICT'}})
          assert(entry.Phase=='IDLE' and entry._T.entryPending==nil and entry.RequestId=='')
        ''')

    def test_entry_confirmed_intent_with_spent_read_budget_is_released(self):
        self.entry_fixture()
        self.check('''
          entry:BeginRequest('ABANDON');local original=entry.RequestId
          waiters:Advance(10);waiters:Advance(2)
          entry:ObserveEntryConfirmation(original);waiters:Advance(2);assert(#entryReads==1)
          local verify=entry.RequestId
          entry:OnRequestResult({Topic='REQUEST_RESULT',Action='GetDispatchData',PayloadJson={clientActionId=verify,ok=false,code='STORAGE_READ_FAILED'}})
          entry:OnUpdate(.1);waiters:Advance(2)
          assert(entry.Phase=='IDLE' and entry._T.entryPending==nil and entryButton.Enable)
        ''')

    def test_entry_silent_reads_have_two_query_limit_without_native_timer_or_permanent_owner(self):
        self.entry_fixture()
        self.check('''
          entry:BeginRequest('READ');waiters:Advance(10);waiters:Advance(2)
          waiters:Advance(10);waiters:Advance(2);waiters:Advance(10)
          entry:OnUpdate(100);waiters:Advance(100)
          assert(#entryReads==2 and entry.Phase=='IDLE' and entry.RequestId=='' and entry._T.entryPending==nil)
          assert(entryButton.Enable and #entryRoutes==0)
        ''')

    def test_entry_growth_recovery_preserves_full_snapshot_and_original_slot_identity(self):
        self.entry_fixture()
        self.check('''
          local fullSeen=false
          _PostSettlementGrowthQueueLogic.BeginWithCompletion=function(_,snapshot,completion)fullSeen=snapshot.full==true return true end
          entry:BeginRequest('RECOVERY_LOAD');waiters:Advance(10);waiters:Advance(2)
          assert(#entryFullReads==1 and #entryReads==0 and entry.Phase=='VERIFY_GROWTH_RECOVERY')
          entry:OnRequestResult({Topic='REQUEST_RESULT',Action='Load',PayloadJson={clientActionId=entry.RequestId,ok=true,payloadJson={full=true}}})
          assert(fullSeen and entry.Phase=='GROWTH')
          entry:OnEndPlay();entry._T.entryRunId='old-run';entry._T.entryJobId=''
          entry:BeginRequest('VERIFY');waiters:Advance(10);waiters:Advance(2)
          entry:OnRequestResult({Topic='REQUEST_RESULT',Action='GetDispatchData',PayloadJson={clientActionId=entry.RequestId,ok=true,
            payloadJson={activeRun={state='ACTIVE_WAITING_INPUT',run={runId='different-run'}}}}})
          assert(entry.Phase=='IDLE' and entry._T.entryPending==nil and #entryRoutes==0)
        ''')

    def test_maintenance_timeout_releases_only_own_mutation_and_late_never_applies_payload(self):
        self.check('''
          local view=_ExpeditionMaintenanceUILogic;local reads=0
          view._T={waitOwner={active=true}};view.ScreenRoot={Enable=true};view.StatusText={Text=''}
          view.ReleaseConfirm={Enable=true};view.PromotionConfirmPopup={Enable=true}
          view.Bridge={RequestLoadCached=function()reads=reads+1 end}
          view.MaintenanceMutationContextStamp=function()return 'member-a' end
          view:TrackMaintenanceMutation('EquipItem','old');waiters:Advance(2)
          assert(not view.ReleaseConfirm.Enable and not view.PromotionConfirmPopup.Enable)
          view:TrackMaintenanceMutation('SetGrowthPolicy','new');waiters:Advance(8)
          assert(view._T.maintenanceRequestIds.EquipItem==nil and view._T.maintenanceRequestIds.SetGrowthPolicy=='new')
          assert(not view:AcceptMaintenanceMutation('EquipItem','old'))
          _UIRequestWaitLogic:Close(view._T.waitOwner);waiters:Advance(2);assert(reads==0)
        ''')

    def test_alliance_silent_mutation_releases_view_and_only_reads_same_alliance(self):
        self.check('''
          local data={reads={},readScreens={},mutations={},mutationScreens={},requests={},revision=0,screen='ALLIANCE'}
          local view={ScreenRoot={Enable=true},GetBridge=function()return {}end,GetCurrentScreen=function()return data.screen end,
            SetState=function(state,message)data.state=state data.message=message end,
            GetTempAllianceDonation=function()return nil end}
          for method,key in pairs({HqReadIds='reads',HqReadScreens='readScreens',HqMutationIds='mutations',
            HqMutationScreens='mutationScreens',AllianceRequests='requests',AllianceRevision='revision',AllianceAccepted='accepted'}) do
            view['GetTemp'..method]=function()return data[key]end
            view['SetTemp'..method]=function(value)data[key]=value end
          end
          local queries=0;local serial=0
          _UtilLogic={NewGuid=function()serial=serial+1 return tostring(serial)end}
          _GameRequestBridgeAllianceLogic={RequestGetAlliance=function(_,bridge,alliance,id)assert(alliance=='A') queries=queries+1 end}
          local presenter=_HeadquartersAlliancePresenterLogic
          local id=presenter:BeginRequest(view,'AllianceShop','A','');waiters:Advance(2)
          assert(data.state=='CONTENT')
          data.state='SUBMITTING';assert(presenter:BeginRequest(view,'AllianceShop','A','')=='')
          assert(data.state=='CONTENT');waiters:Advance(8)
          assert(data.mutations.AllianceShop==nil and data.requests.AllianceShop.unresolved)
          assert(presenter:BeginRequest(view,'AllianceShop','A','')=='')
          waiters:Advance(2);assert(queries==1)
          assert(presenter:OwnsResponse(view,'AllianceShop',id));assert(not data.requests.AllianceShop.unresolved)
          data.mutations={};data.screen='HOME';waiters:Advance(30);assert(queries==1)
        ''')

    def test_maintenance_account_proof_uses_reserved_read_without_synthetic_success(self):
        self.check('''
          local view=_ExpeditionMaintenanceUILogic;local reads=0;local serial=0
          view._T={waitOwner={active=true}};view.ScreenRoot={Enable=true};view.StatusText={Text=''}
          view.ReleaseConfirm={Enable=true};view.PromotionConfirmPopup={Enable=true}
          view.Bridge={RequestLoadCached=function()reads=reads+1 end}
          view.MaintenanceMutationContextStamp=function()return 'member-a' end
          _UtilLogic={NewGuid=function()serial=serial+1 return tostring(serial)end}
          view:TrackMaintenanceMutation('EquipItem','order');waiters:Advance(10)
          waiters:Advance(2);waiters:Advance(10);assert(reads==1 and next(waiters.PendingReads)==nil)
          view:ObserveMaintenanceWriteConfirmation('wrong');assert(next(waiters.PendingReads)==nil)
          view:ObserveMaintenanceWriteConfirmation('order');waiters:Advance(2)
          assert(reads==2 and view._T.maintenanceRequestIds.EquipItem==nil)
          assert(not view.ReleaseConfirm.Enable and not view.PromotionConfirmPopup.Enable)
        ''')

    def test_alliance_business_proof_releases_only_matching_intent_and_reserved_read(self):
        self.check('''
          local data={reads={},readScreens={},mutations={},mutationScreens={},requests={},revision=0,screen='ALLIANCE'}
          local view={ScreenRoot={Enable=true},GetBridge=function()return {}end,GetCurrentScreen=function()return data.screen end,
            SetState=function(state,message)data.state=state data.message=message end,
            GetTempAllianceDonation=function()return nil end}
          for method,key in pairs({HqReadIds='reads',HqReadScreens='readScreens',HqMutationIds='mutations',
            HqMutationScreens='mutationScreens',AllianceRequests='requests',AllianceRevision='revision',AllianceAccepted='accepted'}) do
            view['GetTemp'..method]=function()return data[key]end
            view['SetTemp'..method]=function(value)data[key]=value end
          end
          local queries=0;local serial=0
          _UtilLogic={NewGuid=function()serial=serial+1 return tostring(serial)end}
          _GameRequestBridgeAllianceLogic={RequestGetAlliance=function()queries=queries+1 end}
          local presenter=_HeadquartersAlliancePresenterLogic
          local id=presenter:BeginRequest(view,'AllianceShop','A','');waiters:Advance(10)
          waiters:Advance(2);waiters:Advance(10)
          assert(queries==1 and next(waiters.PendingReads)==nil and data.requests.AllianceShop.unresolved)
          presenter:ObserveAllianceBusinessConfirmation(view,id,'RequestPurchaseAllianceShop','MARKET_BIDS')
          presenter:ObserveAllianceBusinessConfirmation(view,'other','RequestPurchaseAllianceShop','ALLIANCE_FINANCIAL')
          assert(data.requests.AllianceShop.unresolved)
          presenter:ObserveAllianceBusinessConfirmation(view,id,'RequestPurchaseAllianceShop','ALLIANCE_FINANCIAL')
          waiters:Advance(2);assert(queries==2 and not data.requests.AllianceShop.unresolved)
          presenter:ObserveAllianceBusinessConfirmation(view,id,'RequestPurchaseAllianceShop','ALLIANCE_FINANCIAL')
          waiters:Advance(10);waiters:Advance(20);assert(queries==2)
        ''')

    def alliance_donation_fixture(self):
        self.check('''
          donationData={reads={},readScreens={},mutations={},mutationScreens={},requests={},revision=0,
            screen='ALLIANCE',button={Enable=true},input={Text='A'},sent={},queries=0,timerCreates=0,timerClears=0}
          donationView={ScreenRoot={Enable=true},GetBridge=function()return {}end,
            GetCurrentScreen=function()return donationData.screen end,
            SetState=function(state,message)donationData.state=state donationData.message=message end,
            GetLatestAlliance=function()return {allianceId='A',viewerRole='MEMBER'}end,
            GetTempAllianceIdInput=function()return donationData.input end,
            GetDonateAllianceButton=function()return donationData.button end}
          for method,key in pairs({HqReadIds='reads',HqReadScreens='readScreens',HqMutationIds='mutations',
            HqMutationScreens='mutationScreens',AllianceRequests='requests',AllianceRevision='revision',
            AllianceAccepted='accepted',AllianceDonation='donation'}) do
            donationView['GetTemp'..method]=function()return donationData[key]end
            donationView['SetTemp'..method]=function(value)donationData[key]=value end
          end
          local serial=0
          _UtilLogic={NewGuid=function()serial=serial+1 return tostring(serial)end}
          _UIPresentationRuleCatalogLogic={GetInteger=function(_,key)
            assert(key=='HEADQUARTERS_QUICK_DONATION_AMOUNT') return 17 end}
          _TimerService={SetTimerOnce=function()donationData.timerCreates=donationData.timerCreates+1 error('TIMER_CREATE_FAILED')end,
            ClearTimer=function()donationData.timerClears=donationData.timerClears+1 error('TIMER_CLEAR_FAILED')end}
          _GameRequestBridgeAllianceLogic={RequestDonateAlliance=function(_,bridge,id,amount,request)
              table.insert(donationData.sent,{id=id,amount=amount,request=request})end,
            RequestGetAlliance=function()donationData.queries=donationData.queries+1 end}
        ''')

    def test_donation_dispatch_does_not_depend_on_a_native_ui_timer_and_off_keeps_cleanup(self):
        self.alliance_donation_fixture()
        self.check('''
          local presenter=_HeadquartersAlliancePresenterLogic
          local ran=pcall(function()presenter:DonateAlliance(donationView)end)
          assert(ran and #donationData.sent==1,'UI timer reservation must not cancel owned donation dispatch')
          assert(donationData.timerCreates==0)
          local pending=donationData.donation
          assert(pending.amount==17 and donationData.sent[1].amount==17 and pending.requestId==donationData.sent[1].request)
          assert(pending.busy and not donationData.button.Enable)
          enabled=false;waiters:Advance(2)
          assert(not pending.busy and donationData.button.Enable and donationData.state=='CONTENT')
          presenter:DonateAlliance(donationView);assert(#donationData.sent==1)
          waiters:Advance(8);waiters:Advance(30)
          assert(donationData.donation==pending and donationData.requests.DonateAlliance.unresolved)
          assert(donationData.queries==0)
          presenter:DonateAlliance(donationView);assert(#donationData.sent==1)
          presenter:ObserveAllianceBusinessConfirmation(donationView,pending.requestId,'RequestDonateAlliance','ALLIANCE_FINANCIAL')
          assert(donationData.donation==nil and #donationData.sent==1 and donationData.queries==0)
        ''')

    def alliance_response_fixture(self):
        self.alliance_donation_fixture()
        self.h.load_class('HeadquartersUILogic', {'HandleHeadquartersAllianceResult'})
        load_authored_handler(self.h, 'HeadquartersUILogic', 'OnHeadquartersRequestResult')
        self.check('''
          allianceResponseView=_HeadquartersUILogic
          allianceResponseView.ScreenRoot=donationView.ScreenRoot
          allianceResponseView.CurrentScreen='ALLIANCE'
          allianceResponseView._T={hqReadIds=donationData.reads,hqMutationIds=donationData.mutations}
          allianceResponseView.GetPresenterContext=function()return donationView end
          allianceResponseView.SetState=function(_,state,message)donationView.SetState(state,message)end
          allianceResponseView.FormatErrorMessage=function(_,code)return code end
          allianceResponseView.ShowChampionsRequestFailure=function()end
          allianceResponseView.RenderAllianceDto=function()donationData.renders=(donationData.renders or 0)+1 end
          allianceResponseView.RenderAllianceSocial=function()end
          _UIPresentationEventBusLogic={DecodePresentationEnvelope=function()return allianceEnvelope end,
            DecodeObject=function()return alliancePayload end}
          function allianceReply(operation,id,ok,payload)
            alliancePayload=payload
            allianceEnvelope={clientActionId=id,ok=ok,code=ok and 'OK' or 'DONATION_COMMIT_SAVE_FAILED',payloadJson='dto'}
            return pcall(function()allianceResponseView:OnHeadquartersRequestResult({Action=operation})end)
          end
        ''')

    def test_alliance_payload_decoder_exception_keeps_original_intent_and_bounded_read(self):
        self.alliance_response_fixture()
        self.check('''
          local presenter=_HeadquartersAlliancePresenterLogic
          presenter:DonateAlliance(donationView)
          local pending=donationData.donation
          _UIPresentationEventBusLogic.DecodeObject=function()error('ALLIANCE_PAYLOAD_DECODE')end
          assert(allianceReply('DonateAlliance',pending.requestId,true,{ok=true}),'decoder must not escape owned response')
          assert(waiters.RecoveryCounters['UI.08.DECODE']==1)
          assert(donationData.donation==pending and not pending.busy and donationData.button.Enable)
          assert(donationData.requests.DonateAlliance.unresolved and not donationData.requests.DonateAlliance.responseObserved)
          assert(donationData.state=='CONTENT' and #donationData.sent==1)
          waiters:Advance(2);assert(donationData.queries==1)
          waiters:Advance(8);waiters:Advance(2);waiters:Advance(30)
          assert(donationData.queries==1 and #donationData.sent==1)
          presenter:DonateAlliance(donationView);assert(#donationData.sent==1)
          presenter:ObserveAllianceBusinessConfirmation(donationView,pending.requestId,'RequestDonateAlliance','ALLIANCE_FINANCIAL')
          waiters:Advance(2)
          assert(donationData.donation==nil and donationData.queries==2 and #donationData.sent==1)
        ''')

    def test_alliance_confirmed_result_consumer_exception_releases_read_and_mutation_views(self):
        for operation in ('GetAlliance','AttendAlliance','DonateAlliance'):
            with self.subTest(operation=operation):
                self.setUp(); self.alliance_response_fixture()
                self.lua.globals().allianceOperation=operation
                self.check('''
                  local presenter=_HeadquartersAlliancePresenterLogic
                  local id
                  if allianceOperation=='DonateAlliance' then
                    presenter:DonateAlliance(donationView);id=donationData.donation.requestId
                  else id=presenter:BeginRequest(donationView,allianceOperation,'A','') end
                  donationData.state='LOADING'
                  -- Actual HQ consumer reaches its DTO renderer only after ownership acceptance.
                  allianceResponseView.RenderAllianceDto=function()error('ALLIANCE_RENDER')end
                  assert(allianceReply(allianceOperation,id,true,{ok=true}),'confirmed consumer must not strand the view')
                  assert(waiters.RecoveryCounters['UI.08.CONSUMER']==1)
                  assert(donationData.state=='CONTENT')
                  assert(donationData.requests[allianceOperation].responseObserved)
                  assert(not donationData.requests[allianceOperation].unresolved)
                  if allianceOperation=='DonateAlliance' then assert(donationData.donation==nil and #donationData.sent==1) end
                  waiters:Advance(2);assert(donationData.queries==1)
                  waiters:Advance(10);waiters:Advance(2);waiters:Advance(10);waiters:Advance(2)
                  assert(donationData.queries==2)
                  assert(#donationData.sent==(allianceOperation=='DonateAlliance' and 1 or 0))
                ''')

    def test_alliance_retryable_reply_does_not_swallow_later_business_confirmation(self):
        self.alliance_response_fixture()
        self.check('''
          local presenter=_HeadquartersAlliancePresenterLogic
          presenter:DonateAlliance(donationView);local pending=donationData.donation
          assert(allianceReply('DonateAlliance',pending.requestId,false,
            {ok=false,code='DONATION_COMMIT_SAVE_FAILED',retryable=true,personalSaveOk=false}))
          local meta=donationData.requests.DonateAlliance
          assert(meta.unresolved and not meta.responseObserved,'retryable reply is not completed business proof')
          assert(donationData.state=='CONTENT' and donationData.donation==pending)
          waiters:Advance(2);assert(donationData.queries==1)
          presenter:ObserveAllianceBusinessConfirmation(donationView,pending.requestId,'RequestDonateAlliance','ALLIANCE_FINANCIAL')
          waiters:Advance(2)
          assert(donationData.donation==nil and donationData.queries==2 and #donationData.sent==1)
          presenter:ObserveAllianceBusinessConfirmation(donationView,pending.requestId,'RequestDonateAlliance','ALLIANCE_FINANCIAL')
          waiters:Advance(30);assert(donationData.queries==2)
        ''')

    def test_alliance_response_keeps_off_budget_and_rejects_stale_visit_without_decoding(self):
        self.alliance_response_fixture()
        self.check('''
          local presenter=_HeadquartersAlliancePresenterLogic
          presenter:DonateAlliance(donationView);local pending=donationData.donation
          enabled=false
          assert(allianceReply('DonateAlliance',pending.requestId,false,
            {ok=false,code='DONATION_COMMIT_SAVE_FAILED',retryable=true}))
          waiters:Advance(2);waiters:Advance(8);waiters:Advance(30)
          assert(donationData.state=='CONTENT' and donationData.queries==0 and donationData.donation==pending)
          _UIPresentationEventBusLogic.DecodeObject=function()error('STALE_REPLY_MUST_NOT_DECODE')end
          donationData.mutations={};donationData.screen='HOME';donationData.state='HOME'
          assert(allianceReply('DonateAlliance',pending.requestId,true,{ok=true}))
          assert(donationData.state=='HOME' and donationData.queries==0 and donationData.donation==pending)
          assert(#donationData.sent==1)
        ''')

    def test_alliance_normal_response_adds_no_read_or_replay_and_consumes_once(self):
        for operation in ('GetAlliance','AttendAlliance','DonateAlliance'):
            with self.subTest(operation=operation):
                self.setUp(); self.alliance_response_fixture()
                self.lua.globals().allianceOperation=operation
                self.check('''
                  local presenter=_HeadquartersAlliancePresenterLogic
                  local id
                  if allianceOperation=='DonateAlliance' then
                    presenter:DonateAlliance(donationView);id=donationData.donation.requestId
                  else id=presenter:BeginRequest(donationView,allianceOperation,'A','') end
                  assert(allianceReply(allianceOperation,id,true,{ok=true}))
                  assert(donationData.state=='CONTENT' and donationData.renders==1)
                  assert(allianceReply(allianceOperation,id,true,{ok=true}))
                  waiters:Advance(2);waiters:Advance(8);waiters:Advance(30)
                  assert(donationData.renders==1 and donationData.queries==0)
                  assert(#donationData.sent==(allianceOperation=='DonateAlliance' and 1 or 0))
                ''')

    def test_donation_legacy_timer_cleanup_failure_cannot_hide_definitive_completion(self):
        self.alliance_donation_fixture()
        self.check('''
          local presenter=_HeadquartersAlliancePresenterLogic
          local pending={allianceId='A',amount=17,requestId='frozen-donation',busy=true,timer=31}
          donationData.donation=pending;donationData.button.Enable=false
          local ran=pcall(function()presenter:FinishDonation(donationView,pending.requestId,{ok=false,retryable=true,code='1000001'})end)
          assert(ran,'legacy timer cleanup must not abort acknowledgement handling')
          assert(donationData.donation==pending and pending.requestId=='frozen-donation' and pending.timer==0)
          assert(not pending.busy and donationData.button.Enable and donationData.timerClears==1)
          presenter:FinishDonation(donationView,'wrong',{ok=true});assert(donationData.donation==pending)
          presenter:FinishDonation(donationView,pending.requestId,{ok=true})
          assert(donationData.donation==nil and #donationData.sent==0 and donationData.timerClears==1)
        ''')

    def test_every_alliance_request_owner_has_two_second_feedback_without_mutation_replay(self):
        operations=('CreateAlliance','GetAlliance','JoinAlliance','LeaveAlliance','TransferAllianceOwnership',
                    'AttendAlliance','AllianceMission','AllianceShop','AllianceWarDispatch','AllianceWarClaim',
                    'DonateAlliance','GetAllianceSocial','AllianceChatSend','AllianceNoticeSet','AllianceIdentity')
        for operation in operations:
            with self.subTest(operation=operation):
                self.alliance_donation_fixture()
                self.lua.globals().allianceOperation=operation
                self.check('''
                  waiters:OnEndPlay();_UIScreenCoordinatorLogic:InstallResilienceWaitPorts()
                  local presenter=_HeadquartersAlliancePresenterLogic
                  donationData.state='SUBMITTING'
                  local requestId=presenter:BeginRequest(donationView,allianceOperation,'A','')
                  assert(requestId~='' and presenter:IsAllianceOperation(allianceOperation))
                  waiters:Advance(2);assert(donationData.state=='CONTENT')
                  donationData.screen='HOME';waiters:Advance(30)
                  assert(donationData.queries==0 and #donationData.sent==0 and donationData.screen=='HOME')
                  assert(not presenter:OwnsResponse(donationView,allianceOperation,requestId))
                ''')

    def test_level_ack_silence_uses_bounded_reads_and_never_repeats_ack(self):
        self.check('''
          local queue=_PostSettlementGrowthQueueLogic;queue._T={};queue.PendingAckRequest='';queue.PendingAckLevel=4
          local serial=0;local writes=0;local reads=0
          _UtilLogic={NewGuid=function()serial=serial+1 return tostring(serial)end}
          _UserService={LocalPlayer={GetComponent=function()return {}end}}
          _GameRequestBridgeProfileLogic={RequestAcknowledgeExpeditionLevel=function()writes=writes+1 end}
          _GameRequestBridgeSessionLogic={RequestScreenData=function(_,bridge,scope,id)assert(scope=='RESOURCE_HUD') reads=reads+1 end}
          queue:SendAcknowledgement();local requestId=queue.PendingAckRequest
          waiters:Advance(10);waiters:Advance(2);waiters:Advance(10);waiters:Advance(2);waiters:Advance(10)
          assert(writes==1 and reads==2 and queue.PendingAckRequest==requestId)
          queue:ConfirmAcknowledgement(3);assert(queue.PendingAckRequest==requestId)
          queue:ConfirmAcknowledgement(4);assert(queue.PendingAckRequest=='' and queue.PendingAckLevel==0)
          assert(writes==1)
        ''')

    def test_level_ack_confirmation_only_advances_newer_explicit_notice(self):
        self.check('''
          local queue=_PostSettlementGrowthQueueLogic;queue._T={};queue.PendingAckRequest='';queue.PendingAckLevel=4
          local writes={};local serial=0
          _UtilLogic={NewGuid=function()serial=serial+1 return tostring(serial)end}
          _UserService={LocalPlayer={GetComponent=function()return {}end}}
          _GameRequestBridgeProfileLogic={RequestAcknowledgeExpeditionLevel=function(_,bridge,level,id)table.insert(writes,{level=level,id=id})end}
          queue:SendAcknowledgement();queue.PendingAckLevel=5;queue:ConfirmAcknowledgement(4)
          assert(#writes==2 and writes[1].level==4 and writes[2].level==5 and writes[1].id~=writes[2].id)
        ''')

    def test_bootstrap_lost_reply_has_two_same_id_reads_and_absolute_deadline(self):
        self.bootstrap_fixture()
        self.check('''
          enabled=false;client:RequestLoadThroughPort('boot')
          client:AdvanceLoadRecovery(11.99);assert(#reads==1)
          client:AdvanceLoadRecovery(.01);assert(#reads==2)
          client:AdvanceLoadRecovery(12);assert(#reads==3)
          assert(reads[1]=='boot' and reads[2]=='boot' and reads[3]=='boot')
          client:AdvanceLoadRecovery(1);assert(next(client._T.loadRetries)==nil)
          -- A readiness push after the bounded retries still owes the client its first snapshot: one fresh read.
          assert(client:ResumeBootstrapRead() and #reads==4 and reads[4]~='boot')
          client._T.bootstrapSnapshotAccepted=true;client:CancelLoadRetry(reads[4])
          assert(not client:ResumeBootstrapRead());client:AdvanceLoadRecovery(100);assert(#reads==4)
        ''')

    def test_bootstrap_ready_push_completes_promptly_and_success_removes_fallback(self):
        self.bootstrap_fixture()
        self.check('''
          client:RequestLoadThroughPort('boot');assert(client:ScheduleLoadRetry('boot',policy))
          client:AdvanceLoadRecovery(.5);assert(client:ResumeBootstrapRead())
          assert(#reads==2 and reads[2]=='boot')
          client:ResumeBootstrapRead();assert(#reads==2)
          client._T.bootstrapSnapshotAccepted=true;client:CancelLoadRetry('boot');client:AdvanceLoadRecovery(30)
          assert(not client:ResumeBootstrapRead() and #reads==2)
        ''')

    def test_bootstrap_push_before_not_ready_and_overlapping_read_keep_identity(self):
        self.bootstrap_fixture()
        self.check('''
          client:RequestLoadThroughPort('boot');client:RequestLoadThroughPort('screen')
          client:ResumeBootstrapRead();assert(#reads==2)
          client:ScheduleLoadRetry('boot',policy);assert(#reads==3 and reads[3]=='boot')
          client:CancelLoadRetry('screen');client:CancelLoadRetry('boot')
          client:AdvanceLoadRecovery(25);assert(#reads==3)
        ''')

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

    def test_completed_then_closed_request_remains_in_denominator_but_censored_wait_does_not(self):
        self.check('''
          local done={active=true};waiters:Track(done,'GetShop','done',{})
          waiters:Resolve(done,'done');waiters:Close(done)
          local censored={active=true};waiters:Track(censored,'GetShop','censored',{})
          waiters:Close(censored);waiters:Resolve(censored,'censored');waiters:Advance(10)
          assert(waiters.Counters['GetShop:HARD'].eligible==1 and waiters.Counters['GetShop:HARD'].timedOut==0)
          assert(waiters.Counters['GetShop:VISUAL'].eligible==1)
          assert(not done.active and not censored.active)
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

    def test_recovery_pairs_preserve_all_64_timing_rows_and_one_packet(self):
        self.lua.globals()._HttpService.JSONEncode = type(self).native_json_encode
        self.check('''
          senderUserId='u';local bridge={_T={}};local totals,events={},{};local packets=0;local packetRows
          _UtilLogic.ElapsedSeconds=100
          _DataStorageService=setmetatable({},{__index=function()error('NO_STORAGE')end})
          _UserService={GetUserEntityByUserId=function()return {PlayerComponent={UserId='u'},GetComponent=function()return bridge end}end}
          _ResilienceReportLogic={RecordCounter=function(_,metric,operation,n)totals[metric..':'..operation]=(totals[metric..':'..operation] or 0)+n end,
            Record=function(_,owner,event)assert(owner==nil);table.insert(events,event)end}
          _ServerApplicationCompositionLogic:InstallResilienceClientMetricPorts()
          local port=waiters.ReportPort;local send=port.send
          port.send=function(seq,rows)packets=packets+1;packetRows=rows;send(seq,rows)end
          for i=1,64 do waiters:Count('Operation'..i,'VISUAL',i%2==0)end
          local keys={}
          for id in pairs(_ResilienceClientMetricBridgeLogic.RecoveryRules)do if id~='UI.REPORT.OVERFLOW' then table.insert(keys,id)end end
          table.sort(keys);assert(#keys>=16)
          for i=1,16 do waiters:RecordRecovery(keys[i]);waiters:RecordRecovery(keys[i])end
          waiters:OnUpdate(60)
          assert(packets==1 and #packetRows==64 and #events==16)
          for i=1,64 do
            assert(totals['client_wait_eligible:CLIENT:Operation'..i..':VISUAL']==1)
            assert(totals['client_wait_timeout:CLIENT:Operation'..i..':VISUAL']==(i%2==0 and 1 or 0))
          end
          for _,event in ipairs(events)do
            assert(event.requestKind=='CLIENT_REPORTED' and event.occurrenceCount==2)
            assert(event.eventType=='REQUEST_EXCEPTION' and event.severity=='SEV2' and event.profileCode==nil)
          end
          assert(totals['client_recovery_occurrences:UI.REPORT.OVERFLOW']==2)
          assert(next(waiters.RecoveryCounters)==nil)
          encodedRecoveryPacketBytes=#_HttpService:JSONEncode(packetRows)
          assert(encodedRecoveryPacketBytes<16384)
        ''')

    def test_recovery_packet_validation_precedes_every_sink_and_rejects_private_fields(self):
        self.check('''
          senderUserId='u';local bridge={_T={}};local calls=0
          _UtilLogic.ElapsedSeconds=100
          _UserService={GetUserEntityByUserId=function()return {PlayerComponent={UserId='u'},GetComponent=function()return bridge end}end}
          _ResilienceReportLogic={RecordCounter=function()calls=calls+1 end,Record=function()calls=calls+1 end}
          _ServerApplicationCompositionLogic:InstallResilienceClientMetricPorts()
          local rpc=_ResilienceClientMetricBridgeLogic
          local timing={operation='GetShop',deadline='HARD',eligible=1,timedOut=0}
          local good={recoveryRuleId='UI.WAIT.EXPIRED',recoveryCount=2}
          for _,bad in ipairs({
            {recoveryRuleId='UI.PRIVATE',recoveryCount=1},
            {recoveryRuleId='UI.WAIT.EXPIRED',recoveryCount=0},
            {recoveryRuleId='UI.WAIT.EXPIRED',recoveryCount=10001},
            {recoveryRuleId='UI.WAIT.EXPIRED',recoveryCount=0/0},
            {recoveryRuleId='UI.WAIT.EXPIRED',recoveryCount=1,payload='PRIVATE'},
            {recoveryRuleId='UI.WAIT.EXPIRED'},
            {recoveryRuleId='UI.WAIT.EXPIRED',recoveryCount=1,eligible=1}})do
            rpc:ReportWindow(1,{timing,bad});assert(calls==0 and bridge._T.clientWaitSequence==nil)
          end
          rpc:ReportWindow(1,{timing,good,good});assert(calls==0)
          rpc:ReportWindow(1,{timing,good});assert(calls==4 and bridge._T.clientWaitSequence==1)
          rpc:ReportWindow(1,{good});rpc:ReportWindow(2,{good});assert(calls==4)
        ''')

    def test_actual_callback_recovery_is_counted_while_recovery_off_and_teardown_discards_it(self):
        self.check('''
          enabled=false;local expired=0;local packets={}
          local allow=waiters.ReportPort.allowRecovery
          waiters:RegisterReportPort({allowRecovery=allow,send=function(seq,rows)table.insert(packets,rows)end})
          waiters:Track({active=true},'GetShop','first',{visual=function()error('PRIVATE')end,expired=function()expired=expired+1 end})
          waiters:OnUpdate(60)
          assert(expired==1 and #packets==1 and #packets[1]==2 and next(waiters.Entries)==nil)
          local observed=0
          for _,row in ipairs(packets[1])do
            assert(row.payload==nil and row.message==nil)
            if row.recoveryRuleId then assert(row.recoveryRuleId=='UI.WAIT.VISUAL' and row.recoveryCount==1);observed=observed+1 end
          end
          assert(observed==1)
          waiters:RecordRecovery('UI.WAIT.EXPIRED');assert(next(waiters.RecoveryCounters)~=nil)
          waiters:OnEndPlay();assert(next(waiters.RecoveryCounters)==nil)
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
          _ServerApplicationCompositionLogic:InstallResilienceClientMetricPorts()
          _ResilienceClientMetricBridgeLogic:ReportWindow(1,{{operation='GetShop',deadline='HARD',eligible=4,timedOut=2}})
          assert(#recorded==2 and recorded[1][2]=='CLIENT:GetShop:HARD')
          _ResilienceClientMetricBridgeLogic:ReportWindow(1,{{operation='GetShop',deadline='HARD',eligible=4,timedOut=2}})
          assert(#recorded==2)
          _UtilLogic.ElapsedSeconds=200
          _ResilienceClientMetricBridgeLogic:ReportWindow(2,{{operation='GetShop',deadline='HARD',eligible=4,timedOut=5}})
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

    def test_composed_window_preserves_denominators_and_has_no_storage_capability(self):
        self.check('''
          senderUserId='u';local bridge={_T={}};local totals={}
          _UtilLogic={ElapsedSeconds=100}
          _DataStorageService=setmetatable({},{__index=function()error('NO_STORAGE')end})
          _UserService={GetUserEntityByUserId=function()return {PlayerComponent={UserId='u'},GetComponent=function()return bridge end}end}
          _ResilienceReportLogic={RecordCounter=function(_,metric,operation,n)totals[metric..operation]=n end}
          _ServerApplicationCompositionLogic:InstallResilienceClientMetricPorts()
          local fast={active=true};local slow={active=true};local censored={active=true}
          waiters:Track(fast,'GetShop','fast',{});waiters:Resolve(fast,'fast');waiters:Close(fast)
          waiters:Track(slow,'GetShop','slow',{});waiters:Track(censored,'GetShop','closed',{});waiters:Close(censored)
          waiters:OnUpdate(60)
          assert(totals['client_wait_eligibleCLIENT:GetShop:VISUAL']==2)
          assert(totals['client_wait_timeoutCLIENT:GetShop:VISUAL']==1)
          assert(totals['client_wait_eligibleCLIENT:GetShop:HARD']==2)
          assert(totals['client_wait_timeoutCLIENT:GetShop:HARD']==1)
          assert(next(waiters.Counters)==nil and bridge._T.clientWaitSequence==1)
        ''')

    def test_metric_bridge_rejects_spoofed_nonarray_private_and_duplicate_rows(self):
        self.check('''
          senderUserId='u';local bridge={_T={}};local identity='other';local calls=0
          _UtilLogic={ElapsedSeconds=100}
          _UserService={GetUserEntityByUserId=function()return {PlayerComponent={UserId=identity},GetComponent=function()return bridge end}end}
          _ResilienceReportLogic={RecordCounter=function()calls=calls+1 end}
          _ServerApplicationCompositionLogic:InstallResilienceClientMetricPorts()
          local rpc=_ResilienceClientMetricBridgeLogic
          local row={operation='GetShop',deadline='HARD',eligible=1,timedOut=0}
          rpc:ReportWindow(1,{row});assert(calls==0)
          identity='u';rpc:ReportWindow(1,{secret=row});assert(calls==0)
          row.rawAccount='private';rpc:ReportWindow(1,{row});assert(calls==0)
          row.rawAccount=nil;rpc:ReportWindow(1,{row,row});assert(calls==0)
          rpc:ReportWindow(1,{row});assert(calls==2)
        ''')

    def test_missing_or_broken_ports_keep_mandatory_ui_expiry(self):
        self.check('''
          waiters:RegisterPolicyPort(nil);waiters:RegisterReportPort(nil)
          assert(not waiters:Enabled());local expired=0;local owner={active=true}
          waiters:Track(owner,'GetShop','unwired',{expired=function()expired=expired+1 end})
          waiters:OnUpdate(60);assert(expired==1 and owner.nonblocking)
          waiters:RegisterPolicyPort({enabled=function()error('POLICY_FAULT')end})
          waiters:RegisterReportPort({send=function()error('TRANSPORT_FAULT')end})
          assert(not waiters:Enabled());owner={active=true}
          waiters:Track(owner,'GetShop','broken',{expired=function()expired=expired+1 end})
          waiters:OnUpdate(60);assert(expired==2 and owner.nonblocking)
          waiters:OnEndPlay();assert(waiters.PolicyPort==nil and waiters.ReportPort==nil)
        ''')

    def test_actual_result_transport_uses_composed_availability_and_notice_capabilities(self):
        self.check('''
          local bridge={_T={},ResultSequence=0,CachedDomainStamp='',InvalidateLoadSnapshot=function()end}
          local events=0;_UIPresentationBridgeSupportLogic={Publish=function()events=events+1 end}
          _AccountAvailabilityPresentationLogic:OnEndPlay()
          _UIScreenCoordinatorLogic:InstallClientAvailabilityPorts()
          local raw='{"availability":{"domains":{"Resources":{"readable":false,"writable":false}}}}'
          _GameRequestBridgeSupportLogic:ApplyResult(bridge,'GetDispatchData',true,'OK','',raw,3,'read')
          assert(not _AccountAvailabilityPresentationLogic:IsReadable('Resources') and events==1)
          _GameRequestBridgeSupportLogic:ApplyResult(bridge,'ManualCommand',false,'PERSISTENCE_DOMAIN_UNAVAILABLE','','',0,'command')
          assert(toasts==1 and events==2 and not _AccountAvailabilityPresentationLogic:IsReadable('Resources'))
        ''')

    def test_legacy_overlay_retry_callback_cannot_restart_server_recovery(self):
        self.check('''
          _UserService=setmetatable({},{__index=function()error('NO_MANUAL_RECOVERY_RPC')end})
          overlay.PendingRecoveryId='incident';overlay.RetryChecking=false
          overlay:RetryPersistence()
          assert(not overlay.RetryChecking and next(overlay.Claims)==nil and not overlay.Blocker.Enable)
        ''')

    def test_protected_profile_never_blocks_or_offers_retry_and_keeps_other_owner(self):
        self.check('''
          overlay.PendingRecoveryId='case';overlay.RetryChecking=true
          overlay:ReceivePersistence('case','PROTECTED')
          assert(not overlay.Blocker.Enable and not overlay.RetryButton.Enable)
          assert(overlay.Claims.PERSISTENCE.nonblocking and overlay.PendingRecoveryId=='')
          assert(overlay.Claims.PERSISTENCE.message:find('ui.support.domain_unavailable',1,true))
          overlay:ReceivePersistence('case','TERMINAL');assert(not overlay.Blocker.Enable)
          overlay:SetClaim('RESET','reset','reset',150);assert(overlay.Blocker.Enable)
          overlay:ReceivePersistence('case','DONE');assert(overlay.Claims.RESET~=nil and overlay.Blocker.Enable)
          overlay:ReceivePersistence('case','PROTECTED');assert(overlay.Claims.PERSISTENCE==nil)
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

    def test_queued_read_pauses_off_and_resumes_once_without_extending_display_wait(self):
        self.check('''
          local owner={active=true};local reads=0;local expired=0
          waiters:Track(owner,'GetShop','off-mid-flight',{expired=function()expired=expired+1 end})
          assert(waiters:DeferRead(owner,{read=function()reads=reads+1 end}))
          enabled=false;waiters:Advance(100)
          assert(expired==1 and reads==0 and owner.nonblocking and waiters.PendingReads[owner]~=nil)
          enabled=true;waiters:Advance(.1);waiters:Advance(100)
          assert(reads==1 and owner.waitReads==1 and waiters.PendingReads[owner]==nil)
          assert(waiters:DeferRead(owner,{read=function()reads=reads+1 end}))
          enabled=false;waiters:Close(owner);enabled=true;waiters:Advance(100);assert(reads==1)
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

    def test_shop_dropped_order_asks_final_result_and_known_answer_releases_it(self):
        # A purchase dropped before admission gets no reply; the shop must not stay locked for the session.
        self.h.load_class('ShopUILogic', {'QueryShopOrder'})
        load_authored_handler(self.h, 'ShopUILogic', 'OnShopObserved')
        self.check('''
          local shop=_ShopUILogic;local serial=0;local proofs={}
          shop._T={waitOwner={active=true},shopOrder={requestId='order',productId='item',quantity=1}}
          shop.ScreenRoot={Enable=true};shop.StatusText={Text=''};shop.ConfirmPopup={Enable=true}
          shop.PurchaseInFlight=true;shop.PendingGetShopId='';shop.PendingPurchaseId='order'
          shop.Render=function()end;shop.CloseConfirmPopup=function()shop.ConfirmPopup.Enable=false end
          shop.ErrorMessage=function(_,code)return 'error:'..code end
          _UtilLogic={ElapsedSeconds=100,NewGuid=function()serial=serial+1 return tostring(serial)end}
          _UserService={LocalPlayer={GetComponent=function()return {}end}}
          _GameRequestBridgeSeasonLogic={RequestGetShop=function()end,
            RequestPurchaseShopProduct=function()error('MUTATION_REPLAY')end}
          _GameRequestBridgeObservedResultLogic={RequestObservedResult=function(_,b,op,id,q)
            table.insert(proofs,{operation=op,id=id,query=q})end}
          shop:TrackShopOrder();waiters:Advance(2);waiters:Advance(8)
          assert(#proofs==1 and proofs[1].operation=='PurchaseShop' and proofs[1].id=='order')
          shop:OnShopObserved({RequestId='order',QueryId='other',Known=true,Ok=false,Code='REQUEST_NOT_STARTED'})
          assert(shop._T.shopOrder~=nil)
          shop:OnShopObserved({RequestId='order',QueryId=proofs[1].query,Known=true,Ok=false,Code='REQUEST_NOT_STARTED'})
          assert(shop._T.shopOrder==nil and shop.PendingPurchaseId=='' and shop.StatusText.Text=='error:REQUEST_NOT_STARTED')
        ''')

    def test_shop_unknown_proof_is_requeried_and_uncertain_replies_keep_the_order(self):
        # A post-commit exception reply used to drop the order, inviting a second purchase.
        self.h.load_class('ShopUILogic', {'QueryShopOrder', 'OnUpdate', 'IsUncertainPurchaseCode'})
        load_authored_handler(self.h, 'ShopUILogic', 'OnShopObserved')
        self.check('''
          local shop=_ShopUILogic;local serial=0;local proofs={}
          for _,code in ipairs({'REQUEST_EXCEPTION','ATOMIC_COMMIT_UNCERTAIN','SHOP_SAVE_FAILED','SAVE_FAILED','PERSISTENCE_RECOVERING'})do
            assert(shop:IsUncertainPurchaseCode(code),code)end
          for _,code in ipairs({'REQUEST_FENCED','REQUEST_NOT_STARTED','INSUFFICIENT_GOLD','SOLD_OUT'})do
            assert(not shop:IsUncertainPurchaseCode(code),code)end
          shop._T={waitOwner={active=true},shopOrder={requestId='order',productId='item',quantity=1}}
          shop.ScreenRoot={Enable=true};shop.StatusText={Text=''};shop.ConfirmPopup={Enable=true}
          shop.PurchaseInFlight=true;shop.PendingGetShopId='';shop.PendingPurchaseId='order'
          shop.Render=function()end;shop.CloseConfirmPopup=function()shop.ConfirmPopup.Enable=false end
          shop.ErrorMessage=function(_,code)return 'error:'..code end
          _UtilLogic={ElapsedSeconds=100,NewGuid=function()serial=serial+1 return tostring(serial)end}
          _UserService={LocalPlayer={GetComponent=function()return {}end}}
          _GameRequestBridgeSeasonLogic={RequestGetShop=function()end,
            RequestPurchaseShopProduct=function()error('MUTATION_REPLAY')end}
          _GameRequestBridgeObservedResultLogic={RequestObservedResult=function(_,b,op,id,q)
            table.insert(proofs,{operation=op,id=id,query=q})end}
          shop:TrackShopOrder();waiters:Advance(2);waiters:Advance(8);assert(#proofs==1)
          shop:OnShopObserved({RequestId='order',QueryId=proofs[1].query,Known=false,Ok=false})
          shop:OnUpdate(.1);assert(#proofs==1 and shop._T.shopOrder~=nil)
          _UtilLogic.ElapsedSeconds=130;shop:OnUpdate(.1);assert(#proofs==2 and proofs[2].id=='order')
          shop:OnUpdate(.1);assert(#proofs==2)
          shop:OnShopObserved({RequestId='order',QueryId=proofs[2].query,Known=true,Ok=false,Code='REQUEST_NOT_STARTED'})
          assert(shop._T.shopOrder==nil and shop.PendingPurchaseId=='')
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

    def test_slow_loading_keeps_cover_through_request_wait_deadlines(self):
        # A slow device load is not a stalled request: the 2 s/10 s wait deadlines must not lift or cancel it.
        self.loading_fixture()
        self.check('''
          for i=1,120 do loading:OnUpdate(.1);waiters:Advance(.1) end
          assert(loading.Mode=='STARTUP' and loading.Root.Enable and loading.StartupBlackout.Enable and busy)
          assert(loading.Canvas.BlocksRaycasts and toasts==0)
          assert(waiters.Counters['IllustratedLoading:VISUAL']==nil)
        ''')

    def test_loading_exception_routes_to_queued_destination(self):
        self.loading_fixture()
        self.check('''
          routes={};_UIScreenStateLogic={Navigate=function(_,action,payload)table.insert(routes,action)end}
          loading.QueuedAction='OPEN_PRODUCT_HOME';loading.QueuedPayload=''
          loading.TickStartupWarmup=function()error('synthetic-warmup')end
          loading:OnUpdate(.1)
          assert(loading.Mode=='' and not loading.Root.Enable and not busy)
          assert(#routes==1 and routes[1]=='OPEN_PRODUCT_HOME')
        ''')

    def test_ready_loading_animation_is_not_counted_as_server_wait(self):
        self.loading_fixture()
        self.check('''
          loading.AssetsReady=true;loading.ContentReady=true;loading.UIWarmReady=true
          loading:OnUpdate(.1);waiters:Advance(2)
          assert(loading.Root.Enable and toasts==0)
          assert(waiters.Counters['IllustratedLoading:VISUAL']==nil)
        ''')


    def test_entry_consumed_read_decode_error_cannot_leave_home_button_or_phase_locked(self):
        self.entry_fixture()
        self.check('''
          entry.RegisteredContexts.default.GetTemp=function()return {}end
          entry:BeginEntry();local original=entry.RequestId
          _UIPresentationEventBusLogic.DecodeObject=function()error('ENTRY_PAYLOAD_DECODE')end
          pcall(function()entry:OnRequestResult({Topic='REQUEST_RESULT',Action='GetDispatchData',
            PayloadJson={clientActionId=original,ok=true,payloadJson='broken-wire'}})end)
          waiters:Advance(2);waiters:Advance(8)
          assert(entryButton.Enable and entry.Phase=='IDLE' and entry.RequestId=='','read exception must release home entry')
          assert(#entryRoutes==0 and #entryProofReads==0)
          entry:BeginEntry();assert(entry.RequestId~='' and entry.RequestId~=original and #entryReads==2)
        ''')

    def test_entry_actual_cleanup_dispatch_off_transport_failure_and_endplay_never_replays(self):
        variants=('ABANDON','ACK_REPLAY','CLAIM','ACK_AUTO','CLAIM_AUTO','CANCEL_AUTO','ACK_CLOSURE')
        for variant in variants:
            with self.subTest(variant=variant):
                self.entry_fixture()
                self.lua.globals().variant=variant
                self.check('''
                  waiters:OnEndPlay();_UIScreenCoordinatorLogic:InstallResilienceWaitPorts()
                  enabled=false;nativeAttempts=0;sent={};entry.CleanupSteps=0
                  _DataStorageService=setmetatable({},{__index=function()nativeAttempts=nativeAttempts+1;error('NO_CLIENT_DB')end})
                  _SupportDiagnosticLogic={BeginRequest=function(_,operation,id)return id end}
                  local send=function(_,...)table.insert(sent,{...});error('ENTRY_TRANSPORT')end
                  _GameRequestBridgeExplorationLogic={RequestManualCommand=send,RequestClaimResult=send,
                    RequestAcknowledgeAutoExploration=send,RequestClaimAutoExploration=send,
                    RequestCancelAutoExploration=send,RequestAcknowledgeExplorationClosure=send}
                  entry.Run=nil;entry.Job=nil;entry.Overview={}
                  if variant=='ABANDON' or variant=='ACK_REPLAY' or variant=='CLAIM' then
                    entry.Run={runId='old-run',version=4,pendingBattleId=variant=='ACK_REPLAY' and 'battle-original' or ''}
                    entry.Overview.activeRun={version=4,state=variant=='CLAIM' and 'FINISHED_UNCLAIMED' or 'ACTIVE_WAITING_INPUT'}
                  elseif variant~='ACK_CLOSURE' then
                    entry.Job={jobId='old-job',snapshot={squadId='original-squad'},state=variant=='ACK_AUTO' and 'SETTLEMENT' or 'RUNNING'}
                    if variant=='CLAIM_AUTO'then entry.Job.settlementRecoveryState={}end
                  end
                  assert(not pcall(function()
                    if variant=='ACK_CLOSURE'then entry:AcknowledgeDisconnectNotice({manualToken='original-manual',autoToken='original-auto'})
                    else entry:EndExploration()end
                  end))
                  local original=entry.RequestId
                  assert(original~='' and #sent==1)
                  waiters:Advance(1.99);assert(not entryButton.Enable)
                  waiters:Advance(.01);assert(entryButton.Enable)
                  waiters:Advance(8);assert(entry.RequestId=='' and entry._T.entryPending.id==original)
                  assert(entry._T.entryPending.phase==variant and #entryProofReads==0 and #entryReads==0)
                  entry:OnEndPlay();waiters:Advance(100)
                  assert(entry.Phase=='IDLE' and entry._T.entryPending==nil and #sent==1 and nativeAttempts==0)
                ''')

    def test_entry_envelope_and_navigation_failures_do_not_retain_home_display_owner(self):
        self.entry_fixture()
        self.check('''
          entry.RegisteredContexts.default.GetTemp=function()return {}end
          entry:BeginEntry();local original=entry.RequestId
          _UIPresentationEventBusLogic.DecodePresentationEnvelope=function()error('ENTRY_ENVELOPE')end
          assert(not pcall(function()entry:OnRequestResult({})end))
          enabled=false;waiters:Advance(2);waiters:Advance(8)
          -- A read-only intent with automatic reads OFF is released instead of locking HOME for the session.
          assert(entryButton.Enable and entry._T.entryPending==nil and entry.Phase=='IDLE' and #entryReads==1)
          entry:OnEndPlay();waiters:Advance(100);assert(next(waiters.PendingReads)==nil)
          _UIPresentationEventBusLogic.DecodePresentationEnvelope=function(_,topic,action,value)return value end
          _UIPresentationEventBusLogic.DecodeObject=function(_,value)return value end
          _UIScreenStateLogic.Navigate=function()error('ENTRY_NAVIGATION_CONSUMER')end
          entry:BeginEntry();local nextId=entry.RequestId
          assert(not pcall(function()entry:OnRequestResult({Topic='REQUEST_RESULT',Action='GetDispatchData',
            PayloadJson={clientActionId=nextId,ok=true,payloadJson={}}})end))
          assert(entryButton.Enable and entry.Phase=='IDLE' and entry.RequestId=='')
          waiters:Advance(10);assert(#entryProofReads==0 and #entryReads==2)
        ''')

    def test_donation_display_consumer_error_cannot_retain_busy_button_after_deadline(self):
        self.alliance_donation_fixture()
        self.check('''
          local presenter=_HeadquartersAlliancePresenterLogic
          presenter:DonateAlliance(donationView);local pending=donationData.donation
          donationView.SetState=function()error('ALLIANCE_DISPLAY_CONSUMER')end
          enabled=false;waiters:Advance(2)
          assert(not pending.busy and donationData.button.Enable,'display error must not retain donation input lock')
          waiters:Advance(8)
          assert(donationData.requests.DonateAlliance.unresolved and donationData.mutations.DonateAlliance==nil)
          assert(donationData.donation==pending and #donationData.sent==1 and donationData.queries==0)
        ''')

    def test_maintenance_copy_exception_cannot_retain_confirmation_or_pending_display_slot(self):
        self.check('''
          local view=_ExpeditionMaintenanceUILogic
          view._T={waitOwner={active=true}};view.ScreenRoot={Enable=true};view.StatusText={Text=''}
          view.ReleaseConfirm={Enable=true};view.PromotionConfirmPopup={Enable=true}
          view.Bridge={RequestLoadCached=function()error('OFF_MUST_NOT_QUERY')end}
          view.MaintenanceMutationContextStamp=function()return 'member-a'end
          view:TrackMaintenanceMutation('EquipItem','frozen-equip')
          _PresentationCopyCatalogLogic.Text=function()error('MAINTENANCE_COPY_CONSUMER')end
          enabled=false;waiters:Advance(2)
          assert(not view.ReleaseConfirm.Enable and not view.PromotionConfirmPopup.Enable,
            'copy failure must not preserve the confirmation blocker')
          waiters:Advance(8)
          assert(view._T.maintenanceRequestIds.EquipItem==nil and view._T.maintenanceOutstanding.EquipItem=='frozen-equip')
          assert(next(waiters.PendingReads)==nil)
        ''')

    def test_all_alliance_wait_owners_expire_off_and_actual_facade_endplay_cancels_queued_reads(self):
        self.h.load_class('HeadquartersUILogic', {'OnEndPlay'})
        operations=('CreateAlliance','GetAlliance','JoinAlliance','LeaveAlliance','TransferAllianceOwnership',
                    'AttendAlliance','AllianceMission','AllianceShop','AllianceWarDispatch','AllianceWarClaim',
                    'DonateAlliance','GetAllianceSocial','AllianceChatSend','AllianceNoticeSet','AllianceIdentity')
        for operation in operations:
            with self.subTest(operation=operation):
                self.alliance_donation_fixture()
                self.lua.globals().allianceOperation=operation
                self.check('''
                  waiters:OnEndPlay();_UIScreenCoordinatorLogic:InstallResilienceWaitPorts()
                  enabled=false;nativeAttempts=0
                  _DataStorageService=setmetatable({},{__index=function()nativeAttempts=nativeAttempts+1;error('NO_CLIENT_DB')end})
                  local presenter=_HeadquartersAlliancePresenterLogic
                  local id=presenter:BeginRequest(donationView,allianceOperation,'A','')
                  donationData.state='SUBMITTING'
                  waiters:Advance(1.99);assert(donationData.state=='SUBMITTING')
                  waiters:Advance(.01);assert(donationData.state=='CONTENT')
                  waiters:Advance(8);assert(waiters.Entries[id]==nil)
                  assert(donationData.reads[allianceOperation]==nil and donationData.mutations[allianceOperation]==nil)
                  assert(donationData.requests[allianceOperation].requestId==id and donationData.queries==0)
                  enabled=true;donationData.requests[allianceOperation].recover()
                  assert(next(waiters.PendingReads)~=nil)
                  _HeadquartersLifecycleSupportLogic={SupportOnEndPlay=function()end}
                  local facade=setmetatable({_T={allianceRequests=donationData.requests}}, {__index=_HeadquartersUILogic})
                  facade:OnEndPlay();waiters:Advance(100)
                  assert(not donationData.requests.waitOwner.active and next(waiters.PendingReads)==nil)
                  assert(donationData.queries==0 and #donationData.sent==0 and nativeAttempts==0)
                ''')

    def test_donation_actual_transport_failure_preserves_amount_and_deadline_without_native_retry(self):
        self.alliance_donation_fixture()
        self.check('''
          local presenter=_HeadquartersAlliancePresenterLogic;local originalSend=_GameRequestBridgeAllianceLogic.RequestDonateAlliance
          _GameRequestBridgeAllianceLogic.RequestDonateAlliance=function(...)originalSend(...);error('DONATION_TRANSPORT')end
          assert(not pcall(function()presenter:DonateAlliance(donationView)end))
          local pending=donationData.donation
          assert(#donationData.sent==1 and pending.amount==17 and pending.busy)
          enabled=false;waiters:Advance(2);waiters:Advance(8)
          assert(not pending.busy and donationData.button.Enable and donationData.donation==pending)
          presenter:DonateAlliance(donationView)
          assert(#donationData.sent==1 and donationData.queries==0 and pending.requestId==donationData.sent[1].request)
        ''')

    def test_maintenance_actual_read_and_mutation_owners_off_and_endplay_retire_only_display(self):
        self.h.load_class('ExpeditionMaintenanceUILogic', {'OnEndPlay'})
        for operation in ('Load','EquipItem','SetGrowthPolicy','StartLifecycleJob','ReleaseCharacter','OptimizeEquipment'):
            with self.subTest(operation=operation):
                self.lua.globals().maintenanceOperation=operation
                self.check('''
                  waiters:OnEndPlay();_UIScreenCoordinatorLogic:InstallResilienceWaitPorts()
                  enabled=false;nativeAttempts=0;maintenanceReads=0
                  local view=setmetatable({_T={waitOwner={active=true}},ScreenRoot={Enable=true},StatusText={Text=''},
                    ReleaseConfirm={Enable=true},PromotionConfirmPopup={Enable=true}}, {__index=_ExpeditionMaintenanceUILogic})
                  view.Bridge={RequestLoadCached=function()maintenanceReads=maintenanceReads+1;error('READ_TRANSPORT')end}
                  view.MaintenanceMutationContextStamp=function()return 'member-original'end
                  _DataStorageService=setmetatable({},{__index=function()nativeAttempts=nativeAttempts+1;error('NO_CLIENT_DB')end})
                  local read=maintenanceOperation=='Load';local original='original-'..maintenanceOperation
                  if read then
                    view._T.maintenanceLoadId=original;view._T.maintenanceLoading=true
                    view:TrackMaintenanceWait('Load',original,true)
                  else view:TrackMaintenanceMutation(maintenanceOperation,original)end
                  waiters:Advance(1.99);assert(view.StatusText.Text=='')
                  waiters:Advance(.01);assert(view._T.waitOwner.nonblocking and view.StatusText.Text=='ui.support.loading')
                  if not read then assert(not view.ReleaseConfirm.Enable and not view.PromotionConfirmPopup.Enable)end
                  waiters:Advance(8);assert(waiters.Entries[original]==nil and maintenanceReads==0)
                  if read then assert(view._T.maintenanceLoadId=='' and not view._T.maintenanceLoading)
                  else assert(view._T.maintenanceRequestIds[maintenanceOperation]==nil
                    and view._T.maintenanceOutstanding[maintenanceOperation]==original)end
                  enabled=true;view:ScheduleMaintenanceRead();waiters:Advance(2)
                  assert(maintenanceReads==1 and view._T.maintenanceLoadId~='')
                  _ExpeditionMaintenanceInteractionSupportLogic={SupportOnEndPlay=function()end}
                  view:OnEndPlay();waiters:Advance(100)
                  assert(not view._T.waitOwner.active and next(waiters.PendingReads)==nil and maintenanceReads==1 and nativeAttempts==0)
                ''')

    def maintenance_read_response_fixture(self):
        self.h.load_class('ExpeditionMaintenanceUILogic', {'OnUpdate', 'ApplyLoadedSnapshot', 'HandleChildSkillMutationResult', 'OnEndPlay'})
        self.h.load_class('ExpeditionMaintenanceLifecycleSupportLogic', {'SupportHandleCharacterActionResult'})
        load_authored_handler(self.h, 'ExpeditionMaintenanceUILogic', 'OnMaintenanceRequestResult')
        self.check('''
          maintenance=setmetatable({_T={waitOwner={active=true},maintenanceLoadId='maintenance-original',maintenanceLoading=true},
            ScreenRoot={Enable=true},StatusText={Text=''},ActiveSkillTooltipIndex=0,PolicyEditorMode='PRESET',
            CustomCharacterId='',CurrentTab='CHARACTER',SnapshotLoadSerial=0,Snapshot={marker='ORIGINAL'}},
            {__index=_ExpeditionMaintenanceUILogic})
          local serial=0;readCalls=0;renderCalls=0;decodeCalls=0;nativeAttempts=0;responseFault='NONE'
          _UtilLogic={ElapsedSeconds=100,NewGuid=function()serial=serial+1;return tostring(serial)end}
          maintenance.Bridge={RequestLoadCached=function()readCalls=readCalls+1 end}
          maintenance.RefreshDynamicSelections=function()end
          maintenance.Render=function()renderCalls=renderCalls+1;if responseFault=='RENDER'then error('MAINTENANCE_RENDER')end end
          _UIPresentationEventBusLogic={DecodePresentationEnvelope=function(_,topic,action,value)
            if responseFault=='ENVELOPE'then error('MAINTENANCE_ENVELOPE')end;return value end,
            DecodeObject=function(_,value)decodeCalls=decodeCalls+1
              if responseFault=='PAYLOAD'then error('MAINTENANCE_PAYLOAD')end;return value end}
          _ExpeditionMaintenanceInteractionSupportLogic={PendingEquipmentAction='',SupportOnEndPlay=function()end}
          _UITransitionStatusLogic={IsSwapSettled=function()return true end}
          _DataStorageService=setmetatable({},{__index=function()nativeAttempts=nativeAttempts+1;error('NO_CLIENT_DB')end})
          -- Load is not a lifecycle character action: execute that actual early return, not a success stub.
          _ExpeditionMaintenanceLifecycleSupportLogic.GetContext=function()error('LOAD_MUST_NOT_ENTER_CHARACTER_ACTION')end
          function maintenanceResult(id,payload)
            maintenance:OnMaintenanceRequestResult({Topic='REQUEST_RESULT',Action='Load',
              PayloadJson={clientActionId=id,ok=true,payloadJson=payload}})
          end
          maintenance:TrackMaintenanceWait('Load','maintenance-original',true)
        ''')

    def test_maintenance_actual_deferred_load_decode_and_render_exceptions_release_read_display(self):
        for fault in ('ENVELOPE','PAYLOAD','RENDER'):
            with self.subTest(fault=fault):
                self.maintenance_read_response_fixture()
                self.lua.globals().responseFault=fault
                self.check('''
                  local original=maintenance.Snapshot
                  local received=pcall(function()maintenanceResult('maintenance-original',{marker='CURRENT'})end)
                  assert(received==(responseFault~='ENVELOPE'))
                  if responseFault~='ENVELOPE'then
                    assert(maintenance._T.maintenancePendingPayload~=nil and decodeCalls==0)
                    assert(not pcall(function()maintenance:OnUpdate(.1)end))
                    assert(maintenance._T.maintenancePendingPayload==nil and not maintenance._T.maintenanceLoading)
                  end
                  enabled=false;waiters:Advance(2);waiters:Advance(8)
                  assert(maintenance._T.maintenanceLoadId=='' and not maintenance._T.maintenanceLoading)
                  assert(waiters.Entries['maintenance-original']==nil and readCalls==0 and nativeAttempts==0)
                  if responseFault~='RENDER'then assert(maintenance.Snapshot==original)
                  else assert(maintenance.Snapshot.marker=='CURRENT' and renderCalls==1)end
                  maintenance:OnEndPlay();waiters:Advance(100);assert(next(waiters.PendingReads)==nil)
                  waiters:OnEndPlay();_UIScreenCoordinatorLogic:InstallResilienceWaitPorts()
                ''')

    def test_maintenance_actual_old_load_and_closed_owner_cannot_replace_current_snapshot(self):
        self.maintenance_read_response_fixture()
        self.check('''
          local oldOwner=maintenance._T.waitOwner
          maintenance:OnEndPlay();maintenance.ScreenRoot.Enable=false
          maintenanceResult('maintenance-original',{marker='CLOSED'})
          assert(decodeCalls==0 and maintenance.Snapshot.marker=='ORIGINAL')
          maintenance._T.waitOwner={active=true};maintenance.ScreenRoot.Enable=true
          maintenance._T.maintenanceLoadId='new-visit';maintenance._T.maintenanceLoading=true
          maintenance:TrackMaintenanceWait('Load','new-visit',true)
          maintenanceResult('maintenance-original',{marker='OLD'})
          assert(maintenance._T.maintenanceLoadId=='new-visit' and decodeCalls==0)
          maintenanceResult('new-visit',{marker='NEW'})
          maintenance:OnUpdate(.1)
          assert(maintenance.Snapshot.marker=='NEW' and not maintenance._T.maintenanceLoading)
          assert(decodeCalls==1 and renderCalls==1 and readCalls==0 and nativeAttempts==0 and not oldOwner.active)
        ''')

    def level_notice_fixture(self):
        # Authored level callback, Notice completion and ACK owners; UI/transport are ports.
        self.lua.execute('Vector2=function(x,y)return {x=x,y=y}end;Vector3=function(x,y,z)return {x=x,y=y,z=z}end;Color=function(r,g,b,a)return {r=r,g=g,b=b,a=a}end')
        self.h.load_class('NoticePopupLogic', {'HandleConfirm', 'CompleteCurrent', 'FinishCurrentAndAdvance', 'AdvanceQueue', 'HideRoot', 'OnUpdate'})
        self.h.load_class('PostSettlementGrowthQueueLogic', {'ShowLevelUp', 'OnEndPlay'})
        load_authored_handler(self.h, 'PostSettlementGrowthQueueLogic', 'OnExpeditionLevelAcknowledged')
        self.check('''
          level=setmetatable({_T={},PendingAckRequest='',PendingAckLevel=0,PresentedLevel=0}, {__index=_PostSettlementGrowthQueueLogic})
          level.BuildLevelRewards=function()return {}end
          notice=setmetatable({_T={},SessionGeneration=1,TransitionTimerId=0,TransitionGapSeconds=.08,NoticeQueue={},
            IsShowing=false,IsTransitioning=false,PopupRoot={Enable=false,CanvasGroupComponent={GroupAlpha=1}},
            OkEntity={ButtonComponent={Enable=true}},CancelEntity={ButtonComponent={Enable=true}},
            ClearRewardPreview=function()end}, {__index=_NoticePopupLogic})
          notice.ShowNotice=function(_,value)notice.CurrentNotice=value;notice.IsShowing=true;notice.PopupRoot.Enable=true;return true end
          _NoticePopupLogic=notice
          _UIMotionLogic={PlayTuned=function()if timerMode=='MOTION_THROW' then error('FADE')end end,
            Cancel=function()if timerMode=='HIDE_THROW' then error('CANCEL_MOTION')end end}
          callbacks={};timerMode='OK';clears=0
          _TimerService={SetTimerOnce=function(_,callback)if timerMode=='THROW' then error('TIMER_REGISTRATION')end
            table.insert(callbacks,callback);return #callbacks end,
            ClearTimer=function()clears=clears+1;if timerMode=='CLEAR_THROW' then error('TIMER_CLEAR')end end}
          local serial=0;ackWrites={};hudReads={};routes=0;overlays=0;nativeAttempts=0
          _UtilLogic={NewGuid=function()serial=serial+1;return tostring(serial)end}
          _HttpService={JSONDecode=function(_,value)return value end}
          _UserService={LocalPlayer={GetComponent=function()return {}end}}
          _GameRequestBridgeProfileLogic={RequestAcknowledgeExpeditionLevel=function(_,bridge,value,id)
            table.insert(ackWrites,{level=value,id=id});if ackThrow then error('ACK_TRANSPORT')end end}
          _GameRequestBridgeSessionLogic={RequestScreenData=function(_,bridge,scope,id)
            assert(scope=='RESOURCE_HUD');table.insert(hudReads,id)end}
          _UIPresentationEventBusLogic={DecodePresentationEnvelope=function(_,topic,action,payload)
            if decodeThrow then error('ENVELOPE_DECODE')end;return payload end,DecodeObject=function(_,payload)return payload end}
          _UIScreenStateLogic={Navigate=function()routes=routes+1 end}
          _RewardAcquireOverlayLogic={Show=function()overlays=overlays+1 end}
          _DataStorageService=setmetatable({},{__index=function()nativeAttempts=nativeAttempts+1;error('NO_CLIENT_DB')end})
          ackThrow=false;decodeThrow=false;log_error=function()end
        ''')

    def test_level_notice_ack_off_has_no_blocker_and_late_teardown_keeps_original_identity(self):
        self.level_notice_fixture()
        self.check('''
          enabled=false
          level:ShowLevelUp({level=4,navigateAfter=true,returnAction='OPEN_PRODUCT_HOME'})
          assert(notice.PopupRoot.Enable and #ackWrites==0)
          notice:HandleConfirm();callbacks[1]()
          local original=level.PendingAckRequest
          assert(not notice.PopupRoot.Enable and not notice.IsTransitioning and #ackWrites==1)
          assert(routes==1 and overlays==1 and original==ackWrites[1].id)
          waiters:Advance(1.99);assert(waiters.Entries[original]~=nil)
          waiters:Advance(.01);assert(waiters.Entries[original].owner.nonblocking)
          waiters:Advance(8);assert(waiters.Entries[original]==nil and #hudReads==0 and #ackWrites==1)
          assert(level.PendingAckRequest==original and not notice.PopupRoot.Enable)
          level:OnExpeditionLevelAcknowledged({Topic='REQUEST_RESULT',Action='AcknowledgeExpeditionLevel',
            PayloadJson={clientActionId='foreign',ok=true}})
          assert(level.PendingAckRequest==original)
          enabled=true
          level:OnExpeditionLevelAcknowledged({Topic='REQUEST_RESULT',Action='AcknowledgeExpeditionLevel',
            PayloadJson={clientActionId=original,ok=false}})
          waiters:Advance(2);assert(#hudReads==1)
          level:OnEndPlay();waiters:Advance(100)
          level:OnExpeditionLevelAcknowledged({Topic='REQUEST_RESULT',Action='AcknowledgeExpeditionLevel',
            PayloadJson={clientActionId=original,ok=true}})
          assert(#ackWrites==1 and #hudReads==1 and level.PendingAckRequest=='')
          assert(next(waiters.PendingReads)==nil and not notice.PopupRoot.Enable and nativeAttempts==0)
        ''')

    def test_level_notice_native_timer_exception_cannot_lock_confirm_or_repeat_ack(self):
        self.level_notice_fixture()
        self.check('''
          for _,fault in ipairs({'THROW','CLEAR_THROW','MOTION_THROW','HIDE_THROW'})do
            level:OnEndPlay();waiters:OnEndPlay();ackWrites={};callbacks={};timerMode=fault
            notice.IsTransitioning=false;notice.TransitionTimerId=fault=='CLEAR_THROW' and 99 or 0
            level:ShowLevelUp({level=4})
            local ok=pcall(function()notice:HandleConfirm()end)
            assert(ok,'notice confirmation must survive native '..fault)
            for _,callback in ipairs(callbacks)do callback()end
            notice:OnUpdate(2)
            assert(not notice.PopupRoot.Enable and not notice.IsTransitioning and #ackWrites==1)
            for _,callback in ipairs(callbacks)do callback()end
            notice:HandleConfirm();assert(#ackWrites==1 and nativeAttempts==0)
          end
        ''')

    def test_level_ack_transport_and_decoder_exceptions_leave_no_ui_lock_or_write_replay(self):
        self.level_notice_fixture()
        self.check('''
          ackThrow=true;level:ShowLevelUp({level=4});notice:HandleConfirm();callbacks[1]()
          local original=level.PendingAckRequest
          assert(original~='' and #ackWrites==1 and not notice.PopupRoot.Enable and not notice.IsTransitioning)
          decodeThrow=true
          assert(not pcall(function()level:OnExpeditionLevelAcknowledged({Topic='REQUEST_RESULT',
            Action='AcknowledgeExpeditionLevel',PayloadJson={clientActionId=original,ok=true}})end))
          waiters:Advance(2);assert(waiters.Entries[original].owner.nonblocking)
          waiters:Advance(8);assert(waiters.Entries[original]==nil and level.PendingAckRequest==original)
          waiters:Advance(2);assert(#hudReads==1 and #ackWrites==1)
          decodeThrow=false
          level:OnExpeditionLevelAcknowledged({Topic='REQUEST_RESULT',Action='GetResourceHud',
            PayloadJson={clientActionId=hudReads[1],ok=true,payloadJson={expedition={progression={acknowledgedLevel=4}}}}})
          assert(level.PendingAckRequest=='' and #ackWrites==1 and not notice.PopupRoot.Enable and nativeAttempts==0)
        ''')

    def read_screen_fixture(self, kind):
        self.h.load_class('ShopUILogic', {'GetBridge', 'ResetSession', 'OnEndPlay'})
        self.h.load_class('LiveOpsEventBoardUILogic', {'GetBridge', 'ResetSession', 'OnEndPlay'})
        load_authored_handler(self.h, 'ShopUILogic', 'OnShopRequestResult')
        load_authored_handler(self.h, 'LiveOpsEventBoardUILogic', 'OnRequestResult')
        self.lua.globals().screenKind=kind
        self.check('''
          local source=screenKind=='SHOP' and _ShopUILogic or _LiveOpsEventBoardUILogic
          screen=setmetatable({_T={},ScreenRoot={Enable=true},StatusText={Text=''},PendingGetShopId='',
            PendingPurchaseId='',PurchaseInFlight=false,LatestRequestId='',Bridge=nil,Handlers=nil,
            EnterButton={Entity={Enable=true,DisconnectEvent=function()end}},
            CloseButton={Entity={DisconnectEvent=function()end}},CellBindings={},Snapshot={marker='ORIGINAL',resourceDataVersion=1}},
            {__index=source})
          local serial=0;screenReads={};renders=0;consumerCalls=0;nativeAttempts=0;fault='NONE'
          screen.Render=function()renders=renders+1;if fault=='CONSUMER' then error('RENDER')end end
          screen.RebuildVisibleProducts=function()end
          screen.ApplyBoard=function(_,revision,events)consumerCalls=consumerCalls+1
            if fault=='CONSUMER' then error('BOARD_CONSUMER')end;screen.BoardRevision=revision end
          _UtilLogic={NewGuid=function()serial=serial+1;return tostring(serial)end}
          _UserService={LocalPlayer={GetComponent=function()return {}end}}
          _GameRequestBridgeSeasonLogic={RequestGetShop=function(_,bridge,id)table.insert(screenReads,id)
            if fault=='RPC' then error('SHOP_RPC')end end}
          _GameRequestBridgeFeatureLogic={RequestGetLiveOps=function(_,bridge,id)table.insert(screenReads,id)
            if fault=='RPC' then error('BOARD_RPC')end end}
          _StarterWeaponUILogic={ResetSession=function()end,Dispose=function()end}
          _UIProgressiveFillLogic={Cancel=function()end}
          _UIPresentationEventBusLogic={DecodePresentationEnvelope=function(_,topic,action,payload)
            if fault=='ENVELOPE' then error('ENVELOPE_DECODE')end;return payload end,
            DecodeObject=function(_,payload)if fault=='PAYLOAD' then error('PAYLOAD_DECODE')end;return payload end}
          _DataStorageService=setmetatable({},{__index=function()nativeAttempts=nativeAttempts+1;error('NO_CLIENT_DB')end})
          function pendingScreenId()return screenKind=='SHOP' and screen.PendingGetShopId or screen.LatestRequestId end
          function resultScreen(id)
            local action=screenKind=='SHOP' and 'GetShop' or 'GetLiveOps'
            local event={Topic='REQUEST_RESULT',Action=action,PayloadJson={clientActionId=id,ok=true,
              payloadJson={shop={marker=id,resourceDataVersion=2},boardRevision=2,events={}}}}
            if screenKind=='SHOP' then screen:OnShopRequestResult(event)else screen:OnRequestResult(event)end
          end
        ''')

    def check_read_screen_deadlines_and_off(self, kind):
        self.read_screen_fixture(kind)
        self.check('''
          enabled=false;screen:Refresh();local original=pendingScreenId();local snapshot=screen.Snapshot
          waiters:Advance(1.99);assert(not screen._T.waitOwner.nonblocking and pendingScreenId()==original)
          waiters:Advance(.01);assert(screen._T.waitOwner.nonblocking and screen.StatusText.Text=='ui.support.loading')
          waiters:Advance(8);assert(pendingScreenId()=='' and waiters.Entries[original]==nil)
          assert(screen.ScreenRoot.Enable and #screenReads==1 and screen.Snapshot==snapshot)
          waiters:Advance(100);assert(#screenReads==1)
          enabled=true;waiters:Advance(2);assert(#screenReads==1)
          -- OFF never queued a read; a fresh ordinary refresh after ON still has a finite budget.
          screen:Refresh();assert(#screenReads==2)
          waiters:Advance(10);waiters:Advance(2);waiters:Advance(10);waiters:Advance(2);waiters:Advance(10)
          assert(#screenReads==4 and pendingScreenId()=='' and next(waiters.PendingReads)==nil)
          assert(screen.StatusText.Text=='ui.support.domain_unavailable' and nativeAttempts==0)
        ''')

    def test_shop_ordinary_read_has_actual_two_ten_deadlines_off_and_finite_recovery(self):
        self.check_read_screen_deadlines_and_off('SHOP')

    def test_event_board_has_actual_two_ten_deadlines_off_and_finite_recovery(self):
        self.check_read_screen_deadlines_and_off('BOARD')

    def check_read_screen_late_and_cleanup(self, kind):
        self.read_screen_fixture(kind)
        self.check('''
          screen:Refresh();local old=pendingScreenId();local oldOwner=screen._T.waitOwner
          screen:ResetSession();screen.ScreenRoot.Enable=false -- canonical router's visibility port
          assert(not screen.ScreenRoot.Enable and not oldOwner.active)
          resultScreen(old);assert(renders==0 and consumerCalls==0)
          screen._T.waitOwner=nil;screen.ScreenRoot.Enable=true;screen:Refresh();local current=pendingScreenId()
          resultScreen(old);assert(pendingScreenId()==current and renders==0 and consumerCalls==0)
          resultScreen(current);assert(pendingScreenId()=='' and renders+consumerCalls==1)
          screen:Refresh();waiters:Advance(10);assert(next(waiters.PendingReads)~=nil)
          local sent=#screenReads
          if screenKind=='BOARD'then screen.Handlers={}end
          screen:OnEndPlay();waiters:Advance(100)
          assert(#screenReads==sent and next(waiters.PendingReads)==nil and nativeAttempts==0)
        ''')

    def test_shop_ordinary_read_old_visit_and_teardown_cannot_consume_or_retry(self):
        self.check_read_screen_late_and_cleanup('SHOP')

    def test_event_board_old_visit_and_teardown_cannot_consume_or_retry(self):
        self.check_read_screen_late_and_cleanup('BOARD')

    def check_read_screen_exceptions(self, kind):
        for fault in ('RPC', 'ENVELOPE', 'PAYLOAD', 'CONSUMER'):
            with self.subTest(kind=kind,fault=fault):
                self.read_screen_fixture(kind)
                self.lua.globals().fault=fault
                self.check('''
                  local ok=pcall(function()screen:Refresh()end)
                  assert(ok==(fault~='RPC'))
                  local original=pendingScreenId();local snapshot=screen.Snapshot
                  if fault~='RPC' then assert(not pcall(function()resultScreen(original)end))end
                  if fault=='RPC' or fault=='ENVELOPE' then
                    waiters:Advance(2);assert(screen._T.waitOwner.nonblocking)
                  end
                  waiters:Advance(10);assert(pendingScreenId()=='' and waiters.Entries[original]==nil)
                  if fault~='CONSUMER' then assert(screen.Snapshot==snapshot)end
                  assert(not screen.PurchaseInFlight and nativeAttempts==0)
                  screen:ResetSession();local sent=#screenReads;waiters:Advance(100)
                  assert(#screenReads==sent and next(waiters.PendingReads)==nil)
                  waiters:OnEndPlay()
                ''')

    def test_shop_ordinary_read_rpc_decode_and_render_exceptions_cannot_keep_request_owner(self):
        self.check_read_screen_exceptions('SHOP')

    def test_event_board_rpc_decode_and_consumer_exceptions_cannot_keep_request_owner(self):
        self.check_read_screen_exceptions('BOARD')


if __name__ == '__main__':
    unittest.main()
