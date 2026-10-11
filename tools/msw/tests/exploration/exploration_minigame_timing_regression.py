"""Exercise authored timing sequences with an explicit native UI/clock test port."""
import csv
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class MiniGameTimingRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs/ManualPresentationRuleData.csv").open(encoding="utf-8-sig", newline="") as f:
            rules = {r["ruleId"]: float(r["value"]) for r in csv.DictReader(f) if r["enabled"] == "true"}
        self.lua.globals().rules = self.lua.table_from(rules)
        self.lua.execute('''
            function Vector2(x,y) return {x=x,y=y} end
            function Vector3(x,y,z) return {x=x,y=y,z=z} end
            function Color(r,g,b,a) return {r=r,g=g,b=b,a=a} end
            function LinePoint(p,c,w) return {Position=p,Color=c,Width=w} end
            _UtilLogic.ElapsedSeconds=0
            _UtilLogic.RandomIntegerRange=function() return 180 end
            rollValue=0.5
            _UtilLogic.RandomDouble=function() return rollValue end
            _ManualExplorationPresentationCatalogLogic={
                GetNumber=function(self,k) assert(rules[k],k); return rules[k] end,
                GetInteger=function(self,k) return rules[k] end,
                GetSharedMotionTickSeconds=function() return 1/60 end
            }
            _PresentationCopyCatalogLogic={Text=function(self,k) return k end}
            _AudioCueLogic={Play=function() end}
            local parts={}
            _EntityService={GetEntityByPath=function(self,p)
                if not parts[p] then parts[p]={Enable=true,TextGUIRendererComponent={},
                    SpriteGUIRendererComponent={},UITransformComponent={RectSize=Vector2(680,12)},
                    LineGUIRendererComponent={Points={Clear=function() end,Add=function() end}}} end
                return parts[p]
            end}
            timers={}; nextTimer=0; completed={}
            _TimerService={SetTimerRepeat=function(self,fn)
                nextTimer=nextTimer+1; timers[nextTimer]=fn; return nextTimer end,
                ClearTimer=function(self,id) timers[id]=nil end}
            _ManualExplorationMiniGameControllerLogic={CompleteMiniGame=function(self,v,score)
                table.insert(completed,score); v.MiniGameKind='' end}
            function fixture(kind)
                local v={SessionActive=true,ScreenRoot={Enable=true},MiniGamePopup={EnabledInHierarchy=true},MiniGameKind=kind,MiniGameTimerId=0,
                    ActiveActivity={activityToken='current',senseModifierBp=0,displayUnits={minigameScoreMax=100}},
                    MiniGameActionButton={Enable=true},MiniGameScore={},
                    LockNeedle={UITransformComponent={}},MiningNeedle={UITransformComponent={}}}
                _ManualExplorationUILogic=v
                -- The facade installs an explicit-closure context; the fixture mirrors its keys.
                _ManualExplorationMiniGameTimingLogic:Install('default', {
                    GetMiniGameKind=function() return v.MiniGameKind end,
                    GetActiveActivity=function() return v.ActiveActivity end,
                    GetSessionActive=function() return v.SessionActive end,
                    GetMiniGameTimerId=function() return v.MiniGameTimerId end,
                    SetMiniGameTimerId=function(value) v.MiniGameTimerId=value end,
                    SetMiniGameValue=function(value) v.MiniGameValue=value end,
                    ScreenRoot=v.ScreenRoot, MiniGamePopup=v.MiniGamePopup,
                    MiniGameActionButton=v.MiniGameActionButton, MiniGameScore=v.MiniGameScore,
                    LockNeedle=v.LockNeedle, MiningNeedle=v.MiningNeedle,
                })
                _ManualExplorationMiniGameTimingLogic:Begin(function(score)
                    _ManualExplorationMiniGameControllerLogic:CompleteMiniGame(v, score)
                end)
                return v
            end
            function advance(seconds)
                _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+seconds
                _ManualExplorationMiniGameTimingLogic:Tick()
            end
        ''')
        self.h.load_class("ManualExplorationMiniGameMotionLogic", {"ScoreNeedle"})
        self.h.load_class("ManualExplorationViewRegistryLogic")
        self.h.load_class("ManualExplorationMiniGameTimingLogic")
        self.h.load_class("MiniGameTestUILogic", {"Complete"})

    def test_completion_callback_is_one_shot_and_rejects_changed_owner(self):
        self.h.load_class("ManualExplorationMiniGameControllerLogic", {"CreateCompletionCallback", "Install", "GetContext"})
        self.lua.execute('''
            local owner = _ManualExplorationMiniGameControllerLogic
            local calls = {}
            owner.CompleteMiniGame = function(_, sessionKey, score) table.insert(calls, score) end
            local view = {SessionActive=true, MiniGameKind='MINING',
                ActiveActivity={activityToken='active'}}
            -- Install an explicit-closure context over the fake view, matching the facade contract.
            owner:Install('default', {
                GetSessionActive=function() return view.SessionActive end,
                GetMiniGameKind=function() return view.MiniGameKind end,
                GetActiveActivity=function() return view.ActiveActivity end,
            })
            local once = owner:CreateCompletionCallback('default')
            once(83); once(99)
            assert(#calls==1 and calls[1]==83)
            local stale = owner:CreateCompletionCallback('default')
            view.ActiveActivity.activityToken='new'
            stale(100); assert(#calls==1)
            local wrongKind = owner:CreateCompletionCallback('default')
            view.MiniGameKind='LOCKPICK'
            wrongKind(100); assert(#calls==1)
            local closed = owner:CreateCompletionCallback('default')
            view.SessionActive=false
            closed(100); assert(#calls==1)
            view.SessionActive=true
            view.ActiveActivity=nil
            closed(100); assert(#calls==1)
        ''')

    def test_hazard_completion_consumes_callback_before_reentry(self):
        self.h.load_class("ManualExplorationMiniGameHazardLogic", {"Complete"})
        self.lua.execute('''
            _ManualExplorationMiniGameControllerLogic=nil
            local hazard = _ManualExplorationMiniGameHazardLogic
            local calls = 0
            local state = {}
            state.onCompleted = function(score)
                calls=calls+1
                assert(score==83 and state.onCompleted==nil)
                hazard:Complete(state,99)
            end
            hazard:Complete(state,83); hazard:Complete(state,99)
            assert(calls==1 and state.onCompleted==nil)
        ''')

    def test_mechanic_catalog_rejects_missing_rows_and_invalid_relationships(self):
        self.h.load_class('ManualExplorationPresentationCatalogLogic', {
            'LoadPresentationNumberRules', 'ParseBoolean', 'Upper'
        })
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/ManualPresentationRuleData.csv').open(encoding='utf-8-sig', newline='') as stream:
            authored = list(csv.DictReader(stream))

        def validate(rows):
            table = self.lua.table_from({
                'GetRowCount': lambda _: len(rows),
                'GetCell': lambda _, index, column: rows[int(index) - 1][column],
            })
            catalog = self.lua.globals()._ManualExplorationPresentationCatalogLogic
            return catalog.LoadPresentationNumberRules(catalog, table)['ok']

        self.assertTrue(validate(authored))
        required = ('LOCK_NORMAL_SCORE_BASE', 'LOCK_NORMAL_SCORE_ACCURACY_GAIN',
                    'LOCK_TARGET_MIN_DEGREES', 'LOCK_TARGET_MAX_DEGREES',
                    'TIMING_GOOD_SCORE_RATIO', 'TIMING_PERFECT_SCORE_RATIO',
                    'SPIKE_TARGET_HALF_WIDTH', 'SPIKE_TARGET_HALF_HEIGHT',
                    'SPIKE_SWEEP_SAMPLE_PIXELS', 'ARROW_TELEGRAPH_SECONDS',
                    'ARROW_INITIAL_STAGGER_SECONDS', 'ARROW_INVULNERABLE_SECONDS',
                    'ARROW_ARENA_HALF_WIDTH', 'ARROW_ARENA_HALF_HEIGHT')
        for key in required:
            with self.subTest(missing=key):
                self.assertFalse(validate([row for row in authored if row['ruleId'] != key]))
        for key, value in (('LOCK_NORMAL_SCORE_BASE', '0.99'),
                           ('LOCK_TARGET_MIN_DEGREES', '300'),
                           ('TIMING_GOOD_SCORE_RATIO', '0.99'),
                           ('SPIKE_SWEEP_SAMPLE_PIXELS', '0')):
            with self.subTest(invalid=key):
                rows = [dict(row, value=value) if row['ruleId'] == key else row for row in authored]
                self.assertFalse(validate(rows))

    def test_hit_count_score_curve(self):
        self.lua.execute('''
            local g=_ManualExplorationMiniGameTimingLogic
            assert(g:ScoreForHits(1,100)==100)
            assert(g:ScoreForHits(4,100)==79)
            assert(g:ScoreForHits(7,100)==57)
            assert(g:ScoreForHits(15,100)==0)
            assert(g:ScoreForHits(30,100)==0)
        ''')

    def test_mining_blue_hit_finishes_immediately_with_full_score(self):
        self.lua.execute('''
            local v=fixture('MINING'); local g=_ManualExplorationMiniGameTimingLogic
            local r=g._T.round
            assert(math.abs(r.center)<0.0001 and r.angle==-45 and r.direction==1)
            g:Press(); assert(r.hits==0)
            advance(0.651); assert(r.phase=='ACTIVE')
            advance(45/75); assert(math.abs(r.angle)<0.0001)
            g:Press(); g:Press()
            assert(r.hits==1 and r.progress==420 and #completed==0)
            advance(0.31)
            assert(#completed==1 and completed[1]==100)
            assert(v.MiniGameTimerId==0 and next(timers)==nil)
        ''')

    def test_mining_needle_reflects_at_arc_ends(self):
        self.lua.execute('''
            fixture('MINING'); local g=_ManualExplorationMiniGameTimingLogic
            local r=g._T.round
            advance(0.651)
            for i=1,200 do advance(0.137); assert(r.angle<=45.0001 and r.angle>=-45.0001) end
        ''')

    def test_mixed_colors_sum_progress_and_score_by_hits(self):
        self.lua.execute('''
            fixture('MINING'); local g=_ManualExplorationMiniGameTimingLogic
            local r=g._T.round
            advance(0.651)
            -- 2 green (+105 each) then yellow (+60) until 420: 105*2 + 60*4 = 450 -> 6 hits.
            local plan={4.5,4.5,12,12,12,12}
            for i,a in ipairs(plan) do
                assert(r.phase=='ACTIVE')
                r.angle=a; g:Press()
                assert(r.hits==i)
                advance(0.31)
            end
            assert(#completed==1 and completed[1]==64)
        ''')

    def test_lock_zone_starts_ahead_and_timeouts_count_red(self):
        self.lua.execute('''
            rollValue=0
            fixture('LOCKPICK'); local g=_ManualExplorationMiniGameTimingLogic
            local r=g._T.round
            -- roll 0 picks counter-clockwise and the nearest legal band: 30 deg lead + 18.5% of 360.
            assert(r.direction==-1)
            assert(math.abs(g:AngleDistance(r, r.angle, r.center) - (30+66.6))<0.001)
            advance(0.651)
            for i=1,15 do
                advance(360/210+0.01)
                assert(r.hits==i and r.phase=='FEEDBACK')
                advance(0.31)
            end
            assert(#completed==1 and completed[1]==0)
        ''')

    def test_lock_direction_rerolls_after_each_hit(self):
        self.lua.execute('''
            rollValue=0.9
            fixture('LOCKPICK'); local g=_ManualExplorationMiniGameTimingLogic
            local r=g._T.round
            assert(r.direction==1)
            advance(0.651)
            rollValue=0.1
            r.angle=(r.center+180)%360; g:Press()
            assert(r.hits==1 and r.direction==-1)
            assert(g:ClassifyZone(r, r.center)=='BLUE')
        ''')

    def test_changed_activity_cancels_old_sequence(self):
        self.lua.execute('''
            local v=fixture('MINING'); local g=_ManualExplorationMiniGameTimingLogic
            advance(0.651); v.ActiveActivity.activityToken='replacement'
            advance(10); g:Press()
            assert(#completed==0 and g._T.round==nil)
            assert(v.MiniGameTimerId==0 and next(timers)==nil)
        ''')

    def test_hidden_popup_ignores_input_and_releases_timer(self):
        self.lua.execute('''
            local v=fixture('LOCKPICK'); local g=_ManualExplorationMiniGameTimingLogic
            advance(0.651)
            v.MiniGamePopup.EnabledInHierarchy=false
            g:Press()
            assert(g._T.round.hits==0)
            advance(1)
            assert(g._T.round==nil and #completed==0 and next(timers)==nil)
        ''')

    def load_result_controller(self):
        """Keep the authored result lifecycle, replacing only UI output and the network port."""
        self.h.load_class("ManualExplorationMiniGameControllerLogic", {"CompleteMiniGame", "Install", "GetContext", "RunMiniGameResultTimer"})
        self.lua.execute('''
            submissions={}
            _ManualExplorationActivityPresenterLogic={
                BuildMiniGameResult=function() return {submitSeconds=0.2} end,
                ApplyMiniGameResult=function() end,
                ApplyMiniGameResultProgress=function() end
            }
            function resultFixture()
                local v=fixture('MINING')
                v.ActivityTimerId=0
                v.MiniGameActionButton.Entity={Enable=true}
                v.MiniGameTitle={}; v.MiniGameInstruction={}
                v.SetActivityActorsEnabled=function() end
                v.SendCommand=function(self,command,argument)
                    table.insert(submissions,{command=command,argument=argument})
                end
                -- Install the explicit-closure context so CompleteMiniGame reads the fake view.
                _ManualExplorationMiniGameControllerLogic:Install('default', {
                    GetMiniGameKind=function() return v.MiniGameKind end,
                    SetMiniGameKind=function(value) v.MiniGameKind=value end,
                    GetActiveActivity=function() return v.ActiveActivity end,
                    GetSessionActive=function() return v.SessionActive end,
                    GetMiniGameTimerId=function() return v.MiniGameTimerId end,
                    SetMiniGameTimerId=function(value) v.MiniGameTimerId=value end,
                    GetActivityTimerId=function() return v.ActivityTimerId end,
                    SetActivityTimerId=function(value) v.ActivityTimerId=value end,
                    MiniGameActionButton=v.MiniGameActionButton,
                    MiniGameTitle=v.MiniGameTitle, MiniGameInstruction=v.MiniGameInstruction,
                    MiniGameScore=v.MiniGameScore, Ore1=v.Ore1, Ore2=v.Ore2, Ore3=v.Ore3,
                    SealedChest=v.SealedChest,
                    SetActivityActorsEnabled=function(enabled, phase) v:SetActivityActorsEnabled(enabled, phase) end,
                    SendCommand=function(command, argument) v:SendCommand(command, argument) end,
                })
                return v
            end
        ''')

    def test_result_submits_one_bounded_score_after_feedback(self):
        self.load_result_controller()
        self.lua.execute('''
            local v=resultFixture()
            _ManualExplorationMiniGameControllerLogic:CompleteMiniGame('default',83)
            local callback=timers[v.ActivityTimerId]
            callback(); assert(#submissions==0)
            _UtilLogic.ElapsedSeconds=0.3
            callback(); callback()
            assert(#submissions==1)
            assert(submissions[1].command=='MINIGAME_COMPLETE')
            assert(submissions[1].argument=='current:MINING:83')
            assert(v.ActivityTimerId==0 and v.MiniGameTimerId==0)
            assert(next(timers)==nil)
        ''')

    def test_old_result_callback_preserves_replacement_timer(self):
        self.load_result_controller()
        self.lua.execute('''
            local v=resultFixture()
            _ManualExplorationMiniGameControllerLogic:CompleteMiniGame('default',83)
            local oldId=v.ActivityTimerId
            local callback=timers[oldId]
            local newId=_TimerService:SetTimerRepeat(function() end)
            v.ActivityTimerId=newId
            _UtilLogic.ElapsedSeconds=1
            callback()
            assert(#submissions==0 and timers[oldId]==nil)
            assert(v.ActivityTimerId==newId and timers[newId]~=nil)
        ''')

    def test_result_rejects_replaced_activity_token(self):
        self.load_result_controller()
        self.lua.execute('''
            local v=resultFixture()
            _ManualExplorationMiniGameControllerLogic:CompleteMiniGame('default',83)
            local callback=timers[v.ActivityTimerId]
            v.ActiveActivity.activityToken='new-activity'
            _UtilLogic.ElapsedSeconds=1
            callback()
            assert(#submissions==0 and v.ActivityTimerId==0)
            assert(next(timers)==nil)
        ''')


if __name__ == "__main__":
    unittest.main(verbosity=2)
