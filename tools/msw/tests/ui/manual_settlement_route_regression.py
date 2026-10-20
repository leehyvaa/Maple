"""Production settlement routes and claim ownership; native UI/RPC/animation APIs are ports."""
import unittest
import reward_settlement_presentation_regression as receipts


class ManualSettlementRoute(unittest.TestCase):
    def setUp(self):
        receipts.RewardSettlementRegression.setUp(self)
        for name in ('UIRequestWaitLogic', 'AutoRequestRecoveryLogic', 'ManualSettlementRequestRecoveryLogic'):
            self.h.load_class(name)
        self.h.load_class('ExpeditionPresentationUILogic', {'OnResultClaim', 'OnUpdate', 'ReleasePendingSettlementClaim', 'PopulateRegistryContext1', 'PopulateRegistryContext2', 'BuildPresentationContext', 'AddPresentationStateAccessors', 'RegisterManualRecoveryPort'})
        self.h.load_class('ExpeditionPresentationSupportLogic', {'SupportApplyManualSettlement', 'SupportApplyExpeditionRequestEnvelope'})
        self.h.load_class('UIScreenCoordinatorLogic', {'SupportRegisterReplayActionHandlers', 'InstallExplorationPresentationPorts'})
        self.h.load_class('ManualRewardSummaryHandoffLogic', {'StageFinalSettlement', 'ConsumeFinalSettlement'})
        self.lua = self.h.lua
        self.lua.execute('''
            e=_ExpeditionPresentationUILogic;s=_ExpeditionPresentationSupportLogic
            e.ResultClaimButton=entity();e.SnapshotJson=_HttpService:JSONEncode({gold=55,energy=0,wallet={}})
            e.PlayClick=function()end;e.GetBridge=function()return {}end
            e.SetUiState=function(_,state)uiState=state end
            c={};e:PopulateRegistryContext1(c);e:PopulateRegistryContext2(c)
            c.SetUiState=function(state,code)e:SetUiState(state,code)end
            c.GetBridge=function()return e:GetBridge()end
            c.SetScreen=function()error('legacy RESULT must never be opened')end
            c.ApplyResourceHud=function()end
            _ExpeditionPresentationViewRegistryLogic={GetContext=function()return c end}
            _UIPresentationEventBusLogic={DecodeObject=function(_,json)return _HttpService:JSONDecode(json)end}
            _DimensionCrystalTooltipPresenterLogic={Remember=function()end}
            _ItemDetailPopupLogic={Open=function()end,Close=function()end,HandleBack=function()return false end}
			_AudioCueLogic={Play=function()end}
            _PostSettlementGrowthQueueLogic={BeginWithSnapshotWithOptions=function()growth=(growth or 0)+1 end}
            local seq=0
            _UtilLogic={NewGuid=function()seq=seq+1;return tostring(seq)end}
            _ManualExplorationPresentationCatalogLogic.GetNumber=function()return 10 end
            _SupportDiagnosticLogic={BeginRequest=function(_,op,id)return id end}
            requests={};owners={};routes={};growth=0
            waits=_UIRequestWaitLogic;helper=_ManualSettlementRequestRecoveryLogic
            waits:RegisterPolicyPort({enabled=function()return true end})
            proofs={};reads={}
            _GameRequestBridgeObservedResultLogic={RequestObservedResult=function(_,b,op,id,q)
                table.insert(proofs,{op=op,id=id,q=q})end}
            _GameRequestBridgeExplorationLogic={RequestClaimResult=function(_,bridge,run,version,id)
                table.insert(requests,{run=run,version=version,id=id})end,
                RequestObserveManualClaim=function(_,bridge,run,id)table.insert(reads,{run=run,id=id})end}
            function waittick(dt)waits:Advance(dt);helper:OnUpdate(dt);v:OnUpdate(dt)end
            handlers={};coordinator=_UIScreenCoordinatorLogic
            coordinator:SupportRegisterReplayActionHandlers(coordinator,handlers)
            coordinator.RecoverRewardSummaryFailure=function()recovery=(recovery or 0)+1 end
            _UIScreenRegistryLogic=_UIScreenRegistryLogic or {ResolveModalRootPath=function(_,name) return name end}
            _UITransitionStatusLogic=_UITransitionStatusLogic or {IsIdle=function() return true end}
            _UITransitionStatusLogic.SetRevealHold=_UITransitionStatusLogic.SetRevealHold or function() end
            _UITransitionStatusLogic.IsRevealHeld=_UITransitionStatusLogic.IsRevealHeld or function() return false end
            _UIScreenStateLogic.SetEnabled=_UIScreenStateLogic.SetEnabled or function() end
            _UIScreenStateLogic.OpenExclusive=function(_,owner)table.insert(owners,owner)end
            _UIScreenStateLogic.ForceBase=function()error('old base RESULT route')end
            _UIScreenStateLogic.Navigate=function(_,action,payload)
                table.insert(routes,action)
                if handlers[action] then handlers[action](payload) end
                -- NAVIGATION is emitted after route dispatch by the real screen coordinator.
                if action=='SHOW_MANUAL_SETTLEMENT' and v.PendingSettlementRunId~='' then
                    local p=_HttpService:JSONDecode(payload)
                    s:SupportApplyManualSettlement('default',p.runId,p.version,p.report)
                end
            end
            function begin(outcome,exit)
                local payload=_HttpService:JSONEncode({runId='R',version=7,report={summary={outcomeCode=outcome,exitCode=exit}}})
                _UIScreenStateLogic:Navigate('SHOW_MANUAL_SETTLEMENT',payload)
            end
            function reply(ok,cargo,id)
                local body={run={runId='R',state='CLAIMED'},snapshot={gold=55+(cargo and cargo.gold or 0),energy=0,wallet={}},cargo=cargo}
                s:SupportApplyExpeditionRequestEnvelope('default','ClaimResult',{ok=ok,code=ok and 'OK' or 'SAVE_FAILED',
                    clientActionId=id or requests[#requests].id,payloadJson=_HttpService:JSONEncode(body)})
            end
        ''')

    def test_supply_failure_automatically_opens_empty_modern_receipt(self):
        self.lua.execute('''
            begin('FAILED','SUPPLY_EXHAUSTION')
            assert(#requests==1 and owners[1]=='REWARD_SUMMARY' and v.PresentationMode=='SETTLEMENT_PENDING')
            assert(not v.ConfirmButton.Enable and v.CurrentSummary==nil and rewardSounds==0)
            reply(true,{gold=0,items={},walletRewards={}})
            assert(v.PresentationMode=='FINAL_SETTLEMENT' and #v.CurrentSummary.rows==0)
            -- 2026-10-16: the headline names the ending; the small result line and the guidance line are gone.
            assert(v.TitleText.Text:find('식량 부족',1,true), v.TitleText.Text)
            assert(v.SubtitleText.Text=='')
            v:Confirm();advance(.2);v:Confirm()
            assert(growth==1 and #acquired==0 and #requests==1)
        ''')

    def test_success_and_failure_use_the_same_committed_item_grid(self):
        self.lua.execute('''
            for _,outcome in ipairs({'FAILED','SUCCESS'})do
                begin(outcome,outcome=='SUCCESS' and 'PORT' or 'FORCED_ROUT')
                reply(true,{gold=10,items={{kind='MATERIAL',templateId='ore',quantity=2}},walletRewards={low_ore=3}})
                assert(v.PresentationMode=='FINAL_SETTLEMENT' and #v.CurrentSummary.rows==2)
                assert(v.CurrentSummary.rows[2].quantity==2)
                -- The ending is in the headline now; no red result line under it (2026-10-16).
                assert(v.SubtitleText.Text=='' and v.TitleText.Text~='')
            end
        ''')

    def test_nil_cargo_does_not_skip_the_new_screen(self):
        self.lua.execute('''
            begin('FAILED','SUPPLY_EXHAUSTION');reply(true,nil)
            assert(v.PresentationMode=='FINAL_SETTLEMENT' and #v.CurrentSummary.rows==0 and growth==0)
        ''')

    def test_duplicate_request_and_stale_or_duplicate_reply_cannot_reopen_receipt(self):
        self.lua.execute('''
            begin('SUCCESS','PORT');local first=requests[1].id
            e:OnResultClaim();assert(#requests==1)
            reply(true,{gold=99},'unrelated');assert(v.PresentationMode=='SETTLEMENT_PENDING' and e.ClaimRequestPending)
            reply(true,{gold=10},first);assert(v.CurrentSummary.cargo.gold==10 and not e.ClaimRequestPending)
            local n=#routes;reply(true,{gold=999},first)
            assert(#routes==n and v.CurrentSummary.cargo.gold==10)
        ''')

    def test_pending_confirm_is_blocked_and_invalid_route_does_not_claim(self):
        self.lua.execute('''
            begin('FAILED','SUPPLY_EXHAUSTION');v:Confirm();assert(#requests==1)
            v:ResetSession();_UIScreenStateLogic:Navigate('SHOW_MANUAL_SETTLEMENT','{}')
            assert(recovery==1 and #requests==1)
        ''')

    def test_unanswered_claim_returns_control_without_replay_and_late_ack_stays_isolated(self):
        self.lua.execute('''
            begin('FAILED','SUPPLY_EXHAUSTION');local first=requests[1].id
            waittick(2)
            assert(v.PresentationMode=='SETTLEMENT_RECOVERING' and not e.ClaimRequestPending)
            v:Confirm();assert(#requests==1 and not e.ClaimRequestPending and routes[#routes]=='OPEN_PRODUCT_HOME')
            reply(true,{gold=99},first);assert(v.CurrentSummary==nil and #reads==0 and #requests==1)
        ''')

    def test_retired_result_root_cannot_be_resolved_as_a_base_screen(self):
        self.h.load_class('UIScreenRegistryLogic', {'ResolvePresentationRootPath'})
        self.lua.execute('''
            assert(_UIScreenRegistryLogic:ResolvePresentationRootPath('BASE','RESULT')=='')
            assert(_UIScreenRegistryLogic:ResolvePresentationRootPath('BASE','NODE')~='')
        ''')

    def test_route_starts_claim_without_navigation_event_delivery(self):
        self.lua.execute('''
            handlers.SHOW_MANUAL_SETTLEMENT(_HttpService:JSONEncode({runId='R',version=7,report={}}))
            assert(#requests==1 and e.ClaimRequestPending and v.PresentationMode=='SETTLEMENT_PENDING')
            reply(true,{gold=0});assert(v.PresentationMode=='FINAL_SETTLEMENT')
        ''')

    def test_report_stays_hidden_through_claim_and_reveals_at_entrance(self):
        self.lua.execute('''
            begin('SUCCESS','PORT')
            local canvas=v.RewardWindow.CanvasGroupComponent
            assert(v.ScreenRoot.Enable and v:IsPendingSettlement('R'))
            assert(canvas.GroupAlpha==0 and canvas.Interactable==false,'pending receipt was shown at the center')
            v:OnUpdate(1);assert(canvas.GroupAlpha==0 and #requests==1)
            reply(true,{gold=0})
            assert(v.PresentationMode=='FINAL_SETTLEMENT' and v._T.settlementPhase=='WAIT')
            assert(canvas.GroupAlpha==0 and canvas.Interactable==false,'final binding flashed before its entrance')
            transitionBusy=true;v:OnUpdate(.5);assert(canvas.GroupAlpha==0)
            transitionBusy=false;v:OnUpdate(.01)
            assert(v._T.settlementPhase=='ENTRANCE' and canvas.GroupAlpha==1 and canvas.Interactable)
            local home=v:WindowHome();local above=v.RewardWindow.UITransformComponent.anchoredPosition.y
            assert(above>home.y)
            v:OnUpdate(.2);assert(v.RewardWindow.UITransformComponent.anchoredPosition.y<above)
            v:OnUpdate(.6);assert(v.RewardWindow.UITransformComponent.anchoredPosition.y==home.y)
            assert(#requests==1 and #acquired==0)
        ''')

    def test_screen_deadline_releases_claim_and_close_returns_home_without_mutation(self):
        self.lua.execute('''
            begin('SUCCESS','PORT');local first=requests[1].id
            v:ClosePendingSettlement();assert(v.ScreenRoot.Enable and #requests==1)
            waittick(1.99);assert(v.PresentationMode=='SETTLEMENT_PENDING' and not v.SettlementCloseButton.Enable)
            waittick(.01)
            assert(v.PresentationMode=='SETTLEMENT_RECOVERING' and v.ConfirmButton.Enable)
            assert(v.RewardWindow.CanvasGroupComponent.GroupAlpha==1 and v.RewardWindow.CanvasGroupComponent.Interactable)
            assert(v.SettlementCloseButton.Entity.Enable and not e.ClaimRequestPending)
            v:ClosePendingSettlement();assert(routes[#routes]=='OPEN_PRODUCT_HOME' and not v.ScreenRoot.Enable)
            local n=#routes;v:ClosePendingSettlement();reply(true,{gold=999},first)
            assert(#routes==n and #requests==1 and growth==0 and #acquired==0)
        ''')

    def test_screen_deadline_works_when_claim_was_never_started(self):
        self.lua.execute('''
            v:OpenPendingSettlement(_HttpService:JSONEncode({runId='R',version=7,report={}}))
            v:OnUpdate(2)
            assert(#requests==0 and v.PresentationMode=='SETTLEMENT_RECOVERING' and v.SettlementCloseButton.Entity.Enable)
            v:ClosePendingSettlement();assert(routes[#routes]=='OPEN_PRODUCT_HOME')
        ''')

    def test_confirmed_original_receipt_uses_one_fresh_read_and_keeps_claim_count(self):
        self.lua.execute('''
            begin('SUCCESS','PORT');local first=requests[1].id;waittick(2);waittick(2)
            assert(#requests==1 and #proofs==1 and v.PendingSettlementRemaining==0)
            local p=proofs[1];helper:Observed(p.op,p.id,p.q,true,true);waittick(2)
            assert(#reads==1)
            s:SupportApplyExpeditionRequestEnvelope('default','ManualClaimState',{ok=true,code='OK',clientActionId=reads[1].id,
                payloadJson=_HttpService:JSONEncode({run={runId='R',state='CLAIMED'},cargo={gold=10},snapshot={gold=65}})})
            assert(v.PresentationMode=='FINAL_SETTLEMENT' and #requests==1)
            assert(v.PendingSettlementRemaining==0 and not v.SettlementCloseButton.Entity.Enable)
            v:OnUpdate(20);assert(v.PresentationMode=='FINAL_SETTLEMENT')
        ''')



    def test_missing_dispatch_times_out_then_returns_home_without_claim_or_ack(self):
        self.lua.execute("""
            s.SupportApplyManualSettlement=function()end
            begin('SUCCESS','PORT')
            assert(#requests==0 and v.PresentationMode=='SETTLEMENT_PENDING')
            v:OnUpdate(2);assert(v.PresentationMode=='SETTLEMENT_RECOVERING' and v.ConfirmButton.Enable)
            v:OnUpdate(8)
            assert(routes[#routes]=='OPEN_PRODUCT_HOME' and v.PendingSettlementRunId=='' and #requests==0)
        """)

    def test_automatic_return_rejects_late_reply_without_reopening_receipt(self):
        self.lua.execute("""
            begin('SUCCESS','PORT');local original=requests[1].id
            waittick(2);waittick(8);local count=#routes
            assert(not e.ClaimRequestPending and routes[count]=='OPEN_PRODUCT_HOME')
            reply(true,{gold=10},original)
            assert(#routes==count and v.CurrentSummary==nil and #requests==1)
        """)

    def test_final_callback_and_acquisition_failure_do_not_strand_receipt(self):
        self.lua.execute("""
            begin('SUCCESS','PORT');reply(true,{gold=10})
            v.OnSettlementCompleted=function()error('growth display failed')end
            _RewardAcquireOverlayLogic.Show=function()error('display failed')end
            v:Confirm();advance(.2);v:Confirm()
            assert(routes[#routes]=='OPEN_PRODUCT_HOME' and v.CurrentSummary==nil and #requests==1)
        """)

    def test_claim_rpc_preserves_request_correlation_for_success_and_rejection(self):
        self.lua.globals()._GameRequestBridgeExplorationLogic = self.h.load_class('GameRequestBridgeExplorationLogic', {'RequestClaimResult'})
        self.h.load_class('CoreSchemaLogic', {'IsFiniteNumber','IsFiniteInteger','IsRequestInteger'})
        self.lua.execute("""
            senderUserId='owner';sentReplies={}
            _GameRequestBridgeSupportLogic={IsCallerBridge=function()return true end,
                IsRequestEnvelope=function()return true end,AuthorizeMutation=function()return auth or 'OK' end,
                RunRequest=function(_,_,_,_,invoke)invoke()end}
            local bridge={Entity={PlayerComponent={ProfileCode='P'},GetComponent=function()
                return {BuildClientSnapshotJson=function()return '{}'end}end},
                EncodeJsonSafe=function(_,r)return _HttpService:JSONEncode(r)end,
                SendTrackedResult=function(_,op,ok,code,key,payload,version,id,user)
                    table.insert(sentReplies,{op=op,ok=ok,id=id,user=user})end,
                SendLegacyResult=function()error('untracked claim reply')end}
            _ExplorationSettlementApplicationLogic={ClaimManual=function()return {ok=true,code='OK',version=1}end}
            _LeagueApplicationLogic={SettleMatch=function()return {ok=true}end}
            _GameRequestBridgeExplorationLogic:RequestClaimResult(bridge,'R',1,'ui-claim-a')
            auth='DENIED'
            _GameRequestBridgeExplorationLogic:RequestClaimResult(bridge,'R',1,'ui-claim-b')
            assert(#sentReplies==2 and sentReplies[1].id=='ui-claim-a' and sentReplies[1].ok)
            assert(sentReplies[2].id=='ui-claim-b' and not sentReplies[2].ok and sentReplies[2].user=='owner')
        """)

    def test_composition_recovery_ports_bind_before_or_after_context_creation(self):
        self.lua.execute("""
            local before=e:BuildPresentationContext()
            _ManualExplorationUILogic={SharedBossRecovery={tag='initial'},
                BeginSharedBossRecovery=function(self,replay)self.SharedBossRecovery={replay=replay}end,
                CompleteSharedBossRecovery=function(self,payload)self.completed=payload end}
            coordinator:InstallExplorationPresentationPorts()
            assert(before.GetManualRecovery().tag=='initial')
            local replay={runId='R',bossInstanceId='B',combatId='C'}
            before.BeginManualRecovery(replay)
            local after=e:BuildPresentationContext()
            assert(before.GetManualRecovery().replay==replay and after.GetManualRecovery().replay==replay)
            local terminal={terminal=true,bossInstanceId='B',combatId='C'}
            after.CompleteManualRecovery(terminal)
            assert(_ManualExplorationUILogic.completed==terminal)
            _ManualExplorationUILogic.SharedBossRecovery={tag='replacement'}
            coordinator:InstallExplorationPresentationPorts()
            assert(before.GetManualRecovery().tag=='replacement' and after.GetManualRecovery().tag=='replacement')
        """)

    def test_release_port_is_run_fenced_and_survives_receipt_reset(self):
        self.lua.execute("""
            begin('SUCCESS','PORT')
            e.CurrentRunId='OTHER';e.ClaimRequestId='other-request';e.ClaimRequestRemaining=8
            waittick(2);waittick(8)
            assert(e.ClaimRequestPending and e.ClaimRequestId=='other-request' and e.ClaimRequestRemaining==8)
            helper:AccountProof(requests[1].id,'RequestClaimResult')
            e.ClaimRequestPending=false
            begin('SUCCESS','PORT');local id=e.ClaimRequestId
            waittick(2)
            assert(not e.ClaimRequestPending and e.ClaimRequestId==id and e.ClaimRequestRemaining==0)
            v:ResetSession();local count=#routes;reply(true,{gold=999},id)
            assert(#routes==count and v.CurrentSummary==nil)
            begin('SUCCESS','PORT');assert(e.ClaimRequestId~=id)
            waittick(2);assert(not e.ClaimRequestPending)
        """)

    def test_pending_route_rejects_missing_claim_release_capability(self):
        self.lua.execute("""
            v._T.releaseSettlementClaim=nil
            begin('SUCCESS','PORT')
            assert(recovery==1 and #requests==0 and v.PendingSettlementRunId=='')
        """)


if __name__ == '__main__':
    unittest.main(verbosity=2)
