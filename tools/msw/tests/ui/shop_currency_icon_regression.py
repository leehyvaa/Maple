"""Shop prices draw the wallet icon in front of the amount instead of writing the currency name."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness

CRYSTAL = '993f0fd20a95418aae6b9bf894307dc2'
TOKEN = 'cdb33c8958134b088627c56ba0731bbd'
WORLD_COIN = '0335f12a189a45e49da9e71130beac06'


class ShopCurrencyIcon(unittest.TestCase):
    def setUp(self):
        self.h = h = create_harness()
        h.load_class('ShopUILogic', {'ApplyCurrencyAmount', 'ClearCurrencyIcon', 'CurrencyIconRuid'})
        h.lua.execute(f'''
            RectOffset = function(l, r, t, b) return {{left=l, right=r, top=t, bottom=b}} end
            Vector2 = function(x, y) return {{x=x, y=y}} end
            DataRef = function(id) return {{DataId=id}} end
            _GrowthItemCatalogLogic = {{GetSnapshot=function() return {{}} end,
                ItemIconRuid=function(_, _, id)
                    return ({{dimension_crystal='{CRYSTAL}', expedition_token='{TOKEN}'}})[id] or 'fallback-question' end}}
            _PresentationCopyCatalogLogic = {{Text=function(_, key) return 'NAME:' .. key end}}
            _PresentationAssetCatalogLogic = {{GetRuid=function(_, key)
                assert(key == 'UI.CURRENCY.WORLD_COIN')
                return '{WORLD_COIN}' end}}
            -- One price pill: label rect x=12 w=232 (preferred width counts the padding, like the engine).
            function pill()
                local icon = {{Enable=false, SpriteGUIRendererComponent={{}},
                    UITransformComponent={{RectSize={{x=32, y=32}}, anchoredPosition={{x=12, y=0}}}}}}
                local parent = {{GetChildByName=function(_, name) if name == 'CurrencyIcon' then return icon end end}}
                local label = {{Text='', FontSize=24, Padding=RectOffset(0, 0, 0, 0),
                    Entity={{Parent=parent, UITransformComponent={{RectSize={{x=232, y=44}}, anchoredPosition={{x=12, y=0}}}}}}}}
                label.GetPreferredWidth = function(self, text) return #text * 16 + self.Padding.left + self.Padding.right end
                return label, icon
            end
        ''')

    def test_wallets_with_art_show_icon_and_bare_amount_centred_in_the_pill(self):
        self.h.lua.execute(f'''
            local shop = _ShopUILogic
            for _, case in ipairs({{{{'dimension_crystal', '{CRYSTAL}'}}, {{'paid_dimension_crystal', '{CRYSTAL}'}},
                {{'expedition_token', '{TOKEN}'}}}}) do
                local label, icon = pill()
                assert(shop:ApplyCurrencyAmount(label, 'CurrencyIcon', case[1], '20', true) == true, case[1])
                assert(label.Text == '20', label.Text)
                assert(icon.Enable == true and icon.SpriteGUIRendererComponent.ImageRUID.DataId == case[2], case[1])
                assert(label.Padding.left == 40, label.Padding.left)
                -- pair = 32 icon + 8 gap + 32 text, centred on the pill middle (12 + 232/2 = 128)
                local x = icon.UITransformComponent.anchoredPosition.x
                assert(math.abs((x + (40 + 32) / 2) - 128) < 0.01, x)
                -- A second render (padding already 40) measures the same text width.
                shop:ApplyCurrencyAmount(label, 'CurrencyIcon', case[1], '20', true)
                assert(math.abs(icon.UITransformComponent.anchoredPosition.x - x) < 0.01, 'stable re-render')
            end
        ''')

    def test_world_coin_keeps_its_name_with_icon_and_status_clears_the_icon(self):
        self.h.lua.execute(f'''
            local shop = _ShopUILogic
            local label, icon = pill()
            shop:ApplyCurrencyAmount(label, 'CurrencyIcon', 'expedition_token', '800', true)
            assert(shop:ApplyCurrencyAmount(label, 'CurrencyIcon', 'world_coin', '100', true) == true)
            assert(label.Text == 'NAME:shop.currency.world_coin 100', label.Text)
            assert(icon.Enable == true and label.Padding.left == 40)
            assert(icon.SpriteGUIRendererComponent.ImageRUID.DataId == '{WORLD_COIN}')
            shop:ApplyCurrencyAmount(label, 'CurrencyIcon', 'dimension_crystal', '1', true)
            shop:ClearCurrencyIcon(label, 'CurrencyIcon')
            assert(icon.Enable == false and label.Padding.left == 0)
            assert(shop:CurrencyIconRuid('gold') == '' and shop:CurrencyIconRuid('') == '')
        ''')


if __name__ == '__main__':
    unittest.main()
