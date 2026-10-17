"""Starvation presentation (2026-10-15): faint black blinks at supply 0, a black rout blackout at exhaustion.

With no supply left the dungeon map blinks faintly black (eyelids drooping), a little deeper per starving
action but never dark. The supply-exhaustion rout blinks hard while a black rim closes in, sinks into full
black, and hands that frame to the shared black cover that routes the settlement receipt.
"""
import csv
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness

RULES = ROOT / 'RootDesk/MyDesk/Data/Catalogs/UIPresentationRuleData.csv'


class SupplyBlackoutRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        rules = {row['ruleId']: float(row['value']) for row in csv.DictReader(RULES.open(encoding='utf-8-sig'))}
        self.lua.globals()['RULE_VALUES'] = self.lua.table_from(rules)
        self.lua.execute('''
            function isvalid(e) return type(e)=='table' end
            Vector3=Vector3 or function(x,y,z) return {x=x,y=y,z=z} end
            Color=Color or function(r,g,b,a) return {r=r,g=g,b=b,a=a} end
            Environment={IsPublishedPlay=function() return true end}
            _UIPresentationRuleCatalogLogic={GetNumber=function(_,id) return (assert(RULE_VALUES[id],id)) end}
            reduced=false
            _ClientDisplaySettingsLogic={IsReducedMotion=function() return reduced end}
            _UIScreenStateLogic={CurrentScreen='MANUAL_DUNGEON',Navigate=function(_,a,p) navigated={a,p} end}
            busy={}
            _UtilLogic={RandomDouble=function() return 0.5 end}
            _UITransitionStatusLogic={SetBusy=function(_,k,v) busy[k]=v end}
            _UIViewportLayoutLogic={CoverScreen=function() end}
            _UILogic={SetSiblingIndex=function() end}
            coverOk=true
            _IllustratedLoadingLogic={BeginCoveredRoute=function(_,a,p,out,inn) covered={a,p,out,inn} return coverOk end}
        ''')
        self.h.load_class('SupplyBlackoutOverlayLogic')
        self.lua.execute('''
            local function node() return {Enable=false,
                SpriteGUIRendererComponent={Color=Color(0,0,0,0),RaycastTarget=false},
                UITransformComponent={UIScale=Vector3(1,1,1)}} end
            o=_SupplyBlackoutOverlayLogic
            o.Root=node(); o.Root.Parent={Enable=true,UITransformComponent={},Parent={Children={ToTable=function() return {} end}}}
            o.RootCanvas={GroupAlpha=0,BlocksRaycasts=false}
            o.Edge=node(); o.Shade=node()
            o:OnBeginPlay()
            function run(seconds,step)
                local peak=0
                for _=1,math.floor(seconds/step+0.5) do
                    o:OnUpdate(step)
                    peak=math.max(peak,o.Shade.SpriteGUIRendererComponent.Color.a)
                end
                return peak
            end
        ''')

    def test_starving_map_blinks_faintly_at_once_and_deepens_per_action(self):
        self.lua.execute('''
            o:ReportStarving(true,0)
            local first=run(0.6,0.02)
            assert(first>0.15 and first<=RULE_VALUES.SUPPLY_BLINK_PEAK_ALPHA+1e-6,'first blink at the moment food runs out '..first)
            assert(o.Mode=='' and o.Root.Enable==false,'the blink reopens fully')
            assert(o.RootCanvas.BlocksRaycasts==false and o.Shade.SpriteGUIRendererComponent.RaycastTarget==false)
            o:ReportStarving(true,9)
            local deep=run(12,0.02)
            local cap=RULE_VALUES.SUPPLY_BLINK_PEAK_ALPHA+RULE_VALUES.SUPPLY_BLINK_DEPTH_STEPS*RULE_VALUES.SUPPLY_BLINK_PEAK_STEP_ALPHA
            assert(deep>first and deep<=cap+1e-6 and cap<0.4,'faint blinks deepen but stay light '..deep)
        ''')

    def test_no_blink_with_food_off_the_map_or_with_reduced_motion(self):
        self.lua.execute('''
            o:ReportStarving(false,0); assert(run(8,0.05)==0)
            o:ReportStarving(true,0); _UIScreenStateLogic.CurrentScreen='NODE'; assert(run(8,0.05)==0)
            _UIScreenStateLogic.CurrentScreen='MANUAL_DUNGEON'; reduced=true; assert(run(8,0.05)==0)
            reduced=false; o:Clear('TEST'); assert(run(8,0.05)==0,'a cleared HUD session stops the blinks')
        ''')

    def test_rout_blackout_blinks_hard_closes_in_and_hands_black_to_the_cover(self):
        self.lua.execute('''
            local hooked=false
            assert(o:BeginBlackout('{"runId":"r"}',{covered=function() hooked=true end}))
            assert(busy.SUPPLY_BLACKOUT==true and o.RootCanvas.BlocksRaycasts==true)
            local seconds=RULE_VALUES.SUPPLY_BLACKOUT_SECONDS
            local peaks,last,rising={},0,true
            local t=0
            while o.Mode=='BLACKOUT' and t<seconds+3 do
                o:OnUpdate(0.02); t=t+0.02
                local a=o.Shade.SpriteGUIRendererComponent.Color.a
                if a<last and rising then table.insert(peaks,last) end
                rising=a>=last; last=a
                if t<seconds*0.5 then assert(a<0.9,'still seeing the map mid-way') end
            end
            assert(#peaks>=3,'three blinks before the fall into black, saw '..#peaks)
            assert(peaks[1]<peaks[2] and peaks[2]<peaks[3],'each blink is deeper')
            assert(covered[1]=='SHOW_MANUAL_SETTLEMENT' and covered[2]=='{"runId":"r"}' and covered[3]==0)
            assert(hooked and o.Mode=='' and o.Root.Enable==false and busy.SUPPLY_BLACKOUT==false)
            assert(navigated==nil)
        ''')

    def test_hud_clear_cannot_cut_the_rout_and_a_refused_cover_still_routes(self):
        self.lua.execute('''
            coverOk=false
            assert(o:BeginBlackout('p',nil))
            o:Clear('RESET_SESSION')
            assert(o.Mode=='BLACKOUT')
            run(RULE_VALUES.SUPPLY_BLACKOUT_SECONDS+1,0.05)
            assert(navigated[1]=='SHOW_MANUAL_SETTLEMENT' and navigated[2]=='p')
            assert(o.Mode=='' and o:BeginBlackout('p',nil)==true,'a finished blackout can start again')
        ''')

    def test_settlement_routes_through_the_blackout_only_for_a_starvation_rout(self):
        self.lua.execute('''
            calls={}
            _ManualCombatOutcomePresenterLogic={DeferSettlement=function() return false end}
            _NoticePopupLogic={ShowNotice=function() end}
            ctx={ScreenRoot={Enable=true},ClearPollTimer=function() end,SetSessionActive=function() end,
                GetRun=function() return {} end,GetManual=function() return {} end}
            began=nil
            _SupplyBlackoutOverlayLogic={BeginBlackout=function(_,p,h) began={p,h} return true end}
            navigated=nil
        ''')
        self.h.load_class('ManualExplorationMapGraphRequestPresenterLogic', {'SupportApplySettlement'})
        self.lua.execute('''
            local p=_ManualExplorationMapGraphRequestPresenterLogic
            p:SupportApplySettlement(ctx,{supplyRout=true,payloadJson='pay'})
            assert(began[1]=='pay' and ctx.ScreenRoot.Enable==true and navigated==nil,'map stays until black')
            began[2].covered(); assert(ctx.ScreenRoot.Enable==false)
            ctx.ScreenRoot.Enable=true; began=nil
            p:SupportApplySettlement(ctx,{supplyRout=false,payloadJson='pay'})
            -- 2026-10-16: an ordinary settlement keeps the map until SHOW_MANUAL_SETTLEMENT's own black cover is down.
            assert(began==nil and navigated[1]=='SHOW_MANUAL_SETTLEMENT' and ctx.ScreenRoot.Enable==true)
        ''')

    def test_view_policy_flags_only_the_supply_exhaustion_cause(self):
        source = (ROOT / 'RootDesk/MyDesk/Exploration/Presentation/ManualExplorationRequestViewPolicyLogic.mlua').read_text(encoding='utf-8-sig')
        self.assertIn('plan.supplyRout = result.run ~= nil and result.run.injuryCause == "SUPPLY_EXHAUSTION"', source)


if __name__ == '__main__':
    unittest.main()
