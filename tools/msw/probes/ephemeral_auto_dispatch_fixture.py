"""Host dispatch fixture for the balance simulator (restored from the pre-c29c9abe
frozen_session_schema_regression.py, adapted to the current EPHEMERAL_RUN_V1 product).

Only the fixture ports are kept; its legacy-writer tests were removed with the writer.
credit_authored_exploration_flow_probe._measure_connected_dispatch replaces the owner
components with the exact account corpus before the real StartAutoExploration runs.
"""
import csv
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


_SOURCE_CACHE = {}


def _source_path(name):
    if name in _SOURCE_CACHE:
        return _SOURCE_CACHE[name]
    matches = list((ROOT / "RootDesk").rglob(name + ".mlua"))
    if len(matches) != 1:
        raise AssertionError("authored class source not unique: " + name)
    _SOURCE_CACHE[name] = matches[0]
    return matches[0]


def _current_methods(name, methods):
    """Keep only methods the current product still declares (c29c9abe removed the legacy writer)."""
    if name == "PendingJobSupportLogic":
        return None  # the ephemeral runtime helpers are all reached by the current start path
    if methods is None:
        return None
    declared = set(re.findall(r"^\tmethod\s+[\w<>,\s]+?\s+(\w+)\(",
                              _source_path(name).read_text(encoding="utf-8-sig"), re.M))
    return {method for method in methods if method in declared}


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
                "BuildNodeLayoutDistanceIndex", "SelectNodeLayoutPorts", "BuildNodeLayoutFingerprint",
                "PlaceLayoutAltar"},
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
        }
        for name, methods in selections.items():
            cls.h.load_class(name, _current_methods(name, methods))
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
            loaded = cls.h.load_class(name, _current_methods(name, methods))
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


