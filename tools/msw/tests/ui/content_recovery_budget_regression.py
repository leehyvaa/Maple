"""Execute authored recovery clocks under persistent loss; ports never access DB."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness, method_bodies, lower_compound_assignments


class ContentRecoveryBudgetRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = create_harness()
        for name, methods in {
            'UIScreenRequestSessionLogic': None,
            'ExpeditionDispatchRequestRecoveryLogic': None,
            'UIRequestWaitLogic': None,
            'EngravingRequestRecoveryLogic': None,
            'AutoRequestRecoveryLogic': None,
            'MagicEngravingUILogic': {'OnUpdate', 'FetchSnapshotAndRefresh', 'GetBridge'},
            'QuestAchievementUILogic': {'OnUpdate', 'Refresh', 'GetBridge'},
            'ExpeditionDispatchUILogic': {'OnUpdate', 'GetBridge'},
            'ExpeditionDispatchLifecycleSupportLogic': {'Install', 'GetContext', 'RequestDispatchData'},
            'AutoExplorationUILogic': {'OnUpdate', 'Refresh', 'RequestAutomaticRecovery', 'TrackAutoRequest'},
            'FacilityClinicUILogic': {'OnUpdate', 'RetryRecoveryRequest'},
            'ShopUILogic': {'OnUpdate', 'QueryPurchaseRecovery'},
            'PostSettlementGrowthQueueLogic': {'OnUpdate', 'RequestRecoverySnapshot', 'StopUnconfirmedRecovery', 'FindCharacter',
                'TrackGrowthWait','ObserveGrowthResult','FinishGrowthIntent','ApplyGrowthSnapshot','DecodeRecoverySnapshot'},
            'HeadquartersLeaguePresenterLogic': {'OnUpdate', 'Install', 'GetContext', 'RefreshLeague', 'RenderLeagueResult',
                                                 'RenderButtons'},
            'FacilityManagementUILogic': {'OnUpdate', 'StartJob', 'TrackFacilityRequest'},
        }.items():
            cls.h.load_class(name, methods)
        p = next((ROOT / 'RootDesk/MyDesk').rglob('PostSettlementGrowthQueueLogic.mlua'))
        source = p.read_text(encoding='utf-8-sig').replace('handler OnPostSettlementGrowthRequestResult(',
                                                        'method void OnPostSettlementGrowthRequestResult(')
        body = next(b for n, _, b in method_bodies(source) if n == 'OnPostSettlementGrowthRequestResult')
        cls.h.classes['PostSettlementGrowthQueueLogic']['OnPostSettlementGrowthRequestResult'] = cls.h.lua.eval(
            'function(self,event)\n'+lower_compound_assignments(body)+'\nend')
        for name, handler in [('MagicEngravingUILogic', 'OnEngravingRequestResult'),
                              ('QuestAchievementUILogic', 'OnRequestResult')]:
            p = next((ROOT / 'RootDesk/MyDesk').rglob(name + '.mlua'))
            source = p.read_text(encoding='utf-8-sig').replace('handler '+handler+'(', 'method void '+handler+'(')
            body = next(b for n, _, b in method_bodies(source) if n == handler)
            cls.h.classes[name][handler] = cls.h.lua.eval('function(self,event)\n'+lower_compound_assignments(body)+'\nend')

    def setUp(self):
        self.lua = self.h.lua
        self.lua.execute('''
            _UIRequestWaitLogic:OnEndPlay();_UIRequestWaitLogic:RegisterPolicyPort({enabled=function()return true end})
            _EngravingRequestRecoveryLogic:OnEndPlay()
            function isvalid(value)return type(value)=='table'end
            policy={UI_REQUEST_TIMEOUT_SECONDS=10}
            _UIScreenRequestSessionLogic.OperationsPolicy=policy
            _OperationsPolicyCatalogLogic={GetRules=function()return policy end}
            _PresentationCopyCatalogLogic={Text=function(_,key)return key end}
            _UserService={LocalPlayer={GetComponent=function()return bridge end}}
            _UIPresentationEventBusLogic={DecodePresentationEnvelope=function(_,t,a,v)return v end,
                DecodeObject=function(_,v)return v end}
            reads=0;mutations=0;cancelled=0;finished=0;routes=0;bridge={}
            bridge.RequestLoadCached=function()reads=reads+1 end
            _GameRequestBridgeSessionLogic={RequestScreenData=function()reads=reads+1 end,
                RequestCachedDispatch=function()reads=reads+1 end}
            _GameRequestBridgeFeatureLogic={RequestGetObjectives=function()reads=reads+1 end}
            _GameRequestBridgeExplorationLogic={RequestGetAutoExploration=function()reads=reads+1 end,RequestObserveAutoExploration=function()reads=reads+1 end}
            _GameRequestBridgeSeasonLogic={RequestGetShop=function()reads=reads+1 end}
            _GameRequestBridgeFacilityLogic={RequestStartLifecycleJob=function(_,b,k,c,id)
                mutations=mutations+1;retriedId=id end}
            _IllustratedLoadingLogic={Mode='',Ticket=''}
            _UIScreenStateLogic={Navigate=function()routes=routes+1 end}
            _ToastPresenterLogic={ShowLocalized=function()end}
            function repeatTick(view)for i=1,100 do view:OnUpdate(16)end end
        ''')

    def test_shared_session_only_two_recovery_reads_and_authority_resets_budget(self):
        self.lua.execute('''
            local logic=_UIScreenRequestSessionLogic;local s=logic:Begin()
            assert(logic:Track(s,'PaidMutation','first'));assert(logic:AdvanceTimeout(s,11))
            assert(not logic:CanRequest(s) and not logic:Track(s,'PaidMutation','second'))
            for i=1,2 do assert(logic:Track(s,'GetSnapshot','read'..i));logic:AdvanceTimeout(s,11)end
            assert(not logic:Track(s,'GetSnapshot','endless') and not logic:CanRequest(s))
            logic:ConfirmRecovery(s);assert(logic:CanRequest(s));assert(logic:Track(s,'PaidMutation','next'))
        ''')

    def test_engraving_persistent_read_loss_stops_without_mutation_unlock(self):
        self.lua.execute('''
            local v=_MagicEngravingUILogic;v._T={};v.ScreenRoot={Enable=true};v.StatusText={}
            v.RequestSession=_UIScreenRequestSessionLogic:Begin();v:FetchSnapshotAndRefresh()
            repeatTick(v);assert(reads==3 and v.RequestSession.recovering and v.RequestSession.actionId=='')
            assert(not _UIScreenRequestSessionLogic:CanRequest(v.RequestSession))
        ''')

    def test_objectives_persistent_read_loss_stops_and_retains_claim_guard(self):
        self.lua.execute('''
            local v=_QuestAchievementUILogic;v._T={};v.ScreenRoot={Enable=true};v.StatusText={}
            v.PendingRequestId='';v.PendingClaimId='';v.RefreshElapsed=0
            v.FilterRows=function()end;v.Copy=function(_,key)return key end
            v.RequestSession=_UIScreenRequestSessionLogic:Begin();v:Refresh();repeatTick(v)
            assert(reads==3 and v.RequestSession.recovering and v.PendingRequestId=='')
        ''')

    def test_dispatch_recovery_budget_exhaustion_is_finite_and_keeps_unknown_state(self):
        self.lua.execute('''
            local v=_ExpeditionDispatchUILogic;v._T={};v.SessionActive=true;v.StatusText={};v.RequestPhase='LOADING:REFRESH'
            v.GetBridge=function()return bridge end;v.CurrentStep='MEMBERS'
            v._T.dispatchSession=_UIScreenRequestSessionLogic:Begin()
            local ctx={GetTemp=function()return v._T end,GetRequestPhase=function()return v.RequestPhase end,
                GetSessionActive=function()return v.SessionActive end,GetCurrentStep=function()return v.CurrentStep end,
                SetRequestPhase=function(value)v.RequestPhase=value end,ManualEmergencyConfirmRoot={},StatusText=v.StatusText,
                RefreshMemberSelectionState=function()end,GetBridge=function()return bridge end}
            ctx.RequestDispatchSnapshot=function(scope,attempts)
                v._T.dispatchReadCarry=attempts;v.RequestPhase='LOADING:REFRESH'
                _ExpeditionDispatchLifecycleSupportLogic:RequestDispatchData('default',bridge,scope)
            end
            _ExpeditionDispatchRequestRecoveryLogic:OnEndPlay()
            _ExpeditionDispatchLifecycleSupportLogic:Install('default',ctx)
            _ExpeditionDispatchLifecycleSupportLogic:RequestDispatchData('default',bridge,'DISPATCH_MEMBERS')
            for i=1,100 do _UIRequestWaitLogic:Advance(16);v:OnUpdate(16)end
            assert(reads==3 and v.RequestPhase=='IDLE')
            assert(v._T.dispatchReadId=='' and v._T.dispatchSession.recovering)
        ''')

    def test_auto_exploration_stops_read_replacement_without_resetting_budget_on_refresh(self):
        self.lua.execute('''
            local v=_AutoExplorationUILogic;v._T={requestTimeoutSeconds=10};v.ScreenRoot={Enable=true}
            v.GetBridge=function()return bridge end;v.DispatchButton={};v.DirectiveText={};v.WaitingText={};v.CloseButton={}
            _UIRequestWaitLogic:OnEndPlay();_UIRequestWaitLogic:RegisterPolicyPort({enabled=function()return true end})
            _ManualExplorationRequestViewPolicyLogic={FormatAutoRequestError=function(_,code)return code end}
            v.SelectedSquadId='S1';v.SelectedDungeonId='D1';v:Refresh()
            for i=1,100 do _UIRequestWaitLogic:Advance(16);v:OnUpdate(16)end
            assert(reads==3 and not v.AutoStateReady)
            v:Refresh();assert(reads==3 and v._T.autoResilience.requests.GetAuto.expired)
        ''')

    def test_auto_unknown_start_stays_guarded_without_automatic_repurchase(self):
        self.lua.execute('''
            local v=_AutoExplorationUILogic;v._T={requestTimeoutSeconds=10};v.ScreenRoot={Enable=true}
            v.GetBridge=function()return bridge end;v.DispatchButton={};v.DirectiveText={};v.WaitingText={};v.CloseButton={}
            _UIRequestWaitLogic:OnEndPlay();_UIRequestWaitLogic:RegisterPolicyPort({enabled=function()return true end})
            _ManualExplorationRequestViewPolicyLogic={FormatAutoRequestError=function(_,code)return code end};v.StartRequestInFlight=true
            v.SelectedSquadId='S1';v.SelectedDungeonId='D1';v:TrackAutoRequest('StartAuto','original','')
            proofs=0;_GameRequestBridgeObservedResultLogic={RequestObservedResult=function()proofs=proofs+1 end}
            for i=1,100 do _UIRequestWaitLogic:Advance(16);v:OnUpdate(16)end
            assert(reads==0 and proofs==1 and not v.StartRequestInFlight)
            assert(v._T.autoRecovery.requestId=='original' and mutations==0 and v._T.autoResilience.intent~=nil)
        ''')

    def test_clinic_legacy_timer_and_retry_cannot_replay_original_mutation(self):
        self.lua.execute('''
            local v=_FacilityClinicUILogic;v._T={};v.DialogMode='SELECT';v.Busy=true
            v.Context={QueryRecovery=function()reads=reads+1;return 'read'..reads end,
                GetBridge=function()return bridge end,TrackRequest=function()end}
            v.RenderDialog=function()end
            v._T.recoveryRequest={operation='StartLifecycleJob',requestId='original',kind='CLINIC',characterId='C1'}
            repeatTick(v);assert(reads==0 and v._T.recoveryRequest.requestId=='original')
            v:RetryRecoveryRequest();assert(mutations==0 and v._T.recoveryRequest.requestId=='original')
        ''')

    def test_shop_persistent_recovery_loss_keeps_order_identity_and_enables_recheck(self):
        self.lua.execute('''
            local v=_ShopUILogic;v._T={shopOrder={requestId='original',productId='P1',quantity=2}}
            v.ScreenRoot={Enable=true};v.ConfirmPopup={};v.StatusText={}
            v.GetBridge=function()return bridge end;v.Render=function()end;v.ErrorMessage=function(_,code)return code end
            repeatTick(v);assert(reads==2 and v._T.shopOrder.retryReady and v.ConfirmPopup.Enable)
            assert(v._T.shopOrder.requestId=='original' and v._T.shopOrder.quantity==2)
        ''')

    def test_growth_repeated_loss_cancels_visit_once_without_completion_or_ack(self):
        self.lua.execute('''
            local v=_PostSettlementGrowthQueueLogic;v._T={growthCompletion={
                Cancel=function()cancelled=cancelled+1 end,Run=function()finished=finished+1 end}}
            v.GetBridge=function()return bridge end;v.ReturnAction='OPEN_PRODUCT_HOME'
            v.Active=true;v.WaitingLoad=true;v.WaitingResolve=false;v.PendingLoadRequest='initial'
            v.Snapshot={characters={{pendingLevelUps={count=1}}}};local original=v.Snapshot
            v:TrackGrowthWait('Load','initial');_UIRequestWaitLogic:Advance(2);repeatTick(v)
            assert(reads==0 and cancelled==1 and finished==0 and routes==1)
            assert(not v.Active and v.Phase=='ERROR' and v.Snapshot==original)
            v:OnPostSettlementGrowthRequestResult({Topic='REQUEST_RESULT',Action='Load',PayloadJson={ok=true,clientActionId='initial',payloadJson={characters={}}}})
            assert(finished==0 and routes==1 and v.Snapshot==original)
        ''')

    def test_growth_failed_reads_and_still_pending_offer_do_not_reset_budget(self):
        self.lua.execute('''
            local v=_PostSettlementGrowthQueueLogic;v._T={}
            v.GetBridge=function()return bridge end;v.Active=true;v.WaitingLoad=true;v.WaitingResolve=false
            v.ReturnAction='OPEN_PRODUCT_HOME';v.PendingLoadRequest='initial';v:TrackGrowthWait('Load','initial')
            for i=1,3 do
                v:OnPostSettlementGrowthRequestResult({Topic='REQUEST_RESULT',Action='Load',
                    PayloadJson={clientActionId=v.PendingLoadRequest,ok=false,code='STORAGE_UNAVAILABLE'}})
                _UIRequestWaitLogic:Advance(2)
            end
            assert(reads==2 and not v.Active and routes==1)
        ''')

    def test_league_snapshot_without_original_proof_never_unlocks_recharge(self):
        self.lua.execute('''
            local v=_HeadquartersLeaguePresenterLogic;v.RegisteredContexts={}
            local temp={hqMutationIds={RechargeLeagueTicket='original'}}
            local ctx={ScreenRoot={Enable=true},GetCurrentScreen=function()return 'HOME'end,
                GetTemp=function()return temp end,GetBridge=function()return bridge end,
                GetLatestLeague=function()return nil end,
                SetState=function(_,message)leagueMessage=message end}
            _GameRequestBridgeLeagueLogic={RequestGetLeague=function()reads=reads+1 end}
            v.RenderLeague=function()end;v:Install('default',ctx);repeatTick(v)
            assert(reads==0 and temp.hqMutationIds.RechargeLeagueTicket=='original')
            v:RenderLeagueResult('default','GetLeague',{league={}})
            assert(temp.hqMutationIds.RechargeLeagueTicket=='original')
        ''')

    def test_growth_incomplete_success_cannot_become_empty_roster_completion(self):
        self.lua.execute('''
            local v=_PostSettlementGrowthQueueLogic;v._T={growthCompletion={Run=function()finished=finished+1 end}}
            v.Active=true;v.WaitingLoad=true;v.WaitingResolve=false;v.PendingLoadRequest='owned'
            v.Snapshot={characters={{pendingLevelUps={count=1}}}};local original=v.Snapshot
            v:TrackGrowthWait('Load','owned')
            v:OnPostSettlementGrowthRequestResult({Topic='REQUEST_RESULT',Action='Load',
                PayloadJson={clientActionId='owned',ok=true,payloadJson={}}})
            assert(v.Snapshot==original and not v.WaitingLoad and finished==0 and _UIRequestWaitLogic.PendingReads[v._T.growthWaitOwner]~=nil)
        ''')

    def test_growth_still_pending_offer_does_not_replenish_automatic_read_budget(self):
        self.lua.execute('''
            local v=_PostSettlementGrowthQueueLogic
            v._T={resolveRecovery={characterId='C1',offerId='offer',requestId='original',policyKind='BALANCED'}}
            v.GetBridge=function()return bridge end;v.Active=true;v.WaitingLoad=false;v.WaitingResolve=true
            v.ReturnAction='OPEN_PRODUCT_HOME';v.PendingResolveRequest='original';v:TrackGrowthWait('ResolveLevelUp','original')
            _GameRequestBridgeCharacterLogic={RequestResolveLevelUp=function()mutations=mutations+1 end}
            _GameRequestBridgeObservedResultLogic={RequestObservedResult=function(_,b,op,id)reads=reads+1;assert(id=='original')end}
            _UIRequestWaitLogic:Advance(2);_UIRequestWaitLogic:Advance(8);_UIRequestWaitLogic:Advance(2)
            for i=1,10 do v:OnUpdate(20);_UIRequestWaitLogic:Advance(20)end
            assert(reads==1 and mutations==0 and not v.Active and routes==1)
            assert(v._T.resolveRecovery.requestId=='original')
        ''')

    def test_scout_legacy_pending_start_never_grants_explicit_mutation_retry(self):
        self.lua.execute('''
            local v=_FacilityManagementUILogic;v._T={scoutStarts={[1]={requestId='original'}}}
            v.ScreenRoot={Enable=true};v.OpenMode='SCOUT';v.StatusText={};v.Render=function()end
            v.Refresh=function()reads=reads+1 end;v.GetBridge=function()return bridge end
            _RandomConsumablePresentationLogic={NotifyBlocked=function()return false end}
            repeatTick(v);assert(reads==0 and v._T.scoutStarts[1].requestId=='original')
            v:StartJob('SCOUT','1');assert(mutations==0)
            assert(not v._T.scoutStarts[1].retryReady)
        ''')

    def test_engraving_missing_mutation_payload_requires_authority_before_another_change(self):
        self.lua.execute('''
            local v=_MagicEngravingUILogic;v._T={};v.ScreenRoot={Enable=true};v.StatusText={}
            v.ErrorMessage=function(_,code)return code end;v.RequestSession=_UIScreenRequestSessionLogic:Begin()
            v.Snapshot={inventory={marker='original'}};local original=v.Snapshot
            assert(_UIScreenRequestSessionLogic:Track(v.RequestSession,'ApplyMagicEngraving','owned'))
            v:OnEngravingRequestResult({Topic='REQUEST_RESULT',Action='ApplyMagicEngraving',
                PayloadJson={ok=true,clientActionId='owned',payloadJson=nil}})
            assert(v.Snapshot==original and v.RequestSession.recovering)
            assert(not _UIScreenRequestSessionLogic:CanRequest(v.RequestSession))
            repeatTick(v);assert(reads==2)
        ''')

    def test_objectives_invalid_success_keeps_existing_rows_and_blocks_claims(self):
        self.lua.execute('''
            local v=_QuestAchievementUILogic;v._T={};v.ScreenRoot={Enable=true};v.StatusText={}
            v.FilterRows=function()end;v.Copy=function(_,key)return key end
            v.RequestSession=_UIScreenRequestSessionLogic:Begin();v.PendingRequestId='owned';v.PendingClaimId=''
            v.Rows={{objectiveId='original'}};local original=v.Rows;v.RefreshElapsed=0
            assert(_UIScreenRequestSessionLogic:Track(v.RequestSession,'GetObjectives','owned'))
            v:OnRequestResult({Topic='REQUEST_RESULT',Action='GetObjectives',
                PayloadJson={ok=true,clientActionId='owned',payloadJson={requestId='owned',objectives=7}}})
            assert(v.Rows==original and v.RequestSession.recovering)
            assert(not _UIScreenRequestSessionLogic:CanRequest(v.RequestSession))
            repeatTick(v);assert(reads==2)
        ''')


if __name__ == '__main__':
    unittest.main()
