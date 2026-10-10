"""Exercise the actual row renderer and click gate across closed/open reuse."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness


class DispatchClosedDayRegression(unittest.TestCase):
    def test_closed_row_hides_details_blocks_selection_and_recovers(self):
        h = create_harness()
        h.load_class("ExpeditionDispatchUILogic", {
            "RenderDungeonButton", "IsDungeonAvailable", "IsDungeonLocked", "SelectDungeon"})
        h.lua.execute('''
            TextHorizontalAlignmentOption={Center=2}
            DateTime={UtcNow={Elapsed=0}}
            openToday=false
            _MutationSchedulePolicyLogic={IsDungeonOpenToday=function() return openToday end}
            _PresentationCopyCatalogLogic={Text=function(self,key)
                if key=='ui.dispatch.closed_day' then return '비개방 요일' end
                if key=='ui.dispatch.roster.recommended_power_prefix' then return '\\n권장 전투력 ' end
                return '고대 유적'
            end}
            local children={DungeonName={TextGUIRendererComponent={}},DungeonSummary={TextGUIRendererComponent={}}}
            local entity={TextGUIRendererComponent={},GetChildByName=function(self,k) return children[k] end}
            local button={Entity=entity}
            local view=_ExpeditionDispatchUILogic
            local dungeon={grade='MUTATION',dungeonId='DUN_MUT_RUINS',dungeonName='차원의 석문 유적',
                themeId='RUINS',nodeCount=59,recommendedPower=12000}
            view.VisibleDungeons={dungeon}
            view.SetButtonText=function(self,b,text) b.Entity.TextGUIRendererComponent.Text=text end
            view.SelectedDungeon=nil
            view:RenderDungeonButton(button,1)
            assert(button.Enable==false and entity.TextGUIRendererComponent.Text=='비개방 요일')
            assert(not children.DungeonName.Enable and children.DungeonName.TextGUIRendererComponent.Text=='')
            assert(not children.DungeonSummary.Enable and children.DungeonSummary.TextGUIRendererComponent.Text=='')
            view:SelectDungeon(1)
            assert(view.SelectedDungeon==nil, 'closed row accepted a stale/direct click')
            openToday=true
            view:RenderDungeonButton(button,1)
            assert(button.Enable and children.DungeonName.Enable and children.DungeonSummary.Enable)
            assert(children.DungeonName.TextGUIRendererComponent.Text==dungeon.dungeonName)
            assert(children.DungeonSummary.TextGUIRendererComponent.Text=='고대 유적\\n권장 전투력 12000')
            assert(entity.TextGUIRendererComponent.Text=='')
            dungeon.grade='LOWER'; openToday=false
            view:RenderDungeonButton(button,1)
            assert(button.Enable, 'ordinary dungeon incorrectly uses mutation schedule')
            view.VisibleDungeons={}
            view:RenderDungeonButton(button,1)
            assert(not entity.Enable)
            view.VisibleDungeons=nil
            view:RenderDungeonButton(button,1)
            assert(not entity.Enable, 'initial loading must tolerate a missing dungeon list')
        ''')


if __name__ == "__main__":
    unittest.main()
