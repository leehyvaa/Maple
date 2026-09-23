"""Host checks for the equipment option contract."""
import sys
import csv
import json
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness


class EquipmentOptionContract(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class("EquipmentOptionContractLogic")

    def test_current_stat_flat_passes_and_unknown_op_fails(self):
        result = self.h.lua.eval("""function()
            local logic=_EquipmentOptionContractLogic
            local good=logic:ValidateOption("eq_test", 1, {op="STAT_FLAT", stat="str", value=2})
            local typo=logic:ValidateOption("eq_test", 2, {op="STAT_FLATT", stat="str", value=2})
            local missing=logic:ValidateOption("eq_test", 3, {op="STAT_FLAT", value=2})
            local exploration=logic:ValidateOption("eq_test", 4, {op="ENVIRONMENT_DAMAGE_RATE", theme="volcano", value=-0.1})
            local nan=logic:ValidateOption("eq_test", 5, {op="STAT_FLAT", stat="str", value=0/0})
            return {good, typo, missing, exploration, nan}
        end""")()
        values = list(result.values())
        self.assertEqual(values, [True, False, False, True, False])

    def test_global_status_duration_reduction_requires_only_a_finite_value(self):
        check = self.h.lua.eval('''function(option)
            return _EquipmentOptionContractLogic:ValidateOption("ar_recruit_mail", 1, option)
        end''')
        self.assertTrue(check(self.h.lua.table_from({"op": "STATUS_DURATION_REDUCTION_RATE", "value": 0.03})))
        self.assertFalse(check(self.h.lua.table_from({"op": "STATUS_DURATION_REDUCTION_RATE"})))
        self.assertFalse(check(self.h.lua.table_from({"op": "STATUS_DURATION_REDUCTION_RATE", "value": "0.03"})))

    def test_environment_reduction_allows_all_themes_but_rejects_unknown_theme(self):
        check = self.h.lua.eval('''function(option)
            return _EquipmentOptionContractLogic:ValidateOption("ar_world_aegis", 1, option)
        end''')
        self.assertTrue(check(self.h.lua.table_from({"op": "ENVIRONMENT_DAMAGE_RATE", "value": -0.15})))
        self.assertFalse(check(self.h.lua.table_from({"op": "ENVIRONMENT_DAMAGE_RATE", "theme": "TYPO", "value": -0.15})))

    def test_all_enabled_catalog_options_match_the_runtime_contract(self):
        root = Path(__file__).resolve().parents[4]
        check = self.h.lua.eval('''function(id, index, option)
            return _EquipmentOptionContractLogic:ValidateOption(id, index, option)
        end''')
        count = 0
        with (root / "RootDesk/MyDesk/Data/Catalogs/EquipmentCatalogData.csv").open(encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream):
                if row["enabled"] != "true":
                    continue
                for index, option in enumerate(json.loads(row["optionsJson"] or "[]"), 1):
                    with self.subTest(template=row["templateId"], option=option):
                        self.assertTrue(check(row["templateId"], index, self.h.lua.table_from(option, recursive=True)))
                    count += 1
        self.assertGreater(count, 0)

    def test_build_inventory_item_keeps_stat_flat_and_does_not_rewrite_a_stored_bonus(self):
        self.h.load_class("EquipmentCatalogLogic", only={"ApplyOption", "BuildInventoryItem", "ElementKey"})
        self.h.load_class("PlayerInventoryComponent", only={"BuildEquipmentExplorationModifiers"})
        self.h.load_class("SettlementRewardPolicyLogic", only={"SelectDroppedEquipmentTemplate", "StableRewardRoll", "RollEquipmentLevel"})
        self.h.lua.execute("""
            _CombatRuntimeCatalogLogic={EnsureLoaded=function() return true end, GetInteger=function(self, key)
                local values={MILLI_PER_WORLD_UNIT=1000, EQUIPMENT_RANGED_THRESHOLD_MILLI=1800,
                    EQUIPMENT_PREFERRED_RANGE_MILLI_PER_WORLD=700, MILLISECONDS_PER_SECOND=1000,
                    BASIC_ATTACK_DEFAULT_INTERVAL_MS=800, BASIS_POINTS=10000}
                return values[key] or 1
            end}
            _CombatSpatialCatalogLogic={
                GetWeaponRuleForTemplate=function() return nil end,
                GetInteger=function() return 100 end
            }
            _SkillCatalogCodecLogic={CopyValue=function(self, value) return value end}
            _EquipmentCatalogLogic.Get=function(self, templateId)
                if templateId=="eq_fixture_new" or templateId=="eq_fixture_retired" then
                    return {id=templateId, slot="WEAPON", damage_type="physical", attack=10, range=1.2,
                        range_bonus_cells=0, critical_rate=0, element="", element_ratio=0,
                        level=1, power_score=1, drop_enabled=templateId=="eq_fixture_new",
                        options={{op="STAT_FLAT", stat="str", value=4},
                            {op="ENVIRONMENT_DAMAGE_RATE", theme="VOLCANO", value=-0.1}}}
                end
            end
        """)
        result = self.h.lua.eval("""function()
            local built=_EquipmentCatalogLogic:BuildInventoryItem("item-1", "eq_fixture_new", false)
            local again=_EquipmentCatalogLogic:BuildInventoryItem("item-1", "eq_fixture_new", false)
            local stored={bonuses={str=99, attack=10}}
            _EquipmentOptionContractLogic:ValidateOption("eq_fixture_retired", 1, stored.bonuses)
            local modifiers=_PlayerInventoryComponent:BuildEquipmentExplorationModifiers(built.bonuses.masterOptions)
            _EquipmentCatalogLogic.EnsureLoaded=function() return true end
            _EquipmentCatalogLogic.BySlot={WEAPON={"eq_fixture_new", "eq_fixture_retired"}}
            _EquipmentCatalogLogic.Templates={
                eq_fixture_new={drop_enabled=true, slot="WEAPON", level=1},
                eq_fixture_retired={drop_enabled=false, slot="WEAPON", level=1},
            }
            _ResourceEconomyCatalogLogic={GetSettlementGrade=function()
                return {equipmentSlotWeights={{slot="WEAPON", weight=1}}}
            end}
            _SettlementRewardPolicyLogic.StableRewardRoll=function() return 0 end
            _SettlementRewardPolicyLogic.RollEquipmentLevel=function() return 1 end
            _SettlementRewardPolicyLogic.ReportRewardFault=function() end
            local dropped=_SettlementRewardPolicyLogic:SelectDroppedEquipmentTemplate({seed=1}, "LOWER", "salt")
            return {built.bonuses.str, again.bonuses.str, built.bonuses.attack, stored.bonuses.str,
                modifiers.ENVIRONMENT_DAMAGE_RATE.total, dropped}
        end""")()
        self.assertEqual(list(result.values()), [4, 4, 10, 99, -0.1, "eq_fixture_new"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
