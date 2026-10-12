-- Maker server_main. Detached run only; scoped NPC port is restored even when an assertion fails.
local domain = _ManualExplorationRunDomainLogic
local clock = _SharedBossClockSupportLogic
local base = _TestingFixtureRunnerLogic:BuildPathfindingFixtureRun({})
local parties = {schemaVersion=1}
local order = {"P01", "P02", "P05"}
for index, id in ipairs(order) do
    local built = domain:BuildInitialPartyState({partyId=id,sourceKind=index==1 and "PLAYER" or "GENERATED",
        displayName="Clock regression",startNodeId=index==1 and "F05" or "F04",
        snapshots=_MasterDataValueLogic:CopyValue(base.parties.P01.snapshots),startingSupply=100,
        partyMobility=index==2 and 20 or 10,gaugeReady=index==2 and 120 or 100,
        percentCap=100,bpFull=10000,revealAdjacentLinkRisk=false})
    assert(built.ok, "PARTY_FIXTURE")
    parties[id] = built.party
end
local run = domain:BuildInitialRunState({built={parties=parties,partyOrder=order,userRivalCount=0,generatedRivalCount=2},
    partyCount=3,seed=7731,graphSchemaVersion=_ExplorationRunVersionLogic.GraphSchemaVersion,
    runRuleVersion=_ExplorationRunVersionLogic.RunRuleVersion,runRulesVersion=_ExplorationRunVersionLogic.RunRulesVersion,
    graph=base.graph,environment=domain:BuildInitialEnvironmentState()})
run.frozenNodeLayout=base.frozenNodeLayout
run.frozenEncounterLayout=base.frozenEncounterLayout
run.runtimeGraphSchemaReady=true
run.elapsedTicks=157
run.environment.collapseTick=1000
run.clock={drive=true,inAuthorityAdvance=false,subTickMs=950,combatDebtMs=0,advanceSequence=0}
run.parties.P01.bossEngaged=true
local originalPort=clock.NpcPartyStepPort
local actions=0
clock:RegisterNpcPartyStepPort(function(current,party,...)
    if current~=run then return originalPort(current,party,...) end
    actions=actions+1
    assert(party.partyId=="P02", "STALE_CANDIDATE_EXECUTED")
    current.parties=_MasterDataValueLogic:CopyValue(current.parties)
    current.parties.P02.actionGauge=0
    _ManualExplorationPartyDomainLogic:FreezeActionGauge(current,current.parties.P05,"RIVAL","RIVAL_WIN")
    return {ok=true,code="OK"}
end)
local ok, err=pcall(function()
    assert(clock:ApplyDungeonBoundary(run).ok, "FIRST_BOUNDARY_FAILED")
    assert(run.elapsedTicks==158 and actions==1 and run.parties.P05.externalActionCount==nil,"FIRST_BOUNDARY")
    assert(clock:ApplyDungeonBoundary(run).ok, "SECOND_BOUNDARY_FAILED")
    assert(run.elapsedTicks==159 and actions==1,"SECOND_BOUNDARY")
    local prepared=domain:PrepareActionGauge(run,run.parties.P05)
    assert(not prepared.ok and not prepared.ready and prepared.code=="ACTION_GAUGE_DEFERRED","DEFERRED_GAUGE")
    assert(run.elapsedTicks==159,"GAUGE_MUST_NOT_ADVANCE_SERVER_CLOCK")
    log("[VRF] BOSS_BOUNDARY_PASS elapsed=159 npcActions=1 frozenCandidateActions=0 deferred=ACTION_GAUGE_DEFERRED")
end)
clock:RegisterNpcPartyStepPort(originalPort)
assert(ok,tostring(err))
