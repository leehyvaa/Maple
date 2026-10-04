"""CSV-backed single-caster basic launch -> queued impact -> unique effects.

The existing host ports supply native tables and controlled combatants. Production
basic construction, action selection/windup, projectile scheduling/collision,
damage, basic-proc gating and unique consumers execute without effect stubs.
General slot lookup is empty; storage, Maker and a whole population battle are
outside these bounded cases. No damage, cold stack, mark or stored value is injected.
"""
from __future__ import annotations

import csv
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import combat_evolution_deadline_regression as evolution


class UniqueProjectileImpactRegression(unittest.TestCase):
    def setUp(self):
        self.host = evolution.CombatEvolutionDeadlineRegression(
            "test_vitality_delivers_all_five_regeneration_pulses_on_time")
        self.host.setUp()
        self.h, self.lua = self.host.h, self.host.lua
        self.h.load_class("HeadlessCombatEngagementLogic")
        self.h.load_class("HeadlessCombatLoadoutCatalogLogic", {"BuildBasicSkill"})
        self.h.load_class("HeadlessCombatUnitTargetLogic", {"BuildPartyUnitSkillBundle"})
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs/EquipmentCatalogData.csv").open(
                encoding="utf-8-sig", newline="") as stream:
            weapon = next(row for row in csv.DictReader(stream)
                          if row["templateId"] == "wp_tempest_longbow")
        self.assertEqual(weapon["damageType"], "physical")
        self.lua.globals().weapon_interval_ms = round(float(weapon["attackIntervalSec"]) * 1000)
        self.lua.globals().weapon_range_cells = 1 + int(weapon["rangeBonusCells"])
        self.lua.execute(r'''
            -- Only unrelated equipped slot resolution is a port. BuildBasicSkill
            -- and the party bundle's projectile fields remain production methods.
            function _HeadlessCombatLoadoutCatalogLogic:ResolvePartySkill() return nil end
            function _HeadlessCombatLoadoutCatalogLogic:ResolvePartySkillLoadout() return {} end
            function installBow(unit)
                local bundle = _HeadlessCombatUnitTargetLogic:BuildPartyUnitSkillBundle(
                    {equipmentBonuses={attackIntervalMs=weapon_interval_ms}}, 1, 1, false,
                    _CombatRuntimeCatalogLogic:GetInteger('BASIC_ATTACK_DEFAULT_INTERVAL_MS'),
                    _CombatSpatialCatalogLogic:GetInteger('PROJECTILE_DEFAULT_SPEED_PER_TICK'))
                unit.basicSkill = bundle.basicSkill
                unit.skills = {}
                unit.pendingSkill, unit.pendingTargetId = nil, ''
                unit.state, unit.stateUntil = 'IDLE', 0
                unit.nextActionTick, unit.nextDecisionTick = 1, 1
                unit.rangeCells, unit.ranged = weapon_range_cells, true
            end
            function setupProjectileUnique(family, stage)
                setupDuel('PARTY', 1000)
                visitedTicks = {}
                second.hp, second.maxHp, second.attack = 10000, 10000, 200
                second.controlImmune, second.boss = false, false
                installBow(first); installBow(second)
                first.uniqueSkillId = 'unique_v2_'..family..'_s'..tostring(stage)
                first.uniqueSkillLevel = stage
                assert(_UniqueSkillEvolutionCombatLogic:Initialize(first))
                clockTick = 0
            end
            function advanceEffectsTo(tick)
                for at=clockTick+1,tick do
                    _HeadlessCombatEffectLogic:AdvanceTick(units,projectiles,cues,at,rng,coverage)
                end
                clockTick = math.max(clockTick,tick)
            end
            function reserveBasic(actor, tick)
                advanceEffectsTo(tick)
                _HeadlessCombatActionLogic:StepUnits({actor},units,projectiles,cues,tick,rng,coverage)
                assert(actor.state=='WINDUP' and actor.pendingBasicAttackId~=nil,
                    'production decision must reserve a basic attack')
                local windupTick = actor.stateUntil
                advanceEffectsTo(windupTick)
                _HeadlessCombatActionLogic:StepUnits({actor},units,projectiles,cues,windupTick,rng,coverage)
                assert(#projectiles==1 and projectiles[1].sourceId==actor.id)
                local shot = projectiles[1]
                assert(shot.landingTick>windupTick and shot.impact.basicAttackId~=nil)
                assert(actor.basicSkill.effect.basicAttackId==nil,
                    'basic template must not acquire an action identity')
                return shot
            end
            function finishBasic(shot)
                advanceEffectsTo(shot.landingTick-1)
                assert(#projectiles==1, 'no impact before the reserved landing tick')
                advanceEffectsTo(shot.landingTick)
                assert(#projectiles==0, 'landing must consume the reservation')
            end
            function countDamageFrom(id, after)
                local count=0
                for index=after+1,#cues do
                    if cues[index].type=='DAMAGE' and cues[index].sourceId==id then count=count+1 end
                end
                return count
            end
        ''')

    def test_shadow_mark_starts_at_impact_and_stores_later_real_hit_once(self):
        self.lua.execute(r'''
            setupProjectileUnique('shadow',3)
            first.mp = first.maxMp -- controlled initial readiness, paid by real TryCast
            advanceEffectsTo(1)
            _HeadlessCombatActionLogic:StepUnits({first},units,projectiles,cues,1,rng,coverage)
            assert(first.mp==0 and first.manaSkillCasts==1 and first.evolutionStealth)
            local shot = reserveBasic(first,first.nextActionTick)
            local state = first.evolution
            assert(shot.skill.evolutionAmbush==true and not first.evolutionStealth)
            assert(state.owned[second.id]==nil and second.hp==second.maxHp,
                'launch may not apply damage or create the impact mark')
            finishBasic(shot)
            local mark = state.owned[second.id]
            assert(mark.marked and mark.amount==0)
            assert(mark.expire==shot.landingTick+_UniqueSkillEvolutionRuntimeDomainLogic:Ticks(
                state.rule.parameters.markSec))
            local later = reserveBasic(first,first.nextActionTick)
            assert(later.skill.evolutionAmbush~=true)
            local hp = second.hp
            finishBasic(later)
            local actual = hp-second.hp
            assert(actual>0 and mark.amount==math.floor(actual*state.rule.parameters.markBp/10000),
                'only the subsequent actual impact supplies mark storage')
            local stored, cuesBefore = mark.amount, #cues
            _HeadlessCombatEffectLogic:LandProjectiles(units,projectiles,cues,later.landingTick,rng,coverage)
            assert(mark.amount==stored and #cues==cuesBefore, 'consumed impact cannot proc twice')
            hp=second.hp
            advanceEffectsTo(mark.expire)
            assert(second.hp<hp and mark.amount==0 and not mark.marked)
            hp=second.hp
            local damageBefore=countDamageFrom(first.id,0)
            advanceEffectsTo(clockTick+1)
            assert(second.hp==hp and countDamageFrom(first.id,0)==damageBefore,
                'expired mark releases once; read-only inspection cues may still advance')
        ''')

    def test_frost_basic_impacts_build_owned_freeze_then_shatter(self):
        self.lua.execute(r'''
            setupProjectileUnique('frost',3)
            local state=first.evolution
            for index=1,state.rule.parameters.coldMax do
                local shot=reserveBasic(first,first.nextActionTick)
                local before=state.owned[second.id] and state.owned[second.id].stacks or 0
                assert(before==index-1, 'reservation must not add cold')
                finishBasic(shot)
                local cold=state.owned[second.id]
                if index<state.rule.parameters.coldMax then assert(cold.stacks==index)
                else
                    local stun=_CombatStatusLogic:Bucket(second,'STATUS').STUN
                    assert(cold.stacks==0 and cold.frozenUntil>shot.landingTick)
                    assert(stun.sourceId==first.id and stun.statusInstanceId==cold.freezeInstanceId)
                end
            end
            local cold=state.owned[second.id]
            local shot=reserveBasic(first,first.nextActionTick)
            assert(cold.frozenUntil>shot.landingTick,
                'authored bow cadence must put the next impact inside the freeze')
            local cuesBefore=#cues
            finishBasic(shot)
            assert(cold.frozenUntil==0 and _CombatStatusLogic:Bucket(second,'STATUS').STUN==nil)
            assert(countDamageFrom(first.id,cuesBefore)==2,
                'actual basic impact must also deliver the derived ice shatter')
            local hp=second.hp
            _HeadlessCombatEffectLogic:LandProjectiles(units,projectiles,cues,shot.landingTick,rng,coverage)
            assert(second.hp==hp and countDamageFrom(first.id,cuesBefore)==2)
        ''')

    def test_bulwark_stores_actual_prevention_and_releases_at_next_basic_impact(self):
        self.lua.execute(r'''
            setupProjectileUnique('bulwark',3)
            local state=first.evolution
            assert(state.stored==0)
            local incoming=reserveBasic(second,second.nextActionTick)
            assert(state.stored==0 and first.hp==first.maxHp)
            finishBasic(incoming)
            assert(first.hp<first.maxHp and state.stored>0,
                'real hostile damage must create the prevention store')
            local stored=state.stored
            local outgoing=reserveBasic(first,clockTick+1)
            assert(state.stored==stored, 'launch cannot spend the pending discharge')
            local cuesBefore=#cues
            finishBasic(outgoing)
            assert(state.stored==0 and countDamageFrom(first.id,cuesBefore)==2,
                'next impact must deliver basic damage plus a single derived discharge')
            local hp=second.hp
            _HeadlessCombatEffectLogic:LandProjectiles(units,projectiles,cues,outgoing.landingTick,rng,coverage)
            assert(second.hp==hp and state.stored==0)
        ''')


if __name__ == '__main__':
    unittest.main()
