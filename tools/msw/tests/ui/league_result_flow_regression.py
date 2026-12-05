"""Manual/auto result handoffs use production league routes, views and animator.

Native UI, timer, network and catalog boundaries are explicit host ports.
This harness does not replace Maker compilation or an in-game playtest.
"""
import unittest
import manual_settlement_route_regression as manual_routes
from mlua_test_harness import ROOT, method_bodies


class LeagueResultFlowRegression(unittest.TestCase):
    def setUp(self):
        manual_routes.ManualSettlementRoute.setUp(self)
        for name in ('LeagueSettlementFlowLogic', 'LeagueMatchSettlementUILogic',
                     'LeagueStandingsTransitionUILogic', 'LeagueStandingsTransitionAnimatorLogic',
                     'UIScreenRouteLogic', 'AutoExplorationUILogic', 'LeagueChestOpeningPresenterLogic', 'UIRequestWaitLogic'):
            self.h.load_class(name)
        source = (ROOT / 'RootDesk/MyDesk/League/Presentation/LeagueSettlementFlowLogic.mlua').read_text(encoding='utf-8-sig')
        source = source.replace('handler OnLeagueSettlementAckResult(', 'method void OnLeagueSettlementAckResult(')
        _, _, body = next(row for row in method_bodies(source) if row[0] == 'OnLeagueSettlementAckResult')
        self.lua.globals()._LeagueSettlementFlowLogic.OnLeagueSettlementAckResult = self.lua.eval(
            'function(self,event)\n' + body + '\nend')
        self.lua.execute(r'''
            ui={}
            function leagueEntity(path)
                if ui[path] then return ui[path] end
                local node=entity();ui[path]=node
                node.Enable=false;node.ButtonComponent={Enable=true}
                node.GetChildByName=function(_,name)return leagueEntity(path..'/'..name)end
                node.ConnectEvent=function(_,event,callback)return callback end
                node.DisconnectEvent=function()end
                return node
            end
            _EntityService={GetEntityByPath=function(_,path)return leagueEntity(path)end}
            _LeagueEmblemCatalogLogic={GetEmblemRuid=function()return ''end}
            _LeagueZonePresentationLogic={BuildVerdict=function()return nil end,BuildRuleText=function()return ''end}
            _ClientDisplaySettingsLogic={IsReducedMotion=function()return reducedMotion~=false end}
            _UITransitionStatusLogic={IsIdle=function()return true end,SetRevealHold=function() end,IsRevealHeld=function() return false end}
            motions={}
            _UIMotionLogic={CountUp=function()end,CancelCountUp=function()end,
                Play=function(_,target,preset)table.insert(motions,{target=target,preset=preset})end,
                Show=function(_,target,preset)target.Enable=true;table.insert(motions,{target=target,preset=preset})end,
                Hide=function(_,target,preset)table.insert(motions,{target=target,preset=preset})end,
                Cancel=function()end,Cascade=function()end}
            _UIMotionPresetCatalogLogic={Resolve=function(_,id)return {delaySeconds=0,durationSeconds=.16}end}
            _UIMotionOverlayPresenterLogic={PresentReward=function()end}
            _UIPresentationRuleCatalogLogic={GetNumber=function(_,key)return .1 end,GetInteger=function()return 3 end}
            _DungeonResultReportPresentationLogic={PruneRetiredFields=function()end}
            _PresentationCopyCatalogLogic.ContentText=function(_,kind,key,fallback)return fallback or key end
            flow=_LeagueSettlementFlowLogic;match=_LeagueMatchSettlementUILogic
            standings=_LeagueStandingsTransitionUILogic;animator=_LeagueStandingsTransitionAnimatorLogic
            auto=_AutoExplorationUILogic
            local leagueRoutes={};_UIScreenRouteLogic:Register(leagueRoutes)
            local oldNavigate=_UIScreenStateLogic.Navigate
            _UIScreenRegistryLogic=_UIScreenRegistryLogic or {ResolveModalRootPath=function(_,name) return name end}
            _UIScreenStateLogic.SetEnabled=_UIScreenStateLogic.SetEnabled or function() end
            _UIScreenStateLogic.OpenExclusive=function(_,screen)
                table.insert(owners,screen);_UIScreenStateLogic.CurrentScreen=screen
            end
            _UIScreenStateLogic.Navigate=function(_,action,payload)
                if action=='OPEN_LEAGUE_MATCH_SETTLEMENT' or action=='OPEN_LEAGUE_STANDINGS_TRANSITION' then
                    table.insert(routes,action);leagueRoutes[action](payload)
                else oldNavigate(_,action,payload) end
            end
            league={settlement={available=true,settlementId='league-result',tierId='BRONZE',phase='REGULAR',roundIndex=1,
                playerEntries={{placement=1,score=11160,gainedPoints=3,isPlayer=true,displayName='Player'}},
                playerSummary={placement=1,gainedPoints=3,score=11160,scoreBreakdown={base=1200,resource=9960,total=11160}},
                rewardChest={available=true,picked=true},
                standingsTransition={available=true,promoteDirectRank=2},
                transitionRows={{beforeRank=6,afterRank=1,beforePoints=0,afterPoints=3,
                    beforePerformance=0,afterPerformance=11160,gainedPoints=3,gainedPerformance=11160,
                    rankDelta=5,isPlayer=true,displayName='Player'}}}}
            function assertMatch()
                assert(flow.ActiveFlow.settlementId=='league-result')
                assert(_UIScreenStateLogic.CurrentScreen=='LEAGUE_MATCH_SETTLEMENT' and match.ScreenRoot.Enable)
                assert(match.RowEntities[1]:GetChildByName('ScoreText').TextGUIRendererComponent.Text=='11160')
                local total='/ui/LeagueMatchSettlementUI/ScreenRoot/Window/PlayerSummary/BreakdownPanel/TotalValue'
                assert(ui[total].TextGUIRendererComponent.Text=='11160')
            end
            function openStandings()
                match:OnNextButtonClicked()
                assert(_UIScreenStateLogic.CurrentScreen=='LEAGUE_STANDINGS_TRANSITION' and standings.ScreenRoot.Enable)
                assert(animator.AnimState=='DONE')
                local row=standings.RowEntities[1]
                assert(row:GetChildByName('PerformanceText').TextGUIRendererComponent.Text=='11160')
                assert(row:GetChildByName('PointsText').TextGUIRendererComponent.Text=='3P')
            end
            ackRequests={}
            proofQueries={};_UIRequestWaitLogic:RegisterPolicyPort({enabled=function()return true end})
            _GameRequestBridgeObservedResultLogic={RequestObservedResult=function(_,bridge,operation,id,query)
                table.insert(proofQueries,{operation=operation,id=id,query=query})end}
            _UserService={LocalPlayer={GetComponent=function()return {}end}}
            _GameRequestBridgeLeagueLogic={RequestAcknowledgeLeagueSettlement=function(_,bridge,id,action)
                table.insert(ackRequests,{id=id,action=action})end}
            _UIPresentationEventBusLogic.DecodePresentationEnvelope=function(_,topic,action,json)
                return _HttpService:JSONDecode(json)
            end
            function ack(ok)
                flow:OnLeagueSettlementAckResult({Topic='REQUEST_RESULT',Action='AcknowledgeLeagueSettlement',
                    PayloadJson=_HttpService:JSONEncode({ok=ok,code=ok and 'OK' or 'SAVE_FAILED',
                        clientActionId=ackRequests[#ackRequests].action,payloadJson='{}'})})
            end
        ''')

    def test_manual_receipt_continues_to_match_and_final_standings(self):
        self.lua.execute(r'''
            begin('SUCCESS','FORMAL_PORT')
            -- Both the released and current PlayerRunStateComponent.Success include the matching run.
            s:SupportApplyExpeditionRequestEnvelope('default','ClaimResult',{ok=true,code='OK',
                clientActionId=requests[1].id,payloadJson=_HttpService:JSONEncode({
                    run={runId='R',state='CLAIMED'},cargo={gold=0,items={}},snapshot={gold=55,energy=0,wallet={}},league=league})})
            assert(v.PresentationMode=='FINAL_SETTLEMENT')
            v:Confirm();advance(.2);v:Confirm()
            assertMatch();openStandings()
            standings:OnActionButtonClicked();assert(#ackRequests==1)
            ack(true);assert(flow.ActiveFlow==nil and growth==1)
        ''')

    def test_second_match_reenables_next_after_previous_settlement_ack(self):
        self.lua.execute(r'''
            assert(flow:TryStartSettlementFlowWithReturn(league,nil,'OPEN_LEAGUE_ENTRY'))
            openStandings()
            standings:OnActionButtonClicked();ack(true)
            assert(flow.ActiveFlow==nil and #ackRequests==1)
            assert(not match.NextButtonEntity.ButtonComponent.Enable,'completed stage must stay locked while leaving')
            local nextLeague=_MasterDataValueLogic:CopyValue(league)
            nextLeague.settlement.settlementId='next-match'
            nextLeague.settlement.roundIndex=2
            assert(flow:TryStartSettlementFlowWithReturn(nextLeague,nil,'OPEN_LEAGUE_ENTRY'))
            assert(_UIScreenStateLogic.CurrentScreen=='LEAGUE_MATCH_SETTLEMENT')
            assert(match.NextButtonEntity.ButtonComponent.Enable,'previous ACK left the next match button disabled')
            match.NextButtonHandler()
            assert(_UIScreenStateLogic.CurrentScreen=='LEAGUE_STANDINGS_TRANSITION')
            assert(standings.CachedSettlement.settlementId=='next-match' and #ackRequests==1)
        ''')

    def test_auto_report_continues_to_match_and_final_standings(self):
        self.lua.execute(r'''
            for _,key in ipairs({'ScreenRoot','DispatchPanel','WaitingPanel','CompletePanel','ReplayPanel'})do
                auto[key]=leagueEntity('/auto/'..key)
            end
            for _,key in ipairs({'DispatchButton','RefreshButton','ClaimButton','CancelButton'})do
                auto[key]={Enable=true,Entity=leagueEntity('/auto/'..key)}
            end
            auto.CompleteText={Text=''};auto.WaitingText={Text=''}
            auto.DirectiveLabels={BOSS='Boss',default='Boss'};auto.ResultLabels={COMPLETE='Complete',default='Complete'}
            _UITransitionLogic={Generation=1};_UIScreenStateLogic.CurrentScreen='REWARD_SUMMARY'
            _RewardSummaryUILogic={OpenFinalSettlement=function(_,receipt)autoReceipt=receipt;return true end}
            auto:ShowSettlement(_HttpService:JSONEncode({league=league,job={jobId='job-A',state='SETTLEMENT',
                dungeonId='forest',directive='BOSS',snapshot={squadId='squad-A'},
                result={status='COMPLETE',traceCount=5,settlement={cargo={gold=0,explorationScore=9960}},
                    report={summary={outcomeCode='SUCCESS',exitCode='FORMAL_PORT',resourceScore=9960}}}}}))
            assert(not auto.ScreenRoot.Enable and autoReceipt.cargo.explorationScore==9960)
            autoReceipt.onCompleted();assertMatch();openStandings()
        ''')

    def test_playoff_hides_regular_points_then_restores_them_for_regular_match(self):
        self.lua.execute(r'''
            league.settlement.phase='PLAYOFF'
            leagueEntity('/ui/LeagueMatchSettlementUI/ScreenRoot/Window/MatchPanel/Row01/GainedPointsText').Enable=true
            leagueEntity('/ui/LeagueMatchSettlementUI/ScreenRoot/Window/PlayerSummary/PlacementCard/PointsValueText').Enable=true
            assert(flow:TryStartSettlementFlow(league,nil));assertMatch()
            local points=match.RowEntities[1]:GetChildByName('GainedPointsText')
            local summary=leagueEntity('/ui/LeagueMatchSettlementUI/ScreenRoot/Window/PlayerSummary/PlacementCard/PointsValueText')
            assert(not points.Enable and not summary.Enable,'playoff presents fictitious regular points')
            league.settlement.phase='REGULAR';match:RenderSettlement(league.settlement)
            assert(points.Enable and summary.Enable,'reused regular view lost its points')
        ''')

    def test_unknown_ack_releases_display_and_retains_original_id_without_manual_replay(self):
        self.lua.execute(r'''
            finished=0
            assert(flow:TryStartSettlementFlow(league,function()finished=finished+1 end))
            assertMatch();openStandings()
            standings:OnActionButtonClicked();assert(#ackRequests==1)
            local original=flow.PendingAckActionId
            ack(false);assert(flow._T.ackBackground and not flow:IsAckPresentationBlocking())
            assert(flow.ActiveFlow~=nil and flow.PendingAckActionId==original)
            flow:RequestSettlementAck('STAGE2');flow:OnUpdate(100);assert(#ackRequests==1)
            ack(true);assert(finished==0 and flow.ActiveFlow==nil and flow.PendingAckActionId=='')
            ack(true);assert(finished==0)
        ''')

    def test_rank_animation_skip_does_not_send_server_ack(self):
        self.lua.execute(r'''
            assert(flow:TryStartSettlementFlow(league,function()end));openStandings()
            animator.AnimState='RUNNING'
            standings:OnActionButtonClicked()
            assert(animator.AnimState=='DONE' and #ackRequests==0)
            standings:OnActionButtonClicked();assert(#ackRequests==1)
        ''')



    def test_missing_ack_retries_same_id_in_background_with_no_manual_replay_loop(self):
        self.lua.execute("""
            assert(flow:TryStartSettlementFlow(league,nil));openStandings()
            standings:OnActionButtonClicked();local first=ackRequests[1]
            _UIRequestWaitLogic:Advance(2);assert(flow._T.ackBackground and not flow:IsAckPresentationBlocking())
            assert(routes[#routes]=='OPEN_PRODUCT_HOME')
            flow:OnUpdate(5);flow:OnUpdate(5);flow:OnUpdate(5);flow:OnUpdate(100)
            assert(#ackRequests==3 and flow.AckTimedOut and standings.ActionButtonEntity.ButtonComponent.Enable)
            for _,r in ipairs(ackRequests) do assert(r.id==first.id and r.action==first.action)end
            flow:RequestSettlementAck('STAGE2');assert(#ackRequests==3)
            local count=#routes
            ack(true);assert(flow.ActiveFlow==nil)
            assert(#routes==count,'late ACK navigated back into an old presentation')
        """)

    def test_exact_account_ack_proof_clears_only_matching_intent_without_reward_replay(self):
        self.lua.execute("""
            finished=0
            assert(flow:TryStartSettlementFlow(league,function()finished=finished+1 end));openStandings()
            standings:OnActionButtonClicked();local id=flow.PendingAckActionId
            _UIRequestWaitLogic:Advance(2)
            flow:ObserveAckWriteConfirmation('other','LEAGUE_SETTLEMENT_ACK')
            flow:ObserveAckWriteConfirmation(id,'LEAGUE_REWARD_CHEST')
            assert(flow.PendingAckActionId==id)
            local count=#routes
            flow:ObserveAckWriteConfirmation(id,'LEAGUE_SETTLEMENT_ACK')
            flow:OnUpdate(100);_UIRequestWaitLogic:Advance(100)
            assert(flow.PendingAckActionId=='' and flow.ActiveFlow==nil and #ackRequests==1)
            assert(finished==0 and #routes==count and not flow.PresentingReward)
            flow:ObserveAckWriteConfirmation(id,'LEAGUE_SETTLEMENT_ACK');assert(#routes==count)
        """)

    def test_ack_defer_never_steals_another_screen_or_reopens_same_unconfirmed_settlement(self):
        self.lua.execute("""
            assert(flow:TryStartSettlementFlow(league,nil));openStandings()
            standings:OnActionButtonClicked();local id=flow.PendingAckActionId
            _UIScreenStateLogic.CurrentScreen='SHOP';local count=#routes
            _UIRequestWaitLogic:Advance(10)
            assert(not flow:IsAckPresentationBlocking() and #routes==count)
            assert(not flow:TryStartSettlementFlow(league,nil) and flow.PendingAckActionId==id)
            ack(true);assert(#routes==count and flow.ActiveFlow==nil)
        """)

    def test_lost_ack_success_uses_single_metadata_query_and_late_push_without_reopening(self):
        self.lua.execute("""
            finished=0
            assert(flow:TryStartSettlementFlow(league,function()finished=finished+1 end));openStandings()
            standings:OnActionButtonClicked();local id=flow.PendingAckActionId
            _UIRequestWaitLogic:Advance(10);_UIRequestWaitLogic:Advance(2)
            assert(#proofQueries==1 and proofQueries[1].id==id)
            local query=proofQueries[1].query;local count=#routes
            flow:ObserveAckResult(query,'AcknowledgeLeagueSettlement',id,false,false)
            assert(flow.PendingAckActionId==id)
            flow:ObserveAckResult(query,'GetLeague',id,true,true);assert(flow.PendingAckActionId==id)
            flow:ObserveAckResult(query,'AcknowledgeLeagueSettlement',id,true,true)
            flow:OnUpdate(100);_UIRequestWaitLogic:Advance(100)
            assert(flow.PendingAckActionId=='' and #proofQueries==1 and #ackRequests==1)
            assert(finished==0 and #routes==count and not flow.PresentingReward)
        """)

    def test_unanswered_ack_proof_is_repeated_every_thirty_seconds_until_known_failure_releases(self):
        # A dropped proof query (or a server observer that expired) must not keep the ACK pending for the session.
        self.lua.execute("""
            _UtilLogic.ElapsedSeconds=0
            assert(flow:TryStartSettlementFlow(league,nil));openStandings()
            standings:OnActionButtonClicked();local id=flow.PendingAckActionId
            ack(false);flow:OnUpdate(0);_UIRequestWaitLogic:Advance(2)
            assert(#proofQueries==1 and proofQueries[1].id==id)
            _UtilLogic.ElapsedSeconds=29;flow:OnUpdate(1);assert(#proofQueries==1)
            _UtilLogic.ElapsedSeconds=33;flow:OnUpdate(1);flow:OnUpdate(1)
            assert(#proofQueries==2 and proofQueries[2].id==id and proofQueries[2].query~=proofQueries[1].query)
            flow:ObserveAckResult(proofQueries[1].query,'AcknowledgeLeagueSettlement',id,true,true)
            assert(flow.PendingAckActionId==id,'a superseded query cannot settle the ACK')
            flow:ObserveAckResult(proofQueries[2].query,'AcknowledgeLeagueSettlement',id,true,false)
            assert(flow.PendingAckActionId=='' and flow.ActiveFlow==nil and #ackRequests==1)
            assert(flow:TryStartSettlementFlow(league,nil),'known failure must let the settlement be shown again')
        """)

    def test_recovery_off_keeps_ack_deadlines_and_original_bounded_delivery_then_exact_late_proof(self):
        self.lua.execute("""
            local enabled=false
            _UIRequestWaitLogic:RegisterPolicyPort({enabled=function()return enabled end})
            finished=0
            assert(flow:TryStartSettlementFlow(league,function()finished=finished+1 end));openStandings()
            standings:OnActionButtonClicked();local first=ackRequests[1]
            _UIRequestWaitLogic:Advance(2)
            assert(not flow:IsAckPresentationBlocking() and flow._T.ackBackground and routes[#routes]=='OPEN_PRODUCT_HOME')
            _UIRequestWaitLogic:Advance(8)
            assert(_UIRequestWaitLogic.Entries[first.action]==nil and #proofQueries==0)
            assert(_UIRequestWaitLogic.Counters['AcknowledgeLeagueSettlement:HARD'].timedOut==1)
            flow:OnUpdate(5);flow:OnUpdate(5);flow:OnUpdate(5);flow:OnUpdate(100)
            assert(#ackRequests==3 and flow.AckTimedOut and flow.PendingAckActionId==first.action)
            for _,request in ipairs(ackRequests)do assert(request.id==first.id and request.action==first.action)end
            flow:RequestSettlementAck('STAGE2');assert(#ackRequests==3 and #proofQueries==0)
            enabled=true;flow:OnUpdate(0);_UIRequestWaitLogic:Advance(2)
            assert(#proofQueries==1 and proofQueries[1].id==first.action)
            local routesBefore=#routes
            flow:ObserveAckResult(proofQueries[1].query,proofQueries[1].operation,first.action,true,true)
            _UIRequestWaitLogic:Advance(100);flow:OnUpdate(100)
            assert(flow.PendingAckActionId=='' and flow.ActiveFlow==nil and #ackRequests==3 and #proofQueries==1)
            assert(#routes==routesBefore and finished==0 and not flow.PresentingReward)
        """)

    def test_presentation_exception_returns_after_confirmed_ack(self):
        self.lua.execute("""
            finished=0
            assert(flow:TryStartSettlementFlow(league,function()finished=finished+1 end));openStandings()
            flow:RegisterRewardPresenter('STAGE2',function()error('display failure')end)
            standings:OnActionButtonClicked();ack(true)
            assert(finished==1 and not flow.PresentingReward)
            flow:OnUpdate(10);assert(routes[#routes]=='OPEN_PRODUCT_HOME')
            ack(true);assert(finished==1)
        """)

    def test_continuation_exception_returns_home_without_reacknowledging(self):
        self.lua.execute("""
            assert(flow:TryStartSettlementFlow(league,function()error('continuation failure')end));openStandings()
            standings:OnActionButtonClicked();ack(true)
            assert(routes[#routes]=='OPEN_PRODUCT_HOME' and #ackRequests==1 and flow.ActiveFlow==nil)
        """)

    def test_repeated_presenter_completion_is_consumed_once(self):
        self.lua.execute("""
            finished=0
            assert(flow:TryStartSettlementFlow(league,function()finished=finished+1 end));openStandings()
            flow:RegisterRewardPresenter('STAGE2',function(_,done)completion=done;return true end)
            standings:OnActionButtonClicked();ack(true)
            assert(flow.PresentingReward and finished==0)
            completion();completion();assert(finished==1 and not flow.PresentingReward)
            _UIScreenStateLogic.CurrentScreen='SKILL_CHOICE'
            flow:OnUpdate(100);assert(routes[#routes]~='OPEN_PRODUCT_HOME')
        """)



    def test_abandoned_presenter_cannot_finish_a_later_flow(self):
        self.lua.execute("""
            finished=0
            assert(flow:TryStartSettlementFlow(league,function()finished=finished+1 end));openStandings()
            flow:RegisterRewardPresenter('STAGE2',function(_,done)completion=done;return true end)
            standings:OnActionButtonClicked();ack(true)
            flow:CancelRewardPresentation();completion()
            assert(finished==0 and not flow.PresentingReward)
        """)



    def test_auto_ack_continues_on_league_stage_without_reopening_receipt(self):
        # 2026-10-17 playtest: the receipt re-opened between the standings and the level-up summary.
        self.test_auto_report_continues_to_match_and_final_standings()
        self.lua.execute("""
            autoAcks={};autoRoutes={}
            auto.GetBridge=function()return {}end
            _GameRequestBridgeExplorationLogic.RequestAcknowledgeAutoExploration=function(_,_,squad,job,id)
                table.insert(autoAcks,{squad=squad,job=job,id=id})end
            local navigate=_UIScreenStateLogic.Navigate
            _UIScreenStateLogic.Navigate=function(self,action,payload)
                table.insert(autoRoutes,action)
                if action~='SHOW_AUTO_SETTLEMENT' then navigate(self,action,payload)end
            end
            -- OpenExclusive tears down the prior automatic screen before league confirmation.
            auto:ResetSession()
            standings:OnActionButtonClicked();ack(true)
            for _,action in ipairs(autoRoutes) do
                assert(action~='SHOW_AUTO_SETTLEMENT' and action~='OPEN_REWARD_SUMMARY','receipt re-opened after league ACK')
            end
            assert(_UIScreenStateLogic.CurrentScreen=='LEAGUE_STANDINGS_TRANSITION')
            assert(#autoAcks==1 and autoAcks[1].job=='job-A' and autoAcks[1].squad=='squad-A')
            assert(auto.PendingLeagueData==nil and auto.AutoAckInFlight and auto.ReturnHomeAfterAutoAck)
            assert(auto:OwnsFinalSettlement() and auto:IsPresentationActive(),'ACK reply would be dropped on the league stage')
            assert(flow._T.returnRemaining==nil,'league return guard would race the owned auto ACK')
            auto:ReturnToSquad();assert(#autoAcks==1)
            -- Leaving the league stage ends this visit's ownership.
            _UIScreenStateLogic.CurrentScreen='PRODUCT_HOME'
            assert(not auto:OwnsFinalSettlement())
        """)

    def test_manual_continuation_keeps_league_return_guard(self):
        self.lua.execute("""
            assert(flow:TryStartSettlementFlow(league,function()end));openStandings()
            standings:OnActionButtonClicked();ack(true)
            assert(flow._T.returnRemaining==10,'a continuation that never navigates must still recover home')
        """)

    def test_season_overlays_fade_their_backdrop_in_and_out(self):
        self.lua.execute("""
            _TimerService={SetTimerOnce=function(_,callback,seconds)pendingTimer={callback=callback,seconds=seconds};return 7 end,
                ClearTimer=function()end}
            assert(flow:TryStartSettlementFlow(league,function()end));openStandings()
            local popup=leagueEntity(standings.BasePath..'/SeasonRewardPopup')
            local items=popup:GetChildByName('Panel'):GetChildByName('Items')
            items.UITransformComponent={RectSize={x=900,y=280}}
            local slot=items:GetChildByName('Slot1');slot.UITransformComponent={}
            items.GetChildByName=function(_,name)return name=='Slot1' and slot or nil end
            closed=0
            assert(standings:ShowSeasonRewardPopup({{tierId='GOLD',rank=1,items={{itemId='gold',amount=10}}}},function()closed=closed+1 end))
            assert(popup.Enable)
            local shown=false
            for _,m in ipairs(motions) do if m.target==popup and m.preset=='FADE_IN' then shown=true end end
            assert(shown,'season reward backdrop appeared in one frame')
            motions={}
            standings:OnSeasonRewardConfirmClicked()
            local faded=false
            for _,m in ipairs(motions) do if m.target==popup and m.preset=='FADE_OUT' then faded=true end end
            assert(faded and popup.Enable and closed==0,'season reward backdrop vanished before its fade')
            assert(pendingTimer.seconds>=.16)
            pendingTimer.callback();assert(not popup.Enable and closed==1)
        """)

    def test_playoff_intro_fades_the_regular_table_before_swapping(self):
        self.lua.execute("""
            _TimerService={SetTimerOnce=function(_,callback,seconds)pendingTimer={callback=callback,seconds=seconds};return 9 end,
                ClearTimer=function()end}
            league.settlement.playoffBoard={available=true,variant='INTRO',promoteSlots=1,totalMatches=3,
                rows={{teamIndex=1,beforeRank=1,afterRank=1,isPlayer=true,displayName='Player'}}}
            assert(flow:TryStartSettlementFlow(league,function()end));openStandings()
            standings.ScreenRoot.Enable=true
            reducedMotion=false
            motions={}
            local finished=0
            assert(standings:EnterPlayoffIntro(function()finished=finished+1 end))
            local panel=leagueEntity(standings.BasePath..'/Window/StandingsPanel')
            assert(motions[1].target==panel and motions[1].preset=='FADE_OUT')
            assert(standings.BoardMode=='INTRO' and not standings.ActionButtonEntity.ButtonComponent.Enable,'intro confirm live before its table')
            pendingTimer.callback()
            assert(motions[#motions].target==panel and motions[#motions].preset=='PANEL_SETTLE')
            assert(standings.ActionButtonEntity.ButtonComponent.Enable)
            standings:OnActionButtonClicked();assert(finished==1)
        """)


if __name__ == '__main__':
    unittest.main(verbosity=2)
