"""Icon-backed energy copy with native UI ports (the league lineup selection tests went with the screen on 2026-10-23).

Host state tests do not prove Maker rendering or frame timing.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
sys.path.insert(0, str(ROOT / 'tools/msw/tests'))
from mlua_test_harness import create_harness
from native_localization_test_support import install_native_localization


class EnergyIconCopyTests(unittest.TestCase):
    def test_icons_have_number_only_values_and_cost_keeps_localized_owned_count(self):
        h = create_harness()
        h.load_class('HeadquartersEnergyPurchaseUILogic', {'Render'})
        locale = install_native_localization(h)
        h.lua.execute(r'''
            isvalid=function(v)return type(v)=='table'end
            energy=_HeadquartersEnergyPurchaseUILogic
            for _,field in ipairs({'TitleText','DescText','GainText','QuantityText','EnergyText','CostText','StatusText'})do energy[field]={Text=''}end
            for _,field in ipairs({'MinusButton','PlusButton','ConfirmButton','CancelButton'})do
                energy[field]={Entity={TextGUIRendererComponent={Text=''}}}
            end
            energy.Bundles=3;energy.BundleAmount=100;energy.CrystalCost=1
            energy.EnergyCurrent=91;energy.Crystals=1000;energy.HoldMax=1000;energy.PurchaseMaxBundles=10
        ''')
        for language in ('ko','en','ja','zh-cn','zh-tw','es'):
            locale['CurrentLocaleId'] = language
            h.lua.execute(r'''
                energy:Render()
                assert(energy.DescText.Text=='1' and energy.GainText.Text=='100')
                -- Summary rows read "owned + gain" (green) and "owned - cost" (red).
                assert(energy.EnergyText.Text:find('91',1,true) and energy.EnergyText.Text:find('<color=#2E9E4F>+ 300</color>',1,true))
                assert(energy.CostText.Text:find('1000',1,true) and energy.CostText.Text:find('<color=#D24040>- 3</color>',1,true))
                assert(energy.CostText.Text:find('Dimension',1,true)==nil)
                assert(energy.CostText.Text:find('차원',1,true)==nil)
                assert(energy.CostText.Text:find('次元',1,true)==nil)
                assert(energy.CostText.Text:find('dimensionales',1,true)==nil)
                assert(energy.ConfirmButton.Enable==true)
            ''')


if __name__ == '__main__':
    unittest.main()
