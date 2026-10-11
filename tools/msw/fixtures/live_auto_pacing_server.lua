-- Maker server_main: detached synthetic run, real scheduler/application. No player/storage attachment.
local domain = _ManualExplorationRunDomainLogic
local base = _TestingFixtureRunnerLogic:BuildPathfindingFixtureRun({})
local parties, order = {schemaVersion=1}, {"P01","P02","P03"}
for index,id in ipairs(order) do
    local built = domain:BuildInitialPartyState({partyId=id,sourceKind=index==1 and "PLAYER" or "GENERATED",
        displayName="Pacing fixture",startNodeId=index==1 and "F01" or "F04",
        snapshots=_MasterDataValueLogic:CopyValue(base.parties.P01.snapshots),startingSupply=100,
        partyMobility=10,gaugeReady=index==1 and 100 or (index==2 and 120 or 110),
        percentCap=100,bpFull=10000,revealAdjacentLinkRisk=false})
    assert(built.ok,"PARTY_FIXTURE")
    parties[id]=built.party
end
local run=domain:BuildInitialRunState({built={parties=parties,partyOrder=order,userRivalCount=0,generatedRivalCount=2},
    partyCount=3,seed=7731,graphSchemaVersion=_ExplorationRunVersionLogic.GraphSchemaVersion,
    runRuleVersion=_ExplorationRunVersionLogic.RunRuleVersion,runRulesVersion=_ExplorationRunVersionLogic.RunRulesVersion,
    graph=base.graph,environment=domain:BuildInitialEnvironmentState()})
run.frozenNodeLayout=base.frozenNodeLayout
run.frozenEncounterLayout=base.frozenEncounterLayout
run.runtimeGraphSchemaReady=true
run.runId="pacing-fixture"
run.autoMode=true
run.liveAuto=true
run.environment.collapseTick=1000
local directive=_AutoExplorationPolicyCatalogLogic:GetSurvivalDirective()
run.autoDirective=directive
local runtime={job={jobId=run.runId,version=1,directive=directive,dungeonId="DUN_LOW_FOREST"},
    session={run=run,steps=0,noProgressRepeat=0,summary={playerMoveCount=0,rivalMoveCount=0,
        nodeResolutionCount=0,miniGameCount=0,eventCount=0,combatCount=0,encounterCount=0,
        cooperationCount=0,rivalBattleCount=0,obstacleRetryCount=0}}}
local before=DateTime.UtcNow.Elapsed
local result=_LiveAutoExplorationApplicationLogic:AdvanceRuntimeStep(runtime)
assert(result.ok,"BATCH_FAILED:" .. tostring(result.code))
assert(runtime.session.steps>=3,"NPC_BATCH_DID_NOT_ADVANCE")
assert(result.playerActed==true,"PLAYER_BOUNDARY_MISSING")
assert(runtime.job.nextStepUtcMs>=before+1250,"PLAYER_DELAY_MISSING")
log("[VRF] AUTO_PACING_PASS steps=" .. tostring(runtime.session.steps)
    .. " playerActed=true intervalMs=" .. tostring(_LiveAutoExplorationApplicationLogic:GetTuning().stepInterval)
    .. " jobVersion=" .. tostring(runtime.job.version) .. " detached=true")
