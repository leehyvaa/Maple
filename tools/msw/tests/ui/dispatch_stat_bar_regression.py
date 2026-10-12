"""Execute the authored squad chart projection with UI doubles; no game writes."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness


class DispatchStatBarRegression(unittest.TestCase):
    def test_practical_stats_numbers_and_gauges_refresh_together(self):
        h = create_harness()
        h.load_class("ExpeditionDispatchRosterViewSupportLogic", {"RenderSquadPower", "SetAnalysisGauge"})
        # 2026-10-11: the 소대 분석 card is painted by the panel shared with the league lineup screen.
        h.load_class("MemberSelectionPanelPresenterLogic", {"BuildSquadAnalysis", "ApplySquadAnalysis", "SetGauge"})
        h.lua.execute('''
            function Vector2(x,y) return {x=x,y=y} end
            function Color(r,g,b,a) return {r=r,g=g,b=b,a=a} end
            local function entity()
                local e={Enable=true,TextGUIRendererComponent={Text=''},ButtonComponent={},
                    SpriteGUIRendererComponent={},UITransformComponent={}}
                e.children={}
                function e:GetChildByName(name)
                    if self.children[name]==nil then self.children[name]=entity() end
                    return self.children[name]
                end
                return e
            end
            root=entity()
            _EntityService={GetEntityByPath=function() return root end}
            _ClientDisplaySettingsLogic={StatLabel=function(self,key) return key end}
            _PresentationCopyCatalogLogic={Text=function(self,key) return key end}
            _UIPresentationRuleCatalogLogic={GetNumber=function(_,id)
                return ({MEMBER_ANALYSIS_STAT_SCALE_MIN=40,MEMBER_ANALYSIS_STAT_SCALE_STEP=20})[id] end}
            selected={'one','two'}
            local roster={one={power=10,stats={str=999}},two={power=20,stats={str=8,agi=4}}}
            local ctx={GetSnapshot=function() return {combatDetails={one={practicalStats={str=12,agi=6}}}} end,
                GetSelectedMemberIds=function() return selected end,
                FindRosterCharacter=function(id) return roster[id] end,
                GetSelectedDungeon=function() return {recommendedPower=40} end,
                GetRequestPhase=function() return 'IDLE' end}
            local view=_ExpeditionDispatchRosterViewSupportLogic
            view.GetContext=function() return ctx end
            view:RenderSquadPower('default')
            local row=root:GetChildByName('Stat1')
            assert(row.TextGUIRendererComponent.Text=='str')
            assert(row:GetChildByName('Value').TextGUIRendererComponent.Text=='20')
            assert(row:GetChildByName('Bar'):GetChildByName('Fill').UITransformComponent.AnchorsMax.x==0.5)
            assert(root:GetChildByName('Stat2'):GetChildByName('Value').TextGUIRendererComponent.Text=='10')
            assert(root:GetChildByName('PowerBar'):GetChildByName('Fill').UITransformComponent.AnchorsMax.x==0.75)
            selected={}
            view:RenderSquadPower('default')
            for i=1,6 do
                local e=root:GetChildByName('Stat'..tostring(i))
                assert(e:GetChildByName('Value').TextGUIRendererComponent.Text=='0')
                assert(not e:GetChildByName('Bar'):GetChildByName('Fill').Enable)
            end
        ''')


if __name__ == "__main__":
    unittest.main()
