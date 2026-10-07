"""Actual scout-card viewport fit stays within bounds and does not compound scaling."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class ScoutOddsViewportRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('ScoutSkillOddsPresenterLogic', {'FitToViewport', 'LocalPoint'})
        self.lua = self.h.lua
        self.lua.execute('''
            function isvalid(v) return type(v)=='table' end
            Vector2=setmetatable({zero={x=0,y=0}},{__call=function(_,x,y) return {x=x,y=y} end})
            function Vector3(x,y,z) return {x=x,y=y,z=z} end
            lower=Vector2(-960,-540); upper=Vector2(960,540)
            _UILogic={ScreenWidth=1920,ScreenHeight=1080,
                ScreenToLocalUIPosition=function(_,point)
                    return Vector2(lower.x+(upper.x-lower.x)*point.x/1920,
                        lower.y+(upper.y-lower.y)*point.y/1080)
                end}
            parent={UITransformComponent={UIScale=Vector3(1,1,1)}}
            card={Parent=parent,UITransformComponent={RectSize=Vector2(1420,684),
                anchoredPosition=Vector2(0,140),UIScale=Vector3(1,1,1)}}
            view=_ScoutSkillOddsPresenterLogic
            function fits()
                local t=card.UITransformComponent
                local a=view:LocalPoint(parent,Vector2.zero)
                local z=view:LocalPoint(parent,Vector2(1920,1080))
                local width=t.RectSize.x*t.UIScale.x
                local height=t.RectSize.y*t.UIScale.y
                assert(t.anchoredPosition.x-width/2>=a.x+12-0.00001)
                assert(t.anchoredPosition.x+width/2<=z.x-12+0.00001)
                assert(t.anchoredPosition.y-height>=a.y+12-0.00001)
                assert(t.anchoredPosition.y<=z.y-12+0.00001)
            end
        ''')

    def test_full_card_fits_with_authored_scale(self):
        self.lua.execute('view:FitToViewport(card); fits(); assert(card.UITransformComponent.UIScale.x==1)')

    def test_short_scaled_parent_fits_every_edge(self):
        self.lua.execute('''
            lower=Vector2(-600,-300);upper=Vector2(600,300)
            parent.UITransformComponent.UIScale=Vector3(1.2,1.286,1)
            view:FitToViewport(card);fits()
            assert(card.UITransformComponent.UIScale.x>0 and card.UITransformComponent.UIScale.x<1)
            assert(card.UITransformComponent.UIScale.x==card.UITransformComponent.UIScale.y)
        ''')

    def test_reopen_and_wider_viewport_restore_resting_scale(self):
        self.lua.execute('''
            lower=Vector2(-500,-270);upper=Vector2(500,270)
            view:FitToViewport(card);fits()
            local first=card.UITransformComponent.UIScale.x
            view:FitToViewport(card);fits();assert(card.UITransformComponent.UIScale.x==first)
            lower=Vector2(-960,-540);upper=Vector2(960,540)
            view:FitToViewport(card);fits();assert(card.UITransformComponent.UIScale.x==1)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
