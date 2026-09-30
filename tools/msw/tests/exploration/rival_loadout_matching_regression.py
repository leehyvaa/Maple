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
                        self.assertEqual(sum(snapshot['baseStats'].values()) * 10, breakdown['statScore'])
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
        full = self.generate(self.reference(3), 4790)
        packed = self.h.plain(self.h.call('RivalSquadGenerationLogic', 'CompactRoster', full['combatants']))
        self.assertLess(len(json.dumps(packed)), len(json.dumps(full['combatants'])) / 2)
        for source, compact in zip(full['combatants'], packed):
            expanded = self.h.plain(self.h.call('RivalSquadGenerationLogic', 'ExpandMember', compact))
            for field in ('power', 'level', 'promotion', 'stats', 'maxHp', 'attack', 'magic', 'skillSlots', 'uniqueSkillId'):
                self.assertEqual(expanded[field], source[field], field)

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
        squad=self.generate(reference,1600)
        candidate=self.h.plain(self.h.call('AsyncSnapshotLogic','Publish',
            dict(publicOwnerId='OTHER',combatants=squad['combatants'],power=1600),1000,10000,1))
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
        self.assertEqual(selected[0]['power'],1600)

    def test_public_projection_preserves_equipped_exploration_effects(self):
        source=self.generate(self.reference(2),3620)
        source['combatants'][0]['explorationModifiers']={'PARTY_SPEED_PP':{'total':12,'enabled':False,
            'effects':[{'op':'PARTY_SPEED_PP','value_pp':12}]}}
        published=self.h.plain(self.h.call('AsyncSnapshotLogic','Publish',
            dict(publicOwnerId='OTHER',combatants=source['combatants'],power=3620),1000,10000,1))
        self.assertEqual(published['combatants'][0]['explorationModifiers'],source['combatants'][0]['explorationModifiers'])
        self.assertNotIn('characterId',published['combatants'][0])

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

    def test_two_foreign_user_slots_only_and_dungeon_anchoring(self):
        reference = self.reference(2)
        candidates = []
        for owner, target in [('SELF', 1600), ('OTHER_A', 1601), ('OTHER_B', 1762), ('OTHER_C', 1440)]:
            generated = self.generate(reference, target)
            published = self.h.plain(self.h.call('AsyncSnapshotLogic', 'Publish',
                dict(publicOwnerId=owner, combatants=generated['combatants'], power=target), 1000, 10000, 1))
            candidates.append(published)
        request = dict(reference=reference, recommendedPower=1600, playerPower=99999, rivalCount=7,
                       seed=9, ownerId='SELF', nowUtcMs=1001, snapshots=candidates)
        result = self.h.plain(self.h.call('DungeonRivalMatchingLogic', 'BuildMatch', request))
        self.assertTrue(result['ok'])
        self.assertEqual(result['userCount'], 2)
        self.assertEqual([party['power'] for party in result['parties']], [1440, 1601, 1440, 1762, 1440, 1600, 1440])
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
        rows.update(similar=row('A',1600,'similar'),high=row('B',1760,'high'),own=row('SELF',1600,'own'),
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
                    if low>1600 then for i=1,30 do table.insert(items,{KeyInfo={Key='high:'..i}}) end end
                    return 0,{IsLastPage=true,GetCurrentPageDatas=function() return items end}
                end} end,
                GetSnapshotStorage=function() return {BatchGetAndWait=function(_,keys)
                    fixtureBatches=fixtureBatches+1;fixtureKeys=keys
                    local items={}
                    for i,key in ipairs(keys) do
                        local raw=i==1 and 'malformed' or _HttpService:JSONEncode({snapshotId=key,
                            publicOwnerId='OTHER:'..i,power=1760,version=1,expiresAtUtcMs=10000})
                        table.insert(items,{KeyInfo={Key=key},Value=raw})
                    end
                    return 0,{IsLastPage=true,GetCurrentPageDatas=function() return items end}
                end} end}
        ''')
        result=self.h.plain(self.h.call('SharedEndgameStorageLogic','QueryDungeonSnapshots',1001,'SELF',1600))
        self.assertTrue(result['ok'],result)
        self.assertEqual(self.h.plain(self.h.lua.globals().fixtureRanges),[[1568,1632],[1725,1795]])
        self.assertEqual(self.h.lua.globals().fixtureBatches,1)
        self.assertEqual(len(self.h.plain(self.h.lua.globals().fixtureKeys)),10)
        self.assertEqual(len(result['snapshots']),9)


if __name__ == '__main__':
    unittest.main(verbosity=2)
