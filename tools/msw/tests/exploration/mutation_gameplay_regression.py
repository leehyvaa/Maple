"""Mutation-dungeon gameplay/reward contracts against authored mLua methods.

Native combat completion, catalog rows and storage are narrow ports. The difficulty policy,
manual/auto encounter transforms, trap multiplier, carried-drop chance, frozen-party setup and
settlement calculations under test are the authored production methods.
"""
import csv
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class MutationGameplayRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.lua.execute("""
            _SystemTextCatalogLogic={Get=function(_,key)return key end,
                Format=function(_,key,args)return key end}
            _ExplorationRuleCatalogLogic={GetInteger=function(_,key)
                local values={WEEKLY_DEFAULT_STARTING_SUPPLY=100,WEEKLY_DEFAULT_TRAP_DAMAGE_BP=10000,
                    MANUAL_WEEKLY_MONSTER_POWER_PERCENT=120,MANUAL_TRAP_FALLBACK_HP_DAMAGE_BP=1000,
                    MANUAL_TRAP_FALLBACK_SUPPLY_LOSS=2,
                    BASIS_POINTS_FULL=10000,PERCENT_FULL=100,
                    MOBILITY_BASE=3,MOBILITY_AGI_OFFSET=1,MOBILITY_AGI_STEP=10,MOBILITY_STEP_GAIN=1,
                    MOBILITY_BASE_MIN=1,MOBILITY_BASE_MAX=10,MOBILITY_RATIO_MIN_BP=0,
                    MOBILITY_RATIO_MAX_BP=10000,MOBILITY_FINAL_MIN=1,MOBILITY_FINAL_MAX=10}
                return values[key] or 0
            end,GetThemeRules=function()return {mobilityBp=10000}end}
            _SnapshotMatchCatalogLogic={
                GetRuleInteger=function(_,key)
                    local values={COMBATANT_POWER_MIN=1,STAT_VALUE_MIN=1,GENERATED_POWER_MIN=1,
                        POWER_RATIO_SCALE=100,BASIS_POINTS_DENOMINATOR=10000}
                    return values[key] or 1
                end,
                GetBandScaleOptions=function()return {{powerPercent=125}} end,
                GetNpcMembers=function()return {} end,
            }
            _SkillGrowthRuleCatalogLogic={
                GetPowerScore=function(_,kind,key)
                    if kind=='STAT_POINT' then return 10 end
                    return 0
                end,
            }
            _CombatDefinitionRepositoryLogic={GetCombatInteger=function(_,key)
                local values={HP_BASE=100,BASIS_POINTS=10000,HALF_UP_OFFSET=5000}
                return values[key] or 0
            end}
            _CombatRuntimeCatalogLogic={GetInteger=function(_,key)
                local values={DEFAULT_UNIT_STAT=1,SNAPSHOT_HP_VIT_MULTIPLIER=10,SNAPSHOT_OFFENSE_STAT_MULTIPLIER=5}
                return values[key] or 0
            end}
        """)
        # Keep the explicit uniform score catalog, but execute its authored stat-score policy.
        score_port = self.lua.globals()._SkillGrowthRuleCatalogLogic.GetPowerScore
        self.h.load_class("SkillGrowthRuleCatalogLogic", {"ComputeStatPowerScore"}).GetPowerScore = score_port
        self.h.load_class("PersonalityPolicyLogic", {"BuildPartyAdjustedSnapshots", "GetDungeonPartyModifiers"})
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs/CharacterLifecycleRuleData.csv").open(
                encoding="utf-8-sig", newline="") as stream:
            cap = int(next(row for row in csv.DictReader(stream) if row["enabled"] == "true")["practicalStatCap"])
        self.lua.globals()._CharacterLifecycleCatalogLogic = self.lua.table_from({
            "EnsureLoaded": lambda _: True, "GetPracticalStatCap": lambda _: cap})
        # These fixtures have no personality tags; the production policy still adjusts/caps each snapshot.
        def neutral_definition(_, tag):
            self.assertEqual(tag, "", "This fixture supplies only personality-neutral snapshots")
            return self.lua.table_from({"tag": ""})

        self.lua.globals()._PersonalityCatalogLogic = self.lua.table_from({
            "EnsureLoaded": lambda _: True, "GetDefinition": neutral_definition})
        self.h.load_class("FixedPointMathLogic", {"RoundHalfUp"})
        self.h.load_class("CombatFormulaLogic", {"ComputeMaxHp", "ComputeAttack", "ComputeMagic"})
        self.h.load_class("AsyncSnapshotLogic", {
            "CopyValue", "ComputeCombatantMatchingPower", "ScaleCombatantsToTargetPower",
            "ScaleCombatantsByPowerPercent", "GetBandTargetPower", "BuildGeneratedBandSnapshot",
        })
        self.h.load_class("MutationDifficultyPolicyLogic")
        self.h.load_class("DungeonCombatCatalogLogic", {"ApplyEventEncounterOptions"})
        self.h.load_class("ExplorationResourceDeltaDomainLogic")
        tables = {}
        for name in ("MutationDungeonData", "MutationRotationData", "MutationEncounterPoolData",
                     "MutationDifficultyOptionData", "MutationRuleData"):
            with (ROOT / "RootDesk/MyDesk/Data/Catalogs" / (name + ".csv")).open(
                    encoding="utf-8-sig", newline="") as stream:
                rows = list(csv.DictReader(stream))
            tables[name] = self.lua.table_from({
                "GetRowCount": lambda _, records=rows: len(records),
                "GetCell": lambda _, index, column, records=rows: records[int(index) - 1][column],
            })
        self.lua.globals()._GameDataRepositoryLogic = self.lua.table_from({
            "GetTable": lambda _, name: tables.get(name),
        })
        self.h.load_class("MutationCatalogLogic")
        self.h.load_class("ManualProgressionCargoSupportLogic", {
            "ResolveAuthoredMonsterDropChanceBp", "ApplyMutationDropRateBonusBp",
            "AppendAuthoredMonsterDropsForBattle", "ResolveSourceDropEntries", "ResolveRunThemeId",
        })
        self.h.load_class("ManualExplorationActivityDomainLogic", {
            "BuildTrapDamageScaledOperations", "SupportResolveMiniGameTrapFailure",
        })
        self.h.load_class("AutoExplorationSimulationLogic", {"ApplyFrozenDispatchParties", "CreateFrozenSession"})
        self.h.load_class("ManualExplorationRunDomainLogic", {"ConfigureDungeonSession"})
        self.h.load_class("ManualExplorationRunEnvironmentSchemaSupportLogic", {"SupportEnsureRunEnvironmentCoreSchema"})
        self.h.load_class("DimensionalInvasionDomainLogic", {"Advance"})
        self.h.load_class("AutoExplorationCombatLogic", {
            "BuildContinuousCombatSnapshots", "ApplyContinuousBattleResult",
            "SupportResolveAutoMonsterOutcome", "ResolveAutoMonsterBattle",
        })
        self.h.load_class("PlayerRunStateSupportLogic", {"SupportBuildManualCombatEncounter"})
        self.h.load_class("SettlementLogic", {
            "BuildProgressionDropItems", "BuildRecoveredWallet", "ComputeCargoExperience",
            "BuildRewardCargo", "EnsureSettlement",
        })
        self.h.load_class("SettlementRewardPolicyLogic", {"BuildRecoveredWallet"})

    def test_environment_snapshot_uses_exact_custom_contract(self):
        self.lua.execute("""
            _PresentationCopyCatalogLogic={Text=function() error('server called client localization') end}
            cfg={schemaVersion=1,monsterTier='LOWER',supplyShortage=true,trapOverload=true,
                recoveryReduction=true,physicalDef=0,magicRes=0,monsterAtk=0,rivalBuff=false}
            mutation=_MutationDifficultyPolicyLogic:BuildEnvironmentMutation(cfg)
            none=_MutationDifficultyPolicyLogic:BuildEnvironmentMutation(nil)
        """)
        mutation = self.lua.globals().mutation
        self.assertEqual(mutation.id, "MUTATION")
        self.assertEqual(mutation.startingSupply, 50)
        self.assertEqual(mutation.trapDamageBp, 20000)
        self.assertTrue(mutation.restHealingReduced)
        self.assertFalse(mutation.monsterAttackIncreased)
        self.assertEqual(self.lua.globals().none.id, "NONE")
        self.assertEqual(mutation.displayName, "MUTATION")
        self.h.load_class("ManualExplorationMapViewPolicyLogic", {"MutationName"})
        self.h.load_class("PresentationCopyCatalogLogic", {"FormatLegacy"})
        self.lua.execute("""
            -- Native SmartFormat is a host port; legacy printf conversion stays authored.
            _LocalizationService={SmartFormat=function(_,template,...)
                local values={...}
                return (string.gsub(template,'{(%d+)}',function(index)
                    return tostring(values[tonumber(index)+1]) end))
            end}
        """)
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs/LocaleAdventureData.csv").open(
                encoding="utf-8-sig", newline="") as stream:
            translations = {row["Key"]: row for row in csv.DictReader(stream)}
        for locale in ("ko", "en"):
            self.lua.globals()._PresentationCopyCatalogLogic.Text = (
                lambda _, key, lang=locale: translations[key][lang])
            rendered = self.lua.eval("_ManualExplorationMapViewPolicyLogic:MutationName("
                                     "{weeklyMutation=mutation,mutationDifficulty=cfg})")
            score = self.lua.eval("tostring(_MutationDifficultyPolicyLogic:ComputeTotalScore(cfg))")
            self.assertEqual(rendered, translations["ui.manual.mutation.display_name"][locale] % score)

    def test_manual_and_auto_combat_use_tier_and_custom_stats_once(self):
        self.h.load_class("ExplorationDefeatedMonsterRewardDomainLogic")
        self.lua.execute("""
            capturedBuilds={};capturedBossTierGrades={};manualEncounters={};capturedAutoEncounters={};autoStops={}
            _BossSkillLoadoutPolicyLogic={ApplyToEncounter=function(self,encounter) return encounter end}
            function baseMonster()
                return {attack=100,magic=100,defense=100,resist=100,maxHp=1000}
            end
            _DungeonCatalogLogic={GetDungeon=function()return {gradeOrder=5,themeId='FOREST'} end}
            _DungeonCombatCatalogLogic.BuildDungeonCombatEncounter=function(_,dungeonId,kind,seed,gradeOrder)
                table.insert(capturedBuilds,{dungeonId=dungeonId,gradeOrder=gradeOrder})
                return {monsters={baseMonster()}}
            end
            _DungeonExplorationRulesLogic={
                ApplyRunBossTierForGrade=function(_,encounter,environment,kind,gradeOrder)
                    table.insert(capturedBossTierGrades,gradeOrder);return encounter
                end,
                ApplyThemeAction=function()return {ok=true} end,
            }
            _ManualExplorationLogic={GetEncounterForRun=function()return nil end}
            _ManualExplorationBossDomainLogic={ApplyPersistentBossHpToEncounter=function()end}

            local cfg={schemaVersion=1,monsterTier='LOWER',supplyShortage=false,trapOverload=false,
                recoveryReduction=false,physicalDef=1,magicRes=2,monsterAtk=1,rivalBuff=false}
            local environment={mutationDifficulty=cfg,weeklyMutation={monsterAttackIncreased=true}}
            manualData={run={dungeonId='DUN_MUT_FOREST',seed=10,manual={turn=2,environment=environment}}}
            manualParty={partyId='P01',pendingNodeBattle={encounterKind='MONSTER'}}
            local tiers={'LOWER','INTERMEDIATE','UPPER','HIGHEST'}
            for _,tier in ipairs(tiers) do
                cfg.monsterTier=tier
                table.insert(manualEncounters,_PlayerRunStateSupportLogic:SupportBuildManualCombatEncounter(
                    manualData,{stopReason='COMBAT'},manualParty,nil,100))
            end

            _ExplorationRunQueryLogic={GetNodeForRun=function()return nil end,GetEncounterForRun=function()return nil end}
            _ExplorationRunVersionLogic={BuildMonsterBattleKeyV1=function(_,run,party,pending)return pending.battleKey end}
            _ExplorationCombatDefeatDomainLogic={GetProcessedCombatDefeat=function()return nil end}
            _AutoExplorationPartyIdentityLogic={ParsePartyNumber=function()return 1 end,
                ShouldCaptureAutoBattleReplay=function()return false end}
            _AutoExplorationPolicyCatalogLogic={GetInteger=function(_,key)
                local values={MONSTER_BATTLE_TURN_SEED_WEIGHT=1,MONSTER_BATTLE_PARTY_SEED_WEIGHT=1,
                    MUTATION_MONSTER_POWER_PERCENT=120,PERCENT_SCALE=100}
                return values[key] or 0
            end}
            _ExplorationPartyHpDomainLogic={BuildCombatSnapshots=function()return {ok=true,snapshots={}} end,
                ApplyBattleResult=function()return {ok=true} end}
            _HeadlessCombatLogic={RunBattle=function(_,snapshots,encounter)
                table.insert(capturedAutoEncounters,encounter)
                return {winner='PARTY',monsterDefeated=0,endTick=1,defeatedMonsterIds={}}
            end}
            _ManualRewardSummaryDomainLogic={CaptureParty=function()return {} end}
            _ManualExplorationNodeDomainLogic={ResolveNodeBattle=function()return {ok=true} end}
            _ManualProgressionCargoSupportLogic.MaterializeAutomaticRewards=function()return {ok=true} end
            _AutoExplorationTraceLogic={AppendAutoTrace=function()end}
            local autoRun={seed=10,turn=2,dungeonId='DUN_MUT_FOREST',dungeonGradeOrder=5,dungeonTheme='FOREST',
                environment=environment}
            local autoParty={partyId='P01',nodeId='N1'}
            for _,tier in ipairs(tiers) do
                cfg.monsterTier=tier
                autoParty.pendingNodeBattle={encounterKind='MONSTER',battleKey='mutation:auto:'..tier}
                table.insert(autoStops,_AutoExplorationCombatLogic:ResolveAutoMonsterBattle(
                    autoRun,autoParty,'DUN_MUT_FOREST',{combatCount=0}))
            end
        """)
        expected_ids = ["DUN_LOW_FOREST", "DUN_MID_FOREST", "DUN_UP_FOREST", "DUN_TOP_FOREST"]
        expected_grades = [1, 2, 3, 4]
        builds = self.lua.globals().capturedBuilds
        self.assertEqual([builds[i].dungeonId for i in range(1, 9)], expected_ids * 2)
        self.assertEqual([builds[i].gradeOrder for i in range(1, 9)], expected_grades * 2)
        boss_grades = self.lua.globals().capturedBossTierGrades
        self.assertEqual([boss_grades[i] for i in range(1, 9)], expected_grades * 2)
        for encounters in (self.lua.globals().manualEncounters, self.lua.globals().capturedAutoEncounters):
            for index in range(1, 5):
                monster = encounters[index].monsters[1]
                self.assertEqual(monster.attack, 120)  # exact +20%, not legacy 120% then +20%
                self.assertEqual(monster.magic, 120)
                self.assertEqual(monster.defense, 130)
                self.assertEqual(monster.resist, 150)
                self.assertIsNone(monster.magicDefense)
        self.assertEqual([self.lua.globals().autoStops[i] for i in range(1, 5)], ["NONE"] * 4)

    def test_dimensional_invasion_uses_frozen_selected_tier_pool(self):
        self.lua.execute("""
            capturedDimensionalPoolIds={}
            _DungeonContentRepositoryLogic={GetDungeonDimensionalBossPool=function(_,dungeonId)
                table.insert(capturedDimensionalPoolIds,dungeonId)
                return {{monsterId='dimensional-fixture',mobility=6}}
            end}
            _DungeonExplorationRulesLogic={ShouldTriggerInvasion=function()return false end}
            _ExplorationRuleCatalogLogic.GetInteger=function(_,key)
                if key=='MANUAL_BOSS_INITIAL_HP' then return 1000 end
                if key=='INVASION_CHANCE_BP' then return 0 end
                return 0
            end
            _DimensionalInvasionDomainLogic.ChooseCornerNode=function()return 'N1' end
            _DimensionalInvasionDomainLogic.ErodeNode=function()return true end
            -- Production collision contract returns a string code; 'NONE' means no party was on the spawn node.
            _ManualExplorationDimensionalBossDomainLogic={ApplyMoveAndResolveCollision=function()return 'NONE' end}
            -- The main-boss withdrawal is a shared-boss transition with its own suites; this test owns pool selection.
            withdrawals=0
            _SharedBossEncounterDomainLogic={WithdrawMainBossForInvasion=function(_,run)
                withdrawals=withdrawals+1; assert(run.environment.invasionActive~=true); return {ok=true,code='OK'}
            end}
            local tiers={'LOWER','INTERMEDIATE','UPPER','HIGHEST'}
            for _,tier in ipairs(tiers) do
                local run={dungeonId='DUN_MUT_FOREST',elapsedTicks=1,state='ACTIVE',graph={},
                    environment={testForceInvasion=true,mutationDifficulty={monsterTier=tier}}}
                local result=_DimensionalInvasionDomainLogic:Advance(run)
                assert(result.ok==true,tostring(result.code))
                assert(run.environment.invasionActive==true and run.environment.dimensionalBoss.monsterId=='dimensional-fixture')
            end
            assert(withdrawals==#tiers)
        """)
        self.assertEqual(
            [self.lua.globals().capturedDimensionalPoolIds[i] for i in range(1, 5)],
            ["DUN_LOW_FOREST", "DUN_MID_FOREST", "DUN_UP_FOREST", "DUN_TOP_FOREST"],
        )

    def test_drop_bonus_changes_probability_without_changing_quantity(self):
        self.lua.execute("""
            _DungeonCatalogLogic={GetDungeon=function()return {gradeOrder=1} end}
            _DungeonContentRepositoryLogic={GetMonsterDefinition=function()return {monsterKind='NORMAL'} end,
                GetMonsterDropEntries=function()return {{entryId='material',itemKind='MATERIAL',
                    itemTemplateId='MAT_FIXTURE',chanceBp=4000,minQuantity=2,maxQuantity=4,minGradeOrder=1}} end}
            _DungeonExplorationRulesLogic={GetRareRewardChanceBp=function(_,snapshots,value)return value end}
            _SettlementRewardPolicyLogic={
                StableRewardRoll=function(_,run,salt,maximum)
                    if string.find(salt,':quantity',1,true)~=nil then return 2 end
                    return 4500
                end,
                RetainDiscreteDrop=function()return true end,
            }
            _ResourceEconomyCatalogLogic={GetSettlementNumber=function(_,key)return key=='BOSS_MIN_CONTRIBUTION_BP' and 1000 or 10000 end}
            local base={schemaVersion=1,monsterTier='UPPER',supplyShortage=false,trapOverload=false,
                recoveryReduction=false,physicalDef=0,magicRes=0,monsterAtk=0,rivalBuff=false}
            local source={monsterId='fixture',encounterKind='MONSTER',battleKey='b1',rewardBp=10000}
            local party={snapshots={},monsterDropSources={source}}
            local run={dungeonId='DUN_MUT_FOREST',dungeonGrade='MUTATION',manual={environment={mutationDifficulty=base}}}
            boostedChance=_ManualProgressionCargoSupportLogic:ApplyMutationDropRateBonusBp(run,4000,10000)
            boosted={}
            _ManualProgressionCargoSupportLogic:AppendAuthoredMonsterDropsForBattle(boosted,run,party,10000,10000,'')
            base.monsterTier='LOWER'
            unboosted={}
            _ManualProgressionCargoSupportLogic:AppendAuthoredMonsterDropsForBattle(unboosted,run,party,10000,10000,'')
        """)
        self.assertEqual(self.lua.globals().boostedChance, 4600)  # UPPER=5 points => +15% drop rate
        self.assertEqual(len(self.lua.globals().boosted), 1)
        self.assertEqual(self.lua.globals().boosted[1].quantity, 4)
        self.assertEqual(len(self.lua.globals().unboosted), 0)

    def test_trap_overload_scales_only_trap_hp_damage_and_fallback(self):
        self.lua.execute("""
            function deepCopy(value)
                if type(value)~='table' then return value end
                local result={};for key,item in pairs(value)do result[key]=deepCopy(item)end;return result
            end
            _AsyncSnapshotLogic={CopyValue=function(_,value)return deepCopy(value) end}
            trapRun={environment={weeklyMutation={trapDamageBp=20000}}}
            authored={{op='PARTY_MAX_HP_DAMAGE_RATE',value=0.1},{op='TARGET_MAX_HP_DAMAGE_RATE',value=0.2},
                {op='SUPPLY_DELTA',value=-3}}
            scaled=_ManualExplorationActivityDomainLogic:BuildTrapDamageScaledOperations(trapRun,authored)
            capturedHpDelta=0
            _ExplorationPartyHpDomainLogic={
                BuildPartyHpDeltaPlan=function(_,party,delta)capturedHpDelta=delta;return {ok=true} end,
                CommitPartyHpDeltaPlan=function()return {ok=true} end,
            }
            _ExplorationResourceDeltaDomainLogic={ApplyThemeActionResult=function(self,p,r) if type(r)=='table' and r.supplyAfter~=nil then self:SetSupply(p,r.supplyAfter) end return r end,SetSupply=function(_,party,value)party.supply=value end}
            fallbackParty={supply=10}
            fallback=_ManualExplorationActivityDomainLogic:SupportResolveMiniGameTrapFailure(
                trapRun,fallbackParty,{trapId='fallback'}, {})
        """)
        authored = self.lua.globals().authored
        scaled = self.lua.globals().scaled
        self.assertAlmostEqual(authored[1].value, 0.1)
        self.assertAlmostEqual(scaled[1].value, 0.2)
        self.assertAlmostEqual(scaled[2].value, 0.4)
        self.assertEqual(scaled[3].value, -3)
        self.assertTrue(self.lua.globals().fallback.ok)
        self.assertEqual(self.lua.globals().capturedHpDelta, -2000)
        self.assertEqual(self.lua.globals().fallbackParty.supply, 8)

    def test_canonical_rival_power_scaling_preserves_profile_and_generated_contract(self):
        self.lua.execute("""
            originalRivals={{schemaVersion=2,characterId='anon-rival-1',slotId='S1',power=500,
                stats={str=10,agi=6,int=8,vit=12,sense=7,luck=5},
                equipmentBonuses={powerScore=20,maxHp=30,attack=20,magic=10,weaponTemplateId='eq-rival'},
                skillSlots={{skillId='skill-fixture'}},uniqueSkillId='',uniqueSkillLevel=1,
                maxHp=200,attack=56,magic=40,currentHpBp=8000}}
            scaledOnce=_AsyncSnapshotLogic:ScaleCombatantsByPowerPercent(originalRivals,125)
            scaledResume=_AsyncSnapshotLogic:ScaleCombatantsByPowerPercent(originalRivals,125)

            generatedTemplate={combatants={{schemaVersion=2,characterId='template-member',power=17,
                stats={str=4,agi=4,int=4,vit=4,sense=4,luck=4},equipmentBonuses={powerScore=0},
                uniqueSkillId='',uniqueSkillLevel=1,maxHp=777,attack=88,magic=66}}}
            generated=_AsyncSnapshotLogic:BuildGeneratedBandSnapshot(generatedTemplate,240,'LOW',1,1)
        """)
        original = self.lua.globals().originalRivals[1]
        scaled = self.lua.globals().scaledOnce.combatants[1]
        resumed = self.lua.globals().scaledResume.combatants[1]
        self.assertEqual(original.stats.str, 10)
        self.assertEqual(original.attack, 56)
        self.assertEqual((scaled.characterId, scaled.slotId), ("anon-rival-1", "S1"))
        self.assertEqual(scaled.equipmentBonuses.weaponTemplateId, "eq-rival")
        self.assertEqual(scaled.skillSlots[1].skillId, "skill-fixture")
        self.assertEqual(self.lua.globals().scaledOnce.targetPower, 625)
        self.assertEqual(scaled.power, 625)
        self.assertEqual((scaled.stats.str, scaled.stats.int, scaled.stats.vit), (13, 10, 15))
        self.assertEqual((scaled.maxHp, scaled.attack, scaled.magic), (224, 68, 48))
        self.assertEqual((resumed.power, resumed.maxHp, resumed.attack, resumed.magic),
                         (scaled.power, scaled.maxHp, scaled.attack, scaled.magic))
        generated = self.lua.globals().generated
        self.assertEqual(generated.power, 300)
        self.assertEqual(generated.combatants[1].power, 300)
        self.assertEqual(generated.combatants[1].stats.str, 5)
        self.assertEqual((generated.combatants[1].maxHp, generated.combatants[1].attack,
                          generated.combatants[1].magic), (777, 88, 66))
        self.assertEqual(generated.combatants[1].characterId, "generated-band-1-1")
        self.assertEqual(self.lua.globals().generatedTemplate.combatants[1].power, 17)
        self.assertEqual(self.lua.globals().generatedTemplate.combatants[1].stats.str, 4)

    def test_frozen_dispatch_applies_supply_cap_and_rival_boost(self):
        self.lua.execute("""
            _AutoExplorationPolicyCatalogLogic={GetInteger=function(_,key)
                return key=='DEFAULT_MAX_SUPPLY' and 100 or 100
            end}
            _DungeonExplorationRulesLogic={GetPartyExplorationModifier=function()return 10 end}
            local rival={schemaVersion=2,characterId='rival',power=500,
                stats={str=10,agi=6,int=8,vit=12,sense=7,luck=5},
                equipmentBonuses={powerScore=20,maxHp=30,attack=20,magic=10},
                uniqueSkillId='',uniqueSkillLevel=1,maxHp=200,attack=56,magic=40,currentHpBp=10000}
            frozenRun={playerPartyId='P01',partyOrder={'P01','P02'},graph={startOrder={'N1','N2'}},dungeonTheme='FOREST',
                environment={mutationDifficulty={supplyShortage=true,rivalBuff=true},weeklyMutation={startingSupply=50}},
                parties={P01={maxSupply=100,mobility=3,snapshots={{power=100}}},
                    P02={maxSupply=100,mobility=3,snapshots={rival}}}}
            _AutoExplorationSimulationLogic:ApplyFrozenDispatchParties(frozenRun)
        """)
        player = self.lua.globals().frozenRun.parties.P01
        rival = self.lua.globals().frozenRun.parties.P02
        self.assertEqual((player.maxSupply, player.supply), (70, 60))
        self.assertEqual((rival.mobility, rival.snapshots[1].power), (4, 625))
        self.assertEqual((rival.snapshots[1].maxHp, rival.snapshots[1].attack, rival.snapshots[1].magic),
                         (224, 68, 48))
        self.assertEqual((player.nodeId, rival.nodeId), ("N1", "N2"))

    def test_manual_and_auto_rival_power_scaling_are_identical_from_frozen_source(self):
        self.lua.execute("""
            function rivalFixture()
                return {schemaVersion=2,characterId='rival',power=500,
                    stats={str=10,agi=6,int=8,vit=12,sense=7,luck=5},
                    equipmentBonuses={powerScore=20,maxHp=30,attack=20,magic=10},
                    uniqueSkillId='',uniqueSkillLevel=1,maxHp=200,attack=56,magic=40,currentHpBp=10000}
            end
            local cfg={schemaVersion=1,monsterTier='UPPER',supplyShortage=false,trapOverload=false,
                recoveryReduction=false,physicalDef=0,magicRes=0,monsterAtk=0,rivalBuff=true}
            _CalendarRuleCatalogLogic={GetUtcWeekIndex=function()return 1 end}
            _ExplorationRuleCatalogLogic.GetPortOpenTick=function()return 100 end
            _ExplorationRuleCatalogLogic.GetCollapseTick=function()return 200 end
            _DungeonCatalogLogic={GetDungeon=function()return {nodeMapId='GRAPH',gradeOrder=5,themeId='FOREST'} end,
                GetGraph=function()return {graphId='GRAPH',startOrder={'N1','N2'}} end}
            _DungeonExplorationRulesLogic={
                BuildSessionNodeLayout=function()return {ok=true,graph={graphId='GRAPH',startOrder={'N1','N2'}}} end,
                GetPartyMobility=function()return 3 end,
                CalculateStartingSupply=function()return 100 end,
                GetPartyExplorationModifier=function()return 0 end,
                HasPartyExplorationFlag=function()return false end,
            }
            _ManualExplorationPartyDomainLogic={GetPartyVisionRadius=function()return 1 end}
            local actualApply=_ManualExplorationRunDomainLogic.SupportApplyGeneratedNodeLayout
            _ManualExplorationRunDomainLogic.SupportApplyGeneratedNodeLayout=function(_,run,dungeon,generated)
                run.graph=generated.graph;return {ok=true,code='OK'}
            end
            manualPowerRun={seed=1,runId='manual-power',partyOrder={'P01','P02'},playerPartyId='P01',
                environment={mutationDifficulty=copy(cfg)},matchSummary={partyCount=2},
                parties={P01={snapshots={{power=100}}},P02={snapshots={rivalFixture()}}}}
            manualConfigured=_ManualExplorationRunDomainLogic:ConfigureDungeonSession(
                manualPowerRun,'DUN_MUT_FOREST','FOREST','MUTATION')
            _ManualExplorationRunDomainLogic.SupportApplyGeneratedNodeLayout=actualApply

            autoBase={playerPartyId='P01',partyOrder={'P01','P02'},graph={startOrder={'N1','N2'}},dungeonTheme='FOREST',
                environment={mutationDifficulty=copy(cfg),weeklyMutation={startingSupply=100}},
                parties={P01={maxSupply=100,mobility=3,snapshots={{power=100}}},
                    P02={maxSupply=100,mobility=3,snapshots={rivalFixture()}}}}
            autoFirst=copy(autoBase);autoResume=copy(autoBase)
            _AutoExplorationPolicyCatalogLogic={GetInteger=function(_,key)return 100 end}
            _AutoExplorationSimulationLogic:ApplyFrozenDispatchParties(autoFirst)
            _AutoExplorationSimulationLogic:ApplyFrozenDispatchParties(autoResume)
        """)
        self.assertTrue(self.lua.globals().manualConfigured.ok)
        manual = self.lua.globals().manualPowerRun.parties.P02
        auto = self.lua.globals().autoFirst.parties.P02
        resumed = self.lua.globals().autoResume.parties.P02
        for field in ("power", "maxHp", "attack", "magic"):
            self.assertEqual(manual.snapshots[1][field], auto.snapshots[1][field])
            self.assertEqual(auto.snapshots[1][field], resumed.snapshots[1][field])
        for stat in ("str", "agi", "int", "vit", "sense", "luck"):
            self.assertEqual(manual.snapshots[1].stats[stat], auto.snapshots[1].stats[stat])
            self.assertEqual(auto.snapshots[1].stats[stat], resumed.snapshots[1].stats[stat])
        self.assertEqual((manual.mobility, auto.mobility, resumed.mobility), (4, 4, 4))

    def test_frozen_rival_mobility_survives_schema_grants_and_expiry(self):
        self.h.load_class("ExplorationModifierPolicyLogic", {"ClampInteger"})
        self.h.load_class("ManualExplorationRunDomainLogic", {"EnsureRunPartySchema"})
        self.lua.execute("""
            local previousRules=_ExplorationRuleCatalogLogic.GetInteger
            _ExplorationRuleCatalogLogic.GetInteger=function(self,key)
                local values={MOBILITY_FINAL_MIN=1,MOBILITY_FINAL_MAX=35,RESOURCE_DELTA_RETAINED=128,
                    MANUAL_ACTION_GAUGE_READY=100,MANUAL_PARTY_PERCENT_CAP=100}
                if values[key]~=nil then return values[key] end
                return previousRules(self,key)
            end
            _ExplorationMobilityPolicyLogic={GetPartyMobility=function()return 3 end}
            -- Unrelated migration ports are isolated; the actual schema mobility call executes.
            _ManualExplorationPartyDomainLogic={
                EnsureWaitRecoveryPolicy=function()return {ok=true} end,
                GetPartySchemaMobility=function(_,party,theme)
                    return _ExplorationResourceDeltaDomainLogic:ResolveMobility(party,theme)
                end,
                GetPartySchemaExhaustionPenalty=function()return 0 end,
                GetPartyVisionRadius=function()return 1 end,
                EnsureDiscoveredNodeTypes=function(_,party)party.discoveredNodeTypes={} end}
            _ExplorationCombatDefeatDomainLogic={EnsureCombatDefeatPolicy=function()
                return {ok=true,policy={algorithm='player-combat-defeat-v1'}} end}
            _ManualExplorationActivityDomainLogic.EnsureActivityToken=function()end
            _TreasureChestDomainLogic={EnsureKeyState=function()end}
            _ExplorationPartyHpDomainLogic={EnsurePartyHp=function()return {ok=true} end}
            mobilityCases={}
            for _,mode in ipairs({'MANUAL','AUTO'}) do
                local run={dungeonTheme='FOREST',elapsedTicks=10,partyOrder={'P','R'},
                    playerPartyId=mode=='AUTO' and 'P' or nil,
                    environment={mutationDifficulty={rivalBuff=true}},
                    parties={P={partyId='P',mobility=3,snapshots={}},
                        R={partyId='R',mobility=4,snapshots={}}}}
                local row={}
                row.schemaOk=_ManualExplorationRunDomainLogic:EnsureRunPartySchema(run).ok
                row.initial={run.parties.P.mobility,run.parties.R.mobility}
                for _,id in ipairs(run.partyOrder) do
                    _ExplorationResourceDeltaDomainLogic:GrantMobility(run,run.parties[id],2,5)
                end
                row.granted={run.parties.P.mobility,run.parties.R.mobility}
                row.repeatOk=_ManualExplorationRunDomainLogic:EnsureRunPartySchema(run).ok
                row.repeated={run.parties.P.mobility,run.parties.R.mobility}
                run.elapsedTicks=15
                for _,id in ipairs(run.partyOrder) do
                    _ExplorationResourceDeltaDomainLogic:ExpireMobility(run,run.parties[id])
                end
                row.expired={run.parties.P.mobility,run.parties.R.mobility}
                local capped=copy(run)
                _ExplorationResourceDeltaDomainLogic:GrantMobility(capped,capped.parties.R,100,1)
                row.capped=capped.parties.R.mobility
                local reduced=copy(run)
                _ExplorationResourceDeltaDomainLogic:GrantMobility(reduced,reduced.parties.R,-100,1)
                row.minimum=reduced.parties.R.mobility
                local disabled=copy(run);disabled.environment.mutationDifficulty.rivalBuff=false
                _ExplorationResourceDeltaDomainLogic:RefreshMobility(disabled,disabled.parties.R)
                row.disabled=disabled.parties.R.mobility
                local ordinary=copy(run);ordinary.environment.mutationDifficulty=nil
                _ExplorationResourceDeltaDomainLogic:RefreshMobility(ordinary,ordinary.parties.R)
                row.ordinary=ordinary.parties.R.mobility
                mobilityCases[mode]=row
            end
        """)
        for mode in ("MANUAL", "AUTO"):
            case = self.lua.globals().mobilityCases[mode]
            self.assertTrue(case.schemaOk)
            self.assertTrue(case.repeatOk)
            for stage, expected in (("initial", (3, 4)), ("granted", (5, 6)),
                                    ("repeated", (5, 6)), ("expired", (3, 4))):
                self.assertEqual((case[stage][1], case[stage][2]), expected)
            self.assertEqual((case.capped, case.minimum, case.disabled, case.ordinary), (35, 1, 3, 3))

    def test_settlement_applies_exp_meso_once_and_freezes_retry(self):
        self.lua.execute("""
            _CharacterProgressionRepositoryLogic={GetSettlementReward=function()return {
                baseGold=100,retainedBp=10000,quantityBase=0,quantityModulo=1,itemTemplateId='',itemKind=''} end}
            settlementParty={partyId='P01',resourceScore=0,retainedRewardBp=10000,snapshots={},
                recoveredResources={schemaVersion=2}}
            _SettlementRewardPolicyLogic.GetExplorationParty=function()return settlementParty end
            _DimensionalInvasionDomainLogic={ApplyFailureLoss=function()end}
            _PersonalityPolicyLogic={GetDungeonPartyModifiers=function()return {goldBonusBp=0} end}
            _SettlementRewardSupportLogic={SupportBuildProgressionDropItems=function()return {} end}
            _ResourceEconomyCatalogLogic={
                GetSettlementNumber=function(_,key)return 10000 end,
                GetSettlementGrade=function()return {} end,
                GetSettlementJson=function()return {} end,
            }
            _ManaStoneSettlementPolicyLogic={BuildConversionReceipt=function()return {totalMeso=0} end,
                RemoveConvertedManaStones=function(_,wallet)return wallet end}
            settlementCfg={schemaVersion=1,monsterTier='UPPER',supplyShortage=false,trapOverload=false,
                recoveryReduction=false,physicalDef=0,magicRes=0,monsterAtk=0,rivalBuff=false}
            settlementRun={runId='mutation:settle',seed=1,winner='PARTY',dungeonGrade='MUTATION',
                manual={dungeonGrade='MUTATION',environment={mutationDifficulty=settlementCfg},parties={P01=settlementParty}}}
            settlementCargo=_SettlementLogic:BuildRewardCargo(settlementRun)
            expCargo={walletRewards={},items={{kind='MATERIAL',quantity=1,experienceValue=100}}}
            settlementExp=_SettlementLogic:ComputeCargoExperience(settlementRun,expCargo,settlementParty)
            firstSettlement=_SettlementLogic:EnsureSettlement(settlementRun)
            settlementCfg.monsterTier='HIGHEST'
            settlementCfg.rivalBuff=true
            secondSettlement=_SettlementLogic:EnsureSettlement(settlementRun)
            -- Missing config in an envelope resolves through boolean and/or branches: ordinary runs earn no default bonus.
            normalRewards={}
            for _,kind in ipairs({'MANUAL','AUTO'}) do
                local normal={runId='normal:'..kind,seed=1,winner='PARTY',dungeonGrade='LOWER'}
                local inner={dungeonGrade='LOWER',environment={},parties={P01=settlementParty}}
                if kind=='MANUAL' then normal.manual=inner else normal.autoSimulation={run=inner} end
                normalRewards[kind]={gold=_SettlementLogic:BuildRewardCargo(normal).gold,
                    exp=_SettlementLogic:ComputeCargoExperience(normal,expCargo,settlementParty)}
            end
        """)
        self.assertEqual(self.lua.globals().settlementCargo.gold, 120)  # 5 points => +20% meso
        self.assertEqual(self.lua.globals().settlementExp, 125)  # 5 points => +25% EXP
        first = self.lua.globals().firstSettlement
        second = self.lua.globals().secondSettlement
        self.assertEqual(first.cargo.gold, 120)
        self.assertEqual(second.cargo.gold, 120)
        self.assertEqual(first.settlementId, second.settlementId)
        for kind in ("MANUAL", "AUTO"):
            self.assertEqual(self.lua.globals().normalRewards[kind].gold, 100)
            self.assertEqual(self.lua.globals().normalRewards[kind].exp, 100)


if __name__ == "__main__":
    unittest.main(verbosity=2)
