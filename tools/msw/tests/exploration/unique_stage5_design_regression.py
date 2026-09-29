"""Stage-five authored effects, not fabricated balance measurements.

Controlled post-action fixtures run the production effect/counter/queue methods.
Full integer-tick comparisons reuse the existing deadline harness. Native Maker,
account storage and general population win rates are deliberately not claimed.
"""
from __future__ import annotations

import csv
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import combat_evolution_deadline_regression as evolution

FAMILIES = ("vitality", "bulwark", "flurry", "ignition", "frost",
            "lightning", "venom", "shadow", "gravity", "resonance")


class StageFiveDesignRegression(unittest.TestCase):
    def setUp(self):
        self.host = evolution.CombatEvolutionDeadlineRegression(
            "test_vitality_delivers_all_five_regeneration_pulses_on_time")
        self.host.setUp()
        self.lua = self.host.lua
        self.lua.execute(r'''
            function stageFiveSetup(family)
                setupDuel('PARTY', 1000)
                visitedTicks = {}
                first.attack, first.magic = 100, 100
                first.hp, first.maxHp = 400, 1000
                first.physicalReductionBp, first.magicReductionBp = 0, 0
                first.uniqueHasteBp = 0
                first.uniqueSkillId, first.uniqueSkillLevel = 'unique_v2_'..family..'_s5', 5
                first.inheritedUniqueSkillIds = {}
                first.rangeCells = 3
                second.hp, second.maxHp = 10000, 10000
                second.hitIFrameTicks, second.dodgeBp = 0, 0
                second.controlImmune, second.boss = false, false
                third = makeUnit('THIRD', 'MONSTER', 28, 3, 10000)
                third.hitIFrameTicks, third.dodgeBp = 0, 0
                table.insert(units, third)
                logic = _UniqueSkillEvolutionCombatLogic
                assert(logic:Initialize(first))
            end
            function capContext(tick)
                local ctx = logic:Context(first, units, cues, tick, rng)
                ctx.rootActionId = 'stage5-fixture:'..tostring(tick)
                return ctx
            end
            function procHit(tick)
                logic:OnBasicHit(capContext(tick), second,
                    {kind='DAMAGE',coefficientBp=10000,damageType='PHYSICAL',element=''})
            end
            function damageCueCount()
                local count = 0
                for _,cue in ipairs(cues) do if cue.type=='DAMAGE' then count=count+1 end end
                return count
            end
        ''')

    def test_ten_distinct_stage_fives_keep_identity_and_resolvable_descriptions(self):
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs/UniqueSkillEvolutionData.csv").open(
                encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
        indexed = {(r["familyId"], int(r["stage"])): r for r in rows}
        self.assertEqual(len(rows), 50)
        self.assertEqual({r["familyId"] for r in rows}, set(FAMILIES))
        for family in FAMILIES:
            with self.subTest(family=family):
                four, five = indexed[family, 4], indexed[family, 5]
                self.assertEqual(five["stageSkillId"], f"unique_v2_{family}_s5")
                self.assertEqual(five["behaviorKey"], family)
                self.assertEqual(five["generationEnabled"], "true")
                self.assertEqual(five["activationMode"], four["activationMode"])
                self.assertNotEqual(five["displayName"], four["displayName"])
                parameters = json.loads(five["parametersJson"])
                self.assertNotEqual(parameters, json.loads(four["parametersJson"]))
                for key in re.findall(r"\{(\w+)%?\}", five["descriptionTemplate"]):
                    self.assertIn(key, parameters)
                rule = self.lua.globals()._UniqueSkillEvolutionCatalogLogic.Get(
                    self.lua.globals()._UniqueSkillEvolutionCatalogLogic, five["stageSkillId"], 5)
                self.assertEqual(rule.stage, 5)

    def test_native_capstone_is_one_cumulative_state_and_cannot_be_inherited(self):
        for family in FAMILIES:
            with self.subTest(family=family):
                self.lua.globals().stageFiveSetup(family)
                self.lua.execute(r'''
                    assert(#first.evolutions==1)
                    local id=first.uniqueSkillId
                    first.inheritedUniqueSkillIds={id,id,'unique_v2_flurry_s5'}
                    assert(logic:Initialize(first))
                    assert(#first.evolutions==1 and first.evolution.rule.stageSkillId==id)
                ''')

    def test_vitality_heals_regenerates_and_caps_overheal_without_stacking_max_hp(self):
        self.lua.globals().stageFiveSetup("vitality")
        self.lua.execute(r'''
            local ctx=capContext(0) ctx.units={first}
            logic:Cast(ctx,first)
            assert(first.hp==850 and first.maxHp==1250)
            ctx.tick=20 logic:TickSchedules(ctx)
            assert(first.hp==890)
            ctx.tick=21 logic:Cast(ctx,first)
            assert(first.maxHp==1250, 'recast cannot stack the same HP buff')
            first.hp=first.maxHp
            logic:Overheal(first,first,1000,cues,22)
            logic:Overheal(first,first,1000,cues,23)
            local total=0
            for _,shield in ipairs(first.shieldStacks) do total=total+shield.amount end
            assert(total==200, 'cap is 20% of initial HP, not enlarged HP')
        ''')

    def test_bulwark_reflection_storage_and_stance_use_the_new_caps(self):
        self.lua.globals().stageFiveSetup("bulwark")
        self.lua.execute(r'''
            assert(first.physicalReductionBp==900 and first.magicReductionBp==900)
            logic:AfterHit(second,first,{kind='DAMAGE'},units,cues,1,rng,100,100)
            assert(first.evolution.stored==50)
            assert(damageCueCount()==1, 'reflection must not recursively reflect')
            logic:AfterHit(second,first,{kind='DAMAGE'},units,cues,2,rng,100,10000)
            assert(first.evolution.stored==225)
            logic:Cast(capContext(3),first)
            assert(first.physicalReductionBp==2700, 'stance is a replacement total')
            logic:AfterHit(second,first,{kind='DAMAGE'},units,cues,4,rng,100,10000)
            assert(first.evolution.stored==400)
        ''')

    def test_flurry_echo_every_two_hits_and_clone_do_not_recurse(self):
        self.lua.globals().stageFiveSetup("flurry")
        self.lua.execute(r'''
            procHit(1) assert(first.evolution.hits==1 and damageCueCount()==0)
            procHit(2) assert(first.evolution.hits==2 and damageCueCount()==1)
            procHit(3) procHit(4) procHit(5)
            assert(first.evolution.hits==5 and first.evolution.combo==5)
            assert(first.uniqueHasteBp==2250)
            assert(damageCueCount()==3, 'two echoes plus one clone, no child procs')
            logic:TickSchedules(capContext(66))
            assert(first.evolution.combo==0 and first.uniqueHasteBp==1000)
        ''')

    def test_ignition_four_hits_detonate_once_and_spread_two_stacks(self):
        self.lua.globals().stageFiveSetup("ignition")
        self.lua.execute(r'''
            for tick=1,3 do procHit(tick) end
            assert(first.evolution.owned[second.id].stacks==3)
            assert(#(first.evolution.fields or {})==0)
            procHit(4)
            assert(first.evolution.owned[second.id].stacks==0)
            assert(#first.evolution.fields==1 and damageCueCount()>0)
            procHit(5)
            second.hp=0 second.alive=false
            logic:SpreadFire(capContext(6),second)
            assert(first.evolution.owned[third.id].stacks==2)
            assert(#first.evolution.fields==1, 'spread is not another direct hit')
        ''')

    def test_frost_two_stacks_freeze_and_shatter_but_respect_boss_immunity(self):
        self.lua.globals().stageFiveSetup("frost")
        self.lua.execute(r'''
            logic:Cold(capContext(1),second)
            assert(second.statuses.STUN==nil)
            logic:Cold(capContext(2),second)
            assert(second.statuses.STUN~=nil and second.statuses.STUN.expireTick==50)
            procHit(3)
            assert(second.statuses.STUN==nil and damageCueCount()>0)
            local immunity=first.evolution.owned[second.id].immuneUntil
            assert(immunity==82)
            logic:Cold(capContext(4),second) logic:Cold(capContext(5),second)
            assert(second.statuses.STUN==nil)
            stageFiveSetup('frost') second.boss=true
            logic:Cold(capContext(1),second) logic:Cold(capContext(2),second)
            assert(second.statuses.STUN==nil)
        ''')

    def test_lightning_two_charges_discharge_without_charging_from_link_damage(self):
        self.lua.globals().stageFiveSetup("lightning")
        self.lua.execute(r'''
            procHit(1)
            assert(first.evolution.owned[second.id].stacks==1)
            assert(first.evolution.link~=nil)
            procHit(2)
            assert(first.evolution.owned[second.id].stacks==0)
            local count=damageCueCount()
            logic:TickFieldsAndLinks(capContext(21))
            assert(damageCueCount()>count)
            assert(first.evolution.owned[second.id].stacks==0)
        ''')

    def test_venom_requires_three_owned_stacks_and_keeps_other_owners_separate(self):
        self.lua.globals().stageFiveSetup("venom")
        self.lua.execute(r'''
            procHit(1) procHit(2)
            assert(first.evolution.owned[second.id].stacks==2)
            local ctx=capContext(3)
            ctx.decisionIntervalTicks=5
            ctx.pushCue=function(cue) table.insert(cues,cue) end
            ctx.setState=function(unit,state,untilTick) unit.state=state unit.stateUntil=untilTick end
            first.mp=3
            assert(not logic:TryCast(ctx,first), 'two stacks must not spend full MP')
            assert(first.mp==3 and first.evolution.owned[second.id].stacks==2)
            procHit(4)
            logic:Tick(units,cues,5,rng)
            assert(second.evolutionWeakenBp==1200 and second.evolutionHealReductionBp==2250)
            local other=_MasterDataValueLogic:CopyValue(first.evolution)
            ctx.tick=6
            assert(logic:TryCast(ctx,first) and first.mp==0)
            assert(first.evolution.owned[second.id].stacks==0)
            assert(first.evolution.owned[third.id].stacks==1)
            assert(other.owned[second.id].stacks==3)
            assert(damageCueCount()>0)
        ''')

    def test_shadow_mark_and_kill_refund_are_real_and_once_per_mark(self):
        self.lua.globals().stageFiveSetup("shadow")
        self.lua.execute(r'''
            logic:Cast(capContext(0),first)
            assert(first.evolution.cooldown==120)
            evolutionHit(1,false)
            assert(first.evolution.owned[second.id].marked)
            evolutionHit(2,false)
            local mark=first.evolution.owned[second.id]
            assert(mark.amount>0 and mark.amount<=400 and mark.expire==41)
            second.hp=0
            logic:AfterStateHit(first,second,{kind='DAMAGE'},units,cues,3,rng,0,0)
            local reduced=first.evolution.cooldown
            assert(reduced==50 and not mark.marked)
            logic:AfterStateHit(first,second,{kind='DAMAGE'},units,cues,4,rng,0,0)
            assert(first.evolution.cooldown==reduced)
        ''')

    def test_gravity_one_second_collapse_is_once_and_recast_does_not_burst(self):
        self.lua.globals().stageFiveSetup("gravity")
        self.lua.execute(r'''
            assert(first.mp==2 and first.maxMp==3)
            logic:Cast(capContext(0),second)
            assert(first.evolution.area.expire==20)
            logic:TickArea(capContext(19))
            local beforePulse=first.evolution.owned[second.id]
            assert(beforePulse==nil or (beforePulse.pressure or 0)==0)
            assert(damageCueCount()==0)
            logic:TickArea(capContext(20))
            local count=damageCueCount()
            assert(first.evolution.area==nil and count>0)
            logic:TickArea(capContext(21)) assert(damageCueCount()==count)
            stageFiveSetup('gravity')
            logic:Cast(capContext(0),second)
            logic:Cast(capContext(10),second)
            logic:TickArea(capContext(20))
            assert(first.evolution.area.expire==30 and damageCueCount()==0)
            logic:TickArea(capContext(30))
            assert(first.evolution.area==nil and damageCueCount()>0)
        ''')

    def test_resonance_short_echoes_charge_once_per_root_and_exclude_ultimate(self):
        self.lua.globals().stageFiveSetup("resonance")
        self.lua.execute(r'''
            procHit(1)
            assert(#first.evolution.events==2)
            assert(first.evolution.events[1].tick==4 and first.evolution.events[2].tick==7)
            logic:TickSchedules(capContext(4)) logic:TickSchedules(capContext(7))
            assert(first.evolution.charge==1 and #first.evolution.events==0)
            procHit(10) logic:TickSchedules(capContext(13)) logic:TickSchedules(capContext(16))
            procHit(20) logic:TickSchedules(capContext(23)) logic:TickSchedules(capContext(26))
            assert(first.evolution.charge==3)
            local blocked={id='ultimate',grade='ULTIMATE',effect={kind='DAMAGE'}}
            logic:BeginAction(first,blocked,30)
            assert(first.evolution.charge==3 and blocked.evolutionBoostBp==nil)
            local skill={id='eligible',grade='COMMON',effect={kind='DAMAGE'}}
            logic:BeginAction(first,skill,31)
            assert(first.evolution.charge==0 and skill.evolutionBoostBp==3000)
            assert(skill.evolutionReplayBp==6000)
            first.resolvingSkill=skill
            local effect={kind='DAMAGE',coefficientBp=13000,damageType='PHYSICAL',element=''}
            logic:AfterStateHit(first,second,effect,units,cues,32,rng,100,0)
            assert(#first.evolution.events==1 and first.evolution.events[1].tick==40)
            logic:TickSchedules(capContext(40))
            assert(#first.evolution.events==0 and first.evolution.charge==0)
        ''')

    def test_all_new_capstone_deadlines_match_every_integer_tick(self):
        cases = (("vitality", "cast"), ("bulwark", "cast"), ("flurry", "hit"),
                 ("ignition", "field"), ("frost", "cast"), ("lightning", "hit"),
                 ("venom", "hit"), ("shadow", "mark"), ("gravity", "cast"),
                 ("resonance", "hit"), ("resonance", "replay"))
        for family, mode in cases:
            with self.subTest(family=family, mode=mode):
                extra = "first.evolution.stored=100" if family == "bulwark" else ""
                self.host.assert_matches_integer_ticks(family, 5, mode, 241, extra)


if __name__ == "__main__":
    unittest.main(verbosity=2)
