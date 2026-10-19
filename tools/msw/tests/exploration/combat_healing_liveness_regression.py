"""Healing cannot revive combatants awaiting the current tick's death processing.

Rival encounter adaptation preserves selected slot skills (including healing),
and AppendMonsterUnits places those combatants after PARTY units. A PARTY hit
can therefore kill a rival before a later rival's queued heal resolves.

This fixture uses authored monster assembly, action/effect/death methods, the
current healing CSV rows and their real effect conversion. Placement and already
queued windups are explicit mid-battle inputs; it does not simulate an entire
expedition, Maker, or native storage. Catalog reads reuse the existing host port.
"""
import csv
import json
import unittest
from pathlib import Path

import gameplay_domain_review_combat_range_regression as base


class CombatHealingLivenessRegression(unittest.TestCase):
    def setUp(self):
        fixture = base.GameplayDomainReviewCombatLivenessRegression()
        fixture.setUp()
        self.h, self.lua = fixture.h, fixture.lua
        self.h.load_class("MonsterSkillV2CombatLogic")
        self.h.load_class("CombatSkillCatalogLogic", {
            "BuildHeadlessBuffEffects", "RuntimeInteger", "RateToBasisPoints",
            "CombatBonusStats", "ApplyEffectTargetRule", "HeadlessTargetRule",
        })
        # The shared fixture loaded only two facade methods; explicitly load this suite's full selection.
        self.h.classes.pop("HeadlessCombatUnitTargetLogic")
        self.h.load_class("HeadlessCombatUnitTargetLogic", {
            "GetUnitById", "PickByRule", "ResolveMonsterBookLoadout", "AppendBossExtraSkill", "AppendMonsterUnits",
        })
        self.h.load_class("HeadlessCombatLoadoutCatalogLogic", {
            "GetBasicBox", "BuildBasicSkill", "BuildMonsterBasicSkill",
        })
        self.h.load_class("DungeonCombatCatalogLogic", {"MapMonsterSelector"})
        self.h.load_class("MasterDataValueLogic", {"CopyValue"})
        catalog = Path(__file__).resolve().parents[4] / "RootDesk/MyDesk/Data/Catalogs/SkillCatalogData.csv"
        with catalog.open(encoding="utf-8-sig", newline="") as stream:
            self.skills = {row["skillId"]: row for row in csv.DictReader(stream)
                           if row["enabled"] == "true" and row["kind"] == "ACTIVE"}
        self.lua.execute("""
            function healingFixture(victimHp)
                attacker = makeUnit('C01', 'PARTY', 19, 1, 1000)
                units = {attacker}
                local healSkill = {
                    id=healSkillId, targetRule=_CombatSkillCatalogLogic:HeadlessTargetRule(healSelector),
                    cooldownTicks=healCooldownTicks, windupTicks=1, recoveryTicks=1,
                    tags=healTags, effect=_CombatSkillCatalogLogic:BuildHeadlessBuffEffects(healOperation),
                }
                _HeadlessCombatUnitTargetLogic:AppendMonsterUnits(units, {kind='RIVAL', monsters={
                    {id='M01', monsterId='RIVAL_CHARACTER_1', maxHp=1000, attack=1},
                    {id='M02', monsterId='RIVAL_CHARACTER_2', maxHp=1000, attack=1, skill=healSkill},
                }}, 'RIVAL', 1000, 500, 10000)
                victim, healer = units[2], units[3]
                for index, unit in ipairs({victim, healer}) do
                    local cell = index == 1 and 20 or 28
                    local point = _PlacementCombatGridLogic:Cell(cell)
                    unit.cell, unit.gridQ, unit.gridR = cell, point.q, point.r
                    unit.hitIFrameTicks = 0
                end
                victim.hp = victimHp
                healer.hp = 800
                attacker.pendingTargetId = victim.id
                healer.state, healer.stateUntil = 'WINDUP', 1
                healer.pendingSkill, healer.pendingTargetId = healer.skill, victim.id
                assert(attacker.stableIndex < victim.stableIndex and victim.stableIndex < healer.stableIndex)
                cues, projectiles, rng, coverage = {}, {}, {state=123, drawIndex=0}, {}
                _HeadlessCombatResultLogic:ResetCueBudget()
            end
            function runHealingTick()
                _HeadlessCombatActionLogic:StepUnits(units, units, projectiles, cues, 1, rng, coverage)
                _HeadlessCombatResultLogic:EvaluateWinner(units, cues, 1)
            end
        """)

    def use_skill(self, skill_id):
        row = self.skills[skill_id]
        operation = next(effect for effect in json.loads(row["effectsJson"]) if effect["op"] == "HEAL")
        g = self.lua.globals()
        g.healSkillId, g.healSelector = skill_id, row["targetSelector"]
        g.healOperation = self.lua.table_from(operation, recursive=True)
        g.healTags = self.lua.table_from(json.loads(row["tagsJson"]), recursive=True)
        g.healCooldownTicks = int(float(row["cooldownSec"]) * 20)

    def cues(self, kind):
        return [cue for _, cue in self.lua.globals().cues.items() if cue["type"] == kind]

    def test_queued_single_and_party_heals_do_not_resurrect_a_same_tick_kill(self):
        for skill_id in ("skill_minor_heal", "skill_field_triage"):
            with self.subTest(skill=skill_id):
                self.use_skill(skill_id)
                self.lua.execute("healingFixture(1); runHealingTick()")
                g = self.lua.globals()
                self.assertEqual(0, g.victim.hp, "a queued heal resurrected the lethally hit rival")
                self.assertFalse(g.victim.alive)
                self.assertEqual(["M01"], [cue["unitId"] for cue in self.cues("DEATH")])
                self.assertNotIn("M01", [cue["targetId"] for cue in self.cues("HEAL")])
                if skill_id == "skill_field_triage":
                    self.assertGreater(g.healer.hp, 800, "party healing must still heal living allies")

    def test_pending_and_finalized_deaths_do_not_create_healing_or_overheal_shields(self):
        self.use_skill("skill_minor_heal")
        for alive in (True, False):
            with self.subTest(alive_flag=alive):
                self.lua.execute("healingFixture(0)")
                g = self.lua.globals()
                g.victim.alive = alive
                self.lua.execute("""
                    healer.modifiers.overhealToShieldBp = 10000
                    _HeadlessCombatEffectLogic:ApplyEffect({source=healer, target=victim,
                        effect=healer.skill.effect, units=units, cues=cues, tick=1, rng=rng, coverage=coverage})
                """)
                self.assertEqual(0, g.victim.hp)
                self.assertEqual(0, g.healer.healingDone)
                self.assertEqual([], self.cues("HEAL"))
                self.assertEqual([], self.cues("SHIELD_ADD"))

    def test_living_ally_keeps_exact_authored_heal_and_overheal_accounting(self):
        self.use_skill("skill_minor_heal")
        self.lua.execute("""
            healingFixture(990)
            healer.modifiers.overhealToShieldBp = 5000
            _HeadlessCombatEffectLogic:ApplyEffect({source=healer, target=victim,
                effect=healer.skill.effect, units=units, cues=cues, tick=1, rng=rng, coverage=coverage})
        """)
        g = self.lua.globals()
        self.assertEqual(1000, g.victim.hp)
        self.assertTrue(g.victim.alive)
        self.assertEqual(10, g.healer.healingDone)
        self.assertEqual([10], [cue["amount"] for cue in self.cues("HEAL")])
        self.assertEqual([4], [cue["amount"] for cue in self.cues("SHIELD_ADD")])

    def test_injured_member_heal_stops_at_injury_ceiling_and_keeps_higher_hp(self):
        self.use_skill("skill_minor_heal")
        g = self.lua.globals()
        # skill_minor_heal heals this victim for 18 HP, so each start sits just under its ceiling.
        for start_hp, cap_bp, expected in ((790, 8000, 800), (495, 5000, 500), (900, 8000, 900), (700, 8000, 718)):
            with self.subTest(start=start_hp, cap=cap_bp):
                self.lua.execute(f"""
                    healingFixture({start_hp})
                    victim.injuryHealCapBp = {cap_bp}
                    _HeadlessCombatEffectLogic:ApplyEffect({{source=healer, target=victim,
                        effect=healer.skill.effect, units=units, cues=cues, tick=1, rng=rng, coverage=coverage}})
                """)
                self.assertEqual(expected, g.victim.hp)
                self.assertEqual(expected - start_hp, g.healer.healingDone)


if __name__ == "__main__":
    unittest.main(verbosity=2)
