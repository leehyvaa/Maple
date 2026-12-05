"""Production chest UI and RPC methods with explicit host UI/network ports."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness, method_bodies


class LeagueChestCloseTests(unittest.TestCase):
    def test_ten_second_sdk_retirement_keeps_frozen_intent_and_three_send_cap(self):
        self.h.lua.execute('''
            view:OnChestClicked(2);local first=sent[1]
            local intent=view._T.chestPendingIntent;local owner=view._T.chestWaitOwner
            view:OnUpdate(2);_UIRequestWaitLogic:Advance(2)
            assert(owner.nonblocking and not view.ChestPopup.Enable and view.PendingChestActionId=='')
            view:OnUpdate(3);_UIRequestWaitLogic:Advance(3)
            view:OnUpdate(4.99);_UIRequestWaitLogic:Advance(4.99)
            assert(_UIRequestWaitLogic.Entries[first.action]~=nil and not _UIRequestWaitLogic.Entries[first.action].hard)
            view:OnUpdate(.01);_UIRequestWaitLogic:Advance(.01)
            assert(_UIRequestWaitLogic.Entries[first.action]==nil)
            assert(_UIRequestWaitLogic.Retired[first.action].hard and _UIRequestWaitLogic.Retired[first.action].owner==owner)
            assert(_UIRequestWaitLogic.Counters['PickLeagueRewardChest:HARD'].timedOut==1)
            assert(view._T.chestPendingIntent==intent and intent.slot==first.slot and intent.actionId==first.action)
            view:OnUpdate(5);_UIRequestWaitLogic:Advance(5);view:OnUpdate(100)
            assert(#sent==3 and intent.stopped and not view.ChestPopup.Enable)
            for _,request in ipairs(sent)do assert(request.action==first.action and request.slot==first.slot and request.id==first.id)end
            result(true,first.action)
            assert(view._T.chestPendingIntent==nil and advanced==0 and celebrated==0 and not view.ChestPopup.Enable)
        ''')

    def test_unanswered_pick_asks_final_result_and_known_failure_frees_the_chest(self):
        # A pick dropped before admission gets no reply; the chest must not stay unpickable for the session.
        self.h.lua.execute('''
            view:OnChestClicked(2);local first=sent[1]
            view:OnUpdate(5);view:OnUpdate(5);view:OnUpdate(5)
            assert(#sent==3 and view._T.chestPendingIntent.stopped)
            assert(#proofs==1 and proofs[1].operation=='PickLeagueRewardChest' and proofs[1].id==first.action)
            view:OnChestClicked(1);assert(#sent==3 and #proofs==1,'re-click must not resend or flood queries')
            view:OnChestObserved({RequestId=first.action,QueryId='other',Known=true,Ok=false,Code='REQUEST_NOT_STARTED'})
            assert(view._T.chestPendingIntent~=nil)
            view:OnChestObserved({RequestId=first.action,QueryId=proofs[1].query,Known=true,Ok=false,Code='REQUEST_NOT_STARTED'})
            assert(view._T.chestPendingIntent==nil)
            view:OnChestClicked(1);assert(#sent==4 and sent[4].action~=first.action and sent[4].slot==1)
        ''')

    def test_commit_uncertain_reply_is_queried_and_unknown_answers_are_asked_again(self):
        self.h.lua.execute('''
            view:OnChestClicked(2);local first=sent[1]
            _UIPresentationEventBusLogic={DecodePresentationEnvelope=function()
                return {clientActionId=first.action,ok=false,code='ATOMIC_COMMIT_UNCERTAIN'}end}
            view:OnRewardChestResult({Topic='REQUEST_RESULT',Action='PickLeagueRewardChest',PayloadJson='uncertain'})
            assert(view._T.chestPendingIntent~=nil and #proofs==1 and #sent==1,'an uncertain commit is not a free chest')
            view:OnChestObserved({RequestId=first.action,QueryId=proofs[1].query,Known=false,Ok=false})
            view:OnUpdate(1);assert(#proofs==1)
            _UtilLogic.ElapsedSeconds=130;view:OnUpdate(1);assert(#proofs==2 and proofs[2].id==first.action and #sent==1)
            view:OnChestObserved({RequestId=first.action,QueryId=proofs[2].query,Known=true,Ok=false,Code='REQUEST_NOT_STARTED'})
            assert(view._T.chestPendingIntent==nil)
        ''')

    def test_known_committed_pick_uses_confirmation_read(self):
        self.h.lua.execute('''
            reads={};_GameRequestBridgeLeagueLogic.RequestGetLeague=function(_,b,id)table.insert(reads,id)end
            view:OnChestClicked(2);local first=sent[1]
            view:OnUpdate(5);view:OnUpdate(5);view:OnUpdate(5)
            view:OnChestObserved({RequestId=first.action,QueryId=proofs[1].query,Known=true,Ok=true,Code='OK'})
            assert(#reads==1 and view._T.chestPendingIntent.confirmed and #sent==3)
        ''')

    def test_two_second_defer_retains_frozen_background_delivery_and_never_reopens(self):
        self.h.lua.execute('''
            view:OnChestClicked(2);local first=sent[1]
            _UIRequestWaitLogic:Advance(2)
            assert(not view.ChestPopup.Enable and view.PendingChestActionId=='' and deferred=='settlement-A')
            view:OnChestClicked(1);assert(#sent==1)
            view:OnUpdate(5);view:OnUpdate(5);view:OnUpdate(5);view:OnUpdate(100)
            assert(#sent==3 and view._T.chestPendingIntent.stopped)
            for _,r in ipairs(sent)do assert(r.id==first.id and r.slot==first.slot and r.action==first.action)end
            result(true,first.action);assert(not view.ChestPopup.Enable and advanced==0 and celebrated==0)
        ''')

    def test_pending_receipt_stops_background_transmission_immediately(self):
        self.h.lua.execute('''
            view:OnChestClicked(3);local first=sent[1]
            _UIPresentationEventBusLogic={DecodePresentationEnvelope=function()
                return {clientActionId=first.action,ok=false,code='LEAGUE_REWARD_PENDING'}end}
            view:OnRewardChestResult({Topic='REQUEST_RESULT',Action='PickLeagueRewardChest',PayloadJson='pending'})
            view:OnUpdate(100)
            assert(#sent==1 and view._T.chestPendingIntent.stopped and not view.ChestPopup.Enable)
            assert(deferred=='settlement-A' and advanced==0)
        ''')

    def test_animation_cleanup_exception_cannot_keep_popup_or_replay_late_success(self):
        self.h.lua.execute('''
            view:OnChestClicked(2);local first=sent[1]
            view.HideRewardChestPopup=function()error('animation-cleanup')end
            _UIRequestWaitLogic:Advance(2)
            assert(not view.ChestPopup.Enable and view.PendingChestActionId=='' and deferred=='settlement-A')
            result(true,first.action)
            assert(not view.ChestPopup.Enable and advanced==0 and celebrated==0)
        ''')

    def test_retransmission_domain_barrier_keeps_frozen_selection_and_stops_delivery(self):
        self.h.lua.execute('''
            view:OnChestClicked(3);local first=sent[1];view:OnUpdate(5)
            _UIPresentationEventBusLogic={DecodePresentationEnvelope=function()
                return {clientActionId=first.action,ok=false,code='PERSISTENCE_DOMAIN_UNAVAILABLE'}end}
            view:OnRewardChestResult({Topic='REQUEST_RESULT',Action='PickLeagueRewardChest',PayloadJson='pending'})
            view:OnUpdate(100);view:OnChestClicked(1)
            assert(#sent==2 and view._T.chestPendingIntent.actionId==first.action and view._T.chestPendingIntent.stopped)
        ''')

    def test_off_keeps_display_cleanup_but_defers_confirmation_read_until_on(self):
        self.h.lua.execute('''
            local enabled=false;local reads=0
            _ResiliencePolicyLogic.IsClientWaitRecoveryEnabled=function()return enabled end
            _GameRequestBridgeLeagueLogic.RequestGetLeague=function()reads=reads+1 end
            view:OnChestClicked(2);local first=sent[1];_UIRequestWaitLogic:Advance(2)
            assert(not view.ChestPopup.Enable)
            view:ObserveChestWriteConfirmation(first.action,'LEAGUE_REWARD_CHEST');view:OnUpdate(100)
            assert(reads==0 and #sent==1)
            enabled=true;view:OnUpdate(.1);view:OnUpdate(100)
            assert(reads==1 and #sent==1 and not view.ChestPopup.Enable)
        ''')

    def test_closed_chest_proof_reads_once_and_absence_never_means_unreceived(self):
        self.h.lua.execute('''
            view:OnChestClicked(1);local first=sent[1];view:HideRewardChestPopup()
            local reads=0
            _GameRequestBridgeLeagueLogic.RequestGetLeague=function()reads=reads+1 end
            view:ObserveChestWriteConfirmation('other','LEAGUE_REWARD_CHEST');assert(reads==0)
            view:ObserveChestWriteConfirmation(first.action,'MARKET_BID_DEBIT');assert(reads==0)
            view:ObserveChestWriteConfirmation(first.action,'LEAGUE_REWARD_CHEST')
            view:ObserveChestWriteConfirmation(first.action,'LEAGUE_REWARD_CHEST');assert(reads==1)
            _UIPresentationEventBusLogic={DecodeObject=function()return {league={settlement={settlementId='settlement-A',rewardChest={picked=false}}}}end}
            view:ApplyChestConfirmationRead({ok=true,clientActionId=view._T.chestConfirmationReadId,payloadJson='snapshot'})
            assert(view._T.chestPendingIntent~=nil and #sent==1)
            _UIPresentationEventBusLogic.DecodeObject=function()return {league={settlement={settlementId='settlement-A',rewardChest={picked=true}}}}end
            view:ApplyChestConfirmationRead({ok=true,clientActionId='later-ordinary-read',payloadJson='snapshot'})
            assert(view._T.chestPendingIntent==nil and not view.ChestPopup.Enable and advanced==0 and #sent==1)
        ''')

    def setUp(self):
        self.h = create_harness()
        self.h.load_class('UIRequestWaitLogic')
        self.h.load_class('UIScreenCoordinatorLogic', {'InstallResilienceWaitPorts'})
        self.h.load_class('LeagueMatchSettlementUILogic')
        source = (ROOT / 'RootDesk/MyDesk/League/UI/LeagueMatchSettlementUILogic.mlua').read_text(encoding='utf-8-sig')
        for handler in ('OnRewardChestResult', 'OnChestObserved'):
            source = source.replace('handler ' + handler + '(', 'method void ' + handler + '(')
            _, _, body = next(row for row in method_bodies(source) if row[0] == handler)
            self.h.lua.globals()._LeagueMatchSettlementUILogic[handler] = self.h.lua.eval(
                'function(self,event)\n' + body + '\nend')
        self.h.lua.execute(r'''
            isvalid=function(v)return type(v)=='table' and v.destroyed~=true end
            ButtonClickEvent={}
            function uiEntity()
                local children={}
                return {Enable=true,ButtonComponent={Enable=true},TextGUIRendererComponent={Text=''},
                    SpriteGUIRendererComponent={},
                    GetChildByName=function(_,name)
                        children[name]=children[name] or uiEntity()
                        return children[name]
                    end}
            end
            DataRef=function(value)return value end
            _EntityService={GetEntityByPath=function()return uiEntity()end}
            _PresentationCopyCatalogLogic={Text=function(_,key)return key end}
            _UtilLogic={NewGuid=function()guid=(guid or 0)+1;return tostring(guid)end}
            timers={}
            _TimerService={SetTimerOnce=function(_,callback)
                table.insert(timers,callback);return #timers end,
                ClearTimer=function(_,id)timers[id]=false end}
            bridge={}
            _UserService={LocalPlayer={GetComponent=function()return bridge end}}
            sent={}
            _GameRequestBridgeLeagueLogic={RequestPickLeagueRewardChest=function(_,b,id,slot,action)
                table.insert(sent,{id=id,slot=slot,action=action})end}
            proofs={};_UtilLogic.ElapsedSeconds=100
            _GameRequestBridgeObservedResultLogic={RequestObservedResult=function(_,b,op,id,q)
                table.insert(proofs,{operation=op,id=id,query=q})end}
            advanced=0
            _UIScreenStateLogic={CurrentScreen='LEAGUE_MATCH_SETTLEMENT'}
            _ResiliencePolicyLogic={IsClientWaitRecoveryEnabled=function()return true end}
            _UIScreenCoordinatorLogic:InstallResilienceWaitPorts()
            _LeagueSettlementFlowLogic={ReplaceSettlement=function(_,s)latest=s end,
                DeferUnconfirmedSettlement=function(_,id)deferred=id end,
                OnStage1NextClicked=function()advanced=advanced+1 end}
            celebrated=0
            _RewardAcquireOverlayLogic={ShowDelayed=function()celebrated=celebrated+1 end}
            -- No authored fade by default keeps the close path synchronous; the fade has its own test.
            motions={}
            _UIMotionLogic={Show=function(_,e,id)e.Enable=true;table.insert(motions,id)end,
                Play=function(_,e,id)table.insert(motions,id)end,Cancel=function()end}
            fadeSeconds=0
            _UIMotionPresetCatalogLogic={Resolve=function()
                return fadeSeconds>0 and {delaySeconds=0,durationSeconds=fadeSeconds} or nil end}
            _ClientDisplaySettingsLogic={IsReducedMotion=function()return false end}
            -- The chest opening presenter has its own regression (league_chest_opening_regression.py);
            -- these close-path tests only need it idle.
            Color=function(r,g,b,a)return {r=r,g=g,b=b,a=a}end
            _LeagueChestOpeningPresenterLogic={IsRunning=function()return false end,
                HasBurst=function()return true end,IsCardVisible=function()return true end,Rule=function()return 2 end,
                Begin=function()end,Finish=function()end,Cancel=function()end}
            view=_LeagueMatchSettlementUILogic
            view.ChestPopup=uiEntity();view.ChestConfirmButton=uiEntity()
            view.ChestButtons={uiEntity(),uiEntity(),uiEntity()}
            view.CachedSettlement={settlementId='settlement-A',available=true,
                rewardChest={available=true,count=3,picked=false}}
            view.PendingChestActionId='';view.ChestTimerId=0;view.CloseChestAfterPick=false
            function result(ok,action,id)
                local settlement={settlementId=id or 'settlement-A',available=true,
                    rewardChest={available=true,count=3,picked=true,pickedSlot=2,slots={
                        {slot=1,itemId='gold',amount=30000,iconRuid='gold-icon',picked=false},
                        {slot=2,itemId='expedition_token',amount=100,iconRuid='token-icon',picked=true},
                        {slot=3,itemId='dimension_crystal_fragment',amount=10,iconRuid='fragment-icon',picked=false}}}}
                _UIPresentationEventBusLogic={DecodePresentationEnvelope=function()
                    return {clientActionId=action,ok=ok,code=ok and 'OK' or 'LEAGUE_REWARD_CHEST_GRANT_FAILED',payloadJson='result'}end,
                    DecodeObject=function()return {league={settlement=settlement}}end}
                view:OnRewardChestResult({Topic='REQUEST_RESULT',Action='PickLeagueRewardChest',PayloadJson='envelope'})
            end
        ''')

    def test_unselected_close_requests_once_and_waits_for_commit(self):
        self.h.lua.execute(r'''
            view:RenderRewardChest(view.CachedSettlement.rewardChest)
            assert(view.ChestConfirmButton.ButtonComponent.Enable)
            view:OnChestConfirmClicked();view:OnChestConfirmClicked()
            assert(#sent==1 and sent[1].slot==1 and advanced==0 and view.ChestPopup.Enable)
            result(true,sent[1].action)
            assert(advanced==1 and not view.ChestPopup.Enable and not view.CloseChestAfterPick)
            result(true,sent[1].action)
            assert(advanced==1 and #sent==1)
        ''')

    def test_close_during_manual_pick_waits_without_changing_selection(self):
        self.h.lua.execute(r'''
            view:OnChestClicked(2);view:OnChestConfirmClicked()
            assert(#sent==1 and sent[1].slot==2 and advanced==0)
            result(true,sent[1].action)
            assert(advanced==1 and not view.ChestPopup.Enable)
        ''')

    def test_already_picked_and_legacy_settlement_close_without_request(self):
        self.h.lua.execute(r'''
            view.CachedSettlement.rewardChest.picked=true
            view:OnChestConfirmClicked()
            assert(#sent==0 and advanced==1 and not view.ChestPopup.Enable)
            view.ChestPopup.Enable=true;view.CachedSettlement.rewardChest=nil
            view:OnChestConfirmClicked();assert(#sent==0 and advanced==2)
        ''')

    def test_picked_popup_fades_out_before_the_next_stage_once(self):
        self.h.lua.execute(r'''
            fadeSeconds=0.16
            view.CachedSettlement.rewardChest.picked=true
            view:OnChestConfirmClicked();view:OnChestConfirmClicked()
            assert(advanced==0 and view.ChestPopup.Enable and motions[#motions]=='FADE_OUT')
            assert(not view.ChestConfirmButton.ButtonComponent.Enable and view.ChestCloseTimerId>0)
            local fired=0
            for _,callback in ipairs(timers) do
                if callback then callback();fired=fired+1 end
            end
            assert(fired==1 and advanced==1 and not view.ChestPopup.Enable and view.ChestCloseTimerId==0)
        ''')

    def test_leaving_during_the_fade_never_advances(self):
        self.h.lua.execute(r'''
            fadeSeconds=0.16
            view.CachedSettlement.rewardChest.picked=true
            view:OnChestConfirmClicked();view:Close()
            for _,callback in ipairs(timers) do
                if callback then callback() end
            end
            assert(advanced==0 and not view.ChestPopup.Enable)
        ''')

    def test_failed_grant_keeps_popup_and_close_retries(self):
        self.h.lua.execute(r'''
            view:OnChestConfirmClicked();result(false,sent[1].action)
            assert(advanced==0 and view.ChestPopup.Enable and view.PendingChestActionId=='')
            view:OnChestConfirmClicked()
            assert(#sent==2 and sent[2].slot==1)
            result(true,sent[2].action);assert(advanced==1)
        ''')

    def test_late_success_completes_close_and_foreign_settlement_is_ignored(self):
        self.h.lua.execute(r'''
            view:OnChestConfirmClicked();local action=sent[1].action
            view:OnChestRequestTimeout(action)
            assert(advanced==0 and view.ChestPopup.Enable and view.PendingChestActionId==action)
            result(true,action,'settlement-B');assert(advanced==0)
            result(true,action);assert(advanced==1 and not view.ChestPopup.Enable)
        ''')

    def test_teardown_discards_old_close_intent(self):
        self.h.lua.execute(r'''
            view:OnChestConfirmClicked();local action=sent[1].action
            view:HideRewardChestPopup();result(true,action)
            assert(advanced==0 and not view.CloseChestAfterPick and view.PendingChestActionId=='')
            view.CloseChestAfterPick=true;view:OnEndPlay()
            assert(not view.CloseChestAfterPick and view.PendingChestActionId=='')
        ''')

    def test_revealed_slots_render_and_acquisition_failure_does_not_block_close(self):
        self.h.lua.execute(r'''
            _RewardAcquireOverlayLogic={ShowDelayed=function()error('catalog unavailable')end}
            view:OnChestClicked(2);view:OnChestConfirmClicked()
            result(true,sent[1].action)
            assert(advanced==1 and not view.ChestPopup.Enable and view.CachedSettlement.rewardChest.picked)
            assert(view:ChestChild(1,'AmountText').TextGUIRendererComponent.Text=='gold 30,000')
            assert(view:ChestChild(2,'PickedHighlight').Enable and not view:ChestChild(1,'PickedHighlight').Enable)
            result(true,sent[1].action);assert(advanced==1 and #sent==1)
        ''')

    def test_rpc_uses_actual_shared_integer_validator(self):
        self.h.lua.globals()._GameRequestBridgeLeagueLogic = self.h.load_class(
            'GameRequestBridgeLeagueLogic', {'RequestPickLeagueRewardChest'})
        self.h.load_class('CoreSchemaLogic', {'IsFiniteNumber','IsFiniteInteger','IsRequestInteger'})
        self.h.lua.execute(r'''
            senderUserId='owner'
            called=0
            _GameRequestBridgeSupportLogic={IsCallerBridge=function()return true end,
                IsRequestEnvelope=function()return true end,
                RunRequest=function(_,s,user,name,invoke)invoke()end,
                DispatchJsonMutation=function(_,s,name,user,action,invoke)reply=invoke()end}
            _LeagueApplicationLogic={PickRewardChest=function(_,owner,id,slot,action)
                called=called+1;return {ok=true}end}
            _GameRequestBridgeLeagueLogic:RequestPickLeagueRewardChest({Entity={}},'settlement-A',2,'action')
            assert(called==1 and reply.ok)
            _GameRequestBridgeLeagueLogic:RequestPickLeagueRewardChest({Entity={}},'settlement-A',1.5,'action')
            assert(called==1)
        ''')



    def test_lost_reply_retries_same_choice_and_id_with_finite_limit(self):
        self.h.lua.execute("""
            view:OnChestClicked(3);local first=sent[1]
            view:OnUpdate(5);view:OnUpdate(5);view:OnUpdate(5);view:OnUpdate(50)
            assert(#sent==3 and view.PendingChestActionId=='')
            for _,r in ipairs(sent) do assert(r.slot==3 and r.action==first.action and r.id==first.id) end
            assert(not view.ChestPopup.Enable and advanced==0 and view._T.chestPendingIntent.stopped)
            result(true,first.action);assert(view.CachedSettlement.rewardChest.picked)
        """)

    def test_committed_pick_render_failure_still_advances_once(self):
        self.h.lua.execute("""
            view.RenderRewardChest=function()error('render failed')end
            view:OnChestClicked(2);view:OnChestConfirmClicked()
            result(true,sent[1].action)
            assert(advanced==1 and not view.ChestPopup.Enable)
            result(true,sent[1].action);assert(advanced==1)
        """)



    def test_missing_popup_defaults_only_through_committed_pick(self):
        self.h.lua.execute("""
            view.ChestPopup=nil
            view.BindRewardChestReferences=function()error('UI binding missing')end
            view:OpenRewardChestPopup()
            assert(#sent==1 and sent[1].slot==1 and advanced==0)
            result(true,sent[1].action);assert(advanced==1)
            result(true,sent[1].action);assert(advanced==1)
        """)


if __name__ == '__main__':
    unittest.main(verbosity=2)
