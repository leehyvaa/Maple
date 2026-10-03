"""Quick-screen host boundaries must preserve actual combat outcomes."""
import copy
import json
import tempfile
import unittest
from pathlib import Path

from tools.msw.balance.power_calibration_host import CalibrationHost
from tools.msw.balance.power_balance_design import BalanceDesign
from tools.msw.balance.power_skill_quick import install_inspection_boundary, packages_for, publish
from tools.msw.balance.power_skill_survey import SurveyDesign

ROOT = Path(__file__).resolve().parents[4]


class InspectionBoundaryTests(unittest.TestCase):
    def test_scalar_arm_operation_is_projected_without_mutating_actor(self):
        original = CalibrationHost(ROOT)
        guarded = CalibrationHost(ROOT)
        install_inspection_boundary(guarded, publish=True)
        unit = {"id":"test", "alive":True, "hp":100, "v2Arms":{
            "HIT_COUNTER":{"op":"ARM", "id":"counter", "expireTick":10, "charges":1, "bp":1200}}}
        expected = original.plain(original.call("CombatInspectionProjectionLogic", "Build", unit, [unit], 1))
        actor = guarded.table(unit)
        before = guarded.plain(actor)
        projected = guarded.plain(guarded.load("CombatInspectionProjectionLogic")["Build"](
            guarded.load("CombatInspectionProjectionLogic"), actor, guarded.table([unit]), 1))
        self.assertEqual(projected["effects"][0]["values"]["bp"], 1200)
        self.assertEqual(projected, expected)
        self.assertEqual(guarded.plain(actor), before)

    def test_tick_inspection_suppression_preserves_full_returned_combat_metrics(self):
        full, fast = CalibrationHost(ROOT), CalibrationHost(ROOT)
        install_inspection_boundary(full, publish=True)
        install_inspection_boundary(fast)
        design = BalanceDesign(full)
        names = ("skill_monster_boss_leviathan", "skill_monster_boss_zakum",
                 "unique_v2_frost_s5", "unique_v2_gravity_s5")
        for name in names:
            target = next(t for t in design.targets if t["id"]==name)
            for style in ("physical", "magic"):
                left, right = design.pair(target, style, 20, "solo")
                snapshots = copy.deepcopy([left,right])
                for mode in (1,3):
                    expected = full.duel(left,right,887123,mode,[left,right])
                    actual = fast.duel(left,right,887123,mode,[left,right])
                    self.assertEqual(actual,expected,(name,style,mode))
                self.assertEqual([left,right],snapshots)
        full.verify();fast.verify()

    def test_quick_packages_keep_solo_and_at_most_two_supports(self):
        host = CalibrationHost(ROOT);design = SurveyDesign(host)
        for target in design.targets:
            if target["kind"] in ("slot","unique"):
                names = packages_for(target,design)
                self.assertEqual(names[0],"solo")
                self.assertLessEqual(len(names),3)
                self.assertEqual(len(names),len(set(names)))


class QuickPopulationTests(unittest.TestCase):
    def test_zero_and_negative_scores_remain_in_complete_mean(self):
        with tempfile.TemporaryDirectory(prefix="de-quick-test-") as directory:
            work=Path(directory);(work/"results").mkdir()
            (work/"quick-manifest.json").write_text(json.dumps({"identity":"fixture"}),encoding="utf-8")
            targets=[]
            for name,score in (("positive",10),("zero",0),("negative",-2)):
                target={"id":name,"label":name,"kind":"slot","tier":1};targets.append(target)
                summary={"id":name,"name":name,"kind":"slot","tier":1,"score":score,"health_score":score,"new_battles":3}
                (work/"results"/(name+".json")).write_text(json.dumps({"identity":"fixture","target":target,"summary":summary}),encoding="utf-8")
            report=publish(work,work/"out","fixture",targets,finished=True)
            self.assertEqual(report["status"],"COMPLETE_QUICK_SCREEN")
            self.assertEqual(report["grade_means"][0]["mean_pp"],8/3)
            self.assertEqual(report["grade_means"][0]["nonpositive"],2)
            self.assertFalse(report["final_balance_verified"])
            self.assertIsNone(report["confidence_interval"])
            reasons={r["id"]:r["quick_review_reason"] for r in report["items"]}
            self.assertEqual(reasons["positive"],"LARGE_OVER_50_PERCENT")
            self.assertEqual(reasons["zero"],"LARGE_UNDER_50_PERCENT")
            self.assertEqual(reasons["negative"],"NEGATIVE_HEALTH_CONTRIBUTION")


if __name__=="__main__":
    unittest.main()
