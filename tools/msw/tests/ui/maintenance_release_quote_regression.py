"""Member detail release / retire / promote footer.

A refused release quote must show its reason in the quote popup instead of leaving the loading line,
must not shake the screen, and footer actions must not replay the overview tab entrance motion.
Since 2026-10-09 a squad member or an equipped member is released anyway: the commit clears squads and
presets, returns equipped items and sells items optimized for that member at the regular sale price. The
quote shows the transfer bonus and that sale as meso rows plus two fixed notes, and a confirmed release
hands both amounts to the shared reward overlay. Runs the logic in Lua 5.4; Maker persistence and the
market DB are outside this fixture.
"""
import csv
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness

CODES = {
    "CHARACTER_MIN_ROSTER": "roster", "ITEM_LOCKED": "item",
    "CHARACTER_LEVELUP_PENDING": "busy", "CHARACTER_HEAVY_INJURY": "busy", "CHARACTER_JOB_LOCKED": "busy",
    "SOMETHING_NEW": "generic",
}


class MaintenanceReleaseQuoteRegression(unittest.TestCase):
    def test_refused_quote_reason_replaces_the_loading_line(self):
        h = create_harness()
        h.load_class("ExpeditionMaintenanceLifecycleSupportLogic", {"ReleaseBlockedText", "SupportHandleCharacterActionResult"})
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs/LocaleHeadquartersData.csv").open(encoding="utf-8-sig", newline="") as source:
            keys = {row["Key"] for row in csv.DictReader(source)}
        for suffix in set(CODES.values()):
            self.assertIn("ui.maintenance.lifecycle.release_blocked_" + suffix, keys)
        for code, suffix in CODES.items():
            h.lua.execute("""
                local support = _ExpeditionMaintenanceLifecycleSupportLogic
                local quote, confirm, status = {Text='loading'}, {Entity={Enable=true}}, {Text=''}
                _PresentationCopyCatalogLogic = {Text=function(_, key) return key end}
                _RandomConsumablePresentationLogic = {NotifyFailure=function() return false end}
                support.GetContext = function() return {GetTemp=function() return {} end, GetSnapshot=function() return {} end,
                    ReleaseQuoteText=quote, ReleaseConfirmButton=confirm, StatusText=status} end
                assert(support:SupportHandleCharacterActionResult('maintenance', 'MarketReleaseQuote', {ok=false, code='%s'}))
                assert(quote.Text == 'ui.maintenance.lifecycle.release_blocked_%s', quote.Text)
                assert(confirm.Entity.Enable == false and status.Text == '')
            """ % (code, suffix))

    def test_quote_summary_no_longer_blocks_squad_or_equipment(self):
        h = create_harness()
        h.load_class("TransferMarketApplicationLogic", {"ValidateReleasePreparationData"})
        h.load_class("PlayerInventorySupportLogic", {"OptimizedItemsFor", "HasPendingEngravingChoice", "PriceOptimizedSale"})
        h.lua.execute("""
            -- a68c9f651: ownership reads use GetOwned, which delegates to Get in production.
            _EquipmentCatalogLogic = {Get=function(_, id) return {localeKey='equip.' .. id} end,
                GetOwned=function(self, id) return self:Get(id) end}
            _InventoryOperationCatalogLogic = {GetDismantleReward=function(_, level)
                return {equipmentLevel=level, rewards={gold=10 * level}} end}
            local squads = {squads={{squadId='squad-01', memberIds={'hero', 'b', 'c'}}},
                dispatchPresets={['PRESET:1']={memberIds={'x', 'y', 'z'}}}}
            local inventory = {items={
                sword={templateId='sword', slot='WEAPON'},
                mail={templateId='mail', slot='ARMOR', optimizedCharacterId='hero', equipmentLevel=3},
                spare={templateId='ring', slot='ACCESSORY', optimizedCharacterId='hero', itemLevel=5},
                other={templateId='bow', optimizedCharacterId='b'}},
                equippedByCharacter={hero={weapon='sword', armor='mail', accessory=''}}}
            local r = _TransferMarketApplicationLogic:ValidateReleasePreparationData(squads, inventory, 'hero')
            assert(r.ok and r.inSquad == true, 'squad membership is a warning, not a refusal')
            assert(r.returnedItemCount == 1, 'only the non-exclusive equipped sword returns: ' .. tostring(r.returnedItemCount))
            assert(#r.soldItems == 2 and r.soldItems[1].itemInstanceId == 'mail'
                and r.soldItems[2].itemInstanceId == 'spare' and r.soldItems[1].localeKey == 'equip.mail')
            assert(r.saleGold == 80, 'regular sale price per level (legacy itemLevel included): ' .. tostring(r.saleGold))
            inventory.pendingEngravingChoice = {itemInstanceId='spare'}
            local locked = _TransferMarketApplicationLogic:ValidateReleasePreparationData(squads, inventory, 'hero')
            assert(not locked.ok and locked.code == 'ITEM_LOCKED')
            local outsider = _TransferMarketApplicationLogic:ValidateReleasePreparationData(squads, {items={}}, 'x')
            assert(outsider.ok and outsider.inSquad == true, 'a saved preset also counts')
        """)

    def test_commit_cleanup_returns_gear_sells_exclusive_items_and_drops_presets(self):
        h = create_harness()
        crud = {"Hydrate", "GetData", "RestorePayload", "ReplaceData", "CreateWorkingCopy"}
        h.load_class("PlayerInventoryComponent", crud | {"DetachCharacterForMarket", "SellOptimizedForCharacter"})
        h.load_class("PlayerInventorySupportLogic", {"OptimizedItemsFor", "HasPendingEngravingChoice", "PriceOptimizedSale"})
        h.load_class("SquadDataComponent", crud | {"RemoveCharacterFromAllSquads"})
        h.lua.execute("""
            _EquipmentCatalogLogic = {Get=function() return nil end, GetOwned=function(self, id) return self:Get(id) end}
            _InventoryOperationCatalogLogic = {GetDismantleReward=function(_, level)
                return {equipmentLevel=level, rewards={gold=10 * level}} end}
            _SpecialFormationRulesLogic = {RemoveCharacter=function() return {ok=true, changed=false, clearedCount=0} end}
            local inventory, squads = _PlayerInventoryComponent, _SquadDataComponent
            inventory:ReplaceData({schemaVersion=2, dataVersion=4, capacity=60, appliedOps={}, stackables={},
                items={sword={templateId='sword', boundCharacterId='hero'},
                    mail={templateId='mail', boundCharacterId='hero', optimizedCharacterId='hero', equipmentLevel=2},
                    spare={templateId='ring', optimizedCharacterId='hero', equipmentLevel=4}},
                equippedByCharacter={hero={weapon='sword', armor='mail', accessory=''}, b={weapon='', armor='', accessory=''}}})
            squads:ReplaceData({schemaVersion=1, dataVersion=2, activeSquadId='squad-01',
                squads={{squadId='squad-01', version=1, memberIds={'hero', 'b', 'c'}}},
                dispatchPresets={['PRESET:1']={memberIds={'hero', 'b', 'c'}, version=1, lastActionId='a'},
                    ['PRESET:2']={memberIds={'b', 'c', 'd'}, version=1, lastActionId='a'}}})
            local left = squads:RemoveCharacterFromAllSquads('hero', 'cleanup')
            assert(left.ok and left.mutated and left.clearedPresetCount == 1)
            local sq = squads:GetData()
            assert(#sq.squads[1].memberIds == 2 and sq.dispatchPresets['PRESET:1'] == nil and sq.dispatchPresets['PRESET:2'] ~= nil)
            assert(inventory:DetachCharacterForMarket('hero', 'cleanup').ok)
            local gone = inventory:SellOptimizedForCharacter('hero', 'cleanup')
            assert(gone.ok and gone.mutated and #gone.sold == 2 and gone.saleGold == 60, tostring(gone.saleGold))
            local data = inventory:GetData()
            assert(data.items.sword ~= nil and data.items.sword.boundCharacterId == '', 'ordinary gear returns to the warehouse')
            assert(data.items.mail == nil and data.items.spare == nil, 'exclusive gear is sold')
            assert(data.equippedByCharacter.hero == nil)
            local again = inventory:SellOptimizedForCharacter('hero', 'cleanup')
            assert(again.ok and not again.mutated and again.saleGold == 0, 'a retry sells nothing more')
        """)

    def test_quote_rows_notes_and_reward_cards(self):
        h = create_harness()
        h.load_class("ExpeditionMaintenanceLifecycleSupportLogic",
            {"GroupedAmount", "SetReleaseRow", "ClearReleaseQuoteDetails", "RenderReleaseQuote", "ReleaseRewardEntries"})
        h.lua.execute(r"""
            _PresentationCopyCatalogLogic = {Text=function(_, key) return key end,
                Format=function(_, key, args) return key .. '(' .. table.concat(args, '|') .. ')' end}
            _RewardIconStripPresenterLogic = {FormatAmount=function(_, n) return 'x' .. tostring(math.floor(n)) end}
            isvalid = function(v) return v ~= nil end
            local function node(name)
                local n = {Name=name, Enable=true, TextGUIRendererComponent={Text=''}, kids={}}
                function n:GetChildByName(child) return self.kids[child] end
                return n
            end
            local popup = node('ReleaseConfirm')
            for _, row in ipairs({'PayoutRow', 'SaleRow'}) do
                popup.kids[row] = node(row)
                popup.kids[row].kids.Label = node('Label'); popup.kids[row].kids.Amount = node('Amount')
            end
            popup.kids.NoteText = node('NoteText')
            local context = {ReleaseConfirm=popup, ReleaseQuoteText={Text=''}}
            local s = _ExpeditionMaintenanceLifecycleSupportLogic
            -- 2026-10-21: the quote no longer carries listing terms; a legacy startPrice is still never shown.
            s:RenderReleaseQuote(context, {characterName='Ann', releasePayout=1500, saleGold=0, startPrice=3000})
            assert(context.ReleaseQuoteText.Text == 'ui.facility.046(Ann)')
            assert(popup.kids.PayoutRow.Enable and popup.kids.PayoutRow.kids.Amount.TextGUIRendererComponent.Text == '1500')
            assert(popup.kids.PayoutRow.kids.Label.TextGUIRendererComponent.Text == 'ui.maintenance.lifecycle.release_payout_label')
            assert(not popup.kids.SaleRow.Enable, 'no bound gear, no sale row')
            local note = popup.kids.NoteText.TextGUIRendererComponent.Text
            assert(note == 'ui.maintenance.lifecycle.release_note_items\nui.maintenance.lifecycle.release_note_market', note)
            assert(not string.find(note .. context.ReleaseQuoteText.Text, '3000', 1, true), 'auction start price is not shown')
            s:RenderReleaseQuote(context, {characterName='Ann', releasePayout=1500, saleGold=240})
            assert(popup.kids.SaleRow.Enable and popup.kids.SaleRow.kids.Amount.TextGUIRendererComponent.Text == '240')
            s:ClearReleaseQuoteDetails(context)
            assert(not popup.kids.PayoutRow.Enable and not popup.kids.SaleRow.Enable
                and popup.kids.NoteText.TextGUIRendererComponent.Text == '')
            -- 2026-10-10: the exclusive gear sale arrives by mail; the overlay shows the transfer bonus only.
            local cards = s:ReleaseRewardEntries({releasePayout=1500, saleGold=240, saleMailed=true})
            assert(#cards == 1 and cards[1].itemId == 'gold' and cards[1].amount == 1500
                and cards[1].name == 'ui.maintenance.lifecycle.release_payout_label', 'mailed sale gets no card')
            -- Only a sale the server had to credit directly (no mail) is shown as a second card.
            cards = s:ReleaseRewardEntries({releasePayout=1500, saleGold=240, saleMailed=false})
            assert(#cards == 2 and cards[2].amount == 240 and cards[2].amountText == 'x240'
                and cards[2].name == 'ui.maintenance.sale_reward_name', 'direct credit keeps its card')
            assert(#s:ReleaseRewardEntries({releasePayout=1500, saleGold=0}) == 1)
        """)

    def test_release_asks_once_more_before_sending(self):
        # 2026-10-09: the quote's red button opens a small "really release?" window; only its own red button
        # sends the release, and a non-release use of the popup keeps the old path. 2026-10-10: the small window
        # replaces the quote (its parts hide) and closing it ends the whole flow; the quote opens complete again.
        h = create_harness()
        h.load_class("ExpeditionMaintenanceLifecycleSupportLogic",
            {"Install", "GetContext", "ReleaseFinalPopup", "SupportReleaseButton", "SupportCloseReleaseFinal",
             "SupportFinalRelease", "SupportConfirmRelease", "SupportCancelRelease"})
        h.load_class("ExpeditionMaintenanceInteractionSupportLogic", {"SupportSwapToFinal", "SupportRestoreFromFinal"})
        h.lua.execute(r"""
            _PresentationCopyCatalogLogic = {Text=function(_, key) return key end}
            isvalid = function(v) return v ~= nil end
            local moves = {}
            _UILogic = {SetSiblingIndex=function(_, t, index) table.insert(moves, index) end}
            _UIPresentationMotionLogic = {Cancel=function() end}
            _UtilLogic = {NewGuid=function() return 'g' end}
            _SupportDiagnosticLogic = {BeginRequest=function(_, op, id) return id end}
            local sent = 0
            _GameRequestBridgeMarketLogic = {RequestReleaseCharacter=function() sent = sent + 1 end}
            local promotionNotice = false
            _ExpeditionMaintenanceActionControllerLogic = {ConfirmPromotionAction=function() return promotionNotice end}
            local function node(name)
                local n = {Name=name, Enable=true, UITransformComponent={}, TextGUIRendererComponent={Text=''},
                    ButtonComponent={Enable=true}, SpriteGUIRendererComponent={Color={a=0}}, kids={}, order={}}
                function n:GetChildByName(child) return self.kids[child] end
                n.Children = {ToTable=function() return n.order end}
                function n:Add(child) self.kids[child.Name] = child; table.insert(self.order, child) end
                return n
            end
            Color = Color or function(r, g, b, a) return {r=r, g=g, b=b, a=a} end
            local popup = node('ReleaseConfirm')
            for _, k in ipairs({'Backdrop', 'Title', 'PayoutRow', 'SaleRow', 'ReleaseConfirmButton', 'DismissOutsideTop'}) do popup:Add(node(k)) end
            popup.kids.SaleRow.Enable = false
            local final = node('FinalConfirm'); final.Enable = false
            for _, k in ipairs({'Backdrop', 'Frame', 'Question', 'CloseButton', 'ReleaseButton'}) do final:Add(node(k)) end
            popup:Add(final)
            local action, version, temp = 'RELEASE', 7, {}
            local context = {ReleaseConfirm=popup, ReleaseQuoteText={Text='', Entity={}},
                ReleaseConfirmButton={Entity={Enable=true}}, ReleaseCancelButton={Entity={Enable=true}},
                StatusText={Text=''}, GetTemp=function() return temp end, GetBridge=function() return {} end,
                GetSelectedCharacterId=function() return 'C1' end,
                GetPendingCharacterAction=function() return action end, SetPendingCharacterAction=function(v) action = v end,
                GetPendingReleaseVersion=function() return version end, SetPendingReleaseVersion=function(v) version = v end}
            local s = _ExpeditionMaintenanceLifecycleSupportLogic
            s:Install('default', context)
            s:SupportReleaseButton('default')
            assert(final.Enable and sent == 0, 'first press only asks')
            assert(final.kids.Question.TextGUIRendererComponent.Text == 'ui.maintenance.lifecycle.release_final_question')
            assert(final.kids.ReleaseButton.TextGUIRendererComponent.Text == 'ui.asset.196')
            assert(not popup.kids.Title.Enable and not popup.kids.PayoutRow.Enable and not popup.kids.ReleaseConfirmButton.Enable,
                'the small window replaces the quote instead of stacking on it')
            assert(popup.kids.Backdrop.Enable and popup.kids.DismissOutsideTop.Enable,
                'the quote film and the outside-tap strips stay under the window')
            assert(final.kids.Backdrop.SpriteGUIRendererComponent.Color.a == 0,
                'the quote film alone dims the screen: no second dim makes the final step darker')
            -- The X (and Esc / outside tap through the dismiss catalog) is wired to SupportCancelRelease.
            s:SupportCancelRelease('default')
            assert(not final.Enable and not popup.Enable and sent == 0, 'X ends the whole release flow')
            assert(popup.kids.Title.Enable and popup.kids.PayoutRow.Enable and not popup.kids.SaleRow.Enable,
                'hidden parts come back as they were for the next quote')
            popup.Enable = true; version, action = 7, 'RELEASE'  -- a fresh quote
            s:SupportReleaseButton('default'); s:SupportFinalRelease('default')
            assert(sent == 1 and final.Enable and not final.kids.ReleaseButton.ButtonComponent.Enable,
                'the final red button sends once and waits for the answer')
            s:SupportCancelRelease('default')
            assert(not final.Enable and not popup.Enable and popup.kids.Title.Enable, 'the answer closes everything')
            popup.Enable = true; version, action = 7, 'RELEASE'  -- a fresh quote
            s:SupportReleaseButton('default')
            assert(final.kids.ReleaseButton.ButtonComponent.Enable, 'a new final window starts pressable')
            s:SupportCancelRelease('default')
            action, promotionNotice = 'NOTICE', true
            s:SupportReleaseButton('default')
            assert(not final.Enable and sent == 1, 'a promotion notice in the same popup keeps its one-press path')
        """)

    def test_escape_reaches_a_lifted_popup_through_its_boot_entity(self):
        # LiftConfirmPopups moves the release / promotion popups under Window, so their authored dismiss paths
        # stop resolving. Escape and outside taps must still press the X resolved at boot (2026-10-09).
        h = create_harness()
        h.load_class("UIScreenDismissLogic", {"IsActive", "GetActiveEntry", "DismissEntry"})
        h.lua.execute(r"""
            isvalid = function(v) return v ~= nil end
            ButtonClickEvent = function(target) return {target=target} end
            _UITransitionStatusLogic = {IsIdle=function() return true end}
            _UIScreenStateLogic = {CurrentScreen='MEMBER_DETAIL', CurrentProductSection=''}
            _EntityService = {GetEntityByPath=function() return nil end}
            local pressed = 0
            local close = {EnabledInHierarchy=true, ButtonComponent={Enable=true}}
            function close:SendEvent() pressed = pressed + 1 end
            local entry = {screen='*', owner='/ui/X/CharacterTab/ReleaseConfirm/FinalConfirm', target='/ui/X/CharacterTab/ReleaseConfirm/FinalConfirm/CloseButton',
                size='S', action='', ownerEntity={EnabledInHierarchy=true}, targetEntity=close}
            local d = _UIScreenDismissLogic
            d.Entries = {entry}; d.InputCooldown = 0
            d:DismissEntry(entry, 'ESC')
            assert(pressed == 1, 'the boot-resolved X is pressed even though its path moved')
        """)

    def test_confirm_popups_draw_above_member_chrome(self):
        # The backdrop only dims what draws before it; MemberChrome (header/footer) is the window's last child.
        h = create_harness()
        h.load_class("MaintenanceDetailLayoutLogic", {"LiftConfirmPopups"})
        h.lua.execute("""
            local order, moves = {}, 0
            _UILogic = {SetSiblingIndex=function(_, t, index) table.insert(order, t.owner .. '@' .. index) end}
            isvalid = function(v) return v ~= nil end
            local tab, window = {Name='CharacterTab'}, {Name='Window'}
            local function popup(name)
                local p = {Name=name, Parent=tab}
                p.UITransformComponent = {owner=name}
                function p:AttachTo(parent) moves = moves + 1 self.Parent = parent return true end
                return p
            end
            local view = {PromotionConfirmPopup=popup('Promotion'), ReleaseConfirm=popup('Release')}
            local layout = _MaintenanceDetailLayoutLogic
            layout.GetContext = function(_, key) return key == 'maintenance' and view or nil end
            layout:LiftConfirmPopups(window)
            assert(view.ReleaseConfirm.Parent == window and moves == 2)
            assert(order[#order] == 'Release@1000000', 'both popups end after MemberChrome')
            layout:LiftConfirmPopups(window)
            assert(moves == 2, 'a later staging only re-sorts, it does not re-parent')
        """)

    def test_release_quote_refusal_does_not_shake(self):
        h = create_harness()
        h.load_class("UIInteractionFeedbackLogic", {"IsBackgroundOperation", "ShouldShakeRejection"})
        h.lua.execute("""
            _UIScreenStateLogic = {CurrentScreen='MEMBER_DETAIL'}
            local feedback = _UIInteractionFeedbackLogic
            assert(not feedback:ShouldShakeRejection('MarketReleaseQuote', 'CHARACTER_IN_SQUAD'))
            assert(feedback:ShouldShakeRejection('ReleaseCharacter', 'CHARACTER_IN_SQUAD'))
        """)

    def test_footer_actions_keep_the_overview_still(self):
        h = create_harness()
        h.load_class("MaintenanceDetailLayoutLogic", {"ShowOverviewTab"})
        h.lua.execute("""
            local layout = _MaintenanceDetailLayoutLogic
            local selected, hidden = {}, 0
            layout.SelectDetailTab = function(_, tab) table.insert(selected, tab) end
            layout.GetContext = function() return {HideSkillTooltip=function() hidden = hidden + 1 end} end
            layout.DetailTab = 'OVERVIEW'
            layout:ShowOverviewTab()
            assert(#selected == 0 and hidden == 1, 'an open overview must not replay its entrance motion')
            layout.DetailTab = 'GROWTH'
            layout:ShowOverviewTab()
            assert(#selected == 1 and selected[1] == 'OVERVIEW')
        """)


if __name__ == "__main__":
    unittest.main()
