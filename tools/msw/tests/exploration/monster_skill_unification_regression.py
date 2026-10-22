"""Version-independent execution and unchanged saved inputs; native ports are host doubles."""
import csv
import copy
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(Path(__file__).parent))
# Direct `python <file>` runs put only this folder on sys.path; the package imports below need the repo root.
sys.path.insert(0, str(ROOT))
from tools.msw.tests.exploration import monster_skill_regression as legacy
from tools.msw.tests.exploration import monster_skill_v2_effect_regression as modern

GOLDEN = ROOT / 'tools/msw/fixtures/monster_skill_unification_golden.json'


def comparable(result):
    """AreaTick enumerates independent stat-map entries with Lua pairs (before and after).

    Only that consecutive same-actor/same-tick STATUS_ADD group is unordered. Damage,
    resource, move, expiry and cross-target order remain exact regression requirements.
    """
    result = copy.deepcopy(result)
    cues = result['cues']
    def area_key(cue):
        if cue.get('type') == 'STATUS_ADD' and cue.get('statusId', '').endswith(':AREA'):
            return tuple(cue.get(k) for k in ('tick', 'sourceId', 'targetId', 'unitId'))
        return None
    i = 0
    while i < len(cues):
        key = area_key(cues[i])
        j = i + 1
        if key is not None:
            while j < len(cues) and area_key(cues[j]) == key:
                j += 1
            cues[i:j] = sorted(cues[i:j], key=lambda cue: cue['statusId'])
        i = j
    return result

SCENARIO = r'''
function observeSkill(id, level, scenario)
    local rule=_MonsterSkillCatalogLogic:Get(id)
    local make=actor or unit
    a,b=make('A','PARTY',19),make('B','MONSTER',20)
    local c,d=make('C','MONSTER',21),make('D','MONSTER',22)
    units,cues,rng={a,b,c,d},{},{state=7231,drawIndex=0}
    for i,u in ipairs(units) do
        u.stableIndex=i;u.positionMilli=(i-1)*20;u.hp=1000;u.maxHp=1000
        u.mp=3;u.maxMp=3;u.cooldownUntil=u.cooldownUntil or {};u.skills=u.skills or {}
        u.naturalManaLastTick=0
        _MonsterSkillV2CombatLogic:Initialize(u)
    end
    if scenario=='LOW_HP' then a.hp=200;b.hp=200;b.shieldStacks={{amount=31,expireTick=90}} end
    if scenario=='BOSS_IFRAME' then b.boss=true;b.hitIFrameTicks=20;b.lastHitTick=0 end
    if rule.kind=='PASSIVE' then
        local passive=_SkillMasteryScalingLogic:ScaleMonsterPassive(rule.effects[1],level)
        _CombatSkillCatalogLogic:ApplyPassiveEffect(a,passive)
        _MonsterSkillV2CombatLogic:Initialize(a)
        _HeadlessCombatEffectLogic:AdvanceTick(units,{},cues,1,rng,{})
        for i=1,3 do
            _HeadlessCombatHitPipelineLogic:ApplyDirectHit(b,a,{kind='DAMAGE',coefficientBp=10000,damageType='PHYSICAL',ignoreHitIFrame=true},units,{},cues,i+1,rng,10000)
            _HeadlessCombatHitPipelineLogic:ApplyDirectHit(a,b,{kind='DAMAGE',coefficientBp=10000,damageType='PHYSICAL',ignoreHitIFrame=true},units,{},cues,i+1,rng,10000)
        end
        _MonsterSkillV2PassiveLogic:AfterSupportAction(a,{id='support',targetRule='SELF'},units,cues,5)
    else
        local skill=_SkillMasteryScalingLogic:ScaleHeadlessSkill(_CombatSkillCatalogLogic:GetHeadlessSkill(id),level)
        a.resolvingSkill=skill;a.skills={skill}
        local target=skill.targetRule=='SELF' and a or b
        _HeadlessCombatEffectLogic:ApplyEffect({source=a,target=target,effect=skill.effect,units=units,cues=cues,tick=1,rng=rng})
        if scenario=='REPEAT_IMPACT' then
            _HeadlessCombatEffectLogic:ApplyEffect({source=a,target=c,effect=skill.effect,units=units,cues=cues,tick=1,rng=rng})
        end
    end
    for tick=6,100 do _HeadlessCombatEffectLogic:AdvanceTick(units,{},cues,tick,rng,{}) end
    local result={cues=cues,rng=rng,units={}}
    local fields={'id','alive','hp','maxHp','mp','cell','gridQ','gridR','positionMilli','attack','magic',
        'physicalReductionBp','magicReductionBp','dodgeBp','statuses','shieldStacks','uniqueTimedBonuses',
        'monsterHealReductionBp','monsterControlUntil','monsterChaseUntil','monsterDots'}
    for _,u in ipairs(units) do
        local row={}
        for _,key in ipairs(fields) do row[key]=u[key] end
        table.insert(result.units,row)
    end
    return result
end
'''


def capture_cases():
    modern.V2Effects.setUpClass()
    cases = {}
    for family in ('authored_v2', 'old_input'):
        case = (modern.V2Effects('test_all_151_data_and_execution_branches')
                if family == 'authored_v2' else legacy.MonsterSkills('test_every_catalog_skill_has_executable_effects_and_visuals'))
        case.setUp()
        h = case.h
        h.load_class('SkillMasteryScalingLogic')
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/SkillMasteryRuleData.csv').open(encoding='utf-8-sig') as stream:
            mastery = list(csv.DictReader(stream))
        levels = {int(row['masteryLevel']): h.lua.table_from({key:int(row[key]) for key in ('powerBp','sensitiveBp')}) for row in mastery}
        h.lua.globals()._SkillGrowthRuleCatalogLogic.GetMasteryLevel = lambda _, level: levels.get(level)
        # a68c9f651: mastery scaling reads the exact owned curve row (no clamp) via GetOwnedMasteryLevel.
        h.lua.globals()._SkillGrowthRuleCatalogLogic.GetOwnedMasteryLevel = lambda _, level: levels.get(level)
        if family == 'authored_v2':
            h.lua.execute('''
                values.STEP_MS=50
                _CombatRuntimeCatalogLogic.GetInteger=function(self,key) return values[key] or authoredCombatRuntimeRules[key] or 1 end
                _CombatDefinitionRepositoryLogic.GetCombatInteger=_CombatRuntimeCatalogLogic.GetInteger
            ''')
        else:
            h.lua.execute('_UniqueSkillEvolutionCombatLogic.Tick=function() end')
        h.lua.execute(SCENARIO)
        catalog = h.lua.globals()._MonsterSkillCatalogLogic
        ids = catalog.GetIds(catalog)
        for skill_id in ids.values():
            rule = catalog.Get(catalog, skill_id)
            if family == 'old_input' and rule.parameters.v2 is not None:
                continue
            for level, scenario in ((1, 'REPEAT_IMPACT'), (10, 'LOW_HP'), (5, 'BOSS_IFRAME')):
                result = h.lua.globals().observeSkill(skill_id, level, scenario)
                cases[f'{family}/{skill_id}/{level}/{scenario}'] = json.loads(h.lua.globals()._HttpService.JSONEncode(h.lua.globals()._HttpService,result))
    return cases


class UnifiedExecution(unittest.TestCase):
    def test_retired_types_have_no_execution_or_product_callers(self):
        from mlua_test_harness import method_bodies, property_initializers
        retired = ('MonsterSkillCombatLogic', 'MonsterSkillPassiveLogic')
        for name in retired:
            source = (ROOT / 'RootDesk/MyDesk/Combat/Domain' / (name + '.mlua')).read_text(encoding='utf-8')
            self.assertEqual(list(method_bodies(source)), [], name)
            self.assertEqual(list(property_initializers(source)), [], name)
        forbidden = re.compile(r'\b_(?:MonsterSkillCombatLogic|MonsterSkillPassiveLogic)\b')
        for path in (ROOT / 'RootDesk/MyDesk').rglob('*.mlua'):
            self.assertIsNone(forbidden.search(path.read_text(encoding='utf-8-sig')), str(path))
        for path in (ROOT / 'tools/msw/fixtures').rglob('*.lua'):
            self.assertIsNone(forbidden.search(path.read_text(encoding='utf-8-sig')), str(path))

    def test_shared_boss_late_join_initializes_only_new_members_once(self):
        case = legacy.MonsterSkills('test_every_catalog_skill_has_executable_effects_and_visuals')
        case.setUp()
        case.h.load_class('SharedBossEncounterDomainLogic', {'AppendPartyUnits'})
        case.h.lua.globals()._PlacementCombatManaLogic = case.h.load_class('PlacementCombatManaLogic')
        case.h.lua.execute('''
            local owner=_SharedBossEncounterDomainLogic
            _ExplorationPartyHpDomainLogic=nil
            _PlacementCombatGridLogic=nil
            _UniqueSkillEvolutionCombatLogic=nil
            _SkillSourceCatalogLogic={
                GetFirstJobUnique=function() return {sourceKind='PASSIVE'} end,
                GetCombatRule=function(_,id)
                    if id=='saved-magic' then return {kind='MAGIC_ATTACK',percent=25} end
                    if id=='saved-range' then return {kind='RANGE',cells=1} end
                end}
            _SharedBossCombatPolicyLogic={PlaceUnit=function() end}
            owner.GridCellResolver=function() return nil end
            local saved=_MonsterSkillCatalogLogic:Get('skill_monster_mon_fire_pyrope').effects[1]
            local old=unit('OLD','MONSTER')
            old.v2Jobs={{tick=71}};old.monsterHitSerial=23;old.monsterDots={saved={nextTick=69}}
            local existing=_HttpService:JSONEncode(old)
            local incoming={unit('A','PARTY'),unit('B','PARTY'),unit('C','PARTY')}
            incoming[1].uniqueSkillId='saved-magic'
            incoming[3].uniqueSkillId='saved-range'
            incoming[1].modifiers={monsterPassives={saved}}
            incoming[2].modifiers={monsterPassives={{skillId='v2-frozen',parameters={v2={passive='LAST_STAND',sec=1}}}}}
            local snapshots={}
            for index,member in ipairs(incoming) do
                member.characterId=member.id
                table.insert(snapshots,{characterId=member.id,currentHpBp=2000,maxHp=1000})
            end
            local raw=_HttpService:JSONEncode(incoming[1].modifiers)
            _HeadlessCombatLogic={BuildUnits=function() return incoming end,EmitBattleSpawnCues=function() end}
            local count=0
            local initialize=_CombatSkillPrimitiveLogic.Initialize
            _CombatSkillPrimitiveLogic.Initialize=function(self,member)
                count=count+1
                return initialize(self,member)
            end
            local battle={units={old},cues={},currentTick=67,rng={state=91,drawIndex=12}}
            local encounter={runtime=battle,bossInstanceId='boss',participantsByParty={
                NEW={participationId='join-new',slotId=2,joinOrder=2}}}
            local party={partyId='NEW',snapshots=snapshots}
            assert(owner:AppendPartyUnits(encounter,party,nil).code=='APPENDED')
            assert(count==3 and #battle.units==4,'each incoming member initializes once')
            assert(battle.units[2].monsterPassives[1].rule.passive=='LOW_HP_HEAL')
            assert(battle.units[3].monsterPassives[1].p.v2.passive=='LAST_STAND')
            assert(battle.units[2].hp==200 and battle.units[2].spawnTick==67)
            assert(battle.units[2].magic==125 and battle.units[2].v2Base.magic==125)
            assert(battle.units[4].rangeCells==4 and battle.units[4].v2Base.rangeCells==4)
            assert(_HttpService:JSONEncode(battle.units[2].modifiers)==raw)
            assert(owner:AppendPartyUnits(encounter,party,nil).code=='ALREADY_APPENDED')
            assert(count==3 and #battle.units==4,'retry must not reinitialize members')
            assert(_HttpService:JSONEncode(old)==existing,'existing boss state must survive the join')
            assert(battle.rng.state==91 and battle.rng.drawIndex==12)
        ''')

    def test_initial_battle_base_stats_include_permanent_unique_bonuses(self):
        case = legacy.MonsterSkills('test_every_catalog_skill_has_executable_effects_and_visuals')
        case.setUp()
        h = case.h
        h.load_class('HeadlessCombatLogic', {'InitializeBattleState'})
        h.lua.globals()._PlacementCombatManaLogic = h.load_class('PlacementCombatManaLogic')
        h.lua.execute('''
            _CombatRuntimeCatalogLogic.EnsureLoaded=function() return true end
            _CombatSpatialCatalogLogic={EnsureLoaded=function() return true end,GetInteger=function() return 0 end}
            _HeadlessCombatResultLogic.ResetCueBudget=function() end
            _HeadlessCombatActionLogic={SetCombatConstsScratch=function() end}
            _PlacementCombatGridLogic.InitializeUnits=function() end
            _UniqueSkillEvolutionCombatLogic=nil
            _SkillSourceCatalogLogic={
                GetFirstJobUnique=function() return {sourceKind='PASSIVE'} end,
                GetCombatRule=function() return {kind='MAGIC_ATTACK',percent=25} end}
            local actor=unit('A','PARTY')
            _HeadlessCombatLogic.BuildUnits=function() return {actor} end
            local state=_HeadlessCombatLogic:InitializeBattleState({}, {kind='NORMAL'}, 33)
            assert(state~=nil and not state.invalid)
            assert(actor.magic==125 and actor.v2Base.magic==125,
                'temporary V2 effects must use the permanent-bonus-adjusted base')
        ''')

    def test_zero_secondary_coefficient_keeps_the_hit_and_status_protocol(self):
        case=legacy.MonsterSkills('test_every_catalog_skill_has_executable_effects_and_visuals')
        case.setUp()
        case.h.lua.execute('''
            setup()
            local third=unit('C','MONSTER');third.positionMilli=30;third.stableIndex=3
            table.insert(units,third);_MonsterSkillV2CombatLogic:Initialize(third)
            local rule=_MonsterSkillCatalogLogic:Get('skill_monster_mon_ruins_skelosaurus_roster')
            local p=rule.parameters
            p.coefficientBp=1000;p.hits=1;p.secondaryBp=0;p.status='SLOW';p.statusBp=500;p.statusSec=2
            a.resolvingSkill={id=rule.id}
            local effect={kind='MONSTER_STRIKE',skillId=rule.id,parameters=p}
            _MonsterSkillV2CombatLogic:Strike({source=a,target=b,effect=effect,units=units,cues=cues,tick=1,rng={}})
            _MonsterSkillV2CombatLogic:Strike({source=a,target=third,effect=effect,units=units,cues=cues,tick=1,rng={}})
            assert(third.hp==1000)
            assert(third.monsterHitSerial==1,'zero damage must still be a successful direct hit')
            assert(third.statuses.SLOW~=nil,'a landed zero-damage hit must apply its authored status')
        ''')

    def test_every_current_v2_and_frozen_v1_result_matches_before_unification(self):
        expected = json.loads(GOLDEN.read_text(encoding='utf-8'))
        actual = capture_cases()
        self.assertEqual(set(expected), set(actual))
        for key in expected:
            with self.subTest(case=key):
                self.assertEqual(comparable(expected[key]), comparable(actual[key]))

    def test_owned_skills_inventory_and_frozen_passives_round_trip_without_rewrite(self):
        from tools.msw.tests.storage import content_identity_id02_id04_regression as identity
        sys.path.insert(0, str(ROOT / 'tools/msw/probes'))
        from credit_full_flow_probe import CodecMeter
        meter = CodecMeter()
        h = identity.IdentityResolution().load()
        for name in ('CombatSkillCatalogLogic', 'SkillMasteryScalingLogic', 'MonsterSkillV2CombatLogic',
                     'MonsterSkillV2PassiveLogic', 'PersistencePayloadCacheLogic'):
            h.load_class(name)
        h.load_class('CharacterDataComponent', only={'Hydrate', 'GetData'})
        h.load_class('PlayerInventoryComponent', only={'Hydrate', 'GetData', 'GetStackableAmount'})
        rows = identity.read_rows('MonsterSkillData')
        characters, stackables = [], {'schemaVersion': 1, 'material_wood': 17}
        for i, row in enumerate(rows):
            skill_id = row['skillId']
            slot = 'slot5' if row['grade'] == 'ULTIMATE' else 'slot1'
            characters.append({'characterId': f'compat-{i}', 'promotion': 4,
                               'uniqueSkillId': 'unique_v2_vitality', 'skillSlots': {slot: skill_id},
                               'skillSlotMetadata': {slot: {'skillId': skill_id, 'masteryLevel': 10,
                                                          'masteryExp': 77, 'source': 'INHERITED'}},
                               'pendingSkillChoices': [{'candidateId': skill_id}], 'runLockId': 'existing-run'})
            stackables['skill_stone.' + skill_id] = i + 3
        characters[0]['ultimateSlotMigration'] = {
            'schemaVersion': 1, 'entries': [{'fromSlot': 'slot1', 'toSlot': 'slot5',
                'skillId': rows[0]['skillId'], 'action': 'MOVED',
                'metadata': {'masteryLevel': 4, 'source': 'INHERITED'}}]}
        payloads = {
            'Characters': {'schemaVersion': meter.rows['Characters']['schemaVersion'], 'version': 73,
                           'characters': characters, 'appliedOperations': {'receipt-before-update': True}},
            'Inventory': {'schemaVersion': meter.rows['Inventory']['schemaVersion'], 'version': 91,
                          'items': {'schemaVersion': 1}, 'equippedByCharacter': {'schemaVersion': 1},
                          'stackables': stackables, 'unclaimedReward': {'operationId': 'pending-reward', 'quantity': 9},
                          'appliedOperations': {'purchase-before-update': True}},
        }
        h.lua.execute('''
            _DataStorageService=setmetatable({}, {__index=function() error('unexpected DB access') end})
            function compileOwnedWithoutWrites()
                local characters=_CharacterDataComponent:GetData()
                local inventory=_PlayerInventoryComponent:GetData()
                for _,character in ipairs(characters.characters) do
                    assert(_CharacterDomainLogic:PreflightCharacterSkills(character).ok)
                    for _,id in pairs(character.skillSlots) do
                        local rule=_MonsterSkillCatalogLogic:Get(id)
                        assert(rule.id==id)
                        assert(_PlayerInventoryComponent:GetStackableAmount('skill_stone.'..id)>0)
                        if rule.kind=='ACTIVE' then
                            local skill=_SkillMasteryScalingLogic:ScaleHeadlessSkill(_CombatSkillCatalogLogic:GetHeadlessSkill(id),10)
                            assert(skill.id==id and (skill.effect.executionRule or skill.effect.parameters.v2)~=nil)
                        else
                            local unit={modifiers={monsterPassives={rule.effects[1]}}}
                            _MonsterSkillV2CombatLogic:Initialize(unit)
                            assert(_MonsterSkillExecutionPolicyLogic:PassiveRule(unit.monsterPassives[1])~=nil and unit.monsterPassives[1].id==id)
                        end
                    end
                end
            end
        ''')
        for packed in (False, True):
            meter.lua.globals()._PersistencePayloadCodecLogic.EnableAccountPacked8191Writes = packed
            raws = {key: json.dumps(value, ensure_ascii=False, separators=(',', ':')) for key,value in payloads.items()}
            stored = {key: meter.encode(key,raw) for key,raw in raws.items()}
            for key, owner_name in (('Characters', '_CharacterDataComponent'), ('Inventory', '_PlayerInventoryComponent')):
                owner = h.lua.globals()[owner_name]
                owner.Hydrate(owner, meter.decode(key,stored[key]))
            before = {name:h.lua.globals()[name].PayloadJson for name in ('_CharacterDataComponent','_PlayerInventoryComponent')}
            h.lua.globals().compileOwnedWithoutWrites()
            for key, owner_name in (('Characters', '_CharacterDataComponent'), ('Inventory', '_PlayerInventoryComponent')):
                owner = h.lua.globals()[owner_name]
                self.assertEqual(owner.PayloadJson, before[owner_name])
                read = json.loads(h.lua.globals()._HttpService.JSONEncode(h.lua.globals()._HttpService,owner.GetData(owner)))
                self.assertEqual(read, payloads[key])
                self.assertEqual(meter.encode(key,raws[key]),stored[key])
                self.assertEqual(json.loads(meter.decode(key,stored[key])),payloads[key])
        frozen = json.loads((ROOT / 'tools/msw/fixtures/monster_skill_v1_effects.json').read_text(encoding='utf-8'))
        for skill_id,row in frozen.items():
            p = json.loads(row['parametersJson'])
            if not p.get('passive') or p.get('v2'):
                continue
            modifiers = {'monsterPassives': [{'skillId':skill_id,'parameters':p}]}
            unit = h.lua.table_from({'modifiers':modifiers},recursive=True)
            combat = h.lua.globals()._MonsterSkillV2CombatLogic
            combat.Initialize(combat,unit)
            compiled = unit.monsterPassives[1]
            self.assertIsNotNone(compiled.rule)
            compiled.rule.valueBp = 9876
            restored = json.loads(h.lua.globals()._HttpService.JSONEncode(h.lua.globals()._HttpService,unit.modifiers))
            self.assertEqual(restored, modifiers)


if __name__ == '__main__':
    unittest.main()
