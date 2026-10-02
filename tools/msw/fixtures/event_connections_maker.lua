-- Maker-only integration: isolated runs, real catalogs, actual consumers; no player save writes.
log("DE-EVENT-ALL BEGIN")
local snapshots=_HeadlessCombatLogic:BuildReadinessSnapshots()
local graph=_DungeonCatalogLogic:GetGraphForPartyCount(1)
local built=_ManualExplorationRunDomainLogic:SupportBuildRunParties(7913,snapshots,{},graph.startOrder,1)
assert(built.ok)
log("DE-EVENT-ALL PARTIES_READY")
local baseline=_ManualExplorationRunDomainLogic:BuildInitialRunState({seed=7913,graph=graph,partyCount=1,built=built.built,
 graphSchemaVersion=_ExplorationRunVersionLogic.GraphSchemaVersion,runRuleVersion=_ExplorationRunVersionLogic.RunRuleVersion,
 runRulesVersion=_ExplorationRunVersionLogic.RunRulesVersion})
log("DE-EVENT-ALL STATE_READY")
baseline.frozenNodeLayout={}
for _, id in ipairs(graph.nodeOrder) do baseline.frozenNodeLayout[id]=_DungeonCatalogLogic:GetNode(id) end
baseline.frozenEncounterLayout=_AsyncSnapshotLogic:CopyValue(_DungeonCatalogLogic.EncountersById)
baseline.frozenDungeonDefinition=_DungeonCatalogLogic:GetDungeon("DUN_LOW_FOREST")
log("DE-EVENT-ALL BASELINE_READY")
local pid=baseline.playerPartyId
local function fresh()
 local run={}
 for key,value in pairs(baseline) do run[key]=value end
 run.parties={[pid]=_AsyncSnapshotLogic:CopyValue(baseline.parties[pid])};run.partyOrder={pid}
 run.environment=_AsyncSnapshotLogic:CopyValue(baseline.environment)
 run.nodeStates={schemaVersion=3};run.resourceStages={schemaVersion=1};run.traces={schemaVersion=1}
 run.eventHistory={schemaVersion=2,rows={}};run.intelEvents={schemaVersion=1,nextSequence=1,rows={}}
 run.decisionTrace={};run.alliances={schemaVersion=1}
 local p=run.parties[pid]
 p.supply=100;p.maxSupply=100;p.trace=0;p.actionGauge=0
 p.recoveredResources={schemaVersion=2,low_ore=500,high_ore=500,rare_resource=500}
 return run,p
end
local dataset=_DataService:GetTable("EventChoiceData")
local checked=0
for row=1,dataset:GetRowCount() do
 for _, phase in ipairs({"costJson","successJson","failureJson","majorFailureJson"}) do
  local ops=_HttpService:JSONDecode(dataset:GetCell(row,phase))
  if #ops>0 then
   local run,p=fresh()
   local activity={nodeId=p.nodeId,eventId=dataset:GetCell(row,"eventId"),activityToken="event-integration:"..tostring(row)..":"..phase}
   local result={}
   local applied=_DungeonEventLogic:ApplyCanonicalOperations(run,p,activity,ops,result,"event-integration:"..tostring(row)..":"..phase)
   assert(applied.ok,"canonical operation failed "..dataset:GetCell(row,"choiceId")..":"..phase..":"..tostring(applied.code))
   checked=checked+1
   if checked % 10 == 0 then log("DE-EVENT-ALL PHASE_PROGRESS count="..tostring(checked)) end
  end
 end
end
log("DE-EVENT-ALL PHASES_PASS count="..tostring(checked).." choices="..tostring(dataset:GetRowCount()))
do
 local run,p=fresh()
 local result={}
 _DungeonEventLogic:ApplyCanonicalOperation(run,p,{nodeId=p.nodeId},{op="ROLL_EQUIPMENT_DROP_KEEP_HIGHEST",rolls=3},result,"vault")
 local wrapped={manual=run,seed=run.seed,dungeonId="DUN_LOW_FOREST",dungeonGrade="LOWER"}
 run.carriedItemRuleVersion="manual-carried-items-v1"
 local materialized=_ManualProgressionCargoSupportLogic:MaterializePendingRewards(wrapped,p,"event-vault-test")
 assert(materialized.ok and materialized.added==1,"best-of did not add exactly one equipment")
 assert(p.pendingBestEquipmentRolls==nil)
 local again=_ManualProgressionCargoSupportLogic:MaterializePendingRewards(wrapped,p,"event-vault-test")
 assert(again.ok and again.added==0)
 log("DE-EVENT-ALL VAULT_PASS added=1 retryAdded=0")
end
do
 local run,p=fresh()
 run.parties={[pid]=p};run.partyOrder={pid}
 _DungeonEventLogic:ApplyCanonicalOperation(run,p,{nodeId=p.nodeId},{op="MOVE_ALONG_SELECTED_PATH",edge_count=3},{},"ice")
 local before=run.elapsedTicks
 local target=_ExplorationRunQueryLogic:BuildAvailableMoves(run,p.nodeId)[1]
 local result=_ManualExplorationLogic:ApplyCommand(run,pid,"MOVE_PARTY",target)
 assert(result.ok,"free move failed "..tostring(result.code))
 p=run.parties[pid]
 assert(p.nodeId==target and p.freeMoveCredits==2 and p.supply==100 and run.elapsedTicks==before,"free move charged resources or time")
 local invalid=_ManualExplorationLogic:ApplyCommand(run,pid,"MOVE_PARTY","INVALID_NODE")
 assert(not invalid.ok and run.parties[pid].freeMoveCredits==2)
 log("DE-EVENT-ALL MOVE_PASS remaining=2 supply=100 ticksUnchanged=true invalidNoConsume=true")
end
for _, kind in ipairs({"MONSTER","ELITE"}) do
 local run,p=fresh()
 local operation={op=kind=="ELITE" and "START_ELITE_ENCOUNTER" or "START_MONSTER_ENCOUNTER",ambush_side="MONSTER"}
 if kind=="MONSTER" then operation.pool_id="pool_forest_low_normal_a" end
 local choice={choiceId="test",difficulty="NONE",cost={},success={operation}}
 p.pendingActivity={kind="EVENT",eventId="evt_abandoned_cart",nodeId=p.nodeId,choice=choice,choices={choice}}
 local resolved=_ManualExplorationActivityDomainLogic:ResolveEventActivity(run,p,"CHOICE_1")
 assert(resolved.ok and resolved.stopReason=="REPLAY")
 local encounter=_PlayerRunStateSupportLogic:SupportBuildManualCombatEncounter({run={manual=run,seed=run.seed,dungeonId="DUN_LOW_FOREST"}},resolved,p,_ExplorationRunQueryLogic:GetNodeForRun(run,p.nodeId),100)
 assert(encounter.failureCode==nil and encounter.kind==(kind=="ELITE" and "ELITE" or "NORMAL"))
 if kind=="MONSTER" then assert(encounter.eventPoolId=="pool_forest_low_normal_a") end
 local units=_HeadlessCombatLogic:BuildUnits(p.snapshots,encounter)
 assert(units~=nil)
 local monsters=0
 for _, unit in ipairs(units) do if unit.team=="MONSTER" then monsters=monsters+1;assert(unit.modifiers.firstStrikeDamageBp>0) end end
 assert(monsters>0)
 log("DE-EVENT-ALL COMBAT_PASS kind="..kind.." monsters="..tostring(monsters).." ambushLinked=true")
end
log("DE-EVENT-ALL COMPLETE")
