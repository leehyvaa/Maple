"""Original manual claim proof survives receipt dismissal; frozen observation never grants."""
import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'.builder-work/ui-review-deps'));sys.path.insert(0,str(ROOT/'tools/msw'))
from mlua_test_harness import create_harness

class ManualSettlementWaitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h=create_harness();cls.lua=cls.h.lua
        for name in ('UIRequestWaitLogic','AutoRequestRecoveryLogic','ManualSettlementRequestRecoveryLogic','ExplorationSettlementObservationLogic'):
            cls.h.load_class(name)
        cls.h.load_class('ExpeditionPresentationUILogic',{'OnResultClaim','ReleasePendingSettlementClaim'})
        cls.h.load_class('RewardSummaryUILogic',{'IsPendingSettlement','ShowSettlementFailure','ClosePendingSettlement','SetWindowPresentation','Confirm','OnUpdate'})

    def setUp(self):
        self.lua.execute('''
            function log()end;function log_warning()end;function isvalid(v)return v~=nil end
            helper=_ManualSettlementRequestRecoveryLogic;helper:OnEndPlay();waits=_UIRequestWaitLogic;waits:OnEndPlay()
            policy=true;waits:RegisterPolicyPort({enabled=function()return policy end})
            routes={};proofs={};reads={};claims={};deliveries={};releaseCalls=0;holds={}
            _UIScreenStateLogic={CurrentScreen='REWARD_SUMMARY',Navigate=function(self,a)table.insert(routes,a);self.CurrentScreen=a end}
            _PresentationCopyCatalogLogic={Text=function(_,k)return k end};_AudioCueLogic={Play=function()end}
            _UITransitionStatusLogic={SetRevealHold=function(_,key,v)holds[key]=v end};holds.SETTLEMENT_CLAIM=true
            _GameRequestBridgeObservedResultLogic={RequestObservedResult=function(_,b,op,id,q)table.insert(proofs,{op=op,id=id,q=q})end}
            _GameRequestBridgeExplorationLogic={RequestObserveManualClaim=function(_,b,run,id)table.insert(reads,{run=run,id=id})end,
                RequestClaimResult=function(_,b,run,version,id)table.insert(claims,{run=run,id=id})end}
            _SupportDiagnosticLogic={BeginRequest=function(_,op,id)return id end}
            app=_ExpeditionPresentationUILogic;app.CurrentRunId='run';app.CurrentRunVersion=3;app.ClaimRequestId='claim';app.ClaimRequestPending=true
            app.SettlementShown=false;app.PlayClick=function()end;app.GetBridge=function()return {}end;app.SetUiState=function()end
            reward=_RewardSummaryUILogic;reward._T={};reward.PresentationMode='SETTLEMENT_PENDING';reward.PendingSettlementRunId='run'
            reward.PendingSettlementRemaining=2;reward.CurrentSummary=nil;reward.ConfirmDebounceRemaining=0
            reward.ScreenRoot={Enable=true};reward.RewardWindow={CanvasGroupComponent={GroupAlpha=0,Interactable=false}}
            reward.SubtitleText={Text=''};reward.EmptyText={Text=''}
            reward.ConfirmButton={Enable=false,Entity={TextGUIRendererComponent={Text=''}}};reward.SettlementCloseButton=nil
            reward.ResetSession=function(self)self.PendingSettlementRunId='';self.PresentationMode='';self.ScreenRoot.Enable=false;holds.SETTLEMENT_CLAIM=false end
            reward._T.releaseSettlementClaim=function(run)releaseCalls=releaseCalls+1;app:ReleasePendingSettlementClaim(run)end
            view={GetCurrentRunId=function()return app.CurrentRunId end,GetClaimRequestId=function()return app.ClaimRequestId end,
                GetClaimRequestPending=function()return app.ClaimRequestPending end,SetClaimRequestPending=function(v)app.ClaimRequestPending=v end,
                GetBridge=function()return {}end,SetUiState=function()end,
                IsPendingSettlement=function(run)return reward:IsPendingSettlement(run)end,
                ShowSettlementFailure=function(run,code)reward:ShowSettlementFailure(run,code)end}
            _ExpeditionPresentationViewRegistryLogic={GetContext=function()return view end}
            _ExpeditionPresentationSupportLogic={SupportApplyExpeditionRequestEnvelope=function(_,key,op,e)table.insert(deliveries,e)end}
            decoded={run={runId='run',state='CLAIMED'}}
            _UIPresentationEventBusLogic={DecodeObject=function()return decoded end}
            function tick(dt)waits:Advance(dt);helper:OnUpdate(dt);reward:OnUpdate(dt)end
            function start()assert(helper:Begin('default',view))end
            function consume(op,id,ok,code)return helper:Consume(op,{clientActionId=id,ok=ok,code=code,payloadJson='fixture'})end
            function proof(p,ok)helper:Observed(p.op,p.id,p.q,true,ok)end
        ''')

    def check(self,code):self.lua.execute(code)

    def test_fast_claim_keeps_presenter_and_does_not_add_observation(self):
        self.check("start();assert(not consume('ClaimResult','claim',true));assert(not helper:Blocked('run') and #reads==0 and #proofs==0)")

    def test_two_second_wait_releases_cover_without_enabling_another_claim(self):
        self.check("start();tick(1.99);assert(holds.SETTLEMENT_CLAIM);tick(.01);assert(not holds.SETTLEMENT_CLAIM and reward.ConfirmButton.Enable and not app.ClaimRequestPending);app:OnResultClaim();assert(#claims==0 and helper:Blocked('run'))")

    def test_confirm_button_exits_and_never_replays_settlement(self):
        self.check("start();tick(2);reward:Confirm();assert(routes[1]=='OPEN_PRODUCT_HOME' and #claims==0 and helper:Blocked('run'));tick(2);assert(#proofs==1)")

    def test_hard_deadline_releases_screen_even_when_automatic_reads_are_off(self):
        self.check("policy=false;start();tick(2);tick(8);assert(#routes==1 and routes[1]=='OPEN_PRODUCT_HOME' and #proofs==0 and helper:Blocked('run') and next(waits.Entries)==nil)")

    def test_unknown_metadata_never_turns_missing_receipt_into_success(self):
        self.check("start();tick(2);tick(2);local p=proofs[1];helper:Observed(p.op,p.id,p.q,false,false);tick(100);assert(helper:Blocked('run') and #reads==0 and #deliveries==0 and #claims==0)")

    def test_confirmed_receipt_updates_only_the_current_run_once(self):
        self.check("start();tick(2);tick(2);proof(proofs[1],true);tick(2);assert(#reads==1);consume('ManualClaimState',reads[1].id,true);assert(#deliveries==1 and deliveries[1].clientActionId=='claim' and not helper:Blocked('run'));assert(not consume('ManualClaimState',reads[1].id,true));assert(#deliveries==1)")

    def test_wrong_run_snapshot_is_not_shown_as_this_claim(self):
        self.check("start();tick(2);tick(2);proof(proofs[1],true);tick(2);decoded={run={runId='other',state='CLAIMED'}};consume('ManualClaimState',reads[1].id,true);assert(#deliveries==0 and #claims==0)")

    def test_late_confirmation_after_close_never_reopens_reward_ui(self):
        self.check("start();tick(2);reward:ClosePendingSettlement();consume('ClaimResult','claim',true);tick(100);assert(#routes==1 and #deliveries==0 and #reads==0 and not helper:Blocked('run'))")

    def test_durable_proof_before_queued_metadata_uses_snapshot_without_budget_reset(self):
        self.check("start();tick(2);helper:AccountProof('claim','RequestClaimResult');tick(2);assert(#proofs==0 and #reads==1 and helper.Owners.run.observer.waitReads==1)")

    def test_closed_or_expired_view_cannot_repeat_the_original_mutation(self):
        self.check("start();for i=1,10 do tick(20);app:OnResultClaim()end;assert(#claims==0 and #proofs==1 and #deliveries==0)")

    def test_late_failure_does_not_reverse_durable_success(self):
        self.check("start();tick(2);tick(2);helper:AccountProof('claim','RequestClaimResult');proof(proofs[1],false);assert(helper.Owners.run.confirmed);tick(2);assert(#reads==1)")

    def test_unrelated_confirmation_cannot_authorize_receipt_read(self):
        self.check("start();tick(2);helper:AccountProof('other','RequestClaimResult');helper:AccountProof('claim','RequestClaimAutoExploration');tick(2);assert(#proofs==1 and #reads==0 and not helper.Owners.run.confirmed)")

    def test_late_snapshot_cannot_take_over_another_run_or_request(self):
        self.check("start();tick(2);helper:AccountProof('claim','RequestClaimResult');tick(2);local id=reads[1].id;app.CurrentRunId='new-run';app.ClaimRequestId='new-claim';consume('ManualClaimState',id,true);helper:OnUpdate(0);assert(#deliveries==0 and #routes==0 and app.ClaimRequestId=='new-claim' and not helper:Blocked('run'))")

    def test_observe_reads_exact_completed_history_without_grant_or_archive(self):
        self.check('''
            local run={runId='run',ownerProfileCode='profile',state='CLAIMED',squadId='squad',settlement={state='COMPLETE',settlementId='settlement'}}
            local data={state='CLAIMED',run=run,version=4}
            local history={entries={settlement={runId='run',summary={gold=123,items={{itemId='kept',count=2}}}}}}
            local parts={['script.PlayerRunStateComponent']={GetData=function()return data end,BuildClientRun=function(_,r)return r end},
                ['script.PlayerResourceComponent']={GetData=function()return {gold=1000}end},
                ['script.RunHistoryComponent']={GetData=function()return history end},
                ['script.PlayerDBManagerComponent']={BuildClientSnapshotJson=function()return '{"gold":1000}'end}}
            local owner={PlayerComponent={ProfileCode='profile'},GetComponent=function(_,n)return parts[n]end}
            _DataStorageService=setmetatable({},{__index=function()error('native IO forbidden')end})
            _PersistenceUnitOfWorkLogic={Begin=function()error('grant forbidden')end}
            _AutoSnapshotRetentionLogic={LoadArchive=function()error('archive IO forbidden')end}
            local before=_HttpService:JSONEncode({data=data,history=history})
            local r=_ExplorationSettlementObservationLogic:Observe(owner,'run')
            local p=_HttpService:JSONDecode(r.payloadJson)
            assert(r.ok and p.cargo.gold==123 and p.cargo.items[1].count==2 and p.gold==1000 and p.run.runId=='run')
            assert(before==_HttpService:JSONEncode({data=data,history=history}))
            owner.PlayerComponent.ProfileCode='other'
            r=_ExplorationSettlementObservationLogic:Observe(owner,'run');assert(not r.ok and r.code=='NOT_OWNER')
            owner.PlayerComponent.ProfileCode='profile';run.state='FINISHED_UNCLAIMED'
            r=_ExplorationSettlementObservationLogic:Observe(owner,'run');assert(not r.ok and r.code=='PERSISTENCE_RECOVERING')
            run.state='CLAIMED';run.squadId='squad-league'
            r=_ExplorationSettlementObservationLogic:Observe(owner,'run');assert(not r.ok and r.code=='PERSISTENCE_RECOVERING')
            run.squadId='squad'
            parts['script.PlayerRunStateComponent'].BuildClientRun=function()return {runId='other',state='CLAIMED'}end
            r=_ExplorationSettlementObservationLogic:Observe(owner,'run');assert(not r.ok and r.code=='SETTLEMENT_RECEIPT_UNAVAILABLE')
            parts['script.PlayerRunStateComponent'].BuildClientRun=function(_,r)return r end
            history.entries.settlement=nil
            r=_ExplorationSettlementObservationLogic:Observe(owner,'run');assert(not r.ok and r.code=='SETTLEMENT_RECEIPT_UNAVAILABLE')
            data.state='PENDING';r=_ExplorationSettlementObservationLogic:Observe(owner,'run');assert(not r.ok and r.code=='PERSISTENCE_RECOVERING')
        ''')

if __name__=='__main__':unittest.main()
