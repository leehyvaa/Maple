"""Shop product cards enter one per frame in slot order, like warehouse tiles (2026-10-16).

The shop staged its cards with alpha-only `Stage`, so a long frame after a tab switch banked several beats and
released two or three cards at once; the cascade looked jumbled next to the maintenance and warehouse grids.
Cards are now staged hidden and ordered by slot, and a slot emptied while the window is open stays off.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class ShopCardRevealOrder(unittest.TestCase):
    def setUp(self):
        self.h = h = create_harness()
        h.load_class('UIProgressiveFillLogic')
        h.load_class('UIMotionRunnerSupportLogic')
        h.load_class('UIMotionLogic')
        h.load_class('ShopUILogic', {'RenderProductGrid'})
        h.lua.execute('''
            function isvalid(e) return type(e)=='table' end
            Vector2=function(x,y)return{x=x,y=y}end
            Vector3=function(x,y,z)return{x=x,y=y,z=z}end
            _UtilLogic={ElapsedSeconds=0}
            _UITransitionStatusLogic={IsIdle=function()return true end}
            _ClientDisplaySettingsLogic={IsReducedMotion=function()return false end}
            local preset={presetId='CARD_FILL_IN',channels={ALPHA=true,SCALE=true},fromAlpha=0,toAlpha=1,
                fromScale=0.9,toScale=1,fromOffsetX=0,toOffsetX=0,fromOffsetY=0,toOffsetY=0,
                durationSeconds=0.28,delaySeconds=0,easeKind='LINEAR',blockInput=true,restoreOnFinish=true}
            _UIMotionPresetCatalogLogic={Resolve=function()return preset end}
            _UIPresentationRuleCatalogLogic={GetNumber=function(_,key)
                if key=='UI_PROGRESSIVE_FILL_CARDS_PER_FRAME' then return 3 end
                if key=='UI_PROGRESSIVE_REVEAL_STAGGER_SECONDS' then return 0.05 end
                if key=='UI_PROGRESSIVE_REVEAL_MAX_SPAN_SECONDS' then return 0.6 end
                if key=='UI_MOTION_TICK_SECONDS' then return 0.01 end
                return 0.3
            end}
            timers={};local nextTimer=0
            _TimerService={SetTimerRepeat=function(_,fn)nextTimer=nextTimer+1;timers[nextTimer]=fn;return nextTimer end,
                ClearTimer=function(_,id)timers[id]=nil end}
            _SlicedButtonPresentationLogic={RestoreRoot=function()end,NormalizeRoot=function()end}
            q=_UIProgressiveFillLogic;q.Owners={}
            shop=_ShopUILogic
            buttons={}
            for i=1,6 do
                local e={Id='card-'..i,Enable=true,
                    UITransformComponent={UIScale=Vector3(1,1,1),anchoredPosition=Vector2(0,0)},
                    AddComponent=function(self)self.CanvasGroupComponent={GroupAlpha=1,Interactable=true,BlocksRaycasts=true}end}
                setmetatable(e,{__index=function(self,key)if key=='EnabledInHierarchy' then return self.Enable end end})
                buttons[i]={Entity=e,Enable=true}
            end
            products={}
            filled={}
            shop.ProductButtons=buttons;shop.PurchaseInFlight=false
            shop.UpdatePageSize=function()end
            shop.BringChromeForward=function()end
            shop.ProductAtSlot=function(_,slot)return products[slot]end
            shop.GetProductButton=function(_,slot)return buttons[slot]end
            shop.RenderProductCard=function(_,slot)filled[#filled+1]=slot end
            shown={}
            local reveal=q.RevealJob
            q.RevealJob=function(self,state,job)shown[#shown+1]=job.order;reveal(self,state,job)end
            perFrame=0
            function tick(delta)
                local before=#shown
                _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+delta
                q:OnUpdate(delta)
                for _,fn in pairs(timers)do fn()end
                perFrame=math.max(perFrame,#shown-before)
            end
            function setProducts(n)products={};for i=1,n do products[i]={productId='p'..i}end end
        ''')

    def test_long_frames_release_one_card_per_frame_in_slot_order(self):
        self.h.lua.execute('''
            setProducts(6)
            q:Open('SHOP',nil)
            shop:RenderProductGrid()
            for i=1,6 do assert(buttons[i].Entity.Enable==false,'card visible before its turn '..i)end
            -- A heavy tab switch: every frame is far longer than the 0.05 s beat.
            for _=1,3 do
                tick(0.3)
                for i=1,6 do
                    local revealed=false
                    for _,order in ipairs(shown)do if order==i then revealed=true end end
                    assert(buttons[i].Entity.Enable==revealed,'card '..i..' shown out of turn')
                end
            end
            for _=1,10 do tick(0.3)end
            assert(table.concat(shown,',')=='1,2,3,4,5,6',table.concat(shown,','))
            assert(perFrame==1,'cards burst out together: '..perFrame)
            assert(table.concat(filled,',')=='1,2,3,4,5,6',table.concat(filled,','))
            for i=1,6 do assert(buttons[i].Entity.Enable)end
        ''')

    def test_slot_emptied_while_the_window_is_open_stays_off(self):
        self.h.lua.execute('''
            setProducts(6)
            q:Open('SHOP',nil)
            shop:RenderProductGrid()
            tick(0.02)
            -- The next page holds only three products before the cascade has finished.
            setProducts(3)
            shop:RenderProductGrid()
            for _=1,30 do tick(0.02)end
            for i=4,6 do assert(buttons[i].Entity.Enable==false,'emptied slot '..i..' came back on')end
            for i=1,3 do assert(buttons[i].Entity.Enable)end
            assert(table.concat(shown,',')=='1,2,3',table.concat(shown,','))
        ''')

    def test_order_after_an_interleaved_fill_keeps_one_turn_per_card(self):
        # Maker probes run the render across frames, so a card can be filled between StageHidden and
        # Order; ordering it from its stale queue used to queue it twice and reveal it twice.
        self.h.lua.execute('''
            setProducts(2)
            q:Open('SHOP',nil)
            q:StageHidden('SHOP',buttons[1].Entity,function()filled[#filled+1]=1 end)
            q:StageHidden('SHOP',buttons[2].Entity,function()filled[#filled+1]=2 end)
            q:Order('SHOP',buttons[1].Entity,1)
            q.RevealJob=function(self,state,job)shown[#shown+1]=job.order end
            q:Advance('SHOP',q.Owners.SHOP,0)
            local job=q.Owners.SHOP.byKey[tostring(buttons[2].Entity.Id)]
            assert(job.filled and #q.Owners.SHOP.reveals>=1)
            job.filled=false
            q:Order('SHOP',buttons[2].Entity,2)
            job.filled=true
            for _=1,20 do tick(0.02)end
            assert(table.concat(filled,',')=='1,2',table.concat(filled,','))
            assert(table.concat(shown,',')=='1,2',table.concat(shown,','))
        ''')

    def test_render_outside_a_window_fills_and_shows_cards_at_once(self):
        self.h.lua.execute('''
            setProducts(4)
            shop:RenderProductGrid()
            assert(table.concat(filled,',')=='1,2,3,4',table.concat(filled,','))
            for i=1,4 do assert(buttons[i].Entity.Enable)end
            for i=5,6 do assert(buttons[i].Entity.Enable==false)end
            assert(#shown==0)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
