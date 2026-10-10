"""Production objective gauges use a plain fill inside the authored track."""
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness

class ObjectiveProgressBar(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('GrowthItemCatalogLogic', {'GetSnapshot','ItemSortOrder'})
        self.h.load_class('UIPresentationBridgeSupportLogic', {'DecodeObject'})
        self.h.load_class('UIPresentationEventBusLogic', {'DecodeObject'})
        self.h.load_class('RewardIconStripPresenterLogic', {'Render','EntriesFromRewardJson'})
        self.h.load_class('QuestAchievementUILogic', only={'UpdateProgressBar', 'UpdateCell'})
        self.h.lua.execute('''
            function isvalid(e) return type(e)=='table' and not e.destroyed end
            function Vector2(x,y) return {x=x,y=y} end
            function DataRef(id) return {DataId=id} end
            _PresentationAssetCatalogLogic={GetRuid=function(_,key) return key end}
            ImageType={Sliced=1}
            Color=setmetatable({white={r=1,g=1,b=1,a=1}},{__call=function(_,r,g,b,a) return {r=r,g=g,b=b,a=a} end})
            function entity(children)
                local e={Enable=true,children=children or {},Id=tostring({}),UITransformComponent={},
                    SpriteGUIRendererComponent={},TextGUIRendererComponent={},ButtonComponent={},
                    PixelGUIRendererComponent={ResetWithColor=function(self,w,h,color) self.Width=w;self.Height=h;self.Color=color end}}
                function e:GetChildByName(n) return self.children[n] end
                return e
            end
            function gauge(width)
                local fill=entity();fill.UITransformComponent={RectSize=Vector2(4,2),anchoredPosition=Vector2(100,10),Pivot=Vector2(0,0.5)}
                local g=entity({Fill=fill});g.UITransformComponent.RectSize=Vector2(width,16)
                return g
            end
            g=gauge(448);v=_QuestAchievementUILogic
            function boundary()
                local f=g.children.Fill.UITransformComponent
                return -g.UITransformComponent.RectSize.x/2+f.anchoredPosition.x+f.RectSize.x
            end
        ''')

    def test_zero_half_full_overflow_and_recycled_rows_keep_track_insets(self):
        for value, target, ratio in [(0, 100, 0), (1, 100, .01), (25, 100, .25), (50, 100, .5), (100, 100, 1), (500, 100, 1), (-5, 100, 0), (0, 0, 0)]:
            with self.subTest(value=value, target=target):
                self.h.lua.globals().value, self.h.lua.globals().target = value, target
                self.h.lua.execute('''
                    v:UpdateProgressBar(g,value,target)
                    local f=g.children.Fill
                    assert(f.UITransformComponent.RectSize.y==12)
                    assert(f.UITransformComponent.anchoredPosition.x==2)
                    assert(f.UITransformComponent.Pivot.x==0 and not f.SpriteGUIRendererComponent.Enable)
                    assert(f.PixelGUIRendererComponent.Width==1 and f.PixelGUIRendererComponent.Height==1)
                    assert(f.PixelGUIRendererComponent.Color.a==1 and not g.SpriteGUIRendererComponent.Enable)
                ''')
                self.assertEqual(self.h.lua.eval('g.children.Fill.Enable'), ratio > 0)
                self.assertAlmostEqual(self.h.lua.eval('boundary()'), -222 + 444 * ratio, places=6)

    def test_width_is_authored_geometry_not_old_448_or_540_constant(self):
        for width in (240, 448, 540, 720):
            self.h.lua.globals().width = width
            self.h.lua.execute('g=gauge(width);v:UpdateProgressBar(g,37,100)')
            self.assertAlmostEqual(self.h.lua.eval('boundary()'), -width*.5+2+(width-4)*.37, places=6)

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
                assert(math.abs(boundary()-88.8)<0.00001)
                v.VisibleRows[1].value=0;v:UpdateCell(1,cell);assert(not g.children.Fill.Enable)
            end
            v.VisibleRows={};v:UpdateCell(1,cell);assert(not cell.Enable)
        ''')

if __name__ == '__main__':
    unittest.main(verbosity=2)
