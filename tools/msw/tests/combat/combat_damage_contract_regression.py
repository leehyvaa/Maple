"""Periodic lethal protection and weakening use the authored combat hit contracts."""
import csv
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class CombatDamageContractRegression(unittest.TestCase):
    def setUp(self):
        self.h = h = create_harness()
        h.load_class("CombatFormulaLogic")
        h.load_class("MonsterSkillV2CombatLogic", {"Initialize"})
        h.load_class("MonsterSkillV2PassiveLogic")
        h.load_class("MasterDataValueLogic")
        h.load_class("HeadlessCombatEffectLogic", {"TickStatuses"})
        h.load_class("CombatManaStateLogic")
        catalogs = ROOT / "RootDesk/MyDesk/Data/Catalogs"
        with (catalogs / "CombatFormulaData.csv").open(encoding="utf-8-sig", newline="") as stream:
            formula = {row["ruleId"]: int(float(row["numberValue"])) for row in csv.DictReader(stream)}
        with (catalogs / "CombatRuntimeRuleData.csv").open(encoding="utf-8-sig", newline="") as stream:
            runtime = {row["ruleId"]: int(row["integerValue"]) for row in csv.DictReader(stream)
                       if row["valueType"] == "INTEGER"}
        h.lua.globals()._CombatRuntimeCatalogLogic = h.lua.table_from({
            "GetInteger": lambda _, key: runtime[key] if key in runtime else formula[key]})
        h.lua.globals()._CombatDefinitionRepositoryLogic = h.lua.table_from({
            "GetCombatInteger": lambda _, key: formula[key]})
        with (catalogs / "MonsterSkillData.csv").open(encoding="utf-8-sig", newline="") as stream:
            row = next(row for row in csv.DictReader(stream)
                       if row["skillId"] == "skill_monster_mon_fire_pyrope")
        parameters = json.loads(row["parametersJson"])
        self.assertEqual(parameters["v2"]["passive"], "LAST_STAND")
        h.lua.globals().lastStandEntry = h.lua.table_from({
            "skillId": row["skillId"], "parameters": parameters}, recursive=True)
        # Native catalog lookup supplies metadata; passive behavior is the authored CSV above.
        metadata = h.load_class("SkillDefinitionCatalogLogic", {"HasNormalizedTag"})
        metadata.GetSkill = lambda _, skill_id: h.lua.table_from({"id": skill_id})
        # Combat passives read existing slot definitions through the owned-skill boundary (a68c9f651).
        metadata.GetOwnedSkill = metadata.GetSkill
        h.lua.execute("""
            source={id='S',team='MONSTER',alive=true,hp=100,maxHp=100,cell=20,
                statuses={},mp=0,maxMp=3,attack=100,magic=100,basicSkill={id='BASIC'}}
            target={id='T',team='PARTY',alive=true,hp=3,maxHp=100,cell=19,
                statuses={},shieldStacks={},mp=0,maxMp=3,attack=100,magic=100,
                basicSkill={id='BASIC'},modifiers={monsterPassives={lastStandEntry}}}
            _MonsterSkillV2CombatLogic:Initialize(target)
            units,cues,coverage={source,target},{},{}
            function poison(amount,tick)
                _CombatStatusLogic:ApplyStatus(source,target,{
                    statusId='POISON',durationTicks=100,tickInterval=1,
                    amount=amount,skillId='forest_burst'},cues,tick-1,10000)
                _HeadlessCombatEffectLogic:TickStatuses(units,cues,tick,coverage)
            end
            function lastTick()
                for index=#cues,1,-1 do
                    if cues[index].type=='STATUS_TICK' then return cues[index] end
                end
            end
        """)

    def test_lethal_dot_uses_last_stand_before_death_and_credits_hp_damage(self):
        self.h.lua.execute("""
            poison(10,1)
            assert(target.hp==1,'lethal periodic HP='..target.hp)
            assert(target.monsterPassives[1].used==true)
            assert(target.mp==.5 and source.mp==1)
            assert(lastTick().amount==2 and lastTick().remainingHp==1)
            _HeadlessCombatResultLogic:MarkDeaths(units,cues,1)
            assert(target.alive and target.state~='DEAD')
        """)

    def test_protected_zero_hp_loss_does_not_charge_mana(self):
        self.h.lua.execute("""
            local duration=_CombatSkillPrimitiveLogic:Ticks(lastStandEntry.parameters.v2.sec)
            target.monsterPassives[1].used=true
            target.monsterPassives[1].untilTick=1+duration
            target.hp=1
            poison(10,1)
            assert(target.hp==1,'protected periodic HP='..target.hp)
            assert(target.mp==0 and source.mp==0)
            assert(lastTick().amount==0 and lastTick().remainingHp==1)
        """)

    def test_expired_last_stand_does_not_reactivate(self):
        self.h.lua.execute("""
            target.monsterPassives[1].used=true
            target.monsterPassives[1].untilTick=1
            poison(10,1)
            assert(target.hp==0 and target.monsterPassives[1].untilTick==1)
            _HeadlessCombatResultLogic:MarkDeaths(units,cues,1)
            assert(not target.alive and target.state=='DEAD')
        """)

    def test_nonlethal_dot_does_not_consume_last_stand(self):
        self.h.lua.execute("""
            target.hp=30
            poison(10,1)
            assert(target.hp==20 and target.monsterPassives[1].used==false)
            assert(target.mp==.5 and source.mp==1 and lastTick().amount==10)
        """)

    def test_last_stand_preserves_healing_and_still_expires_once(self):
        self.h.load_class("HeadlessCombatVitalEffectLogic", {"ApplyHealKindEffect", "GetHealCeilingHp"})
        self.h.lua.execute("""
            poison(10,1)
            assert(target.hp==1)
            _HeadlessCombatVitalEffectLogic:ApplyHealKindEffect(source,target,{
                baseHeal=10,intScale=0,coefficientBp=10000},units,cues,1,10000)
            assert(target.hp==11)
            local expiry=target.monsterPassives[1].untilTick
            poison(20,expiry)
            assert(target.hp==0 and target.monsterPassives[1].untilTick==expiry)
        """)


    def test_weaken_reduces_flat_and_stat_damage_through_the_derived_hit_pipeline(self):
        self.h.load_class("CombatElementKeyLogic")
        self.h.load_class("HeadlessCombatHitPipelineLogic")
        self.h.load_class("HeadlessCombatDamageResolutionLogic")
        self.h.load_class("UniqueSkillEffectPolicyLogic")
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs/SkillCatalogData.csv").open(
                encoding="utf-8-sig", newline="") as stream:
            row = next(row for row in csv.DictReader(stream) if row["skillId"] == "skill_weakening_mark")
        # The current authored weakening effect supplies the magnitude and lifetime.
        effects = json.loads(row["effectsJson"])
        weaken = next(effect for effect in effects if effect["op"] == "APPLY_STATUS")
        self.h.lua.globals().weakenMagnitude = int(weaken["magnitude"] * 10000)
        self.h.lua.execute("""
            source.stats={str=10}
            source.resolvingSkill={id='DERIVED'}
            local ctx={source=source,units=units,cues=cues,tick=1,rng={state=1,drawIndex=0},
                id='DERIVED',root='DERIVED',rule={}}
            for _,kind in ipairs({'PHYSICAL','MAGICAL','TRUE'}) do
                for _,power in ipairs({
                    {flatDamage=100},
                    {bonusStats={str=10}},
                    {coefficientBp=10000,flatDamage=100,bonusStats={str=10}}
                }) do
                    power.damageType=kind
                    power.evolutionReflection=true
                    source.statuses={}
                    target.hp=1000;target.maxHp=1000
                    _CombatSkillPrimitiveLogic:Damage(ctx,target,power.coefficientBp or 0,power)
                    local ordinary=1000-target.hp
                    _CombatStatusLogic:ApplyStatus(target,source,{
                        statusId='WEAKEN',magnitudeBp=weakenMagnitude,durationTicks=100},cues,1,10000)
                    target.hp=1000
                    _CombatSkillPrimitiveLogic:Damage(ctx,target,power.coefficientBp or 0,power)
                    local reduced=1000-target.hp
                    assert(reduced==_CombatFormulaLogic:MulBp(ordinary,10000-weakenMagnitude),
                        kind..' ordinary='..ordinary..' weakened='..reduced)
                    _CombatStatusLogic:Expire(source,'STATUS',cues,101)
                    target.hp=1000
                    _CombatSkillPrimitiveLogic:Damage(ctx,target,power.coefficientBp or 0,power)
                    assert(1000-target.hp==ordinary,'weaken remained after expiry')
                end
            end
        """)


if __name__ == "__main__":
    unittest.main(verbosity=2)
