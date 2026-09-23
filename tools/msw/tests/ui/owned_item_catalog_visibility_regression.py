"""Owned materials and consumables stay visible without a special adapter."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness


class OwnedItemVisibility(unittest.TestCase):
    def test_empty_roster_builds_account_material_and_consumable_views(self):
        h = create_harness()
        h.load_class("ExpeditionMaintenanceGrowthItemPolicyLogic", only={
            "BuildGrowthItemView", "AppendUnlistedOwnedSlots", "OwnedCount"})
        h.lua.execute("""
            local view=_ExpeditionMaintenanceGrowthItemPolicyLogic
            view.GetSkillRuleSnapshot=function()return {} end
            view.FindOwnedSkillStone=function()return "" end
            view.FindEngravingCandidate=function()return nil end
            view.AppendGrowthEngravingSlots=function()end
            view.AppendGrowthMaterialSlots=function()end
            view.DecorateGrowthSlots=function()end
            _ExpeditionMaintenanceRosterPolicyLogic={StackableCount=function(_,snapshot,id)
                return snapshot.stackables[id] or 0 end}
            _PresentationCopyCatalogLogic={Text=function(_,key)return key end}
            local catalog={entries={
                mat_new={itemId="mat_new",storageCategory="MATERIAL",quantitySource="STACKABLE",matchMode="EXACT"},
                potion_new={itemId="potion_new",storageCategory="CONSUMABLE",quantitySource="STACKABLE",matchMode="EXACT"},
                mastery_stone_b={itemId="mastery_stone_b",storageCategory="CONSUMABLE",quantitySource="STACKABLE",matchMode="EXACT"}}}
            _GrowthItemCatalogLogic={GetSnapshot=function()return catalog end}
            _ItemUseCatalogLogic={Resolve=function(_,id)
                if id=="mastery_stone_b" then return {useKind="MASTERY",enabled=true} end
                return {useKind="NONE",enabled=true}
            end}
            local snapshot={wallet={},stackables={mat_new=3,potion_new=2,mastery_stone_b=1}}
            local materials=view:BuildGrowthItemView(snapshot,nil,"","","MATERIAL")
            local consumables=view:BuildGrowthItemView(snapshot,nil,"","","CONSUMABLE")
            byCategory={materials=materials,consumables=consumables}
        """)
        result = h.lua.globals().byCategory
        self.assertEqual(len(list(result.materials.slots.values())), 1)
        self.assertEqual(result.materials.slots[1].itemId, "mat_new")
        self.assertEqual(result.materials.slots[1].count, 3)
        consumables = {slot.itemId: slot for slot in result.consumables.slots.values()}
        self.assertEqual(set(consumables), {"potion_new", "mastery_stone_b"})
        self.assertEqual(consumables["potion_new"].disabledReason, "USE_UNSUPPORTED")
        self.assertFalse(consumables["mastery_stone_b"].usable)

    def test_owned_rows_keep_use_reasons_and_ignore_empty_retired_items(self):
        h = create_harness()
        h.load_class("ExpeditionMaintenanceGrowthItemPolicyLogic", only={"AppendUnlistedOwnedSlots", "OwnedCount"})
        h.load_class("GrowthItemCatalogLogic", only={"Resolve"})
        h.load_class("SkillMasteryUILogic", only={"Confirm", "Close", "TotalSpend"})
        h.lua.execute("""
            _ExpeditionMaintenanceRosterPolicyLogic={StackableCount=function(self, snapshot, itemId)
                return snapshot.stackables[itemId] or 0
            end}
            _ItemUseCatalogLogic={Resolve=function(self, itemId)
                if itemId=="mat_new" then return {useKind="NONE", enabled=true} end
                if itemId=="potion_new" then return {useKind="NONE", enabled=true} end
                if itemId=="mastery_stone_b" then return {useKind="MASTERY", enabled=true} end
                return nil
            end}
            local slots={}
            local function push(entry) table.insert(slots, entry) end
            local catalog={entries={
                mat_new={itemId="mat_new", storageCategory="MATERIAL", quantitySource="STACKABLE", matchMode="EXACT"},
                potion_new={itemId="potion_new", storageCategory="CONSUMABLE", quantitySource="STACKABLE", matchMode="EXACT"},
                mastery_stone_b={itemId="mastery_stone_b", storageCategory="CONSUMABLE", quantitySource="STACKABLE", matchMode="EXACT"},
                retired_remedy={itemId="retired_remedy", storageCategory="CONSUMABLE", quantitySource="STACKABLE", matchMode="EXACT"},
            }}
            local snapshot={stackables={mat_new=3, potion_new=2, mastery_stone_b=1, retired_remedy=0}}
            _ExpeditionMaintenanceGrowthItemPolicyLogic:AppendUnlistedOwnedSlots(snapshot, catalog, "MATERIAL", false, slots, push)
            _ExpeditionMaintenanceGrowthItemPolicyLogic:AppendUnlistedOwnedSlots(snapshot, catalog, "CONSUMABLE", false, slots, push)
            local byId={}
            for _,slot in ipairs(slots) do byId[slot.itemId]=slot end
            materialId, materialCount = byId.mat_new.itemId, byId.mat_new.count
            potionReason, potionUsable = byId.potion_new.disabledReason, byId.potion_new.usable
            masteryUsable = byId.mastery_stone_b.usable
            listed = #slots
            local resolved=_GrowthItemCatalogLogic:Resolve({
                entries={},
                prefixes={
                    {itemId="skill_stone.", matchMode="PREFIX"},
                    {itemId="skill_stone.skill_monster_", matchMode="PREFIX"},
                },
            }, "skill_stone.skill_monster_mon_slime")
            longest = resolved.itemId
            local ui=_SkillMasteryUILogic
            ui.ItemId="mastery_stone_b"
            ui.RowViews=function() return {} end
            ui.TotalSpend=function() return 0 end
            ui.SetOpen=function() end
            requests=0
            _GameRequestBridgeCharacterLogic={RequestUseMasteryItem=function() requests=requests+1 end}
            ui:Confirm()
            ui:Close()
        """)
        self.assertEqual(h.lua.globals().materialId, "mat_new")
        self.assertEqual(h.lua.globals().materialCount, 3)
        self.assertEqual(h.lua.globals().potionReason, "USE_UNSUPPORTED")
        self.assertEqual(h.lua.globals().potionUsable, False)
        self.assertEqual(h.lua.globals().masteryUsable, False)
        self.assertEqual(h.lua.globals().listed, 3)
        self.assertEqual(h.lua.globals().longest, "skill_stone.skill_monster_")
        self.assertEqual(h.lua.globals().requests, 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
