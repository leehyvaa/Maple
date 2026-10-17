"""Bag keep-slot padlock (2026-10-18): the gold-ringed top-left bag cell carries a small gold padlock whose
hover (PC) or tap (mobile) opens a two-line card explaining the slot. Runs the authored presenter with
entity doubles; native rasterization, raycast order and Maker rendering are outside this fixture.
"""
import csv
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness

CATALOGS = ROOT / 'RootDesk/MyDesk/Data/Catalogs'
KEY = 'ui.manual.keep_slot_tooltip'


class BagKeepSlotLock(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('ManualExplorationInventoryPresentationLogic', only={
            'ApplyKeepSlotRing', 'KeepRingHost', 'CreateKeepRing', 'PaintKeepRing', 'ApplyKeepSlotLock',
            'CreateKeepLock', 'WireKeepLock', 'FindKeepSlotTip', 'SetKeepSlotTip', 'HideKeepSlotTip',
            'BuildKeepLockPixels'})
        self.h.lua.execute('''
            local vector = {}
            Vector2 = function(x, y) return setmetatable({x = x, y = y}, vector) end
            Vector3 = function(x, y, z) return {x = x, y = y, z = z} end
            Color = setmetatable({FromHexCode = function(hex)
                return {r = tonumber(hex:sub(2, 3), 16) / 255, g = tonumber(hex:sub(4, 5), 16) / 255,
                    b = tonumber(hex:sub(6, 7), 16) / 255, a = 1} end},
                {__call = function(_, r, g, b, a) return {r = r, g = g, b = b, a = a} end})
            UITouchEnterEvent, UITouchExitEvent, UITouchDownEvent = 'enter', 'exit', 'down'
            _UILogic = {SetSiblingIndex = function(_, t, i) t.sibling = i end}
            _PresentationCopyCatalogLogic = {Text = function(_, key) return 'T:' .. key end}
            logs = {}
            function log(m) table.insert(logs, m) end
            local serial = 0
            function node(name, parent)
                serial = serial + 1
                local e = {Id = 'e' .. serial, Name = name, Parent = parent, Enable = true, EnabledInHierarchy = true,
                    children = {}, events = {},
                    UITransformComponent = {RectSize = Vector2(80, 80), anchoredPosition = Vector2(0, 0)}}
                function e:GetChildByName(n) return self.children[n] end
                function e:ConnectEvent(kind, fn) self.events[kind] = fn return kind end
                function e:AddComponent(kind)
                    if kind == 'PixelGUIRendererComponent' then
                        self.PixelGUIRendererComponent = {ResetWithColors = function(r, c, rows, px)
                            r.cols, r.rows, r.pixels = c, rows, px end}
                    else self[kind] = {} end
                end
                function e:RemoveComponent(kind) self[kind] = nil end
                function e:Destroy() self.destroyed = true end
                function e:Clone(n)
                    local copy = node(n, self.Parent)
                    copy.SpriteGUIRendererComponent = {}
                    self.Parent.children[n] = copy
                    return copy
                end
                if parent ~= nil then parent.children[name] = e end
                return e
            end
            bag = node('InventoryRoot', nil)
            bag.UITransformComponent.RectSize = Vector2(432, 600)
            function bag.UITransformComponent:ToLocalPoint(p) return p end
            tip = node('KeepSlotTip', bag)
            tip.Enable = false
            tip.UITransformComponent.RectSize = Vector2(420, 92)
            node('Label', tip).TextGUIRendererComponent = {Text = ''}
            grid = node('Grid', bag)
            cell = node('Cell1', grid)
            node('GradeFrame', cell)
            node('Quantity', cell)
            p = _ManualExplorationInventoryPresentationLogic
        ''')

    def test_padlock_rides_the_keep_cell_and_follows_recycling(self):
        self.h.lua.execute('''
            p:ApplyKeepSlotRing(cell, true)
            local lock = cell.children.KeepLock
            assert(lock ~= nil and lock.Enable, 'keep cell has no padlock')
            assert(lock.SpriteGUIRendererComponent == nil and lock.UITouchReceiveComponent ~= nil)
            assert(lock.PixelGUIRendererComponent.RaycastTarget == true, 'the padlock must receive hover')
            local t = lock.UITransformComponent
            assert(t.AnchorsMin.x == 0 and t.AnchorsMin.y == 1, 'pinned to the top-left corner')
            assert(t.anchoredPosition.x > 0 and t.anchoredPosition.y < 0, 'kept inside the cell, clear of the grid mask')
            assert(t.RectSize.x == p.KeepLockCols and t.RectSize.y == p.KeepLockRows)
            -- Recycling the cell to another index hides it; the ring's existing contract is unchanged.
            p:ApplyKeepSlotRing(cell, false)
            assert(not lock.Enable and not cell.children.KeepRing.Enable)
            p:ApplyKeepSlotRing(cell, true)
            assert(cell.children.KeepLock == lock and lock.Enable, 'the padlock is reused, not cloned again')
        ''')

    def test_hover_and_tap_open_the_card_beside_the_padlock(self):
        self.h.lua.execute('''
            p:ApplyKeepSlotRing(cell, true)
            local lock = cell.children.KeepLock
            function lock.UITransformComponent:ToWorldPoint() return {x = -180, y = 250, z = 0} end
            lock.events.enter()
            assert(tip.Enable and tip.children.Label.TextGUIRendererComponent.Text == 'T:ui.manual.keep_slot_tooltip')
            local pos = tip.UITransformComponent.anchoredPosition
            assert(pos.y < 250, 'opens below the padlock')
            assert(pos.x >= -216 and pos.x + 420 <= 216, 'stays inside the bag panel')
            lock.events.exit()
            assert(not tip.Enable)
            -- Touch screens have no hover: a tap toggles.
            lock.events.down(); assert(tip.Enable)
            lock.events.down(); assert(not tip.Enable)
            -- Recycling the cell away or a session reset never leaves the card open.
            lock.events.enter(); p:ApplyKeepSlotRing(cell, false); assert(not tip.Enable)
            p:ApplyKeepSlotRing(cell, true); lock.events.enter(); p:HideKeepSlotTip(bag); assert(not tip.Enable)
        ''')

    def test_padlock_raster_is_a_gold_lock_with_shackle_on_top(self):
        self.h.lua.execute('''
            local px = p:BuildKeepLockPixels()
            local cols, rows = p.KeepLockCols, p.KeepLockRows
            assert(#px == cols * rows)
            local function at(col, row) return px[(row - 1) * cols + col] end
            local mid = math.floor(cols / 2)
            -- Rows run bottom to top: the solid body is low, the shackle arch is high with a see-through hole.
            local body = at(mid - 3, 3)
            assert(body.a > 0.99 and body.r > 0.9 and body.b < 0.5, 'body is not solid gold')
            assert(at(mid, rows - 1).a > 0.9, 'no shackle arch across the top')
            assert(at(mid, rows - 6).a < 0.05 and at(mid + 1, rows - 6).a < 0.05, 'the shackle has no hole')
            local legs = 0
            for col = 1, cols do if at(col, rows - 6).a > 0.5 then legs = legs + 1 end end
            assert(legs >= 4, 'the shackle has no legs beside the hole')
            local key = at(mid, 6)
            assert(key.a > 0.99 and key.r < 0.5, 'no dark keyhole in the body')
            assert(at(1, 1).a == 0 and at(cols, rows).a == 0, 'corners are transparent')
        ''')

    def test_tooltip_copy_exists_in_every_language_as_two_lines(self):
        with open(CATALOGS / 'LocaleAdventureData.csv', encoding='utf-8-sig', newline='') as handle:
            rows = {row['Key']: row for row in csv.DictReader(handle)}
        self.assertIn(KEY, rows)
        self.assertIn(KEY, (CATALOGS / 'ContentLocaleKeys.csv').read_text(encoding='utf-8-sig').split())
        self.assertEqual(rows[KEY]['ko'], '던전에서 패퇴 시 지킬 수 있는 아이템 슬롯입니다.\\n'
                                          '다만 다른 탐험대와의 전투에선 지킬 수 없습니다.')
        for lang in ['en', 'zh-cn', 'zh-tw', 'ja', 'es']:
            self.assertIn('\\n', rows[KEY][lang], lang)


if __name__ == '__main__':
    unittest.main()
