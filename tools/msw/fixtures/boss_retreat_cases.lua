-- Run in Maker server_main or through boss_retreat_regression.py; uses isolated tables only.

local function fixture()
 local p = {partyId="P",state="ACTIVE",nodeId="B",lastNodeId="A",visited={},discoveredNodeTypes={}}
 local r = {graph={bossNodeId="B",adjacency={},edgeOrder={}},environment={closedEdges={}},parties={P=p},partyOrder={"P"}}
 local function edge(a,b)
  r.graph.adjacency[a]=r.graph.adjacency[a] or {}
  r.graph.adjacency[b]=r.graph.adjacency[b] or {}
  table.insert(r.graph.adjacency[a],b); table.insert(r.graph.adjacency[b],a)
  table.insert(r.graph.edgeOrder,{edgeId=a..b,fromNodeId=a,toNodeId=b})
 end
 edge("B","A");edge("B","C");edge("A","X");edge("C","Y");edge("X","Z")
 return r,p
end
local count=0
local function check(name,r,p,expected,blocked,kind)
 local result=_ExplorationCombatDefeatDomainLogic:ChooseDefeatPushback(r,p,kind or "BOSS")
 if result.nodeId ~= expected or result.blocked ~= blocked then error(name.." got="..tostring(result.nodeId).." blocked="..tostring(result.blocked)) end
 count=count+1;log("BOSS_RETREAT_CHECK PASS "..name.." to="..result.nodeId)
end
local function other(r,id,node,state,alliance)
 r.parties[id]={partyId=id,nodeId=node,state=state or "ACTIVE",allianceId=alliance or ""}
 table.insert(r.partyOrder,id)
end
local r,p=fixture();check("two_hops",r,p,"X",false)
other(r,"R","Z");check("avoid_adjacent_ambusher",r,p,"Y",false)
check("hidden_boss",r,p,"Y",false,"HIDDEN_BOSS")
check("dimensional_boss",r,p,"Y",false,"DIMENSIONAL_BOSS")
check("ordinary_monster_unchanged",r,p,"A",false,"MONSTER")
check("rival_unchanged",r,p,"A",false,"RIVAL")
r,p=fixture();other(r,"R","X");check("occupied_destination",r,p,"Y",false)
r,p=fixture();other(r,"R","A");check("occupied_intermediate",r,p,"Y",false)
r,p=fixture();r.environment.closedEdges.AX=true;check("closed_second_edge",r,p,"Y",false)
r.environment.closedEdges.CY=true;check("one_hop_fallback",r,p,"A",false)
other(r,"R","C");check("fallback_vacancy",r,p,"A",false)
other(r,"S","A");check("no_exit",r,p,"B",true)
r,p=fixture();other(r,"R","Z","RETIRED");check("ignore_inactive",r,p,"X",false)
r,p=fixture();p.allianceId="G";other(r,"R","X","ACTIVE","G");check("avoid_allied_occupant",r,p,"Y",false)
r,p=fixture();p.visited.Y=true;check("familiar_tie",r,p,"Y",false)
r,p=fixture();table.insert(r.graph.adjacency.B,"X");table.insert(r.graph.adjacency.X,"B");table.insert(r.graph.edgeOrder,{edgeId="BX",fromNodeId="B",toNodeId="X"});check("triangle_shortest_distance",r,p,"Y",false)
log("BOSS_RETREAT_CHECK COMPLETE count="..tostring(count))
