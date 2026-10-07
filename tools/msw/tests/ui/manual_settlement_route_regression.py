"""Production settlement routes and claim ownership; native UI/RPC/animation APIs are ports."""
import unittest
import reward_settlement_presentation_regression as receipts


class ManualSettlementRoute(unittest.TestCase):
    def setUp(self):
        receipts.RewardSettlementRegression.setUp(self)
        self.h.load_class('ExpeditionPresentationUILogic', {'OnResultClaim', 'OnUpdate', 'ReleasePendingSettlementClaim', 'PopulateRegistryContext1', 'PopulateRegistryContext2'})
        self.h.load_class('ExpeditionPresentationSupportLogic', {'SupportApplyManualSettlement', 'SupportApplyExpeditionRequestEnvelope'})
        self.h.load_class('UIScreenCoordinatorLogic', {'SupportRegisterReplayActionHandlers'})
        self.h.load_class('ManualRewardSummaryHandoffLogic', {'StageFinalSettlement', 'ConsumeFinalSettlement'})
        self.lua = self.h.lua
        self.lua.execute('''
            e=_ExpeditionPresentationUILogic;s=_ExpeditionPresentationSupportLogic
            e.ResultClaimButton=entity();e.SnapshotJson=_HttpService:JSONEncode({gold=55,energy=0,wallet={}})
            e.PlayClick=function()end;e.GetBridge=function()return {}end
            e.SetUiState=function(_,state)uiState=state end
            c={};e:PopulateRegistryContext1(c);e:PopulateRegistryContext2(c)
            c.SetUiState=function(state,code)e:SetUiState(state,code)end
            c.SetScreen=function()error('legacy RESULT must never be opened')end
            c.ApplyResourceHud=function()end
            _ExpeditionPresentationViewRegistryLogic={GetContext=function()return c end}
            _UIPresentationEventBusLogic={DecodeObject=function(_,json)return _HttpService:JSONDecode(json)end}
            _DimensionCrystalTooltipPresenterLogic={Remember=function()end}
			_AudioCueLogic={Play=function()end}
            _PostSettlementGrowthQueueLogic={BeginWithSnapshotWithOptions=function()growth=(growth or 0)+1 end}
            local seq=0
            _UtilLogic={NewGuid=function()seq=seq+1;return tostring(seq)end}
            _ManualExplorationPresentationCatalogLogic.GetNumber=function()return 10 end
            _SupportDiagnosticLogic={BeginRequest=function(_,op,id)return id end}
            requests={};owners={};routes={};growth=0
            _GameRequestBridgeExplorationLogic={RequestClaimResult=function(_,bridge,run,version,id)
                table.insert(requests,{run=run,version=version,id=id})end}
            handlers={};coordinator=_UIScreenCoordinatorLogic
            coordinator:SupportRegisterReplayActionHandlers(coordinator,handlers)
            coordinator.RecoverRewardSummaryFailure=function()recovery=(recovery or 0)+1 end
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
                local body={snapshot={gold=55+(cargo and cargo.gold or 0),energy=0,wallet={}},cargo=cargo}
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
            assert(v.SubtitleText.Text:find('식량 부족',1,true) and v.SubtitleText.Text:find('실패',1,true))
            assert(v.TitleText.Text=='탐험 결과 리포트')
            assert(v.SubtitleText.FontColor.r>v.SubtitleText.FontColor.g*4 and v.SubtitleText.FontColor.a==1)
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
                local color=v.SubtitleText.FontColor
                if outcome=='FAILED' then assert(color.r>color.g*4)
                else assert(color.b>color.r and color.a==1) end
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
            reply(false,nil,first);assert(v.PresentationMode=='SETTLEMENT_RETRY' and v.ConfirmButton.Enable)
            v:Confirm();local second=requests[2].id;assert(second~=first)
            reply(true,{gold=99},first);assert(v.PresentationMode=='SETTLEMENT_PENDING' and e.ClaimRequestPending)
            reply(true,{gold=10},second);assert(v.CurrentSummary.cargo.gold==10 and not e.ClaimRequestPending)
            local n=#routes;reply(true,{gold=999},second)
            assert(#routes==n and v.CurrentSummary.cargo.gold==10)
        ''')

    def test_pending_confirm_is_blocked_and_invalid_route_does_not_claim(self):
        self.lua.execute('''
            begin('FAILED','SUPPLY_EXHAUSTION');v:Confirm();assert(#requests==1)
            v:ResetSession();_UIScreenStateLogic:Navigate('SHOW_MANUAL_SETTLEMENT','{}')
            assert(recovery==1 and #requests==1)
        ''')

    def test_unanswered_claim_times_out_into_retry_and_old_ack_stays_isolated(self):
        self.lua.execute('''
            begin('FAILED','SUPPLY_EXHAUSTION');local first=requests[1].id
            e:OnUpdate(10.1)
            assert(v.PresentationMode=='SETTLEMENT_RETRY' and not e.ClaimRequestPending)
            reply(true,{gold=99},first);assert(v.PresentationMode=='SETTLEMENT_RETRY')
            v:Confirm();assert(#requests==2 and e.ClaimRequestPending)
            reply(true,{gold=0});assert(v.PresentationMode=='FINAL_SETTLEMENT' and #v.CurrentSummary.rows==0)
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

    def test_screen_deadline_releases_claim_and_close_returns_home_without_mutation(self):
        self.lua.execute('''
            begin('SUCCESS','PORT');local first=requests[1].id
            v:ClosePendingSettlement();assert(v.ScreenRoot.Enable and #requests==1)
            v:OnUpdate(9.9);assert(v.PresentationMode=='SETTLEMENT_PENDING' and not v.SettlementCloseButton.Enable)
            v:OnUpdate(.2)
            assert(v.PresentationMode=='SETTLEMENT_RETRY' and v.ConfirmButton.Enable)
            assert(v.SettlementCloseButton.Entity.Enable and not e.ClaimRequestPending)
            v:ClosePendingSettlement();assert(routes[#routes]=='OPEN_PRODUCT_HOME' and not v.ScreenRoot.Enable)
            local n=#routes;v:ClosePendingSettlement();reply(true,{gold=999},first)
            assert(#routes==n and #requests==1 and growth==0 and #acquired==0)
        ''')

    def test_screen_deadline_works_when_claim_was_never_started(self):
        self.lua.execute('''
            v:OpenPendingSettlement(_HttpService:JSONEncode({runId='R',version=7,report={}}))
            v:OnUpdate(10.1)
            assert(#requests==0 and v.PresentationMode=='SETTLEMENT_RETRY' and v.SettlementCloseButton.Entity.Enable)
            v:ClosePendingSettlement();assert(routes[#routes]=='OPEN_PRODUCT_HOME')
        ''')

    def test_retry_restarts_deadline_hides_close_and_ignores_previous_reply(self):
        self.lua.execute('''
            begin('SUCCESS','PORT');local first=requests[1].id;v:OnUpdate(10.1);v:Confirm()
            assert(#requests==2 and e.ClaimRequestPending and v.PendingSettlementRemaining==10)
            assert(not v.SettlementCloseButton.Entity.Enable)
            reply(true,{gold=99},first);assert(v.PresentationMode=='SETTLEMENT_PENDING')
            reply(true,{gold=10});assert(v.PresentationMode=='FINAL_SETTLEMENT')
            assert(v.PendingSettlementRemaining==0 and not v.SettlementCloseButton.Entity.Enable)
            v:OnUpdate(20);assert(v.PresentationMode=='FINAL_SETTLEMENT')
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
