"""Combat-derived measurements, symmetric construction and failure boundaries."""
import copy
import json
import tempfile
import unittest
from pathlib import Path

from tools.msw.balance.power_host import PowerHost
from tools.msw.balance.power_simulator import (
    ROOT, base_build, build_suite, equivalent_power, isotonic_decreasing,
    summarize_curve, validate_suite,
)
from tools.msw.balance.power_report import render


class CalibrationTests(unittest.TestCase):
    def test_monotone_inversion_and_censoring(self):
        self.assertEqual(isotonic_decreasing([1,.4,.6,0]),[1,.5,.5,0])
        self.assertEqual(equivalent_power([100,200],[.8,.2])[:2],(150,"BRACKETED"))
        self.assertEqual(equivalent_power([100,200],[.4,.1])[1],"BELOW_ANCHORS")
        self.assertEqual(equivalent_power([100,200],[.9,.6])[1],"ABOVE_ANCHORS")
        self.assertEqual(equivalent_power([100,200],[.5,.5])[0],150)

    def test_seed_blocks_not_independent_side_swaps(self):
        records=[{"seed":s,"anchor_level":level,"score":score,"draw":False,"side":side}
                 for s in [1,2,3] for level,score in [(1,1),(2,0)] for side in ["left","right"]]
        result=summarize_curve(records,{1:100,2:200},[1,2,3])
        self.assertEqual(result["seed_blocks"],3)
        self.assertEqual(result["battles"],12)
        self.assertEqual(result["power_ci95"],[150,150])
        self.assertEqual(result["evidence"],"PRELIMINARY")

    def test_suite_rejects_duplicate_or_unknown_baseline(self):
        b={"id":"a","baseline":"a","style":"physical","kind":"baseline","key":"a",
           "label":"a","grade":"BASE","build":base_build("physical")}
        validate_suite([b])
        with self.assertRaises(ValueError): validate_suite([b,b])
        with self.assertRaises(ValueError): validate_suite([b|{"baseline":"missing"}])


class AuthoredPowerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.host=PowerHost(ROOT)

    def test_equipment_and_requested_skills_reach_source_snapshot(self):
        b=base_build("physical")
        b["character"]["skillSlots"]["slot1"]="skill_monster_mon_slime"
        s=self.host.snapshot(b)
        self.assertEqual(s["equipmentBonuses"]["weaponTemplateId"],b["equipment"]["weapon"])
        self.assertGreater(s["equipmentBonuses"]["attack"],0)
        self.assertEqual(s["skillSlots"]["slot1"],"skill_monster_mon_slime")
        self.assertEqual(s["matchingPowerBreakdown"]["slotSkillScore"],20)
        self.assertEqual(s["power"],sum(s["matchingPowerBreakdown"][k]
            for k in ("statScore","slotSkillScore","uniqueSkillScore","equipmentScore")))

    def test_mirror_pair_has_half_score_and_both_unique_skills_cast(self):
        s=self.host.snapshot(base_build("physical"))
        one=self.host.duel(s,s,1701)
        two=self.host.duel(s,s,1701)
        self.assertEqual(one,two)
        self.assertEqual((one["score"]+1-two["score"])/2,.5)
        self.assertTrue(all(u["casts"]>0 for u in one["units"]))

    def test_stronger_opponent_and_display_power_independence(self):
        weak=self.host.snapshot(base_build("physical",4))
        strong=self.host.snapshot(base_build("physical",64))
        result=self.host.duel(strong,weak,1701)
        self.assertEqual(result["score"],1)
        changed=copy.deepcopy(strong)
        changed["power"]=1
        changed["uninjuredPower"]=1
        self.assertEqual(result,self.host.duel(changed,weak,1701))

    def test_three_member_teams_have_six_fully_initialized_characters(self):
        s=self.host.snapshot(base_build("magic"))
        self.host.lua.globals().powerBackground=self.host.table(s)
        result=self.host.duel(s,s,1701,3)
        self.assertEqual(len(result["units"]),6)
        self.assertEqual({u["id"] for u in result["units"]},{"C01","C02","C03","R01","R02","R03"})
        self.assertTrue(any(u["casts"]>0 for u in result["units"] if u["team"]=="MONSTER"))

    def test_character_opponents_keep_native_rival_classification(self):
        host = PowerHost(ROOT)
        snapshot = host.snapshot(base_build("physical"))
        host.lua.globals().powerBackground = host.table(snapshot)
        host.lua.execute('''
            local run = _HeadlessCombatLogic.RunBattleTickLoop
            _HeadlessCombatLogic.RunBattleTickLoop = function(self, state)
                powerTestDuelState = state
                return run(self, state)
            end
        ''')
        for size in (1, 3):
            host.duel(snapshot, snapshot, 1701, size)
            units = host.plain(host.lua.globals().powerTestDuelState.units)
            opponents = [unit for unit in units if unit["team"] == "MONSTER"]
            self.assertEqual(len(opponents), size)
            self.assertTrue(all(unit.get("isRivalCharacter") is True for unit in opponents))

    def test_fresh_host_repeats_and_timeout_is_not_enemy_victory(self):
        s=self.host.snapshot(base_build("physical"))
        fresh=PowerHost(ROOT)
        fresh_snapshot=fresh.snapshot(base_build("physical"))
        self.assertEqual(s,fresh_snapshot)
        self.assertEqual(self.host.duel(s,s,1704),fresh.duel(s,s,1704))
        tank=copy.deepcopy(s)
        tank.update(maxHp=1000000,attack=1,magic=1)
        result=fresh.duel(tank,tank,1701)
        self.assertTrue(result["draw"])
        self.assertEqual(result["score"],.5)
        self.assertEqual(result["endTick"],result["maxTicks"])

    def test_unknown_equipment_fails_instead_of_becoming_unarmed(self):
        h=PowerHost(ROOT)
        b=base_build("physical")
        b["equipment"]["weapon"]="not-a-real-template"
        with self.assertRaisesRegex(ValueError,"Unknown equipment"):
            h.snapshot(b)

    def test_all_generated_snapshots_preserve_requested_loadouts(self):
        builds=build_suite(self.host)
        self.assertGreater(len(builds),300)
        validate_suite(builds)
        for b in builds:
            with self.subTest(build=b["id"]):
                s=self.host.snapshot(b["build"])
                for key,value in b["build"]["character"]["skillSlots"].items():
                    self.assertEqual(s["skillSlots"][key],value)
                if b["kind"]=="unique": self.assertEqual(s["uniqueSkillId"],b["key"])

    def test_input_changes_are_detected(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            folder=root/"RootDesk/MyDesk/Data/Catalogs"
            folder.mkdir(parents=True)
            file=folder/"One.csv"
            file.write_text("id,value\na,1\n",encoding="utf-8")
            h=PowerHost(root)
            self.assertEqual(h.rows("One")[0]["value"],"1")
            file.write_text("id,value\na,2\n",encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"Input changed"): h.verify()


if __name__=="__main__": unittest.main()
