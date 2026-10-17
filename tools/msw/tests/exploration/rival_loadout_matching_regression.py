"""Current CSV + production mLua: exact AI budgets, promotion slots and foreign DB matching."""
import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from tools.msw.balance.power_host import PowerHost
from tools.msw.balance.power_simulator import base_build


class RivalLoadoutMatchingTests(unittest.TestCase):
    def setUp(self):
        self.h = PowerHost(ROOT, gates={})

    def tearDown(self):
        self.h.verify()

    def reference(self, promotion=0, level=5, stat=10):
        result = []
        for index in range(3):
            build = base_build('magic' if index == 2 else 'physical', stat)
            build['character'].update(level=level + index, promotion=promotion)
            result.append(self.h.snapshot(build))
        return result

    def generate(self, reference, target, seed=77):
        return self.h.plain(self.h.call('RivalSquadGenerationLogic', 'BuildSquad', reference, target, seed, 'fixture:ai'))

    def test_exact_components_levels_promotions_and_legal_slots(self):
        for promotion in range(5):
            reference = self.reference(promotion, 40, 100)
            before = copy.deepcopy(reference)
            for target in (1248, 1755, 2280, 3620, 4790, 6330, 7370):
                with self.subTest(promotion=promotion, target=target):
                    result = self.generate(reference, target)
                    self.assertTrue(result['ok'], result)
                    self.assertEqual(result['power'], target)
                    total = 0
                    for index, snapshot in enumerate(result['combatants']):
                        self.assertEqual(snapshot['level'], reference[index]['level'])
                        self.assertEqual(snapshot['promotion'], promotion)
                        breakdown = snapshot['matchingPowerBreakdown']
                        actual = sum(breakdown[key] for key in ('statScore', 'slotSkillScore', 'uniqueSkillScore', 'equipmentScore'))
                        self.assertEqual(actual, snapshot['power'])
                        self.assertEqual(self.h.call('SkillGrowthRuleCatalogLogic', 'ComputeStatPowerScore',
                                                     self.h.table(snapshot['baseStats'])), breakdown['statScore'])
                        total += actual
                        limit = self.h.call('CharacterDomainLogic', 'GetUnlockedSkillSlotCount', promotion)
                        equipped = [(key, value) for key, value in snapshot['skillSlots'].items() if value]
                        self.assertLessEqual(len(equipped), limit)
                        self.assertTrue(all(int(key[4:]) <= limit for key, _ in equipped))
                        self.assertEqual(len(set(value for _, value in equipped)), len(equipped))
                        char = dict(stats=snapshot['baseStats'], promotion=promotion,
                                    equipmentBonuses=snapshot['equipmentBonuses'], skillSlots={})
                        for key, skill in sorted(equipped):
                            allowed = self.h.call('SkillLoadoutPolicyLogic', 'CanPlaceSkill', char, skill, key, None)
                            self.assertTrue(allowed.ok, self.h.plain(allowed))
                            char['skillSlots'][key] = skill
                        for item in snapshot.get('generatedEquipment', []):
                            real = self.h.call('EquipmentCatalogLogic', 'BuildInventoryItem', 'verify', item['templateId'], True)
                            self.assertEqual(real.powerScore, item['powerScore'])
                    self.assertEqual(total, target)
            self.assertEqual(reference, before)

    def test_compact_ai_roundtrip_preserves_combat_and_power(self):
        reference = self.reference(3)
        for snapshot in reference:
            # Generated AI mirrors the reference's slot-skill share; give it one so skills are compacted too.
            snapshot['matchingPowerBreakdown']['slotSkillScore'] = 400
        full = self.generate(reference, 4790)
        packed = self.h.plain(self.h.call('RivalSquadGenerationLogic', 'CompactRoster', full['combatants']))
        self.assertLess(len(json.dumps(packed)), len(json.dumps(full['combatants'])) / 2)
        for source, compact in zip(full['combatants'], packed):
            expanded = self.h.plain(self.h.call('RivalSquadGenerationLogic', 'ExpandMember', compact))
            for field in ('power', 'level', 'promotion', 'stats', 'maxHp', 'attack', 'magic', 'skillSlots', 'uniqueSkillId'):
                self.assertEqual(expanded[field], source[field], field)

    def test_mutation_boost_uses_finalized_matching_power_for_ai_and_public_rosters(self):
        generated = self.generate(self.reference(3, 40, 100), 6330)
        build = base_build('physical', 100)
        build['character']['injury'] = {'severity': 'LIGHT'}
        build['character']['runLockId'] = 'mutation-power-fixture'
        build['character']['personalityTag'] = 'RESOLUTE'
        build['character']['skillSlots']['slot1'] = 'skill_monster_mon_forest_curse_eye'
        injured = self.h.snapshot(build)
        # 2026-10-17: a light injury only caps in-dungeon healing; it no longer lowers stats or power.
        self.assertEqual(injured['power'], injured['uninjuredPower'])
        for roster in (generated['combatants'], [copy.deepcopy(injured) for _ in range(3)]):
            baseline = sum(member['power'] for member in roster)
            public = self.h.plain(self.h.call('AsyncSnapshotLogic', 'Publish',
                dict(publicOwnerId='OTHER', combatants=roster, power=baseline), 1000, 10000, 1))
            for source in (roster, public['combatants'], json.loads(json.dumps(public))['combatants']):
                with self.subTest(baseline=baseline, public='slotId' in source[0] and 'characterId' not in source[0]):
                    before = copy.deepcopy(source)
                    boosted = self.h.plain(self.h.call('AsyncSnapshotLogic', 'ScaleCombatantsByPowerPercent', source, 125))
                    expected = (baseline * 125 + 50) // 100
                    self.assertEqual(boosted['originalPower'], baseline)
                    self.assertEqual(boosted['targetPower'], expected)
                    self.assertEqual(sum(x['power'] for x in boosted['combatants']), expected)
                    for original, scaled in zip(source, boosted['combatants']):
                        self.assertEqual(self.h.call('AsyncSnapshotLogic', 'ComputeCombatantMatchingPower', scaled), scaled['power'])
                        for field in ('level', 'promotion', 'skillSlots', 'equipmentBonuses',
                                      'matchingPowerBreakdown', 'currentHpBp'):
                            self.assertEqual(scaled.get(field), original.get(field), field)
                    self.assertEqual(source, before)
                    restored = json.loads(json.dumps(boosted['combatants']))
                    unchanged = self.h.plain(self.h.call('AsyncSnapshotLogic', 'ScaleCombatantsByPowerPercent', restored, 100))
                    self.assertEqual(unchanged['combatants'], restored)
                    self.assertEqual(unchanged['targetPower'], expected)

    def test_matching_power_keeps_legacy_catalog_units_separate_and_zero_injury_power(self):
        legacy = dict(power=17, schemaVersion=2, stats=dict.fromkeys(('str', 'agi', 'int', 'vit', 'sense', 'luck'), 4),
                      equipmentBonuses=dict(powerScore=0), uniqueSkillId='')
        self.assertEqual(self.h.call('AsyncSnapshotLogic', 'ComputeCombatantMatchingPower', legacy), 208)
        build = base_build('physical', 100)
        build['character']['injury'] = {'severity': 'HEAVY'}
        injured = self.h.snapshot(build)
        self.assertEqual(injured['power'], 0)
        self.assertEqual(self.h.call('AsyncSnapshotLogic', 'ComputeCombatantMatchingPower', injured), 0)
        public = self.h.plain(self.h.call('AsyncSnapshotLogic', 'ProjectPublicCombatant', injured, 1))
        self.assertEqual(public['matchingPowerBreakdown'], injured['matchingPowerBreakdown'])
        self.assertEqual(self.h.call('AsyncSnapshotLogic', 'ComputeCombatantMatchingPower', public), 0)
        public['matchingPowerBreakdown']['statScore'] = -1
        self.assertNotEqual(injured['matchingPowerBreakdown']['statScore'], -1)

    def test_frozen_equipment_and_component_scores_ignore_later_catalog_rebalance(self):
        full=self.generate(self.reference(3),6330)
        packed=self.h.plain(self.h.call('RivalSquadGenerationLogic','CompactRoster',full['combatants']))
        self.h.lua.globals()._EquipmentCatalogLogic.BuildInventoryItem=lambda *_:None
        scoring=self.h.lua.globals()._SkillGrowthRuleCatalogLogic
        scoring.GetPowerScore=lambda *_:9990
        for source,compact in zip(full['combatants'],packed):
            expanded=self.h.plain(self.h.call('RivalSquadGenerationLogic','ExpandMember',compact))
            for field in ('power','equipmentBonuses','matchingPowerBreakdown','maxHp','attack','magic'):
                self.assertEqual(expanded[field],source[field],field)

    def test_invalid_public_roster_falls_back_and_header_does_not_override_member_sum(self):
        reference=self.reference(2)
        squad=self.generate(reference,1712)
        candidate=self.h.plain(self.h.call('AsyncSnapshotLogic','Publish',
            dict(publicOwnerId='OTHER',combatants=squad['combatants'],power=1712),1000,10000,1))
        request=dict(ownerId='SELF',nowUtcMs=1001,snapshots=[candidate])
        candidate['combatants'][0]['stats']={}
        self.assertIsNone(self.h.call('DungeonRivalMatchingLogic','PickUser',request,1600,{}))
        candidate['combatants']=copy.deepcopy(squad['combatants'])
        candidate['power']=999999
        result=self.h.plain(self.h.call('DungeonRivalMatchingLogic','BuildMatch',dict(request,
                            reference=reference,recommendedPower=1600,rivalCount=3,seed=7)))
        self.assertTrue(result['ok'])
        selected=[p for p in result['parties'] if p['sourceKind']=='USER_SNAPSHOT']
        self.assertEqual(len(selected),1)
        self.assertEqual(selected[0]['power'],1712)

    def test_public_projection_preserves_equipped_exploration_effects(self):
        source=self.generate(self.reference(2),3620)
        source['combatants'][0]['explorationModifiers']={'PARTY_SPEED_PP':{'total':12,'enabled':False,
            'effects':[{'op':'PARTY_SPEED_PP','value_pp':12}]}}
        published=self.h.plain(self.h.call('AsyncSnapshotLogic','Publish',
            dict(publicOwnerId='OTHER',combatants=source['combatants'],power=3620),1000,10000,1))
        self.assertEqual(published['combatants'][0]['explorationModifiers'],source['combatants'][0]['explorationModifiers'])
        self.assertNotIn('characterId',published['combatants'][0])

    def test_public_rivals_receive_local_hp_ids_only_in_detached_run_parties(self):
        reference = self.reference(2)
        for index, snapshot in enumerate(reference):
            snapshot['characterId'] = 'player:' + str(index)
        candidates = []
        for index, target in enumerate((1712, 1872)):
            generated = self.generate(reference, target, 77 + index)
            candidates.append(self.h.plain(self.h.call('AsyncSnapshotLogic', 'Publish',
                dict(publicOwnerId='OTHER:' + str(index), combatants=generated['combatants'], power=target),
                1000, 10000, 1)))
        match = self.h.plain(self.h.call('DungeonRivalMatchingLogic', 'BuildMatch', dict(
            reference=reference, recommendedPower=1600, rivalCount=7, snapshots=candidates,
            ownerId='SELF', nowUtcMs=1001, seed=77)))
        self.assertEqual(match['userCount'], 2)
        before = copy.deepcopy(match)
        starts = ['N' + str(index) for index in range(8)]
        built = self.h.plain(self.h.call('ManualExplorationRunDomainLogic', 'SupportBuildRunParties',
            77, reference, match['parties'], starts, 8))
        self.assertTrue(built['ok'], built)
        again = self.h.plain(self.h.call('ManualExplorationRunDomainLogic', 'SupportBuildRunParties',
            77, reference, json.loads(json.dumps(match))['parties'], starts, 8))
        self.assertEqual(again, built)
        ids = []
        for index, party_id in enumerate(built['built']['partyOrder'][1:]):
            party = self.h.table(built['built']['parties'][party_id])
            original_ids = [x['characterId'] for x in self.h.plain(party.snapshots)]
            if party.sourceKind != 'USER_SNAPSHOT':
                self.assertEqual(original_ids, [x['characterId'] for x in match['parties'][index]['combatants']])
            ids.extend(original_ids)
            damaged = self.h.call('ExplorationPartyHpDomainLogic', 'ApplyPartyHpDeltaBp', party, -2500)
            self.assertTrue(damaged.ok, self.h.plain(damaged))
            prepared = self.h.call('ExplorationPartyHpDomainLogic', 'BuildCombatSnapshots', party, None)
            self.assertTrue(prepared.ok, self.h.plain(prepared))
            prepared_plain = self.h.plain(prepared)
            self.assertEqual([x['characterId'] for x in prepared_plain['snapshots']], original_ids)
            self.assertTrue(all(x['currentHpBp'] == 7500 for x in prepared_plain['snapshots']))
            result = dict(partyStates=[dict(characterId=id_, hpBp=5000) for id_ in original_ids])
            applied = self.h.call('ExplorationPartyHpDomainLogic', 'ApplyBattleResult', party, result, prepared)
            self.assertTrue(applied.ok, self.h.plain(applied))
            self.assertTrue(all(party.memberHpBp[id_] == 5000 for id_ in original_ids))
        self.assertEqual(len(ids), len(set(ids)))
        self.assertFalse(set(ids) & {x['characterId'] for x in reference})
        self.assertEqual(match, before)
        self.assertTrue(all('characterId' not in x for row in candidates for x in row['combatants']))
        for party_id in built['built']['partyOrder'][1:]:
            party = built['built']['parties'][party_id]
            if party['sourceKind'] == 'USER_SNAPSHOT':
                republished = self.h.plain(self.h.call('AsyncSnapshotLogic', 'Publish',
                    dict(publicOwnerId=party['publicOwnerId'], combatants=party['snapshots'], power=1600),
                    1000, 10000, 1))
                self.assertTrue(all('characterId' not in x for x in republished['combatants']))

    def test_run_party_identity_binding_keeps_player_id_validation(self):
        reference = self.reference(2)
        duplicated = self.h.plain(self.h.call('ManualExplorationRunDomainLogic', 'SupportBuildRunParties',
            77, reference, [], ['N1'], 1))
        self.assertEqual(duplicated, dict(ok=False, code='MEMBER_HP_CHARACTER_ID_DUPLICATE'))
        reference[0].pop('characterId')
        result = self.h.plain(self.h.call('ManualExplorationRunDomainLogic', 'SupportBuildRunParties',
            77, reference, [], ['N1'], 1))
        self.assertEqual(result, dict(ok=False, code='MEMBER_HP_CHARACTER_ID_MISSING'))

    def test_public_projection_preserves_finalized_passives_and_personality_in_combat(self):
        build=base_build('physical',100)
        build['character']['personalityTag']='RESOLUTE'
        build['character']['skillSlots']['slot1']='skill_monster_mon_forest_curse_eye'
        build['character']['uniqueSkillId']='unique_v2_bulwark'
        source=self.h.snapshot(build)
        self.assertTrue(source['modifiers']['monsterPassives'])
        self.assertGreater(source['modifiers']['damageReductionBp'],0)
        published=self.h.plain(self.h.call('AsyncSnapshotLogic','ProjectPublicCombatant',source,1))
        for field in ('modifiers','personalityTag','personalityApplied','physicalReductionBp','magicReductionBp'):
            self.assertEqual(published.get(field),source[field],field)
        def derived(snapshot):
            return self.h.plain(self.h.call('HeadlessCombatUnitTargetLogic','BuildPartyUnitDerivedCombatStats',
                snapshot,snapshot['stats'],snapshot['equipmentBonuses'],{},1,10000,1,0,0,8000,1,15000))
        self.assertEqual(derived(published),derived(source))
        self.assertEqual(published['power'],source['power'])
        self.assertNotIn('characterId',published)
        restored=json.loads(json.dumps(published))
        self.assertEqual(derived(restored),derived(source))
        self.assertEqual(restored['modifiers']['monsterPassives'],source['modifiers']['monsterPassives'])
        optional=copy.deepcopy(source)
        optional.pop('criticalBp',None)
        projected=self.h.plain(self.h.call('AsyncSnapshotLogic','ProjectPublicCombatant',optional,1))
        self.assertNotIn('criticalBp',projected)
        optional.update(criticalBp=0,criticalDamageBp=0,dodgeBp=0,statusReductionBp=0)
        projected=self.h.plain(self.h.call('AsyncSnapshotLogic','ProjectPublicCombatant',optional,1))
        for field in ('criticalBp','criticalDamageBp','dodgeBp','statusReductionBp'):
            self.assertEqual(projected[field],0)
        self.assertEqual(derived(projected),derived(optional))
        published['modifiers']['damageReductionBp']=9999
        self.assertNotEqual(source['modifiers']['damageReductionBp'],9999)

    def test_real_rival_battle_preserves_character_loadout_and_can_cast_unique(self):
        build=base_build('physical',100)
        build['character']['personalityTag']='KEEN'
        build['character']['skillSlots']['slot1']='skill_monster_mon_forest_curse_eye'
        active=next(r['skillId'] for r in self.h.rows('MonsterSkillData')
                    if r['kind']=='ACTIVE' and r['grade']=='COMMON' and r['acquisitionEnabled']=='true')
        build['character']['skillSlots']['slot2']=active
        build['character']['skillSlotMetadata']={'slot2':{'masteryLevel':3}}
        source=self.h.snapshot(build)
        source['currentHpBp']=5000
        enemy=self.h.plain(self.h.call('AsyncSnapshotLogic','ProjectPublicCombatant',source,1))
        encounter=self.h.plain(self.h.call('ManualExplorationEncounterDomainLogic','BuildRivalCombatEncounter',[enemy]))
        context=self.h.call('HeadlessCombatLogic','InitializeBattleState',[source],encounter,77)
        self.assertFalse(context.invalid)
        units=self.h.plain(context.units)
        party=next(u for u in units if u['team']=='PARTY')
        rival=next(u for u in units if u['team']=='MONSTER')
        self.assertTrue(rival.get('isRivalCharacter'))
        for field in ('maxHp','hp','attack','magic','defense','resist','criticalBp','criticalDamageBp',
                      'modifiers','skills','uniqueSkillId','uniqueSkillLevel','skillMastery','maxMp'):
            self.assertEqual(rival[field],party[field],field)
        g=self.h.lua.globals()
        g.fixtureRivalBattle=context
        self.h.lua.execute('''
            local rival=fixtureRivalBattle.units[2]
            assert(rival.evolution~=nil and rival.maxMp>0)
            rival.mp=rival.maxMp
            for _,skill in ipairs(rival.skills) do rival.cooldownUntil[skill.id]=99999 end
            local ctx=_HeadlessCombatActionLogic:StepUnitsCreateContext(fixtureRivalBattle.units,{}, {},1,
                {state=77,drawIndex=0},{})
            _HeadlessCombatActionLogic:StepUnitsBindStateHelpers(ctx)
            _HeadlessCombatActionLogic:StepUnitsBindSelectionHelpers(ctx)
            assert(_PlacementCombatManaLogic:TryCast(ctx,rival)==true)
            assert(rival.manaSkillCasts==1 and rival.mp==0)
            assert(rival.hp>rival.maxHp/2)
            local ownedCue=false
            for _,cue in ipairs(ctx.cues) do if cue.sourceId==rival.id then ownedCue=true end end
            assert(ownedCue)
        ''')
        healer=copy.deepcopy(source)
        healer['attack']=1
        healer['magic']=1
        healer['skillSlots']['slot2']=''
        healer['generalSkillIds']=[skill for skill in healer['generalSkillIds'] if skill!=active]
        healingEncounter=self.h.call('ManualExplorationEncounterDomainLogic','BuildRivalCombatEncounter',[healer])
        result=self.h.plain(self.h.call('HeadlessCombatLogic','RunBattle',[healer],healingEncounter,77))
        self.assertTrue(any(cue.get('type')=='MANA_SKILL' and cue.get('unitId')=='M01'
                            for cue in result['cues']))
        legacy=self.h.call('HeadlessCombatLogic','InitializeBattleState',[source],
                          {'kind':'RIVAL','monsters':[{'id':'M01','maxHp':1000,'attack':1}]},77)
        self.assertIsNone(legacy.units[2].isRivalCharacter)
        self.assertEqual(legacy.units[2].maxMp,0)

    def test_rival_ambush_is_additive_and_does_not_mutate_the_frozen_snapshot(self):
        source=self.h.snapshot(base_build('physical',100))
        source['modifiers']['firstStrikeDamageBp']=500
        source['rivalAmbushBonusBp']=1000
        prior=copy.deepcopy(source)
        encounter=self.h.call('ManualExplorationEncounterDomainLogic','BuildRivalCombatEncounter',[source])
        context=self.h.call('HeadlessCombatLogic','InitializeBattleState',[source],encounter,77)
        self.assertEqual(context.units[2].modifiers.firstStrikeDamageBp,1500)
        self.assertEqual(source,prior)

    def test_passive_only_modern_roster_does_not_gain_an_unowned_role_skill(self):
        build=base_build('physical',100)
        build['character']['uniqueSkillId']='unique_v2_bulwark_s1'
        build['character']['uniqueSkillLevel']=1
        build['character']['skillSlots']['slot1']='skill_monster_mon_forest_curse_eye'
        source=self.h.snapshot(build)
        encounter=self.h.call('ManualExplorationEncounterDomainLogic','BuildRivalCombatEncounter',[source])
        battle=self.h.call('HeadlessCombatLogic','InitializeBattleState',[source],encounter,77)
        for unit in (battle.units[1],battle.units[2]):
            self.assertEqual(len(unit.skills),0)
            self.assertIsNone(unit.skill)
            self.assertTrue(unit.uniquePassive)
            self.assertEqual(unit.maxMp,0)
            self.assertTrue(unit.monsterPassives)
        result=self.h.plain(self.h.call('HeadlessCombatLogic','RunBattle',[source],encounter,77))
        self.assertEqual(result['simRuleVersion'],'placement-hex-56-rival-loadout-v13')
        windups=[cue for cue in result['cues'] if cue.get('type')=='WINDUP']
        self.assertTrue(windups)
        self.assertTrue(all(cue['skillId']=='BASIC_ATTACK' for cue in windups))
        legacy=self.h.call('HeadlessCombatLoadoutCatalogLogic','ResolvePartySkillLoadout',
                           {'stats':source['stats']},1,1)
        self.assertEqual(legacy.sources[1],'MASTER_ROLE_FALLBACK')
        self.assertEqual(len(legacy.skills),1)

    def test_passive_unique_keeps_equipped_active_mana_on_both_sides(self):
        build=base_build('physical',100)
        build['character']['uniqueSkillId']='unique_v2_bulwark_s1'
        active=next(r['skillId'] for r in self.h.rows('MonsterSkillData')
                    if r['kind']=='ACTIVE' and r['grade']=='COMMON' and r['acquisitionEnabled']=='true')
        build['character']['skillSlots']['slot1']=active
        source=self.h.snapshot(build)
        encounter=self.h.call('ManualExplorationEncounterDomainLogic','BuildRivalCombatEncounter',[source])
        battle=self.h.call('HeadlessCombatLogic','InitializeBattleState',[source],encounter,77)
        for unit in (battle.units[1],battle.units[2]):
            self.assertTrue(unit.uniquePassive)
            self.assertTrue(unit.monsterManaSkills)
            self.assertGreater(unit.maxMp,0)
            self.assertEqual(unit.skills[1].id,active)
            self.h.call('CombatManaStateLogic','Gain',unit,1,{},1)
            self.assertEqual(unit.mp,1)
            self.h.call('CombatManaStateLogic','TickNaturalRecovery',unit,{},21)
            self.assertGreater(unit.mp,1)
        g=self.h.lua.globals()
        g.fixtureActiveBattle=battle
        g.fixtureActiveId=active
        self.h.lua.execute('''
            local units=fixtureActiveBattle.units
            for index,unit in ipairs(units) do
                unit.cell=index==1 and 19 or 20
                local point=_PlacementCombatGridLogic:Cell(unit.cell)
                unit.gridQ,unit.gridR=point.q,point.r
            end
            local rival=units[2]
            rival.mp=rival.maxMp
            local cues={}
            _HeadlessCombatActionLogic:StepUnits({rival},units,{},cues,1,{state=77,drawIndex=0},{})
            assert(rival.pendingSkill~=nil and rival.pendingSkill.id==fixtureActiveId)
            assert(rival.mp==0)
        ''')

    def test_two_foreign_user_slots_only_and_dungeon_anchoring(self):
        reference = self.reference(2)
        candidates = []
        for owner, target in [('SELF', 1712), ('OTHER_A', 1713), ('OTHER_B', 1873), ('OTHER_C', 1552)]:
            generated = self.generate(reference, target)
            published = self.h.plain(self.h.call('AsyncSnapshotLogic', 'Publish',
                dict(publicOwnerId=owner, combatants=generated['combatants'], power=target), 1000, 10000, 1))
            candidates.append(published)
        request = dict(reference=reference, recommendedPower=1600, playerPower=99999, rivalCount=7,
                       seed=9, ownerId='SELF', nowUtcMs=1001, snapshots=candidates)
        result = self.h.plain(self.h.call('DungeonRivalMatchingLogic', 'BuildMatch', request))
        self.assertTrue(result['ok'])
        self.assertEqual(result['userCount'], 2)
        self.assertEqual([party['power'] for party in result['parties']], [1552, 1713, 1552, 1873, 1552, 1712, 1552])
        users = [party for party in result['parties'] if party['sourceKind'] == 'USER_SNAPSHOT']
        self.assertEqual({party['publicOwnerId'] for party in users}, {'OTHER_A', 'OTHER_B'})
        baseline = copy.deepcopy(request)
        baseline['playerPower'] = 1
        self.assertEqual([party['power'] for party in self.h.plain(self.h.call('DungeonRivalMatchingLogic', 'BuildMatch', baseline))['parties']],
                         [party['power'] for party in result['parties']])
        request['snapshots'] = [candidates[0]]
        fallback = self.h.plain(self.h.call('DungeonRivalMatchingLogic', 'BuildMatch', request))
        self.assertEqual(fallback['userCount'], 0)
        self.assertTrue(all(p['sourceKind'] == 'GENERATED' for p in fallback['parties']))

    def test_tolerance_ownership_and_owner_deduplication(self):
        reference = self.reference()
        def candidate(owner, power):
            squad = self.generate(reference, power)
            return self.h.plain(self.h.call('AsyncSnapshotLogic', 'Publish',
                dict(publicOwnerId=owner, combatants=squad['combatants'], power=power), 1000, 10000, 1))
        request = dict(ownerId='SELF', snapshots=[candidate('SELF',1600), candidate('A',1633)], nowUtcMs=1001)
        self.assertIsNone(self.h.call('DungeonRivalMatchingLogic', 'PickUser', request, 1600, {}))
        request['snapshots'].append(candidate('A',1632))
        self.assertEqual(self.h.call('DungeonRivalMatchingLogic', 'PickUser', request,1600,{}).publicOwnerId,'A')
        self.assertIsNone(self.h.call('DungeonRivalMatchingLogic', 'PickUser', request,1600,{'A':True}))
        self.assertIsNone(self.h.call('DungeonRivalMatchingLogic', 'PickUser', dict(request,ownerId=''),1600,{}))

    def test_grade_averages_use_current_dungeon_csv(self):
        dungeons = self.h.table([dict(grade=r['grade'], recommendedPower=int(r['recommendedPower']))
            for r in self.h.rows('DungeonCatalogData') if r['enabled'] == 'true'])
        self.h.lua.globals()._DungeonCatalogLogic = self.h.table({'GetDungeons': lambda *_: dungeons})
        for grade, expected in [('LOWER',2260),('INTERMEDIATE',3620),('UPPER',4870),('HIGHEST',6330)]:
            # Expected is independently derived from the current operator table.
            rows = [r for r in self.h.rows('DungeonCatalogData') if r['grade'] == grade and r['enabled'] == 'true']
            expected = int(sum(int(r['recommendedPower']) for r in rows) / len(rows) + .5)
            self.assertEqual(self.h.call('LeagueRivalRosterLogic','GradeAnchor',grade), expected)

    def test_dungeon_query_reserves_both_bands_in_a_large_maker_pool(self):
        storage=self.h.lua.globals()._SharedEndgameStorageLogic
        self.h.lua.execute('_SharedEndgameStorageLogic.IsDurableRelease=function() return false end')
        def row(owner,power,key):
            return dict(snapshotId=key,publicOwnerId=owner,power=power,version=1,expiresAtUtcMs=10000)
        rows={str(i):row('NOISE_'+str(i),3000+i,str(i)) for i in range(100)}
        rows.update(similar=row('A',1712,'similar'),high=row('B',1872,'high'),own=row('SELF',1600,'own'),
                    expired=dict(row('EXPIRED',1600,'expired'),expiresAtUtcMs=1000),malformed={'power':1600})
        rows['bad_version']=dict(row('BAD',1600,'bad_version'),version='oops')
        storage.MakerSnapshots=self.h.table(rows)
        result=self.h.plain(self.h.call('SharedEndgameStorageLogic','QueryDungeonSnapshots',1001,'SELF',1600))
        self.assertTrue(result['ok'])
        self.assertEqual([r['snapshotId'] for r in result['snapshots']],['similar','high'])
        self.assertEqual(self.h.plain(self.h.call('SharedEndgameStorageLogic','QueryDungeonSnapshots',1001,'',1600))['snapshots'],{})

    def test_dungeon_durable_query_uses_tight_ranges_one_batch_and_bounded_keys(self):
        self.h.lua.globals()._SharedEndgameStorageLogic
        self.h.lua.execute('''
            _SharedEndgameStorageLogic.IsDurableRelease=function() return true end
            SortDirection={Ascending=1}
            fixtureRanges={};fixtureBatches=0;fixtureKeys={}
            _EndgameSnapshotStorageLogic={
                GetPowerIndex=function() return {GetSortedAndWait=function(_,direction,low,high)
                    table.insert(fixtureRanges,{low,high})
                    local items={}
                    if low>1800 then for i=1,30 do table.insert(items,{KeyInfo={Key='high:'..i}}) end end
                    return 0,{IsLastPage=true,GetCurrentPageDatas=function() return items end}
                end} end,
                GetSnapshotStorage=function() return {BatchGetAndWait=function(_,keys)
                    fixtureBatches=fixtureBatches+1;fixtureKeys=keys
                    local items={}
                    for i,key in ipairs(keys) do
                        local raw=i==1 and 'malformed' or _HttpService:JSONEncode({snapshotId=key,
                            publicOwnerId='OTHER:'..i,power=1872,version=1,expiresAtUtcMs=10000})
                        table.insert(items,{KeyInfo={Key=key},Value=raw})
                    end
                    return 0,{IsLastPage=true,GetCurrentPageDatas=function() return items end}
                end} end}
            _DataStorageService={GetGlobalDataStorage=function(_,name)
                return _EndgameSnapshotStorageLogic:GetSnapshotStorage(name)
            end}
        ''')
        result=self.h.plain(self.h.call('SharedEndgameStorageLogic','QueryDungeonSnapshots',1001,'SELF',1600))
        self.assertTrue(result['ok'],result)
        self.assertEqual(self.h.plain(self.h.lua.globals().fixtureRanges),[[1678,1746],[1835,1909]])
        self.assertEqual(self.h.lua.globals().fixtureBatches,1)
        self.assertEqual(len(self.h.plain(self.h.lua.globals().fixtureKeys)),10)
        self.assertEqual(len(result['snapshots']),9)


if __name__ == '__main__':
    unittest.main(verbosity=2)
