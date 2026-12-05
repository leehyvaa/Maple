"""Free monster-drop identity and the unchanged legacy grant boundary.

Actual catalog lookup, settlement grant and inventory selector methods execute.
CSV catalog hydration, region policy view, JSON and entity/storage are isolated
host ports. No native policy, RNG distribution, payment or storage result claim.
The fixed approved baseline proves the original65 plus reviewed38 producer ID cells.
All non-target fields/bytes and legacy frozen reward contracts remain pinned.
"""
import csv
import hashlib
import io
from pathlib import Path
import subprocess
import unittest

import random_consumable_origin_regression as origin

ROOT = Path(__file__).resolve().parents[4]
CSV_PATH = "RootDesk/MyDesk/Data/Catalogs/MonsterDropData.csv"
BASE_COMMIT = "2f1ed1b8bb6640757f8c21e08101a30a08572cf4"
BASE_SHA = "24d58d94ab43581d61ef67ada5f3f6dfca257a99809bc8c3d6e5fb0fb204f113"
MAPPING = {"engraving_scroll_chaos": "engraving_scroll_chaos_free",
           "engraving_refine_stone": "engraving_refine_stone_free"}
COUNTS = {"engraving_scroll_chaos": 38, "engraving_refine_stone": 27}
# Approved later balance change (0bf5bfa52, DATA_EDIT_HERE.md): every BASE
# mastery_stone row moved from 1200bp to 800bp. Only that chanceBp cell changes.
MASTERY_RATE = {"entryId": "mastery_stone", "dropContext": "BASE",
                "before": "1200", "after": "800", "count": 92}


def mapped_chance(context, entry, chance):
    if (context == MASTERY_RATE["dropContext"] and entry == MASTERY_RATE["entryId"]):
        assert chance == MASTERY_RATE["before"]
        return MASTERY_RATE["after"]
    return chance


# Exact additional BASE targeted-roll producer scope approved in final integration.
# Item IDs describe new catalog rewards only, never a mapping for owned/frozen data.
TARGETED_SCROLLS = {
    'mon_forest_beetle_roster': 'engraving_scroll_armor_sense',
    'mon_forest_dual_beetle_roster': 'engraving_scroll_armor_luck',
    'mon_ruins_gatekeeper_roster': 'engraving_scroll_armor_wind_resist',
    'mon_ruins_skelosaurus_roster': 'engraving_scroll_armor_earth_resist',
    'mon_ruins_dark_cornian_roster': 'engraving_scroll_armor_evasion',
    'mon_snow_lycanthrope_roster': 'engraving_scroll_accessory_sense',
    'mon_canyon_bubble_fish_roster': 'engraving_scroll_weapon_str',
    'mon_canyon_chirppy_roster': 'engraving_scroll_weapon_agi',
    'mon_canyon_helly_roster': 'engraving_scroll_weapon_int',
    'mon_canyon_planey_roster': 'engraving_scroll_weapon_vit',
    'mon_canyon_poopa_roster': 'engraving_scroll_weapon_sense',
    'mon_canyon_flyeye_roster': 'engraving_scroll_weapon_luck',
    'mon_canyon_goby_roster': 'engraving_scroll_weapon_fire_attack',
    'mon_canyon_mini_bean_roster': 'engraving_scroll_weapon_ice_attack',
    'boss_normal_mano': 'engraving_scroll_armor_physical_reduction',
    'boss_normal_stumpy': 'engraving_scroll_armor_magic_reduction',
    'boss_normal_mushmom': 'engraving_scroll_armor_fire_resist',
    'boss_normal_blue_mushmom': 'engraving_scroll_armor_ice_resist',
    'boss_normal_deo': 'engraving_scroll_accessory_str',
    'boss_normal_faust': 'engraving_scroll_accessory_agi',
    'boss_normal_nine_tailed_fox': 'engraving_scroll_accessory_int',
    'boss_normal_chimera': 'engraving_scroll_accessory_vit',
    'boss_normal_seruf': 'engraving_scroll_accessory_luck',
    'boss_normal_timer': 'engraving_scroll_accessory_physical_reduction',
    'boss_normal_zombie_mushmom': 'engraving_scroll_accessory_magic_reduction',
    'boss_normal_griffey': 'engraving_scroll_accessory_fire_resist',
    'boss_normal_king_clang': 'engraving_scroll_accessory_ice_resist',
    'boss_normal_dyle': 'engraving_scroll_accessory_wind_resist',
    'boss_normal_riche': 'engraving_scroll_accessory_earth_resist',
    'boss_normal_inferno_kyrin': 'engraving_scroll_accessory_evasion',
    'boss_normal_pachu': 'engraving_scroll_weapon_wind_attack',
    'boss_normal_opachu': 'engraving_scroll_weapon_earth_attack',
    'boss_normal_red_wyvern': 'engraving_scroll_weapon_accuracy',
    'boss_normal_blue_wyvern': 'engraving_scroll_armor_str',
    'mon_forest_wild_kargo_roster': 'engraving_scroll_accessory_vit',
    'mon_forest_jr_balrog_roster': 'engraving_scroll_accessory_sense',
    'mon_lava_fire_dog_roster': 'engraving_scroll_weapon_agi',
    'mon_lava_pianus_roster': 'engraving_scroll_weapon_int',
}


def mapped_item(monster, context, entry, item):
    if context == "BASE" and entry == "engraving_targeted" and monster in TARGETED_SCROLLS:
        assert item == TARGETED_SCROLLS[monster]
        return "engraving_scroll_chaos_free"
    return MAPPING.get(item, item)


def read_rows(raw):
    return list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))


def baseline():
    raw = subprocess.check_output(["git", "show", BASE_COMMIT + ":" + CSV_PATH],
                                  cwd=ROOT)
    assert hashlib.sha256(raw).hexdigest() == BASE_SHA
    return raw


def expected_bytes(raw):
    counts = dict.fromkeys(MAPPING, 0)
    targeted_count = 0
    mastery_count = 0
    lines = []
    assert raw.splitlines()[0].split(b",")[3] == b"itemTemplateId"
    assert raw.splitlines()[0].split(b",")[5] == b"chanceBp"
    for index, line in enumerate(raw.splitlines(keepends=True)):
        if index == 0:
            lines.append(line)
            continue
        fields = line.split(b",")
        if len(fields) > 3:
            item = fields[3].decode("ascii")
            expected = mapped_item(*(f.decode("ascii") for f in fields[:3]), item)
            if item in MAPPING:
                counts[item] += 1
            if expected != item:
                if item not in MAPPING:
                    targeted_count += 1
                fields[3] = expected.encode("ascii")
            chance = fields[5].decode("ascii")
            expected_chance = mapped_chance(fields[1].decode("ascii"),
                                            fields[2].decode("ascii"), chance)
            if expected_chance != chance:
                mastery_count += 1
                fields[5] = expected_chance.encode("ascii")
        lines.append(b",".join(fields))
    assert counts == COUNTS
    assert targeted_count == len(TARGETED_SCROLLS) == 38
    assert mastery_count == MASTERY_RATE["count"]
    return b"".join(lines)


class MonsterDropFreeIdentityRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        f = origin.RandomConsumableOriginRegression()
        f.setUp()
        cls.h, cls.lua = f.h, f.lua
        for name, methods in {
            "DungeonContentRepositoryLogic": {"GetMonsterDropEntries"},
            "SettlementRewardSupportLogic": {"SupportGrantInventoryData"},
            "InventoryOperationCatalogLogic": {"ContainsStackable", "IsDungeonOnlyItem"},
            "ItemUseCatalogLogic": {"Resolve"},
        }.items():
            cls.h.load_class(name, methods)
        g = cls.lua.globals()
        catalog = g._InventoryOperationCatalogLogic
        catalog.StackablesById = cls.lua.table_from(
            {r["itemId"]: {} for r in origin.rows("ResourceLedgerData")
             if r["store"] == "STACKABLE"}, recursive=True)
        catalog.StackableOrder, catalog.CatalogReady = cls.lua.table(), True
        by_monster = {}
        for r in origin.rows("MonsterDropData"):
            entry = {k: r[k] for k in ("entryId", "itemTemplateId", "itemKind")}
            entry.update({k: int(r[k]) for k in
                          ("chanceBp", "minQuantity", "maxQuantity", "minGradeOrder")})
            by_monster.setdefault(r["monsterId"],
                                  {"BASE": [], "HIDDEN": [], "DIMENSIONAL": []})[r["dropContext"]].append(entry)
        repository = g._DungeonContentRepositoryLogic
        repository.MonsterDropEntries = cls.lua.table_from(by_monster, recursive=True)
        repository.DungeonContentReady = True
        use_rows = origin.rows("ItemUseData")
        old_get = g._DataService.GetTable
        use_table = cls.lua.table_from({
            "GetRowCount": lambda _: len(use_rows),
            "GetCell": lambda _, i, k: use_rows[int(i) - 1][k]})
        g._DataService.GetTable = lambda obj, name: use_table if name == "ItemUseData" else old_get(obj, name)
        cls.lua.execute("""
            _PaidRandomPolicyLogic.GetView=function()
                return {state='READY',paidAllowed=not regionRestricted}
            end
            function dropFixture()
                fixture()
                local d=inventory:CreateWorkingCopy()
                for _,base in ipairs({'engraving_scroll_chaos','engraving_refine_stone'}) do
                    d.stackables[base]=7;d.stackables[base..'_free']=0
                end
                inventory:ReplaceData(d);regionRestricted=true
            end
            function currentCargo()
                local cargo={items={}}
                for _,entry in ipairs(_DungeonContentRepositoryLogic:GetMonsterDropEntries(
                    'mon_forest_beetle_roster','BASE')) do
                    if entry.entryId=='engraving_chaos' or entry.entryId=='engraving_refine' then
                        table.insert(cargo.items,{templateId=entry.itemTemplateId,
                            kind=entry.itemKind,quantity=entry.minQuantity})
                    end
                end
                assert(#cargo.items==2)
                return cargo
            end
            function grantCargo(cargo)
                local d=inventory:CreateWorkingCopy()
                local result=_SettlementRewardSupportLogic:SupportGrantInventoryData(d,cargo,'drop-grant')
                assert(result.ok,result.code)
                if not result.duplicate then inventory:ReplaceData(d) end
                return result
            end
        """)

    def test_exact_65_plus_38_cells_and_all_other_bytes_preserved(self):
        before = baseline()
        after = (ROOT / CSV_PATH).read_bytes()
        self.assertEqual(after, expected_bytes(before))
        original, current = read_rows(before), read_rows(after)
        self.assertEqual(len(current), 678)
        self.assertEqual(len(original), len(current))
        changed = 0
        rate_changed = 0
        for old, new in zip(original, current):
            expected = dict(old)
            expected["itemTemplateId"] = mapped_item(old["monsterId"], old["dropContext"],
                                                     old["entryId"], old["itemTemplateId"])
            if expected["itemTemplateId"] != old["itemTemplateId"]:
                changed += 1
            expected["chanceBp"] = mapped_chance(old["dropContext"], old["entryId"],
                                                 old["chanceBp"])
            if expected["chanceBp"] != old["chanceBp"]:
                rate_changed += 1
            self.assertEqual(new, expected)
        self.assertEqual(changed, 103)
        self.assertEqual(rate_changed, MASTERY_RATE["count"])

    def test_affected_rows_reference_real_enabled_use_and_inventory_ids(self):
        old = read_rows(baseline())
        current = origin.rows("MonsterDropData")
        g = self.lua.globals()
        for previous, row in zip(old, current):
            expected = mapped_item(previous["monsterId"], previous["dropContext"],
                                   previous["entryId"], previous["itemTemplateId"])
            if expected == previous["itemTemplateId"]:
                continue
            self.assertEqual(row["itemTemplateId"], expected)
            self.assertTrue(g._InventoryOperationCatalogLogic.ContainsStackable(
                g._InventoryOperationCatalogLogic, expected))
            entry = g._ItemUseCatalogLogic.Resolve(g._ItemUseCatalogLogic, expected)
            self.assertIsNotNone(entry)
            self.assertTrue(entry["enabled"])
            self.assertEqual(entry["useKind"], "ENGRAVING")
            self.assertEqual(entry["targetKind"], "EQUIPMENT")

    def check_new_grant(self, restricted):
        self.lua.execute("dropFixture();grantCargo(currentCargo())")
        self.lua.globals().regionRestricted = restricted
        d = self.lua.eval("inventory:GetData()")
        inventory = self.lua.globals().inventory
        for base, free in MAPPING.items():
            self.assertEqual(d["stackables"][base], 7)
            self.assertEqual(d["stackables"][free], 1)
            selected = inventory.SelectRandomConsumable(inventory, d, base, "new-use")
            self.assertTrue(selected["ok"], selected["code"])
            self.assertEqual(selected["itemId"], free)
        self.assertEqual(self.lua.globals().saveAttempts, 0)

    def test_new_play_grant_is_free_under_restricted_policy(self):
        self.check_new_grant(True)

    def test_new_play_grant_is_free_under_unrestricted_policy(self):
        self.check_new_grant(False)

    def test_targeted_roll_grants_free_chaos_once_and_preserves_paid_stock(self):
        self.lua.execute("""
            dropFixture()
            local entry=nil
            for _,row in ipairs(_DungeonContentRepositoryLogic:GetMonsterDropEntries(
                'mon_forest_beetle_roster','BASE')) do
                if row.entryId=='engraving_targeted' then entry=row end
            end
            assert(entry and entry.itemTemplateId=='engraving_scroll_chaos_free')
            local cargo={items={{templateId=entry.itemTemplateId,kind=entry.itemKind,
                quantity=entry.minQuantity}}}
            assert(grantCargo(cargo).ok)
            local stored=inventory.PayloadJson
            assert(grantCargo(cargo).duplicate and inventory.PayloadJson==stored)
            inventory:Hydrate(stored)
        """)
        d = self.lua.eval("inventory:GetData()")
        self.assertEqual(d["stackables"]["engraving_scroll_chaos"], 7)
        self.assertEqual(d["stackables"]["engraving_scroll_chaos_free"], 1)
        self.assertEqual(self.lua.globals().saveAttempts, 0)

    def test_duplicate_grant_and_reload_preserve_free_identity(self):
        self.lua.execute("dropFixture();local cargo=currentCargo();grantCargo(cargo);"
                         "beforeReload=inventory.PayloadJson;"
                         "assert(grantCargo(cargo).duplicate);"
                         "assert(inventory.PayloadJson==beforeReload);"
                         "inventory:Hydrate(beforeReload)")
        d = self.lua.eval("inventory:GetData()")
        for base, free in MAPPING.items():
            self.assertEqual(d["stackables"][base], 7)
            self.assertEqual(d["stackables"][free], 1)
        self.assertEqual(self.lua.globals().inventory.PayloadJson,
                         self.lua.globals().beforeReload)

    def test_legacy_paid_stock_and_frozen_old_rewards_are_not_reclassified(self):
        self.lua.execute("""
            dropFixture()
            local cargo={items={
                {templateId='engraving_scroll_chaos',kind='CONSUMABLE',quantity=1},
                {templateId='engraving_refine_stone',kind='CONSUMABLE',quantity=1}}}
            frozenBefore=_HttpService:JSONEncode(cargo)
            grantCargo(cargo)
            assert(_HttpService:JSONEncode(cargo)==frozenBefore)
            local stored=inventory.PayloadJson
            inventory:Hydrate(stored)
            assert(inventory.PayloadJson==stored)
        """)
        g = self.lua.globals()
        d = self.lua.eval("inventory:GetData()")
        for base, free in MAPPING.items():
            self.assertEqual(d["stackables"][base], 8)
            self.assertEqual(d["stackables"][free], 0)
            denied = g.inventory.SelectRandomConsumable(g.inventory, d, base, "legacy-use")
            self.assertFalse(denied["ok"])
            self.assertEqual(denied["code"], "PAID_RANDOM_FREE_REQUIRED")
            g.regionRestricted = False
            allowed = g.inventory.SelectRandomConsumable(g.inventory, d, base, "legacy-use")
            self.assertTrue(allowed["ok"])
            self.assertEqual(allowed["itemId"], base)
            g.regionRestricted = True


if __name__ == "__main__":
    unittest.main(verbosity=2)
