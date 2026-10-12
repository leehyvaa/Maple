"""New-member reveal and item-acquired overlay: phase machine, gestures, callbacks and card frames.

Runs the authored RecruitReveal*/RewardAcquire* methods against entity/table stubs; nothing touches account data.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness

STUBS = r'''
    Vector2 = setmetatable({}, {__call=function(_,x,y) return {x=x,y=y} end})
    Vector2.zero = Vector2(0,0)
    Vector3 = setmetatable({}, {__call=function(_,x,y,z) return {x=x,y=y,z=z} end})
    Vector3.zero = Vector3(0,0,0); Vector3.one = Vector3(1,1,1)
    Color = setmetatable({}, {__call=function(_,r,g,b,a) return {r=r,g=g,b=b,a=a} end})
    Color.white = Color(1,1,1,1)
    Color.FromHexCode = function(hex) return Color(0.5,0.5,0.5,1) end
    ButtonClickEvent='click'; UITouchDownEvent='down'; UITouchDragEvent='drag'; UITouchUpEvent='up'; UITouchEndDragEvent='enddrag'
    UITouchEnterEvent='enter'; UITouchExitEvent='exit'
    mobile=false
    _ApplicationService={IsMobilePlatform=function() return mobile end}
    _InputService={GetCursorPosition=function() return Vector2(0,0) end}
    shownSkills={}; tipMoves=0
    _MonsterInfoTooltipPresenterLogic={
        ShowSkillEntry=function(_,tip,entry) tip.Enable=true; table.insert(shownSkills,entry) end,
        Hide=function(_,tip) if tip then tip.Enable=false end end,
        Position=function() tipMoves=tipMoves+1 end}
    entityCount=0
    function newEntity(name, strict)
        entityCount=entityCount+1
        local e={Name=name,Id='e'..entityCount,Enable=true,children={},order={},handlers={},strict=strict,
            UITransformComponent={anchoredPosition=Vector2(0,0),ZRotation=0,UIScale=Vector3(1,1,1),RectSize=Vector2(240,240)},
            SpriteGUIRendererComponent={Color=Color(1,1,1,1),FillAmount=1},
            CanvasGroupComponent={GroupAlpha=1},TextGUIRendererComponent={Text=''},
            UIBasicParticleComponent={plays=0}}
        e.UIBasicParticleComponent.Play=function(self) self.plays=self.plays+1 end
        e.UIBasicParticleComponent.Stop=function(self) self.stops=(self.stops or 0)+1 end
        e.Children={ToTable=function() local list={} for _,c in ipairs(e.order) do if not c.destroyed then table.insert(list,c) end end return list end}
        function e:AddChild(child) self.children[child.Name]=child; table.insert(self.order,child); child.Parent=self; return child end
        function e:GetChildByName(n)
            if self.children[n]==nil and not self.strict then self:AddChild(newEntity(n)) end
            return self.children[n]
        end
        function e:ConnectEvent(kind,fn) self.handlers[kind]=fn; return kind end
        function e:DisconnectEvent(kind) self.handlers[kind]=nil end
        return e
    end
    cues={}; loops={}; stops=0; shakes={}; stoppedGroups={}
    function count(cue) local n=0 for _,c in ipairs(cues) do if c==cue then n=n+1 end end return n end
    _ScreenShakePresenterLogic={PlayLocalGated=function(_,target,key) table.insert(shakes,key) return true end}
    _AudioCueLogic={Play=function(_,cue) table.insert(cues,cue) return true end,
        StartLoop=function(_,cue,owner) table.insert(loops,cue) return true end,
        StopLoop=function() stops=stops+1 end, StopGroups=function(_,groups) table.insert(stoppedGroups,groups) end}
    _UIMotionRunnerSupportLogic={Ease=function(_,kind,p) return math.max(0,math.min(1,p)) end}
    _UtilLogic.ElapsedSeconds=100
    _UILogic={ScreenToLocalUIPosition=function(_,point) return point end, SetSiblingIndex=function() end}
    _UIPresentationOverlayOrderLogic={EnsureGlobalOrder=function() return true end}
    stageFits=0
    _UIViewportLayoutLogic={FitStage=function() stageFits=stageFits+1 end}
    _UIScreenStateLogic={CurrentScreen='PRODUCT_HOME'}
    idle=true; uncovered=true; rewardOpen=false; reduced=false; introBlocking=false
    _UITransitionStatusLogic={IsIdle=function() return idle end}
    _OnboardingPresentationGateLogic={IsScreenUncovered=function() return uncovered end,
        IsIntroBlocking=function(_,screen) return introBlocking end, HelpOpen=false}
    _RewardAcquireOverlayLogic={IsOpen=function() return rewardOpen end}
    _ClientDisplaySettingsLogic={IsReducedMotion=function() return reduced end, StatLabel=function(_,k) return string.upper(k) end}
    _PresentationCopyCatalogLogic={Text=function(_,k) return k end,
        FormatLegacy=function(_,t,args) return t..':'..table.concat(args,',') end}
    _ExpeditionHeaderUILogic={ExpeditionName='Blue'}
    _CharacterPersonalityDisplaySupportLogic={FormatDisplayName=function(_,s,base) return base end,
        PersonalityNameFromSnapshot=function() return 'bold' end, PersonalityDescriptionFromSnapshot=function() return 'desc' end}
    preloads={}; applied=0
    _AvatarAppearanceUILogic={PreloadAppearance=function(_,a,cb) table.insert(preloads,cb) end,
        Apply=function() applied=applied+1 end, IsApplied=function() return true end}
    _FacilityPresentationRuleCatalogLogic={GetNumber=function() return 0.08 end}
    filled={}
    _RecruitRevealContentPresenterLogic={
        BandIndex=function(_,reveal) return reveal.bandIndex or 1 end, BandColor=function() return Color(0.6,0.4,0.9,1) end,
        GlowColor=function(_,c) return c end, RadarMaximum=function() return 20 end, BandId=function() return 'RARE' end,
        Fill=function(_,view,model) table.insert(filled,model) end, TintChildren=function() end,
        Tint=function(_,e,c,a) e.SpriteGUIRendererComponent.Color=Color(c.r,c.g,c.b,a) end,
        RenderRating=function(_,r,ability,potential,final) return final and 3 or 0 end, RenderRadar=function() end,
        ResetSession=function() end,
        GeneralSkillEntry=function(_,i) return {skillId='s'..i, name='skill'..i} end}
'''

UI_SETUP = r'''
    ui=_RecruitRevealUILogic
    for _,k in ipairs({'ScreenRoot','Dim','Intro','Envelope','EnvelopeTrail','EnvelopeRays','EnvelopeLeak','EnvelopeTorn',
        'EnvelopeStrip','EnvelopeCurl','EnvelopeSeal','EnvelopeScraps','TearTouch','EnvelopeHand','HeadlineGroup',
        'PromptGroup','Reveal','Burst','Contract','Avatar','Ribbon','Lines','Signature','Stamp','Info','Rating','Radar',
        'Confirm','HintGroup','Particle','Skip','ScreenFlash','SkillTooltip'}) do ui[k]=newEntity(k) end
    ui.SkillTooltip.Enable=false
    for i=1,5 do ui.Info:GetChildByName('General'):GetChildByName('Slot'..i) end
    for i=1,6 do ui.EnvelopeScraps:GetChildByName('Scrap'..i) end
    ui.HeadlineText={Text=''}; ui.PromptText={Text=''}; ui.HintText={Text=''}
    ui:OnBeginPlay()
    function step(dt) _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+dt; ui:OnUpdate(dt) end
    function runUntil(phase,limit)
        for i=1,(limit or 400) do
            if (phase==nil and ui.Active==nil) or (ui.Active~=nil and ui.Active.phase==phase) then return true end
            step(0.05)
        end
        return (phase==nil and ui.Active==nil) or (ui.Active~=nil and ui.Active.phase==phase)
    end
    function touch(surface,kind,x) surface.handlers[kind]({TouchPoint=Vector2(x,0)}) end
    closed=0
    function reveal(id,band) return {characterId=id,bandIndex=band or 2,potential=86,ability=72,appearance={bodyRuid='b'},
        stats={str=10,agi=8,int=6,vit=9,sense=7,luck=5},skillSlots={slot1='s1'}} end
    function enqueue(id,band) return ui:Enqueue(reveal(id,band),{source='SCOUT',onClosed=function() closed=closed+1 end}) end
'''


class RecruitRevealFlowRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.lua.execute(STUBS)
        self.h.load_class('RecruitRevealIntroPresenterLogic')
        self.h.load_class('RecruitRevealUILogic')
        self.h.lua.execute(UI_SETUP)

    def test_envelope_tear_runs_every_phase_once_and_closes(self):
        self.h.lua.execute('''
            assert(enqueue('c1',4)); step(0.05)
            assert(ui.Active.phase=='ENTER' and ui.ScreenRoot.Enable and count('RECRUIT_WHOOSH')==1)
            assert(filled[1].expeditionName=='Blue' and filled[1].bandId=='RARE')
            assert(runUntil('WAIT') and #loops==1 and loops[1]=='RECRUIT_HEARTBEAT')
            assert(ui.PromptText.Text=='ui.recruit.prompt.envelope')
            local heartbeatStops=stops
            touch(ui.TearTouch,'down',0)
            for x=20,600,20 do touch(ui.TearTouch,'drag',x) end
            -- Dragging back pulls the tear shut again; a paper tick for every 8% notch crossed either way, and
            -- the strip follows on the next frame.
            touch(ui.TearTouch,'drag',500); step(0.05)
            assert(math.abs(ui.Active.progress-500/760)<1e-6 and ui.EnvelopeStrip.SpriteGUIRendererComponent.FillAmount<0.4)
            assert(count('RECRUIT_PAPER_TICK_A')+count('RECRUIT_PAPER_TICK_B')==10)
            touch(ui.TearTouch,'up',500); assert(ui.Active.phase=='AUTO')
            assert(runUntil('OPENED') and count('RECRUIT_TEAR_DONE')==1)
            -- Purple keeps its jolt/flash; tearing only emits the paper sound.
            assert(#shakes==1 and shakes[1]=='RECRUIT_OPEN_RARE' and count('REWARD_OVERLAY_OPEN')==0)
            assert(ui.ScreenFlash.SpriteGUIRendererComponent.Color.a>0.3)
            assert(runUntil('BURST') and count('RECRUIT_BURST')==0 and count('RECRUIT_SHIMMER')==0 and stops>heartbeatStops)
            assert(#shakes==1 and ui.Particle.UIBasicParticleComponent.plays==1)
            assert(ui.Particle.UIBasicParticleComponent.ParticleCount==2)
            preloads[1](true); assert(applied==1)
            assert(runUntil('SETTLED'))
            assert(count('RECRUIT_BURST')==1 and count('RECRUIT_STAMP')==0 and count('RECRUIT_SIGN')==0 and count('UI_REWARD_FANFARE')==0)
            assert(count('RECRUIT_STAR_POP')==0 and count('RECRUIT_PAPER_UNFOLD')==0 and ui.Avatar.Enable and ui.Confirm.Enable)
            assert(ui.Signature.SpriteGUIRendererComponent.FillAmount==1)
            ui.Confirm.handlers.click(); assert(ui.Active.phase=='CLOSING')
            assert(runUntil(nil) and closed==1 and not ui.ScreenRoot.Enable)
        ''')

    def test_short_tear_stays_and_resumes_from_where_it_stopped(self):
        self.h.lua.execute('''
            assert(enqueue('t1',1)); step(0.05); assert(runUntil('WAIT'))
            -- Below the 65% commit point the torn part stays put; the next grab carries on from there.
            touch(ui.TearTouch,'down',0); touch(ui.TearTouch,'drag',304); touch(ui.TearTouch,'up',304)
            assert(ui.Active.phase=='WAIT' and math.abs(ui.Active.progress-0.4)<1e-6)
            step(0.05); step(0.05); assert(ui.Active.phase=='WAIT' and math.abs(ui.Active.progress-0.4)<1e-6)
            touch(ui.TearTouch,'down',0); touch(ui.TearTouch,'drag',200); touch(ui.TearTouch,'enddrag',200)
            assert(ui.Active.phase=='AUTO' and ui.Active.autoFrom>0.65 and ui.Active.autoFrom<0.7)
            -- The rest of the strip rips off by itself; a grab meanwhile does not take it back.
            touch(ui.TearTouch,'down',0); assert(not ui.Active.dragging)
            assert(runUntil('OPENED') and ui.Active.progress==1 and count('RECRUIT_TEAR_DONE')==1)
            -- Grey keeps its gentle visuals and plays the same card fanfare as every band.
            assert(#shakes==0 and count('REWARD_OVERLAY_OPEN')==0 and ui.ScreenFlash.SpriteGUIRendererComponent.Color.a==0)
            assert(runUntil('SETTLED') and count('RECRUIT_BURST')==1 and count('RECRUIT_SHIMMER')==0 and count('UI_REWARD_FANFARE')==0)
            assert(#shakes==0 and ui.Particle.UIBasicParticleComponent.ParticleCount==1)
        ''')

    def test_light_follows_how_far_the_envelope_is_open(self):
        self.h.lua.execute('''
            assert(enqueue('l1',4)); step(0.05); assert(runUntil('WAIT'))
            local leak=ui.EnvelopeLeak.SpriteGUIRendererComponent
            local rays=ui.EnvelopeRays.SpriteGUIRendererComponent
            -- The seal is plain red wax, so nothing shows the band before the tear starts.
            local seal=ui.EnvelopeSeal.SpriteGUIRendererComponent.Color
            assert(seal.r>0.7 and seal.g<0.3 and seal.b<0.3)
            touch(ui.TearTouch,'down',0); touch(ui.TearTouch,'drag',76); step(0.05)
            -- A narrow tear lets out white light.
            assert(leak.Color.r>0.99 and leak.Color.g>0.99 and leak.Color.b>0.99 and rays.Color.a>0)
            local narrow=rays.Color.a
            touch(ui.TearTouch,'drag',684); step(0.05)
            -- Opened wide, the band colour (stub purple 0.6/0.4/0.9) takes over and the light grows.
            assert(math.abs(leak.Color.r-0.68)<1e-6 and math.abs(leak.Color.g-0.52)<1e-6 and math.abs(leak.Color.b-0.92)<1e-6)
            assert(rays.Color.a>narrow*5 and math.abs(rays.Color.r-0.68)<1e-6)
            -- Pulled shut again, the light goes out; letting go keeps the envelope waiting.
            touch(ui.TearTouch,'drag',-50); step(0.05)
            assert(ui.Active.progress==0 and leak.FillAmount==0 and rays.Color.a==0)
            touch(ui.TearTouch,'up',-50); assert(ui.Active.phase=='WAIT' and #shakes==0)
        ''')

    def test_hero_band_hits_harder_and_holds_the_beat(self):
        self.h.lua.execute('''
            assert(enqueue('h1',5)); step(0.05); assert(runUntil('WAIT'))
            -- One full drag finishes the tear at once; the hero opening keeps the stronger jolt.
            touch(ui.TearTouch,'down',0); touch(ui.TearTouch,'drag',760)
            assert(ui.Active.phase=='OPENED' and #shakes==1 and shakes[1]=='RECRUIT_OPEN_HERO')
            assert(count('REWARD_OVERLAY_OPEN')==0 and count('RECRUIT_STAMP')==0)
            assert(ui.ScreenFlash.SpriteGUIRendererComponent.Color.a>0.7)
            for i=1,10 do step(0.05) end
            assert(ui.Active.phase=='OPENED')
            -- The burst jolts the screen a second time and throws the most sparkle.
            assert(runUntil('BURST') and #shakes==2 and shakes[2]=='RECRUIT_OPEN_HERO')
            assert(count('RECRUIT_BURST')==0 and count('RECRUIT_SHIMMER')==0 and ui.Particle.UIBasicParticleComponent.ParticleCount==3)
            assert(runUntil('SETTLED') and count('RECRUIT_BURST')==1)
        ''')

    def test_back_skips_the_intro_then_closes(self):
        self.h.lua.execute('''
            assert(enqueue('s1',3)); step(0.05); assert(runUntil('WAIT'))
            -- Back during the intro skips straight to the finished contract with its one fanfare.
            assert(ui:HandleBack() and ui.Active.phase=='SETTLED' and not ui.Intro.Enable)
            assert(count('RECRUIT_STAMP')==0 and count('RECRUIT_SIGN')==0 and count('RECRUIT_BURST')==1)
            assert(ui:HandleBack() and ui.Active.phase=='CLOSING')
            assert(runUntil(nil) and closed==1 and not ui:HandleBack())
        ''')

    def test_frame_inside_a_skip_settles_only_once(self):
        self.h.lua.execute('''
            traces={}
            log=function(m) table.insert(traces,m) end
            assert(enqueue('k1',2)); step(0.05); assert(runUntil('WAIT'))
            -- Maker ran a frame in the middle of the skip; that frame settles first and the skip must not settle again.
            local apply=ui.ApplyReveal
            ui.ApplyReveal=function(self,active,t)
                apply(self,active,t)
                if t==self.SettleAt and not framed then framed=true; ui:OnUpdate(0.05) end
            end
            ui.Skip.handlers.click()
            local settled=0
            for _,m in ipairs(traces) do if string.find(m,'SETTLED serial=',1,true) then settled=settled+1 end end
            assert(framed and settled==1 and ui.Active.phase=='SETTLED' and ui.Confirm.Enable)
        ''')

    def test_reduced_motion_lands_on_the_settled_contract(self):
        self.h.lua.execute('''
            reduced=true; assert(enqueue('r1',5)); step(0.05)
            assert(ui.Active.phase=='SETTLED' and not ui.Intro.Enable and ui.Reveal.Enable)
            assert(ui.ScreenFlash.SpriteGUIRendererComponent.Color.a==0 and ui.Particle.UIBasicParticleComponent.plays==0)
            assert(#shakes==0)
            assert(count('RECRUIT_BURST')==1)
        ''')

    def test_all_bands_play_only_one_fanfare_when_card_appears_and_skip_keeps_it(self):
        self.h.lua.execute('''
            for band=1,5 do
                cues={}
                assert(enqueue('one_fanfare_'..band,band)); step(.05); assert(runUntil('WAIT'))
                touch(ui.TearTouch,'down',0); touch(ui.TearTouch,'drag',760)
                assert(ui.Active.phase=='OPENED' and count('RECRUIT_TEAR_DONE')==1)
                local afterTear=#cues
                assert(runUntil('BURST') and #cues==afterTear)
                local groups=stoppedGroups[#stoppedGroups]
                assert(groups.RECRUIT_FX and groups.RECRUIT_PAPER and groups.RECRUIT_STAR and groups.RECRUIT_SIGN)
                assert(runUntil('REVEAL') and count('RECRUIT_BURST')==0)
                step(.05)
                assert(ui.Contract.CanvasGroupComponent.GroupAlpha>0 and count('RECRUIT_BURST')==1)
                local groupStops=#stoppedGroups
                ui:Advance()
                assert(ui.Active.phase=='SETTLED' and #stoppedGroups==groupStops,'settle skip must not stop fanfare')
                for i=1,50 do step(.05) end
                assert(#cues==afterTear+1 and cues[#cues]=='RECRUIT_BURST','only the selected card fanfare may play after tearing')
                ui:Advance();assert(runUntil(nil) and closed==band)
                assert(stoppedGroups[#stoppedGroups].RECRUIT_FX,'closing cancels the reveal sound')
            end
        ''')

    def test_reveal_cue_uses_selected_orchestra_resource(self):
        import csv
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/AudioCueData.csv').open(encoding='utf-8-sig', newline='') as source:
            cues = {row['cueKey']: row for row in csv.DictReader(source)}
        self.assertEqual(cues['RECRUIT_BURST']['ruid'], '612db5a626d04ae194a4de97b6846c52')
        self.assertEqual(cues['RECRUIT_BURST']['ruid'], cues['RECRUIT_PREVIEW_03']['ruid'])
        self.assertEqual(cues['RECRUIT_BURST']['occupancyMs'], '3187')
        self.assertEqual(cues['RECRUIT_BURST']['loopAllowed'], 'false')

    def test_waits_for_dungeon_screens_transitions_and_item_overlay(self):
        self.h.lua.execute('''
            _UIScreenStateLogic.CurrentScreen='COMBAT'; assert(enqueue('g1')); step(0.05); assert(ui.Active==nil)
            _UIScreenStateLogic.CurrentScreen='PRODUCT_HOME'; rewardOpen=true; step(0.05); assert(ui.Active==nil)
            rewardOpen=false; idle=false; step(0.05); assert(ui.Active==nil)
            idle=true; uncovered=false; step(0.05); assert(ui.Active==nil and ui:IsOpen())
            -- A first-entry card or the help overlay owns the screen first, as it does for tutorial guidance.
            uncovered=true; introBlocking=true; step(0.05); assert(ui.Active==nil)
            introBlocking=false; _OnboardingPresentationGateLogic.HelpOpen=true; step(0.05); assert(ui.Active==nil)
            _OnboardingPresentationGateLogic.HelpOpen=false; step(0.05)
            assert(ui.Active~=nil and ui.Active.item.reveal.characterId=='g1')
        ''')

    def test_back_landing_inside_a_skip_is_not_rewound(self):
        self.h.lua.execute('''
            traces={}
            log=function(m) table.insert(traces,m) end
            assert(enqueue('b1',2)); step(0.05); assert(runUntil('WAIT'))
            -- Maker delivered Back while the skip was still inside StartBurst: frames moved the burst on and
            -- Back settled the contract; the skip's own jump must not rewind it to REVEAL and settle again.
            local apply=ui.ApplyReveal
            ui.ApplyReveal=function(self,active,t)
                apply(self,active,t)
                if t==0 and not framed then framed=true; ui:OnUpdate(0.1); ui:OnUpdate(0.1); assert(ui:HandleBack()) end
            end
            ui.Skip.handlers.click()
            local settled=0
            for _,m in ipairs(traces) do if string.find(m,'SETTLED serial=',1,true) then settled=settled+1 end end
            assert(framed and settled==1 and ui.Active.phase=='SETTLED')
            assert(ui:HandleBack() and ui.Active.phase=='CLOSING')
            ui:JumpToSettled(ui.Active); assert(ui.Active.phase=='CLOSING')
        ''')

    def test_general_skill_slots_show_their_card_on_hover_and_hide_on_close(self):
        self.h.lua.execute('''
            assert(enqueue('g5',2)); step(0.05); assert(runUntil('WAIT'))
            assert(ui:HandleBack() and ui.Active.phase=='SETTLED')
            local slot=ui.Info:GetChildByName('General'):GetChildByName('Slot3')
            slot.handlers.enter()
            assert(ui.SkillTooltip.Enable and shownSkills[#shownSkills].skillId=='s3' and ui.HoveredSkillSlot==3)
            -- The card follows the pointer every frame while the slot stays hovered.
            local moves=tipMoves; step(0.05); assert(tipMoves==moves+1)
            -- Leaving another slot does not hide the card owned by the hovered one.
            ui.Info:GetChildByName('General'):GetChildByName('Slot2').handlers.exit()
            assert(ui.SkillTooltip.Enable)
            slot.handlers.exit(); assert(not ui.SkillTooltip.Enable and ui.HoveredSkillSlot==0)
            -- A desktop press does not open it; a mobile tap does.
            slot.handlers.down(); assert(not ui.SkillTooltip.Enable)
            mobile=true; slot.handlers.down(); assert(ui.SkillTooltip.Enable)
            assert(ui:HandleBack() and runUntil(nil) and not ui.SkillTooltip.Enable and ui.HoveredSkillSlot==0)
        ''')

    def test_late_avatar_and_failing_callback_never_break_the_queue(self):
        self.h.lua.execute('''
            ui:Enqueue(reveal('a1'),{source='SCOUT',onClosed=function() error('caller failed') end})
            assert(enqueue('a2')); step(0.05)
            local stale=preloads[1]
            assert(ui:HandleBack() and ui:HandleBack()); assert(runUntil(nil,40))
            assert(#security_error_logs==1 and ui:IsOpen())
            step(0.05); assert(ui.Active.item.reveal.characterId=='a2')
            stale(true); assert(applied==0 and ui.Active.avatar=='LOADING')
            preloads[2](false); assert(ui.Active.avatar=='FAILED')
            assert(ui:HandleBack() and ui:HandleBack()); assert(runUntil(nil,40) and closed==1 and not ui:IsOpen())
        ''')


class RecruitArrivalAndContentRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.lua.execute(STUBS)
        self.h.lua.execute('''
            bands={{bandId='LOW',potentialMin=60},{bandId='MID',potentialMin=70},{bandId='HIGH',potentialMin=80},
                {bandId='RARE',potentialMin=85}}
            _CharacterGenerationCatalogLogic={GetScoutBandCount=function() return #bands end,
                GetScoutBand=function(_,i) return bands[i] end}
            spawned=0
            _ExpeditionMaintenancePresenterLogic={RenderRadarStrips=function() end, PlaceRadarStrip=function() end,
                SpawnRadarStrip=function(_,parent,name) spawned=spawned+1; return parent:AddChild(newEntity(name)) end}
        ''')
        self.h.load_class('RecruitArrivalPresentationLogic')
        self.h.lua.globals()._RecruitRevealContentPresenterLogic = None
        self.h.load_class('RecruitRevealContentPresenterLogic')

    def test_market_arrival_carries_its_scout_band_to_the_client_once(self):
        self.h.lua.execute('''
            local arrival=_RecruitArrivalPresentationLogic
            arrival:PushArrivals({PlayerComponent={UserId='u1'}},{{characterId='MARKET_1',potential=86,ability=70,
                stats={str=9},displayName='Mina',ignored='x'},{characterId='MARKET_2',potential=50},
                {characterId='MARKET_3',potential=90}})
            local got=arrival:TakeArrivals()
            assert(#got==3 and got[1].bandIndex==4 and got[1].bandId=='RARE' and got[1].ignored==nil)
            assert(got[2].bandIndex==1 and got[2].bandId=='LOW' and arrival:TakeArrivals()==nil)
            -- Potential 90 is part of the purple 85~90 band.
            assert(got[3].bandIndex==4 and got[3].bandId=='RARE')
            arrival:PushArrivals({},{{characterId='x'}}); assert(arrival:TakeArrivals()==nil)
        ''')

    def test_join_line_does_not_repeat_the_expedition_noun(self):
        self.h.lua.execute('''
            local p=_RecruitRevealContentPresenterLogic
            local copy={['ui.recruit.contract.noun']='원정대',['ui.recruit.contract.join']='%s 원정대 입단',
                ['ui.recruit.contract.join_named']='%s 입단',['ui.recruit.contract.join_default']='원정대 입단'}
            _PresentationCopyCatalogLogic.Text=function(_,k) return copy[k] or k end
            _PresentationCopyCatalogLogic.FormatLegacy=function(_,t,args) return (string.gsub(t,'%%s',args[1])) end
            assert(p:JoinLine('푸른별')=='푸른별 원정대 입단')
            assert(p:JoinLine('튜토리얼원정대')=='튜토리얼원정대 입단' and p:JoinLine('푸른별 원정대')=='푸른별 원정대 입단')
            assert(p:JoinLine('원정대')=='원정대 입단' and p:JoinLine('')=='원정대 입단')
            copy['ui.recruit.contract.noun']='Expedition'; copy['ui.recruit.contract.join']='Joins the %s Expedition'
            copy['ui.recruit.contract.join_named']='Joins %s'
            assert(p:JoinLine('Blue expedition')=='Joins Blue expedition' and p:JoinLine('Blue')=='Joins the Blue Expedition')
        ''')

    def test_band_lookup_and_radar_scale(self):
        self.h.lua.execute('''
            local p=_RecruitRevealContentPresenterLogic
            assert(p:BandIndex({potential=86},bands)==4 and p:BandIndex({potential=90},bands)==4)
            assert(p:BandIndex({potential=59},bands)==1 and p:BandIndex({potential=95,bandIndex=2},bands)==2)
            -- A band index above the scout table stays purple; only a hero id reaches the orange band.
            assert(p:BandIndex({potential=90,bandIndex=5},bands)==4 and p:BandIndex({potential=70,heroId='hero_1'},bands)==5)
            assert(p:BandId({heroId='hero_1'},bands,5)=='HERO' and p:BandId({},bands,9)=='RARE')
            assert(p:BandId({},bands,3)=='HIGH' and p:BandId({bandId='rare'},bands,1)=='RARE')
            local grades={}
            _ItemGradePresentationLogic={GradeColorHex=function(_,key) table.insert(grades,key) return '#FFFFFF' end}
            p:BandColor(1); p:BandColor(4); p:BandColor(5)
            assert(grades[1]=='COMMON' and grades[2]=='LEGENDARY' and grades[3]=='ULTIMATE')
            assert(p:RadarMaximum({str=7})==20 and p:RadarMaximum({str=21,agi=3})==30)
        ''')

    def test_concave_hexagon_fill_uses_two_spans_and_reuses_rows(self):
        self.h.lua.execute('''
            local p=_RecruitRevealContentPresenterLogic
            local radar=newEntity('Radar',true); local layer=radar:AddChild(newEntity('Fill',true))
            local values={str=20,agi=20,int=20,vit=2,sense=20,luck=20}
            local points={}
            for i,key in ipairs(p:AxisKeys()) do
                local a=math.pi/2+(i-1)*math.pi/3; local r=120*values[key]/20
                points[i]=Vector2(math.cos(a)*r,math.sin(a)*r)
            end
            p:FillRadar(radar,points,120,Color(1,0,0,0.4))
            assert(spawned==96)
            local doubles=0
            for row=1,48 do
                local a=layer.children['Row'..row..'_1']; local b=layer.children['Row'..row..'_2']
                if a.Enable and b.Enable then doubles=doubles+1 end
                if b.Enable then assert(a.Enable) end
            end
            assert(doubles>0)
            -- A new session re-finds the authored rows instead of stacking a second set.
            p:ResetSession(); p:FillRadar(radar,points,120,Color(1,0,0,0.4)); assert(spawned==96)
        ''')


class RewardAcquireOverlayRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.lua.execute(STUBS)
        self.h.lua.execute('''
            _RewardIconStripPresenterLogic={FormatAmount=function(_,n) return 'x'..n end, IconRuid=function() return 'icon' end,
                FallbackIconRuid='fallback', EntriesFromRewardJson=function() return {} end}
            _GrowthItemCatalogLogic={GetSnapshot=function() return {} end, ItemName=function(_,c,id) return id..'-name' end,
                GetSkillStoneVisual=function(_,id) if id=='skill_stone.fire' then return {skillId='skill_fire'} end end}
            _PresentationAssetCatalogLogic={GetSkillDisplayName=function(_,id) return id=='skill_fire' and 'Fireball' or '' end}
            _ItemGradePresentationLogic={ResolveGrade=function() return 'RARE' end, GradeColorHex=function() return '#FFFFFF' end}
            _SkillStoneIconPresentationLogic={Clear=function() end, Apply=function() end}
            ImageType={Simple=0}; PreserveSpriteType={None=0}
            function DataRef(v) return v end
            destroyed=0
            _EntityService={Destroy=function(_,e) e.destroyed=true; destroyed=destroyed+1 end}
            _SpawnService={SpawnByEntity=function(_,template,name,pos,parent)
                local clone=parent:AddChild(newEntity(name))
                for _,n in ipairs({'Body','Glow','Sparkle','Info'}) do clone:GetChildByName(n) end
                return clone end}
        ''')
        self.h.load_class('RewardAcquireCardPresenterLogic')
        self.h.load_class('RewardAcquireOverlayLogic')
        self.h.lua.execute('''
            o=_RewardAcquireOverlayLogic
            for _,k in ipairs({'ScreenRoot','Dim','ScreenFlash','Stage','Burst','Band','Flash','Ribbon','Items','Particle'}) do o[k]=newEntity(k) end
            o.Template=o.Items:AddChild(newEntity('Template'))
            o.TitleText={Text=''}; o.HintText={Text='',Entity=newEntity('Hint')}
            o:OnBeginPlay()
        ''')

    def test_cards_merge_pop_once_and_clear_on_close(self):
        self.h.lua.execute('''
            assert(o:Show({{itemId='potion',amount=2},{itemId='potion',amount=3},{itemId='sword',amount=1,kind='EQUIPMENT'},
                {itemId='sword',amount=1,kind='EQUIPMENT'}},'TEST'))
            assert(not o:Show({{itemId='none',amount=0}},'EMPTY'))
            o:OnUpdate(0.05)
            assert(o.Active~=nil and #o.Active.views==3 and o.ScreenRoot.Enable and count('REWARD_OVERLAY_OPEN')==1)
            local first=o.Items.children['Card1']
            assert(first.children['Body'].children['Count'].TextGUIRendererComponent.Text=='x5')
            for i=1,12 do o:OnUpdate(0.05) end
            assert(count('REWARD_ITEM_POP')==1 and o.Particle.UIBasicParticleComponent.plays==1)
            o.Dim.handlers.click(); assert(o.Active.t==_RewardAcquireCardPresenterLogic.InteractiveAt)
            o.Dim.handlers.click(); assert(o.Active.closing)
            for i=1,10 do o:OnUpdate(0.05) end
            assert(o.Active==nil and not o.ScreenRoot.Enable and destroyed==3 and not o.Template.destroyed)
        ''')

    def test_skill_stone_card_is_named_by_its_skill(self):
        self.h.lua.execute('''
            local cards=_RewardAcquireCardPresenterLogic:BuildCards({{itemId='skill_stone.fire',amount=1},{itemId='potion',amount=1}})
            local names={}
            for _,c in ipairs(cards) do names[c.itemId]=c.name end
            assert(names['skill_stone.fire']=='Fireball', tostring(names['skill_stone.fire']))
            assert(names['potion']=='potion-name', tostring(names['potion']))
        ''')

    def test_overflow_folds_into_a_summary_card(self):
        self.h.lua.execute('''
            local entries={}
            for i=1,35 do table.insert(entries,{itemId='item'..i,amount=1}) end
            o:Show(entries,'BULK'); o:OnUpdate(0.05)
            assert(#o.Active.views==30)
            local last=o.Items.children['Card30']
            assert(last.children['Body'].children['Count'].TextGUIRendererComponent.Text=='+6')
        ''')

    def test_catalog_failure_is_rejected_without_opening_or_queuing(self):
        self.h.lua.execute('''
            _GrowthItemCatalogLogic.GetSnapshot=function()error('catalog unavailable')end
            assert(not o:ShowDelayed({{itemId='gold',amount=30000}},'LEAGUE_CHEST',0.6))
            assert(not o:IsOpen() and not o.ScreenRoot.Enable)
        ''')

    def test_particle_failure_aborts_once_and_next_reward_can_open(self):
        self.h.lua.execute('''
            local attempts=0
            o.Particle.UIBasicParticleComponent.Play=function() attempts=attempts+1;error('effect unavailable')end
            assert(o:Show({{itemId='gold',amount=30000}},'LEAGUE_CHEST'))
            o:OnUpdate(0.05)
            for i=1,100 do o:OnUpdate(0.05) end
            assert(attempts==1 and o.Active==nil and not o:IsOpen() and not o.ScreenRoot.Enable)
            assert(destroyed==1 and not o.Template.destroyed)
            o.Particle.UIBasicParticleComponent.Play=function() end
            assert(o:Show({{itemId='potion',amount=2}},'NEXT'));o:OnUpdate(0.05)
            assert(o.Active~=nil and o.ScreenRoot.Enable)
        ''')

    def test_skip_failure_releases_overlay_input(self):
        self.h.lua.execute('''
            o:Show({{itemId='gold',amount=1000}},'LEAGUE_CHEST');o:OnUpdate(0.05)
            _RewardAcquireCardPresenterLogic.ApplyFrame=function()error('card gone')end
            o:OnDimClicked()
            assert(o.Active==nil and not o.ScreenRoot.Enable and not o:IsOpen() and destroyed==1)
        ''')

    def test_broken_card_is_discarded_without_repeating_frame_errors(self):
        self.h.lua.execute('''
            o:Show({{itemId='gold',amount=1000}},'LEAGUE_CHEST');o:OnUpdate(0.05)
            o.Active.views[1].entity.CanvasGroupComponent=nil
            local draw=_RewardAcquireCardPresenterLogic.ApplyFrame
            local attempts=0
            _RewardAcquireCardPresenterLogic.ApplyFrame=function(self,...)
                attempts=attempts+1;return draw(self,...)
            end
            for i=1,100 do o:OnUpdate(0.05) end
            assert(attempts==1 and o.Active==nil and not o.ScreenRoot.Enable and destroyed==1)
        ''')

    def test_partial_layout_failure_cleans_created_cards(self):
        self.h.lua.execute('''
            local spawn=_SpawnService.SpawnByEntity
            local attempts=0
            _SpawnService.SpawnByEntity=function(self,...)
                attempts=attempts+1
                if attempts==2 then error('clone unavailable') end
                return spawn(self,...)
            end
            o:Show({{itemId='gold',amount=1000},{itemId='potion',amount=2}},'LEAGUE_CHEST')
            o:OnUpdate(0.05)
            assert(attempts==2 and destroyed==1 and not o:IsOpen() and not o.ScreenRoot.Enable)
        ''')


if __name__ == '__main__':
    unittest.main()
