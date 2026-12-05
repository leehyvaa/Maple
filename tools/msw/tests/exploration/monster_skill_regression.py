"""Legacy effect compatibility plus current book/drop/visual ports. V2 effects have a dedicated suite.

Native/data ports are mocks; not a Maker build/play test.
"""
import csv
import copy
import json
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mlua_test_harness import create_harness, ROOT
from native_localization_test_support import install_native_localization
from monster_skill_test_support import legacy_effect_rows


def catalog_rows():
    with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/MonsterSkillData.csv').open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


SKILL_ROWS = catalog_rows()
SKILL_COUNT = len(SKILL_ROWS)
PASSIVE_COUNT = sum(1 for row in SKILL_ROWS if row['kind'] == 'PASSIVE')


class MonsterSkills(unittest.TestCase):
    def setUp(self):
        self.h = h = create_harness()
        self.rows = {}
        def table(_, name):
            if name not in self.rows:
                p = ROOT / 'RootDesk/MyDesk/Data/Catalogs' / (name + '.csv')
                if not p.exists(): return None
                with p.open(encoding='utf-8-sig', newline='') as stream:
                    self.rows[name] = list(csv.DictReader(stream))
                if name == 'MonsterSkillData':
                    self.rows[name] = legacy_effect_rows(self.rows[name])
            rows = self.rows[name]
            return h.lua.table_from({'GetRowCount': lambda _:len(rows), 'GetCell':lambda _,i,k:rows[i-1].get(k,'')})
        h.lua.globals()._DataService = h.lua.table_from({'GetTable':table})
        for name in ['MonsterSkillCatalogLogic','MonsterSkillV2CombatLogic','CombatSkillCatalogLogic',
                     'SkillMasteryScalingLogic','FixedPointMathLogic','HeadlessCombatEffectLogic',
                     'HeadlessCombatDamageResolutionLogic','CombatColliderLogic','PlacementCombatGridLogic',
                     'HeadlessCombatTargetSelectionLogic','SkillShowcaseUILogic',
                     'HeadlessCombatHitPipelineLogic','HeadlessCombatVitalEffectLogic',
                     'MonsterSkillV2PassiveLogic','CombatManaStateLogic', 'CombatTimingPolicyLogic','UniqueSkillEffectPolicyLogic']:
            h.load_class(name)
        h.load_class('HeadlessCombatUnitTargetLogic', only={'ResolveMonsterBookLoadout', 'AppendBossExtraSkill', 'BuildBossTierLoadout'})
        h.lua.globals().SKILL_COUNT = SKILL_COUNT
        h.lua.globals().PASSIVE_COUNT = PASSIVE_COUNT
        frozen_ids = json.loads((ROOT / 'tools/msw/fixtures/monster_skill_v1_effects.json').read_text(encoding='utf-8'))
        h.lua.globals().V1_SKILL_IDS = h.lua.table_from(list(frozen_ids))
        # 7cbe359c: copy goes through the authored PresentationCopyCatalogLogic (CSV quote/\n normalization,
        # FormatLegacy -> SmartFormat); only the native LocalizationService is a port.
        install_native_localization(h)
        h.lua.execute('''
            _MonsterSkillCatalogLogic.IsServer=function() return true end
            _CombatRuntimeCatalogLogic = {GetInteger=function(self,key)
                local values={BASIS_POINTS=10000,MAX_EFFECT_DEPTH=12,DEFAULT_HEADLESS_TICK_MS=100,STEP_MS=100,
                    SHIELD_MAX_HP_BP=3000,TEMP_STATUS_MIN_BP=-8000,TEMP_STATUS_MAX_BP=8000,
                    PERCENTAGE_POINT_BP=100,MILLISECONDS_PER_SECOND=1000,
                    BOSS_TIER_SKILL_MAX_GRADE_1=3,BOSS_TIER_SKILL_MAX_GRADE_2=4,
                    BOSS_TIER_SKILL_MAX_GRADE_3=4,BOSS_TIER_SKILL_MAX_GRADE_4=5}
                return values[key] or authoredCombatRuntimeRules[key] or 1
            end}
            _SkillDefinitionCatalogLogic = {
                GetSkill=function(self,id) return _MonsterSkillCatalogLogic:Get(id) end,
                -- a68c9f651/32926403c: owned slot reads resolve the same current definition as GetSkill.
                GetOwnedSkill=function(self,id) return _MonsterSkillCatalogLogic:Get(id) end,
                HasNormalizedTag=function() return false end
            }
            _SkillGrowthRuleCatalogLogic = {GetDefaults=function() return {active_cast_sec=.2,active_recovery_sec=.3} end}
            _HeadlessCombatResultLogic={PushCue=function(self,cues,cue) table.insert(cues,cue) end,
                IsBossPatternImpact=function() return false end,IsBossPatternImpactFor=function() return false end}
            _PlacementCombatManaLogic={OnDamage=function() end, Gain=function() end}
            _UniqueSkillEvolutionCombatLogic={AfterHit=function() end}
            _HeadlessCombatUnitTargetLogic.GetUnitById=function(self,units,id)
                for _,u in ipairs(units) do if u.id==id then return u end end
            end
            _HeadlessCombatUnitTargetLogic.PickByRule=function(self,...)
                return _HeadlessCombatTargetSelectionLogic:PickByRule(...)
            end
            _CombatFormulaLogic={MulBp=function(self,n,bp) return math.floor(n*bp/10000) end,
                ReduceStatusDuration=function(self,n,u) return math.max(1,math.floor(n*(10000-(u.statusReductionBp or 0))/10000)) end}
            -- Deterministic formula port: damage application, shields, passives, statuses and dispatcher remain production methods.
            local function resolveMod(self,s,t,e)
                if forceMiss then return {hit=false} end
                local reduction=_HeadlessCombatDamageResolutionLogic:GetTemporaryStatusValueBp(t,'TEMP_DAMAGE_REDUCTION',e.damageType)
                return {hit=true,amount=math.floor(((e.damageType=='MAGICAL' and s.magic or s.attack)*e.coefficientBp/10000+(e.flatDamage or 0))*(10000-reduction)/10000),absorbed=0,critical=false}
            end
            _HeadlessCombatEffectLogic.ResolveDamageKindModifiers=resolveMod
            _HeadlessCombatDamageResolutionLogic.ResolveDamageKindModifiers=resolveMod
            -- c39b9967: HitPipeline/V2 passives call the shared calculation service directly.
            _CombatDamageCalculationLogic.ResolveDamageKindModifiers=resolveMod
            function unit(id,team)
                return {id=id,team=team,alive=true,hp=1000,maxHp=1000,attack=100,magic=100,intStat=0,
                    positionMilli=0,rangeMilli=1000,bodyWidthMilli=10,rangeCells=3,stableIndex=1,
                    statuses={},shieldStacks={},modifiers={},stats={},threat=0,basicSkill={id='BASIC'},resolvingSkill={id='BASIC'},hitIFrameTicks=2}
            end
            function setup(passive)
                a,b=unit('A','PARTY'),unit('B','MONSTER'); b.positionMilli=20;b.stableIndex=2
                if passive then
                    local rule=_MonsterSkillCatalogLogic:Get('skill_monster_'..passive)
                    _CombatSkillCatalogLogic:ApplyPassiveEffect(a,rule.effects[1])
                end
                _MonsterSkillV2CombatLogic:Initialize(a);_MonsterSkillV2CombatLogic:Initialize(b)
                units,cues={a,b},{}
            end
            function cast(monster,tick)
                local skill=_CombatSkillCatalogLogic:GetHeadlessSkill('skill_monster_'..monster)
                assert(skill,monster)
                a.resolvingSkill=skill
                local target=skill.targetRule=='SELF' and a or b
                _HeadlessCombatEffectLogic:ApplyEffect({source=a,target=target,effect=skill.effect,units=units,cues=cues,tick=tick or 1,rng={}})
                return skill
            end
        ''')

        h.load_class('PlacementCombatManaLogic', only={'PushPassiveCue', 'SecondsToTicks'})
        h.lua.execute('''
            _PlacementCombatManaLogic.OnDamage=function() end
            _PlacementCombatManaLogic.Gain=function() end
        ''')

    def runlua(self, source): self.h.lua.execute(source)

    def test_client_showcase_loads_without_private_tables_and_shows_books(self):
        data_service = self.h.lua.globals()._DataService
        original = data_service.GetTable
        def public_table(this, name):
            self.assertNotIn(name, ['MonsterFullData', 'MonsterDropData'], 'client accessed server-only table')
            return original(this, name)
        data_service.GetTable = public_table
        self.runlua('''
            _MonsterSkillCatalogLogic.IsServer=function() return false end
            assert(#_MonsterSkillCatalogLogic:GetIds()==SKILL_COUNT)
            local ui=_SkillShowcaseUILogic
            labels={};ui.Label=function(self,k,v) labels[k]=v end
            ui.Filtered={};ui.Selected=1;ui.ShowDropInfo=false
            for _,id in ipairs(_MonsterSkillCatalogLogic:GetIds()) do
                ui.Filtered[1]={monster=true,sourceSkillKey=id}
                ui:RenderMonsterDetails()
                assert(string.find(labels['/Details'],'Lv.1',1,true))
                assert(string.find(labels['/Status'],'%',1,true) or string.find(labels['/Status'],'신규 드롭 없음',1,true)
                    or string.find(labels['/Status'],'획득 불가',1,true))
            end
            -- Normal boss: its own BASE row. Hidden/dimensional boss skills (2026-09-29, five per boss):
            -- the per-dungeon-grade BOSS_TIER_SKILL_STONE_CHANCE_BP column for that skill's grade.
            ui.Filtered[1]={monster=true,sourceSkillKey='skill_monster_boss_normal_mano'}
            ui.ShowDropInfo=true;ui:RenderMonsterDetails()
            assert(string.find(labels['/Details'],'기본 8% · 1개',1,true))
            -- 2026-10-03 regrade: root_crush is the hidden boss's EPIC (grade 3) skill, rift_slam the
            -- dimensional boss's RARE (grade 2) skill.
            ui.Filtered[1]={monster=true,sourceSkillKey='skill_monster_boss_hidden_stumpy__root_crush'}
            ui:RenderMonsterDetails()
            assert(string.find(labels['/Details'],'상급 20% · 1개',1,true))
            assert(string.find(labels['/Details'],'최상급 12% · 1개',1,true))
            ui.Filtered[1]={monster=true,sourceSkillKey='skill_monster_boss_dimensional_forest__rift_slam'}
            ui:RenderMonsterDetails()
            assert(string.find(labels['/Details'],'하급 12% · 1개',1,true))
            assert(string.find(labels['/Details'],'중급 30% · 1개',1,true))
            assert(labels['/Tier4']=='효과 설명')
            Environment={IsMakerPlay=function() return true end,IsPublishedPlay=function() return false end}
            Vector2=function(x,y) return {x=x,y=y} end
            sourceRows={}
            _SkillSourceCatalogLogic={GetAll=function() return sourceRows end}
            _UniqueSkillEvolutionCatalogLogic={GetIds=function() return {} end,GetSkillIds=function() return {} end}
            local mock={TextGUIRendererInputComponent={Text='old'},GetChildByName=function() return {} end}
            ui.Find=function() return mock end
            ui.ResetSession=function() end;ui.Filter=function() end
            ui.InitializeBoardVisuals=function() end; ui.ResetPlacement=function() end -- Board input is covered by skill_showcase_board_regression.py.
            -- Maker-only art editor port; its transforms/ownership are covered by art_simulator_regression.py.
            artOpens=0
            _SkillShowcaseArtEditorLogic={Open=function(_,root,ports) assert(root==mock and type(ports.Refresh)=='function'); artOpens=artOpens+1 end}
            ui.Query='old';ui:Open()
            assert(#ui.Entries==SKILL_COUNT and #sourceRows==0 and artOpens==1)
            assert(ui.FamilyIndex==2 and ui.Tier==0 and ui.Query=='' and mock.TextGUIRendererInputComponent.Text=='')
            ui:Open();assert(#ui.Entries==SKILL_COUNT and #sourceRows==0,'reopen duplicated cached source rows')
        ''')

    def test_every_catalog_skill_has_executable_effects_and_visuals(self):
        self.runlua('''
            local ids=V1_SKILL_IDS;assert(#ids==106)
            local active,passive=0,0
            for _,id in ipairs(ids) do
                setup()
                local rule=_MonsterSkillCatalogLogic:Get(id)
                local visual=_MonsterSkillCatalogLogic:GetPresentation(id)
                assert(visual.casterRuid~='' or visual.hitRuid~='',id)
                assert(_MonsterSkillCatalogLogic:Describe(id)~='',id)
                if rule.parameters.bossSkillOrder then
                    -- The new V2 effects are exercised by boss_skill_expansion_regression.
                elseif rule.kind=='ACTIVE' then
                    active=active+1;cast(rule.monsterId)
                    assert(#cues>0,id..' produced no effect')
                else
                    passive=passive+1
                    _CombatSkillCatalogLogic:ApplyPassiveEffect(a,rule.effects[1]);_MonsterSkillV2CombatLogic:Initialize(a)
                    assert(#a.monsterPassives==1,id)
                end
            end
            assert(active==93 and passive==13)
        ''')

    def test_mon06_monster_and_player_use_the_same_book_definition_in_combat(self):
        self.runlua('''
            local ids=V1_SKILL_IDS
            local frozen=_HeadlessCombatUnitTargetLogic:ResolveMonsterBookLoadout({
                monsterId='mon_slime',skill={id='OLD_PATTERN'},skills={{id='OLD_PATTERN'}}})
            assert(#frozen.skills==1 and frozen.skill.id=='OLD_PATTERN')
            for _,id in ipairs(ids) do
                local book=_SkillDefinitionCatalogLogic:GetSkill(id)
                -- Graded hidden/dimensional tier skills are fielded through bossSkillIds on the boss's book.
                local tier=book.tierGrade~=nil
                local loadout=_HeadlessCombatUnitTargetLogic:ResolveMonsterBookLoadout({
                    monsterId=book.monsterId,bookSkillId=tier and ('skill_monster_'..book.monsterId) or id,
                    bossSkillIds=tier and {id} or nil,skill={id='OLD_PATTERN'},skills={{id='OLD_PATTERN'}}})
                assert(loadout~=nil,id)
                if book.kind=='ACTIVE' then
                    local equipped=_CombatSkillCatalogLogic:GetHeadlessSkill(id)
                    assert(#loadout.skills==1 and loadout.skill.id==id,id)
                    assert(loadout.skills[1].effect.skillId==equipped.effect.skillId,id)
                    assert(loadout.skills[1].effect.parameters.coefficientBp==equipped.effect.parameters.coefficientBp,id)
                else
                    assert(#loadout.skills==0 and loadout.skill==nil,id)
                    assert(#loadout.modifiers.monsterPassives==1,id)
                    assert(loadout.modifiers.monsterPassives[1].skillId==book.effects[1].skillId,id)
                end
            end
            setup()
            local active=_HeadlessCombatUnitTargetLogic:ResolveMonsterBookLoadout({monsterId='mon_orange_mushroom',
                bookSkillId='skill_monster_mon_orange_mushroom'})
            b.resolvingSkill=active.skill
            _HeadlessCombatEffectLogic:ApplyEffect({source=b,target=a,effect=active.skill.effect,
                units=units,cues=cues,tick=1,rng={}})
            assert(a.hp==890,a.hp)
            setup()
            local passive=_HeadlessCombatUnitTargetLogic:ResolveMonsterBookLoadout({monsterId='mon_slime',
                bookSkillId='skill_monster_mon_slime'})
            b.modifiers=passive.modifiers
            _MonsterSkillV2CombatLogic:Initialize(b)
            _HeadlessCombatEffectLogic:ApplyDamageKindEffect(a,b,
                {kind='DAMAGE',coefficientBp=20000,damageType='PHYSICAL'},units,{},cues,1,{},10000)
            assert(b.hp==800 and b.shieldStacks[1].amount==60,b.hp)
        ''')

    def install_elite_entry_encounter(self):
        self.h.load_class('DungeonCombatCatalogLogic', only={'BuildDungeonCombatEncounter', 'ApplyEliteEncounterDamage'})
        self.runlua('''
            local catalog=_DungeonCombatCatalogLogic
            _CombatRuntimeCatalogLogic.EnsureLoaded=function() return true end
            _CombatRuntimeCatalogLogic.GetDungeonEliteDamageDoneBp=function() return 6789 end
            _CombatDefinitionRepositoryLogic={EnsureLoaded=function() return true end}
            _DungeonContentRepositoryLogic={EnsureLoaded=function() return true end,
                NormalizeContentTheme=function(_,theme) return theme end,
                GetContentTheme=function() return {combatElement='',monsterDodgeBonusBp=0} end,
                GetDungeonMonsterPool=function() return {{},{},{}} end,
                GetDungeonHiddenBossPool=function() return {{},{},{}} end,
                GetDungeonDimensionalBossPool=function() return {{},{},{}} end}
            _DimensionalInvasionCatalogSupportLogic={GetMonsterPool=function() return {{},{},{}} end,
                IsInvadingMonster=function() return invading==true end}
            catalog.SelectDungeonEncounterMonsters=function(_,dungeon,kind,seed,role)
                return {{monsterId='MAIN',monsterRole=role},
                    {monsterId='MINION',monsterRole='NORMAL'}}
            end
            catalog.MonsterDefinition=function() return {} end
            -- Explicit construction/scaling ports isolate the production encounter entry boundary.
            catalog.BuildDungeonMonsterFromDefinition=function(_,definition,selection)
                return {attack=101,magic=81,maxHp=333,defense=13,resist=15,
                    physicalReductionBp=physical or 2701,magicReductionBp=magical or 2303,
                    elite=true,speedPerTick=99,statusReductionBp=3000}
            end
            catalog.ScaleMonsterByBp=function() end
            catalog.GetDungeonBp=function() return 10000 end
            catalog.ApplyDungeonRoleStats=function() end
            catalog.BuildThemeElementDefense=function() return {} end
        ''')

    def test_elite_entry_damage_multipliers_preserve_stats_only_for_elite_role(self):
        self.install_elite_entry_encounter()
        self.runlua('''
            assert(_CombatRuntimeCatalogLogic:GetInteger('DUNGEON_ELITE_ENTRY_DAMAGE_DONE_BP')==5000)
            assert(_CombatRuntimeCatalogLogic:GetInteger('DUNGEON_ELITE_ENTRY_DAMAGE_TAKEN_BP')==15000)
            for _,invader in ipairs({false,true}) do
                invading=invader
                local result=_DungeonCombatCatalogLogic:BuildDungeonCombatEncounter(
                    'DUN_LOW_FOREST','ELITE',42,1,'FOREST','',invader)
                local elite,normal=result.monsters[1],result.monsters[2]
                assert(elite.attack==101 and elite.magic==81)
                assert(elite.physicalReductionBp==2701 and elite.magicReductionBp==2303)
                assert(elite.defense==13 and elite.resist==15)
                assert(elite.entryDamageDoneBp==(invader and 5000 or 6789))
                assert(elite.entryDamageTakenBp==(invader and 15000 or 10000))
                assert(elite.maxHp==333 and elite.speedPerTick==99 and elite.statusReductionBp==3000)
                assert(normal.attack==101 and normal.magic==81)
                assert(normal.physicalReductionBp==2701 and normal.magicReductionBp==2303)
                assert(normal.defense==13 and normal.resist==15)
                assert(normal.entryDamageDoneBp==nil and normal.entryDamageTakenBp==nil)
            end
            for _,role in ipairs({'MONSTER','BOSS','HIDDEN_BOSS','DIMENSIONAL_BOSS'}) do
                local result=_DungeonCombatCatalogLogic:BuildDungeonCombatEncounter(
                    'DUN_LOW_FOREST',role,42,1,'FOREST','',false)
                assert(result.monsters[1].physicalReductionBp==2701)
                assert(result.monsters[1].magicReductionBp==2303)
                assert(result.monsters[1].attack==101)
            end
        ''')

    def test_elite_entry_preserves_zero_defense(self):
        self.install_elite_entry_encounter()
        self.runlua('''
            physical=0;magical=0
            local result=_DungeonCombatCatalogLogic:BuildDungeonCombatEncounter(
                'DUN_LOW_FOREST','ELITE',42,1,'FOREST','',false)
            assert(result.monsters[1].physicalReductionBp==0 and result.monsters[1].magicReductionBp==0)
        ''')

    def test_mon06_real_monster_assembly_replaces_legacy_patterns(self):
        self.h.classes.pop('HeadlessCombatUnitTargetLogic')
        self.h.load_class('HeadlessCombatUnitTargetLogic',
                          only={'ResolveMonsterBookLoadout', 'AppendMonsterUnits', 'AppendBossExtraSkill', 'BuildBossTierLoadout'})
        self.h.load_class('DungeonCombatCatalogLogic', only={'BuildDungeonMonsterFromDefinition', 'BuildCanonicalMonsterSkills'})
        self.runlua('''
            _CombatSpatialCatalogLogic={ GetDeploymentRules=function() return authoredCombatDeployment end,GetInteger=function() return 1 end}
            _DimensionalInvasionCatalogSupportLogic={IsInvadingMonster=function() return false end}
            _HeadlessCombatLoadoutCatalogLogic={BuildMonsterBasicSkill=function()
                return {id='BASIC',targetRule='NEAREST'} end}
            local source={sourceGradeOrder=1,hp=1000,attack=100,attackKind='MELEE',
                damageType='PHYSICAL',monsterKind='NORMAL',basicAttack={selector='NEAREST_ENEMY'}}
            local activeSpec=_DungeonCombatCatalogLogic:BuildDungeonMonsterFromDefinition(source,
                {monsterId='mon_orange_mushroom',monsterRole='NORMAL'},1,1,'')
            local passiveSpec=_DungeonCombatCatalogLogic:BuildDungeonMonsterFromDefinition(source,
                {monsterId='mon_slime',monsterRole='NORMAL'},2,1,'')
            assert(activeSpec.bookSkillId=='skill_monster_mon_orange_mushroom' and #activeSpec.skills==0)
            assert(passiveSpec.bookSkillId=='skill_monster_mon_slime' and #passiveSpec.skills==0)
            local units={}
            _HeadlessCombatUnitTargetLogic:AppendMonsterUnits(units,
                {monsters={activeSpec,passiveSpec}},'MONSTER',1000,500,10000)
            assert(#units==2)
            assert(#units[1].skills==1 and units[1].skill.id=='skill_monster_mon_orange_mushroom')
            assert(units[1].skills[1].effect.skillId=='skill_monster_mon_orange_mushroom')
            assert(#units[2].skills==0 and units[2].skill==nil)
            assert(units[2].modifiers.monsterPassives[1].skillId=='skill_monster_mon_slime')
            for _,bookId in ipairs(V1_SKILL_IDS) do
                local book=_MonsterSkillCatalogLogic:Get(bookId)
                local spec=_DungeonCombatCatalogLogic:BuildDungeonMonsterFromDefinition(source,
                    {monsterId=book.monsterId,monsterRole='NORMAL'},1,1,'')
                local assembled={}
                assert(_HeadlessCombatUnitTargetLogic:AppendMonsterUnits(assembled,
                    {monsters={spec}},'MONSTER',1000,500,10000),bookId)
                assert(#assembled==1,bookId)
                if book.kind=='ACTIVE' then
                    assert(#assembled[1].skills==1 and assembled[1].skills[1].id==bookId,bookId)
                else
                    assert(#assembled[1].skills==0 and assembled[1].modifiers.monsterPassives[1].skillId==bookId,bookId)
                end
            end
            local invalid={id='M03',monsterId='mon_slime',bookSkillId='skill_monster_mon_wrong',
                maxHp=1000,attack=100}
            local retained={}
            assert(not _HeadlessCombatUnitTargetLogic:AppendMonsterUnits(retained,
                {monsters={activeSpec,invalid}},'MONSTER',1000,500,10000))
            assert(#retained==0,'invalid book must not publish a partial monster team')
        ''')

    def test_multi_hit_and_iframe_and_miss(self):
        self.runlua('''
            setup();cast('mon_octopus');assert(b.hp==850,b.hp)
            cast('mon_octopus');assert(b.hp==850,'new cast must respect iframe')
            setup();forceMiss=true;cast('mon_fire_boar');assert(b.hp==1000 and next(b.monsterDots)==nil)
        ''')

    def test_dot_runs_three_times_without_passive_recursion(self):
        self.runlua('''
            setup();cast('mon_fire_boar');local hp=b.hp
            for tick=2,31 do _MonsterSkillV2CombatLogic:TickIncomingEffects(units,cues,tick,{}) end
            assert(b.hp==hp-60,b.hp);assert(next(b.monsterDots)==nil)
        ''')

    def test_primary_control_boss_immunity_and_lockout(self):
        self.runlua('''
            setup();b.boss=true;cast('mon_krilla');assert(b.statuses.STUN==nil and b.hp<1000)
            setup();cast('mon_krilla');assert(b.statuses.STUN~=nil)
            b.statuses.STUN=nil;cast('mon_krilla',10);assert(b.statuses.STUN==nil,'control immunity window')
            setup();local c=unit('C','MONSTER');table.insert(units,c)
            local skill=cast('boss_mix_golem')
            _HeadlessCombatEffectLogic:ApplyEffect({source=a,target=c,effect=skill.effect,units=units,cues=cues,tick=1})
            assert(b.statuses.STUN~=nil and c.statuses.STUN==nil)
        ''')

    def test_low_hp_heal_once_and_no_revive(self):
        self.runlua('''
            setup('mon_fire_pyrope');a.hp=300
            _MonsterSkillV2CombatLogic:TickIncomingEffects(units,cues,1,{});assert(a.hp==450,a.hp)
            a.hp=300;_MonsterSkillV2CombatLogic:TickIncomingEffects(units,cues,2,{});assert(a.hp==300)
            setup('mon_fire_pyrope');a.hp=0;_MonsterSkillV2CombatLogic:TickIncomingEffects(units,cues,1,{});assert(a.hp==0)
        ''')

    def test_frozen_passive_healing_does_not_borrow_a_later_action_tag(self):
        self.use_production_tag_policy()
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/SkillCatalogData.csv').open(encoding='utf-8-sig', newline='') as source:
            lucky = next(row for row in csv.DictReader(source) if row['skillId'] == 'skill_lucky_heal')
        self.h.lua.globals().laterLuckySkill = self.h.lua.table_from(
            {'id': lucky['skillId'], 'tags': json.loads(lucky['tagsJson'])}, recursive=True)
        frozen = json.loads((ROOT / 'tools/msw/fixtures/monster_skill_v1_effects.json').read_text(encoding='utf-8'))
        cases = []
        for skill_id, row in frozen.items():
            parameters = json.loads(row['parametersJson'])
            if parameters.get('passive') in {'LOW_HEAL', 'LOW_HEAL_SHIELD'}:
                cases.append({'id': skill_id, 'heal': 1000 * parameters['healBp'] // 10000})
        self.assertEqual(len(cases), 2)
        self.h.lua.globals().frozenHealCases = self.h.lua.table_from(cases, recursive=True)
        self.runlua('''
            for _,case in ipairs(frozenHealCases) do
                for _,laterLucky in ipairs({false,true}) do
                    setup(string.sub(case.id,#'skill_monster_'+1))
                    a.hp=300;a.modifiers.luckySkillEffectBp=5000
                    a.resolvingSkill=laterLucky and laterLuckySkill or {id='UNRELATED',tags={}}
                    local current=a.resolvingSkill
                    local state=a.monsterPassives[1]
                    local parameters=_HttpService:JSONEncode(state.p)
                    _MonsterSkillV2CombatLogic:TickIncomingEffects(units,cues,1,{})
                    assert(a.hp==300+case.heal,'frozen passive healing borrowed an unrelated action tag: '..a.hp)
                    assert(state.used and a.resolvingSkill==current)
                    assert(_HttpService:JSONEncode(state.p)==parameters)
                    local count=#cues
                    a.hp=300;_MonsterSkillV2CombatLogic:TickIncomingEffects(units,cues,2,{})
                    assert(a.hp==300 and #cues==count,'a consumed passive must not heal twice')
                    setup(string.sub(case.id,#'skill_monster_'+1))
                    a.hp=0;a.resolvingSkill=laterLuckySkill
                    _MonsterSkillV2CombatLogic:TickIncomingEffects(units,cues,1,{})
                    assert(a.hp==0 and not a.monsterPassives[1].used)
                end
            end
        ''')

    def use_production_tag_policy(self):
        definition_port = self.h.lua.globals()._SkillDefinitionCatalogLogic
        tag_policy = self.h.load_class('SkillDefinitionCatalogLogic', only={'HasNormalizedTag'})
        self.h.lua.globals()._SkillDefinitionCatalogLogic = definition_port
        definition_port['HasNormalizedTag'] = tag_policy['HasNormalizedTag']

    def test_legacy_dot_keeps_origin_tags_and_live_offense_without_repeating_pulses(self):
        self.use_production_tag_policy()
        self.runlua('''
            local formulaPort=_CombatDamageCalculationLogic.ResolveDamageKindModifiers
            _CombatDamageCalculationLogic.ResolveDamageKindModifiers=function(self,source,target,effect,rng,bp)
                -- Only native formula transport is ported; tag arithmetic stays production-owned.
                local normalized=self:ResolveDamageEffect(source,effect)
                return formulaPort(self,source,target,normalized,rng,bp)
            end
            _HeadlessCombatDamageResolutionLogic.ResolveDamageKindModifiers=function(self,...)
                return _CombatDamageCalculationLogic:ResolveDamageKindModifiers(...)
            end
            for _,missing in ipairs({false,true}) do
                for _,originalLucky in ipairs({false,true}) do
                    for _,laterLucky in ipairs({false,true}) do
                        setup()
                        local skill=_CombatSkillCatalogLogic:GetHeadlessSkill('skill_monster_mon_fire_boar')
                        skill.tags=originalLucky and {'LuCkY'} or {}
                        local parameters=_HttpService:JSONEncode(skill.effect.parameters)
                        a.resolvingSkill=skill;a.modifiers.luckySkillEffectBp=5000
                        _HeadlessCombatEffectLogic:ApplyEffect({source=a,target=b,effect=skill.effect,units=units,cues=cues,tick=1,rng={}})
                        local dot=b.monsterDots[a.id..':'..skill.id]
                        assert(dot~=nil)
                        if missing then
                            dot.actionSkill=nil
                            dot=_HttpService:JSONDecode(_HttpService:JSONEncode(dot))
                            b.monsterDots[a.id..':'..skill.id]=dot
                        end
                        local later={id='LATER',tags=laterLucky and {'lucky'} or {}}
                        a.resolvingSkill=later
                        -- Original action tags may mutate after launch; DOT keeps a detached copy.
                        skill.tags={'lucky','ambush'}
                        local hp=b.hp
                        a.magic=200
                        local expected=math.floor(200*dot.coefficientBp/10000)
                        if originalLucky and not missing then expected=math.floor(expected*1.5) end
                        for _,tick in ipairs({11,21,31}) do
                            _MonsterSkillV2CombatLogic:TickIncomingEffects(units,cues,tick,{})
                            assert(b.hp==hp-expected,'DOT borrowed a later action or lost original tags: '..(hp-b.hp))
                            hp=b.hp
                            local count=#cues
                            _MonsterSkillV2CombatLogic:TickIncomingEffects(units,cues,tick,{})
                            assert(b.hp==hp and #cues==count,'one DOT pulse cannot execute twice')
                        end
                        assert(next(b.monsterDots)==nil and a.resolvingSkill==later)
                        assert(_HttpService:JSONEncode(skill.effect.parameters)==parameters)
                    end
                end
            end
            setup()
            local skill=_CombatSkillCatalogLogic:GetHeadlessSkill('skill_monster_mon_fire_boar')
            skill.tags={};skill.effect.originSkill={id='EXPLICIT_ORIGIN',tags={'lucky'}}
            a.resolvingSkill=skill;a.modifiers.luckySkillEffectBp=5000
            _HeadlessCombatEffectLogic:ApplyEffect({source=a,target=b,effect=skill.effect,units=units,cues=cues,tick=1,rng={}})
            local dot=b.monsterDots[a.id..':'..skill.id]
            assert(dot.actionSkill.id=='EXPLICIT_ORIGIN')
            skill.effect.originSkill.tags={};a.resolvingSkill={id='UNRELATED',tags={}}
            local hp=b.hp
            _MonsterSkillV2CombatLogic:TickIncomingEffects(units,cues,11,{})
            assert(b.hp==hp-30,'explicit original metadata must win and stay detached')
        ''')

    def test_first_hit_guard_then_shield(self):
        self.runlua('''
            setup('mon_krapi')
            local e={kind='DAMAGE',coefficientBp=10000,damageType='PHYSICAL'}
            _HeadlessCombatEffectLogic:ApplyDamageKindEffect(b,a,e,units,{},cues,1,{},10000)
            assert(a.hp==935,a.hp);assert(a.shieldStacks[1].amount==60)
            _HeadlessCombatEffectLogic:ApplyDamageKindEffect(b,a,e,units,{},cues,4,{},10000)
            assert(a.hp==895,a.hp)
        ''')

    def test_store_release_and_derived_exclusion(self):
        self.runlua('''
            setup('mon_iron_mutt')
            _HeadlessCombatEffectLogic:ApplyDamageKindEffect(b,a,{kind='DAMAGE',coefficientBp=20000,damageType='PHYSICAL'},units,{},cues,1,{},10000)
            assert(a.monsterPassives[1].stored==40)
            _HeadlessCombatEffectLogic:ApplyDamageKindEffect(a,b,{kind='DAMAGE',coefficientBp=10000,damageType='PHYSICAL'},units,{},cues,2,{},10000)
            assert(b.hp==860,b.hp);assert(a.monsterPassives[1].stored==0)
        ''')

    def test_support_shield_and_slow_resistance(self):
        self.runlua('''
            setup('mon_ruins_blin');local s=cast('mon_stige')
            _MonsterSkillV2PassiveLogic:AfterSupportAction(a,s,units,cues,1);assert(#a.shieldStacks==1)
            _MonsterSkillV2PassiveLogic:AfterSupportAction(a,s,units,cues,2);assert(#a.shieldStacks==1)
            setup('mon_coolie_zombie');a.hp=300
            _HeadlessCombatEffectLogic:ApplyStatusKindEffect(b,a,{statusId='SLOW',durationTicks=50,magnitudeBp=2500},cues,1,10000)
            assert(a.statuses.SLOW.expireTick==31,a.statuses.SLOW.expireTick)
        ''')

    def test_visual_ruids_are_exclusive_and_duplicate_is_rejected(self):
        self.runlua('''
            local owners={}
            for _,id in ipairs(_MonsterSkillCatalogLogic:GetIds()) do
                local r=_MonsterSkillCatalogLogic:Get(id)
                for _,key in ipairs({'casterRuid','hitRuid','iconRuid'}) do
                    local value=r[key]
                    if value~='' then
                        assert(owners[value]==nil or owners[value]==id)
                        owners[value]=id
                    end
                end
            end
            _MonsterSkillCatalogLogic.Rules=nil
        ''')
        rows = self.rows['MonsterSkillData']
        rows[1]['iconRuid'] = rows[0]['casterRuid']
        self.runlua("assert(not _MonsterSkillCatalogLogic:EnsureLoaded());assert(_MonsterSkillCatalogLogic.Rules==nil)")

    def test_catalog_atomic_reject_and_copy(self):
        self.runlua('''
            local a=_MonsterSkillCatalogLogic:GetIds();a[1]='BAD';assert(_MonsterSkillCatalogLogic:GetIds()[1]~='BAD')
            local r=_MonsterSkillCatalogLogic:Get('skill_monster_mon_slime');r.parameters.shieldBp=9999
            assert(_MonsterSkillCatalogLogic:Get(r.id).parameters.shieldBp==600)
            _MonsterSkillCatalogLogic.Rules=nil
        ''')
        self.rows['MonsterSkillData'][0]['parametersJson']='{"hits":999}'
        self.runlua("assert(not _MonsterSkillCatalogLogic:EnsureLoaded());assert(_MonsterSkillCatalogLogic.Rules==nil)")

    def test_mastery_does_not_mutate_catalog(self):
        self.runlua('''
            local r=_CombatSkillCatalogLogic:GetHeadlessSkill('skill_monster_mon_octopus')
            local scaled=_SkillMasteryScalingLogic:ScaleNode(r.effect,12000,10500)
            assert(scaled.parameters.coefficientBp==18000)
            assert(r.effect.parameters.coefficientBp==15000)
            assert(scaled.parameters.hits==3)
        ''')

    def test_showcase_monster_filters_search_and_passives(self):
        self.runlua('''
            local ui=_SkillShowcaseUILogic
            ui.StopPlayback=function() end;ui.Label=function() end;ui.Select=function() end
            ui.Find=function() return {} end;ui.RenderList=function() end;ui.RenderControls=function() end
            ui.Entries={};ui.FamilyIndex=2;ui.Tier=0;ui.Query=''
            for _,id in ipairs(_MonsterSkillCatalogLogic:GetIds()) do
                local r=_MonsterSkillCatalogLogic:Get(id)
                -- Same entry shape as SkillShowcaseUILogic:Open() (family key + tier 1).
                table.insert(ui.Entries,{monster=true,sourceSkillId=id,sourceSkillKey=id,displayName=r.name,
                    monsterName=r.monsterName,family='MONSTER',tier=1,skillKind=r.kind,skillType=r.skillType,
                    grade=r.grade,animationCount=2})
            end
            ui:Filter();assert(#ui.Filtered==SKILL_COUNT)
            ui.Tier=2;ui:Filter();assert(#ui.Filtered==PASSIVE_COUNT)
            ui.Tier=0;ui.Query='주황버섯';ui:Filter();assert(#ui.Filtered==1)
        ''')

    def test_production_catalog_registration_uses_monster_reward_pools(self):
        for name in ['ValidationResultLogic','SkillCatalogCodecLogic','SkillGrowthRuleCatalogLogic',
                     'UniqueSkillEvolutionCatalogLogic','SkillDefinitionCatalogLogic']:
            self.h.load_class(name)
        self.runlua('''
            _SkillSourceCatalogLogic={EnsureFirstJobUniqueSkills=function() return true end,
                GetFirstJobUnique=function() return nil end, GetFirstJobUniqueIds=function() return {} end}
            assert(_SkillDefinitionCatalogLogic:EnsureLoaded(),'combined catalog must load atomically')
            assert(#_SkillDefinitionCatalogLogic:GetSlotSkillIds()==SKILL_COUNT)
            local count=0
            for _,grade in ipairs({'COMMON','RARE','EPIC','LEGENDARY','ULTIMATE'}) do
                local pool=_SkillDefinitionCatalogLogic:GetSkillIdsByGrade(grade)
                count=count+#pool
                for _,id in ipairs(pool) do assert(_MonsterSkillCatalogLogic:Get(id)~=nil) end
            end
            assert(count==#_MonsterSkillCatalogLogic:GetAcquisitionIds(),'each acquirable monster skill must belong to exactly one grade pool')
            assert(_CombatSkillCatalogLogic:ValidateAllEffects())
            assert(_CombatSkillCatalogLogic:GetHeadlessSkill('MONSTER_mon_orange_mushroom').id=='skill_monster_mon_orange_mushroom')
        ''')

    def load_drop_catalog(self):
        for name in ['ValidationResultLogic', 'MasterDataValueLogic',
                     'DungeonContentRepositoryParseLogic', 'DungeonContentRepositoryLoaderLogic',
                     'ManualProgressionCargoSupportLogic', 'SettlementRewardSupportLogic',
                     'DimensionalInvasionDomainLogic', 'ExplorationDefeatedMonsterRewardDomainLogic',
                     'BossSkillLoadoutPolicyLogic']:
            self.h.load_class(name)
        tier_bosses = {}
        for pool_name, role in (('DungeonHiddenBossPoolData', 'HIDDEN_BOSS'),
                                ('DungeonDimensionalBossPoolData', 'DIMENSIONAL_BOSS')):
            with (ROOT / 'RootDesk/MyDesk/Data/Catalogs' / (pool_name + '.csv')).open(encoding='utf-8-sig', newline='') as stream:
                for row in csv.DictReader(stream):
                    tier_bosses[row['monsterId']] = role
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/SettlementRuleData.csv').open(encoding='utf-8-sig', newline='') as stream:
            tier_json = next(r['jsonValue'] for r in csv.DictReader(stream) if r['ruleId'] == 'BOSS_TIER_SKILL_STONE_CHANCE_BP')
        self.h.lua.globals().TIER_BOSSES = self.h.lua.table_from(tier_bosses)
        self.h.lua.globals().TIER_RATES = self.h.lua.table_from(
            {role: self.h.lua.table_from({grade: self.h.lua.table_from(values) for grade, values in grades.items()})
             for role, grades in json.loads(tier_json).items()})
        self.runlua('''
            _ResourceLedgerCatalogLogic={DynamicStackableSkillId=function(self,id)
                return string.match(id,'^skill_stone%.(.+)$') or '' end}
            dropState={Monsters={},DungeonHiddenBossPools={},DungeonDimensionalBossPools={}}
            local data=_DataService:GetTable('MonsterFullData')
            for row=1,data:GetRowCount() do
                dropState.Monsters[data:GetCell(row,'monsterId')]={monsterKind=data:GetCell(row,'monsterKind'), experienceByGrade={}}
            end
            assert(_DungeonContentRepositoryLoaderLogic:BuildMonsterDropEntries(dropState,
                _DataService:GetTable('MonsterDropData'),_DataService:GetTable('SkillCatalogData')).ok)
            _DungeonContentRepositoryLogic={
                GetMonsterDropEntries=function(self,id,context) return dropState.MonsterDropEntries[id][context] end,
                GetMonsterDefinition=function(self,id) return dropState.Monsters[id] end,
                GetDungeonMonsterPool=function() return {} end,
                IsTierBossMonster=function(self,id) return TIER_BOSSES[id]~=nil end}
            _DungeonCatalogLogic={GetDungeon=function() return {dungeonId='DUN_TEST',gradeOrder=4,themeId='FOREST'} end}
            _DungeonExperienceLogic={RecordMonsterBattle=function() end}
            -- Elite-node drop bonus lookup (ResolveEventDropBonusBp): these runs have no node, so no bonus.
            _ExplorationRunQueryLogic={GetNodeForRun=function() return nil end,GetEncounterForRun=function() return nil end}
            _DimensionalInvasionCatalogSupportLogic={IsInvadingMonster=function(self,id)
                return string.sub(id or '',1,8)=='invader_' end}
            _ManualRewardSummaryDomainLogic={AddRecoveredResources=function() end}
            _ExplorationRuleCatalogLogic={GetInteger=function() return 10000 end}
            _DungeonExplorationRulesLogic={GetRareRewardChanceBp=function(self,s,c) return c end}
            _ResourceEconomyCatalogLogic={GetSettlementNumber=function() return 1000 end,
                GetSettlementJson=function(self,key) return key=='BOSS_TIER_SKILL_STONE_CHANCE_BP' and TIER_RATES or nil end,
                NormalizeSettlementGrade=function(self, grade) return string.upper(grade or "") end,
                ResolveSettlementContributionRateBp=function() return 10000 end}
            _SettlementRewardPolicyLogic={StableRewardRoll=function(self,run,salt,range)
                if string.find(salt,':quantity',1,true) then return 0 end
                return testRoll or 0 end, RetainDiscreteDrop=function() return true end,
                ApplyThemeDropRateBp=function(self,chance) return chance end}
            _ManaStoneGradeUpDropPolicyLogic={RollForDefeatedMonster=function() return nil end}
            _DeterministicRandomLogic={HashV1=function() return 9999 end}
        ''')

    def test_authored_book_rates_match_gdd(self):
        # 2026-09-28: BASE book 2% for NORMAL/ELITE kinds, 8% for BOSS kinds (tools/msw/builders/lib/monster_skill_drops.cjs).
        self.load_drop_catalog()
        rates = {'NORMAL': 200, 'ELITE': 200, 'BOSS': 800}
        monsters = {r['monsterId']:r for r in self.rows['MonsterFullData']}
        skills = {r['skillId']:r for r in SKILL_ROWS}
        books = [r for r in self.rows['MonsterDropData'] if r['itemKind']=='SKILL_STONE']
        base = [r for r in books if r['dropContext']=='BASE']
        named_bosses = {r['monsterId'] for r in SKILL_ROWS
                        if json.loads(r['parametersJson']).get('bossSkillOrder')}
        self.assertEqual(len(named_bosses), 9)
        self.assertEqual(len(base), len(monsters) - len(named_bosses))
        self.assertEqual(len({r['itemTemplateId'] for r in books}), len(monsters) - len(named_bosses) + 45)
        for row in books:
            if row['entryId'].startswith('boss_skill_'):
                self.assertEqual(int(row['chanceBp']),200)
                continue
            self.assertEqual(row['itemTemplateId'], 'skill_stone.skill_monster_'+row['monsterId'])
            if row['dropContext']=='BASE':
                monster = monsters[row['monsterId']]
                skill = skills[row['itemTemplateId'][len('skill_stone.'):]]
                rate = 0 if skill['acquisitionEnabled'] == 'false' else rates[monster['monsterKind']]
                self.assertEqual(int(row['chanceBp']), rate, row['monsterId'])
                self.assertEqual((row['minQuantity'],row['maxQuantity'],row['minGradeOrder']), ('1','1','1'))

    def test_drop_catalog_rejects_wrong_monsters_book(self):
        self.load_drop_catalog()
        row = next(r for r in self.rows['MonsterDropData'] if r['monsterId']=='mon_slime' and r['itemKind']=='SKILL_STONE')
        row['itemTemplateId'] = 'skill_stone.skill_monster_mon_orange_mushroom'
        self.runlua('''assert(not _DungeonContentRepositoryLoaderLogic:BuildMonsterDropEntries(dropState,
            _DataService:GetTable('MonsterDropData'),_DataService:GetTable('SkillCatalogData')).ok)''')

    def test_drop_roll_boundaries_all_monsters_and_invasion_isolation(self):
        self.load_drop_catalog()
        self.h.lua.globals().MONSTER_COUNT = len(self.rows['MonsterFullData'])
        self.runlua('''
            local count=0
            for id,groups in pairs(dropState.MonsterDropEntries) do
                local book=nil
                for _,entry in ipairs(groups.BASE or {}) do if entry.itemKind=='SKILL_STONE' then
                    assert(book==nil);book=entry
                    assert(entry.itemTemplateId=='skill_stone.skill_monster_'..id)
                end end
                count=count+1
                local tierRole=TIER_BOSSES[id]
                local source={monsterId=id,dropContext='BASE',battleKey='test',rewardBp=10000,
                    encounterKind=tierRole or 'MONSTER',skillBooksOnly=true}
                local party={bossContributionBp=10000,monsterDropSources={source}}
                testRoll=book and book.chanceBp-1 or 0
                local items={};_ManualProgressionCargoSupportLogic:AppendAuthoredMonsterDrops(items,{},party,10000,10000)
                if tierRole then
                    -- 2026-09-29 five-skill hidden/dimensional bosses author no BASE book; their stones come only
                    -- from the tier source, so a non-tier source of the same boss never pays a book.
                    assert(book==nil,id..' tier boss authored BASE book')
                    assert(#items==0,id..' tier boss authored book rolled')
                else
                    assert(book,id)
                    assert(#items==1 and items[1].skillId=='skill_monster_'..id and items[1].quantity==1,id)
                    testRoll=book.chanceBp
                    items={};_ManualProgressionCargoSupportLogic:AppendAuthoredMonsterDrops(items,{},party,10000,10000)
                    assert(#items==0,id..' inclusive threshold')
                end
            end
            assert(count==MONSTER_COUNT,count)
            local party={};local run={dungeonId='DUN_TEST'}
            _SettlementRewardSupportLogic:RecordDefeatedMonsterDrops(party,
                {winner='MONSTER',defeatedMonsterIds={'invader_g1_scout'}},
                {battleKey='invasion',encounterKind='MONSTER'},run)
            assert(#party.monsterDropSources==1 and party.monsterDropSources[1].skillBooksOnly)
            _SettlementRewardSupportLogic:RecordDefeatedMonsterDrops(party,
                {winner='PARTY',defeatedMonsterIds={'boss_dimensional_forest'}},
                {battleKey='dimension',encounterKind='DIMENSIONAL_BOSS'},run)
            assert(#party.monsterDropSources==2 and party.monsterDropSources[2].tierRole=='DIMENSIONAL_BOSS')
            _SettlementRewardSupportLogic:RecordDefeatedMonsterDrops(party,
                {winner='PARTY',defeatedMonsterIds={'boss_dimensional_forest'}},
                {battleKey='dimension',encounterKind='DIMENSIONAL_BOSS'},run)
            assert(#party.monsterDropSources==2,'duplicate battle source')
            testRoll=0;local items={}
            _ManualProgressionCargoSupportLogic:AppendAuthoredMonsterDrops(items,run,party,10000,10000)
            -- TOP dungeon: invader book + every carried dimensional tier skill (g1..g3 + ultimate).
            local expected=1+#_BossSkillLoadoutPolicyLogic:ResolveTierSkills('boss_dimensional_forest',4)
            assert(#items==expected,#items..' vs '..expected)
            for _,item in ipairs(items) do assert(item.kind=='SKILL_STONE','currency paid twice') end
        ''')

    def test_hidden_boss_tier_books_follow_dungeon_grade_and_repeat_rules(self):
        self.load_drop_catalog()
        self.runlua('''
            local party={bossContributionBp=10000}
            _SettlementRewardSupportLogic:RecordDefeatedMonsterDrops(party,
                {winner='PARTY',defeatedMonsterIds={'boss_hidden_stumpy'}},
                {battleKey='hidden',encounterKind='HIDDEN_BOSS'}, {dungeonId='DUN_TEST'})
            assert(#party.monsterDropSources==3)
            for _,s in ipairs(party.monsterDropSources) do s.skillBooksOnly=true end
            -- 2026-10-03: a hidden boss owns five bossSkillOrder skills, one per grade (slot N = grade N), and
            -- carries only those up to BOSS_TIER_SKILL_MAX_GRADE_<dungeon grade> (LOW 3, MID 4, HIGH 4, TOP 5),
            -- in slot order. Each carried skill rolls once with the role x dungeon grade x skill grade rate.
            local owned=_MonsterSkillCatalogLogic:GetMonsterIds('boss_hidden_stumpy')
            assert(#owned==5)
            for slot,id in ipairs(owned) do
                local rule=_MonsterSkillCatalogLogic:Get(id)
                assert(rule.parameters.bossSkillOrder==slot,id)
                assert(rule.grade==({'COMMON','RARE','EPIC','LEGENDARY','ULTIMATE'})[slot],id..' '..rule.grade)
            end
            local caps={3,4,4,5}
            for grade=1,4 do
                _DungeonCatalogLogic.GetDungeon=function() return {dungeonId='DUN_TEST',gradeOrder=grade,themeId='FOREST'} end
                testRoll=0;local items={}
                _ManualProgressionCargoSupportLogic:AppendAuthoredMonsterDrops(items,{dungeonId='DUN_TEST'},party,10000,10000)
                local carried=_BossSkillLoadoutPolicyLogic:ResolveTierSkills('boss_hidden_stumpy',grade)
                assert(#carried==caps[grade],'grade '..grade..' carried '..#carried)
                assert(#items==#carried,'grade '..grade..' items '..#items)
                local seen,expected={},{}
                for index,entry in ipairs(carried) do
                    assert(entry.skillId==owned[index] and entry.gradeOrder==index,'grade '..grade..' slot order '..entry.skillId)
                    assert(entry.gradeOrder<=caps[grade],entry.skillId)
                    assert(TIER_RATES.HIDDEN_BOSS[tostring(grade)][entry.gradeOrder]>0,entry.skillId)
                    expected[entry.skillId]=true
                end
                for _,item in ipairs(items) do
                    assert(expected[item.skillId],item.skillId)
                    assert(not seen[item.skillId]);seen[item.skillId]=true
                end
            end
            local chance=_ManualProgressionCargoSupportLogic:ResolveAuthoredMonsterDropChanceBp({},
                {encounterKind='MONSTER',rewardBp=5000},{itemKind='SKILL_STONE',chanceBp=400},10000,{},false)
            assert(chance==0,'repeat encounter book exclusion changed')
            local items={}
            _ManualProgressionCargoSupportLogic:AppendAuthoredMonsterDropsForBattle(items,{},party,10000,10000,'other')
            assert(#items==0,'battle filter bypassed')
            _SettlementRewardPolicyLogic.RetainDiscreteDrop=function() return false end
            _ManualProgressionCargoSupportLogic:AppendAuthoredMonsterDrops(items,{},party,0,10000)
            assert(#items==0,'failed retention paid book')
        ''')

    def test_all_books_grant_and_learn_same_skill_once(self):
        self.test_production_catalog_registration_uses_monster_reward_pools()
        for name in ['SettlementRewardSupportLogic','PlayerInventorySupportLogic','SkillLoadoutPolicyLogic']:
            self.h.load_class(name)
        # Settlement grants now filter dungeon-only identities through the authored catalog predicate.
        self.h.load_class('InventoryOperationCatalogLogic', {'IsDungeonOnlyItem', 'IsDungeonOnlyFlower'})
        self.runlua('''
            for _,id in ipairs(_MonsterSkillCatalogLogic:GetIds()) do
                local inv={items={},stackables={},appliedOps={},dataVersion=1,capacity=10}
                local cargo={items={{kind='SKILL_STONE',skillId=id,templateId='skill_stone.'..id,quantity=1}}}
                assert(_SettlementRewardSupportLogic:SupportGrantInventoryData(inv,cargo,'grant').ok,id)
                assert(_SettlementRewardSupportLogic:SupportGrantInventoryData(inv,cargo,'grant').duplicate)
                assert(inv.stackables['skill_stone.'..id]==1)
                local character={promotion=4,skillSlots={}}
                local result=_PlayerInventorySupportLogic:BuildApplySkillStone(inv,character,id,'',2,'learn',{})
                assert(result.ok,id..':'..tostring(result.code))
                assert(inv.stackables['skill_stone.'..id]==0)
                local found=false
                for _,skillId in pairs(character.skillSlots) do if skillId==id then found=true end end
                assert(found,id)
                assert(not _PlayerInventorySupportLogic:BuildApplySkillStone(inv,{promotion=4,skillSlots={}},id,'',3,'learn2',{}).ok)
            end
        ''')

    def test_legacy_hidden_books_and_equipped_aliases_remain_usable(self):
        self.test_production_catalog_registration_uses_monster_reward_pools()
        for name in ['SettlementRewardSupportLogic','PlayerInventorySupportLogic','SkillLoadoutPolicyLogic']:
            self.h.load_class(name)
        self.runlua('''
            local count=0
            for _,id in ipairs(_MonsterSkillCatalogLogic:GetIds()) do
                local rule=_MonsterSkillCatalogLogic:Get(id)
                local old=rule.parameters.previousSkillId
                if old and old~=id then
                    count=count+1
                    assert(_SkillDefinitionCatalogLogic:CanonicalSkillId(old)==id)
                    assert(_SkillDefinitionCatalogLogic:CanonicalSkillId(string.gsub(old,'^skill_monster_','MONSTER_'))==id)
                    assert(_MonsterSkillCatalogLogic:Get(old).id==id)
                    local owned={promotion=4,skillSlots={slot1=old}}
                    assert(_SkillLoadoutPolicyLogic:HasSkill(owned,id,''),'old equipped skill lost')
                    local inv={items={},stackables={['skill_stone.'..old]=1},appliedOps={},dataVersion=1,capacity=10}
                    local ch={promotion=4,skillSlots={}}
                    local result=_PlayerInventorySupportLogic:BuildApplySkillStone(inv,ch,id,'',1,'legacy-learn',{})
                    assert(result.ok,old..':'..tostring(result.code))
                    assert(inv.stackables['skill_stone.'..old]==0 and result.skillId==id)
                    assert(not _PlayerInventorySupportLogic:BuildApplySkillStone(inv,{promotion=4,skillSlots={}},old,'',2,'again',{}).ok)
                end
            end
            assert(count==25)
        ''')

    def test_chain_target_cap_heal_reduction_and_push(self):
        self.runlua('''
            setup()
            local c,d,e=unit('C','MONSTER'),unit('D','MONSTER'),unit('E','MONSTER')
            c.positionMilli=40;d.positionMilli=60;e.positionMilli=80
            units={a,b,c,d,e};cast('mon_shark')
            assert(b.hp==890 and c.hp==912 and d.hp==930 and e.hp==1000)
            setup();cast('mon_zombie_lupin');b.hp=500
            _HeadlessCombatEffectLogic:ApplyHealKindEffect(a,b,{baseHeal=100,intScale=0,coefficientBp=10000},units,cues,2,10000)
            assert(b.hp==570,b.hp)
            setup();a.cell=19;b.cell=20
            local pt=_PlacementCombatGridLogic:Cell(a.cell);a.gridQ=pt.q;a.gridR=pt.r
            pt=_PlacementCombatGridLogic:Cell(b.cell);b.gridQ=pt.q;b.gridR=pt.r
            cast('mon_wild_boar');assert(b.cell~=20)
            assert(_PlacementCombatGridLogic:Distance(19,b.cell)==2)
        ''')


class CatalogFailureDiagnostics(unittest.TestCase):
    """Authored loaders; dataset and logging ports are explicit, not Maker evidence."""

    def setUp(self):
        self.h = create_harness()
        self.rows = {}
        self.errors = []
        for dataset in ('MonsterSkillData', 'MonsterFullData', 'UniqueSkillEvolutionData'):
            path = ROOT / 'RootDesk/MyDesk/Data/Catalogs' / (dataset + '.csv')
            with path.open(encoding='utf-8-sig', newline='') as stream:
                self.rows[dataset] = list(csv.DictReader(stream))
        self.original = copy.deepcopy(self.rows)
        # Loaders also read the authored manifest/promotion tables (minimum rows, max unique stage);
        # those stay on the harness's authored public-table port instead of being mutated here.
        authored = self.h.lua.globals()._DataService

        def get_table(_, name):
            rows = self.rows.get(name)
            if rows is None:
                return authored.GetTable(authored, name)
            return self.h.lua.table_from({
                'GetRowCount': lambda _: len(rows),
                'GetCell': lambda _, row, key: rows[row - 1].get(key, '')})

        self.h.lua.globals()._DataService = self.h.lua.table_from({'GetTable': get_table})
        self.h.lua.globals().log_error = lambda message: self.errors.append(str(message))
        for name in ('UniqueSkillEvolutionCatalogLogic', 'MonsterSkillCatalogLogic'):
            self.h.load_class(name)
        self.h.lua.execute('_MonsterSkillCatalogLogic.IsServer=function() return true end')

    def reject(self, dataset, class_name, mutate, reason, fields):
        self.rows = copy.deepcopy(self.original)
        mutate(self.rows[dataset])
        self.errors.clear()
        catalog = self.h.lua.globals()['_' + class_name]
        for field in fields:
            catalog[field] = None
        self.assertIs(catalog.EnsureLoaded(catalog), False)
        self.assertEqual(len(self.errors), 1, self.errors)
        self.assertIn('dataSet=' + dataset, self.errors[0])
        self.assertIn(' row=', self.errors[0])
        self.assertIn(' column=', self.errors[0])
        # Schema-validated parameters report "detail=<field path>: <CODE>" (8e3503dc); other columns keep reason=.
        self.assertIn(reason if reason.startswith('detail=') else 'reason=' + reason, self.errors[0])
        for field in fields:
            self.assertIsNone(catalog[field], 'failed load published partial ' + field)

    @staticmethod
    def set_parameter(key, value):
        def mutate(rows):
            params = json.loads(rows[0]['parametersJson'])
            params[key] = value
            rows[0]['parametersJson'] = json.dumps(params)
        return mutate

    def test_unique_loader_reports_rejections_without_publishing_partial_catalog(self):
        catalog = self.h.lua.globals()._UniqueSkillEvolutionCatalogLogic
        self.assertIs(catalog.EnsureLoaded(catalog), True)
        self.assertEqual(self.errors, [])
        cases = [
            (lambda rows: rows.clear(), 'MISSING_OR_TOO_SMALL'),
            (lambda rows: rows[0].update(generationEnabled='maybe'), 'BOOLEAN_INVALID'),
            (lambda rows: rows[0].update(stage='6'), 'ROW_INVALID'),
            (lambda rows: rows[0].update(parametersJson='{bad'), 'JSON_INVALID'),
            # 8e3503dc replaced suffix heuristics (…Bp/…Sec/…Max, echo*) with the generated per-behavior
            # schema (_SkillEffectSchemaLogic.unique.vitality for row 1): unknown keys are rejected outright.
            (self.set_parameter('invalid', -1), 'detail=parameters.invalid: UNKNOWN_FIELD'),
            (self.set_parameter('healHpBp', 'bad'), 'detail=parameters.healHpBp: NUMBER_REQUIRED'),
            (self.set_parameter('healHpBp', -1), 'detail=parameters.healHpBp: RANGE min=0 max=10000'),
            (self.set_parameter('healHpBp', 10001), 'detail=parameters.healHpBp: RANGE min=0 max=10000'),
            (self.set_parameter('durationSec', 61), 'detail=parameters.durationSec: RANGE min=0 max=60'),
            (self.set_parameter('targets', 57), 'detail=parameters.targets: RANGE min=0 max=56'),
            (self.set_parameter('targets', 2.5), 'detail=parameters.targets: INTEGER_REQUIRED'),
            (self.set_parameter('openingMp', 1), 'detail=parameters.openingMp: CAPSTONE_ACTIVE_REQUIRED'),
            (lambda rows: rows[0].update(parametersJson='{"other":1}'), 'detail=parameters.allowFullHpRefresh: REQUIRED'),
            (lambda rows: rows[0].update(casterRuid='bad'), 'RUID_INVALID'),
            (lambda rows: rows[0].update(casterRuid='', hitRuid=''), 'VISUAL_MISSING'),
            (lambda rows: rows[0].update(displayName=''), 'NAME_MISSING'),
        ]
        for mutate, reason in cases:
            with self.subTest(reason=reason):
                self.reject('UniqueSkillEvolutionData', 'UniqueSkillEvolutionCatalogLogic',
                            mutate, reason, ('Families', 'Order', 'GenerationOrder', 'Stages'))

    def test_monster_loader_reports_rejections_on_both_execution_sides(self):
        catalog = self.h.lua.globals()._MonsterSkillCatalogLogic
        self.assertIs(catalog.EnsureLoaded(catalog), True)
        self.assertEqual(self.errors, [])
        cases = [
            (lambda rows: rows.clear(), 'MISSING_OR_EMPTY'),
            (lambda rows: rows[0].update(skillId='invalid'), 'ROW_INVALID'),
            (lambda rows: rows[0].update(kind='INVALID'), 'KIND_INVALID'),
            (lambda rows: rows[0].update(grade='INVALID'), 'GRADE_INVALID'),
            (self.set_parameter('hits', -1), 'NUMBER_INVALID'),
            (self.set_parameter('hits', 4), 'LIMIT_INVALID'),
            (self.set_parameter('damageType', 'INVALID'), 'DAMAGE_TYPE_INVALID'),
            (self.set_parameter('status', 'INVALID'), 'STATUS_INVALID'),
            (self.set_parameter('dotBp', 10001), 'OPTIONAL_NUMBER_INVALID'),
            (self.set_parameter('dotSec', 11), 'DOT_DURATION_INVALID'),
            (self.set_parameter('support', 'INVALID'), 'SUPPORT_INVALID'),
            (lambda rows: rows[0].update(selector='INVALID'), 'SELECTOR_INVALID'),
            (self.set_parameter('chain', 'true'), 'BOOLEAN_INVALID'),
            (lambda rows: rows[0].update(cooldownSec='999'), 'COOLDOWN_MISMATCH'),
            (lambda rows: rows[0].update(displayName=''), 'TEXT_MISSING'),
            (lambda rows: rows[0].update(casterRuid='bad'), 'RUID_INVALID'),
        ]
        for server in (True, False):
            self.h.lua.execute('_MonsterSkillCatalogLogic.IsServer=function() return '
                               + str(server).lower() + ' end')
            for mutate, reason in cases:
                with self.subTest(server=server, reason=reason):
                    self.reject('MonsterSkillData', 'MonsterSkillCatalogLogic', mutate,
                                reason, ('Rules', 'Order'))


class StatusTickOrderRegression(unittest.TestCase):
    def test_status_tick_and_expiry_are_independent_of_hash_enumeration(self):
        h = create_harness()
        h.load_class('HeadlessCombatEffectLogic', only={'TickStatuses'})
        h.lua.execute('''
            _CombatRuntimeCatalogLogic={GetInteger=function() return 10000 end}
            _HeadlessCombatResultLogic={PushCue=function(_,cues,cue) table.insert(cues,cue) end}
            _HeadlessCombatUnitTargetLogic={GetUnitById=function(_,units,id)
                for _,unit in ipairs(units) do if unit.id==id then return unit end end
            end}
            _CombatManaStateLogic={OnDamage=function(_,source,target,amount,cues,tick)
                table.insert(cues,{type='MANA_PORT',sourceId=source.id,targetId=target.id,
                    amount=amount,tick=tick})
            end}
            -- Force two legal hash enumeration orders; only the native map
            -- enumeration is a port, while all tick/expiry logic is authored.
            function runStatusOrder(order)
                local statuses={
                    BLEED={tickInterval=2,nextTick=6,expireTick=12,amount=10,sourceId='S'},
                    POISON={tickInterval=2,nextTick=6,expireTick=12,amount=20,sourceId='S'},
                    STUN={tickInterval=0,nextTick=0,expireTick=10,sourceId='S'},
                    VULNERABLE={tickInterval=0,nextTick=0,expireTick=10,sourceId='S'}}
                setmetatable(statuses,{__pairs=function(t)
                    local i=0
                    return function()
                        repeat i=i+1 until order[i]==nil or t[order[i]]~=nil
                        if order[i]~=nil then return order[i],t[order[i]] end
                    end
                end})
                local target={id='T',alive=true,hp=17,vulnerableBp=12000,statuses=statuses}
                local source={id='S',alive=true,hp=100,statuses={}}
                local dead={id='D',alive=false,hp=0,statuses={POISON={expireTick=0}}}
                local units,cues,coverage={source,target,dead},{},{}
                _HeadlessCombatEffectLogic:TickStatuses(units,cues,6,coverage)
                assert(target.hp==0 and statuses.BLEED.nextTick==8 and statuses.POISON.nextTick==8)
                assert(coverage.BLEED and coverage.POISON and not coverage.STUN)
                _HeadlessCombatEffectLogic:TickStatuses(units,cues,10,coverage)
                assert(statuses.STUN==nil and statuses.VULNERABLE==nil and target.vulnerableBp==10000)
                _HeadlessCombatEffectLogic:TickStatuses(units,cues,12,coverage)
                assert(next(statuses)==nil and dead.statuses.POISON~=nil)
                return cues
            end
        ''')
        def cues(order):
            result = h.lua.globals().runStatusOrder(h.lua.table_from(order))
            return [dict(row.items()) for _, row in result.items()]
        forward = cues(['BLEED', 'POISON', 'STUN', 'VULNERABLE'])
        reverse = cues(['VULNERABLE', 'STUN', 'POISON', 'BLEED'])
        self.assertEqual(forward, reverse)
        self.assertEqual([(row['statusId'], row['remainingHp']) for row in forward
                          if row['type'] == 'STATUS_TICK'],
                         [('BLEED', 7), ('POISON', 0), ('BLEED', 0), ('POISON', 0)])
        self.assertEqual([row['statusId'] for row in forward if row['type'] == 'STATUS_EXPIRE'],
                         ['STUN', 'VULNERABLE', 'BLEED', 'POISON'])


class MonsterSkillValidationDiagnostics(unittest.TestCase):
    def test_unknown_fields_have_stable_diagnostics_without_changing_rejection(self):
        h = create_harness()
        h.load_class('SkillEffectSchemaLogic')
        h.load_class('MonsterSkillExecutionPolicyLogic')
        h.lua.execute('''
            local policy=_MonsterSkillExecutionPolicyLogic
            local spec={fields={known={type='number',min=0,max=10,required=true}}}
            local function authored(order)
                return setmetatable({known=1,aUnknown=2,zUnknown=3},{__pairs=function(value)
                    local index=0
                    return function()
                        index=index+1
                        local key=order[index]
                        if key~=nil then return key,rawget(value,key) end
                    end
                end})
            end
            local forward=authored({'known','aUnknown','zUnknown'})
            local reverse=authored({'zUnknown','aUnknown','known'})
            assert(policy:NodeError(forward,spec,'fixture')=='fixture.aUnknown: UNKNOWN_FIELD')
            assert(policy:NodeError(reverse,spec,'fixture')=='fixture.aUnknown: UNKNOWN_FIELD',
                'unknown-field diagnostics must not depend on table enumeration')
            reverse.known=-1
            assert(policy:NodeError(reverse,spec,'fixture')==
                'fixture.known: RANGE min=0 max=10 actual=-1',
                'known-field validation keeps its existing priority')
            assert(reverse.aUnknown==2 and reverse.zUnknown==3)
            local statSpec={fields={stats={type='stats',required=true}}}
            local unknownStats=setmetatable({aStat=1,zStat=2},{__pairs=function(value)
                local keys={'zStat','aStat'};local index=0
                return function() index=index+1;local key=keys[index]
                    if key~=nil then return key,rawget(value,key) end end
            end})
            assert(policy:NodeError({stats=unknownStats},statSpec,'fixture')==
                'fixture.stats.aStat: UNKNOWN_STAT')
            assert(policy:NodeError({known=1},spec,'fixture')=='')
        ''')


class LegacyMonsterEffectInputs(unittest.TestCase):
    def test_legacy_effects_keep_current_grade_visual_ownership_and_source_rows(self):
        rows = catalog_rows()
        before = copy.deepcopy(rows)
        inputs = legacy_effect_rows(rows)
        self.assertEqual([row['skillId'] for row in inputs], [row['skillId'] for row in rows])
        self.assertEqual([row['grade'] for row in inputs], [row['grade'] for row in rows])
        self.assertEqual([row['acquisitionEnabled'] for row in inputs],
                         [row['acquisitionEnabled'] for row in rows])
        frozen = json.loads((ROOT / 'tools/msw/fixtures/monster_skill_v1_effects.json').read_text(encoding='utf-8'))
        legacy = next(row for row in inputs if row['skillId'] == 'skill_monster_boss_mix_golem')
        self.assertEqual(frozen[legacy['skillId']]['grade'], 'ULTIMATE')
        self.assertEqual(legacy['grade'], 'RARE')
        self.assertEqual(json.loads(legacy['parametersJson']),
                         json.loads(frozen[legacy['skillId']]['parametersJson']))
        for current, detached in zip(rows, inputs):
            owner = json.loads(current['parametersJson']).get('compatibilityVisualOf')
            if owner:
                self.assertEqual(json.loads(detached['parametersJson'])['compatibilityVisualOf'], owner)
            self.assertIsNot(current, detached)
        inputs[0]['grade'] = 'MUTATED'
        self.assertEqual(rows, before)


class MonsterV2Mastery(unittest.TestCase):
    """Current CSV -> real headless construction/loadout scaling -> V2 consumers.

    Damage/heal/shield delivery and deferred metadata are explicit observation ports;
    this does not run the native battle, persistence, or Maker.
    """

    def setUp(self):
        self.h = h = create_harness()
        rows = {row['skillId']: row for row in catalog_rows()}
        ids = ['skill_monster_boss_hidden_stumpy__sap_barrier',
               'skill_monster_boss_dimensional_forest',
               'skill_monster_boss_dimensional_ruins__death_pulse']
        parameters = {}
        for skill_id in ids:
            # A reserve representative is still executable/scalable by its existing owner.
            self.assertEqual(rows[skill_id]['acquisitionEnabled'], 'false' if skill_id == 'skill_monster_boss_dimensional_forest' else 'true')
            self.assertEqual(rows[skill_id]['kind'], 'ACTIVE')
            parameters[skill_id] = json.loads(rows[skill_id]['parametersJson'])
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/SkillMasteryRuleData.csv').open(
                encoding='utf-8-sig', newline='') as stream:
            curves = {int(row['masteryLevel']): {'powerBp': int(row['powerBp']),
                      'sensitiveBp': int(row['sensitiveBp'])} for row in csv.DictReader(stream)}
        h.lua.globals().mastery_parameters_json = json.dumps(parameters)
        h.lua.globals().mastery_curves_json = json.dumps(curves)
        for name, methods in [
                ('SkillMasteryScalingLogic', None), ('FixedPointMathLogic', None),
                ('CombatSkillCatalogLogic', {'BuildHeadlessEffect'}),
                ('HeadlessCombatLoadoutCatalogLogic', {'ApplyMasteryToResolution'}),
                ('CombatSkillPrimitiveLogic', {'Schedule'}),
                ('MonsterSkillV2EffectLogic', {'ApplyShield', 'ApplyAllies', 'ApplyPulse',
                                             'ApplyPulseTick', 'ApplyDirectDamage'})]:
            h.load_class(name, only=methods)
        h.lua.execute('''
            masteryParameters=_HttpService:JSONDecode(mastery_parameters_json)
            masteryCurves=_HttpService:JSONDecode(mastery_curves_json)
            -- a68c9f651: mastery scaling reads the exact owned curve row (no clamp) via GetOwnedMasteryLevel.
            _SkillGrowthRuleCatalogLogic={GetMasteryLevel=function(self,level)
                return masteryCurves[tostring(level)] end,
                GetOwnedMasteryLevel=function(self,level)
                return masteryCurves[tostring(level)] end}
            _CombatRuntimeCatalogLogic={GetInteger=function(self,key)
                assert(key=='BASIS_POINTS');return 10000 end}
            _CombatManaStateLogic={SecondsToTicks=function(self,seconds)
                return math.max(1,math.floor(seconds*10+.5)) end}
            _CombatDamageCalculationLogic.CaptureDeferredMetadata=function(self,ctx,unused,job)
                return job end
            function masterySkill(id,level)
                local p=masteryParameters[id]
                local effect=_CombatSkillCatalogLogic:BuildHeadlessEffect(
                    {op='MONSTER_STRIKE',skillId=id,parameters=p})
                local skill={id=id,effect=effect,cooldownTicks=math.floor(p.cooldownSec*10)}
                return _HeadlessCombatLoadoutCatalogLogic:ApplyMasteryToResolution(
                    {skillSlots={slot1=id},skillMastery={slot1=level}},
                    {skill=skill,source='SLOT'}).skill
            end
            delivered={}
            _MonsterSkillV2PassiveLogic={Shield=function(self,ctx,target,amount,seconds)
                delivered.shield=amount;delivered.shieldSec=seconds end}
            _CombatSkillPrimitiveLogic.Targets=function() return {ally} end
            _CombatSkillPrimitiveLogic.Heal=function(self,ctx,target,amount) delivered.heal=amount end
            _CombatSkillPrimitiveLogic.Damage=function(self,ctx,target,bp)
                table.insert(delivered.damage,bp);return true end
            _MonsterSkillV2EffectLogic.Apply=function(self,ctx,target,op)
                assert(op.op=='DIRECT_DAMAGE');self:ApplyDirectDamage(ctx,target,op) end
            source={id='caster',hp=10000,maxHp=10000}
            ally={id='ally',hp=5000,maxHp=10000}
            victim={id='victim',hp=10000,maxHp=10000}
            ctx={source=source,units={source,ally,victim},cues={},tick=10,id='pulse',root='cast'}
        ''')

    def test_current_v2_outputs_reach_consumers_and_reserved_pulses(self):
        self.h.lua.execute('''
            local before=_HttpService:JSONEncode(masteryParameters)
            local power=masteryCurves['10'].powerBp
            local function expected(value) return math.floor(value*power/10000+.5) end
            local shieldId='skill_monster_boss_hidden_stumpy__sap_barrier'
            local healId='skill_monster_boss_dimensional_forest'
            local pulseId='skill_monster_boss_dimensional_ruins__death_pulse'
            local shield=masterySkill(shieldId,10).effect.parameters.v2.ops[1]
            local heal=masterySkill(healId,10).effect.parameters.v2.ops[1]
            local pulseSkill=masterySkill(pulseId,10)
            local pulse=pulseSkill.effect.parameters.v2.ops[1]
            assert(shield.hpBp==expected(masteryParameters[shieldId].v2.ops[1].hpBp))
            assert(heal.hpBp==expected(masteryParameters[healId].v2.ops[1].hpBp))
            assert(pulse.actions[1].bp==expected(masteryParameters[pulseId].v2.ops[1].actions[1].bp))
            _MonsterSkillV2EffectLogic:ApplyShield(ctx,source,shield)
            _MonsterSkillV2EffectLogic:ApplyAllies(ctx,victim,heal)
            assert(delivered.shield==shield.hpBp and delivered.shieldSec==shield.sec)
            assert(delivered.heal==heal.hpBp)
            ctx.rule=pulseSkill.effect.parameters.v2
            delivered.damage={}
            _MonsterSkillV2EffectLogic:ApplyPulse(ctx,victim,pulse)
            assert(#source.v2Jobs==pulse.count)
            for i,job in ipairs(source.v2Jobs) do
                assert(job.tick==10+i*10*pulse.interval)
                assert(job.op.actions[1].bp==pulse.actions[1].bp)
                assert(job.op.actions~=pulse.actions and job.rule~=ctx.rule)
                _MonsterSkillV2EffectLogic:ApplyPulseTick(ctx,victim,job.op)
                assert(delivered.damage[i]==pulse.actions[1].bp)
            end
            assert(pulse.count==masteryParameters[pulseId].v2.ops[1].count)
            assert(pulse.interval==masteryParameters[pulseId].v2.ops[1].interval)
            assert(_HttpService:JSONEncode(masteryParameters)==before)
            assert(masterySkill(pulseId,10).effect.parameters.v2.ops[1].actions[1].bp==pulse.actions[1].bp)
        ''')

    def test_level_one_fixed_fields_and_unrelated_operations_stay_authored(self):
        self.h.lua.execute('''
            local function same(a,b)
                if type(a)~=type(b) then return false end
                if type(a)~='table' then return a==b end
                for key,value in pairs(a) do if not same(value,b[key]) then return false end end
                for key,_ in pairs(b) do if a[key]==nil then return false end end
                return true
            end
            local node={kind='MONSTER_STRIKE',parameters={coefficientBp=1000,v2={coefficientBp=1000,
                hits=3,targets=2,secondaryBp=5000,ops={
                    {op='SHIELD',hpBp=1000,sec=4,capAttackBp=2000},
                    {op='EXECUTE',hpBp=200,bp=500,elite=true},
                    {op='CONTROL',bp=1000,sec=2,chanceBp=5000},
                    {op='PULSE',count=3,interval=1,maxStacks=4,actions={
                        {op='DIRECT_DAMAGE',bp=4000,element='FIRE'},
                        {op='HEAL_ALLIES',hpBp=1000,targets=2,radius=3},
                        {op='STAT',field='physicalReductionBp',bp=500,sec=4}}}}}}}
            local before=_HttpService:JSONEncode(node)
            assert(_SkillMasteryScalingLogic:ScaleHeadlessEffect(node,1)==node)
            local grown=_SkillMasteryScalingLogic:ScaleHeadlessEffect(node,10)
            assert(grown.parameters.coefficientBp==1360 and grown.parameters.v2.coefficientBp==1360)
            local ops=grown.parameters.v2.ops
            assert(ops[1].hpBp==1360 and ops[1].sec==4 and ops[1].capAttackBp==2000)
            assert(same(ops[2],node.parameters.v2.ops[2]))
            assert(same(ops[3],node.parameters.v2.ops[3]))
            assert(ops[4].count==3 and ops[4].interval==1 and ops[4].maxStacks==4)
            assert(ops[4].actions[1].bp==5440 and ops[4].actions[1].element=='FIRE')
            assert(ops[4].actions[2].hpBp==1360 and ops[4].actions[2].targets==2 and ops[4].actions[2].radius==3)
            assert(ops[4].actions[3].bp==500 and ops[4].actions[3].sec==4)
            assert(grown.parameters.v2.hits==3 and grown.parameters.v2.targets==2
                and grown.parameters.v2.secondaryBp==5000)
            assert(_HttpService:JSONEncode(node)==before)
        ''')


if __name__=='__main__': unittest.main(verbosity=2)
