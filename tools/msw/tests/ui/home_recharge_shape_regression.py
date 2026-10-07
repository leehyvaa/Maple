"""Run the production safe-content resizer against a circular recharge button."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class RechargeShapeRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('SlicedButtonPresentationLogic', {'IsTransitionRetained'})
        self.h.load_class('UISafeContentLayoutLogic', only={'ResizeTree'})
        self.h.lua.execute('''
            function isvalid(e) return type(e)=='table' end
            function Vector2(x,y) return {x=x,y=y} end
            ImageType={Simple=0,Sliced=1}
            PreserveSpriteType={AspectOnly=1}
            _SlicedButtonPresentationLogic.FrozenEntities={}
            function button(name,width,height)
                return {Id=name,Name=name,Parent={Name='HOME'},ButtonComponent={},
                    TextGUIRendererComponent={Enable=false,Text=''},
                    SpriteGUIRendererComponent={Type=ImageType.Simple,PreserveSprite=PreserveSpriteType.AspectOnly},
                    UITransformComponent={RectSize=Vector2(width,height),anchoredPosition=Vector2(100,-20),
                        AnchorsMin=Vector2(0.5,0.5),AnchorsMax=Vector2(0.5,0.5),UIScale={x=1,y=1,z=1}},
                    Children={ToTable=function()return {} end}}
            end
            _UISafeContentLayoutLogic.Geometry={}
        ''')

    def test_circle_keeps_square_and_uniform_scale_while_placement_adapts(self):
        self.h.lua.execute('''
            local e=button('LeagueRechargeButton',40,40)
            for _,factor in ipairs({0.65,1,1.25,1.5,2,1}) do
                _UISafeContentLayoutLogic:ResizeTree(e,factor,{},false)
                local t=e.UITransformComponent
                assert(t.RectSize.x==40 and t.RectSize.y==40)
                assert(t.UIScale.x==t.UIScale.y and t.UIScale.x==1)
                assert(math.abs(t.anchoredPosition.x-100*factor)<0.0001)
                assert(t.anchoredPosition.y==-20)
            end
        ''')

    def test_regular_button_keeps_existing_width_resize(self):
        self.h.lua.execute('''
            local e=button('LeagueStartButton',448,140)
            e.SpriteGUIRendererComponent.Type=ImageType.Sliced
            e.TextGUIRendererComponent={Enable=true,Text='League'}
            _UISafeContentLayoutLogic:ResizeTree(e,1.25,{},false)
            assert(e.UITransformComponent.RectSize.x==560)
            assert(e.UITransformComponent.RectSize.y==140)
        ''')


if __name__ == '__main__':
    unittest.main()
