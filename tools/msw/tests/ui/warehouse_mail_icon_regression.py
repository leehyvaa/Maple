"""Warehouse display grades and recycled mailbox icon positioning."""
import csv
import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class WarehouseMailPresentation(unittest.TestCase):
    def test_all_three_categories_group_by_visual_grade_without_changing_owned_rows(self):
        h = create_harness()
        h.load_class("ExpeditionMaintenanceGrowthItemPolicyLogic", only={"DecorateGrowthSlots"})
        h.load_class("GrowthItemCatalogLogic", only={"Resolve", "ResolveItemGrade", "GradeOrder", "LevelGrade"})
        folder = ROOT / "RootDesk/MyDesk/Data/Catalogs"
        def read(name):
            with (folder / (name + ".csv")).open(encoding="utf-8-sig", newline="") as f:
                return list(csv.DictReader(f))
        definitions = read("GrowthItemCatalogData")
        skills = read("MonsterSkillData")
        catalog = {"entries": {r["itemId"]: r for r in definitions if r["matchMode"] == "EXACT"},
                   "prefixes": [r for r in definitions if r["matchMode"] == "PREFIX"]}
        h.lua.globals().catalog = h.lua.table_from(catalog, recursive=True)
        h.lua.globals().skills = h.lua.table_from({r["skillId"]: r for r in skills}, recursive=True)
        h.lua.execute('''
            local c=_GrowthItemCatalogLogic
            c.GetSnapshot=function()return catalog end
            c.ItemName=function(_,_,id)return id end
            c.ItemIconRuid=function()return 'icon' end
            c.ItemDescription=function()return 'detail' end
            c.ItemSortOrder=function(self,cat,id)return tonumber(self:Resolve(cat,id).sortOrder) end
            c.ItemStorageCategory=function(self,cat,id)return self:Resolve(cat,id).storageCategory end
            _PresentationAssetCatalogLogic={GetEquipmentVisual=function()return nil end}
            _MonsterSkillCatalogLogic={Get=function(_,id)return skills[id] end}
            _InventoryOperationCatalogLogic={CanonicalTimeAcceleratorId=function(_,id)return id end,
                CanonicalEngravingScrollId=function(_,id)return id end}
            _PlayerInventorySupportLogic={CanonicalEngravingScrollId=function(_,id)return id end}
        ''')
        rank = {"COMMON": 1, "RARE": 2, "EPIC": 3, "UNIQUE": 4, "LEGENDARY": 5, "ULTIMATE": 6}
        for category in ("CONSUMABLE", "MATERIAL", "SKILL_STONE"):
            with self.subTest(category=category):
                ids = [r["itemId"] for r in definitions if r["matchMode"] == "EXACT" and r["storageCategory"] == category]
                grades = {r["itemId"]: r["visualGrade"] for r in definitions}
                orders = {r["itemId"]: float(r["sortOrder"]) for r in definitions}
                if category == "SKILL_STONE":
                    prefix = next(r for r in definitions if r["itemId"] == "skill_stone.")
                    ids.extend("skill_stone." + r["skillId"] for r in skills)
                    grades.update({"skill_stone." + r["skillId"]: r["grade"] for r in skills})
                    orders.update({"skill_stone." + r["skillId"]: float(prefix["sortOrder"]) for r in skills})
                random.Random(42).shuffle(ids)
                slots = [{"itemId": ident, "kind": "ITEM", "count": index + 1, "usable": True,
                          "slotId": "slot_" + str(index), "actionPayload": {"itemId": ident}} for index, ident in enumerate(ids)]
                h.lua.globals().slots = h.lua.table_from(slots, recursive=True)
                h.lua.execute("_ExpeditionMaintenanceGrowthItemPolicyLogic:DecorateGrowthSlots(catalog,slots)")
                result = list(h.lua.globals().slots.values())
                self.assertEqual([r.itemId for r in result], sorted(ids, key=lambda ident: (rank[grades[ident]], orders[ident], ident)))
                expected = {r["itemId"]: r for r in slots}
                for row in result:
                    self.assertEqual(row.count, expected[row.itemId]["count"])
                    self.assertEqual(row.slotId, expected[row.itemId]["slotId"])
                    self.assertEqual(row.actionPayload.itemId, row.itemId)
                h.lua.execute("_ExpeditionMaintenanceGrowthItemPolicyLogic:DecorateGrowthSlots(catalog,slots)")
                self.assertEqual([r.itemId for r in h.lua.globals().slots.values()], [r.itemId for r in result])

    def test_mail_icon_rect_binding_clears_stone_inset_and_renderer_offsets(self):
        h = create_harness()
        h.load_class("ItemIconFitLogic")
        h.load_class("MailboxUILogic", only={"ApplyAttachmentIcon"})
        h.load_class("SkillStoneIconPresentationLogic", only={"Clear", "Apply"})
        h.lua.execute('''
            function isvalid(e)return type(e)=='table' end
            function DataRef(id)return {DataId=id} end
            Vector2=setmetatable({zero={x=0,y=0}},{__call=function(_,x,y)return {x=x,y=y}end})
            Color={white={r=1,g=1,b=1,a=1}}
            ImageType={Simple=0};PreserveSpriteType={None=0,AspectOnly=1}
            local image={SpriteGUIRendererComponent={ImageRUID=DataRef('old')}}
            local inset={Enable=true,GetChildByName=function()return image end}
            local icon={Enable=true,SpriteGUIRendererComponent={PreserveSprite=1,LocalPosition=Vector2(18,21),LocalScale=Vector2(2,2)},
                GetChildByName=function()return inset end}
            _MailboxUILogic.ResolveAttachmentVisual=function(_,row)return row and {icon=row.itemId} or nil end
            _GrowthItemCatalogLogic={GetSkillStoneVisual=function()return nil end}
            for _,kind in ipairs({'ITEM','EQUIPMENT'}) do
                inset.Enable=true
                _MailboxUILogic:ApplyAttachmentIcon(icon,{kind=kind,itemId='mid_ore'})
                local r=icon.SpriteGUIRendererComponent
                assert(icon.Enable and r.ImageRUID.DataId=='mid_ore')
                assert(r.PreserveSprite==0 and r.LocalPosition.x==0 and r.LocalPosition.y==0)
                assert(r.LocalScale.x==1 and r.LocalScale.y==1 and not inset.Enable)
                assert(image.SpriteGUIRendererComponent.ImageRUID.DataId=='')
            end
            _MailboxUILogic:ApplyAttachmentIcon(icon,nil)
            assert(not icon.Enable and not inset.Enable)
        ''')


if __name__ == "__main__":
    unittest.main()
