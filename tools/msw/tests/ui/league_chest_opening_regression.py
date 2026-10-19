"""League reward chest opening (2026-10-11): production presenter + chest view with host UI ports.

Pins the timing contract the user asked for: chests open left to right, the three chests open one after
another, each slot is revealed only when its chest bursts, and the acquired-items overlay appears exactly once,
only after every chest is open plus LEAGUE_CHEST_REWARD_DELAY_SECONDS. Closing mid-opening must still deliver
the overlay, and a close-and-pick skips the opening but keeps the same authored delay.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness, method_bodies

RULES = {
    'LEAGUE_CHEST_ANTICIPATION_SECONDS': 0.75,
    'LEAGUE_CHEST_OPEN_STAGGER_SECONDS': 0.6,
    'LEAGUE_CHEST_BURST_SECONDS': 0.5,
    'LEAGUE_CHEST_SHAKE_DEGREES': 8,
    'LEAGUE_CHEST_PICKED_GLOW_ALPHA': 0.55,
    'LEAGUE_CHEST_REWARD_DELAY_SECONDS': 2,
    'LEAGUE_CHEST_FOCUS_SECONDS': 0.45,
}


class LeagueChestOpeningTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('UIRequestWaitLogic')
        self.h.load_class('LeagueChestOpeningPresenterLogic')
        self.h.load_class('LeagueMatchSettlementUILogic')
        source = (ROOT / 'RootDesk/MyDesk/League/UI/LeagueMatchSettlementUILogic.mlua').read_text(encoding='utf-8-sig')
        source = source.replace('handler OnRewardChestResult(', 'method void OnRewardChestResult(')
        _, _, body = next(row for row in method_bodies(source) if row[0] == 'OnRewardChestResult')
        self.h.lua.globals()._LeagueMatchSettlementUILogic.OnRewardChestResult = self.h.lua.eval(
            'function(self,event)\n' + body + '\nend')
        rules = ','.join(f"{key}={value}" for key, value in RULES.items())
        self.h.lua.execute('RULES={' + rules + '}')
        self.h.lua.execute(r'''
            isvalid=function(v)return type(v)=='table' and v.destroyed~=true end
            log=function()end;log_warning=function()end
            ButtonClickEvent={}
            Color=function(r,g,b,a)return {r=r,g=g,b=b,a=a}end
            Vector2=function(x,y)return {x=x,y=y}end
            Vector3=setmetatable({one={x=1,y=1,z=1}},{__call=function(_,x,y,z)return {x=x,y=y,z=z}end})
            function uiEntity()
                local children={}
                return {Enable=true,ButtonComponent={Enable=true},TextGUIRendererComponent={Text=''},
                    SpriteGUIRendererComponent={Color=Color(1,1,1,0)},
                    UITransformComponent={anchoredPosition=Vector2(0,40),UIScale=Vector3(1,1,1),UIRotation=Vector3(0,0,0)},
                    UIBasicParticleComponent={Play=function(self)self.played=(self.played or 0)+1 end},
                    GetChildByName=function(_,name)
                        children[name]=children[name] or uiEntity()
                        return children[name]
                    end}
            end
            DataRef=function(value)return value end
            paths={}
            _EntityService={GetEntityByPath=function(_,p)paths[p]=paths[p] or uiEntity();return paths[p] end}
            _PresentationCopyCatalogLogic={Text=function(_,key)return key end}
            _UtilLogic={NewGuid=function()guid=(guid or 0)+1;return tostring(guid)end}
            _TimerService={SetTimerOnce=function()return 1 end,ClearTimer=function()end}
            _UserService={LocalPlayer={GetComponent=function()return {} end}}
            sent={}
            _GameRequestBridgeLeagueLogic={RequestPickLeagueRewardChest=function(_,b,id,slot,action)
                table.insert(sent,{id=id,slot=slot,action=action})end}
            advanced=0
            _LeagueSettlementFlowLogic={ReplaceSettlement=function()end,
                OnStage1NextClicked=function()advanced=advanced+1 end}
            _UIPresentationRuleCatalogLogic={GetNumber=function(_,id)local v=RULES[id];assert(v,id);return v end}
            reduced=false
            _ClientDisplaySettingsLogic={IsReducedMotion=function()return reduced end}
            cues={}
            _AudioCueLogic={Play=function(_,cue)table.insert(cues,cue)end}
            _UIMotionRunnerSupportLogic={Ease=function(_,kind,t)return t end}
            -- No authored popup fade keeps the close path synchronous here (fade: league_chest_close_regression.py).
            _UIMotionLogic={Show=function(_,e)e.Enable=true end,Play=function()end,Cancel=function()end}
            _UIMotionPresetCatalogLogic={Resolve=function()return nil end}
            shown={};delayed={}
            _RewardAcquireOverlayLogic={
                Show=function(_,rows,source)table.insert(shown,{rows=rows,source=source})end,
                ShowDelayed=function(_,rows,source,seconds)table.insert(delayed,{rows=rows,source=source,seconds=seconds})end}
            presenter=_LeagueChestOpeningPresenterLogic
            view=_LeagueMatchSettlementUILogic
            view.ChestPopup=uiEntity();view.ChestConfirmButton=uiEntity()
            view.ChestButtons={uiEntity(),uiEntity(),uiEntity()}
            for slot,card in ipairs(view.ChestButtons) do card.UITransformComponent.anchoredPosition=Vector2((slot-2)*370,10) end
            view.CachedSettlement={settlementId='settlement-A',available=true,
                rewardChest={available=true,count=3,picked=false}}
            view.PendingChestActionId='';view.ChestTimerId=0;view.CloseChestAfterPick=false
            function result(action)
                local settlement={settlementId='settlement-A',available=true,
                    rewardChest={available=true,count=3,picked=true,pickedSlot=2,slots={
                        {slot=1,itemId='gold',amount=30000,iconRuid='gold-icon',picked=false},
                        {slot=2,itemId='expedition_token',amount=100,iconRuid='token-icon',picked=true},
                        {slot=3,itemId='dimension_crystal_fragment',amount=10,iconRuid='fragment-icon',picked=false}}}}
                _UIPresentationEventBusLogic={DecodePresentationEnvelope=function()
                    return {clientActionId=action,ok=true,code='OK',payloadJson='result'}end,
                    DecodeObject=function()return {league={settlement=settlement}}end}
                view:OnRewardChestResult({Topic='REQUEST_RESULT',Action='PickLeagueRewardChest',PayloadJson='envelope'})
            end
            function step(seconds)
                local frames=math.floor(seconds/0.05+0.5)
                for _=1,frames do presenter:OnUpdate(0.05) end
            end
            function opened(slot)return view:ChestChild(slot,'OpenIcon').Enable end
        ''')

    def test_left_to_right_then_hold_then_focus_before_overlay(self):
        self.h.lua.execute(r'''
            view:RenderRewardChest(view.CachedSettlement.rewardChest)
            view:OnChestClicked(2);result(sent[1].action)
            assert(presenter:IsRunning() and #shown==0 and #delayed==0)
            for slot=1,3 do
                assert(not opened(slot) and view:ChestChild(slot,'ClosedIcon').Enable)
                assert(view:ChestChild(slot,'AmountText').TextGUIRendererComponent.Text=='')
            end
            step(0.8)
            assert(opened(1) and not opened(2) and not opened(3) and cues[1]=='RECRUIT_BURST')
            step(0.6)
            assert(opened(2) and not opened(3) and cues[2]=='UI_REWARD_FANFARE')
            assert(view:ChestChild(2,'AmountText').TextGUIRendererComponent.Text=='expedition_token 100')
            step(0.6)
            assert(opened(3) and #shown==0)
            step(1.9)
            for slot=1,3 do assert(view.ChestButtons[slot].Enable) end
            assert(#shown==0)
            step(0.1)
            assert(not view.ChestButtons[1].Enable and view.ChestButtons[2].Enable and not view.ChestButtons[3].Enable)
            view:RenderRewardChest(view.CachedSettlement.rewardChest)
            assert(not view.ChestButtons[1].Enable and not view.ChestButtons[3].Enable)
            assert(#shown==0)
            step(0.5)
            assert(#shown==1 and shown[1].source=='LEAGUE_CHEST' and shown[1].rows[1].itemId=='expedition_token')
            for slot=1,3 do assert(view:ChestChild(slot,'StateText').TextGUIRendererComponent.Text=='') end
            assert(_EntityService:GetEntityByPath(view.ChestPopupPath..'/Panel/StatusText').TextGUIRendererComponent.Text=='')
            step(2);assert(#shown==1 and #delayed==0)
            view:OnChestConfirmClicked()
            assert(#shown==1 and advanced==1 and not presenter:IsRunning() and not view.ChestPopup.Enable)
        ''')

    def test_side_cards_slide_and_cancel_restores_authored_positions(self):
        for picked in (1,3):
            with self.subTest(picked=picked):
                self.h.lua.globals().pickedSlot=picked
                self.h.lua.execute(r'''
                    local cards={}
                    for slot=1,3 do table.insert(cards,{slot=slot,picked=slot==pickedSlot,
                        entity=view.ChestButtons[slot],closed=view:ChestChild(slot,'ClosedIcon'),
                        open=view:ChestChild(slot,'OpenIcon')}) end
                    local calls=0
                    presenter:Begin(cards,{onAllOpened=function()
                        assert(view.ChestButtons[pickedSlot].UITransformComponent.anchoredPosition.x==0)
                        calls=calls+1
                    end})
                    step(4.1)
                    local x=view.ChestButtons[pickedSlot].UITransformComponent.anchoredPosition.x
                    assert(math.abs(x)>0 and math.abs(x)<370 and calls==0)
                    step(0.4);assert(calls==1)
                    presenter:Cancel()
                    for slot=1,3 do
                        assert(view.ChestButtons[slot].Enable)
                        assert(view.ChestButtons[slot].UITransformComponent.anchoredPosition.x==(slot-2)*370)
                    end
                ''')

    def test_close_during_opening_finishes_and_delivers_overlay_once(self):
        self.h.lua.execute(r'''
            view:OnChestClicked(2);result(sent[1].action)
            step(0.8);assert(opened(1) and not opened(3) and #shown==0)
            view:OnChestConfirmClicked()
            assert(#shown==1 and advanced==1 and opened(1) and opened(3) and not presenter:IsRunning())
            step(3);assert(#shown==1)
        ''')

    def test_reduced_motion_opens_all_at_once_but_keeps_reward_hold(self):
        self.h.lua.execute(r'''
            reduced=true
            view:OnChestClicked(2);result(sent[1].action)
            assert(opened(1) and opened(2) and opened(3) and #shown==0)
            step(1.95);assert(#shown==0)
            step(0.1);assert(#shown==1)
        ''')

    def test_close_and_pick_skips_opening_with_authored_delay(self):
        self.h.lua.execute(r'''
            view:OnChestConfirmClicked()
            result(sent[1].action)
            assert(not presenter:IsRunning() and #shown==0 and #delayed==1)
            assert(delayed[1].seconds==RULES.LEAGUE_CHEST_REWARD_DELAY_SECONDS and delayed[1].rows[1].itemId=='expedition_token')
            assert(advanced==1 and not view.ChestPopup.Enable)
        ''')

    def test_picked_chest_keeps_resting_glow_after_finish(self):
        self.h.lua.execute(r'''
            view:OnChestClicked(2);result(sent[1].action)
            presenter:Finish()
            view:RenderRewardChest(view.CachedSettlement.rewardChest)
            assert(view:ChestChild(2,'Glow').SpriteGUIRendererComponent.Color.a==RULES.LEAGUE_CHEST_PICKED_GLOW_ALPHA)
            assert(view:ChestChild(1,'Glow').SpriteGUIRendererComponent.Color.a==0)
            assert(view:ChestChild(2,'Flash').SpriteGUIRendererComponent.Color.a==0)
            assert(view:ChestChild(2,'PickedHighlight').Enable and not view:ChestChild(1,'PickedHighlight').Enable)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
