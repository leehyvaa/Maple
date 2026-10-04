"""Authored event-status operation -> entry snapshot -> real mana/heal consumers.

Uses failure operations from active CSV, not the event probability roll or full battle.
Native catalog reads and skill tags are explicit ports; arithmetic, status lifetime,
mana gain/recovery and common healing/shields execute production methods.
"""
import csv
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import ROOT, create_harness


class EventCombatConsumers(unittest.TestCase):
    def setUp(self):
        self.h = h = create_harness()

        def rows(name):
            path = ROOT / 'RootDesk/MyDesk/Data/Catalogs' / (name + '.csv')
            with path.open(encoding='utf-8-sig', newline='') as stream:
                return list(csv.DictReader(stream))

        choices = {r['choiceId']: r for r in rows('EventChoiceData')}
        traps = {r['trapId']: r for r in rows('TrapData')}
        operations = {}
        for name, row in [('seal', choices['evt_ancient_shrine__interpret']),
                          ('altar', choices['evt_sunken_altar__offer']),
                          ('spore', traps['trap_spore_cloud'])]:
            statuses = [op for op in json.loads(row['failureJson'])
                        if op['op'] == 'TIMED_COMBAT_STATUS']
            self.assertEqual(len(statuses), 1)
            operations[name] = statuses[0]
        self.assertEqual(operations['seal']['status'], 'MANA_SEAL')
        for name in ('altar', 'spore'):
            self.assertEqual(operations[name]['status'], 'WEAKEN')
            self.assertEqual(operations[name]['magnitude_bp'], 1500)
        cache = {'operations': operations,
                 'formula': {r['ruleId']: float(r['numberValue']) for r in rows('CombatFormulaData')}}
        h.lua.globals().event_consumer_json = json.dumps(cache)
        for name, methods in [
                ('DungeonEventLogic', {'SupportApplyCanonicalPartyEffectOp'}),
                ('ExplorationResourceDeltaDomainLogic',
                 {'GrantEventEffect', 'BuildEventCombatStatuses', 'ExpireEventEffects'}),
                ('HeadlessCombatUnitTargetLogic', {'BuildEventCombatStatuses'}),
                ('CombatManaStateLogic', None),
                ('PlacementCombatManaLogic', {'InitializeNaturalRecovery'}),
                ('HeadlessCombatVitalEffectLogic', {'ApplyHealKindEffect', 'ApplyBuffKindEffects'}),
                ('HeadlessCombatEffectLogic', {'TickStatuses'}),
                ('CombatFormulaLogic', {'MulBp'}), ('SharedBossCombatPolicyLogic', None)]:
            h.load_class(name, only=methods)
        h.lua.execute('''
            eventCache=_HttpService:JSONDecode(event_consumer_json)
            _CombatDefinitionRepositoryLogic={GetCombatInteger=function(self,key)
                assert(eventCache.formula[key]~=nil,key) return eventCache.formula[key] end}
            _SkillDefinitionCatalogLogic={HasNormalizedTag=function() return false end}
            function fresh(status)
                local run={elapsedTicks=10}
                local party={partyId='P01'}
                local operation=eventCache.operations[status]
                assert(_DungeonEventLogic:SupportApplyCanonicalPartyEffectOp(run,party,{},operation,{},
                    'fixture',10000,operation.op))
                assert(party.eventEffects[operation.status].expiresTick==60)
                local projected=_ExplorationResourceDeltaDomainLogic:BuildEventCombatStatuses(party)
                local statuses=_HeadlessCombatUnitTargetLogic:BuildEventCombatStatuses(
                    {characterId='C01',eventCombatStatuses=projected})
                local unit={id='C01',team='PARTY',cell=1,alive=true,hp=100,maxHp=1000,
                    stats={},modifiers={},magic=100,attack=100,mp=0,maxMp=3,statuses=statuses,
                    shieldStacks={},monsterPassives={},skills={{effect={kind='MONSTER_STRIKE'}}}}
                _PlacementCombatManaLogic:InitializeNaturalRecovery(unit)
                return unit,run,party
            end
            function ally()
                return {id='C02',team='PARTY',cell=2,alive=true,hp=100,maxHp=1000,mp=0,maxMp=3,
                    stats={},modifiers={},shieldStacks={},statuses={},monsterPassives={}}
            end
            function heal(source,target,cues,tick)
                _HeadlessCombatVitalEffectLogic:ApplyHealKindEffect(source,target,
                    {kind='HEAL',baseHeal=100,intScale=0,coefficientBp=10000},
                    {source,target},cues,tick,10000)
            end
        ''')

    def test_shrine_blocks_damage_and_natural_mana_for_battle_lifetime(self):
        self.h.lua.execute('''
            local u,run,party=fresh('seal')
            local enemy=ally() enemy.id='M01' enemy.team='MONSTER'
            local cues={}
            local expiry=u.statuses.MANA_SEAL.expireTick
            _CombatManaStateLogic:Gain(u,1,cues,1)
            _CombatManaStateLogic:OnDamage(u,enemy,10,cues,1)
            _CombatManaStateLogic:OnDamage(enemy,u,10,cues,1)
            assert(u.mp==0 and enemy.mp>0)
            _CombatManaStateLogic:TickPassives({u},cues,20)
            _CombatManaStateLogic:TickPassives({u},cues,expiry+100)
            assert(u.mp==0 and u.naturalManaLastTick==expiry+100 and u.nextNaturalManaTick==nil)
            _HeadlessCombatEffectLogic:TickStatuses({u},cues,expiry+100,{})
            assert(u.statuses.MANA_SEAL.eventSource and not _CombatStatusLogic:CanUseSkill(u))
            for _,cue in ipairs(cues) do assert(cue.type~='MP' or cue.unitId~='C01') end
            -- Dungeon expiry stops future admission; it does not remove a battle's frozen effect.
            run.elapsedTicks=60
            _ExplorationResourceDeltaDomainLogic:ExpireEventEffects(run,party)
            assert(#_ExplorationResourceDeltaDomainLogic:BuildEventCombatStatuses(party)==0)
            assert(u.statuses.MANA_SEAL~=nil)
            -- Removing the status resumes future time only, with no sealed-time catch-up.
            _CombatStatusLogic:Remove(u,'STATUS','MANA_SEAL',cues,expiry+100,'DISPEL',false)
            _CombatManaStateLogic:TickNaturalRecovery(u,cues,expiry+120)
            assert(math.abs(u.mp-.3)<.000001,u.mp)
            _CombatManaStateLogic:OnDamage(u,enemy,10,cues,expiry+120)
            assert(math.abs(u.mp-1.3)<.000001,u.mp)
        ''')

    def test_altar_and_spore_reduce_source_healing_once_without_changing_shields(self):
        self.h.lua.execute('''
            for _,name in ipairs({'altar','spore'}) do
                local source=fresh(name) local target=ally() local cues={}
                heal(source,target,cues,1)
                assert(target.hp==185 and source.healingDone==85)
                assert(cues[#cues].type=='HEAL' and cues[#cues].amount==85)
                -- Recipient healing reduction remains its separate strongest-reduction policy.
                target.hp=100 target.evolutionHealReductionBp=2000 target.monsterHealReductionBp=1000
                heal(source,target,cues,2)
                assert(target.hp==168 and source.healingDone==153)
                -- A weakened recipient does not weaken a different healer's outgoing amount.
                local healthy=ally() healthy.id='C03' source.hp=100
                heal(healthy,source,cues,3) assert(source.hp==200)
                _HeadlessCombatVitalEffectLogic:ApplyBuffKindEffects(source,target,
                    {kind='ADD_SHIELD',amount=100,durationTicks=20},{source,target},cues,3,{},10000)
                assert(target.shieldStacks[1].amount==100)
                local expiry=source.statuses.WEAKEN.expireTick
                _HeadlessCombatEffectLogic:TickStatuses({source},cues,expiry+1,{})
                target.hp=100 target.evolutionHealReductionBp=0 target.monsterHealReductionBp=0
                heal(source,target,cues,expiry+1) assert(target.hp==185)
                _CombatStatusLogic:Remove(source,'STATUS','WEAKEN',cues,expiry+1,'DISPEL',false)
                target.hp=100 heal(source,target,cues,expiry+2) assert(target.hp==200)
                target.hp=0 heal(source,target,cues,expiry+3) assert(target.hp==0)
            end
        ''')

    def test_combat_skill_status_semantics_and_timed_mana_bonus_are_preserved(self):
        self.h.lua.execute('''
            local u=fresh('seal') local cues={}
            u.statuses.MANA_SEAL.eventSource=false u.statuses.MANA_SEAL.expireTick=20
            _CombatManaStateLogic:Gain(u,1,cues,1)
            _CombatManaStateLogic:TickNaturalRecovery(u,cues,20)
            assert(math.abs(u.mp-1.3)<.000001)
            assert(not _CombatStatusLogic:CanUseSkill(u))
            _HeadlessCombatEffectLogic:TickStatuses({u},cues,20,{})
            assert(u.statuses.MANA_SEAL==nil and _CombatStatusLogic:CanUseSkill(u))
            u.mp=0 u.naturalManaLastTick=20
            _CombatManaStateLogic:ApplyTimedBonus(u,'regen',{naturalManaRateBp=2000},40)
            _CombatManaStateLogic:TickPassives({u},cues,40)
            assert(math.abs(u.mp-.36)<.000001 and u.naturalManaRateBp==0)
            _CombatManaStateLogic:TickPassives({u},cues,60)
            assert(math.abs(u.mp-.66)<.000001)
            u.naturalManaStopUntil=70
            _CombatManaStateLogic:Gain(u,1,cues,65)
            _CombatManaStateLogic:TickPassives({u},cues,80)
            assert(math.abs(u.mp-1.81)<.000001)
            local source=fresh('altar') local target=ally()
            source.statuses.WEAKEN.eventSource=false source.statuses.WEAKEN.expireTick=20
            heal(source,target,cues,1) assert(target.hp==200)
            _HeadlessCombatEffectLogic:TickStatuses({source},cues,20,{})
            assert(source.statuses.WEAKEN==nil)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
