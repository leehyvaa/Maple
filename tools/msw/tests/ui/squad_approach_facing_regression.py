"""Both approaching squads face their movement and keep that facing on arrival."""
import csv
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class SquadApproachFacing(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('ManualExplorationEncounterScenePresenterLogic')
        self.lua = self.h.lua
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/ManualActorLayoutData.csv').open(
                encoding='utf-8-sig', newline='') as stream:
            rows = list(csv.DictReader(stream))
        self.lua.globals().authoredLayouts = self.lua.table_from({
            row['layoutId'] + ':' + row['slotId']: {'x': float(row['x']), 'y': float(row['y'])}
            for row in rows}, recursive=True)
        self.lua.execute('''
            function Vector2(x,y) return {x=x,y=y} end
            MapleAvatarBodyActionState={Walk='Walk',Stand='Stand'}
            function actor(name)
                return {Name=name,Enable=true,AvatarGUIRendererComponent={FlipX=false},
                    UITransformComponent={anchoredPosition=Vector2(0,0)}}
            end
            _UtilLogic.ElapsedSeconds=0
            nextTimer=0; timers={}; preloadCallbacks={}
            _TimerService={SetTimerRepeat=function(_,callback)
                nextTimer=nextTimer+1;timers[nextTimer]=callback;return nextTimer end,
                ClearTimer=function(_,id) timers[id]=nil end}
            _ManualExplorationPresentationCatalogLogic={
                GetLayoutItem=function(_,layout,slot) return authoredLayouts[layout..':'..slot] end,
                GetInteger=function() return 0 end,
                GetNumber=function() return 1.8 end,
                GetSharedWalkPlayRate=function() return 1 end,
                GetSharedMotionTickSeconds=function() return 1/60 end}
            _ManualExplorationMapGraphPresenterLogic={SupportApplyPartyActivityAppearances=function() end}
            _AvatarAppearanceUILogic={GetSessionGeneration=function() return 1 end,
                PreloadAppearances=function(_,appearances,callback)
                    if callback then table.insert(preloadCallbacks,callback) end end,
                Apply=function(entity,appearance) end}
            _ManualExplorationMapPresenterLogic={ApplyEncounter=function() end}
            -- 6ca8250e: the approach advances only while the manual dungeon owns the screen.
            _UIScreenStateLogic={CurrentLayer='BASE',CurrentScreen='MANUAL_DUNGEON'}
            presenter=_ManualExplorationEncounterScenePresenterLogic
            context={GatherGuardian=actor('ally1'),GatherScout=actor('ally2'),GatherMage=actor('ally3'),
                EncounterRival1=actor('rival1'),EncounterRival2=actor('rival2'),EncounterRival3=actor('rival3'),
                ScreenRoot={Enable=true},EncounterRoot={Enable=false}}
            elapsed=0; timer=0; ready=false
            context.GetSessionActive=function() return true end
            context.GetEncounterSceneKey=function() return 'fixture' end
            context.GetEncounterSceneTimerId=function() return timer end
            context.SetEncounterSceneTimerId=function(value) timer=value end
            context.GetEncounterSceneElapsed=function() return elapsed end
            context.SetEncounterSceneElapsed=function(value) elapsed=value end
            context.SetEncounterSceneReady=function(value) ready=value end
            context.SetEncounterChoiceButtonsVisible=function() end
            context.PlayAvatarBodyState=function(entity,state) entity.motion=state end
            presenter:Install('fixture',context)
            allies={context.GatherGuardian,context.GatherScout,context.GatherMage}
            rivals={context.EncounterRival1,context.EncounterRival2,context.EncounterRival3}
            dto={encounter={otherPartyId='fixture-rival',memberAppearances={{},{},{}},retreatAvailable=true}}
            layout=presenter:SupportComputeSquadApproachLayout(dto)
            function start()
                presenter:SupportStartSquadApproachAnimation('fixture',dto,layout,'fixture')
            end
            function checkFacing()
                for index,entity in ipairs(allies) do
                    assert(layout.allyTarget[index]>layout.allyStart[index])
                    assert(entity.AvatarGUIRendererComponent.FlipX,
                        'right-moving ally faces away from rival')
                end
                for index,entity in ipairs(rivals) do
                    assert(layout.rivalTarget[index]<layout.rivalStart[index])
                    assert(not entity.AvatarGUIRendererComponent.FlipX,
                        'left-moving rival faces away from ally')
                end
            end
            function advance(seconds)
                _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+seconds
                local current={};for id,callback in pairs(timers) do current[id]=callback end
                for _,callback in pairs(current) do callback() end
            end
        ''')

    def test_start_faces_toward_opponent_with_real_layout(self):
        self.lua.execute('''
            start();checkFacing()
            for _,entity in ipairs(allies) do assert(entity.motion==MapleAvatarBodyActionState.Walk) end
            for _,entity in ipairs(rivals) do assert(entity.motion==MapleAvatarBodyActionState.Walk) end
        ''')

    def test_tick_and_arrival_keep_facing_and_original_positions(self):
        self.lua.execute('''
            start();advance(0.9);checkFacing();assert(not ready)
            for index,entity in ipairs(allies) do
                assert(entity.UITransformComponent.anchoredPosition.x==
                    (layout.allyStart[index]+layout.allyTarget[index])/2)
            end
            for index,entity in ipairs(rivals) do
                assert(entity.UITransformComponent.anchoredPosition.x==
                    (layout.rivalStart[index]+layout.rivalTarget[index])/2)
            end
            advance(0.9);checkFacing();assert(ready and timer==0 and next(timers)==nil)
            for index,entity in ipairs(allies) do
                assert(entity.UITransformComponent.anchoredPosition.x==layout.allyTarget[index])
                assert(entity.motion==MapleAvatarBodyActionState.Stand)
            end
            for index,entity in ipairs(rivals) do
                assert(entity.UITransformComponent.anchoredPosition.x==layout.rivalTarget[index])
                assert(entity.motion==MapleAvatarBodyActionState.Stand)
            end
        ''')

    def test_delayed_appearance_completion_preserves_inward_facing(self):
        self.lua.execute('''
            start();advance(0.9)
            assert(#preloadCallbacks==1);preloadCallbacks[1]();checkFacing()
            for _,entity in ipairs(rivals) do assert(entity.Enable) end
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
