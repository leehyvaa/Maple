"""Run hazard assertions against authored mLua with explicit UI and clock test ports.

These checks do not replace Maker type checking or runtime UI verification.
"""
import csv
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class MiniGameHazardRegression(unittest.TestCase):
    def test_hazard_geometry_gestures_and_protection(self):
        h = create_harness()
        lua = h.lua
        lua.execute('''
        function Vector2(x,y) return {x=x,y=y} end
        function Vector3(x,y,z) return {x=x,y=y,z=z} end
        function Color(r,g,b,a) return {r=r,g=g,b=b,a=a} end
        _PresentationCopyCatalogLogic={Text=function(self,key) return key end}
        _UILogic={ScreenToLocalUIPosition=function(self,point,transform) return point end}
        _InputService={pressed={},IsKeyPressed=function(self,key) return self.pressed[key]==true end}
        KeyboardKey={LeftArrow=276,RightArrow=275,UpArrow=273,DownArrow=274,A=97,D=100,W=119,S=115}
        _ManualExplorationArrowPresenterLogic={Begin=function()end}
        ''')
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/ManualPresentationRuleData.csv').open( encoding='utf-8-sig', newline='') as f:
            data=list(csv.DictReader(f))

        rules={r['ruleId']: float(r['value']) for r in data}
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/ManualMiniGamePatternData.csv').open( encoding='utf-8-sig', newline='') as f:
            patterns=list(csv.DictReader(f))
        by_kind={}
        for r in patterns:
            row={k: (float(v) if k in ['cellIndex','initialX','initialY','speedPerSecond','respawnPhase'] and v else v) for k,v in r.items()}
            by_kind.setdefault(r['patternId'],[]).append(row)
        cat=lua.table()
        cat.GetNumber=lambda _,key:rules[key]
        cat.GetInteger=lambda _,key:int(rules[key])
        cat.GetPattern=lambda _,key:lua.table_from(by_kind[key],recursive=True)
        cat.GetPatternCount=lambda _,key:len(by_kind[key])
        cat.GetPatternItem=lambda _,key,index:lua.table_from(by_kind[key][int(index)-1],recursive=True)
        cat.GetLayoutItem=lambda _,key,item:lua.table_from({'x':0,'y':0})
        cat.GetColor=lambda _,key:lua.table_from({'r':0.2,'g':0.5,'b':0.5,'a':1})
        lua.globals()._ManualExplorationPresentationCatalogLogic=cat
        h.load_class('ManualExplorationMiniGameMotionLogic')
        h.load_class('ManualExplorationMiniGameHazardLogic')
        lua.execute('''
        local m=_ManualExplorationMiniGameMotionLogic
        local checks=0
        function check(condition,label)
         assert(condition,label)
         checks=checks+1
         print('PASS '..label)
        end
        check(m:SpikeCellAt(Vector2(-270,90))==1,'start center')
        check(m:SpikeCellAt(Vector2(-90,0))==6,'middle center')
        check(m:SpikeCellAt(Vector2(270,-90))==12,'finish center')
        check(m:SpikeCellAt(Vector2(360,0))==0,'outside rejected')
        local diagonal=m:ProjectSpikeSegment(Vector2(-270,90),Vector2(-90,0),1)
        check(diagonal.rejected and diagonal.step==1,'diagonal corner shortcut blocked')
        local jump=m:ProjectSpikeSegment(Vector2(-270,90),Vector2(270,-90),1)
        check(jump.rejected and not jump.complete,'multi-cell jump blocked')
        local p=Vector2(-270,90)
        local route={2,6,7,11,12}
        local step=1
        for _,cell in ipairs(route) do
         local frame=m:ProjectSpikeSegment(p,m:SpikeCellCenter(cell),step)
         check(not frame.rejected,'adjacent route '..cell)
         p=frame.position
         step=frame.step
        end
        check(step==6,'valid route complete')
        check(m:SweptArrowHit(Vector2(150,0),Vector2(-150,0),Vector2(0,0),Vector2(0,0),13,18),'fast arrow crossing hit')
        check(not m:SweptArrowHit(Vector2(150,60),Vector2(-150,60),Vector2(0,0),Vector2(0,0),13,18),'other lane no hit')
        check(m:SweptArrowHit(Vector2(0,0),Vector2(0,0),Vector2(-150,0),Vector2(150,0),13,18),'fast pointer crossing hit')
        check(not m:SweptArrowHit(Vector2(0,18),Vector2(0,46),Vector2(0,0),Vector2(0,0),13,18),'edge tangent excluded')
        check(m:ArrowInitialPosition(1,0).x==185 and m:ArrowInitialPosition(2,0).y==185
          and m:ArrowInitialPosition(3,0).x==-185 and m:ArrowInitialPosition(4,0).y==-185,'arrows enter all four edges of the square field')
        check(m:ArrowInitialPosition(1,1).y==185,'respawn rotates edge')
        local shot=m:AimArrow(1,0,Vector2(0,0),0,1)
        local late=m:AimArrow(1,0,Vector2(0,0),1,1)
        check(math.abs(late.velocity.x)>math.abs(shot.velocity.x),'pressure raises later shot speed')
        check(math.abs(shot.position.x*shot.velocity.y-shot.position.y*shot.velocity.x)<0.0001,'shot aims at captured target')
        local turned=m:StepArrow(shot,0.1,Vector2(0,100),Vector2(0,100),13,18)
        check(math.abs(turned.position.y-shot.position.y-shot.velocity.y*0.1)<0.0001,'fired arrow does not home')
        local outside=m:StepArrow({position=Vector2(-499,0),velocity=Vector2(-300,0)},0.1,Vector2(0,0),Vector2(0,0),13,18)
        check(outside.outside and not outside.hit,'offscreen retirement never sweeps across arena')
        check(not m:SweptArrowHit(Vector2(50,0),Vector2(50,0),Vector2(0,0),Vector2(0,0),13,18),'shaft overlap does not count as tip hit')
        local diagonalMove=m:StepArrowPlayer(Vector2(0,0),Vector2(1,1),0.1)
        check(math.abs(math.sqrt(diagonalMove.x^2+diagonalMove.y^2)-36)<0.0001,'diagonal speed normalized')
        local clamp=m:StepArrowPlayer(Vector2(150,150),Vector2(1,1),10)
        check(clamp.x==173 and clamp.y==173,'half-size player stays inside the square clearing')

        function entity()
         local e={Enable=true,UITransformComponent={anchoredPosition=Vector2(0,0),UIScale=Vector3(1,1,1)},SpriteGUIRendererComponent={},TextGUIRendererComponent={},children={}}
         function e:GetChildByName(name)
          if not self.children[name] then self.children[name]=entity() end
          return self.children[name]
         end
         return e
        end
        _TimerService={timers={},nextId=0}
        function _TimerService:SetTimerRepeat(fn,interval,delay) self.nextId=self.nextId+1;self.timers[self.nextId]=fn;return self.nextId end
        function _TimerService:ClearTimer(id) self.timers[id]=nil end
        _UtilLogic.ElapsedSeconds=0
        _ManualExplorationActivityPresenterLogic={BuildMiniGameView=function()return{revealSeconds=2}end}
        _ManualExplorationMiniGameTimingLogic={Feedback=function()end,SetProgress=function()end,SetLabel=function()end}
        _AudioCueLogic={Play=function()return true end}
        _EntityService={GetEntityByPath=function()return entity()end}
        _ManualExplorationMiniGameControllerLogic=nil
        function completion(v)
         return function(score)v.result=score;v.MiniGameKind='';_TimerService:ClearTimer(v.MiniGameTimerId)end
        end
        function facade(kind)
         local v={SessionActive=true,ScreenRoot=entity(),MiniGameKind=kind,MiniGameTimerId=0,_T={},SpikePanel=entity(),SpikeCursor=entity(),ArrowPanel=entity(),ArrowPlayer=entity(),MiniGameInstruction={},MiniGameScore={},ActiveActivity={displayUnits={minigameScoreMax=100}},arrows={},SpikePathStep=0,MiniGameHits=0,MiniGameElapsed=0,MiniGameDragLogged=false}
         function v:GetArrowEntity(i)if not self.arrows[i]then self.arrows[i]=entity()end return self.arrows[i]end
         -- Install the explicit-closure context so hazard methods read this fake view through it.
         _ManualExplorationMiniGameHazardLogic:Install('default', {
          GetTemp=function() return v._T end,
          GetActiveActivity=function() return v.ActiveActivity end,
          GetSessionActive=function() return v.SessionActive end,
          GetMiniGameKind=function() return v.MiniGameKind end,
          GetMiniGameTimerId=function() return v.MiniGameTimerId end,
          SetMiniGameTimerId=function(value) v.MiniGameTimerId=value end,
          GetSpikePathStep=function() return v.SpikePathStep end,
          SetSpikePathStep=function(value) v.SpikePathStep=value end,
          GetMiniGameHits=function() return v.MiniGameHits end,
          SetMiniGameHits=function(value) v.MiniGameHits=value end,
          GetMiniGameElapsed=function() return v.MiniGameElapsed end,
          SetMiniGameElapsed=function(value) v.MiniGameElapsed=value end,
          SetMiniGameDragLogged=function(value) v.MiniGameDragLogged=value end,
          GetArrowEntity=function(i) return v:GetArrowEntity(i) end,
          ScreenRoot=v.ScreenRoot, SpikePanel=v.SpikePanel, SpikeCursor=v.SpikeCursor,
          ArrowPanel=v.ArrowPanel, ArrowPlayer=v.ArrowPlayer,
          MiniGameInstruction=v.MiniGameInstruction, MiniGameScore=v.MiniGameScore,
         })
         return v
        end
        function tick(v,delta)
         _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+delta
         local fn=_TimerService.timers[v.MiniGameTimerId]
         if fn then fn()end
        end
        local hz=_ManualExplorationMiniGameHazardLogic
        local v=facade('SPIKE_PATH')
        hz:InitializeSpike('default',completion(v))
        hz:OnSpikeTouchDown('default',{TouchId=-1,TouchPoint=Vector2(-270,90)})
        check(not v._T.MiniGameHazard.drag,'preview input blocked')
        tick(v,2.1)
        hz:OnSpikeTouchDown('default',{TouchId=-1,TouchPoint=Vector2(-90,0)})
        hz:OnSpikeTouchUp('default',{TouchId=-1,TouchPoint=Vector2(-90,0)})
        check(not v._T.MiniGameHazard.drag and v.result==nil,'invalid start release does not submit')
        hz:OnSpikeTouchDown('default',{TouchId=-1,TouchPoint=Vector2(-270,90)})
        hz:OnSpikeDrag('default',{TouchId=-1,TouchPoint=Vector2(-90,0)})
        check(v._T.MiniGameHazard.recovering and v.SpikePathStep==1,'bad drag enters safe recovery')
        hz:OnSpikeDrag('default',{TouchId=-1,TouchPoint=Vector2(-270,90)})
        for _,cell in ipairs(route)do hz:OnSpikeDrag('default',{TouchId=-1,TouchPoint=m:SpikeCellCenter(cell)})end
        check(v.result==100,'full gesture submits maximum')
        local partial=facade('SPIKE_PATH')
        hz:InitializeSpike('default',completion(partial));tick(partial,2.1)
        hz:OnSpikeTouchDown('default',{TouchId=-1,TouchPoint=Vector2(-270,90)})
        hz:OnSpikeDrag('default',{TouchId=-1,TouchPoint=Vector2(-90,90)})
        hz:OnSpikeTouchUp('default',{TouchId=-1,TouchPoint=Vector2(-90,90)})
        check(partial.result==30,'release preserves two-step partial score')
        local ar=facade('ARROW_DODGE');hz:InitializeArrow('default',completion(ar));tick(ar,0.6)
        check(ar.MiniGameHits==0,'no unavoidable initial hit before warning')
        tick(ar,0.2)
        for _,arrow in ipairs(ar._T.MiniGameHazard.arrows)do arrow.delay=0;arrow.position=Vector2(0,0)end
        tick(ar,0.02)
        check(ar.MiniGameHits==1,'simultaneous arrows apply one hit')
        hz:ApplyArrowHit('default',ar._T.MiniGameHazard,2)
        check(ar.MiniGameHits==1,'protection blocks second immediate hit')
        tick(ar,0.64)
        check(ar.MiniGameHits==1,'protection lasts full interval')
        check(ar._T.MiniGameHazard.arrows[1].delay>0,'hit arrow reenters warning')
        for _,arrow in ipairs(ar._T.MiniGameHazard.arrows)do arrow.delay=100 end
        _InputService.pressed[KeyboardKey.D]=true
        tick(ar,0.1)
        _InputService.pressed={}
        check(math.abs(ar.ArrowPlayer.UITransformComponent.anchoredPosition.x-36)<0.0001,'timer consumes real keyboard direction')
        hz:OnArrowTouchDown('default',{TouchId=1,TouchPoint=Vector2(20,20)})
        hz:OnArrowDrag('default',{TouchId=2,TouchPoint=Vector2(100,100)})
        check(ar.ArrowPlayer.UITransformComponent.anchoredPosition.x==20,'second pointer cannot take control')
        hz:OnArrowTouchUp('default',{TouchId=1,TouchPoint=Vector2(20,20)})
        check(ar._T.MiniGameHazard.touchId==nil,'touch releases while keyboard timer continues')
        tick(ar,10)
        check(ar.MiniGameElapsed==6 and ar.result==80,'six seconds and twenty point penalty preserved')
        check(ar.MiniGameTimerId==0 and ar._T.MiniGameHazard.finished,'completion clears timer exactly once')
        local count=ar.MiniGameHits
        hz:OnArrowTouchDown('default',{TouchId=1,TouchPoint=Vector2(-200,0)})
        check(ar.MiniGameHits==count and ar.ArrowPlayer.UITransformComponent.anchoredPosition.x==20,'finished round ignores late input')
        local cancelled=facade('ARROW_DODGE');hz:InitializeArrow('default',completion(cancelled))
        local timer=cancelled.MiniGameTimerId
        cancelled.SessionActive=false
        tick(cancelled,1)
        check(_TimerService.timers[timer]==nil and cancelled.result==nil,'leaving screen cancels stale round')
        print('HAZARD_CHECKS='..checks)
        ''')


if __name__ == "__main__":
    unittest.main(verbosity=2)
