"""Opening a shop product must not rebuild the product grid (2026-10-17).

Opening the purchase confirmation and stepping its quantity used to call the full ShopUILogic.Render, which re-staged
every product card; the whole grid rippled behind the popup on each open. Both now redraw only the popup.
Local mlua harness regression; the Maker check is the absence of DE-SHOP HUD/PRICE_ICON logs after CONFIRM_OPEN.
"""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class ShopConfirmRenderScope(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.h.load_class('ShopUILogic', {'OpenPurchaseConfirm', 'AdjustQuantity'})
        self.lua.execute('''
            calls={full=0,popup=0}
            s=_ShopUILogic
            s.PurchaseInFlight=false
            s.SelectedQuantity=1
            s.ConfirmPopup=nil
            s.ProductAtSlot=function() return {productId='SUPPLY_TICKET',category='SUPPLY',currencyKey='gold'} end
            s.SelectedProduct=function() return {productId='SUPPLY_TICKET'} end
            s.MaximumQuantity=function() return 5 end
            s.Render=function() calls.full=calls.full+1 end
            s.RenderConfirmPopup=function() calls.popup=calls.popup+1 end
        ''')

    def test_open_redraws_only_the_popup(self):
        self.lua.execute('''
            s:OpenPurchaseConfirm(1)
            assert(s.SelectedProductId=='SUPPLY_TICKET' and s.SelectedQuantity==1)
            assert(calls.full==0, 'opening a product rebuilt the whole shop grid')
            assert(calls.popup==1, tostring(calls.popup))
        ''')

    def test_quantity_step_redraws_only_the_popup(self):
        self.lua.execute('''
            s:AdjustQuantity(1)
            assert(s.SelectedQuantity==2, tostring(s.SelectedQuantity))
            assert(calls.full==0, 'changing quantity rebuilt the whole shop grid')
            assert(calls.popup==1, tostring(calls.popup))
        ''')


if __name__ == '__main__':
    unittest.main()
