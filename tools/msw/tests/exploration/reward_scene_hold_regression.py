"""An immediate reward over a live activity scene keeps that scene and shows a compact popup (2026-10-14).

Mining used to tear the scene down and hide the manual screen as soon as its reward popup opened, so the
player saw a large receipt over an empty backdrop. The scene now stays behind the popup until confirm,
RESUME_MANUAL releases it, and the immediate receipt sizes its window to its reward rows.
"""
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class RewardSceneHoldRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.lua.execute('''
            function isvalid(e) return type(e)=='table' end
            calls={}
            temp={}
            context={ScreenRoot={Enable=true},ActivityRoot={Enable=true},
                GetTemp=function() return temp end,
                GetRequestPhase=function() return 'MINIGAME_COMPLETE' end,
                GetActiveActivity=function() return {} end,GetPlayerParty=function() return {} end,
                ResetTransientPresentation=function(reason) table.insert(calls,'RESET:'..reason) temp.RewardHeldScene=nil end,
                SetPendingRivalOrigins=function() end,GetPendingRivalOrigins=function() return nil end,
                Render=function() table.insert(calls,'RENDER') end,AnimateRivalMarkers=function() end,
                SetRequestPhase=function() end,SetPendingRequestId=function() end,SetRequestDeadline=function() end,
                SetRunInteractionEnabled=function() end}
            plan={action='REWARD_SUMMARY',rewardSummary={rows={}},clearPendingCommand=true}
            _ManualExplorationRequestViewPolicyLogic={PlanCommandPresentation=function() return plan end,
                GetPendingCommand=function() return 'MINIGAME_COMPLETE' end}
            _ManualCombatOutcomePresenterLogic={StageCommand=function() end}
            _ManualRewardSummaryHandoffLogic={DispatchImmediate=function() return true end}
            _BattleTransitionOverlayLogic={IsIntroActive=function() return false end,Abort=function() end}
            _ExpeditionPresentationSinkLogic={ReleaseCombatPresentation=function() end}
            _UIScreenStateLogic={ManualRewardUnderlay=true,Navigate=function() end}
        ''')
        self.h.load_class('ManualExplorationMapGraphRequestPresenterLogic', {'SupportPresentCommandResult'})
        self.lua.execute('_ManualExplorationMapGraphRequestPresenterLogic.GetContext=function() return context end')

    def present(self):
        self.lua.execute("_ManualExplorationMapGraphRequestPresenterLogic:SupportPresentCommandResult('default', {}, '{}')")

    def test_reward_over_activity_keeps_the_scene_on_screen(self):
        self.present()
        self.lua.execute('''
            assert(temp.RewardHeldScene==true)
            assert(context.ScreenRoot.Enable==true and context.ActivityRoot.Enable==true)
            assert(#calls==0,'the scene must not be torn down while the popup is up')
        ''')

    def test_reward_without_a_scene_or_underlay_keeps_the_old_teardown(self):
        self.lua.execute('context.ActivityRoot.Enable=false')
        self.present()
        self.lua.execute('''
            assert(temp.RewardHeldScene==nil and calls[1]=='RESET:COMMAND_REWARD_SUMMARY')
            assert(context.ScreenRoot.Enable==false)
        ''')
        self.lua.execute('calls={};context.ActivityRoot.Enable=true;context.ScreenRoot.Enable=true;_UIScreenStateLogic.ManualRewardUnderlay=false')
        self.present()
        self.lua.execute('assert(temp.RewardHeldScene==nil and calls[1]=="RESET:COMMAND_REWARD_SUMMARY")')

    def test_resume_releases_the_held_scene_before_the_map_renders(self):
        self.h.load_class('ManualExplorationMapGraphPresenterLogic', {'SupportResumeAfterReplay'})
        self.lua.execute('''
            temp.RewardHeldScene=true
            local window={Enable=false}
            local view=setmetatable({GetSessionActive=function() return true end,
                GetRun=function() return {runId='r',state='ACTIVE_WAITING_INPUT'} end,
                GetManual=function() return {turn=1} end,GetMapWindow=function() return window end,
                GetScreenRoot=function() return context.ScreenRoot end,GetPlayerParty=function() return {} end,
                PresentPendingActivityIfNeeded=function() end},{__index=context})
            _ManualExplorationMapGraphPresenterLogic.GetContext=function() return view end
            _LiveAutoExplorationHandoffLogic={HasLiveJob=function() return false end}
            _ManualCombatOutcomePresenterLogic.DeferSettlement=function() return false end
            _ManualExplorationMapGraphPresenterLogic:SupportResumeAfterReplay('default')
            assert(calls[1]=='RESET:REWARD_SCENE_RELEASED' and calls[2]=='RENDER')
            assert(temp.RewardHeldScene==nil and window.Enable==true)
        ''')

    def test_immediate_receipt_window_fits_its_rows_and_settlement_restores_it(self):
        self.h.load_class('RewardSummaryUILogic', {'ApplyReceiptLayout'})
        self.lua.execute('''
            Vector2=Vector2 or function(x,y) return {x=x,y=y} end
            Color=Color or function(r,g,b,a) return {r=r,g=g,b=b,a=a} end
            local function node(w,h,y) return {UITransformComponent={RectSize=Vector2(w,h),anchoredPosition=Vector2(0,y or 0)}} end
            local window=node(760,840); local well=node(670,360,-152); local viewport=node(650,340,-162)
            local dim={SpriteGUIRendererComponent={Color=Color(0.03,0.07,0.13,0.72)}}
            window.GetChildByName=function(_,name) return name=='ListWell' and well or (name=='ScrollViewport' and viewport or nil) end
            local r=_RewardSummaryUILogic
            r.RewardWindow=window
            r.ScreenRoot={GetChildByName=function(_,name) return name=='Dim' and dim or nil end}
            local seen={}
            r.RewardRecyclerEntity=node(620,340)
            r.RewardRecyclerEntity.RecycleScrollView={CrossAxisItemCount=6,ViewPort={},
                Item=node(94,94),Spacing=Vector2(8,8),Padding={x=15,y=12,z=15,w=12},
                SetViewportRectSize=function(_,size) seen.content=size end}
            r.ConfirmButton={Entity=node(280,88,52)}
            r:ApplyReceiptLayout(false,0)
            r:ApplyReceiptLayout(true,4)
            -- one row of 94 cells plus 12 top/bottom padding: the mask must not clip the cells
            assert(viewport.UITransformComponent.RectSize.y==118 and well.UITransformComponent.RectSize.y==138)
            assert(window.UITransformComponent.RectSize.y==152+138+52+88+r.CompactFooterGap)
            assert(seen.content.y==118 and seen.content.x==620)
            assert(math.abs(dim.SpriteGUIRendererComponent.Color.a-r.ImmediateDimAlpha)<1e-6)
            r:ApplyReceiptLayout(true,13)
            assert(viewport.UITransformComponent.RectSize.y==322)
            r:ApplyReceiptLayout(true,30)
            assert(viewport.UITransformComponent.RectSize.y==340,'long hauls keep the scrolling list height')
            r:ApplyReceiptLayout(false,0)
            assert(window.UITransformComponent.RectSize.y==840 and viewport.UITransformComponent.RectSize.y==340)
            assert(well.UITransformComponent.RectSize.y==360 and math.abs(dim.SpriteGUIRendererComponent.Color.a-0.72)<1e-6)
        ''')


if __name__ == '__main__':
    unittest.main()
