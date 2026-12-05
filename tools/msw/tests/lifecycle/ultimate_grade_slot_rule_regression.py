"""Grade-owned ultimate rule and the universal fifth slot (user rule, 2026-10-04).

- ULTIMATE grade (active or passive) is the only ultimate band: slot 5 only, never inherited.
- COMMON~LEGENDARY follow the active/passive slot rules in slots 1-4 and may also use slot 5.
- Slot 5 additionally accepts an extra owned unique skill and inherited skills.
- BOSS_EXTRA_SKILL_TOP_POOL holds the ordinary LEGENDARY active pool; tier ultimates remain drop-only.

Production policy Lua runs in the host harness over the authored CSVs. Maker UI rendering and
native storage are separate checks; these tests do not claim engine coverage.
"""
import csv
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw/tests/lifecycle'))
import unique_selection_inheritance_regression as existing

CATALOGS = ROOT / 'RootDesk/MyDesk/Data/Catalogs'


def read_rows(name):
    with (CATALOGS / (name + '.csv')).open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


class UltimateGradeSlotRule(existing.UniqueSelectionInheritance):
    def setUp(self):
        super().setUp()
        skills = {}
        for row in read_rows('MonsterSkillData'):
            parameters = json.loads(row['parametersJson'])
            skills[row['skillId']] = {'id': row['skillId'], 'name': row['displayName'], 'grade': row['grade'],
                                      'kind': row['kind'], 'skillType': parameters.get('skillType'),
                                      'monsterId': row['monsterId'], 'requirements': {}, 'parameters': {}}
        # Synthetic rows prove the rule is grade-owned even where no authored row exists yet.
        skills['synthetic_ultimate_passive'] = {'id': 'synthetic_ultimate_passive', 'name': 'UP', 'grade': 'ULTIMATE',
                                                'kind': 'PASSIVE', 'skillType': 'PASSIVE', 'monsterId': 'mon_test',
                                                'requirements': {}, 'parameters': {}}
        skills['synthetic_legendary_typed_ultimate'] = {'id': 'synthetic_legendary_typed_ultimate', 'name': 'LT',
                                                        'grade': 'LEGENDARY', 'kind': 'ACTIVE', 'skillType': 'ULTIMATE',
                                                        'monsterId': 'mon_test', 'requirements': {}, 'parameters': {}}
        self.lua.globals().monsters = self.lua.table_from(skills, recursive=True)
        permissions = {int(r['slotCount']): {'activeAllowed': r['activeAllowed'] == 'true',
                                             'topAllowed': r['topAllowed'] == 'true',
                                             'minPromotion': int(r['minPromotion'])}
                       for r in read_rows('SkillSlotUnlockData') if r['enabled'] == 'true'}
        system = {r['ruleId']: float(r['numberValue']) for r in read_rows('SkillSystemRuleData')
                  if r['enabled'] == 'true' and r['numberValue'] != ''}
        self.lua.globals().permissions = self.lua.table_from(permissions, recursive=True)
        self.lua.globals().systemRules = self.lua.table_from(system)
        self.lua.globals().projectedRules = self.lua.table_from({
            'maxSkillSlots': 5, 'slotUnlocks': [{'slotCount': i, 'minPromotion': p['minPromotion'],
                                                 'activeAllowed': p['activeAllowed'], 'topAllowed': p['topAllowed']}
                                                for i, p in sorted(permissions.items())]}, recursive=True)
        self.h.load_class('SkillPlacementPolicyLogic')
        self.h.load_class('SkillLoadoutPolicyLogic')
        self.h.load_class('SkillSelectionPolicyLogic', {'ResolveInheritedSkillId'})
        self.h.load_class('SkillDefinitionCatalogLogic', {'CanonicalUniqueSkillIdAtLevel'})
        self.lua.execute('''
            local canonicalAtLevel=_SkillDefinitionCatalogLogic.CanonicalUniqueSkillIdAtLevel
            _SkillDefinitionCatalogLogic={EnsureLoaded=function() return true end,
                CanonicalSkillId=function(self,id) return monsters[id or ''] ~= nil and id or '' end,
                CanonicalOwnedSkillId=function(self,id) return monsters[id or ''] ~= nil and id or '' end,
                GetSkill=function(self,id) return monsters[id or ''] end,
                GetOwnedSkill=function(self,id) return monsters[id or ''] end,
                LegacyAlias=function() return '' end,
                ResolveRetiredSlotSkill=function(self,id) return id end,
                GetUniqueSkill=function(self,id) return catalog:Get(id,1) end,
                CanonicalUniqueSkillId=function(self,id) return id end,
                CanonicalUniqueSkillIdAtLevel=canonicalAtLevel}
            _SkillGrowthRuleCatalogLogic={EnsureLoaded=function() return true end,
                GetMaximumPowerScoreLevel=function() return 5 end,
                GetMaximumSlotCount=function() return 5 end,
                GetUnlockedSlotCount=function(self,p)
                    local unlocked=0
                    for i=1,5 do if permissions[i] and p>=permissions[i].minPromotion then unlocked=i end end
                    return unlocked
                end,
                GetSlotPermission=function(self,i) return permissions[i] end,
                GetSystemNumber=function(self,key) return assert(systemRules[key],key) end}
            _FacilityTrainingDomainLogic={NormalizeCharacter=function(self,ch) return ch end}
            _SkillEconomyCatalogLogic={GetMaximumRetirementLegacyLevel=function() return 4 end}
            _SkillMasteryProgressPolicyLogic={ComputeSlotSwapRefundStones=function() return 0 end}
            _DungeonContentRepositoryLogic={IsTierBossMonster=function() return false end}
            function place(id,slot,ch)
                return _SkillLoadoutPolicyLogic:CanPlaceSkill(ch or character(4),id,slot,{stats={},weaponDamageType='physical',weaponRange=1})
            end
            function allowedSlots(id)
                local slots={}
                for i=1,5 do if place(id,'slot'..i).ok then table.insert(slots,i) end end
                return table.concat(slots,',')
            end
            function firstOf(grade,kind)
                local ids={}
                for id,row in pairs(monsters) do
                    if row.grade==grade and row.kind==kind and string.sub(id,1,14)=='skill_monster_' then table.insert(ids,id) end
                end
                table.sort(ids)
                assert(ids[1],grade..kind)
                return ids[1]
            end
            function offer(inheritedId,level)
                local ch=character(4)
                ch.pendingLevelUps={count=1,offersById={offer={state='SKILL_CHOICE',result={
                    inheritedSkillId=inheritedId,inheritedSkillLevel=level or 1,inheritedOriginInstructorId='teacher'}}}}
                return ch
            end
        ''')

    def test_placement_band_ignores_skill_type(self):
        self.lua.execute('''
            local p=_SkillPlacementPolicyLogic
            assert(p:PlacementGrade(monsters.skill_monster_boss_hidden_stumpy__spore_burst)=='ULTIMATE')
            assert(p:PlacementGrade(monsters.synthetic_ultimate_passive)=='ULTIMATE')
            assert(p:PlacementGrade(monsters.synthetic_legendary_typed_ultimate)=='COMMON')
            assert(p:PlacementGrade(monsters.skill_monster_boss_dimensional_forest)=='COMMON')
            assert(p:PlacementGrade(monsters.skill_monster_boss_mix_golem)=='COMMON')
            assert(p:PlacementGrade(nil)=='COMMON')
        ''')

    def test_ultimate_grade_active_and_passive_fit_only_the_top_slot(self):
        self.lua.execute('''
            for _,id in ipairs({'skill_monster_boss_hidden_stumpy__spore_burst','skill_monster_boss_hidden_faust__curse_mark',
                'synthetic_ultimate_passive'}) do
                assert(allowedSlots(id)=='5',id..' '..allowedSlots(id))
            end
            assert(place('synthetic_ultimate_passive','slot2').code=='TOP_SLOT_RESTRICTED')
            assert(place('synthetic_ultimate_passive','slot4').code=='TOP_SLOT_RESTRICTED')
            assert(place('skill_monster_boss_hidden_stumpy__spore_burst','slot1').code=='TOP_SLOT_RESTRICTED')
            assert(place('skill_monster_boss_hidden_stumpy__spore_burst','slot3').code=='TOP_SLOT_RESTRICTED')
            -- Only one ultimate may be equipped; replacing the slot-5 ultimate itself is allowed.
            local ch=character(4) ch.skillSlots.slot5='skill_monster_boss_hidden_faust__curse_mark'
            assert(place('skill_monster_boss_hidden_stumpy__spore_burst','slot5',ch).ok)
        ''')

    def test_common_to_legendary_follow_kind_rules_and_may_use_slot_five(self):
        self.lua.execute('''
            -- Formerly ULTIMATE-typed LEGENDARY/RARE/EPIC boss skills are ordinary active skills now.
            for _,id in ipairs({'skill_monster_boss_dimensional_forest','skill_monster_boss_dimensional_snow',
                'skill_monster_boss_mix_golem','skill_monster_boss_dimensional_underwater',
                'synthetic_legendary_typed_ultimate',firstOf('LEGENDARY','ACTIVE'),firstOf('COMMON','ACTIVE')}) do
                assert(allowedSlots(id)=='1,3,5',id..' '..allowedSlots(id))
            end
            assert(place('skill_monster_boss_dimensional_forest','slot2').code=='ACTIVE_SLOT_RESTRICTED')
            for _,id in ipairs({firstOf('COMMON','PASSIVE'),firstOf('EPIC','PASSIVE')}) do
                assert(allowedSlots(id)=='1,2,3,4,5',id..' '..allowedSlots(id))
            end
        ''')

    def test_client_preflight_matches_server_slot_rules(self):
        self.lua.execute('''
            local policy=_SkillLoadoutPolicyLogic
            local function projected(kind,grade)
                local slots={}
                for i=1,5 do if policy:EvaluateProjectedSlotPlacement(projectedRules,i,kind,grade).ok then table.insert(slots,i) end end
                return table.concat(slots,',')
            end
            assert(policy:ResolveProjectedUnlockedSlotCount(projectedRules,4)==5)
            assert(projected('ACTIVE','ULTIMATE')=='5' and projected('PASSIVE','ULTIMATE')=='5')
            assert(projected('ACTIVE','COMMON')=='1,3,5' and projected('PASSIVE','COMMON')=='1,2,3,4,5')
            local grade=_SkillPlacementPolicyLogic:PlacementGrade(monsters.skill_monster_boss_dimensional_forest)
            assert(projected('ACTIVE',grade)=='1,3,5')
        ''')

    def test_inherited_skills_use_slots_one_to_five_by_kind(self):
        self.lua.execute('''
            local active='skill_monster_boss_mix_golem'
            local passive=firstOf('COMMON','PASSIVE')
            for i=1,5 do
                local ch=offer(active)
                local r=_GrowthChoiceLogic:ResolveSkillChoice(ch,'offer',active,'slot'..i,true)
                if i==1 or i==3 or i==5 then
                    assert(r.ok and ch.skillSlots['slot'..i]==active,i..' '..tostring(r.code))
                    assert(ch.skillSlotMetadata['slot'..i].source=='INHERITED')
                else
                    assert(not r.ok and r.code=='ACTIVE_SLOT_RESTRICTED',i..' '..tostring(r.code))
                end
                ch=offer(passive)
                r=_GrowthChoiceLogic:ResolveSkillChoice(ch,'offer',passive,'slot'..i,true)
                assert(r.ok and ch.skillSlotMetadata['slot'..i].source=='INHERITED',i..' '..tostring(r.code))
            end
            -- Inherited unique skills share the same kind rules, including slot 5.
            for _,slot in ipairs({'slot1','slot3','slot5'}) do
                local ch=offer('unique_v2_frost_s4',4)
                local r=_GrowthChoiceLogic:ResolveSkillChoice(ch,'offer','unique_v2_frost_s4',slot,true)
                assert(r.ok and ch.skillSlots[slot]=='unique_v2_frost_s4',slot..' '..tostring(r.code))
            end
            local ch=offer('unique_v2_frost_s4',4)
            assert(_GrowthChoiceLogic:ResolveSkillChoice(ch,'offer','unique_v2_frost_s4','slot2',true).code=='ACTIVE_SLOT_RESTRICTED')
        ''')

    def test_ultimate_grade_is_never_inheritable_and_former_ultimate_types_are(self):
        self.lua.execute('''
            local ch=character(4) ch.equippedUniqueSkillId='unique_v2_vitality_s1'
            ch.skillSlots.slot1='skill_monster_boss_mix_golem'
            ch.skillSlots.slot3='skill_monster_boss_dimensional_forest'
            ch.skillSlots.slot5='skill_monster_boss_hidden_stumpy__spore_burst'
            local byId={}
            for _,c in ipairs(_SkillInheritancePolicyLogic:BuildCandidates(ch)) do byId[c.skillId]=c end
            assert(byId.skill_monster_boss_mix_golem.allowed)
            assert(byId.skill_monster_boss_dimensional_forest.allowed)
            local top=byId.skill_monster_boss_hidden_stumpy__spore_burst
            assert(not top.allowed and top.reason=='skill.inheritance.reason.ultimate')
            assert(_SkillInheritancePolicyLogic:SelectCandidate(ch,'skill_monster_boss_hidden_stumpy__spore_burst').code=='LEGACY_TOP_GRADE_FORBIDDEN')
            local select=_SkillSelectionPolicyLogic
            assert(select:ResolveInheritedSkillId('skill_monster_boss_hidden_stumpy__spore_burst')=='')
            assert(select:ResolveInheritedSkillId('skill_monster_boss_hidden_faust__curse_mark')=='')
            assert(select:ResolveInheritedSkillId('skill_monster_boss_mix_golem')=='skill_monster_boss_mix_golem')
        ''')

    def test_fifth_slot_accepts_extra_unique_and_loadout_validation_enforces_top_slot(self):
        self.lua.execute('''
            local function base()
                local ch=character(4)
                assert(catalog:NormalizeSelection(ch) ~= nil)
                ch.equippedUniqueSkillId='unique_v2_vitality_s1'
                ch.skillSlots={slot1='unique_v2_frost_s4',slot2=firstOf('COMMON','PASSIVE'),
                    slot3='skill_monster_boss_dimensional_forest',slot4=firstOf('EPIC','PASSIVE'),slot5=''}
                ch.skillSlotMetadata={slot1={source='INHERITED',inheritedLevel=4}}
                return ch
            end
            local ctx={stats={},weaponDamageType='physical',weaponRange=1}
            local ch=base()
            ch.skillSlots.slot5='unique_v2_vitality_s5' ch.skillSlotMetadata.slot5={source='OWNED_UNIQUE'}
            local r=_SkillLoadoutPolicyLogic:ValidateLoadout(ch,ctx)
            assert(r.ok,tostring(r.code)..' '..tostring(r.slot))
            ch=base() ch.skillSlots.slot5='skill_monster_boss_hidden_stumpy__spore_burst'
            r=_SkillLoadoutPolicyLogic:ValidateLoadout(ch,ctx)
            assert(r.ok and r.top==1,tostring(r.code))
            ch=base() ch.skillSlots.slot5='skill_monster_boss_dimensional_snow'
            r=_SkillLoadoutPolicyLogic:ValidateLoadout(ch,ctx)
            assert(r.ok,tostring(r.code)..' '..tostring(r.slot))
            -- A grade-ULTIMATE skill outside slot 5 is a loadout violation.
            ch=base() ch.skillSlots.slot3='skill_monster_boss_hidden_stumpy__spore_burst'
            r=_SkillLoadoutPolicyLogic:ValidateLoadout(ch,ctx)
            assert(not r.ok and r.code=='TOP_SLOT_RESTRICTED' and r.slot=='slot3',tostring(r.code))
            -- The extra owned unique belongs to slot 5 only.
            ch=base() ch.skillSlots.slot3='unique_v2_vitality_s5' ch.skillSlotMetadata.slot3={source='OWNED_UNIQUE'}
            assert(_SkillLoadoutPolicyLogic:ValidateLoadout(ch,ctx).code=='SKILL_SLOT_INVALID')
        ''')

    def test_authored_slot_flags_data_invariant_and_top_pool(self):
        permissions = {int(r['slotCount']): r for r in read_rows('SkillSlotUnlockData') if r['enabled'] == 'true'}
        self.assertEqual([permissions[i]['topAllowed'] for i in range(1, 6)], ['false'] * 4 + ['true'])
        self.assertEqual(permissions[5]['activeAllowed'], 'true')
        skills = {r['skillId']: r for r in read_rows('MonsterSkillData')}
        for skill_id, row in skills.items():
            skill_type = json.loads(row['parametersJson']).get('skillType')
            self.assertEqual(skill_type == 'PASSIVE', row['kind'] == 'PASSIVE', skill_id)
            if row['kind'] == 'ACTIVE':
                self.assertEqual(skill_type == 'ULTIMATE', row['grade'] == 'ULTIMATE', skill_id)
        tier = {r['monsterId'] for name in ('DungeonHiddenBossPoolData', 'DungeonDimensionalBossPoolData')
                for r in read_rows(name)}
        bosses = {}
        for r in read_rows('DungeonMonsterPoolData'):
            if r['monsterRole'] == 'BOSS':
                bosses.setdefault(r['dungeonId'], set()).add(r['monsterId'])
        rules = {r['ruleId']: r for r in read_rows('CombatRuntimeRuleData')}
        pool = [s.strip() for s in rules['BOSS_EXTRA_SKILL_TOP_POOL']['stringValue'].split(',') if s.strip()]
        normal_monsters = {r['monsterId'] for r in read_rows('DungeonMonsterPoolData')}
        self.assertGreater(len(pool), 0)
        for skill_id in pool:
            row = skills[skill_id]
            self.assertEqual((row['grade'], row['kind']), ('LEGENDARY', 'ACTIVE'), skill_id)
            self.assertEqual(skill_id, 'skill_monster_' + row['monsterId'], skill_id)
            self.assertNotIn(row['monsterId'], tier, skill_id)
            self.assertIn(row['monsterId'], normal_monsters, skill_id)
        grades = json.loads(rules['BOSS_EXTRA_SKILL_GRADE_JSON']['stringValue'])
        self.assertNotIn('ULTIMATE', grades.values(), 'Tier ultimates must not enter ordinary boss-extra acquisition')
        top_orders = {order for order, grade in grades.items() if grade == 'LEGENDARY'}
        top_dungeons = [d for d in read_rows('DungeonCatalogData') if d['enabled'] == 'true' and d['gradeOrder'] in top_orders]
        self.assertGreater(len(top_dungeons), 0)
        for dungeon in top_dungeons:
            own = {'skill_monster_' + m for m in bosses.get(dungeon['dungeonId'], set())}
            self.assertGreaterEqual(len([s for s in pool if s not in own]), 1, dungeon['dungeonId'])


# Keep only this file's cases; the parent supplies the CSV-backed ports.
for _name in dir(existing.UniqueSelectionInheritance):
    if _name.startswith('test') and _name not in UltimateGradeSlotRule.__dict__:
        setattr(UltimateGradeSlotRule, _name, None)


if __name__ == '__main__':
    unittest.main(verbosity=2)
