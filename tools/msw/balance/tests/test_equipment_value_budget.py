"""Design-accounting contracts; synthetic fixtures are not battle evidence."""
import copy
import csv
import json
import math
import os
import unittest
from pathlib import Path

from tools.msw.balance.equipment_value_budget import EquipmentValueModel, options, runtime_constants
from tools.msw.balance.equipment_value_rebalance import build_candidates, internal_combat_score, displayed_level_score, equipment_level_scores
from tools.msw.balance.power_calibration_host import CalibrationHost

ROOT = Path(__file__).resolve().parents[4]


def row(identifier="fixture", slot="ACCESSORY", level=1, opts=(), **kw):
    return {"templateId": identifier, "slot": slot, "level": str(level), "enabled": "true",
            "damageType": "", "attack": "", "attackIntervalSec": "", "rangeBonusCells": "",
            "criticalRate": "", "physicalReduction": "", "magicReduction": "",
            "elementResistJson": "", "optionsJson": json.dumps(list(opts)), "powerScore": "17", **kw}


class EquipmentBudgetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.host = CalibrationHost(ROOT)
        cls.k = runtime_constants(cls.host)
        cls.level_scores = equipment_level_scores(cls.host.rows("SkillPowerScoreData"))
        cls.host.verify()

    def setUp(self):
        self.model = EquipmentValueModel(self.k)
        self.reference = [
            row("ac_mana_thread", opts=[{"op":"STAT_FLAT","stat":"int","value":1}, {"op":"MAGIC_DAMAGE_RATE","value":.02}]),
            row("ac_ration_pouch", opts=[{"op":"START_MAX_SUPPLY_FLAT","value":3,"party_cap":10}]),
            row("weapon", "WEAPON", 10, damageType="physical", attack="86", attackIntervalSec="1.15", criticalRate=".03", rangeBonusCells="1"),
            row("armor", "ARMOR", 10, physicalReduction=".38", magicReduction=".30", elementResistJson='{"earth":0.5}')]
        self.model.calibrate(self.reference)

    def test_unknown_option_and_nonfinite_value_fail_closed(self):
        for option in ({"op":"NEW_UTILITY","value":1}, {"op":"MAX_HP_FLAT","value":float("nan")}):
            with self.assertRaises(ValueError): options(row(opts=[option]))

    def test_all_six_stats_have_separately_costed_utility(self):
        for stat in ("str","agi","int","vit","sense","luck"):
            with self.subTest(stat=stat):
                item=row(opts=[{"op":"STAT_FLAT","stat":stat,"value":1}])
                self.assertGreater(self.model.utility(item)["yield_high"], 0)
        luck=row(opts=[{"op":"STAT_FLAT","stat":"luck","value":1}])
        self.assertEqual(self.model.combat(luck), 0)
        self.assertEqual(internal_combat_score(self.model, luck), 0)
        self.assertEqual(displayed_level_score(luck, self.level_scores), self.level_scores["ACCESSORY"][1])

    def test_average_stat_threshold_residues_are_not_accidentally_zero(self):
        scenario=self.model.p["utility_high"]
        check=self.k["check_per_stat"]*scenario["check_share"]*scenario["check_value"]
        self.assertGreater(self.model.stat_utility("vit",1,scenario),check)
        self.assertGreater(self.model.stat_utility("agi",1,scenario),check)

    def test_utility_anchor_has_no_free_combat_but_uses_its_public_level_score(self):
        pouch=self.reference[1]
        after, _=self.model.fit(pouch)
        value=self.model.evaluate(after)
        self.assertAlmostEqual(value["utility_reserved"],value["total_budget"])
        self.assertEqual(value["combat_value"],0)
        self.assertEqual(options(after),options(pouch))
        self.assertEqual(internal_combat_score(self.model,after),0)
        self.assertEqual(displayed_level_score(after,self.level_scores),self.level_scores["ACCESSORY"][1])

    def test_more_utility_reduces_combat_top_up_instead_of_increasing_total(self):
        weak=row(level=6,opts=[{"op":"RARE_REWARD_WEIGHT_RATE","value":.01}])
        strong=row(level=6,opts=[{"op":"RARE_REWARD_WEIGHT_RATE","value":.1}])
        a,_=self.model.fit(weak); b,_=self.model.fit(strong)
        self.assertLess(self.model.combat(b),self.model.combat(a))
        self.assertAlmostEqual(self.model.evaluate(a)["total_budget"],self.model.evaluate(b)["total_budget"])
        self.assertLessEqual(self.model.evaluate(b)["budget_error"],1e-7)

    def test_utility_overflow_is_reported_not_clipped_or_fabricated(self):
        excess=row(opts=[{"op":"START_MAX_SUPPLY_FLAT","value":50,"party_cap":50}])
        after,decisions=self.model.fit(excess)
        self.assertGreater(self.model.evaluate(after)["utility_overflow"],0)
        self.assertEqual(after,excess)
        self.assertIn("UNRESOLVED_FIXED_OR_UTILITY_BUDGET_EXCESS",decisions)
        with self.assertRaises(ValueError): build_candidates(self.model,[excess],self.level_scores)

    def test_overbudget_miner_trims_utility_instead_of_getting_free_stats(self):
        item=row("miner",level=2,opts=[{"op":"STAT_FLAT","stat":"str","value":1},{"op":"MINING_YIELD_RATE","value":.05}])
        after,decisions=self.model.fit(item)
        self.assertLess(options(after)[1]["value"],.05)
        self.assertEqual(options(after)[0]["value"],1)
        self.assertLessEqual(self.model.evaluate(after)["budget_error"],1e-7)
        self.assertIn("REDUCED_CONTINUOUS_UTILITY_TO_FIT_TOTAL_TIER_BUDGET",decisions)

    def test_theme_utility_is_twice_universal_for_the_same_reserved_budget(self):
        scenario = self.model.p["utility_high"]
        universal = {"op":"ENVIRONMENT_DAMAGE_RATE","value":-.05}
        themed = {"op":"ENVIRONMENT_DAMAGE_RATE","theme":"volcano","value":-.10}
        self.assertAlmostEqual(self.model.utility_component(universal,scenario),
                               self.model.utility_component(themed,scenario))
        # There is no second 20%-frequency discount. Active utility is 2x cost.
        value = self.model.evaluate(row(level=3,opts=[themed]))
        self.assertAlmostEqual(value["utility_active_value"],2*value["utility_reserved"])
        self.assertAlmostEqual(value["theme_specialization_allowance"],value["utility_reserved"])

    def test_mixed_generic_stats_are_not_given_the_theme_discount(self):
        stats = {"op":"STAT_FLAT","stat":"sense","value":2}
        utility = {"op":"ENVIRONMENT_DAMAGE_RATE","theme":"volcano","value":-.10}
        combined=self.model.evaluate(row(level=5,opts=[stats,utility]))
        a=self.model.evaluate(row(level=5,opts=[stats])); b=self.model.evaluate(row(level=5,opts=[utility]))
        self.assertAlmostEqual(combined["utility_reserved"],a["utility_reserved"]+b["utility_reserved"])
        self.assertAlmostEqual(combined["utility_active_value"],a["utility_reserved"]+2*b["utility_reserved"])

    def test_integer_theme_supply_is_reduced_without_fractional_floor_exploit(self):
        item=row(level=6,opts=[{"op":"STAT_FLAT","stat":"vit","value":1},
                              {"op":"MOVE_SUPPLY_FLAT","theme":"canyon","value":-2}])
        after,decisions=self.model.fit(item)
        supply=next(o for o in options(after) if o["op"]=="MOVE_SUPPLY_FLAT")
        self.assertEqual(supply["value"],-1)
        self.assertFalse(any(o["op"]=="STAT_FLAT" and o.get("stat")=="vit" for o in options(after)))
        self.assertTrue(any(o["op"]=="MAX_HP_FLAT" and o["value"]>0 for o in options(after)))
        self.assertIn("REDUCED_INTEGER_SUPPLY_UTILITY_AND_RECALCULATED_BUDGET",decisions)
        self.assertLessEqual(self.model.evaluate(after)["budget_error"],1e-7)

    def test_effect_scope_preserves_unrelated_stats_but_normalizes_public_level_score(self):
        item=row("preserved",level=10,opts=[{"op":"STAT_FLAT","stat":"luck","value":1}])
        before=copy.deepcopy(item)
        after,records=build_candidates(self.model,[item],self.level_scores,effect_ids=[])
        self.assertEqual(after[0]["optionsJson"],before["optionsJson"])
        self.assertEqual(after[0]["powerScore"],str(self.level_scores["ACCESSORY"][10]))
        self.assertEqual(item,before)
        self.assertEqual(records[0]["decisions"],["EFFECT_PRESERVED_OUTSIDE_REQUESTED_SCOPE"])

    def test_display_is_same_within_slot_level_not_individual_effects(self):
        for level in range(1,11):
            for slot in ("WEAPON","ARMOR","ACCESSORY"):
                item=row(slot=slot,level=level,opts=[{"op":"STAT_FLAT","stat":"luck","value":1}])
                self.assertEqual(displayed_level_score(item,self.level_scores),self.level_scores[slot][level])
                self.assertEqual(displayed_level_score({**item,"optionsJson":"[]"},self.level_scores),
                                 displayed_level_score(item,self.level_scores))

    def test_control_healing_and_range_are_combat_not_expediton_utility(self):
        for option in ({"op":"HEALING_DONE_RATE","value":.1}, {"op":"SHIELD_EFFECT_RATE","value":.1},
                       {"op":"STATUS_DURATION_FLAT_SEC","status":"STUN","value":.2}):
            item=row(opts=[option]); self.assertEqual(self.model.utility(item)["yield_high"],0)
            self.assertGreater(self.model.combat(item),0)
        weapon=self.reference[2]
        self.assertGreater(self.model.combat({**weapon,"rangeBonusCells":"3"}),self.model.combat(weapon))

    def test_cadence_respects_interval_scaled_damage_and_pp_units(self):
        weapon={**self.reference[2],"attackIntervalSec":"1"}
        ratio=(1+self.model.combat({**weapon,"attackIntervalSec":"2"})/100)/(1+self.model.combat(weapon)/100)
        self.assertAlmostEqual(ratio,42/41)
        item=row(opts=[{"op":"PRECISION_HIT_PP","value":8}])
        self.assertEqual(options(self.model.scale_combat(item,.5))[0]["value"],4)

    def test_fit_preserves_identity_and_does_not_mutate_input(self):
        source={**self.reference[2],"displayName":"keep", "sourceItemId":"keep", "dropEnabled":"true"}
        before=copy.deepcopy(source); after,_=self.model.fit(source)
        self.assertEqual(source,before)
        for key in source:
            if key!="attack": self.assertEqual(source[key],after[key])

    def test_tier_total_budget_is_geometric_not_whole_character_power(self):
        for slot in ("WEAPON","ARMOR","ACCESSORY"):
            values=[self.model.evaluate(row(slot=slot,level=l,damageType="physical",attack="1",attackIntervalSec="1",criticalRate="0"))["total_budget"] for l in range(1,11)]
            for a,b in zip(values,values[1:]): self.assertAlmostEqual(b/a,1.2)

    def test_catalog_accepts_zero_but_rejects_negative_display_power(self):
        rows=self.host.rows("EquipmentCatalogData")
        pouch=next(r for r in rows if r["templateId"]=="ac_ration_pouch")
        for value, expected in (("0",True),("-1",False)):
            pouch["powerScore"]=value
            if expected:
                h=CalibrationHost(ROOT,row_overrides={"EquipmentCatalogData":rows})
                self.assertTrue(h.call("EquipmentCatalogLogic","EnsureLoaded")); h.verify()
            else:
                h=CalibrationHost(ROOT,row_overrides={"EquipmentCatalogData":rows})
                self.assertFalse(h.call("EquipmentCatalogLogic","EnsureLoaded"))
                self.assertIsNone(h.call("EquipmentCatalogLogic","Get","ac_ration_pouch"))


@unittest.skipUnless(os.environ.get("DE_EQUIPMENT_VALUE_WORK"),"Explicit immutable publication evidence required")
class LiveEquipmentBudgetTests(unittest.TestCase):
    def test_all_live_effects_identity_and_utility_budgets_match_publication(self):
        work=Path(os.environ["DE_EQUIPMENT_VALUE_WORK"])
        evidence=json.loads((work/"mathematical-balance.json").read_text(encoding="utf-8"))
        model=EquipmentValueModel(evidence["runtime_constants"],evidence["policy"])
        with (work/"reference-equipment.csv").open(encoding="utf-8-sig",newline="") as f: model.calibrate(list(csv.DictReader(f)))
        with (ROOT/"RootDesk/MyDesk/Data/Catalogs/EquipmentCatalogData.csv").open(encoding="utf-8-sig",newline="") as f: live={r["templateId"]:r for r in csv.DictReader(f)}
        self.assertEqual(len(live),72)
        for record in evidence["records"]:
            current=live[record["after"]["id"]]
            self.assertEqual(current,record["after_row"])
            self.assertLessEqual(model.evaluate(current)["budget_error"],1e-7)
            with (ROOT/"RootDesk/MyDesk/Data/Catalogs/SkillPowerScoreData.csv").open(encoding="utf-8-sig",newline="") as f:
                level_scores=equipment_level_scores(list(csv.DictReader(f)))
            self.assertEqual(int(current["powerScore"]),displayed_level_score(current,level_scores))


if __name__=="__main__": unittest.main(verbosity=2)
