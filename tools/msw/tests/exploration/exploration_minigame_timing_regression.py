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
            Color=setmetatable({FromHexCode=function(hex)
                return {r=tonumber(hex:sub(2,3),16)/255,g=tonumber(hex:sub(4,5),16)/255,
                    b=tonumber(hex:sub(6,7),16)/255,a=1}
            end},{__call=function(_,r,g,b,a) return {r=r,g=g,b=b,a=a} end})
            function RectOffset(l,r,t,b) return {left=l,right=r,top=t,bottom=b} end
            _ApplicationService={IsPCPlatform=function() return true end}
            _UILogic={GetSiblingIndex=function(_,t) return t.siblingIndex or 5 end,
                SetSiblingIndex=function(_,t,index) t.siblingIndex=index end}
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
            _ManualExplorationArrowPresenterLogic={Cancel=function() end}
            _ManualExplorationMiningArtLogic={Prepare=function() end,DrawArc=function() end}
            TextHorizontalAlignmentOption={Left=1,Center=2,Right=4}
            MapleAvatarBodyActionState={Stand='Stand',Walk='Walk'}
            SpriteAnimClipPlayType={Onetime='Onetime'}
            _AvatarMotionPresenterLogic={PlayCustomAction=function() return true end,
                PlayBodyActionState=function() return true end}
            local parts={}
            _EntityService={GetEntityByPath=function(self,p)
                if not parts[p] then parts[p]={Enable=true,TextGUIRendererComponent={Padding=RectOffset(0,0,0,0)},
                    SpriteGUIRendererComponent={},UITransformComponent={RectSize=Vector2(680,12),anchoredPosition=Vector2(0,0)},
                    AvatarGUIRendererComponent={GetBodyEntity=function() return {} end},CostumeManagerComponent={},
                    LineGUIRendererComponent={Points={Clear=function() end,Add=function() end}}}
                    if p:match('/MiningKeycap$') then parts[p].Enable=false end
                end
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
        self.h.load_class("ManualExplorationMiniGameMotionLogic", {"ScoreNeedle", "FindPart", "ClearPartCache"})
        self.h.load_class("ManualExplorationViewRegistryLogic")
        self.h.load_class("ManualExplorationMiniGameTimingLogic")
        self.h.load_class("ManualExplorationMiningPresenterLogic")
        self.h.load_class("ManualExplorationLockPresenterLogic")
        self.h.load_class("ManualExplorationMiningArtLogic", {"SetOreProgress"})
        self.lua.execute('''
            _ManualExplorationMiningArtLogic.Prepare=function() end
            _ManualExplorationMiningArtLogic.DrawArc=function() end
            _ManualExplorationLockPresenterLogic.Prepare=function() end
            _ManualExplorationLockPresenterLogic.DrawDial=function() end
            function assertOreStage(expected)
                local g=_ManualExplorationMiniGameTimingLogic
                for i=1,4 do
                    assert(_ManualExplorationMiniGameMotionLogic:FindPart('MiningPanel/OreArt/Stage'..i).Enable==(i==expected))
                end
            end
            function assertMiningGaugeCorner()
                local g=_ManualExplorationMiniGameTimingLogic
                local gauge=_ManualExplorationMiniGameMotionLogic:FindPart('MiningPanel/Arc')
                local transform=gauge.UITransformComponent
                local miner=_ManualExplorationMiniGameMotionLogic:FindPart('MiningPanel/Miner').UITransformComponent.anchoredPosition
                local side=miner.x>=0 and 1 or -1
                assert(transform.anchoredPosition.x==miner.x-side*16 and transform.anchoredPosition.y==miner.y-10)
                assert(transform.UIScale.y==1 and transform.UIScale.z==1, 'do not flip the gauge vertically')
                local rotation=transform.UIRotation.z*math.pi/180
                local endpoints={}
                for _,angle in ipairs({-45,45}) do
                    local a=angle*math.pi/180
                    local x,y=math.sin(a)*105*transform.UIScale.x,math.cos(a)*105
                    table.insert(endpoints,{x=x*math.cos(rotation)-y*math.sin(rotation),
                        y=x*math.sin(rotation)+y*math.cos(rotation)})
                end
                assert(math.abs(endpoints[1].x+side*105)<0.0001 and math.abs(endpoints[1].y)<0.0001,
                    'lower cut must lie horizontally toward the ore')
                assert(math.abs(endpoints[2].x)<0.0001 and math.abs(endpoints[2].y-105)<0.0001,
                    'upper cut must lie vertically above the hand')
                assert(gauge.Enable, 'gauge must be visible during input and impact')
            end
            function assertMiningNeedleMatchesPickaxe()
                local g=_ManualExplorationMiniGameTimingLogic
                local frame=_ManualExplorationMiniGameMotionLogic:FindPart('MiningPanel/Arc').UITransformComponent
                local needle=_ManualExplorationMiniGameMotionLogic:FindPart('MiningPanel/Arc/Needle').UITransformComponent
                local axe=_ManualExplorationMiniGameMotionLogic:FindPart('MiningPanel/Miner/Pickaxe').UITransformComponent
                local n=needle.UIRotation.z*math.pi/180
                local a=frame.UIRotation.z*math.pi/180
                local x,y=-math.sin(n)*frame.UIScale.x,math.cos(n)
                local nx,ny=x*math.cos(a)-y*math.sin(a),x*math.sin(a)+y*math.cos(a)
                local p=axe.UIRotation.z*math.pi/180
                assert(math.abs(nx+math.sin(p))<0.0001 and math.abs(ny-math.cos(p))<0.0001,
                    'pickaxe must point in the rendered needle direction after mirroring')
            end
        ''')
        self.h.load_class("MiniGameTestUILogic", {"Complete"})

    def test_session_end_restores_presenters_before_releasing_shared_part_cache(self):
        self.lua.execute('''
            fixture('MINING')
            local timing=_ManualExplorationMiniGameTimingLogic
            local view=_ManualExplorationMiniGameMotionLogic
            local part=view:FindPart('ScoreText')
            local cached=view._T.parts
            local lookups=0
            local find=_EntityService.GetEntityByPath
            _EntityService.GetEntityByPath=function(self,path)
                lookups=lookups+1
                return find(self,path)
            end
            assert(view:FindPart('ScoreText')==part and lookups==0)
            local cancel=timing.Cancel
            timing.Cancel=function(self)
                assert(view._T.parts==cached,'cache released before UI restoration')
                cancel(self)
            end
            timing:OnEndPlay()
            assert(next(timers)==nil and view._T.parts==nil)
            local beforeReload=lookups
            assert(view:FindPart('ScoreText')==part and lookups==beforeReload+1)
            assert(view._T.parts~=cached,'next session reused old cache')
        ''')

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
            assertOreStage(1)
            assert(math.abs(r.center)<0.0001 and r.angle==-45 and r.direction==1)
            g:Press(); assert(r.hits==0)
            advance(0.651); assert(r.phase=='ACTIVE')
            advance(45/75); assert(math.abs(r.angle)<0.0001)
            g:Press(); g:Press()
            assert(r.hits==1 and r.progress==420 and #completed==0)
            assertOreStage(4)
            advance(0.31)
            assert(#completed==1 and completed[1]==100)
            assert(v.MiniGameTimerId==0 and next(timers)==nil)
            assertOreStage(1)
        ''')

    def test_ore_stages_follow_progress_through_feedback_and_reset_on_retry(self):
        self.lua.execute('''
            fixture('MINING'); local g=_ManualExplorationMiniGameTimingLogic
            local r=g._T.round; assertOreStage(1); advance(0.651)
            -- Four green hits: light cracks at 25%, deep cracks at 50/75%, rubble at 100%.
            for hit,stage in ipairs({2,3,3,4}) do
                r.angle=r.center+4.5; g:Press()
                assert(r.progress==105*hit and r.phase=='FEEDBACK')
                assertOreStage(stage)
                advance(0.15); assertOreStage(stage)
                g:Press(); assert(r.hits==hit)
                advance(0.16)
                if hit<4 then
                    assertOreStage(stage); advance(0.49)
                end
            end
            assert(#completed==1 and completed[1]==79)
            assertOreStage(1)
            fixture('MINING'); assertOreStage(1); advance(0.651)
            g._T.round.angle=-45; g:Press(); assertOreStage(2)
            g:Cancel(); assertOreStage(1)
            fixture('LOCKPICK'); advance(0.651)
            g._T.round.angle=g._T.round.center; g:Press()
            assertOreStage(1)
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
                if r.phase=='MOVING' then advance(0.49) end
            end
            assert(#completed==1 and completed[1]==64)
        ''')

    def test_pickaxe_tracks_needle_on_same_tick_and_bounces_in_all_quadrants(self):
        self.lua.execute('''
            fixture('MINING'); local g=_ManualExplorationMiniGameTimingLogic
            local r=g._T.round; advance(0.651)
            local axe=_ManualExplorationMiniGameMotionLogic:FindPart('MiningPanel/Miner/Pickaxe').UITransformComponent
            local needle=_ManualExplorationMiniGameMotionLogic:FindPart(r.layout.needle).UITransformComponent
            for _,orbit in ipairs({45,-45,-135,-225}) do
                r.orbitAngle=orbit; r.angle=-45; r.direction=1
                r.phaseAt=_UtilLogic.ElapsedSeconds; g:Sample(r)
                local initialAxe=axe.UIRotation.z
                local frame=_ManualExplorationMiniGameMotionLogic:FindPart('MiningPanel/Arc').UITransformComponent
                local side=frame.UIScale.x
                local frameX,frameY,frameAngle=frame.anchoredPosition.x,frame.anchoredPosition.y,frame.UIRotation.z
                assertMiningGaugeCorner(); assertMiningNeedleMatchesPickaxe()
                for _,dt in ipairs({0.2,0.3,0.4,0.29}) do
                    advance(dt)
                    assertMiningNeedleMatchesPickaxe()
                    assert((axe.UIRotation.z-initialAxe)*side<0 and r.hits==0)
                    assert(frame.anchoredPosition.x==frameX and frame.anchoredPosition.y==frameY)
                    assert(frame.UIRotation.z==frameAngle, 'gauge must stay still while the needle swings')
                end
                local beforeBounce=axe.UIRotation.z
                advance(0.11)
                assert(r.direction==-1 and (axe.UIRotation.z-beforeBounce)*side>0)
                assertMiningNeedleMatchesPickaxe(); assertMiningGaugeCorner()
            end
        ''')

    def test_pickaxe_strike_starts_at_pressed_angle_without_pose_jump(self):
        self.lua.execute('''
            local g=_ManualExplorationMiniGameTimingLogic
            local axe=_ManualExplorationMiniGameMotionLogic:FindPart('MiningPanel/Miner/Pickaxe').UITransformComponent
            for _,orbit in ipairs({45,-45,-135,-225}) do
                fixture('MINING'); local r=g._T.round; r.orbitAngle=orbit
                advance(0.651); advance(0.2)
                local miner=_ManualExplorationMiniGameMotionLogic:FindPart('MiningPanel/Miner').UITransformComponent.anchoredPosition
                local side=miner.x>=0 and 1 or -1
                local before=axe.UIRotation.z
                -- Press between render ticks: both visuals consume the same remaining delta.
                _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+0.05
                g:Press(); g:Press()
                local pressed=axe.UIRotation.z; local angle=r.angle
                assert(r.phase=='FEEDBACK' and r.hits==1)
                assert(math.abs(pressed-before+side*75*0.05)<0.0001)
                assertMiningNeedleMatchesPickaxe()
                advance(0.15)
                local strike=side*(miner.y>-40 and 110 or 65)
                assert(r.angle==angle and math.abs(axe.UIRotation.z-strike)<0.0001)
                advance(0.15)
                assert(math.abs(axe.UIRotation.z-pressed)<0.0001)
            end
        ''')

    def test_miner_circles_clockwise_and_blocks_input_until_arrival(self):
        self.lua.execute('''
            local v=fixture('MINING'); local g=_ManualExplorationMiniGameTimingLogic
            local r=g._T.round; local signs={{1,1},{1,-1},{-1,-1},{-1,1},{1,1}}
            advance(0.651)
            for i,sign in ipairs(signs) do
                local miner=_ManualExplorationMiniGameMotionLogic:FindPart('MiningPanel/Miner').UITransformComponent.anchoredPosition
                assert(miner.x*sign[1]>0 and (miner.y+40)*sign[2]>0)
                assert(r.quadrant==(i-1)%4+1 and r.phase=='ACTIVE')
                if i<5 then
                    r.angle=-45; g:Press(); local hits=r.hits
                    advance(0.15)
                    assertMiningGaugeCorner()
                    advance(0.16); assert(r.phase=='MOVING' and not v.MiniGameActionButton.Enable)
                    assert(not _ManualExplorationMiniGameMotionLogic:FindPart('MiningPanel/Arc').Enable, 'hide the gauge during relocation')
                    g:Press(); advance(0.24); g:Press(); assert(r.hits==hits)
                    local moving=_ManualExplorationMiniGameMotionLogic:FindPart('MiningPanel/Miner').UITransformComponent.anchoredPosition
                    assert(math.abs(moving.x)>250 or math.abs(moving.y+40)>65)
                    advance(0.25); assert(v.MiniGameActionButton.Enable)
                    assertMiningGaugeCorner(); assertMiningNeedleMatchesPickaxe()
                end
            end
        ''')

    def test_mining_cancel_restores_layout_and_retry_starts_northeast(self):
        self.lua.execute('''
            local g=_ManualExplorationMiniGameTimingLogic
            local score=_ManualExplorationMiniGameMotionLogic:FindPart('ScoreText')
            score.UITransformComponent.anchoredPosition=Vector2(-385,-340)
            local gauge=_ManualExplorationMiniGameMotionLogic:FindPart('MiningPanel/Arc')
            gauge.UITransformComponent.anchoredPosition=Vector2(178,24)
            gauge.UITransformComponent.UIRotation=Vector3(0,0,45)
            gauge.UITransformComponent.UIScale=Vector3(1,1,1)
            fixture('MINING'); advance(0.651)
            local r=g._T.round; r.orbitAngle=-135; r.angle=-45; g:Sample(r)
            assert(gauge.UITransformComponent.UIScale.x==-1)
            g:Press(); advance(0.31); advance(0.24)
            g:Cancel()
            assert(next(timers)==nil and not _ManualExplorationMiniGameMotionLogic:FindPart('MiningPanel/Miner').Enable)
            assert(score.UITransformComponent.anchoredPosition.x==-385)
            assert(gauge.Enable and gauge.UITransformComponent.UIRotation.z==45)
            assert(gauge.UITransformComponent.UIScale.x==1 and gauge.UITransformComponent.UIScale.y==1)
            assert(gauge.UITransformComponent.anchoredPosition.x==178 and gauge.UITransformComponent.anchoredPosition.y==24)
            fixture('MINING'); assert(g._T.round.quadrant==1)
            assert(_ManualExplorationMiniGameMotionLogic:FindPart('MiningPanel/Miner').UITransformComponent.anchoredPosition.x>0)
            g:Cancel(); fixture('LOCKPICK')
            assert(not _ManualExplorationMiniGameMotionLogic:FindPart('MiningPanel/Miner').Enable)
            assert(score.UITransformComponent.anchoredPosition.x==-346)
            g:Cancel()
            assert(score.UITransformComponent.anchoredPosition.x==-385)
        ''')

    def test_mining_footer_progress_stays_in_front_and_restores_shared_controls(self):
        self.lua.execute('''
            local g=_ManualExplorationMiniGameTimingLogic
            local track=_ManualExplorationMiniGameMotionLogic:FindPart('ProgressTrack').UITransformComponent
            local fill=_ManualExplorationMiniGameMotionLogic:FindPart('ProgressTrack/Fill')
            local hint=_ManualExplorationMiniGameMotionLogic:FindPart('InputHint')
            local key=_ManualExplorationMiniGameMotionLogic:FindPart('ActionButton/MiningKeycap')
            local button=_ManualExplorationMiniGameMotionLogic:FindPart('ActionButton').TextGUIRendererComponent
            track.siblingIndex=7
            button.Padding=RectOffset(3,4,5,6)
            fixture('MINING'); advance(0.651)
            assert(not hint.Enable and key.Enable)
            assert(button.Padding.right==144 and track.siblingIndex==1000000)
            assert(_ManualExplorationMiniGameMotionLogic:FindPart('FeedbackText').TextGUIRendererComponent.Text=='')
            g._T.round.angle=g._T.round.center+4.5; g:Press()
            assert(fill.Enable and fill.UITransformComponent.RectSize.x==864/4)
            assert(fill.UITransformComponent.RectSize.y==18)
            assert(_ManualExplorationMiniGameMotionLogic:FindPart('FeedbackText').TextGUIRendererComponent.Text=='ui.minigame.zone.green')
            g:Cancel()
            assert(hint.Enable and not key.Enable and track.siblingIndex==7)
            assert(fill.UITransformComponent.RectSize.y==12 and button.Padding.right==4)
            _ApplicationService.IsPCPlatform=function() return false end
            fixture('MINING')
            assert(button.Padding.left==0 and button.Padding.right==0)
            g:Cancel(); fixture('LOCKPICK'); advance(0.651)
            assert(hint.Enable and not key.Enable and track.siblingIndex==7)
            assert(_ManualExplorationMiniGameMotionLogic:FindPart('FeedbackText').TextGUIRendererComponent.Text=='ui.minigame.input')
        ''')

    def test_ore_shadow_is_sent_behind_stage_sprites_after_rasterization(self):
        self.lua.execute('_ManualExplorationMiningArtLogic.Prepare=nil')
        self.h.load_class('ManualExplorationMiningArtLogic', {'Prepare'})
        self.lua.execute('''
            local g=_ManualExplorationMiniGameTimingLogic
            local root=_ManualExplorationMiniGameMotionLogic:FindPart('MiningPanel')
            local shadow=_ManualExplorationMiniGameMotionLogic:FindPart('MiningPanel/OreArt/Shadow')
            shadow.Name='Shadow'; shadow.Parent={Name='OreArt'}
            local art=_ManualExplorationMiningArtLogic
            local rasterized,preloads=0,0
            root.GetChildComponentsByTypeName=function()
                return {{Entity={Parent=shadow}}}
            end
            art.Rasterize=function(_,part)
                assert(part==shadow); rasterized=rasterized+1
                part.UITransformComponent.siblingIndex=9
            end
            for i=1,4 do
                _ManualExplorationMiniGameMotionLogic:FindPart('MiningPanel/OreArt/Stage'..i).SpriteGUIRendererComponent.ImageRUID={DataId='ore'..i}
            end
            _ResourceService={PreloadAsync=function(_,ruids)
                assert(#ruids==4); preloads=preloads+1
                assert(shadow.UITransformComponent.siblingIndex==1)
            end}
            art:Prepare(); art:Prepare()
            assert(rasterized==1 and preloads==1)
        ''')

    def test_mining_pixels_preserve_shape_origin_and_exact_blue_band(self):
        self.lua.execute('_ManualExplorationMiningArtLogic.DrawArc=nil')
        self.h.load_class('ManualExplorationMiningArtLogic')
        self.lua.execute('''
            local art=_ManualExplorationMiningArtLogic
            local target={UITransformComponent={},PixelGUIRendererComponent={}}
            target.PixelGUIRendererComponent.ResetWithColors=function(self,w,h,pixels)
                self.Width=w; self.Height=h; self.pixels=pixels
                assert(#pixels==w*h)
            end
            target.PixelGUIRendererComponent.SetPixels=function(self,pixels)
                assert(#pixels==self.Width*self.Height); self.pixels=pixels
            end
            local shape={UITransformComponent={anchoredPosition=Vector2(22,33)},
                GetChildByName=function() return target end,
                PolygonGUIRendererComponent={Color=Color(0,1,1,1),Points={ToTable=function()
                    return {Vector2(-10,-10),Vector2(10,-10),Vector2(10,10),Vector2(-10,10)} end}}}
            art:Rasterize(shape,{})
            assert(shape.UITransformComponent.anchoredPosition.x==22)
            assert(shape.UITransformComponent.anchoredPosition.y==33)
            local r=target.PixelGUIRendererComponent
            assert(r.pixels[1].a==0 and r.pixels[12*r.Width+12].a==1)
            for _,center in ipairs({-28,0,28}) do
                art:DrawArc(shape,center,1.35,Color(0,0,1,1),44,105)
                local visible=0; local pos=target.UITransformComponent.anchoredPosition
                for row=1,r.Height do for col=1,r.Width do
                    if r.pixels[(row-1)*r.Width+col].a>0 then
                        visible=visible+1
                        local x=pos.x-r.Width/2+col-0.5
                        local y=pos.y-r.Height/2+row-0.5
                        local angle=math.atan(x/y)*180/math.pi
                        assert(math.abs(angle-center)<=1.350001)
                        assert(x*x+y*y>=83*83 and x*x+y*y<=127*127)
                    end
                end end
                assert(visible>180 and visible<260)
            end
        ''')

    def test_shared_screen_teardown_releases_mining_ui_before_timer_handle(self):
        self.h.load_class('ManualExplorationRequestPollSupportLogic', {'SupportClearPresentationTimers'})
        self.h.load_class('ManualExplorationMapPresenterLogic', {'ResetBossMarkerMotion', 'FinishBossMarkerMotion'})
        self.lua.execute('''
            local g=_ManualExplorationMiniGameTimingLogic
            local score=_ManualExplorationMiniGameMotionLogic:FindPart('ScoreText')
            score.UITransformComponent.anchoredPosition=Vector2(-385,-340)
            local view=fixture('MINING'); advance(0.651)
            local ctx={GetMiniGameTimerId=function() return view.MiniGameTimerId end,
                SetMiniGameTimerId=function(n) view.MiniGameTimerId=n end}
            for _,name in ipairs({'Marker','RivalAnimation','Activity','EncounterScene'}) do
                ctx['Get'..name..'TimerId']=function() return 0 end
                ctx['Set'..name..'TimerId']=function() end
            end
            _ManualExplorationRequestPollSupportLogic.GetContext=function() return ctx end
            local map=_ManualExplorationMapPresenterLogic
            map.BossMarkerStates={MAIN={}}
            _ManualExplorationRequestPollSupportLogic:SupportClearPresentationTimers('default')
            assert(g._T.round==nil and g._T.timerId==0 and view.MiniGameTimerId==0)
            assert(next(timers)==nil and _ManualExplorationMiningPresenterLogic._T.saved==nil)
            assert(not _ManualExplorationMiniGameMotionLogic:FindPart('MiningPanel/Miner').Enable)
            assert(score.UITransformComponent.anchoredPosition.x==-385)
            assert(map.BossMarkerTimerId==0 and next(map.BossMarkerStates)==nil)
        ''')

    def test_lock_dial_pixels_match_judge_across_circular_seam(self):
        self.lua.execute('_ManualExplorationLockPresenterLogic.DrawDial=nil')
        self.h.load_class('ManualExplorationLockPresenterLogic', {'DrawDial', 'PrepareRing'})
        self.lua.execute('''
            local g=_ManualExplorationMiniGameTimingLogic
            local art=_ManualExplorationLockPresenterLogic
            local part=_ManualExplorationMiniGameMotionLogic:FindPart('LockPanel/Track/ZoneRed/Pixels')
            local raster={ResetWithColors=function(self,w,h,pixels)
                self.Width=w; self.Height=h; self.pixels=pixels; assert(#pixels==w*h)
            end,SetPixels=function(self,pixels)
                assert(#pixels==self.Width*self.Height); self.pixels=pixels
            end}
            part.PixelGUIRendererComponent=raster
            local round={kind='LOCKPICK',layout=g:Layout('LOCKPICK')}
            assert(round.layout.width==60)
            local expected={BLUE=Color(.3,.62,1,1),GREEN=Color(.33,.82,.42,1),
                YELLOW=Color(.98,.8,.27,1),RED=Color(.86,.3,.27,1)}
            for _,center in ipairs({0,359,90,180,270}) do
                round.center=center; art:DrawDial(round, g:GetTuning())
                local counts={BLUE=0,GREEN=0,YELLOW=0,RED=0}
                for row=1,raster.Height do for col=1,raster.Width do
                    local x,y=col-.5-raster.Width/2,row-.5-raster.Height/2
                    local distance=x*x+y*y
                    local actual=raster.pixels[(row-1)*raster.Width+col]
                    if distance>=116*116 and distance<=176*176 then
                        local zone=g:ClassifyZone(round,math.atan(x,y)*180/math.pi)
                        local wanted=expected[zone]; counts[zone]=counts[zone]+1
                        assert(actual.r==wanted.r and actual.g==wanted.g and actual.b==wanted.b and actual.a==1)
                    else assert(actual.a==0) end
                end end
                for _,count in pairs(counts) do assert(count>1500) end
            end
        ''')

    def test_lock_layout_restores_shared_controls_on_cancel_and_reentry(self):
        self.lua.execute('''
            local g=_ManualExplorationMiniGameTimingLogic
            local part=_ManualExplorationMiniGameMotionLogic:FindPart('Instruction')
            part.UITransformComponent.anchoredPosition=Vector2(0,259)
            part.UITransformComponent.RectSize=Vector2(940,52)
            local label=part.TextGUIRendererComponent
            label.FontSize=25; label.MinSize=23; label.MaxSize=40; label.HorizontalAlignment=1
            for i=1,3 do
                fixture('LOCKPICK')
                assert(part.UITransformComponent.RectSize.y==60 and label.MaxSize==24)
                assert(_ManualExplorationMiniGameMotionLogic:FindPart('ProgressTrack').UITransformComponent.RectSize.x==880)
                assert(_ManualExplorationMiniGameMotionLogic:FindPart('ActionButton').UITransformComponent.RectSize.y==88)
                g:Cancel()
                assert(part.UITransformComponent.anchoredPosition.y==259 and part.UITransformComponent.RectSize.y==52)
                assert(label.FontSize==25 and label.MinSize==23 and label.MaxSize==40 and label.HorizontalAlignment==1)
                assert(next(timers)==nil)
            end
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
