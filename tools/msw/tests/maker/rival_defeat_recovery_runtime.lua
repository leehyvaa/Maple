-- Synthetic run DTOs only; executes real defeat, command, HP, route and recovery logic.
-- No player account, UI, or storage writes.
local base = _TestingFixtureRunnerLogic:BuildPathfindingFixtureRun({
    nodeOrder = { "F01", "F02", "F03", "F04", "F05" },
    adjacency = { F01 = { "F02" }, F02 = { "F01", "F03", "F05" },
        F03 = { "F02", "F04" }, F04 = { "F03" }, F05 = { "F02" } },
    edgeOrder = {
        { edgeId = "E1", fromNodeId = "F01", toNodeId = "F02", cost = 1 },
        { edgeId = "E2", fromNodeId = "F02", toNodeId = "F03", cost = 1 },
        { edgeId = "E3", fromNodeId = "F03", toNodeId = "F04", cost = 1 },
        { edgeId = "E4", fromNodeId = "F02", toNodeId = "F05", cost = 1 } },
    frozenNodeLayout = { schemaVersion = 1,
        F01 = { nodeId = "F01", nodeType = "START", startSlot = 1 },
        F02 = { nodeId = "F02", nodeType = "FARMING" },
        F03 = { nodeId = "F03", nodeType = "FARMING" },
        F04 = { nodeId = "F04", nodeType = "REST", encounterId = "qa_rest" },
        F05 = { nodeId = "F05", nodeType = "MONSTER", encounterId = "qa_monster" } } })
local parties = { schemaVersion = 1 }
for index = 1, 2 do
    local id = index == 1 and "P01" or "P02"
    local built = _ManualExplorationRunDomainLogic:BuildInitialPartyState({
        partyId = id, sourceKind = index == 1 and "PLAYER" or "GENERATED", displayName = "QA",
        startNodeId = "F01", snapshots = _AsyncSnapshotLogic:CopyValue(base.parties.P01.snapshots),
        startingSupply = 100, partyMobility = 100, gaugeReady = 100,
        percentCap = 100, bpFull = 10000, revealAdjacentLinkRisk = false })
    assert(built.ok, tostring(built.code))
    parties[id] = built.party
end
local run = _ManualExplorationRunDomainLogic:BuildInitialRunState({
    built = { parties = parties, partyOrder = { "P01", "P02" }, userRivalCount = 0, generatedRivalCount = 1 },
    partyCount = 2, seed = 7731, graphSchemaVersion = 8,
    runRuleVersion = _ExplorationRunVersionLogic.RunRuleVersion,
    runRulesVersion = _ExplorationRunVersionLogic.RunRulesVersion, graph = base.graph,
    environment = _ManualExplorationRunDomainLogic:BuildInitialEnvironmentState() })
run.frozenNodeLayout = base.frozenNodeLayout
run.frozenEncounterLayout = { schemaVersion = 1,
    qa_rest = { encounterId = "qa_rest", handlerKind = "REST", supplyDelta = 0, traceDelta = 0 },
    qa_monster = { encounterId = "qa_monster", handlerKind = "MONSTER", recommendedPower = 1000 } }
run.runtimeGraphSchemaReady = true
run.autoMode = false
run.decisionTrace = {}
run.environment.collapseTick = 1000
run.environment.portClockVersion = 2
run.environment.portOpenTick = 800
run.environment.closedEdges = { schemaVersion = 1 }
run.environment.portsUsed = { schemaVersion = 1 }
local npc = parties.P02
npc.directive = "BOSS"
npc.strategyPlan = { schemaVersion = 1, strategyId = "BOSS" }
for _, nodeId in ipairs(run.graph.nodeOrder) do
    npc.visited[nodeId] = true
    npc.discoveredNodeTypes[nodeId] = run.frozenNodeLayout[nodeId].nodeType
end
npc.lastNodeId = "F02"
assert(_ExplorationPartyHpDomainLogic:ApplyPartyHpDeltaBp(npc, -10000).ok)
local defeat = _ExplorationCombatDefeatDomainLogic:ApplyRegularCombatDefeat(
    run, npc, "qa-defeat-recovery", "RIVAL", "RIVAL_DEFEAT", {})
assert(defeat.ok and not defeat.outcome.routed, "first defeat " .. tostring(defeat.code))
assert(npc.nodeId == "F02", "defeat pushback " .. tostring(npc.nodeId))
assert(_RivalEncounterPolicyLogic:IsDefeatRecoveryRequired(run, npc))
_AutoExplorationDecisionLogic:EnsureAutoStrategyState(npc)
npc.autoStrategyState.currentObjectiveNodeId = "F05"
npc.deferredNodeFunction = true
npc.deferredNodeId = "F02"
npc.deferredNodeReason = "NODE_FUNCTION_WAIT"
local sim = _ManualExplorationSimulationDomainLogic
for step = 1, 6 do
    local result = sim:SupportAdvanceNpcPartyStep(run, run.parties.P02, "P01", 8,
        run.runRuleVersion, run.runRulesVersion)
    assert(result.ok, "step " .. tostring(step) .. " " .. tostring(result.code))
    npc = run.parties.P02
    local trace = run.decisionTrace[#run.decisionTrace]
    local hp = _RivalEncounterPolicyLogic:GetDefeatRecoveryHpPercent(npc)
    log("CHK RIVAL_RECOVERY step=" .. tostring(step) .. " node=" .. tostring(npc.nodeId)
        .. " command=" .. tostring(trace.command) .. " hp=" .. tostring(hp))
    assert(npc.pendingNodeBattle == nil and npc.resourceClears == 0)
    assert(run.parties.P01.state == "ACTIVE" and run.state == "ACTIVE")
    if step == 1 then assert(npc.nodeId == "F03" and trace.command == "MOVE_PARTY") end
    if step == 2 then assert(npc.nodeId == "F04" and trace.command == "MOVE_PARTY") end
    -- Arrival on the rest node already rested; the squad then camps instead of re-using it (2026-10-16).
    if step == 3 then assert(trace.command == "WAIT" and hp > 30) end
    if hp >= _AutoExplorationPolicyCatalogLogic:GetInteger("CAMP_TARGET_HP_PERCENT") then break end
end
assert(not _RivalEncounterPolicyLogic:IsDefeatRecoveryRequired(run, npc), "recovery must finish")
-- Re-encounter at low HP: the high-risk BOSS directive must still choose a valid retreat.
assert(_ExplorationPartyHpDomainLogic:ApplyPartyHpDeltaBp(npc, -7000).ok)
local detail = _RivalEncounterPolicyLogic:ChooseEncounterActionDetail(run, npc, run.parties.P01,
    "BOSS", { retreatNeighborAvailable = true, bossVeryClose = true })
assert(detail.action == "RETREAT" and detail.reason == "DEFEAT_RECOVERY")
log("CHK RIVAL_RECOVERY reencounter=RETREAT")
local player = run.parties.P01
player.lastCombatDefeat = _AsyncSnapshotLogic:CopyValue(npc.lastCombatDefeat)
assert(_ExplorationPartyHpDomainLogic:ApplyPartyHpDeltaBp(player, -7000).ok)
assert(not _RivalEncounterPolicyLogic:IsDefeatRecoveryRequired(run, player))
log("CHK RIVAL_RECOVERY PASS playerUnchanged=true storageWrites=0")
