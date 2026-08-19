# Mission: Review and Fix Manual Exploration NPC Movement Error (EDGE_NOT_ALLOWED) and Performance Lag

## 1. Goal
Analyze and provide concrete, actionable fix proposals for:
1. The manual exploration runtime error:
   `[17:59:52] [SERVER] DE-NPC APPLY_FAILED party=P02 code=EDGE_NOT_ALLOWED node=N02 cmd=MOVE_PARTY`
   at `ManualExplorationSimulationDomainLogic.SupportAdvanceNpcPartyStep:204` -> `AdvanceUntilStop:88`.
2. Player movement freeze: Why player node movement stops after one move when NPC step fails.
3. Performance lag: Why manual exploration experiences severe lag after introducing goal-oriented NPC AI and how to optimize/cache decision execution so it only runs when necessary without heavy repeated Dijkstra/BT recalculations.

## 2. Observed Error Logs and Stack Trace
```text
[17:59:52] [SERVER] DE-NPC APPLY_FAILED party=P02 code=EDGE_NOT_ALLOWED node=N02 cmd=MOVE_PARTY
ManualExplorationSimulationDomainLogic.SupportAdvanceNpcPartyStep (at MyDesk/ManualExplorationSimulationDomainLogic:204)
ManualExplorationSimulationDomainLogic.AdvanceUntilStop (at MyDesk/ManualExplorationSimulationDomainLogic:88)
PlayerRunStateSupportLogic.SupportApplyManualCommand (at MyDesk/PlayerRunStateSupportLogic:92)
PlayerRunStateComponent.ApplyManualCommand (at MyDesk/PlayerRunStateComponent:874)
ManualExplorationApplicationLogic.ManualCommand (at MyDesk/ManualExplorationApplicationLogic:186)
GameRequestBridgeExplorationLogic.RequestManualCommand (at MyDesk/GameRequestBridgeExplorationLogic:66)
```

## 3. Findings & Evidence
1. **Root Cause of `EDGE_NOT_ALLOWED`**:
   - `_AutoExplorationDecisionLogic:TickStrategyPlan(run, npc)` returns a goal target node in `decision.nodeId` (e.g. `N02`), which may be multiple hops away from `npc.nodeId`.
   - In `ManualExplorationSimulationDomainLogic.mlua:164`:
     ```lua
     if decision.nodeId ~= nil and decision.nodeId ~= "" and decision.nodeId ~= npc.nodeId then
         command = "MOVE_PARTY"
         argument = decision.nodeId
     ```
   - `argument` is passed directly to `_ManualExplorationCommandDomainLogic:ApplyCommand(run, npc.partyId, "MOVE_PARTY", argument)`.
   - `ApplyCommand` requires `_ExplorationRunQueryLogic:AreAdjacentForRun(run, party.nodeId, argument)`. When `decision.nodeId` is a multi-hop goal node, `AreAdjacentForRun` returns `false`, causing `EDGE_NOT_ALLOWED`.
   - To move toward `decision.nodeId`, the NPC must resolve the first adjacent step on the shortest path (e.g., using `_AutoExplorationPathfindingLogic:DijkstraFirstStepForRun(run, npc.nodeId, decision.nodeId).nextNodeId`) or use available adjacent moves.
2. **Simulation Abort on Error**:
   - `SupportAdvanceNpcPartyStep` returned `ok = false, code = "EDGE_NOT_ALLOWED"`.
   - `AdvanceUntilStop` returned this failure directly without recovering or falling back to `WAIT` or adjacent move, breaking the simulation loop and blocking subsequent player commands.
3. **Performance Lag**:
   - Every time `SupportAdvanceNpcPartyStep` runs, `TickStrategyPlan` performs full BT evaluation with multiple Dijkstra searches, route tables, and legal intel scans.
   - Investigate how NPC decisions in manual mode should be executed (e.g. step-path caching, lightweight goal resolution, or ensuring it only ticks when an action gauge is ready and reuses computed paths).

## 4. Key Files to Inspect
- `RootDesk/MyDesk/Exploration/Domain/ManualExplorationSimulationDomainLogic.mlua`
- `RootDesk/MyDesk/Exploration/Auto/Policy/AutoExplorationDecisionLogic.mlua`
- `RootDesk/MyDesk/Exploration/Auto/Domain/AutoExplorationPathfindingLogic.mlua`
- `RootDesk/MyDesk/Exploration/Domain/ManualExplorationCommandDomainLogic.mlua`
- `RootDesk/MyDesk/Exploration/Domain/ManualExplorationEnvironmentDomainLogic.mlua`

## 5. Review Requirements
1. Detail the exact root cause of `EDGE_NOT_ALLOWED` in `SupportAdvanceNpcPartyStep`.
2. Provide a robust resolution for NPC path step translation (`decision.nodeId` -> adjacent edge step `nextNodeId`).
3. Explain why the game lagged and provide concrete optimizations/safeguards so manual exploration simulation runs smoothly.
4. Provide concrete code diffs for `ManualExplorationSimulationDomainLogic.mlua` (and any related files) for immediate application.
