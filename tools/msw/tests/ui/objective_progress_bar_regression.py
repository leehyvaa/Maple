"""Production objective gauges reveal their fixed bitmap across the visible viewport."""
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness

class ObjectiveProgressBar(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('QuestAchievementUILogic', only={'UpdateProgressBar', 'UpdateCell'})
        self.h.lua.execute('''
            function isvalid(e) return type(e)=='table' and not e.destroyed end
            function Vector2(x,y) return {x=x,y=y} end
            ImageType={Filled=3};FillMethodType={Horizontal=0}
            Color=setmetatable({white={r=1,g=1,b=1,a=1}},{__call=function(_,r,g,b,a) return {r=r,g=g,b=b,a=a} end})
            function entity(children)
                local e={Enable=true,children=children or {},Id=tostring({}),UITransformComponent={},
                    SpriteGUIRendererComponent={},TextGUIRendererComponent={},ButtonComponent={}}
                function e:GetChildByName(n) return self.children[n] end
                return e
            end
            function gauge(width)
                local track=entity();track.UITransformComponent={RectSize=Vector2(width*2172/1972,16*724/75),anchoredPosition=Vector2(0,-0.32)}
                local fill=entity();fill.UITransformComponent={RectSize=Vector2(4,2),anchoredPosition=Vector2(100,10),Pivot=Vector2(0,0.5)}
                local g=entity({Track=track,Fill=fill});g.UITransformComponent.RectSize=Vector2(width,16)
                return g
            end
            g=gauge(448);v=_QuestAchievementUILogic
            function boundary()
                local t=g.children.Track.UITransformComponent;local f=g.children.Fill.SpriteGUIRendererComponent
                return t.anchoredPosition.x-t.RectSize.x/2+t.RectSize.x*f.FillAmount
            end
        ''')

    def test_zero_half_full_overflow_and_recycled_rows_keep_fixed_geometry(self):
        for value, target, ratio in [(0, 100, 0), (1, 100, .01), (25, 100, .25), (50, 100, .5), (100, 100, 1), (500, 100, 1), (-5, 100, 0), (0, 0, 0)]:
            with self.subTest(value=value, target=target):
                self.h.lua.globals().value, self.h.lua.globals().target = value, target
                self.h.lua.execute('''
                    v:UpdateProgressBar(g,value,target)
                    local t=g.children.Track.UITransformComponent;local f=g.children.Fill
                    assert(f.UITransformComponent.RectSize.x==t.RectSize.x and f.UITransformComponent.RectSize.y==t.RectSize.y)
                    assert(f.UITransformComponent.anchoredPosition.y==t.anchoredPosition.y)
                    assert(f.UITransformComponent.Pivot.x==0.5 and f.SpriteGUIRendererComponent.Type==3)
                    assert(f.SpriteGUIRendererComponent.FillMethod==0 and f.SpriteGUIRendererComponent.FillOrigin==0)
                ''')
                self.assertEqual(self.h.lua.eval('g.children.Fill.Enable'), ratio > 0)
                self.assertAlmostEqual(self.h.lua.eval('boundary()'), -224 + 448 * ratio, places=6)

    def test_width_is_authored_geometry_not_old_448_or_540_constant(self):
        for width in (240, 448, 540, 720):
            self.h.lua.globals().width = width
            self.h.lua.execute('g=gauge(width);v:UpdateProgressBar(g,37,100)')
            self.assertAlmostEqual(self.h.lua.eval('boundary()'), width * (-.5 + .37), places=6)

    def test_mission_and_achievement_cells_use_the_same_progress_and_empty_cells_hide(self):
        self.h.lua.execute('''
            cell=entity({Gauge=g,Title=entity(),Description=entity(),Progress=entity(),Reward=entity(),Claim=entity()})
            v.Localized=function(_,s) return s end;v.RewardText=function() return '' end;v.Copy=function(_,s)return s end
            v.Bind=function() end;v.PendingRequestId='';v.PendingClaimId=''
            _UIScreenRequestSessionLogic={CanRequest=function()return true end}
            for _,kind in ipairs({'QUEST','ACHIEVEMENT'}) do
                v.VisibleRows={{kind=kind,title='name',description='desc',value=7,targetValue=10,state='IN_PROGRESS',rewardChoices={}}}
                v:UpdateCell(1,cell)
                assert(cell.children.Progress.TextGUIRendererComponent.Text=='7 / 10')
                assert(math.abs(boundary()-89.6)<0.00001)
                v.VisibleRows[1].value=0;v:UpdateCell(1,cell);assert(not g.children.Fill.Enable)
            end
            v.VisibleRows={};v:UpdateCell(1,cell);assert(not cell.Enable)
        ''')

if __name__ == '__main__':
    unittest.main(verbosity=2)
