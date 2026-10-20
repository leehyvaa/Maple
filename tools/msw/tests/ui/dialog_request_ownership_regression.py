"""Dialog owns one pending request; recycled choices use the native component lookup.

Runs authored mLua with explicit host event, bridge and timer ports. No Maker rendering,
network delivery or durable intro save is observed here.
"""
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness, method_bodies


class DialogRequestOwnershipRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        source = (ROOT / "RootDesk/MyDesk/Dialog/UI/DungeonDialogUILogic.mlua").read_text(encoding="utf-8-sig")
        self.h.load_class("DungeonDialogUILogic", {"GetBridge"})
        # The shared host lowerer does not split inline elseif compound assignments.
        # Lower only these unchanged authored UTF-8 helpers before the normal closure load.
        for name, params, body in method_bodies(source):
            if name not in {"CountUtf8Characters", "Utf8Prefix"}:
                continue
            body = re.sub(r"\b(index|count) \+= ([1-4])", r"\1 = \1 + \2", body)
            names = [parameter.strip().split()[-1] for parameter in params.split(",")]
            self.lua.globals()._DungeonDialogUILogic[name] = self.lua.eval(
                "function(self," + ",".join(names) + ")\n" + body + "\nend")
        self.h.load_class("DungeonDialogUILogic", {
            "Next", "Choose", "Open", "OnUpdate", "OnBeginPlay", "OnEndPlay", "ApplyNode"})
        self.h.load_class("UIScreenRequestSessionLogic")
        self.h.load_class("UIRequestWaitLogic")
        source = source.replace("handler OnRequestResult(UIPresentationEvent event)",
                                "method void OnRequestResult(UIPresentationEvent event)")
        body = next(body for name, _, body in method_bodies(source) if name == "OnRequestResult")
        self.lua.globals()._DungeonDialogUILogic.OnRequestResult = self.lua.eval(
            "function(self,event)\n" + body + "\nend")
        self.lua.execute("""
            log=function() end; log_warning=function() end
            requests, routes, applied, disconnects, stopped = {}, {}, {}, 0, 0
            function button()
                local entity={Enable=true,TextGUIRendererComponent={Text=''}}
                entity.ConnectEvent=function() return {} end
                entity.DisconnectEvent=function() disconnects=disconnects+1 end
                return {Entity=entity}
            end
            local view=_DungeonDialogUILogic
            view.ScreenRoot={Enable=true}
            view.NextButton=button(); view.SkipButton=button(); view.CloseButton=button()
            view.DialogAdvanceHitArea=button()
            view.Portrait={ImageRUID='portrait'}; view.RightPortrait={ImageRUID='right'}
            view.LeftParticipant={Enable=false}; view.RightParticipant={Enable=false}
            view.BodyText={Text=''}
            view.HideParticipantSlots=function() end
            local recycler={SetTotalCount=function(self,count) self.count=count end}
            view.ChoiceRecyclerEntity={Enable=false, GetComponent=function(_,typename)
                assert(typename=='script.RecycleScrollView'); return recycler end}
            choiceRecycler=recycler
            view.GetBridge=function() return {} end
            view.CurrentScriptId='NODE_1'; view.PendingDialogId='INTRO'
            view.PendingRequestId=''; view.Choices={{choiceId='CHOICE_1'}}
            _GameRequestBridgeFeatureLogic={
                RequestStartDialog=function(_,bridge,id,request) table.insert(requests,request) end,
                RequestAdvanceDialog=function(_,bridge,id,choice,request)
                    table.insert(requests,{scriptId=id,choiceId=choice,requestId=request}) end,
                RequestCancelDialog=function() end}
            _UIMotionLogic={IsPlaying=function() return true end}
            _UIPresentationMotionLogic={Play=function() end}
            _UIScreenStateLogic={Navigate=function(_,action) table.insert(routes,action) end}
            _OnboardingPresentationGateLogic={}
            _PresentationCopyCatalogLogic={Text=function(_,key) return key end}
            _UIScreenRequestSessionLogic.OperationsPolicy={UI_REQUEST_TIMEOUT_SECONDS=10}
            waits=_UIRequestWaitLogic;waits:RegisterPolicyPort({enabled=function()return true end})
            function tick(dt)waits:Advance(dt);view:OnUpdate(dt)end
            _TimerService={ClearTimer=function() stopped=stopped+1 end}
            _UIPresentationEventBusLogic={
                DecodePresentationEnvelope=function(_,topic,action,raw) return envelope end,
                DecodeObject=function(_,raw) return payload end}
            function reply(ok,request,node)
                envelope={ok=ok,clientActionId=request}
                payload=node and {requestId=request,node=node} or nil
                view:OnRequestResult({Topic='REQUEST_RESULT',Action='AdvanceDialog',PayloadJson='fixture'})
            end
        """)

    def test_pending_next_and_choice_share_one_request_owner(self):
        self.lua.execute("""
            local view=_DungeonDialogUILogic
            view:Next(); local id=view.PendingRequestId
            view:Next(); view:Choose(1)
            assert(#requests==1 and view.PendingRequestId==id,
                'double input must not advance server state then replace its response owner')
        """)

    def test_start_waiting_cannot_be_closed_by_next(self):
        self.lua.execute("""
            local view=_DungeonDialogUILogic
            view:Open('INTRO'); local id=view.PendingRequestId; view:Next()
            assert(#requests==1 and #routes==0 and view.PendingRequestId==id)
        """)

    def test_invalid_choice_does_not_replace_pending_identity(self):
        self.lua.execute("""
            local view=_DungeonDialogUILogic
            view:Choose(99)
            assert(#requests==0 and view.PendingRequestId=='')
        """)

    def test_correlated_rejection_without_payload_closes(self):
        self.lua.execute("""
            local view=_DungeonDialogUILogic
            view:Next(); reply(false,view.PendingRequestId,nil)
            assert(#routes==1 and routes[1]=='CLOSE_OVERLAY' and view.PendingRequestId=='')
        """)

    def test_result_consumes_identity_before_render_and_ignores_duplicate(self):
        self.lua.execute("""
            local view=_DungeonDialogUILogic
            view.ApplyNode=function(self,node)
                assert(self.PendingRequestId=='', 'release request before rendering callbacks')
                self.CurrentScriptId=node.scriptId; table.insert(applied,node.scriptId)
            end
            view:Next(); local id=view.PendingRequestId
            reply(true,'old-response',{scriptId='STALE'})
            assert(view.PendingRequestId==id and #applied==0)
            reply(true,id,{scriptId='NODE_2'}); reply(true,id,{scriptId='NODE_2'})
            assert(#applied==1)
            view:Next(); assert(#requests==2 and requests[2].scriptId=='NODE_2')
        """)

    def test_begin_uses_native_recycler_component_lookup(self):
        self.lua.execute("""
            _DungeonDialogUILogic:OnBeginPlay()
            assert(type(choiceRecycler.onUpdateCell)=='function')
        """)

    def test_apply_node_uses_native_recycler_component_lookup(self):
        self.lua.execute("""
            local view=_DungeonDialogUILogic
            view.SpeakerText={Text=''}
            view.ResolveLocalized=function(_,key,text) return text or '' end
            view.StartTypewriter=function() end
            view.ApplySlotPortrait=function() end
            view.Portrait.Entity={}; view.AvatarPortrait={Entity={}}
            view.RightPortrait.Entity={}; view.RightAvatarPortrait={Entity={}}
            view:ApplyNode({scriptId='NODE_2',dialogId='INTRO',text='line',choiceJson=''})
            assert(choiceRecycler.count==0)
        """)

    def test_reopening_releases_the_previous_typewriter(self):
        self.lua.execute("""
            local view=_DungeonDialogUILogic
            view.TypewriterTimerId=7; view.IsTyping=true
            view:Open('INTRO')
            assert(stopped==1 and view.TypewriterTimerId==0 and not view.IsTyping)
        """)

    def test_end_releases_typing_and_pending_response_ownership(self):
        self.lua.execute("""
            local view=_DungeonDialogUILogic
            view.TypewriterTimerId=7; view.IsTyping=true; view.PendingRequestId='old'
            view:OnEndPlay()
            assert(stopped==1 and view.TypewriterTimerId==0 and not view.IsTyping)
            assert(view.PendingRequestId=='')
        """)

    def test_failed_typewriter_reservation_displays_the_complete_line(self):
        self.lua.execute("""
            _ClientDisplaySettingsLogic={IsReducedMotion=function() return false end}
            _UIPresentationRuleCatalogLogic={GetNumber=function() return 0.03 end}
            _TimerService.SetTimerRepeat=function() return 0 end
            local view=_DungeonDialogUILogic
            view:StartTypewriter('안녕 traveler')
            assert(not view.IsTyping and view.TypewriterTimerId==0)
            assert(view.BodyText.Text=='안녕 traveler' and view.VisibleCharacters==11)
        """)

    def test_lost_start_or_advance_exits_once_without_replaying_choice(self):
        self.lua.execute("""
            local view=_DungeonDialogUILogic
            view:Choose(1);local id=view.PendingRequestId
            tick(1.99);assert(view.PendingRequestId==id and #routes==0);tick(.01)
            assert(view.PendingRequestId=='' and #routes==1 and routes[1]=='CLOSE_OVERLAY')
            assert(#requests==1,'lost choice was replayed')
            reply(true,id,{scriptId='LATE'});assert(#applied==0)
            view:Open('OTHER');assert(view.PendingRequestId~='' and #requests==2)
            tick(2);assert(#routes==2 and view.PendingRequestId=='')
        """)

    def test_deadline_still_closes_when_automatic_recovery_is_off(self):
        self.lua.execute("""
            local view=_DungeonDialogUILogic
            waits:RegisterPolicyPort({enabled=function()return false end})
            view:Next();tick(2);tick(20)
            assert(#requests==1 and #routes==1 and view.PendingRequestId=='')
            assert(waits.Counters['Dialog_AdvanceDialog:VISUAL'].timedOut==1)
        """)

    def test_hard_deadline_retires_closed_dialog_observation_without_a_second_close_or_choice(self):
        self.lua.execute("""
            local view=_DungeonDialogUILogic
            waits:RegisterPolicyPort({enabled=function()return false end})
            view:Choose(1);local id=view.PendingRequestId;local owner=view._T.dialogWaitOwner
            tick(2)
            assert(view.PendingRequestId=='' and view._T.dialogWaitOwner==nil and not owner.active)
            assert(waits.Entries[id].closed and not waits.Entries[id].completed and #routes==1)
            tick(7.99);assert(waits.Entries[id]~=nil and not waits.Entries[id].hard)
            tick(.01);assert(waits.Entries[id]==nil and waits.Retired[id].hard and waits.Retired[id].closed)
            assert(waits.Counters['Dialog_AdvanceDialog:VISUAL'].timedOut==1)
            -- A visit already closed at two seconds is not a still-active ten-second denominator.
            assert(waits.Counters['Dialog_AdvanceDialog:HARD']==nil)
            reply(true,id,{scriptId='LATE'});tick(100)
            assert(#routes==1 and #requests==1 and view.PendingRequestId=='')
        """)

    def test_replaced_visit_cannot_be_closed_by_the_old_deadline(self):
        self.lua.execute("""
            local view=_DungeonDialogUILogic
            view:Open('FIRST');local old=view.PendingRequestId;tick(1)
            view:Open('SECOND');local current=view.PendingRequestId;tick(1)
            assert(#routes==0 and view.PendingRequestId==current)
            reply(true,old,{scriptId='OLD'});assert(view.PendingRequestId==current)
            tick(1);assert(#routes==1 and #requests==2)
        """)

    def test_unverified_optional_intro_cannot_block_tutorial_indefinitely(self):
        self.lua.execute("""
            local view=_DungeonDialogUILogic
            view.IntroPending=true;view.IntroReplay=true
            _UIScreenStateLogic.CurrentScreen='PRODUCT_HOME'
            _HeadquartersUILogic={CurrentScreen='HOME',RefreshFeatures=function()error('unbounded polling')end}
            _UITransitionStatusLogic={IsIdle=function()return true end}
            _FeatureClientLogic={Verified=false,IsEnabled=function()return false end}
            view:OnUpdate(1.99);assert(view.IntroPending)
            view:OnUpdate(.01);assert(not view.IntroPending and not _OnboardingPresentationGateLogic.DialogPending)
            view:OnUpdate(100);assert(#requests==0 and #routes==0)
        """)

    def test_failed_cancel_delivery_cannot_prevent_local_deadline_cleanup(self):
        self.lua.execute("""
            local view=_DungeonDialogUILogic
            _GameRequestBridgeFeatureLogic.RequestCancelDialog=function()error('transport unavailable')end
            view:Next();tick(2)
            assert(view.PendingRequestId=='' and #routes==1 and #requests==1)
        """)


if __name__ == "__main__":
    unittest.main()
