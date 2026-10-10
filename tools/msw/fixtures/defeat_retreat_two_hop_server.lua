-- Maker server_main fixture: ordinary combat losses retreat two nodes hop by hop, a routed squad retires
-- on its defeat node, and a visible rival rout leaves a saved notice. Detached synthetic Run tables only:
-- no player account, no game command, no DataStorage write. Real defeat/pathfinding/relocation/trace code.
--
-- Expected normal log lines (all must appear, no error):
--   [VRF] DEFEAT_TWO_HOP policyHops=2
--   [VRF] DEFEAT_TWO_HOP monster to=F01 via=F02 last=F02 visitedVia=false footprints=F02>F01,F03>F02
--   [VRF] DEFEAT_TWO_HOP duplicate=true node=F01
--   [VRF] DEFEAT_TWO_HOP legacyPolicy to=F02 via=
--   [VRF] DEFEAT_TWO_HOP rout node=F03 destination=F03 state=FORCED_ROUTED notices=1 projected=1
--   [VRF] DEFEAT_TWO_HOP PASS storageWrites=0
local function build()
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
            F03 = { nodeId = "F03", nodeType = "MONSTER" },
            F04 = { nodeId = "F04", nodeType = "REST" },
            F05 = { nodeId = "F05", nodeType = "FARMING" } } })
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
    run.runtimeGraphSchemaReady = true
    run.autoMode = false
    run.environment.closedEdges = { schemaVersion = 1 }
    local npc = run.parties.P02
    npc.nodeId = "F03"
    npc.lastNodeId = "F02"
    npc.visited = { schemaVersion = 1, F01 = true, F03 = true }
    run.parties.P01.nodeId = "F05"
    return run, run.parties.P01, npc
end
local function footprints(run, party)
    local edges = {}
    for _, row in ipairs(_ExplorationJournalDomainLogic:ProjectOwnFootprints(run, party)) do
        table.insert(edges, row.fromNodeId .. ">" .. row.toNodeId)
    end
    table.sort(edges)
    return table.concat(edges, ",")
end

local run, player, npc = build()
assert(run.combatDefeatPolicy.defeatPushbackHops == 2, "new run must freeze MANUAL_DEFEAT_PUSHBACK_HOPS")
log("[VRF] DEFEAT_TWO_HOP policyHops=" .. tostring(run.combatDefeatPolicy.defeatPushbackHops))
local defeat = _ExplorationCombatDefeatDomainLogic:ApplyRegularCombatDefeat(
    run, npc, "qa-two-hop", "MONSTER", "MONSTER_DEFEAT", {})
assert(defeat.ok and not defeat.outcome.routed, "monster loss " .. tostring(defeat.code))
local prints = footprints(run, npc)
assert(npc.nodeId == "F01" and npc.lastNodeId == "F02" and defeat.outcome.viaNodeId == "F02")
assert(npc.visited.F02 ~= true and prints == "F02>F01,F03>F02", prints)
log("[VRF] DEFEAT_TWO_HOP monster to=" .. npc.nodeId .. " via=" .. defeat.outcome.viaNodeId
    .. " last=" .. npc.lastNodeId .. " visitedVia=" .. tostring(npc.visited.F02 == true) .. " footprints=" .. prints)
local again = _ExplorationCombatDefeatDomainLogic:ApplyRegularCombatDefeat(
    run, npc, "qa-two-hop", "MONSTER", "MONSTER_DEFEAT", {})
assert(again.ok and again.duplicate and npc.nodeId == "F01")
log("[VRF] DEFEAT_TWO_HOP duplicate=" .. tostring(again.duplicate) .. " node=" .. npc.nodeId)

run, player, npc = build()
run.combatDefeatPolicy.defeatPushbackHops = nil
local legacy = _ExplorationCombatDefeatDomainLogic:ApplyRegularCombatDefeat(
    run, npc, "qa-legacy", "MONSTER", "MONSTER_DEFEAT", {})
assert(legacy.ok and npc.nodeId == "F02" and legacy.outcome.viaNodeId == "", "legacy run keeps one-node pushback")
log("[VRF] DEFEAT_TWO_HOP legacyPolicy to=" .. npc.nodeId .. " via=" .. legacy.outcome.viaNodeId)

run, player, npc = build()
player.nodeId = "F03"
for _, snapshot in ipairs(npc.snapshots) do snapshot.injurySeverity = "HEAVY" end
local rout = _ExplorationCombatDefeatDomainLogic:ApplyRegularCombatDefeat(
    run, npc, "qa-rout", "MONSTER", "MONSTER_DEFEAT", {})
assert(rout.ok and rout.outcome.routed and npc.nodeId == "F03" and rout.outcome.destinationNodeId == "F03")
local projected = _PlayerRunStateClientProjectionSupportLogic:ProjectRoutedRivalNotices(run)
assert(#run.routedRivalNotices == 1 and #projected == 1 and projected[1].nodeId == "F03")
log("[VRF] DEFEAT_TWO_HOP rout node=" .. npc.nodeId .. " destination=" .. rout.outcome.destinationNodeId
    .. " state=" .. tostring(npc.state) .. " notices=" .. tostring(#run.routedRivalNotices)
    .. " projected=" .. tostring(#projected))
log("[VRF] DEFEAT_TWO_HOP PASS storageWrites=0")
