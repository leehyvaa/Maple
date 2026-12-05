"""Execute mutation entry, validation, persistence and normalization contracts.

Production mLua methods and property tables are loaded unchanged by the shared
Lua54 harness. Entity/catalog rows, graph/rival generation, the durable writer
and unrelated migration steps are explicit ports; this is not a Maker test.
"""
import csv
import unittest
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness, property_initializers


class MutationEntryContracts(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        tables = {}
        # f9e6f4e3a: public (rotation/option/rule) and server-only mutation tables all read through the real
        # GameDataRepositoryLogic, which delegates to the native _DataService; serve the authored CSVs there.
        for name in ('MutationDungeonData', 'MutationEncounterPoolData', 'MutationRotationData',
                     'MutationDifficultyOptionData', 'MutationRuleData'):
            with (ROOT / 'RootDesk/MyDesk/Data/Catalogs' / (name + '.csv')).open(encoding='utf-8-sig', newline='') as stream:
                rows = list(csv.DictReader(stream))
            tables[name] = self.lua.table_from({
                'GetRowCount': lambda _, rows=rows: len(rows),
                'GetCell': lambda _, index, column, rows=rows: rows[int(index)-1][column],
            })
        native = self.lua.globals()._DataService
        self.lua.globals()._DataService = self.lua.table_from({
            'GetTable': lambda _, name: tables[name] if name in tables else native.GetTable(native, name)})
        self.h.load_class('GameDataRepositoryLogic')
        self.h.load_class('PlayerResourceSettingsDomainLogic')
        for name, methods in {
            "AutoExplorationPolicyCatalogLogic": {"NormalizeStrategyPlan", "NormalizeTokenList",
                "IsCanonicalStrategyId", "GetCanonicalStrategyIds", "TryBuildStrategyPlanFromDirective"},
            "PlayerRunStateComponent": {"PreflightStartRun"},
            "PlayerRunStateSupportLogic": {"SupportStartRun"},
            "PendingJobSupportLogic": {"SupportStartAutoExploration", "SupportPreflightAutoExploration",
                "SupportBuildAutoFrozenSnapshot"},
            "ManualExplorationApplicationLogic": {"SetMutationConfig", "StartRun", "Failure", "Result"},
            "PlayerResourceMigrationSupportLogic": {"SupportMigrateToCurrent", "SupportValidateStoredSettings"},
        }.items():
            self.h.load_class(name, methods)
        self.lua.execute("""
            _SystemTextCatalogLogic={Get=function(_,key)return key end}
            _AsyncSnapshotLogic={CopyValue=function(_,value)return copy(value) end}
            _AutoSnapshotRetentionLogic={Cleanup=function()end}
            _AutoExplorationPolicyCatalogLogic.IsAcceptedSimulationDirective=function()return true end
            _AutoExplorationPolicyCatalogLogic.GetDirective=function(_,id)
                return id=='BOSS' and {} or nil
            end
            _AutoExplorationPolicyCatalogLogic.GetInteger=function()return 1 end
            _DungeonCatalogLogic={GetDungeon=function(_,id)
                return id=='DUN_LOW_FOREST' and {enabled=true,grade='LOWER',dungeonId=id,themeId='FOREST'}
                    or _MutationSchedulePolicyLogic:GetMutationDungeon(id)
            end}
            pending={AutoJobKey=function(_,id)return 'AUTO:'..id end,
                HasAppliedOperation=function(_,data,id)return data.lastActionId==id end}
            resourceData={schemaVersion=4,dataVersion=1,mutationConfigs={schemaVersion=1}}
            energyCalls=0
            resources={GetData=function()return resourceData end,
                CreateWorkingCopy=function()return copy(resourceData) end,
                ConsumeEnergy=function()energyCalls=energyCalls+1;return {ok=true,mutated=true}end}
            runData={version=4,state='NONE',run={}}
            _PlayerRunStateComponent.GetData=function()return runData end
            runState={Failure=function(_,code,version)return {ok=false,code=code,version=version}end,
                Success=function(_,run,version,mutated)return {ok=true,version=version,mutated=mutated,run=run}end}
            manualRequest={dungeonId='DUN_MUT_FOREST',expectedVersion=4,clientActionId='new',squadId='S'}
            -- Native owner and expensive generation are independent ports, not replacement entry rules.
            owner={GetComponent=function()return nil end}
        """)
        # Friday 2026-09-18 12:00 KST: RUINS/CANYON open, FOREST closed.
        self.lua.globals().DateTime.UtcNow.Elapsed = self.ms("2026-09-18T12:00:00+09:00")

    @staticmethod
    def ms(value):
        return int(datetime.fromisoformat(value).timestamp() * 1000)

    def test_actual_multiline_properties_ignore_comment_and_string_braces(self):
        source = 'property table Rows = {\n a="}", -- ] }\n b={1,2}\n}\nproperty integer Count = 3\n'
        parsed = dict(property_initializers(source))
        self.assertEqual(self.lua.eval(parsed["Rows"]).b[2], 2)
        self.assertEqual(self.lua.eval(parsed["Count"]), 3)
        self.assertEqual(self.lua.eval('_MutationDifficultyPolicyLogic:GetLevelPercent("monsterAtk", 3)'), 80)

    def test_config_validation_is_bounded_detached_and_score_is_canonical(self):
        self.lua.execute("""
            local p=_MutationDifficultyPolicyLogic
            assert(p:ComputeTotalScore(nil)==5)
            local maximum={schemaVersion=1,monsterTier='HIGHEST',supplyShortage=true,
                trapOverload=true,recoveryReduction=true,physicalDef=3,magicRes=3,monsterAtk=3,rivalBuff=true}
            assert(p:ComputeTotalScore(maximum)==27)
            for _,bad in ipairs({{physicalDef=1.5},{magicRes=-1},{monsterAtk=4},{monsterAtk=math.huge},
                {monsterAtk=0/0},{monsterTier='FREE'},{trapOverload=1},{schemaVersion=2},{unknown={}}, {[1]='x'}}) do
                assert(not p:ValidateConfig(bad).ok, 'invalid choice accepted')
            end
            local checked=p:ValidateConfig(maximum)
            assert(checked.ok and p:ConfigEquals(maximum,checked.config))
            maximum.monsterAtk=0;assert(checked.config.monsterAtk==3, 'input alias')
            local safe=p:NormalizeConfig({physicalDef=1.5,monsterTier='FREE',unknown={bad=true}})
            assert(safe.physicalDef==0 and safe.monsterTier=='UPPER' and safe.unknown==nil)
            assert(p:ResolveThemeKey('UNKNOWN')=='')
        """)

    def test_rotation_changes_at_four_kst_not_midnight(self):
        schedule = self.h.classes["MutationSchedulePolicyLogic"]
        reset = datetime(2026, 9, 14, 4, tzinfo=timezone(timedelta(hours=9)))
        self.assertEqual(schedule.GetDayOfWeek(schedule, int(reset.timestamp()*1000)-1), 7)
        expected = [2, 2, 2, 2, 2, 5, 5]
        for offset, count in enumerate(expected):
            when = int((reset + timedelta(days=offset)).timestamp()*1000)
            self.assertEqual(schedule.GetDayOfWeek(schedule, when), offset+1)
            self.assertEqual(len(list(schedule.GetOpenDungeonsToday(schedule, when).keys())), count)
        self.assertFalse(schedule.IsDungeonOpenToday(schedule, "DUN_MUT_FOREST", self.ms("2026-09-18T04:00:00+09:00")))
        self.assertTrue(schedule.IsDungeonOpenToday(schedule, "DUN_MUT_FOREST", self.ms("2026-09-19T04:00:00+09:00")))

    def test_saved_theme_aliases_have_deterministic_precedence_and_bounded_shape(self):
        self.lua.execute("""
            local p=_MutationDifficultyPolicyLogic
            local legacy={schemaVersion=8,DUN_MUT_FOREST={monsterTier='LOWER'},FOREST={monsterTier='HIGHEST'},
                DUN_MUT_CANYON={trapOverload=true},UNKNOWN={monsterTier='LOWER'}}
            local migrated=p:NormalizeConfigMap(legacy)
            assert(migrated.schemaVersion==1 and migrated.FOREST.monsterTier=='HIGHEST')
            assert(migrated.CANYON.trapOverload and migrated.UNKNOWN==nil and migrated.DUN_MUT_FOREST==nil)
            legacy.FOREST.monsterTier='LOWER';assert(migrated.FOREST.monsterTier=='HIGHEST')
        """)

    def test_manual_and_auto_reject_closed_or_nonmutation_injection_before_work(self):
        self.lua.execute("""
            local manual=_PlayerRunStateComponent:PreflightStartRun(manualRequest)
            assert(manual.code=='MUTATION_DUNGEON_CLOSED')
            local started=_PlayerRunStateSupportLogic:SupportStartRun(runData,owner,runState,'p',4,'new',
                'DUN_MUT_FOREST','S',nil,nil,nil,nil,resources,'STANDARD',{},nil)
            assert(started.code=='MUTATION_DUNGEON_CLOSED')
            local data={jobs={}}
            local auto=_PendingJobSupportLogic:SupportPreflightAutoExploration(data,owner,pending,'S',
                'DUN_MUT_FOREST','BOSS','new',nil,nil,nil,resources,nil)
            assert(auto.code=='MUTATION_DUNGEON_CLOSED')
            local dispatched=_PendingJobSupportLogic:SupportStartAutoExploration(data,owner,pending,'S',
                'DUN_MUT_FOREST','BOSS','new',nil,nil,nil,resources,'STANDARD',{},nil)
            assert(dispatched.code=='MUTATION_DUNGEON_CLOSED' and energyCalls==0)
            manualRequest.dungeonId='DUN_LOW_FOREST';manualRequest.mutationDifficulty={}
            assert(_PlayerRunStateComponent:PreflightStartRun(manualRequest).code=='MUTATION_CONFIG_NOT_ALLOWED')
            for _,bad in ipairs({false,1,'bad'}) do
                local rejected=_PendingJobSupportLogic:SupportPreflightAutoExploration(data,owner,pending,'S',
                    'DUN_LOW_FOREST','BOSS','new',nil,nil,nil,resources,{mutationDifficulty=bad})
                assert(rejected.code=='MUTATION_CONFIG_INVALID')
            end
            assert(energyCalls==0)
        """)

    def test_retry_after_rotation_returns_existing_receipt_without_new_gate_or_energy(self):
        self.lua.execute("""
            runData.lastActionId='new';runData.state='ACTIVE'
            assert(_PlayerRunStateComponent:PreflightStartRun(manualRequest).duplicate)
            local started=_PlayerRunStateSupportLogic:SupportStartRun(runData,owner,runState,'p',4,'new',
                'DUN_MUT_FOREST','S',nil,nil,nil,nil,resources,'STANDARD',{},nil)
            assert(started.ok and started.mutated==false)
            local data={lastActionId='new',jobs={['AUTO:S']={jobId='prior'}}}
            local preflight=_PendingJobSupportLogic:SupportPreflightAutoExploration(data,owner,pending,'S',
                'DUN_MUT_FOREST','BOSS','new',nil,nil,nil,resources,nil)
            assert(preflight.duplicate)
            local auto=_PendingJobSupportLogic:SupportStartAutoExploration(data,owner,pending,'S',
                'DUN_MUT_FOREST','BOSS','new',nil,nil,nil,resources,'STANDARD',{},nil)
            assert(auto.ok and not auto.mutated and auto.job.jobId=='prior' and energyCalls==0)
        """)

    def test_auto_charge_receipt_survives_pending_operation_eviction(self):
        self.h.load_class("PendingJobSupportLogic", {"SupportStartAutoExploration", "SupportNormalizeAppliedOperations"})
        self.h.load_class("PendingJobComponent", {"AutoJobKey", "HasAppliedOperation",
                                                   "MarkAppliedOperation", "CancelAutoExploration"})
        self.h.load_class("PlayerResourceSupportLogic", {"SupportConsumeEnergy"})
        self.lua.execute("""
            local support = _PendingJobSupportLogic
            local resourceSupport = _PlayerResourceSupportLogic
            local pending = _PendingJobComponent
            _PersistenceRuntimePolicyCatalogLogic = {GetInteger=function(_, key)
                assert(key == 'CHARACTER_OPERATION_HISTORY_MAX')
                return 64
            end}
            _ResourceEconomyCatalogLogic = {GetNumber=function(_, key)
                assert(key == 'ENERGY_COST_PER_EXPEDITION')
                return 1
            end}
            resourceSupport.SupportRefreshEnergy = function() return {ok=true} end
            resourceSupport.SupportIndexAppliedOperation = function(_, data, id, value)
                data.appliedOps[id] = value
                return 0
            end
            _CommerceEntitlementLogic = {GetAutoSlotStatus=function() return {available=1} end,
                GetDungeonModifiers=function() return {} end}
            _CalendarRuleCatalogLogic = {GetUtcWeekIndex=function() return 1 end}
            _ExplorationRuleCatalogLogic.GetCollapseTick = function() return 72 end
            _AutoExplorationLogic = {BuildDungeonLayoutSnapshotForSession=function()
                return {environmentGimmicks={}}
            end}
            _ExplorationTestOverrideLogic = {ConsumeInvasion=function() end}
            support.SupportValidateAutoExplorationSquad = function()
                return {ok=true, active={squadId='S', memberIds={'A'}}, snapshots={{power=1}}}
            end
            support.SupportBuildAutoExplorationRivals = function()
                return {jobSeed=1, matchedRivals={parties={}, bandCounts={}},
                    publicOwnerId='p', eligibleRivalCount=0}
            end
            support.SupportBuildAutoFrozenSnapshot = function()
                return {environmentSnapshot={}}
            end
            local persisted = 0
            support.SupportPersistAutoJob = function(_, owner, jobs, data, frozen, jobId, key,
                    actionId, energyId)
                persisted = persisted + 1
                local job = {jobId=jobId, state='RUNNING', liveAuto=true,
                    entryEnergyOperationId=energyId}
                data.jobs[jobs:AutoJobKey('S')] = job
                jobs:MarkAppliedOperation(data, actionId)
                return {ok=true, job=job, data=data, payloadJson='fixture'}
            end
            local function freshLedger()
                return {energy={current=1, max=1, nextRechargeAtUtcMs=0, rechargeIntervalMs=1000},
                    appliedOps={schemaVersion=1}, energySpendAmounts={schemaVersion=1}, dataVersion=1}
            end
            local ledger = freshLedger()
            local jobs = {schemaVersion=1, dataVersion=1, jobs={}, appliedOps={schemaVersion=1, entries={schemaVersion=1}},
                appliedOpOrder={'__ORDER_SENTINEL__'}}
            pending.CreateWorkingCopy = function() return jobs end
            pending.RestorePayload = function(_, raw) jobs = _HttpService:JSONDecode(raw) end
            local resources = {
                GetData=function() return ledger end,
                CreateWorkingCopy=function() return ledger end,
                ConsumeEnergy=function(_, id, now)
                    return resourceSupport:SupportConsumeEnergy(ledger, id, now)
                end,
            }
            local function start(action)
                return support:SupportStartAutoExploration(jobs, owner, pending, 'S',
                    'DUN_LOW_FOREST', 'BOSS', action, nil, nil, nil, resources, 'STANDARD', {}, nil)
            end
            local first = start('A')
            assert(first.ok and first.mutated and ledger.energy.current == 0)
            assert(ledger.appliedOps['auto-energy:A'] == true and persisted == 1)
            local sameJob = start('A')
            assert(sameJob.ok and not sameJob.mutated and sameJob.job.jobId == first.job.jobId)
            assert(persisted == 1 and ledger.energy.current == 0)
            local cancelled = pending:CancelAutoExploration('S', first.job.jobId, 'cancel-original')
            assert(cancelled.ok and cancelled.mutated and cancelled.entryEnergyOperationId == '')
            for n=1,62 do
                local empty = pending:CancelAutoExploration('S', '', 'cancel-empty:' .. n)
                assert(empty.ok and empty.mutated)
            end
            assert(pending:HasAppliedOperation(jobs, 'A'))
            local lastEmpty = pending:CancelAutoExploration('S', '', 'cancel-empty:63')
            assert(lastEmpty.ok and lastEmpty.mutated)
            assert(not pending:HasAppliedOperation(jobs, 'A'))
            assert(ledger.appliedOps['auto-energy:A'] == true)
            local reused = start('A')
            assert(not reused.ok and reused.code == 'ACTION_ID_REUSED')
            assert(persisted == 1 and jobs.jobs[pending:AutoJobKey('S')] == nil)
            assert(ledger.energy.current == 0)
            local fresh = start('Z')
            assert(not fresh.ok and fresh.code == 'ENERGY_EMPTY')
            -- A failed UOW restores both domain snapshots; the same request can spend once on retry.
            ledger = freshLedger()
            jobs = {schemaVersion=1, dataVersion=1, jobs={}, appliedOps={schemaVersion=1, entries={schemaVersion=1}},
                appliedOpOrder={'__ORDER_SENTINEL__'}}
            local retried = start('A')
            assert(retried.ok and retried.mutated and persisted == 2)
            assert(ledger.energy.current == 0 and ledger.appliedOps['auto-energy:A'] == true)
        """)

    def test_strategy_normalization_keeps_config_without_changing_legacy_discriminator(self):
        self.lua.execute("""
            local raw={schemaVersion=1,strategyId='BOSS',huntTokens={'z','a','z'},mutationDifficulty={monsterAtk=3}}
            local plan=_AutoExplorationPolicyCatalogLogic:NormalizeStrategyPlan(raw)
            assert(plan.mutationDifficulty.monsterAtk==3 and plan.huntTokens[1]=='a' and #plan.huntTokens==2)
            raw.mutationDifficulty.monsterAtk=0;assert(plan.mutationDifficulty.monsterAtk==3)
            assert(_AutoExplorationPolicyCatalogLogic:NormalizeStrategyPlan(nil)==nil)
            assert(_AutoExplorationPolicyCatalogLogic:NormalizeStrategyPlan({strategyId='BOSS'})==nil)
        """)

    def test_auto_freezes_saved_default_and_explicit_config_even_for_planless_legacy(self):
        self.lua.execute("""
            _CommerceEntitlementLogic={GetAutoSlotStatus=function()return {available=1}end,
                GetDungeonModifiers=function()return {}end}
            _CalendarRuleCatalogLogic={GetUtcWeekIndex=function()return 1 end}
            _ExplorationRuleCatalogLogic.GetCollapseTick=function()return 72 end
            _ExplorationRuleCatalogLogic.GetPortOpenTick=function()return 6 end
            _ManualExplorationLogic={GetPartyCountForDungeon=function()return 2 end}
            _AutoExplorationLogic={BuildDungeonLayoutSnapshotForSession=function()return {environmentGimmicks={}}end,
                BuildEquipmentSkillSummary=function()return {}end}
            _ExplorationRunVersionLogic={RunRuleVersion='fixture',GraphSchemaVersion=1,AutoSnapshotRuleVersion='fixture'}
            _ExplorationTestOverrideLogic={ConsumeInvasion=function()end}
            local support=_PendingJobSupportLogic
            support.SupportValidateAutoExplorationSquad=function()return {ok=true,
                active={squadId='S',memberIds={'one'}},snapshots={{power=100}}}end
            support.SupportBuildAutoExplorationRivals=function()return {jobSeed=10,matchedRivals={parties={},bandCounts={}},
                publicOwnerId='p',eligibleRivalCount=0}end
            support.SupportPersistAutoJob=function(_,owner,pending,data,frozen)
                captured=frozen;return {ok=true,job={jobId='new'},data=data,payloadJson='fixture'}end
            local function start(plan)
                return support:SupportStartAutoExploration({jobs={}},owner,pending,'S','DUN_MUT_RUINS',
                    'BOSS','new',nil,nil,nil,resources,'STANDARD',{},plan)
            end
            assert(start(nil).ok and captured.strategyPlan==nil)
            assert(captured.mutationDifficulty.monsterTier=='UPPER')
            assert(captured.environmentSnapshot.mutationDifficulty.monsterTier=='UPPER')
            resourceData.mutationConfigs.RUINS={monsterTier='LOWER',supplyShortage=true}
            assert(start(nil).ok and captured.strategyPlan==nil)
            assert(captured.weeklyMutation.startingSupply==50 and captured.mutationDifficulty.monsterTier=='LOWER')
            resourceData.mutationConfigs.RUINS.monsterTier='HIGHEST'
            assert(captured.mutationDifficulty.monsterTier=='LOWER', 'saved alias retained')
            local input={schemaVersion=1,strategyId='BOSS',mutationDifficulty={monsterTier='INTERMEDIATE',monsterAtk=3}}
            assert(start(input).ok)
            input.mutationDifficulty.monsterAtk=0
            assert(captured.mutationDifficulty.monsterAtk==3 and captured.strategyPlan.mutationDifficulty.monsterAtk==3)
            captured.strategyPlan.mutationDifficulty.monsterAtk=1
            assert(captured.mutationDifficulty.monsterAtk==3 and captured.environmentSnapshot.mutationDifficulty.monsterAtk==3)
            assert(energyCalls==3)
        """)

    def test_resource_setter_rejects_unknown_and_avoids_duplicate_writes(self):
        self.lua.execute("""
            local p=_PlayerResourceSettingsDomainLogic
            local data={dataVersion=7,mutationConfigs={schemaVersion=1}}
            assert(p:SetMutationConfig(data,'UNKNOWN',{}).code=='MUTATION_THEME_INVALID')
            assert(p:SetMutationConfig(data,'FOREST',{monsterAtk=1.5}).code=='MUTATION_CONFIG_INVALID')
            assert(data.dataVersion==7 and data.mutationConfigs.FOREST==nil)
            local first=p:SetMutationConfig(data,'DUN_MUT_FOREST',{monsterAtk=2})
            assert(first.ok and first.mutated and data.dataVersion==8)
            local again=p:SetMutationConfig(data,'FOREST',{monsterAtk=2})
            assert(again.ok and not again.mutated and data.dataVersion==8)
        """)

    def test_save_application_uses_actual_resource_and_uow_rollback(self):
        self.lua.execute("""
            resources=_PlayerResourceComponent
            resources:RestorePayload(_HttpService:JSONEncode({schemaVersion=4,dataVersion=1,mutationConfigs={schemaVersion=1}}))
            local before=resources.PayloadJson
            writes=0;saveWorks=false
            local manager={LoadComplete=true,LoadSucceeded=true,MarkDomainsDirty=function()end,
                SaveDomainsAtomicAndWait=function()writes=writes+1;return saveWorks end}
            -- _T is the engine per-instance table every component has; the UoW request-unit port (922076a5d) writes to it.
            local components={['script.PlayerDBManagerComponent']=manager,['script.PlayerSaveCoordinatorComponent']={_T={},WriteInProgress=false},
                ['script.PlayerResourceComponent']=resources}
            owner.GetComponent=function(_,name)return components[name]end;resources.Entity=owner
            local failed=_ManualExplorationApplicationLogic:SetMutationConfig(owner,'FOREST',{monsterAtk=2},'one')
            assert(not failed.ok and failed.code=='SAVE_FAILED' and not failed.mutated and failed.payloadJson=='')
            assert(resources.PayloadJson==before and resources:GetData().mutationConfigs.FOREST==nil)
            saveWorks=true
            local saved=_ManualExplorationApplicationLogic:SetMutationConfig(owner,'FOREST',{monsterAtk=2},'two')
            assert(saved.ok and saved.version==0 and saved.updateActiveVersion==false)
            assert(_HttpService:JSONDecode(saved.payloadJson).mutationConfigs.FOREST.monsterAtk==2)
            local unchanged=_ManualExplorationApplicationLogic:SetMutationConfig(owner,'DUN_MUT_FOREST',{monsterAtk=2},'three')
            assert(unchanged.ok and not unchanged.mutated and writes==2)
        """)

    def test_config_migration_marks_changed_once_not_every_login(self):
        self.lua.execute("""
            local migration=_PlayerResourceMigrationSupportLogic
            -- Other resource migration branches are independent; isolate the actual mutation migration block.
            migration.SupportMigrateResourceSchemaVersions=function()return {changed=false}end
            migration.SupportMigrateResourceEnergyWallet=function()return {ok=true,changed=false}end
            migration.SupportRepairMisfiledWalletKeys=function()return {ok=true,changed=false}end
            _EntitlementStateDomainLogic={EnsureData=function()return {ok=true,changed=false}end}
            _ResourceEconomyCatalogLogic={EnsureLoaded=function()return true end,GetNumber=function()return 100 end}
            _PlayerResourceSupportLogic.SupportNormalizeAppliedLedger=function()return {changed=false}end
            _PlayerResourceSupportLogic.SupportNormalizeFinancialLedger=function()return 0 end
            Environment.IsPublishedPlay=function()return true end
            local data={schemaVersion=4,dataVersion=10,financialOps={},progressionPity={midPromotionSealFailures=0,highAscensionCoreFailures=0},
                tutorialState={completed=true,grantGeneration=1,rewardGranted=true},
                audioSettings={schemaVersion=1,masterVolume=1,bgmVolume=1,sfxVolume=1},
                displaySettings={schemaVersion=1,reducedMotion=false},
                mutationConfigs={schemaVersion=1,DUN_MUT_FOREST={monsterAtk=1.5},UNKNOWN={}}}
            local first=migration:SupportMigrateToCurrent(data,{})
            assert(first.ok and first.changed and first.payloadJson~='' and data.dataVersion==11)
            assert(data.mutationConfigs.FOREST.monsterAtk==0 and data.mutationConfigs.UNKNOWN==nil)
            local again=migration:SupportMigrateToCurrent(data,{})
            assert(again.ok and not again.changed and data.dataVersion==11)
        """)

    def test_save_rpc_is_registered_and_malformed_payload_is_bounded(self):
        with (ROOT/"RootDesk/MyDesk/Data/Catalogs/RequestRateLimitData.csv").open(encoding="utf-8-sig", newline="") as handle:
            rpc_rows = list(csv.DictReader(handle))
        rows = [row for row in rpc_rows if row["functionName"] == "RequestSetMutationConfig"]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["logicName"], "GameRequestBridgeExplorationLogic")
        with (ROOT/"RootDesk/MyDesk/Data/Catalogs/DataSetManifestData.csv").open(encoding="utf-8-sig", newline="") as handle:
            manifest = [row for row in csv.DictReader(handle) if row["dataSetName"] == "RequestRateLimitData"]
        self.assertEqual(len(manifest), 1)
        self.assertEqual(manifest[0]["cardinalityMode"], "EXACT")
        self.assertEqual(int(manifest[0]["minRows"]), len(rpc_rows))
        self.lua.execute("""
            for _,raw in ipairs({'{', 'false', '123', string.rep('x',17000)}) do
                assert(_RequestPayloadCodecLogic:DecodeRequestJson(raw)==nil)
            end
            assert(_RequestPayloadCodecLogic:DecodeRequestJson('{"monsterAtk":2}').monsterAtk==2)
        """)


if __name__ == "__main__":
    unittest.main(verbosity=2)
