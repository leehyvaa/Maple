"""Warehouse / equipment-tab sale confirmation (2026-10-10 feedback).

The first window shows the item and the server's sale price (projected per item as `salePrice`) with one
sell button; that button opens the small "really sell?" window, whose own sell button is the only one that
sends the request. A confirmed sale hands the quoted meso to the shared reward overlay once, a refused one
pays nothing. The film is cut around the selected card and the detail panel. Runs the client logic in
Lua 5.4; the real raycast order and rendering are Maker-only.
"""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class EquipmentSaleConfirmRegression(unittest.TestCase):
    def setUp(self):
        self.h = h = create_harness()
        h.load_class("ExpeditionMaintenanceInteractionSupportLogic", {
            "Install", "GetContext", "SupportOpenEquipmentConfirm", "SupportCancelEquipmentConfirm",
            "SupportConfirmEquipmentAction", "PresentEquipmentConfirm", "SelectedCellRect",
            "LayoutConfirmSpotlight", "ShadeTiles", "EquipmentFinalPopup", "SupportEquipmentConfirmButton",
            "SupportCloseEquipmentFinal", "SupportFinalEquipmentSale", "SupportShowSaleReward", "SupportDropSaleReward",
            "SupportSwapToFinal", "SupportRestoreFromFinal"})
        h.lua.execute(r"""
            isvalid = function(v) return v ~= nil end
            Vector2 = function(x, y) return {x=x, y=y} end
            Color = function(r, g, b, a) return {r=r, g=g, b=b, a=a} end
            local function node(name)
                local n = {Name=name, Enable=true, EnabledInHierarchy=true, UITransformComponent={},
                    TextGUIRendererComponent={Text=''}, SpriteGUIRendererComponent={Color={r=0,g=0,b=0,a=.65}}, kids={}, order={}}
                function n:GetChildByName(child)
                    if self.kids[child] == nil then self.kids[child] = node(child); table.insert(self.order, self.kids[child]) end
                    return self.kids[child]
                end
                n.Children = {ToTable=function() return n.order end}
                function n:AttachTo(parent) self.Parent = parent end
                return n
            end
            window = node('Window'); tab = node('EquipmentTab'); detail = node('CurrentPanel'); nameNode = node('Title')
            nameNode.TextGUIRendererComponent.Text = 'Wood Staff'
            popup = node('ConfirmPopup'); popup.Parent = tab; popup.Enable = false
            final = popup:GetChildByName('FinalConfirm'); final.Enable = false
            local paths = {['/ui/ExpeditionMaintenanceUI/ScreenRoot/Window'] = window,
                ['/ui/ExpeditionMaintenanceUI/ScreenRoot/Window/EquipmentTab'] = tab,
                ['/ui/ExpeditionMaintenanceUI/ScreenRoot/Window/EquipmentTab/CurrentPanel'] = detail,
                ['/ui/ExpeditionMaintenanceUI/ScreenRoot/Window/EquipmentTab/CurrentPanel/Title'] = nameNode}
            _EntityService = {GetEntityByPath=function(_, p) return paths[p] end}
            moves = {}
            _UILogic = {SetSiblingIndex=function(_, t, i) table.insert(moves, i) end}
            _PresentationCopyCatalogLogic = {Text=function(_, k) return k end,
                Format=function(_, k, a) return k .. '(' .. table.concat(a, '|') .. ')' end}
            _RewardIconStripPresenterLogic = {FormatAmount=function(_, n) return 'x' .. tostring(n) end}
            UITransformAxis = {Vertical=1}
            gridNode = node('EquipmentGrid'); gridNode.UITransformComponent.RectSize = {x=1090, y=500}
            scroll = 0
            _ExpeditionMaintenanceGridPresenterLogic = {EquipmentIndexByItemId={I1=3}, EquipmentGridView={Entity=gridNode,
                FixedCount=10, CellSize={x=100, y=100}, Spacing={x=10, y=10}, Padding={left=0, right=0, top=0, bottom=0},
                TotalCount=13, GetScrollNormalizedPosition=function() return scroll end}}
            local rects = {EquipmentGrid={minX=-900, maxX=190, minY=-250, maxY=250}, CurrentPanel={minX=300, maxX=700, minY=-300, maxY=300}}
            _HelpOverlayLogic = {LocalRect=function(_, target) return rects[target.Name] end}
            shown = {}
            _RewardAcquireOverlayLogic = {Show=function(_, e, s) table.insert(shown, {entries=e, source=s}) end}
            sent = 0
            _ExpeditionMaintenanceActionControllerLogic = {DismantleConfirmed=function() sent = sent + 1 end}
            local s = _ExpeditionMaintenanceInteractionSupportLogic
            s._T = {}; s.PendingEquipmentAction = ''; s.PendingEquipmentItemId = ''
            s.EquipmentConfirmPopup = popup
            s.EquipmentConfirmMessageText = {Text=''}
            confirmButton = node('ConfirmButton'); confirmButton.TextGUIRendererComponent.Text = 'OK'
            s.EquipmentConfirmButton = {Entity=confirmButton}
            popup:GetChildByName('Title').TextGUIRendererComponent.Text = 'Confirm needed'
            snapshot = {inventory={items={I1={kind='EQUIPMENT', salePrice=1500, displayName='raw'}}}}
            s:Install('default', {GetSnapshot=function() return snapshot end, GetSelectedItemId=function() return 'I1' end,
                StatusText={Text=''}, GetBridge=function() return {} end, GetSelectedCharacterId=function() return '' end})
        """)

    def test_sale_quotes_price_and_asks_once_more(self):
        self.h.lua.execute(r"""
            local s = _ExpeditionMaintenanceInteractionSupportLogic
            s:SupportOpenEquipmentConfirm('default', 'DISMANTLE', 'ui.maintenance.141')
            assert(popup.Enable and popup.Parent == window, 'lifted above the grid and detail panel')
            assert(popup.kids.Title.TextGUIRendererComponent.Text == 'ui.asset.082')
            assert(s.EquipmentConfirmMessageText.Text == 'ui.maintenance.sale_item_line(Wood Staff)')
            local row = popup.kids.PriceRow
            assert(row.Enable and row.kids.Amount.TextGUIRendererComponent.Text == '1500')
            assert(confirmButton.TextGUIRendererComponent.Text == 'ui.maintenance.sale_sell_button')
            s:SupportEquipmentConfirmButton('default')
            assert(final.Enable and sent == 0, 'the first sell button only asks')
            assert(final.kids.Question.TextGUIRendererComponent.Text == 'ui.maintenance.141')
            assert(not popup.kids.Title.Enable and not popup.kids.PriceRow.Enable,
                'the small window replaces the sale popup (2026-10-10)')
            assert(popup.kids.Shade.Enable or popup.kids.Backdrop.Enable, 'the spotlight / dim film stays under it')
            assert(final.kids.Backdrop.SpriteGUIRendererComponent.Color.a == 0, 'no second dim over the spotlight')
            -- The final X (and Esc / outside tap) is wired to SupportCancelEquipmentConfirm: back to the warehouse.
            s:SupportCancelEquipmentConfirm('default')
            assert(not final.Enable and not popup.Enable and sent == 0, 'X ends the sale')
            assert(popup.kids.Title.Enable and popup.kids.PriceRow.Enable, 'hidden parts come back for the next sale')
            s:SupportOpenEquipmentConfirm('default', 'DISMANTLE', 'ui.maintenance.141')
            s:SupportEquipmentConfirmButton('default'); s:SupportFinalEquipmentSale('default')
            assert(sent == 1 and not final.Enable and not popup.Enable and popup.kids.Title.Enable)
            s:SupportShowSaleReward(); s:SupportShowSaleReward()
            assert(#shown == 1 and shown[1].source == 'EQUIPMENT_SALE' and shown[1].entries[1].itemId == 'gold'
                and shown[1].entries[1].amount == 1500 and shown[1].entries[1].amountText == 'x1500', 'one meso card')
        """)

    def test_refused_sale_pays_nothing_and_swap_keeps_one_press(self):
        self.h.lua.execute(r"""
            local s = _ExpeditionMaintenanceInteractionSupportLogic
            s:SupportOpenEquipmentConfirm('default', 'DISMANTLE', 'q')
            s:SupportEquipmentConfirmButton('default'); s:SupportFinalEquipmentSale('default')
            s:SupportDropSaleReward(); s:SupportShowSaleReward()
            assert(#shown == 0)
            local swapped = 0
            _ExpeditionMaintenanceActionControllerLogic.SwapSelected = function() swapped = swapped + 1 end
            s:SupportOpenEquipmentConfirm('default', 'SWAP', 'swap?')
            assert(popup.kids.Title.TextGUIRendererComponent.Text == 'Confirm needed' and not popup.kids.PriceRow.Enable)
            assert(confirmButton.TextGUIRendererComponent.Text == 'OK')
            s:SupportEquipmentConfirmButton('default')
            assert(swapped == 1 and not final.Enable)
        """)

    def test_scrolled_out_card_has_no_hole(self):
        self.h.lua.execute(r"""
            local s = _ExpeditionMaintenanceInteractionSupportLogic
            _ExpeditionMaintenanceGridPresenterLogic.EquipmentGridView.TotalCount = 100
            _ExpeditionMaintenanceGridPresenterLogic.EquipmentIndexByItemId = {I1=3}
            scroll = 1  -- 10 rows of 110 in a 500 tall view: the first row is 600 above the top edge
            assert(s:SelectedCellRect(s:GetContext('default'), popup) == nil)
            _ExpeditionMaintenanceGridPresenterLogic.EquipmentIndexByItemId = {I1=93}
            local r = s:SelectedCellRect(s:GetContext('default'), popup)
            assert(r ~= nil and math.abs(r.minX - (-680)) < 0.01 and math.abs(r.minY - (-250)) < 0.01
                and math.abs(r.maxY - (-150)) < 0.01, 'last row sits at the bottom')
        """)

    def test_film_is_cut_around_the_card_and_the_detail_panel(self):
        self.h.lua.execute(r"""
            local s = _ExpeditionMaintenanceInteractionSupportLogic
            s:SupportOpenEquipmentConfirm('default', 'DISMANTLE', 'q')
            local shade, lit = popup.kids.Shade, 0
            local function inside(x, y)
                for i = 1, 12 do
                    local t = shade.kids['Tile' .. i]
                    if t ~= nil and t.Enable then
                        local p, z = t.UITransformComponent.anchoredPosition, t.UITransformComponent.RectSize
                        if math.abs(x - p.x) < z.x / 2 and math.abs(y - p.y) < z.y / 2 then return true end
                    end
                end
                return false
            end
            assert(not inside(-630, 200), 'selected card (third in the first row) stays lit')
            assert(inside(-850, 200), 'the other cards are dimmed')
            assert(not inside(500, 0), 'detail panel stays lit')
            assert(inside(0, 0) and inside(-630, 80) and inside(-1500, 900), 'everything else is dimmed')
            assert(popup.kids.Backdrop.SpriteGUIRendererComponent.Color.a == 0, 'full backdrop yields to the cut film')
            _ExpeditionMaintenanceGridPresenterLogic.EquipmentIndexByItemId = {}
            detail.EnabledInHierarchy = false
            s:LayoutConfirmSpotlight(s:GetContext('default'))
            assert(popup.kids.Backdrop.SpriteGUIRendererComponent.Color.a == 0.65, 'nothing measurable: full dim')
        """)


if __name__ == "__main__":
    unittest.main()
