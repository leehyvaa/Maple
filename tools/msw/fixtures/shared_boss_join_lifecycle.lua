-- Detached authored combat input. No live account, DataStorage, or product-method overrides.
return function(seed)
    local domain = _ManualExplorationRunDomainLogic
    local base = _TestingFixtureRunnerLogic:BuildPathfindingFixtureRun({seed=seed})
    local parties, order = {schemaVersion=1}, {"P01","P02","P03"}
    for index,id in ipairs(order) do
        local snapshots = {}
        for member=1,3 do
            snapshots[member] = {characterId=id.."-"..member,displayName=id.."-"..member,
                appearance={schemaVersion=1},stats={str=70,agi=30,int=30,vit=300,sense=30,luck=10},level=30}
        end
        local built = domain:BuildInitialPartyState({partyId=id,sourceKind=index==1 and "PLAYER" or "GENERATED",
            displayName=id,startNodeId="F05",snapshots=snapshots,startingSupply=100,
            partyMobility=10,gaugeReady=0,percentCap=100,bpFull=10000,revealAdjacentLinkRisk=false})
        assert(built.ok,"PARTY_BUILD")
        parties[id]=built.party
    end
    local run=domain:BuildInitialRunState({built={parties=parties,partyOrder=order,userRivalCount=0,generatedRivalCount=2},
        partyCount=3,seed=seed,graphSchemaVersion=_ExplorationRunVersionLogic.GraphSchemaVersion,
        runRuleVersion=_ExplorationRunVersionLogic.RunRuleVersion,runRulesVersion=_ExplorationRunVersionLogic.RunRulesVersion,
        graph=base.graph,environment=domain:BuildInitialEnvironmentState()})
    run.runId="shared-boss-fixture-"..seed
    run.frozenNodeLayout=base.frozenNodeLayout
    run.frozenEncounterLayout=base.frozenEncounterLayout
    run.runtimeGraphSchemaReady=true
    run.environment.collapseTick=1000
    run.environment.portOpenTick=800
    run.environment.invasionTick=900
    run.carriedRewardsMaterializedVersion=1
    return {schemaVersion=1,version=7,state="ACTIVE_WAITING_INPUT",lastActionId="before",
        run={runId=run.runId,ownerProfileCode="fixture-owner",state="ACTIVE_WAITING_INPUT",version=7,
            seed=seed,dungeonId=run.dungeonId,currentNodeId="F05",manual=run,combat={status="PREPARING",winner=""}}}
end
