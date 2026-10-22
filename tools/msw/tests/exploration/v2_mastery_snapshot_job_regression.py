"""CSV-backed snapshot/mastery -> real reserved V2 job integration.

Runs production snapshot, scaling, queue, metadata and operation methods. Catalog
caches are seeded from CSV (catalog validation is outside scope); the final damage
dispatch is an observation port. This is not RunBattle, HP math, persistence or Maker.
"""
import csv
import json
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import ROOT, create_harness


class V2MasterySnapshotJobs(unittest.TestCase):
    def setUp(self):
        self.h = h = create_harness()
        catalogs = ROOT / 'RootDesk/MyDesk/Data/Catalogs'

        def rows(name):
            with (catalogs / (name + '.csv')).open(encoding='utf-8-sig', newline='') as stream:
                return list(csv.DictReader(stream))

        ids = ['skill_monster_boss_hidden_stumpy__sap_barrier',
               'skill_monster_boss_dimensional_forest',
               'skill_monster_boss_dimensional_ruins__death_pulse']
        monsters = {r['skillId']: r for r in rows('MonsterSkillData')}
        definitions = {}
        for skill_id in ids:
            row = monsters[skill_id]
            # Existing ownership survives closed new acquisition of the reserve representative.
            self.assertEqual(row['acquisitionEnabled'],
                             'false' if skill_id == 'skill_monster_boss_dimensional_forest' else 'true')
            self.assertEqual(row['kind'], 'ACTIVE')
            definitions[skill_id] = {'grade': row['grade'],
                                     'parameters': json.loads(row['parametersJson'])}
        cache = {
            'levels': {r['masteryLevel']: {'powerBp': int(r['powerBp']),
                       'sensitiveBp': int(r['sensitiveBp'])} for r in rows('SkillMasteryRuleData')},
            'unlocks': [{'minPromotion': int(r['minPromotion']), 'slotCount': int(r['slotCount'])}
                        for r in rows('SkillSlotUnlockData') if r['enabled'] == 'true'],
            'system': {r['ruleId']: float(r['numberValue']) for r in rows('SkillSystemRuleData')
                       if r['enabled'] == 'true' and r['numberValue']},
            'power': {r['sourceKind'].upper() + ':' + r['sourceKey'].upper(): int(r['powerScore'])
                      for r in rows('SkillPowerScoreData') if r['enabled'] == 'true'},
            'runtime': {r['ruleId']: int(r['integerValue']) for r in rows('CombatRuntimeRuleData')
                        if r['valueType'] == 'INTEGER'},
            'definitions': definitions,
        }
        power = cache['levels']['10']['powerBp']
        self.assertEqual(power, 13600)
        def grown(value):
            return math.floor(value * power / 10000 + 0.5)
        cache['expected'] = {
            'shield': grown(definitions[ids[0]]['parameters']['v2']['ops'][0]['hpBp']),
            'heal': grown(definitions[ids[1]]['parameters']['v2']['ops'][0]['hpBp']),
            'pulse': grown(definitions[ids[2]]['parameters']['v2']['ops'][0]['actions'][0]['bp']),
        }
        h.lua.globals().snapshot_job_cache_json = json.dumps(cache)
        for name, methods in [
                ('SkillGrowthRuleCatalogLogic', None), ('SkillCatalogCodecLogic', None),
                ('SkillMasteryScalingLogic', None),
                ('CharacterDomainLogic', {'GetUnlockedSkillSlotCount'}),
                ('CharacterDataSupportLogic', {'BuildCombatSkillSlotContext', 'BuildCombatantSnapshotCore'}),
                ('CombatSkillCatalogLogic', {'BuildHeadlessEffect'}),
                ('HeadlessCombatLoadoutCatalogLogic', {'ApplyMasteryToResolution'}),
                ('CombatManaStateLogic', {'SecondsToTicks'}), ('SharedBossCombatPolicyLogic', None),
                ('MonsterSkillV2CombatLogic', {'Tick', 'ExecuteJob'})]:
            h.load_class(name, only=methods)
        h.lua.execute('''
            cache=_HttpService:JSONDecode(snapshot_job_cache_json)
            _SkillGrowthRuleCatalogLogic.IsReady=true
            _SkillGrowthRuleCatalogLogic.SystemRules=cache.system
            _SkillGrowthRuleCatalogLogic.SlotUnlocks=cache.unlocks
            _SkillGrowthRuleCatalogLogic.PowerScores=cache.power
            _SkillGrowthRuleCatalogLogic.MasteryLevels={}
            for level,row in pairs(cache.levels) do
                _SkillGrowthRuleCatalogLogic.MasteryLevels[tonumber(level)]=row
            end
            _CombatRuntimeCatalogLogic={GetInteger=function(self,key)
                assert(cache.runtime[key]~=nil,'unprovided runtime rule '..key)
                return cache.runtime[key] end}
            -- a68c9f651: owned slot reads resolve the same current definition as GetSkill.
            _SkillDefinitionCatalogLogic={GetSkill=function(self,id) return cache.definitions[id] end,
                GetOwnedSkill=function(self,id) return cache.definitions[id] end}
            -- No dedicated or inherited unique is selected in this scenario.
            _UniqueSkillEvolutionCatalogLogic={GetEquipped=function() return nil end}
            function snapshotFor(promotion,level)
                local character={characterId='C01',templateId='fixture',level=40,promotion=promotion,
                    injury={severity='NONE'},equipmentVersion=1,
                    skillSlots={slot1='skill_monster_boss_hidden_stumpy__sap_barrier',
                        slot3='skill_monster_boss_dimensional_forest',
                        slot5='skill_monster_boss_dimensional_ruins__death_pulse'},
                    skillSlotMetadata={slot1={masteryLevel=level},slot3={masteryLevel=level},
                        slot5={masteryLevel=level}}}
                local before=_HttpService:JSONEncode(character)
                local context=_CharacterDataSupportLogic:BuildCombatSkillSlotContext(character)
                local snapshot=_CharacterDataSupportLogic:BuildCombatantSnapshotCore(character,{},context,10000)
                assert(_HttpService:JSONEncode(character)==before)
                return snapshot
            end
            function resolveSnapshotSkill(snapshot,slot)
                local id=snapshot.skillSlots[slot]
                assert(id~='','locked/empty slot cannot be resolved')
                local definition=cache.definitions[id]
                local skill={id=id,grade=definition.grade,kind='ACTIVE',tags={'ORIGINAL'},
                    effect=_CombatSkillCatalogLogic:BuildHeadlessEffect(
                        {op='MONSTER_STRIKE',skillId=id,parameters=definition.parameters})}
                return _HeadlessCombatLoadoutCatalogLogic:ApplyMasteryToResolution(
                    snapshot,{skill=skill,source=slot}).skill
            end
            source={id='C01',team='PARTY',alive=true,hp=10000,maxHp=10000,monsterPassives={}}
            victim={id='M01',team='MONSTER',alive=true,hp=10000,maxHp=10000,monsterPassives={}}
            _CombatSkillPrimitiveLogic:Initialize(source)
            _CombatSkillPrimitiveLogic:Initialize(victim)
            delivered={}
            _CombatSkillPrimitiveLogic:RegisterDamageDispatchPort(function(actor,target,effect,units,
                    projectiles,cues,tick,rng,basisPoints)
                table.insert(delivered,{sourceId=actor.id,targetId=target.id,tick=tick,
                    coefficientBp=effect.coefficientBp,root=effect.rootActionId,
                    origin=_MasterDataValueLogic:CopyValue(effect.originSkill)})
                target.monsterHitSerial=(target.monsterHitSerial or 0)+1
            end)
        ''')

    def test_production_snapshot_masks_locked_slots_and_uses_equipped_mastery(self):
        self.h.lua.execute('''
            local locked=snapshotFor(0,99)
            assert(locked.activeSkillSlotCount==1 and #locked.generalSkillIds==1)
            assert(locked.skillSlots.slot3=='' and locked.skillSlots.slot5=='')
            assert(locked.skillMastery.slot3==1 and locked.skillMastery.slot5==1)
            assert(locked.skillMastery.slot1==cache.system.MASTERY_MAX_LEVEL)
            local open=snapshotFor(4,10)
            assert(open.activeSkillSlotCount==5 and #open.generalSkillIds==3)
            local before=_HttpService:JSONEncode(cache.definitions)
            assert(resolveSnapshotSkill(open,'slot1').effect.parameters.v2.ops[1].hpBp==cache.expected.shield)
            assert(resolveSnapshotSkill(open,'slot3').effect.parameters.v2.ops[1].hpBp==cache.expected.heal)
            assert(resolveSnapshotSkill(open,'slot5').effect.parameters.v2.ops[1].actions[1].bp==cache.expected.pulse)
            local neutral=snapshotFor(4,1)
            assert(resolveSnapshotSkill(neutral,'slot5').effect.parameters.v2.ops[1].actions[1].bp==
                cache.definitions[neutral.skillSlots.slot5].parameters.v2.ops[1].actions[1].bp)
            assert(_HttpService:JSONEncode(cache.definitions)==before)
        ''')

    def test_real_tick_execute_job_keeps_scaled_value_and_original_metadata_once(self):
        self.h.lua.execute('''
            local skill=resolveSnapshotSkill(snapshotFor(4,10),'slot5')
            local rule=skill.effect.parameters.v2
            local pulse=rule.ops[1]
            source.resolvingSkill=skill
            local context={source=source,units={source,victim},cues={},tick=10,rng={},
                id=skill.id,root='C01:cast-original',rule=rule,skill=skill}
            _MonsterSkillV2EffectLogic:ApplyPulse(context,victim,pulse)
            assert(#source.v2Jobs==pulse.count and pulse.count==3)
            local step=cache.runtime.STEP_MS
            assert(step==50)
            local intervalTicks=_CombatTimingPolicyLogic:SecondsToTicks(pulse.interval)
            local firstTick=10+intervalTicks
            local lastTick=10+pulse.count*intervalTicks
            for index,job in ipairs(source.v2Jobs) do
                assert(job.tick==10+index*intervalTicks and job.op.actions[1].bp==cache.expected.pulse)
                assert(job.op~=pulse and job.rule~=rule and job.op.actions~=pulse.actions)
                assert(job.skill.id==skill.id and job.skill.tags[1]=='ORIGINAL')
            end
            -- A later action and changes to the caller's effect graph must not contaminate reservations.
            pulse.actions[1].bp=1
            skill.tags[1]='MUTATED'
            source.resolvingSkill={id='later-action',tags={'LATER'}}
            local units={source,victim}
            _MonsterSkillV2CombatLogic:Tick(units,{}, {},firstTick-1,{})
            assert(#delivered==0 and #source.v2Jobs==3)
            for index=1,3 do
                local tick=10+index*intervalTicks
                _MonsterSkillV2CombatLogic:Tick(units,{}, {},tick,{})
                assert(#delivered==index and #source.v2Jobs==3-index)
                local hit=delivered[index]
                assert(hit.coefficientBp==cache.expected.pulse and hit.tick==tick)
                assert(hit.sourceId=='C01' and hit.targetId=='M01')
                assert(hit.root=='C01:cast-original')
                assert(hit.origin.id==context.id and hit.origin.tags[1]=='ORIGINAL')
                _MonsterSkillV2CombatLogic:Tick(units,{}, {},tick,{})
                assert(#delivered==index)
            end
            _MonsterSkillV2CombatLogic:Tick(units,{}, {},lastTick+1,{})
            assert(#delivered==3 and #source.v2Jobs==0)
            assert(victim.hp==10000) -- Final damage application is explicitly an observation port.
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
