-- Isolated domain DTOs only: no player component, storage, or UI mutations.
local sim = _ManualExplorationSimulationDomainLogic
local function newRun(kind)
    local base = _TestingFixtureRunnerLogic:BuildPathfindingFixtureRun({})
    local parties = {schemaVersion=1}
    for i=1,2 do
        local id = i==1 and "P01" or "P02"
        local built = _ManualExplorationRunDomainLogic:BuildInitialPartyState({
            partyId=id, sourceKind=i==1 and "PLAYER" or "GENERATED",displayName="QA",
            startNodeId=i==1 and "F01" or (kind=="CENTRAL" and "F05" or "F04"),
            snapshots=_AsyncSnapshotLogic:CopyValue(base.parties.P01.snapshots),
            startingSupply=100,partyMobility=100,gaugeReady=100,
            percentCap=100,bpFull=10000,revealAdjacentLinkRisk=false})
        assert(built.ok, "party fixture "..tostring(built.code))
        parties[id]=built.party
    end
    local run = _ManualExplorationRunDomainLogic:BuildInitialRunState({
        built={parties=parties,partyOrder={"P01","P02"},userRivalCount=0,generatedRivalCount=1},
        partyCount=2,seed=7731,graphSchemaVersion=8,
        runRuleVersion=_ExplorationRunVersionLogic.RunRuleVersion,
        runRulesVersion=_ExplorationRunVersionLogic.RunRulesVersion,
        graph=base.graph,environment=_ManualExplorationRunDomainLogic:BuildInitialEnvironmentState()})
    run.frozenNodeLayout=base.frozenNodeLayout
    run.frozenEncounterLayout=base.frozenEncounterLayout
    run.runtimeGraphSchemaReady=true
    run.autoMode=false
    run.decisionTrace={}
    run.environment.collapseTick=1000
    run.environment.portClockVersion=2
    run.environment.portOpenTick=0
    run.environment.closedEdges={schemaVersion=1}
    run.environment.portsUsed={schemaVersion=1}
    local npc=parties.P02
    npc.directive="TREASURE"
    npc.strategyPlan={schemaVersion=1,strategyId="TREASURE"}
    for _,nodeId in ipairs(run.graph.nodeOrder) do
        npc.visited[nodeId]=true
        npc.discoveredNodeTypes[nodeId]=run.frozenNodeLayout[nodeId].nodeType
    end
    if kind=="CENTRAL" then
        run.environment.centralGateOpen=true
        run.environment.bossDefeated=true
        run.environment.collapseTick=2
    elseif kind=="PORT" or kind=="EMERGENCY" then
        run.frozenNodeLayout.F04.nodeType="PORT"
        npc.discoveredNodeTypes.F04="PORT"
        npc.knownPortNodes.F04=true
        run.environment.collapseTick=2
        if kind=="EMERGENCY" then run.environment.portsUsed.F04=true end
    elseif kind=="ROUT" then
        npc.supply=0
        npc.exhaustionCount=3
    end
    return run
end

local count=0
for _,case in ipairs({
    {kind="CENTRAL",command="USE_CENTRAL_GATE",state="FINISHED_CENTRAL_GATE",delta=0},
    {kind="PORT",command="OPEN_REST_PORTS",state="FINISHED_PORT",delta=0},
    -- 2026-10-17: escape ports are single-use; a spent port no longer yields EMERGENCY_ESCAPE.
    {kind="ROUT",command="ROUT",state="FORCED_ROUTED",delta=1}
}) do
    for _,legacy in ipairs({false,true}) do
        log("DE-NPC-NORM CASE_BEGIN "..case.kind.." legacy="..tostring(legacy))
        local run=newRun(case.kind)
        if legacy then run.parties.P02.strategyPlan=nil end
        local chosen=_AutoExplorationDecisionLogic:TickStrategyPlan(run,run.parties.P02)
        assert(chosen.command==case.command, case.kind.." selected "..tostring(chosen.command))
        local oldTurn=run.turn
        local result=sim:SupportAdvanceNpcPartyStep(run,run.parties.P02,"P01",8,run.runRuleVersion,run.runRulesVersion)
        assert(result.ok, case.kind.." "..tostring(result.code))
        assert(#run.decisionTrace==1 and run.decisionTrace[1].command==case.command)
        assert(run.parties.P02.state==case.state, case.kind.." state "..tostring(run.parties.P02.state))
        assert(run.turn==oldTurn+case.delta)
        assert(run.parties.P01.state=="ACTIVE" and run.state=="ACTIVE" and run.stopReason=="NONE")
        count=count+1
        log("DE-NPC-NORM CASE_PASS "..case.kind.." legacy="..tostring(legacy).." player=ACTIVE stop=NONE")
    end
end
local run=newRun("HIDE")
local npc=run.parties.P02
local chosen=_AutoExplorationDecisionLogic:BtHideAndReapproach(run,npc,{mode="HIDE",recheckAfterTick=5})
assert(chosen.command=="AMBUSH")
local normalized=sim:SupportNormalizeNpcStrategyDecision(run,npc,chosen)
local applied=_ManualExplorationCommandDomainLogic:ApplyCommand(run,npc.partyId,normalized.command,normalized.argument,8,run.runRuleVersion,run.runRulesVersion)
assert(applied.ok,tostring(applied.code))
assert(run.decisionTrace[1].command=="AMBUSH")
assert(run.parties.P02.ambushBuff==true and run.turn==1)
count=count+1
log("DE-NPC-NORM CASE_PASS AMBUSH ambushBuff="..tostring(run.parties.P02.ambushBuff))
for _,action in ipairs({"RETREAT","COOPERATE","ATTACK"}) do
    local r=newRun("ENCOUNTER")
    local p=r.parties.P02
    p.pendingEncounter={kind="SQUAD",otherPartyId="P01"}
    local n=sim:SupportNormalizeNpcStrategyDecision(r,p,{command="ENCOUNTER_CHOICE",argument=action})
    assert(n.command=="ENCOUNTER_CHOICE" and n.argument==action)
    local gate=_ManualExplorationCommandDomainLogic:ValidateApplyCommandPreconditions(r,p.partyId,n.command,n.argument,8,r.runRuleVersion,r.runRulesVersion)
    assert(gate.ok, action.." gate rejected")
    count=count+1
    log("DE-NPC-NORM CASE_PASS ENCOUNTER_GATE action="..action)
end

local r=newRun("ENCOUNTER")
r.parties.P01.nodeId="F04"
local p=r.parties.P02
p.lastNodeId="F02"
p.pendingEncounter={kind="SQUAD",otherPartyId="P01",rivalChoice="COOPERATE",retreatAvailable=true,entrantPartyId="P02",postStop="NONE"}
local chosen=_AutoExplorationDecisionLogic:TickStrategyPlan(r,p)
assert(chosen.command=="ENCOUNTER_CHOICE" and chosen.argument=="RETREAT")
local result=sim:SupportAdvanceNpcPartyStep(r,p,"P01",8,r.runRuleVersion,r.runRulesVersion)
assert(result.ok,tostring(result.code))
assert(r.decisionTrace[1].command=="ENCOUNTER_CHOICE" and r.decisionTrace[1].argument=="RETREAT")
assert(r.parties.P02.pendingEncounter.kind=="NONE" and r.parties.P02.nodeId=="F02")
assert(r.turn==0 and r.parties.P01.state=="ACTIVE" and r.state=="ACTIVE")
count=count+1
log("DE-NPC-NORM CASE_PASS ENCOUNTER_RETREAT node=F02 pending=NONE")
log("DE-NPC-NORM SUITE_PASS count="..tostring(count))
