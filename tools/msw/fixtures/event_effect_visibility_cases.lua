-- Isolated tables only: this fixture never accesses a live player's save.
local run = { elapsedTicks = 10, frozenNodeLayout = {}, frozenEncounterLayout = { elite = { mobTier = "ELITE" } },
 graph = { nodeOrder = {"A","B","C","D","E","F","G"}, adjacency = {
 A={"C","B"}, B={"A","D"}, C={"A","E"}, D={"B","F"}, E={"C"}, F={"D","G"}, G={"F"}},
 edgeOrder={}, presentationNodes={}, presentationEdges={} }, environment = { closedEdges = {} } }
for _, id in ipairs(run.graph.nodeOrder) do
 run.frozenNodeLayout[id] = { nodeId=id, nodeType="EVENT", encounterId="" }
 table.insert(run.graph.presentationNodes, {nodeId=id})
end
for _, pair in ipairs({{"A","B"},{"A","C"},{"B","D"},{"C","E"},{"D","F"},{"F","G"}}) do
 table.insert(run.graph.edgeOrder,{edgeId=pair[1]..":"..pair[2],fromNodeId=pair[1],toNodeId=pair[2]})
end
run.frozenNodeLayout.D.nodeType="MONSTER"; run.frozenNodeLayout.D.encounterId="elite"
run.frozenNodeLayout.E.nodeType="MONSTER"; run.frozenNodeLayout.E.encounterId="elite"
local p={nodeId="A", visited={A=true}, discoveredNodeTypes={A="EVENT"}}
local target=_DungeonEventLogic:RevealNearestElitePath(run,p,"A")
assert(target=="D", "stable nearest elite")
assert(p.eventRevealedNodes.A and p.eventRevealedNodes.B and p.eventRevealedNodes.D)
assert(not p.eventRevealedNodes.C and not p.eventRevealedNodes.E and not p.visited.B)
local types=_PlayerRunStateClientProjectionSupportLogic:ProjectClientDiscoveredNodeTypes(p)
assert(types.D=="MONSTER" and types.E==nil)
local projected=_PlayerRunStateClientProjectionSupportLogic:BuildClientGraphProjection(run,p).graph
assert(projected.nodeLayout.D.nodeType=="MONSTER" and projected.nodeLayout.F.nodeType=="UNKNOWN")
assert(projected.nodeLayout.G==nil, "outside disclosure")
local nearby={nodeId="A",visited={A=true}}
_DungeonEventLogic:RevealNearby(run,nearby,"A",1)
assert(nearby.eventRevealedNodes.B and nearby.eventRevealedNodes.C and not nearby.eventRevealedNodes.D)
_DungeonEventLogic:RevealAll(run,nearby)
assert(nearby.eventRevealedNodes.G and not nearby.visited.G)
local restored=_HttpService:JSONDecode(_HttpService:JSONEncode(p))
assert(_PlayerRunStateClientProjectionSupportLogic:ProjectClientDiscoveredNodeTypes(restored).D=="MONSTER")
log("DE-EVENT-VERIFY REVEAL_PASS nearest=D radius=1 full=true visitedUntouched=true")
local activity={nodeId="A"}; local result={}
_DungeonEventLogic:ApplyCanonicalOperation(run,p,activity,{op="RUN_MODIFIER",damage_done_rate=.12,healing_done_rate=.12,duration_ticks=50},result,"test")
_DungeonEventLogic:ApplyCanonicalOperation(run,p,activity,{op="TIMED_COMBAT_STATUS",status="MANA_SEAL",duration_ticks=50},result,"test")
_DungeonEventLogic:ApplyCanonicalOperation(run,p,activity,{op="TIMED_COMBAT_STATUS",status="WEAKEN",magnitude_bp=1500,duration_ticks=50},result,"test")
_DungeonEventLogic:ApplyCanonicalOperation(run,p,activity,{op="ENVIRONMENT_DAMAGE_IMMUNITY",theme="volcano",duration_ticks=50},result,"test")
_DungeonEventLogic:ApplyCanonicalOperation(run,p,activity,{op="GRANT_FARM_PROFILE_RATE",value=1.5,duration_ticks=50},result,"test")
assert(not result.failureCode)
run.elapsedTicks=59
_ExplorationResourceDeltaDomainLogic:ExpireEventEffects(run,p)
assert(_ExplorationResourceDeltaDomainLogic:GetEventEffectBp(p,"TEMP_DAMAGE_DONE")==1200)
assert(_ExplorationResourceDeltaDomainLogic:GetEventEffectBp(p,"FARM_RATE")==15000)
local statuses=_HeadlessCombatUnitTargetLogic:BuildEventCombatStatuses({eventCombatStatuses=_ExplorationResourceDeltaDomainLogic:BuildEventCombatStatuses(p)})
assert(statuses.MANA_SEAL and statuses.WEAKEN.magnitudeBp==1500)
assert(statuses.MANA_SEAL.expireTick==math.ceil(_ExplorationRuleCatalogLogic:GetInteger("SHARED_BOSS_MS_PER_DUNGEON_TICK")/_CombatRuntimeCatalogLogic:GetInteger("STEP_MS")))
local u={statuses=statuses, alive=true, id="TEST"}
assert(_HeadlessCombatDamageResolutionLogic:GetTemporaryStatusValueBp(u,"TEMP_DAMAGE_DONE","PHYSICAL")==1200)
assert(_HeadlessCombatDamageResolutionLogic:GetTemporaryStatusValueBp(u,"TEMP_DAMAGE_DONE","MAGICAL")==1200)
local expiry=statuses.MANA_SEAL.expireTick
u.statuses.STUN={id="STUN",expireTick=expiry,tickInterval=0,nextTick=expiry,amount=0}
_HeadlessCombatEffectLogic:TickStatuses({u},{},expiry-1,{})
assert(u.statuses.MANA_SEAL~=nil and u.statuses.STUN~=nil)
_HeadlessCombatEffectLogic:TickStatuses({u},{},expiry,{})
assert(u.statuses.MANA_SEAL~=nil and u.statuses.WEAKEN~=nil and u.statuses.STUN==nil)
_HeadlessCombatEffectLogic:TickStatuses({u},{},expiry*4,{})
assert(u.statuses.MANA_SEAL~=nil and u.statuses.WEAKEN~=nil)
run.elapsedTicks=60
_ExplorationResourceDeltaDomainLogic:ExpireEventEffects(run,p)
assert(_ExplorationResourceDeltaDomainLogic:GetEventEffectBp(p,"TEMP_DAMAGE_DONE")==0)
assert(#_ExplorationResourceDeltaDomainLogic:BuildEventCombatStatuses(p)==0)
assert(_ExplorationResourceDeltaDomainLogic:GetEventEffectBp(p,"FARM_RATE")==0)
assert(u.statuses.MANA_SEAL~=nil, "dungeon expiry must not change the existing battle")
local nextBattle=_HeadlessCombatUnitTargetLogic:BuildEventCombatStatuses({eventCombatStatuses=_ExplorationResourceDeltaDomainLogic:BuildEventCombatStatuses(p)})
assert(next(nextBattle)==nil, "expired event cannot carry into the next battle")
p.supply=20; p.maxSupply=100
_DungeonEventLogic:ApplyCanonicalOperation(run,p,activity,{op="SUPPLY_FLAT",value=50},result,"camp")
assert(p.supply==70 and not p.canyonPostCombatSupplyExemptions)
log("DE-EVENT-VERIFY EFFECT_PASS active49=true expired50=true battlePinned=true nextBattleEmpty=true physicalMagic=true campSupply=70")
