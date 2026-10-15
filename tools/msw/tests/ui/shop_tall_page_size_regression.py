"""Tall screens fill the stretched shop panel with more product rows per page (2026-10-16).

On a 4:3 tablet the shop window grows to 1440 and `InnerFill` to 1048, but a page still held 6 products (3 rows)
and left the lower panel empty. A page now holds every full card row that fits, the page count follows, and the
first product of the visible page stays on screen when the row count changes.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class ShopTallPageSize(unittest.TestCase):
    def setUp(self):
        self.h = h = create_harness()
        h.load_class('ShopUILogic', {'CreateExtraProductCards', 'UpdatePageSize', 'ApplyLayoutPageSize',
                                     'MaxPage', 'ProductAtSlot', 'GetProductButton'})
        h.lua.execute('''
            Vector2 = function(x, y) return {x=x, y=y} end
            Vector3 = {zero={x=0, y=0, z=0}}
            maxRows = 6
            _UIPresentationRuleCatalogLogic = {GetInteger=function(_, id) assert(id == 'SHOP_MAX_PRODUCT_ROWS') return maxRows end}
            order = {}
            _UILogic = {GetSiblingIndex=function(_, t) return t.index or 0 end,
                SetSiblingIndex=function(_, t, i) t.index = i end}
            function node(name, x, y, w, hgt)
                local e = {Name=name, Enable=true, children={}}
                e.UITransformComponent = {AnchorsMin=Vector2(0.5, 1), AnchorsMax=Vector2(0.5, 1), Pivot=Vector2(0, 1),
                    anchoredPosition=Vector2(x or 0, y or 0), RectSize=Vector2(w or 0, hgt or 0)}
                e.TextGUIRendererComponent = {Text='', Entity=e}
                e.GetChildByName = function(self, n) return self.children[n] end
                return e
            end
            function add(parent, child) parent.children[child.Name] = child; child.Parent = parent; return child end
            function card(index, x, y)
                local c = node('ProductCard' .. index, x, y, 680, 200)
                for _, n in ipairs({'ProductName', 'ProductDesc', 'DoubleBadge', 'LimitBadge', 'BonusAmount'}) do
                    add(c, node(n .. index))
                end
                add(add(c, node('PriceBox' .. index)), node('ProductPrice' .. index))
                c.ButtonComponent = {Entity=c}
                return c
            end
            window = node('Window')
            inner = add(window, node('InnerFill', -696, -248, 1416, 688))
            local xs, ys = {-672, 28}, {-272, -488, -704}
            local buttons = {}
            for i = 1, 6 do
                buttons[i] = add(window, card(i, xs[(i - 1) % 2 + 1], ys[math.ceil(i / 2)])).ButtonComponent
            end
            buttons[6].Entity.UITransformComponent.index = 40
            spawned = 0
            _SpawnService = {SpawnByEntity=function(_, template, name, _, parent)
                spawned = spawned + 1
                local i = string.match(template.Name, '%d+$')
                local c = card(i, 0, 0)
                c.Name = name
                return add(parent, c)
            end}
            shop = _ShopUILogic
            shop.ProductButtons = buttons
            shop.ProductNames, shop.ProductDescs, shop.ProductPrices = {}, {}, {}
            shop.ProductDoubleBadges, shop.ProductLimitBadges, shop.ProductBonusAmounts = {}, {}, {}
            shop.PageSize = 6; shop.Page = 1
            shop.VisibleProducts = {}
            for i = 1, 20 do shop.VisibleProducts[i] = {productId='p' .. i} end
        ''')

    def test_clones_extend_the_authored_grid_below_the_third_row(self):
        self.h.lua.execute('''
            shop:CreateExtraProductCards()
            assert(spawned == 6 and #shop.ProductButtons == 12, spawned)
            local c7 = shop.ProductButtons[7].Entity
            local c12 = shop.ProductButtons[12].Entity
            assert(c7.UITransformComponent.anchoredPosition.x == -672 and c7.UITransformComponent.anchoredPosition.y == -920)
            assert(c12.UITransformComponent.anchoredPosition.x == 28 and c12.UITransformComponent.anchoredPosition.y == -1352)
            assert(c7.Enable == false and c7.UITransformComponent.index == 41, 'hidden, right after the last authored card')
            -- The slot tables start empty here, so the first appended entry is card 7's own text.
            assert(shop.ProductNames[1] == c7.children.ProductName1.TextGUIRendererComponent)
            assert(shop.ProductPrices[1] == c7.children.PriceBox1.children.ProductPrice1.TextGUIRendererComponent)
            assert(#shop.ProductPrices == 6 and #shop.ProductBonusAmounts == 6, 'clones append to the slot tables')
        ''')

    def test_page_holds_every_full_row_and_keeps_the_first_visible_product(self):
        self.h.lua.execute('''
            shop.ProductNames = {1,2,3,4,5,6}; shop.ProductDescs = {1,2,3,4,5,6}; shop.ProductPrices = {1,2,3,4,5,6}
            shop.ProductDoubleBadges = {1,2,3,4,5,6}; shop.ProductLimitBadges = {1,2,3,4,5,6}; shop.ProductBonusAmounts = {1,2,3,4,5,6}
            shop:CreateExtraProductCards()
            -- 16:9: the authored 688 panel keeps 3 rows (6 per page, 4 pages for 20 products).
            assert(shop:UpdatePageSize() == false and shop.PageSize == 6 and shop:MaxPage() == 4)
            -- On page 3 the first product is #13; a 4:3 tablet grows the panel by 360 -> 4 rows.
            shop.Page = 3
            inner.UITransformComponent.RectSize = Vector2(1416, 1048)
            assert(shop:UpdatePageSize() == true and shop.PageSize == 8, shop.PageSize)
            assert(shop:MaxPage() == 3 and shop.Page == 2, shop.Page)
            assert(shop:ProductAtSlot(5).productId == 'p13' and shop:ProductAtSlot(8).productId == 'p16')
            assert(shop:ProductAtSlot(9) == nil, 'slots beyond the page stay empty')
            -- A square window cannot exceed the cloned rows (SHOP_MAX_PRODUCT_ROWS = 6).
            inner.UITransformComponent.RectSize = Vector2(1416, 2000)
            shop:UpdatePageSize()
            assert(shop.PageSize == 12 and shop:MaxPage() == 2)
            -- Back to 16:9.
            inner.UITransformComponent.RectSize = Vector2(1416, 688)
            shop:UpdatePageSize()
            assert(shop.PageSize == 6)
        ''')

    def test_layout_port_rerenders_only_an_open_shop_whose_page_size_changed(self):
        self.h.lua.execute('''
            shop.ProductNames = {1,2,3,4,5,6}; shop.ProductDescs = {1,2,3,4,5,6}; shop.ProductPrices = {1,2,3,4,5,6}
            shop.ProductDoubleBadges = {1,2,3,4,5,6}; shop.ProductLimitBadges = {1,2,3,4,5,6}; shop.ProductBonusAmounts = {1,2,3,4,5,6}
            shop:CreateExtraProductCards()
            renders = 0
            shop.RenderProductGrid = function() renders = renders + 1 end
            shop.ScreenRoot = {Enable=true}; shop.Snapshot = {}; shop.PurchaseInFlight = false
            shop:ApplyLayoutPageSize()
            assert(renders == 0, 'unchanged size does not re-render')
            inner.UITransformComponent.RectSize = Vector2(1416, 1048)
            shop.PurchaseInFlight = true
            shop:ApplyLayoutPageSize()
            assert(renders == 0 and shop.PageSize == 6, 'an in-flight purchase keeps its page')
            shop.PurchaseInFlight = false
            shop:ApplyLayoutPageSize()
            assert(renders == 1 and shop.PageSize == 8)
        ''')

    def test_missing_rule_keeps_the_authored_six_slots(self):
        self.h.lua.execute('''
            maxRows = 0
            shop.ProductNames = {1,2,3,4,5,6}; shop.ProductDescs = {1,2,3,4,5,6}; shop.ProductPrices = {1,2,3,4,5,6}
            shop.ProductDoubleBadges = {1,2,3,4,5,6}; shop.ProductLimitBadges = {1,2,3,4,5,6}; shop.ProductBonusAmounts = {1,2,3,4,5,6}
            shop:CreateExtraProductCards()
            assert(spawned == 0 and #shop.ProductButtons == 6)
            inner.UITransformComponent.RectSize = Vector2(1416, 1048)
            shop:UpdatePageSize()
            assert(shop.PageSize == 6, 'no clones, no extra rows')
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
