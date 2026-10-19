"""Starvation presentation (2026-10-15): faint black blinks at supply 0, a black rout blackout at exhaustion.

With no supply left the dungeon map blinks faintly black (eyelids drooping), a little deeper per starving
action but never dark. The supply-exhaustion rout dims the whole view, narrows it to the screen centre
(tunnel vision, 2026-10-18), sinks into full black, and hands that frame to the shared black cover that routes
the settlement receipt. The same overlay covers the escape settlement wait (2026-10-18).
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
            Vector2=Vector2 or function(x,y) return {x=x,y=y} end
            _UIViewportLayoutLogic={CoverScreen=function() end}
            raised=0
            _UILogic={SetSiblingIndex=function() raised=raised+1 end}
            _PresentationCopyCatalogLogic={Text=function(_,k) return 'T:'..k end}
            coverOk=true; coverActive=false; coverRevealing=false
            _IllustratedLoadingLogic={BeginCoveredRoute=function(_,a,p,out,inn) covered={a,p,out,inn} return coverOk end,
                IsCoveredRouteActive=function() return coverActive end,
                IsCoveredRevealing=function() return coverRevealing end}
        ''')
        self.h.load_class('SupplyBlackoutOverlayLogic')
        self.lua.execute('''
            local function node() return {Enable=false,
                SpriteGUIRendererComponent={Color=Color(0,0,0,0),RaycastTarget=false},
                UITransformComponent={UIScale=Vector3(1,1,1)}} end
            o=_SupplyBlackoutOverlayLogic
            o.Root=node(); o.Root.Parent={Enable=true,UITransformComponent={},Parent={Children={ToTable=function() return {} end}},
                Children={ToTable=function() return {1,2} end}}
            o.Root.UITransformComponent.RectSize=Vector2(2048,1208)
            o.RootCanvas={GroupAlpha=0,BlocksRaycasts=false}
            o.Edge=node(); o.Shade=node(); o.Iris=node(); o.Iris.UITransformComponent.RectSize=Vector2(0,0)
            o.Caption={Entity={Enable=false},Text='',FontColor=Color(1,0.95,0.84,1)}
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
            local first=run(1.3,0.02)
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

    def test_rout_dims_the_view_then_narrows_to_the_centre_and_hands_black_to_the_cover(self):
        self.lua.execute('''
            local hooked=false
            assert(o:BeginBlackout('{"runId":"r"}',{covered=function() hooked=true end}))
            assert(busy.SUPPLY_BLACKOUT==true and o.RootCanvas.BlocksRaycasts==true)
            local seconds=RULE_VALUES.SUPPLY_BLACKOUT_SECONDS
            local dimEnd=RULE_VALUES.SUPPLY_BLACKOUT_DIM_SHARE*seconds
            local fallStart=(1-RULE_VALUES.SUPPLY_BLACKOUT_FALL_SHARE)*seconds
            local last,lastSide=0,math.huge
            local t=0
            local irisDuringDim,sideAtFall=false,nil
            while o.Mode=='BLACKOUT' and t<seconds+3 do
                o:OnUpdate(0.02); t=t+0.02
                local a=o.Shade.SpriteGUIRendererComponent.Color.a
                assert(o.Mode~='BLACKOUT' or a>=last-1e-9,'the veil never lightens '..t)
                last=a
                if t<dimEnd-0.02 then
                    if o.Iris.Enable then irisDuringDim=true end
                elseif t>dimEnd+0.05 and t<fallStart then
                    assert(math.abs(a-RULE_VALUES.SUPPLY_BLACKOUT_DIM_ALPHA)<1e-6,'the centre holds the dim level while the tunnel closes')
                    assert(o.Iris.Enable and o.Iris.SpriteGUIRendererComponent.Color.a==1)
                    local side=o.Iris.UITransformComponent.RectSize.x
                    assert(side<=lastSide+1e-6,'the tunnel only closes'); lastSide=side
                elseif t>fallStart+0.05 and sideAtFall==nil then
                    sideAtFall=o.Iris.UITransformComponent.RectSize.x
                end
            end
            assert(not irisDuringDim,'the whole view dims first, before any tunnel')
            local halfDiagonal=math.sqrt(2048*2048+1208*1208)/2
            assert(sideAtFall>=2*halfDiagonal-1e-6,'the closed mask still covers every corner '..sideAtFall)
            local clear=sideAtFall*o.IrisInnerShare
            assert(clear<halfDiagonal*0.3,'only a small centre circle stays clear '..clear)
            assert(covered[1]=='SHOW_MANUAL_SETTLEMENT' and covered[2]=='{"runId":"r"}' and covered[3]==0)
            assert(hooked and o.Mode=='' and o.Root.Enable==false and busy.SUPPLY_BLACKOUT==false and o.Iris.Enable==false)
            assert(navigated==nil)
        ''')

    def test_escape_wait_darkens_with_caption_and_stays_until_the_settlement_cover_reveals(self):
        self.lua.execute('''
            inflight=true
            assert(o:BeginEscapeWait({pending=function() return inflight end}))
            assert(o.RootCanvas.BlocksRaycasts==true and o:IsEscapeWaitActive())
            run(RULE_VALUES.ESCAPE_WAIT_FADE_SECONDS+0.5,0.02)
            assert(o.Shade.SpriteGUIRendererComponent.Color.a>0.999,'black once the fade is done')
            assert(o.Caption.Entity.Enable and string.find(o.Caption.Text,'T:ui.manual.escape_wait',1,true)==1)
            run(5,0.05)
            assert(o.Mode=='ESCAPE','a slow server keeps the wait up')
            -- The answer routes the settlement: the cover drops beneath and the caption stays above it.
            inflight=false
            o:HandleEscapeNavigation('SHOW_MANUAL_SETTLEMENT')
            coverActive=true
            local before=raised
            run(2,0.05)
            assert(o.Mode=='ESCAPE' and raised>before,'held above the settlement cover until it reveals')
            coverRevealing=true
            o:OnUpdate(0.02)
            assert(o.Mode=='' and o.Root.Enable==false and o.Caption.Entity.Enable==false)
            coverActive=false; coverRevealing=false
        ''')

    def test_run_end_kind_reads_the_report_exit_code_of_manual_and_auto_payloads(self):
        # 2026-10-18: live auto, league auto and auto replay reach settlement without a manual press, so the
        # ending is told from the settlement payload's report.
        self.lua.execute('''
            assert(o:RunEndKind('{"report":{"summary":{"exitCode":"SUPPLY_EXHAUSTION"}}}')=='ROUT')
            assert(o:RunEndKind('{"job":{"result":{"report":{"summary":{"exitCode":"FORMAL_PORT"}}}}}')=='ESCAPE')
            assert(o:RunEndKind('{"job":{"result":{"report":{"summary":{"exitCode":"CENTRAL_GATE"}}}}}')=='ESCAPE')
            assert(o:RunEndKind('{"job":{"result":{"report":{"summary":{"exitCode":"BOSS_DIRECT_EXIT"}}}}}')=='')
            assert(o:RunEndKind('{"job":{}}')=='' and o:RunEndKind('')=='' and o:RunEndKind('not json')=='')
        ''')

    def test_result_rout_plays_the_blackout_and_hands_over_to_the_auto_settlement(self):
        self.lua.execute('''
            local payload='{"job":{"result":{"report":{"summary":{"exitCode":"SUPPLY_EXHAUSTION"}}}},"league":{"x":1}}'
            local hidden=false
            assert(o:PresentRunEnd('SHOW_AUTO_SETTLEMENT',payload,{covered=function() hidden=true end,
                route=function() error('a rout hands over through the cover') end}))
            assert(o:IsBlackoutActive() and busy.SUPPLY_BLACKOUT==true)
            run(RULE_VALUES.SUPPLY_BLACKOUT_SECONDS+RULE_VALUES.SUPPLY_BLACKOUT_HOLD_SECONDS+0.2,0.02)
            assert(covered[1]=='SHOW_AUTO_SETTLEMENT' and covered[2]==payload and hidden and o.Mode=='')
            assert(o.RouteAction=='SHOW_MANUAL_SETTLEMENT','the default manual hand-over is restored')
        ''')

    def test_result_escape_holds_the_leaving_caption_then_runs_the_callers_route(self):
        self.lua.execute('''
            local payload='{"job":{"result":{"report":{"summary":{"exitCode":"FORMAL_PORT"}}}}}'
            local routed=0
            assert(o:PresentRunEnd('SHOW_AUTO_SETTLEMENT',payload,{route=function() routed=routed+1
                o:HandleEscapeNavigation('SHOW_AUTO_SETTLEMENT') end}))
            assert(o:IsEscapeWaitActive())
            local hold=RULE_VALUES.ESCAPE_RESULT_HOLD_SECONDS
            run(hold-0.1,0.02)
            assert(routed==0 and o.Mode=='ESCAPE' and o.Caption.Entity.Enable,'the caption holds before the settlement')
            run(0.2,0.02)
            assert(routed==1 and o.EscapeRouted,'the route runs once after the hold')
            coverActive=true; run(0.5,0.05); assert(o.Mode=='ESCAPE')
            coverRevealing=true; o:OnUpdate(0.02)
            assert(o.Mode=='' and routed==1)
            coverActive=false; coverRevealing=false
        ''')

    def test_plain_endings_and_a_running_manual_presentation_route_at_once(self):
        self.lua.execute('''
            local hooks={route=function() end,covered=function() end}
            assert(not o:PresentRunEnd('SHOW_AUTO_SETTLEMENT','{"job":{"result":{"report":{"summary":{"exitCode":"ROUTED"}}}}}',hooks))
            assert(o.Mode=='')
            -- A manual escape press already darkened the screen: its own wait carries the settlement.
            assert(o:BeginEscapeWait({pending=function() return true end}))
            assert(not o:PresentRunEnd('SHOW_MANUAL_SETTLEMENT','{"report":{"summary":{"exitCode":"FORMAL_PORT"}}}',hooks))
            assert(o.EscapeDeferredRoute==nil)
        ''')

    def test_escape_wait_lets_go_when_the_escape_does_not_settle(self):
        self.lua.execute('''
            inflight=true
            assert(o:BeginEscapeWait({pending=function() return inflight end}))
            run(1,0.05)
            inflight=false
            run(RULE_VALUES.ESCAPE_WAIT_IDLE_GRACE_SECONDS+RULE_VALUES.ESCAPE_WAIT_CANCEL_FADE_SECONDS+0.2,0.02)
            assert(o.Mode=='' and o.Root.Enable==false,'a rejected escape fades back to the map')
            assert(o:BeginEscapeWait({pending=function() return true end}))
            o:HandleEscapeNavigation('RESUME_MANUAL')
            assert(o.RootCanvas.BlocksRaycasts==false,'another route stops blocking input at once')
            run(RULE_VALUES.ESCAPE_WAIT_CANCEL_FADE_SECONDS+0.1,0.02)
            assert(o.Mode=='')
            assert(o:BeginEscapeWait({pending=function() return true end}))
            run(RULE_VALUES.ESCAPE_WAIT_TIMEOUT_SECONDS+RULE_VALUES.ESCAPE_WAIT_CANCEL_FADE_SECONDS+0.5,0.1)
            assert(o.Mode=='','the wait never strands the player behind black')
        ''')

    def test_escape_press_starts_the_wait_only_for_escape_commands(self):
        source = (ROOT / 'RootDesk/MyDesk/Exploration/UI/ManualExplorationRequestPollSupportLogic.mlua').read_text(encoding='utf-8-sig')
        self.assertIn('if command == "OPEN_REST_PORTS" or command == "USE_CENTRAL_GATE" then', source)
        self.assertIn('_SupplyBlackoutOverlayLogic:BeginEscapeWait({ pending = function() return c.GetPendingRequestId() ~= "" end })', source)

    def test_predicted_rout_starts_at_the_press_holds_black_and_hands_over_on_confirmation(self):
        # 2026-10-18: the routing move's answer arrives only after the server settled the run (about 5 s).
        self.lua.execute('''
            inflight=true
            assert(o:BeginPredictedBlackout({pending=function() return inflight end}))
            assert(busy.SUPPLY_BLACKOUT==nil,'a prediction owns no transition before the result')
            assert(o.RootCanvas.BlocksRaycasts==true)
            run(RULE_VALUES.SUPPLY_BLACKOUT_SECONDS+RULE_VALUES.SUPPLY_BLACKOUT_HOLD_SECONDS+2,0.05)
            assert(o.Mode=='BLACKOUT' and o:IsScreenBlack() and covered==nil,'full black holds while the server settles')
            -- The result is presented: the request phase releases and the settlement confirms in the same call.
            inflight=false
            local hooked=false
            assert(o:BeginBlackout('pay',{covered=function() hooked=true end}))
            assert(busy.SUPPLY_BLACKOUT==true)
            o:OnUpdate(0.02)
            assert(covered[1]=='SHOW_MANUAL_SETTLEMENT' and covered[2]=='pay' and hooked)
            assert(o.Mode=='' and busy.SUPPLY_BLACKOUT==false)
        ''')

    def test_an_early_confirmation_keeps_the_full_timeline(self):
        self.lua.execute('''
            inflight=true
            assert(o:BeginPredictedBlackout({pending=function() return inflight end}))
            run(0.5,0.05)
            inflight=false
            assert(o:BeginBlackout('pay',nil))
            run(RULE_VALUES.SUPPLY_BLACKOUT_SECONDS-1,0.05)
            assert(o.Mode=='BLACKOUT' and covered==nil,'a fast server never cuts the tunnel short')
            run(RULE_VALUES.SUPPLY_BLACKOUT_HOLD_SECONDS+1,0.05)
            assert(covered[2]=='pay' and o.Mode=='')
        ''')

    def test_a_missed_prediction_opens_the_view_back(self):
        self.lua.execute('''
            inflight=true
            assert(o:BeginPredictedBlackout({pending=function() return inflight end}))
            run(2,0.05)
            assert(o.Iris.Enable,'the tunnel had started closing')
            inflight=false
            run(RULE_VALUES.SUPPLY_ROUT_PREDICT_GRACE_SECONDS+0.1,0.02)
            assert(o.RootCanvas.BlocksRaycasts==false,'input returns as soon as the prediction is dropped')
            run(RULE_VALUES.SUPPLY_ROUT_PREDICT_CANCEL_FADE_SECONDS+0.1,0.02)
            assert(o.Mode=='' and o.Root.Enable==false and o.Iris.Enable==false and o.ShadeAlpha==0)
            assert(busy.SUPPLY_BLACKOUT==nil and covered==nil and navigated==nil)
            -- Another route (a battle, the resumed map) drops it at once; a late rout still plays in full.
            assert(o:BeginPredictedBlackout({pending=function() return true end}))
            run(1,0.05)
            o:CancelPredictedBlackout('NAVIGATION_START_MANUAL_REPLAY')
            assert(o:BeginBlackout('late',nil) and o.RoutConfirmed and o.Elapsed==0)
            run(RULE_VALUES.SUPPLY_BLACKOUT_SECONDS+RULE_VALUES.SUPPLY_BLACKOUT_HOLD_SECONDS+0.2,0.05)
            assert(covered[2]=='late')
            assert(o:BeginPredictedBlackout({pending=function() return true end}))
            run(RULE_VALUES.SUPPLY_ROUT_PREDICT_TIMEOUT_SECONDS+RULE_VALUES.SUPPLY_ROUT_PREDICT_CANCEL_FADE_SECONDS+0.5,0.1)
            assert(o.Mode=='','a lost answer never strands the player behind black')
        ''')

    def test_only_the_move_that_reaches_the_rout_count_predicts(self):
        self.h.load_class('ManualExplorationRequestPollSupportLogic', {'PredictsSupplyRout'})
        self.lua.execute('''
            local p=_ManualExplorationRequestPollSupportLogic
            assert(p:PredictsSupplyRout({supply=0,exhaustionCount=3,exhaustionRoutCount=4}))
            assert(not p:PredictsSupplyRout({supply=0,exhaustionCount=2,exhaustionRoutCount=4}))
            assert(not p:PredictsSupplyRout({supply=3,exhaustionCount=3,exhaustionRoutCount=4}))
            assert(not p:PredictsSupplyRout({supply=0,exhaustionCount=3}),'older snapshots never predict')
            assert(not p:PredictsSupplyRout(nil))
        ''')
        poll = (ROOT / 'RootDesk/MyDesk/Exploration/UI/ManualExplorationRequestPollSupportLogic.mlua').read_text(encoding='utf-8-sig')
        self.assertIn('elseif command == "MOVE_PARTY" and self:PredictsSupplyRout(c.GetPlayerParty()) then', poll)
        self.assertIn('_SupplyBlackoutOverlayLogic:BeginPredictedBlackout({ pending = function() return c.GetRequestPhase() ~= "IDLE" end })', poll)
        projection = (ROOT / 'RootDesk/MyDesk/Exploration/State/PlayerRunStateClientProjectionSupportLogic.mlua').read_text(encoding='utf-8-sig')
        self.assertIn('exhaustionRoutCount = _ExplorationRuleCatalogLogic:GetInteger("MANUAL_EXHAUSTION_FORCE_ROUT_THRESHOLD")', projection)
        walk = (ROOT / 'RootDesk/MyDesk/Exploration/Presentation/ManualExplorationMapGraphPresenterLogic.mlua').read_text(encoding='utf-8-sig')
        self.assertIn('if _SupplyBlackoutOverlayLogic:IsScreenBlack() then', walk)

    def test_blink_gap_stays_near_three_seconds(self):
        rules = {row['ruleId']: float(row['value']) for row in csv.DictReader(RULES.open(encoding='utf-8-sig'))}
        low = rules['SUPPLY_BLINK_INTERVAL_SECONDS']
        high = low * (1 + rules['SUPPLY_BLINK_INTERVAL_JITTER_RATIO'])
        self.assertTrue(2.4 <= low and high <= 3.6, (low, high))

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
