-- Detached run DTOs only. No user account, storage, or UI calls.
local requestedCase = "ALL"
local checks = 0
local function check(value, message)
    checks = checks + 1
    assert(value, "AI_TRACE " .. message)
end
local function makeRun(strategy, actorId)
    local base = _TestingFixtureRunnerLogic:BuildPathfindingFixtureRun({})
    local parties = { schemaVersion = 1 }
    for index = 1, 2 do
        local id = index == 1 and "P01" or "P02"
        local snapshots = _AsyncSnapshotLogic:CopyValue(base.parties.P01.snapshots)
        for _, snapshot in ipairs(snapshots) do
            snapshot.characterId = id .. snapshot.characterId
            snapshot.stats.sense = id == actorId and 30 or 10
            snapshot.power = 1000
        end
        local built = _ManualExplorationRunDomainLogic:BuildInitialPartyState({
            partyId = id, sourceKind = index == 1 and "PLAYER" or "GENERATED", displayName = "AI fixture",
            startNodeId = id == actorId and "F01" or "F05", snapshots = snapshots,
            startingSupply = 100, partyMobility = 100, gaugeReady = 100,
            percentCap = 100, bpFull = 10000, revealAdjacentLinkRisk = false })
        check(built.ok, "party construction " .. tostring(built.code))
        parties[id] = built.party
        parties[id].directive = id == actorId and strategy or "MONSTER_HUNT"
        parties[id].strategyPlan = { schemaVersion = 1, strategyId = parties[id].directive,
            huntTokens = {}, avoidTokens = {}, cooperateTokens = {} }
    end
    local run = _ManualExplorationRunDomainLogic:BuildInitialRunState({
        built = { parties = parties, partyOrder = { "P01", "P02" }, userRivalCount = 0, generatedRivalCount = 1 },
        partyCount = 2, seed = 7749, graphSchemaVersion = _ExplorationRunVersionLogic.GraphSchemaVersion,
        runRuleVersion = _ExplorationRunVersionLogic.RunRuleVersion,
        runRulesVersion = _ExplorationRunVersionLogic.RunRulesVersion, graph = base.graph,
        environment = _ManualExplorationRunDomainLogic:BuildInitialEnvironmentState() })
    run.runId = "fixture:ai-trace"
    run.frozenNodeLayout = base.frozenNodeLayout
    for nodeId, node in pairs(run.frozenNodeLayout) do
        if type(node) == "table" then node.nodeType = "EMPTY"; node.encounterId = "" end
    end
    run.frozenEncounterLayout = { schemaVersion = 1 }
    run.elapsedTicks = 10
    run.runtimeGraphSchemaReady = true
    run.environment.collapseTick = 1000
    run.environment.portClockVersion = 2
    run.environment.portOpenTick = 800
    run.decisionTrace = {}
    for _, id in ipairs(run.partyOrder) do
        local party = run.parties[id]
        for _, nodeId in ipairs(run.graph.nodeOrder) do
            party.visited[nodeId] = true
            party.discoveredNodeTypes[nodeId] = "EMPTY"
        end
        _AutoExplorationDecisionLogic:EnsureAutoStrategyState(party)
    end
    return run, run.parties[actorId], run.parties[actorId == "P01" and "P02" or "P01"]
end
local function observe(run, actor, other, destination, wounded)
    if wounded then check(_ExplorationPartyHpDomainLogic:ApplyPartyHpDeltaBp(other, -7500).ok, "wound fixture") end
    local origin = destination == "F02" and "F01" or "F02"
    _ManualExplorationPartyDomainLogic:RecordPartyTraceAt(run, other, actor.nodeId, origin, destination, "MOVE")
    _ManualExplorationPartyDomainLogic:ResolveArrivalTraceIntel(run, actor, actor.nodeId, "")
end
local function apply(run, actorId, choice)
    local result = _ManualExplorationCommandDomainLogic:ApplyCommand(run, actorId, choice.command, choice.argument or "",
        run.graphSchemaVersion, run.runRuleVersion, run.runRulesVersion)
    check(result.ok, "command " .. choice.command .. " " .. tostring(result.code))
    return run.parties[actorId]
end
local function executeCase(name, fn)
    if requestedCase == "ALL" or requestedCase == name then
        fn()
        log("[VRF] AI_TRACE_CASE " .. name .. " PASS")
    end
end

executeCase("sequence", function()
    for _, actorId in ipairs({ "P01", "P02" }) do
        local run, actor, other = makeRun("PARTY_HUNT", actorId)
        observe(run, actor, other, "F01", false)
        _ManualExplorationPartyDomainLogic:RecordPartyTraceAt(run, actor, "F01", "F02", "F01", "MOVE")
        _ManualExplorationPartyDomainLogic:RecordPartyTraceAt(run, actor, "F04", "F04", "F05", "MOVE")
        local decision = _AutoExplorationDecisionLogic:TickStrategyPlan(run, actor)
        check(decision.command == "REMOVE_TRACE", actorId .. " cleanup first " .. tostring(decision.reason))
        actor = apply(run, actorId, decision)
        check(not _AutoExplorationTacticsLogic:HasOwnIncidentTraces(run, actor), "incident traces erased")
        check(#run.traces.F04 == 1, "remote own trace preserved")
        decision = _AutoExplorationDecisionLogic:TickStrategyPlan(run, actor)
        check(decision.command == "AMBUSH", actorId .. " stance after cleanup " .. tostring(decision.reason))
        actor = apply(run, actorId, decision)
        check(actor.ambushNodeId == "F01", "stance applied")
        decision = _AutoExplorationDecisionLogic:TickStrategyPlan(run, actor)
        check(decision.command == "WAIT" and decision.reason == "TRACE_AMBUSH_WAIT", "bounded waiting")
        local untilTick = actor.autoStrategyState.traceTactics.holdUntilTick
        run.elapsedTicks = untilTick
        decision = _AutoExplorationDecisionLogic:TickStrategyPlan(run, actor)
        check(string.find(decision.reason or "", "TRACE_AMBUSH", 1, true) == nil, "hold ends")
        check(actor.autoStrategyState.traceTactics.lastHandledKey ~= "", "same clue consumed")
    end
end)

executeCase("observation", function()
    for _, actorId in ipairs({ "P01", "P02" }) do
        local run, actor, other = makeRun("PARTY_HUNT", actorId)
        observe(run, actor, other, "F02", true)
        local evidence = _RivalEncounterPolicyLogic:GetObservedTraceEvidence(run, actor, other.partyId)
        check(evidence ~= nil and evidence.health == "EXHAUSTED" and evidence.recent, "coarse captured health for both controllers")
        check(not _RivalEncounterPolicyLogic:EstimateLegalWin(run, actor, other).known, "wounds are not exact power")
        local before = _AutoExplorationTacticsLogic:ChooseIntent(run, actor, actor.strategyPlan)
        other.nodeId = "F04"
        for _, snapshot in ipairs(other.snapshots) do snapshot.power = 999999; snapshot.stats.sense = 999 end
        other.hpPercent = 100
        local after = _AutoExplorationTacticsLogic:ChooseIntent(run, actor, actor.strategyPlan)
        check(before.reason == after.reason and before.targetNodeId == after.targetNodeId, "unseen rival changes cannot alter decisions")
        local trace = actor.rivalIntelByPartyId[other.partyId].trace
        trace.tier = "PRESENCE_ONLY"
        evidence = _RivalEncounterPolicyLogic:GetObservedTraceEvidence(run, actor, other.partyId)
        check(evidence.health == "UNKNOWN" and evidence.directionKnown and evidence.age == nil, "detection reveals direction while age and condition remain gated")
        trace.tier = "DIRECTION_AGE_AND_INJURY"; trace.health = nil; trace.injuryEvidence = nil
        evidence = _RivalEncounterPolicyLogic:GetObservedTraceEvidence(run, actor, other.partyId)
        check(evidence.health == "UNKNOWN" and not evidence.injuryEvidence, "legacy missing condition stays unknown")
        run.elapsedTicks = trace.expiresTick
        check(_RivalEncounterPolicyLogic:GetObservedTraceEvidence(run, actor, other.partyId) == nil, "expired trace rejected at read boundary")
        check(_RivalEncounterPolicyLogic:GetKnownRivalNodeId(run, actor, other) == "", "expired direction no longer locates rival")
    end
end)

executeCase("persona", function()
    local run, actor, other = makeRun("PARTY_HUNT", "P01")
    observe(run, actor, other, "F02", true)
    local decision = _AutoExplorationDecisionLogic:TickStrategyPlan(run, actor)
    check(decision.command == "MOVE_PARTY" and decision.argument == "F02" and decision.reason == "TRACE_TRACK_WOUNDED", "unlisted wounded trail pursued")
    run, actor, other = makeRun("MONSTER_HUNT", "P02")
    observe(run, actor, other, "F02", false)
    decision = _AutoExplorationDecisionLogic:TickStrategyPlan(run, actor)
    check(decision.command == "MOVE_PARTY" and decision.argument == "F03" and decision.reason == "TRACE_AVOID_RECENT", "monster hunter evades fresh rival path")
    run.elapsedTicks = run.elapsedTicks + _AutoExplorationPolicyCatalogLogic:GetInteger("INTEL_STALE_AGE_MIN")
    check(_AutoExplorationTacticsLogic:ChooseIntent(run, actor, actor.strategyPlan) == nil, "stale clue cannot drive tactics")
    run, actor, other = makeRun("PARTY_HUNT", "P01")
    observe(run, actor, other, "F01", false)
    actor.strategyPlan.cooperateTokens = { other.partyId }
    check(_AutoExplorationTacticsLogic:ChooseIntent(run, actor, actor.strategyPlan) == nil, "cooperation target excluded")
    actor.strategyPlan.avoidTokens = { other.partyId }
    check(_AutoExplorationTacticsLogic:ChooseIntent(run, actor, actor.strategyPlan).moveKind == "AWAY", "avoid has priority")
    actor.pendingActivity = { kind = "FARMING", activityToken = "preserve" }
    check(_AutoExplorationTacticsLogic:ChooseIntent(run, actor, actor.strategyPlan) == nil, "activity owns command channel")
end)

executeCase("encounter", function()
    local run, hunter, entrant = makeRun("PARTY_HUNT", "P02")
    observe(run, hunter, entrant, "F01", true)
    local trace = hunter.rivalIntelByPartyId[entrant.partyId].trace
    entrant.nodeId = hunter.nodeId
    local situation = { retreatNeighborAvailable = true, nodeEvaluationKind = "EMPTY" }
    local withTrace = _RivalEncounterPolicyLogic:ChooseEncounterActionDetail(run, hunter, entrant, "PARTY_HUNT", situation)
    trace.health = nil
    local withoutTrace = _RivalEncounterPolicyLogic:ChooseEncounterActionDetail(run, hunter, entrant, "PARTY_HUNT", situation)
    check(withTrace.scores.ATTACK - withoutTrace.scores.ATTACK == _AutoExplorationPolicyCatalogLogic:GetInteger("TRACE_WOUNDED_ATTACK_SCORE"), "trace influences attack preference")
    hunter.pendingEncounter = { kind = "SQUAD", otherPartyId = entrant.partyId, retreatAvailable = true }
    local choice = _AutoExplorationDecisionLogic:BtPartyListOverlays(run, hunter, hunter.strategyPlan)
    check(choice.argument == "ATTACK", "unlisted encounter uses hunting persona")
    hunter.pendingEncounter = { kind = "NONE" }
    -- Equal senses before stance: a stationary ambusher gets the normal +10, no unconditional surprise.
    for _, snapshot in ipairs(hunter.snapshots) do snapshot.stats.sense = 10 end
    check(_ManualExplorationPartyDomainLogic:ApplyAmbush(run, hunter).ok, "ambush stance")
    _ManualExplorationPartyDomainLogic:EraseOwnTraces(run, hunter)
    local stop = _ManualExplorationEncounterDomainLogic:PrepareSquadEncounter(run, entrant, hunter, "NODE_DEFERRED")
    check(stop == "RIVAL_REPLAY" and run.pendingRivalBattle.attackerPartyId == hunter.partyId, "normal sensing path starts rival surprise attack")
    check(run.pendingRivalBattle.ambushAgainstPlayer == true, "actual attacker owns surprise")
end)

executeCase("stale_encounter", function()
    for _, missing in ipairs({ false, true }) do
        local run, actor, other = makeRun("PARTY_HUNT", "P02")
        actor.pendingEncounter = { kind = "SQUAD", otherPartyId = other.partyId, postStop = "NONE" }
        if missing then run.parties[other.partyId] = nil else other.state = "FINISHED_ESCAPE" end
        local decision = _AutoExplorationDecisionLogic:BtPartyListOverlays(run, actor, actor.strategyPlan)
        check(decision.command == "ENCOUNTER_CHOICE" and decision.reason == "ENCOUNTER_TARGET_GONE", "stale target does not enter persona scoring")
        local stop = _ManualExplorationEncounterDomainLogic:ResolveEncounterChoice(run, actor, decision.argument)
        check(stop == "NONE" and actor.pendingEncounter.kind == "NONE", "existing resolver clears stale prompt")
    end
end)

executeCase("boss_camp", function()
    local run, actor = makeRun("PARTY_HUNT", "P01")
    actor.nodeId = "F04"; actor.discoveredNodeTypes.F05 = "BOSS"
    local hunt = actor.autoStrategyState.partyHunt
    local choice = _AutoExplorationDecisionLogic:BtBossVicinityCamp(run, actor, hunt)
    check(choice ~= nil and choice.command == "AMBUSH", "known boss approach prepares stance")
    check(_ManualExplorationPartyDomainLogic:ApplyAmbush(run, actor).ok, "boss approach stance applied")
    choice = _AutoExplorationDecisionLogic:BtBossVicinityCamp(run, actor, hunt)
    check(choice.command == "WAIT", "boss approach waits")
    run.elapsedTicks = actor.autoStrategyState.traceTactics.holdUntilTick
    check(_AutoExplorationDecisionLogic:BtBossVicinityCamp(run, actor, hunt) == nil, "boss camp ends")
    check(_AutoExplorationDecisionLogic:BtBossVicinityCamp(run, actor, hunt) == nil, "unchanged boss clue cannot immediately rearm")
    actor.autoStrategyState.traceTactics = nil; run.environment.bossDefeated = true
    check(_AutoExplorationDecisionLogic:BtBossVicinityCamp(run, actor, hunt) == nil, "dead boss does not attract ambush")
    run.environment.bossDefeated = false; actor.nodeId = "F05"
    check(_AutoExplorationDecisionLogic:BtBossVicinityCamp(run, actor, hunt) == nil, "never wait forever on boss itself")
end)

executeCase("compatibility", function()
    local run, actor, other = makeRun("PARTY_HUNT", "P01")
    observe(run, actor, other, "F01", false)
    actor.autoStrategyState.traceTactics = nil
    actor.autoStrategyState.partyHunt.mode = "HIDE"
    actor.autoStrategyState.partyHunt.lastKnownNodeId = "F03"
    actor.autoStrategyState.circuit.customLegacy = false
    run.compatibilityReceipt = { operationId = "old-receipt", applied = true, quantity = 7 }
    actor.pendingActivity = { kind = "NONE", legacyReceipt = "unclaimed" }
    local old = _AsyncSnapshotLogic:CopyValue(run)
    -- Native JSON cannot infer an empty raw Lua table's shape. The production journal codec owns that encoding.
    local original = _AsyncSnapshotLogic:CopyValue(old)
    local decision = _AutoExplorationDecisionLogic:TickStrategyPlan(run, actor)
    check(decision.command == "AMBUSH", "legacy memory enters additive tactical path")
    local packed = _ExplorationJournalCodecLogic:Pack({ 1, run }, nil)
    check(packed.ok, "existing run codec accepts optional memory")
    local storedJson = _HttpService:JSONEncode(packed.packet)
    local unpacked = _ExplorationJournalCodecLogic:Unpack(_HttpService:JSONDecode(storedJson), nil)
    check(unpacked.ok, "run codec reload")
    local restored = _ExplorationJournalCodecLogic:Apply({}, unpacked.value)
    check(restored.ok, "restore after-image")
    local loaded = restored.value
    check(loaded.compatibilityReceipt.operationId == "old-receipt" and loaded.compatibilityReceipt.quantity == 7, "receipt preserved")
    check(loaded.parties.P01.pendingActivity.legacyReceipt == "unclaimed", "pending work preserved")
    check(loaded.parties.P01.autoStrategyState.circuit.customLegacy == false, "legacy extension preserved")
    check(loaded.parties.P01.autoStrategyState.partyHunt.lastKnownNodeId == "F03", "old hunt memory preserved")
    local sourceDiff = _ExplorationJournalCodecLogic:Diff(original, old)
    check(sourceDiff.ok and sourceDiff.value[1] == 0, "source copy untouched")
    loaded.parties.P01.autoStrategyState.traceTactics.schemaVersion = 99
    check(_AutoExplorationTacticsLogic:GetMemory(loaded.parties.P01) == nil, "unknown tactical version not reset")
    check(loaded.parties.P01.autoStrategyState.traceTactics.schemaVersion == 99, "future state retained")
end)

executeCase("dispatch", function()
    local run, actor, other = makeRun("PARTY_HUNT", "P02")
    observe(run, actor, other, "F01", false)
    _ManualExplorationPartyDomainLogic:RecordPartyTraceAt(run, actor, "F01", "F02", "F01", "MOVE")
    actor.autoStrategyState.currentObjectiveNodeId = "F04"
    for _, command in ipairs({ "REMOVE_TRACE", "AMBUSH" }) do
        local result = _ManualExplorationSimulationDomainLogic:SupportAdvanceNpcPartyStep(run, run.parties.P02,
            "P01", run.graphSchemaVersion, run.runRuleVersion, run.runRulesVersion)
        check(result.ok, "NPC dispatch " .. tostring(result.code))
        check(run.decisionTrace[#run.decisionTrace].command == command, "NPC preserves " .. command)
    end
    for _, live in ipairs({ false, true }) do
        run, actor, other = makeRun("PARTY_HUNT", "P01")
        observe(run, actor, other, "F01", false)
        _ManualExplorationPartyDomainLogic:RecordPartyTraceAt(run, actor, "F01", "F02", "F01", "MOVE")
        run.autoMode = true; run.liveAuto = live; run.autoDirective = "PARTY_HUNT"
        other.actionGauge = 0
        local summary = { playerMoveCount = 0, rivalMoveCount = 0, encounterCount = 0 }
        local result = _AutoExplorationSimulationLogic:SimulateFrozenSnapshotStep(run, summary, "PARTY_HUNT", "")
        check(result.ok, "auto dispatch " .. tostring(result.code))
        check(run.parties.P01.autoStrategyState.lastCommand == "REMOVE_TRACE", "auto chooses cleanup live=" .. tostring(live))
        check(not _AutoExplorationTacticsLogic:HasOwnIncidentTraces(run, run.parties.P01), "auto command executes cleanup")
    end
end)
log("[VRF] AI_TRACE_PASS case=" .. requestedCase .. " checks=" .. tostring(checks) .. " storageWrites=0")
