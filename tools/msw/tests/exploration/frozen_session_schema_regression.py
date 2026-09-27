"""A refused frozen-run schema must not become a successful auto checkpoint.

Runs authored layout generation, dispatch payload construction, layout validation,
run/party creation, metadata application, schema checks, dispatch publication,
live initialization and batch entry. A small catalog graph is input, and missing fields are explicit saved
payload variants. Catalog delivery, equipment/vision/AI defaults, JSON/Entity and
dispatch/checkpoint IO are host ports. No Maker, actual storage/RPC, combat or full run is
executed. The schema validator and session success decision are never substituted.
"""
import csv
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class FrozenSessionSchemaRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = create_harness()
        cls.lua = cls.h.lua
        selections = {
            "MasterDataValueLogic": {"CopyValue", "CopyJsonSafe"},
            "AsyncSnapshotLogic": {"CopyValue"},
            "ExplorationRunVersionLogic": None,
            "ExplorationFrozenLayoutSupportLogic": {"BuildGraphFromLayoutSnapshot", "ValidateFrozenLayoutNodes",
                "ValidateFrozenLayoutAdjacency", "ValidateFrozenLayoutReachability", "ValidateFrozenLayoutSnapshot",
                "BuildFrozenInitialEnvironment", "ValidateSessionNodeLayoutGraphShape", "ValidateSessionNodeLayoutGraphNodes",
                "ValidateSessionNodeLayoutGraphEdges", "ValidateSessionNodeLayoutGraph", "ApplyFrozenDispatchSnapshot"},
            "DungeonExplorationRulesSupportLogic": {"BuildSessionNodeLayout", "BuildNodeLayoutSeed",
                "BuildNodeLayoutDistanceIndex", "SelectNodeLayoutPorts", "BuildNodeLayoutFingerprint"},
            "DungeonExplorationRulesLogic": {"BuildSessionNodeLayout"},
            "AutoExplorationSimulationLogic": {"BuildDungeonLayoutSnapshotForSession", "BuildEquipmentSkillSummary",
                "NormalizeRivalRoster", "ValidateFrozenLayoutSnapshot", "StampActingDirectives",
                "ApplyFrozenDispatchSnapshot", "ApplyFrozenDispatchParties", "CreateFrozenSession",
                "CreateInitialLiveSession", "PendingBattle", "SimulateWithFrozenSnapshot"},
            "ManualExplorationRunDomainLogic": {"GetPartyCountForDungeon", "CreateRunWithGraph",
                "BuildInitialRunState", "SupportBuildRunParties", "BuildInitialPartyState",
                "StampDefaultHuntAvoid", "BuildGeneratedRivalSnapshots", "ResolveGeneratedRivalDirective",
                "EnsureGraphSchema", "EnsureNodeFunctionCooldownSchema", "EnsureRunGraphPresentation",
                "EnsureRunEnvironmentSchema", "EnsureRunPartySchema"},
            "ManualExplorationRunEnvironmentSchemaSupportLogic": None,
			"ManualExplorationPartyDomainLogic": {"CreateWaitRecoveryPolicy", "EnsureWaitRecoveryPolicy"},
			"ManualExplorationRivalPlunderPolicyLogic": {"CreateRivalPlunderPolicy"},
			"ExplorationCombatDefeatDomainLogic": {"CreateCombatDefeatPolicy", "CreateLegacyCombatDefeatPolicy",
                "ValidateCombatDefeatPolicy", "ValidateCombatDefeatContainers", "EnsureCombatDefeatPolicy"},
            "ManualExplorationActivityDomainLogic": {"EnsureActivityToken"},
            "TreasureChestDomainLogic": {"EnsureKeyState"},
            "ExplorationPartyHpDomainLogic": None,
            "FixedPointMathLogic": None,
            "ExplorationRunQueryLogic": {"GetNodeForRun"},
            "DimensionalInvasionDomainLogic": {"IsEroded"},
            "ManualRewardSummaryDomainLogic": {"CreateRecoveredResources", "GetOrderedResourceIds"},
            "ManualProgressionCargoSupportLogic": {"GetOrderedResourceIds", "CreateRecoveredItems"},
            "DeterministicRandomLogic": {"HashV1", "NextV1"},
            "HiddenBossAltarDomainLogic": None,
            "PendingJobSupportLogic": {"SupportBuildAutoFrozenSnapshot", "SupportPersistAutoJob",
                                       "SupportNormalizeAppliedOperations"},
            "PendingJobComponent": {"AutoJobKey", "NormalizeAppliedOperations", "MarkAppliedOperation",
                                    "PublishCheckpointSession", "GetCheckpointReadContext",
                                    "InvalidateCheckpointSession", "GetJournalCodecContext", "SetJournalCodecContext"},
            "ExplorationCheckpointCodecLogic": None,
            "ExplorationResultCodecLogic": None,
            "LiveExplorationCheckpointStorageLogic": None,
            "LiveAutoExplorationApplicationLogic": {"Initialize", "SaveSession", "PrepareSession",
                                                    "WritePreparedSession", "LoadSession", "IsInlineCheckpoint"},
        }
        for name, methods in selections.items():
            cls.h.load_class(name, methods)
        # This existing method has inner `end` lines at method indentation. Bound
        # it by the following declaration and execute its unchanged Lua body;
        # the shared harness's indentation regex would truncate the first loop.
        source = (ROOT / "RootDesk/MyDesk/Exploration/Domain/ExplorationFrozenLayoutSupportLogic.mlua").read_text(
            encoding="utf-8-sig")
        metadata = re.search(
            r'^\tmethod table ApplyFrozenDispatchMetadata\(table run, table layout, table frozenInput\)\s*\n'
            r'(.*?)^\tend\s*\n\s*@ExecSpace\("ServerOnly"\)\s*\n\tmethod table ApplyFrozenDispatchSnapshot\(',
            source, re.M | re.S)
        assert metadata is not None, "authored frozen metadata method boundary changed"
        cls.lua.globals()._ExplorationFrozenLayoutSupportLogic.ApplyFrozenDispatchMetadata = cls.lua.eval(
            "function(self, run, layout, frozenInput)\n" + metadata[1] + "\nend")

        def rows(name):
            with (ROOT / "RootDesk/MyDesk/Data/Catalogs" / name).open(
                    encoding="utf-8-sig", newline="") as stream:
                return list(csv.DictReader(stream))

        g = cls.lua.globals()
        auto_values = {r["ruleId"]: int(r["integerValue"]) for r in rows("AutoExplorationScalarRuleData.csv")
                       if r["enabled"] == "true"}
        g._AutoExplorationPolicyCatalogLogic = cls.lua.table_from({
            "GetInteger": lambda _, key: auto_values[key],
        })
        persistence_values = {r["policyKey"]: int(r["numberValue"]) for r in rows("PersistenceRuntimePolicyData.csv")
                              if r["valueType"] == "INTEGER"}
        g._PersistenceRuntimePolicyCatalogLogic.GetInteger = lambda _, key: persistence_values[key]
        # Only native catalog delivery is replaced; no schema method returns a forced result.
        lifecycle = rows("CharacterLifecycleRuleData.csv")[0]
        g.lifecycleRule = cls.lua.table_from({k: int(v) for k, v in lifecycle.items()
                                             if k not in ("ruleSetId", "enabled")})
        g.injuryRows = cls.lua.table_from({r["cause"]: {"injuryRiskBp": int(r["injuryRiskBp"])}
                                         for r in rows("InjuryOutcomeData.csv")}, recursive=True)
        g.canonical_json = lambda raw: json.dumps(json.loads(raw), sort_keys=True)
        cls.lua.execute(PORTS)

    def setUp(self):
        self.lua.execute("makeFrozenInput()")

    def test_generated_dispatch_roundtrip_and_rebuilt_graph_initialize_and_load(self):
        for representation in ("GRAPH", "NODES_EDGES"):
            with self.subTest(representation=representation):
                self.setUp()
                if representation == "NODES_EDGES":
                    self.lua.execute("frozen.dungeonLayout.graph=nil;saveReloadInput()")
                self.lua.execute("""
                    local before=canonical_json(encode(frozen))
                    local result=_LiveAutoExplorationApplicationLogic:Initialize(owner,job,frozen)
                    assert(result.ok and #savedCheckpoints==1)
                    assert(job.liveAuto and job.state=='RUNNING' and job.liveCheckpoint~=nil)
                    local loaded=_LiveAutoExplorationApplicationLogic:LoadSession(owner,job)
                    assert(loaded.ok and loaded.value.run.runtimeGraphSchemaReady)
                    assert(loaded.value.run.layoutRecoveryRequired~=true)
                    assert(loaded.value.run.nodeLayoutVersion==2 and loaded.value.run.runId==job.jobId)
                    assert(loaded.value.run.graph.graphId==frozen.dungeonLayout.nodeMapId)
                    assert(loaded.value.summary.partyCount==2 and loaded.value.steps==0)
                    assert(canonical_json(encode(frozen))==before)
                """)

    def test_missing_presentation_metadata_is_not_a_successful_session(self):
        for field in ("presentationNodes", "presentationEdges", "hiddenBossNodeId"):
            with self.subTest(field=field):
                self.setUp()
                self.lua.globals().missingField = field
                self.lua.execute("""
                    frozen.dungeonLayout.graph[missingField]=nil;saveReloadInput()
                    assert(_ExplorationFrozenLayoutSupportLogic:ValidateFrozenLayoutSnapshot(frozen.dungeonLayout).ok)
                    local before=canonical_json(encode(frozen))
                    local result=createSession()
                    assert(not result.ok and result.code=='RECOVERY_REQUIRED',
                        'schema refusal escaped as success: ok='..tostring(result.ok)
                        ..' recovery='..tostring(result.run and result.run.layoutRecoveryRequired)
                        ..' ready='..tostring(result.run and result.run.runtimeGraphSchemaReady))
                    assert(result.run==nil and result.summary==nil and result.normalized==nil)
                    assert(canonical_json(encode(frozen))==before and #savedCheckpoints==0)
                    assert(#security_error_logs>0,'expected authored schema refusal was not reached')
                """)

    def test_live_initializer_does_not_publish_a_refused_partial_run(self):
        for field in ("presentationNodes", "presentationEdges", "hiddenBossNodeId"):
            with self.subTest(field=field):
                self.setUp()
                self.lua.globals().missingField = field
                self.lua.execute("""
                    frozen.dungeonLayout.graph[missingField]=nil;saveReloadInput()
                    local before=canonical_json(encode(job))
                    local result=_LiveAutoExplorationApplicationLogic:Initialize(owner,job,frozen)
                    assert(not result.ok and result.code=='RECOVERY_REQUIRED')
                    assert(#savedCheckpoints==0 and job.liveCheckpoint==nil)
                    assert(canonical_json(encode(job))==before and next(pending._T)==nil)
                """)

    def test_batch_entry_returns_refusal_before_any_action(self):
        self.lua.execute("""
            frozen.dungeonLayout.graph.presentationNodes=nil;saveReloadInput()
            local result=_AutoExplorationSimulationLogic:SimulateWithFrozenSnapshot(
                job.seed,frozen.combatants,job.directive,frozen.rivalRoster,job.dungeonId,frozen)
            assert(not result.ok and result.code=='RECOVERY_REQUIRED')
            assert(simulationSteps==0 and result.run==nil)
        """)

    def test_missing_encounter_reference_is_rejected_before_metadata_application(self):
        self.lua.execute("""
            frozen.dungeonLayout.encounters.E_MONSTER=nil;saveReloadInput()
            local before=canonical_json(encode(frozen))
            local result=createSession()
            assert(not result.ok and result.code=='FROZEN_ENCOUNTER_INVALID')
            assert(result.run==nil and #security_error_logs==0 and #savedCheckpoints==0)
            assert(canonical_json(encode(frozen))==before)
        """)

    def test_checkpoint_write_refusal_preserves_job_and_retry_uses_valid_session(self):
        self.lua.execute("""
            checkpointFails=true
            local before=canonical_json(encode(job))
            local input=canonical_json(encode(frozen))
            local result=_LiveAutoExplorationApplicationLogic:Initialize(owner,job,frozen)
            assert(not result.ok and result.code=='FIXTURE_CHECKPOINT_WRITE_FAILED')
            assert(#savedCheckpoints==0 and writeAttempts==1 and next(pending._T)==nil)
            assert(canonical_json(encode(job))==before and canonical_json(encode(frozen))==input)
            checkpointFails=false
            assert(_LiveAutoExplorationApplicationLogic:Initialize(owner,job,frozen).ok)
            assert(#savedCheckpoints==1 and writeAttempts==2 and job.state=='RUNNING')
            assert(savedCheckpoints[1].run.runtimeGraphSchemaReady and savedCheckpoints[1].steps==0)
        """)

    def test_dispatch_storage_publishes_job_only_after_schema_and_checkpoint_success(self):
        for mode in ("VALID", "SCHEMA", "CHECKPOINT"):
            with self.subTest(mode=mode):
                self.setUp()
                self.lua.globals().persistMode = mode
                self.lua.execute("""
                    if persistMode=='SCHEMA' then frozen.dungeonLayout.graph.presentationEdges=nil end
                    checkpointFails=persistMode=='CHECKPOINT';saveReloadInput()
                    local data={schemaVersion=1,dataVersion=7,jobs={schemaVersion=1},
                        appliedOps={schemaVersion=1,entries={schemaVersion=1}},appliedOpOrder={'__ORDER_SENTINEL__'}}
                    local before=canonical_json(encode(data))
                    local result=_PendingJobSupportLogic:SupportPersistAutoJob(owner,pending,data,frozen,
                        job.jobId,'auto-dispatch:'..job.jobId,'persist-one','',1000,'S1',
                        {squadId='S1',memberIds={'fixture-player'}},
                        {dungeonId=job.dungeonId,displayName='Fixture',grade='LOWER',themeId='FOREST',nodeMapId='FIXTURE_GRAPH'},
                        'SAFE','STANDARD',7,{userCount=1,npcCount=0},1,nil)
                    -- The dispatch blob is a prior, separate write. Failure must not
                    -- publish a job/receipt pointing at an invalid live checkpoint.
                    assert(#dispatchWrites==1)
                    if persistMode=='VALID' then
                        assert(result.ok and data.jobs['AUTO:S1'].state=='RUNNING')
                        assert(data.jobs['AUTO:S1'].liveCheckpoint~=nil and #savedCheckpoints==1)
                        assert(data.appliedOps.entries['persist-one']==true and data.dataVersion==8)
                    else
                        local expected=persistMode=='SCHEMA' and 'RECOVERY_REQUIRED' or 'FIXTURE_CHECKPOINT_WRITE_FAILED'
                        assert(not result.ok and result.code==expected and result.mutated==false)
                        assert(canonical_json(encode(data))==before and next(pending._T)==nil)
                        assert(#savedCheckpoints==0 and result.job==nil and result.payloadJson==nil)
                    end
                """)


PORTS = r"""
function encode(value) return _HttpService:JSONEncode(value) end
-- Fixed content/character fixtures isolate schema admission from equipment and AI selection.
_SystemTextCatalogLogic={Get=function(self,key) return key end,Format=function(self,key) return key end}
_CharacterLifecycleCatalogLogic={GetLifecycleRule=function() return lifecycleRule end,
 GetInjuryOutcome=function(self,cause) return injuryRows[cause] end}
_DungeonContentRepositoryLogic={GetDungeonHiddenBossPool=function() return {{monsterId='fixture-boss',mobility=5}} end}
_DungeonExplorationRulesLogic.GetPartyMobility=function() return 10 end
_DungeonExplorationRulesLogic.GetPartyExplorationModifier=function() return 0 end
_DungeonExplorationRulesLogic.HasPartyExplorationFlag=function() return false end
_ManualExplorationPartyDomainLogic.GetPartySchemaMobility=function(self,party) return party.mobility end
_ManualExplorationPartyDomainLogic.GetPartyVisionRadius=function() return 1 end
_ManualExplorationPartyDomainLogic.EnsureDiscoveredNodeTypes=function() end
_AutoExplorationDecisionLogic={EnsureAutoStrategyState=function() end}
_RivalEncounterPolicyLogic={ResolveSnapshotDirective=function(self,rival) return rival.directive end}
_AutoExplorationPolicyCatalogLogic.NormalizeStrategyPlan=function(self,plan) assert(plan==nil);return nil end
_AutoExplorationPolicyCatalogLogic.IsAcceptedSimulationDirective=function(self,directive) return directive=='SAFE' end
_AutoExplorationPolicyCatalogLogic.GetDirective=function(self,directive) return {id=directive} end
_AutoExplorationPolicyCatalogLogic.GetRivalDirectiveOrder=function() return {'SAFE'} end
_ManualExplorationRunDomainLogic.BuildNpcSnapshots=function(self,seed,index)
 return {{characterId='fixture-npc-'..index,power=100,stats={sense=10}}}
end
_HeadlessCombatLogic={SimRuleVersion='SIM_V1'}
_ManualExplorationLogic={BalanceVersion='BALANCE_V1',ContentVersion='CONTENT_V1',
 GetPartyCountForDungeon=function(self,dungeon) return dungeon.partyCount end}
_ContentBuildCatalogLogic={GetContentBundleId=function() return 'bundle-v1' end,
 GetPatchPolicyId=function() return 'LAYOUT_FROZEN_UNRESOLVED_LIVE_V1' end}
_AutoExplorationLogic={BuildEquipmentSkillSummary=function(self,rows)
 return _AutoExplorationSimulationLogic:BuildEquipmentSkillSummary(rows)
end}
_ExplorationRuleCatalogLogic.GetPortOpenTick=function() return 360 end
_ExplorationRuleCatalogLogic.GetCollapseTick=function() return 720 end
_AutoExplorationSimulationLogic.SimulateFrozenSnapshotStep=function()
 simulationSteps=simulationSteps+1;return {ok=false,code='UNEXPECTED_SIMULATION_STEP'}
end
_ExplorationCheckpointStorageLogic={
 Save=function(self,owner,session)
  writeAttempts=writeAttempts+1
  if checkpointFails then return {ok=false,code='FIXTURE_CHECKPOINT_WRITE_FAILED'} end
  table.insert(savedCheckpoints,_HttpService:JSONDecode(encode(session)))
  return {ok=true,reference={prefix='fixture-checkpoint-'..#savedCheckpoints}}
 end,
 Load=function() return {ok=true,value=_HttpService:JSONDecode(encode(savedCheckpoints[#savedCheckpoints]))} end}
_SharedEndgameStorageLogic={SaveUserJson=function(self,owner,key,value)
 table.insert(dispatchWrites,{key=key,value=_HttpService:JSONDecode(encode(value))})
 return {ok=true,code='OK'}
end}
function saveReloadInput()
 savedDispatchJson=encode(frozen)
 frozen=_HttpService:JSONDecode(savedDispatchJson)
end
function makeFrozenInput()
 security_error_logs={};savedCheckpoints={};dispatchWrites={};writeAttempts=0;checkpointFails=false;simulationSteps=0
 pending=setmetatable({_T={}},{__index=_PendingJobComponent})
 owner={PlayerComponent={ProfileCode='fixture-owner'},
  GetComponent=function(self,name)
   if name=='script.PlayerSaveCoordinatorComponent' then return nil end -- This fixture exercises the legacy full-session writer.
   assert(name=='script.PendingJobComponent');return pending
  end}
 local nodes={N1={nodeId='N1',nodeType='START',deterministicSalt=1},
  N2={nodeId='N2',nodeType='START',deterministicSalt=2},
  N3={nodeId='N3',nodeType='BOSS',deterministicSalt=3},
  N4={nodeId='N4',nodeType='MONSTER',hiddenBossAnchor=true,encounterId='E_MONSTER',deterministicSalt=4},
  N5={nodeId='N5',nodeType='TREASURE',deterministicSalt=5}}
 local graph={graphId='FIXTURE_GRAPH',partyCount=2,nodeCount=5,
  nodeOrder={'N1','N2','N3','N4','N5'},startOrder={'N1','N2'},bossNodeId='N3',hiddenBossNodeId='N4',
  activeNodes={N1=true,N2=true,N3=true,N4=true,N5=true},
  adjacency={N1={'N2'},N2={'N1','N3'},N3={'N2','N4'},N4={'N3','N5'},N5={'N4'}},
  edgeOrder={{fromNodeId='N1',toNodeId='N2',cost=1},{fromNodeId='N2',toNodeId='N3',cost=1},
   {fromNodeId='N3',toNodeId='N4',cost=1},{fromNodeId='N4',toNodeId='N5',cost=1}},
  presentationNodes={{nodeId='N1'},{nodeId='N2'},{nodeId='N3'},{nodeId='N4'},{nodeId='N5'}},
  presentationEdges={{fromNodeId='N1',toNodeId='N2'}}}
 local dungeon={dungeonId='DUN_LOW_FOREST',nodeMapId=graph.graphId,themeId='FOREST',grade='LOWER',gradeOrder=1,partyCount=2}
 local noGimmicks={schemaVersion=1,earthquake={enabled=false,edgeIds={}},fog={enabled=false},obstacles={}}
 _DungeonCatalogLogic={GetGraph=function() return graph end,GetNode=function(self,id) return nodes[id] end,
  GetEncounter=function(self,id) assert(id=='E_MONSTER');return {encounterId=id,handlerKind='MONSTER'} end,
  ValidateNodeHandler=function() return true end,
  BuildEnvironmentDeclarationForLayout=function() return copy(noGimmicks) end}
 local layout=_AutoExplorationSimulationLogic:BuildDungeonLayoutSnapshotForSession(7,dungeon,'fixture-dispatch')
 assert(not layout.invalid and layout.nodeLayoutVersion==2)
 local snapshots={{characterId='fixture-player',power=100,stats={sense=10}}}
 local rivals={schemaVersion=1,parties={{sourceKind='USER_SNAPSHOT',snapshotId='fixture-rival',directive='SAFE',
  combatants={{characterId='fixture-rival-member',power=90,stats={sense=10}}}}}}
 frozen=_PendingJobSupportLogic:SupportBuildAutoFrozenSnapshot({squadId='S1',memberIds={'fixture-player'}},
  snapshots,{parties=rivals,userCount=1,npcCount=0,bandCounts={}},dungeon,7,42,{id='NONE',startingSupply=100},layout,720,{},'fixture-owner')
 saveReloadInput()
 job={jobId='fixture-job',seed=7,directive='SAFE',dungeonId=dungeon.dungeonId,state='CLAIMABLE',
  startedAtUtcMs=1000,snapshot={squadId='S1'},transitionTrace={{state='CLAIMABLE',atUtcMs=1000}}}
end
function createSession()
 return _AutoExplorationSimulationLogic:CreateFrozenSession(job.seed,frozen.combatants,job.directive,
  frozen.rivalRoster,job.dungeonId,frozen)
end
"""


class AutoStartSchemaRetryRegression(unittest.TestCase):
    """Actual start/UoW composition; unrelated character, matching and native IO are ports."""

    @classmethod
    def setUpClass(cls):
        FrozenSessionSchemaRegression.setUpClass.__func__(cls)
        # Add authored methods omitted by the narrower session fixture. Keep its
        # existing method functions and ports; no transaction result is replaced.
        for name, methods in {
            "PendingJobComponent": {"Hydrate", "GetData", "RestorePayload", "ReplaceData", "CreateWorkingCopy",
                "HasAppliedOperation", "PreflightAutoExploration", "StartAutoExploration"},
            "PendingJobSupportLogic": {"SupportPreflightAutoExploration", "SupportValidateAutoExplorationSquad",
                "SupportStartAutoExploration"},
            "FacilityJobApplicationLogic": {"StartAutoExploration", "StartAutoExplorationMode", "FinalizeUnitOfWork", "Result"},
            "AutoSnapshotRetentionLogic": {"EnsurePolicy", "EnsureBuckets", "TrimSummaryHistory", "Cleanup", "DeleteArchive"},
        }.items():
            previous = cls.h.classes.pop(name, None)
            loaded = cls.h.load_class(name, methods)
            if previous is not None:
                for key, value in previous.items():
                    if loaded[key] is None:
                        loaded[key] = value
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs/PlayerResourceRuleData.csv").open(
                encoding="utf-8-sig", newline="") as stream:
            numbers = {r["ruleId"]: int(r["numberValue"]) for r in csv.DictReader(stream) if r["enabled"] == "true"}
        cls.lua.globals().resourceNumbers = cls.lua.table_from(numbers)
        cls.lua.execute(START_RETRY_PORTS)

    def setUp(self):
        self.lua.execute("makeStartInput()")

    def test_rejected_initialization_restores_energy_and_reloaded_retry_uses_new_job(self):
        for failure in ("SCHEMA", "CHECKPOINT"):
            with self.subTest(failure=failure):
                self.setUp()
                self.lua.globals().startFailure = failure
                self.lua.execute("""
                    local beforeP,beforeR=pending.PayloadJson,resources.PayloadJson
                    local rejected=startRequest()
                    assert(not rejected.ok and rejected.code==(startFailure=='SCHEMA'
                        and 'RECOVERY_REQUIRED' or 'FIXTURE_CHECKPOINT_WRITE_FAILED'))
                    assert(pending.PayloadJson==beforeP and resources.PayloadJson==beforeR)
                    assert(aggregateAttempts==0 and #dispatchWrites==1 and #savedCheckpoints==0)
                    assert(dispatchEnergies[1]==resourceNumbers.ENERGY_MAX-resourceNumbers.ENERGY_COST_PER_EXPEDITION)
                    assert(next(pending._T)==nil and publishCalls==0)
                    local failedKey=dispatchWrites[1].key
                    freshStartLoad();startFailure='';checkpointFails=false
                    assert(startRequest().ok)
                    local active=assertCommittedStart()
                    assert(active.dispatchStorageKey~=failedKey and dispatchRecords[failedKey]~=nil)
                    assert(#dispatchWrites==2 and #savedCheckpoints==1)
                    assert(active.dispatchStorageKey=='auto-dispatch:'..active.jobId)
                    assertNoDuplicateStart()
                """)

    def test_final_commit_refusal_does_not_reuse_its_saved_session_after_reload(self):
        self.lua.execute("""
            startFailure='AGGREGATE'
            local beforeP,beforeR=pending.PayloadJson,resources.PayloadJson
            local rejected=startRequest()
            assert(not rejected.ok and rejected.code=='SAVE_FAILED')
            assert(pending.PayloadJson==beforeP and resources.PayloadJson==beforeR)
            assert(aggregateAttempts==1 and #savedCheckpoints==1 and publishCalls==0)
            local staleJob=savedCheckpoints[1].jobId
            local stalePrefix=checkpointPrefixes[1]
            freshStartLoad();startFailure=''
            assert(startRequest().ok)
            local active=assertCommittedStart()
            assert(active.jobId~=staleJob and active.liveCheckpoint.prefix~=stalePrefix)
            assert(checkpointRecords[stalePrefix]~=nil)
            local loaded=_LiveAutoExplorationApplicationLogic:LoadSession(owner,active)
            assert(loaded.ok and loaded.value.jobId==active.jobId and loaded.value.run.runId==active.jobId)
            assert(loaded.value.steps==0 and loaded.value.run.runtimeGraphSchemaReady)
            assert(aggregateAttempts==2 and #dispatchWrites==2 and #savedCheckpoints==2)
            assertNoDuplicateStart()
        """)


START_RETRY_PORTS = r"""
-- This fixture exercises the retained legacy checkpoint writer. Connected probes
-- explicitly override this flag with the current authored writer configuration.
_OperationalFlagLogic.IsFeatureEnabled=function(self,key) return key~='EPHEMERAL_EXPLORATION_WRITER' end
_ResourceEconomyCatalogLogic={GetNumber=function(self,key) assert(resourceNumbers[key]);return resourceNumbers[key] end}
_SharedStoragePolicyCatalogLogic={GetInteger=function(self,key)
 assert(key=='SNAPSHOT_QUERY_LIMIT_MAX');return 20 -- SharedStoragePolicyData row 7, query IO only.
end}
_CalendarRuleCatalogLogic={GetUtcWeekIndex=function() return 42 end}
_ExplorationTestOverrideLogic={ConsumeInvasion=function() end}
_CommerceEntitlementLogic={GetAutoSlotStatus=function() return {available=1} end,
 GetDungeonModifiers=function() return {} end}
_PendingJobComponent.ProjectAutoJobForClient=function(self,value) return copy(value) end
function makeStartInput()
 makeFrozenInput()
 startFailure='';aggregateAttempts=0;publishCalls=0;checkpointRecords={};checkpointPrefixes={}
 dispatchRecords={};dispatchEnergies={};checkpointLoads={}
 local dungeon={dungeonId='DUN_LOW_FOREST',enabled=true,displayName='Fixture',nodeMapId='FIXTURE_GRAPH',
  themeId='FOREST',grade='LOWER',gradeOrder=1,partyCount=2}
 _DungeonCatalogLogic.GetDungeon=function(self,id) return id==dungeon.dungeonId and dungeon or nil end
 _AutoExplorationLogic.BuildDungeonLayoutSnapshotForSession=function(self,seed,definition,id)
  local layout=_AutoExplorationSimulationLogic:BuildDungeonLayoutSnapshotForSession(seed,definition,id)
  -- Explicit malformed-snapshot input; the actual schema validator is unchanged.
  if startFailure=='SCHEMA' then layout.graph.presentationNodes=nil end
  return layout
 end
 local rival=copy(frozen.rivalRoster)
 _PendingJobSupportLogic.SupportBuildAutoExplorationRivals=function()
  return {jobSeed=7,publicOwnerId='fixture-owner',matchedRivals={parties=copy(rival),userCount=1,npcCount=0,bandCounts={}},
   eligibleRivalCount=1,publicSnapshot={snapshotId='fixture-published'}}
 end
 resources=setmetatable({_T={},Entity=owner},{__index=_PlayerResourceComponent})
 local members={'fixture-player-1','fixture-player-2','fixture-player-3'}
 local byId={};for _,id in ipairs(members) do byId[id]={characterId=id,power=100,stats={sense=10}} end
 local squad={squadId='S1',memberIds=members}
 local squads={ResolveDispatchSquad=function(self,id) return id=='S1' and squad or nil end}
 local characters={GetEligibility=function(self,id) return {ok=byId[id]~=nil,code='FIXTURE_CHARACTER_MISSING'} end,
  BuildCombatantSnapshot=function(self,id) return copy(byId[id]) end}
 local manager={LoadComplete=true,LoadSucceeded=true,MarkDomainsDirty=function() end}
 local coordinator={WriteInProgress=false,MarkDomainDirty=function() end}
 local core={GetOrCreatePublicOwnerId=function() return 'fixture-owner' end}
 local components={['script.PendingJobComponent']=pending,['script.PlayerResourceComponent']=resources,
  ['script.SquadDataComponent']=squads,['script.CharacterDataComponent']=characters,['script.PlayerInventoryComponent']={},
  ['script.PlayerDBManagerComponent']=manager,['script.PlayerSaveCoordinatorComponent']=coordinator,
  ['script.PlayerCoreDataComponent']=core}
 owner.GetComponent=function(self,name) return components[name] end
 pending.Entity=owner
 pending:ReplaceData({schemaVersion=1,dataVersion=7,jobs={schemaVersion=1},
  appliedOps={schemaVersion=1,entries={schemaVersion=1}},appliedOpOrder={'__ORDER_SENTINEL__'},
  autoSnapshotArchive={schemaVersion=1},autoResultHistory={schemaVersion=1}})
 resources:ReplaceData({schemaVersion=4,dataVersion=1,wallet={schemaVersion=1},appliedOps={schemaVersion=1},
  appliedOpOrder={'__ORDER_SENTINEL__'},energy={current=resourceNumbers.ENERGY_MAX,max=resourceNumbers.ENERGY_MAX,
   rechargeIntervalMs=resourceNumbers.ENERGY_RECHARGE_INTERVAL_MS,nextRechargeAtUtcMs=0}})
 durable={PendingJobs=pending.PayloadJson,Resources=resources.PayloadJson}
 DateTime.UtcNow.Elapsed=100000
 function manager:SaveDomainsAtomicAndWait(keys,reason)
  assert(reason=='AUTO_DISPATCH');aggregateAttempts=aggregateAttempts+1
  local selected={};for _,key in ipairs(keys) do selected[key]=true end
  assert(selected.PendingJobs and selected.Resources and #keys==2)
  if startFailure=='AGGREGATE' then return false end
  durable={PendingJobs=pending.PayloadJson,Resources=resources.PayloadJson};return true
 end
 _SharedEndgameStorageLogic.QuerySnapshots=function() return {ok=true,code='OK',snapshots={}} end
 _SharedEndgameStorageLogic.PublishSnapshot=function() publishCalls=publishCalls+1;return {ok=true,code='OK'} end
 _SharedEndgameStorageLogic.SaveUserJson=function(self,entity,key,value)
  assert(entity==owner)
  table.insert(dispatchEnergies,resources:GetData().energy.current)
  dispatchRecords[key]=encode(value);table.insert(dispatchWrites,{key=key})
  return {ok=true,code='OK'}
 end
 _ExplorationCheckpointStorageLogic.Save=function(self,entity,session)
  assert(entity==owner);writeAttempts=writeAttempts+1
  if startFailure=='CHECKPOINT' then return {ok=false,code='FIXTURE_CHECKPOINT_WRITE_FAILED'} end
  local prefix='fixture-start-checkpoint-'..writeAttempts
  checkpointRecords[prefix]=encode(session);table.insert(savedCheckpoints,_HttpService:JSONDecode(encode(session)))
  table.insert(checkpointPrefixes,prefix);return {ok=true,reference={prefix=prefix}}
 end
 _ExplorationCheckpointStorageLogic.Load=function(self,entity,reference)
  assert(entity==owner);table.insert(checkpointLoads,reference.prefix)
  local raw=checkpointRecords[reference.prefix]
  return {ok=raw~=nil,value=raw~=nil and _HttpService:JSONDecode(raw) or nil}
 end
end
function startRequest()
 return _FacilityJobApplicationLogic:StartAutoExploration(owner,'S1','DUN_LOW_FOREST','SAFE','retry-same-action','')
end
function freshStartLoad()
 pending:Hydrate(durable.PendingJobs);resources:Hydrate(durable.Resources);pending._T={}
end
function assertCommittedStart()
 local active=pending:GetData().jobs['AUTO:S1']
 assert(active and active.liveAuto and active.state=='RUNNING')
 local data=resources:GetData()
 assert(data.energy.current==resourceNumbers.ENERGY_MAX-resourceNumbers.ENERGY_COST_PER_EXPEDITION)
 assert(data.energySpendAmounts['auto-energy:retry-same-action']==resourceNumbers.ENERGY_COST_PER_EXPEDITION)
 assert(data.appliedOps['auto-energy:retry-same-action']==true)
 assert(pending:GetData().appliedOps.entries['retry-same-action']==true)
 assert(durable.PendingJobs==pending.PayloadJson and durable.Resources==resources.PayloadJson)
 assert(checkpointRecords[active.liveCheckpoint.prefix]~=nil and dispatchRecords[active.dispatchStorageKey]~=nil)
 return active
end
function assertNoDuplicateStart()
 local p,r,attempts,dispatches,checkpoints=pending.PayloadJson,resources.PayloadJson,
  aggregateAttempts,#dispatchWrites,#savedCheckpoints
 freshStartLoad()
 assert(startRequest().ok)
 assert(pending.PayloadJson==p and resources.PayloadJson==r)
 assert(aggregateAttempts==attempts and #dispatchWrites==dispatches and #savedCheckpoints==checkpoints)
 assertCommittedStart()
end
"""


if __name__ == "__main__":
    unittest.main(verbosity=2)
