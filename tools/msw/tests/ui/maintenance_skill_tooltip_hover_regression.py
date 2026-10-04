"""Maintenance skill boxes open the skill tooltip from their topmost TouchArea hover too (native doubles)."""
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class MaintenanceSkillTooltipHover(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('ExpeditionMaintenanceLifecycleSupportLogic', {'SupportWireCharacterSkillTooltips'})
        self.lua = self.h.lua
        self.lua.execute('''
            s=_ExpeditionMaintenanceLifecycleSupportLogic
            Vector2=function(x,y) return {x=x,y=y} end
            Vector3=setmetatable({zero={x=0,y=0,z=0}},{__call=function(_,x,y,z) return {x=x,y=y,z=z} end})
            UITouchEnterEvent,UITouchExitEvent,ButtonClickEvent='ENTER','EXIT','CLICK'
            Environment={IsMobilePlatform=function() return false end}
            local function receiver(extra)
                local e=extra or {}
                e.events={}
                function e:ConnectEvent(kind,fn) self.events[kind]=fn return kind end
                return e
            end
            _SpawnService={SpawnByEntity=function()
                local touch=receiver({UITouchReceiveComponent={}})
                local box=receiver({UITransformComponent={},ButtonComponent={}})
                box.ButtonComponent.Entity=box
                function box:GetChildByName(n) if n=='TouchArea' then return touch end end
                box.touch=touch
                return box
            end}
            shown={};active=0;boxes={};handlers={}
            context={SkillBoxTemplate={},SkillBoxContainer={},SkillTooltip={Enable=false},
                GetHandlers=function() return handlers end,GetSkillBoxButtons=function() return boxes end,
                GetSkillBoxButtonList=function() return boxes end,
                ShowSkillTooltip=function(i) active=i table.insert(shown,i) end,
                HideSkillTooltip=function() active=0 end,GetActiveSkillTooltipIndex=function() return active end}
        ''')

    def test_touch_area_hover_opens_and_closes_the_tooltip(self):
        self.lua.execute('''
            s:SupportWireCharacterSkillTooltips(context)
            assert(#boxes==6,'six boxes')
            local touch=boxes[3].Entity.touch
            assert(touch.events.ENTER and touch.events.EXIT,'hover wired on the topmost TouchArea')
            touch.events.ENTER()
            assert(active==3,'tooltip for the hovered box')
            boxes[2].Entity.touch.events.EXIT()
            assert(active==3,'another box leaving does not close it')
            touch.events.EXIT()
            assert(active==0,'closes on leave')
            assert(handlers.skillBox3TouchEnter~=nil and handlers.skillBox3TouchExit~=nil,'kept for disconnect')
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
