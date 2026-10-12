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
-- policy nil = a run frozen before MANUAL_DEFEAT_PUSHBACK_HOPS (ordinary losses keep the one-node rule).
local function check(name,r,p,expected,blocked,kind,policy,via)
 local result=_ExplorationCombatDefeatDomainLogic:ChooseDefeatPushback(r,p,kind or "BOSS",policy)
 if result.nodeId ~= expected or result.blocked ~= blocked then error(name.." got="..tostring(result.nodeId).." blocked="..tostring(result.blocked)) end
 if via ~= nil and (result.viaNodeId or "") ~= via then error(name.." via="..tostring(result.viaNodeId).." expected="..via) end
 count=count+1;log("BOSS_RETREAT_CHECK PASS "..name.." to="..result.nodeId.." via="..tostring(result.viaNodeId or ""))
end
local hops={defeatPushbackHops=2}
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
-- Runs frozen with MANUAL_DEFEAT_PUSHBACK_HOPS=2: ordinary losses retreat two nodes like a boss loss.
r,p=fixture();check("boss_reports_via",r,p,"X",false,"BOSS",hops,"A")
check("monster_two_hops",r,p,"X",false,"MONSTER",hops,"A")
check("rival_two_hops",r,p,"X",false,"RIVAL",hops,"A")
check("legacy_policy_monster_one_hop",r,p,"A",false,"MONSTER",{defeatPushbackHops=1})
other(r,"R","Z");check("monster_avoid_adjacent_ambusher",r,p,"Y",false,"MONSTER",hops,"C")
r,p=fixture();other(r,"R","A");check("monster_occupied_intermediate",r,p,"Y",false,"MONSTER",hops,"C")
r,p=fixture();r.environment.closedEdges.AX=true;r.environment.closedEdges.CY=true
check("monster_one_hop_fallback",r,p,"A",false,"MONSTER",hops,"")
other(r,"R","C");other(r,"S","A");check("monster_no_exit",r,p,"B",true,"MONSTER",hops,"")
r,p=fixture();r.graph.bossNodeId="X";check("monster_never_lands_on_shared_boss",r,p,"Y",false,"MONSTER",hops,"C")
check("boss_kind_may_land_on_other_boss_node",r,p,"X",false,"BOSS",nil,"A")
r,p=fixture();r.graph.bossNodeId="A";check("monster_never_crosses_shared_boss",r,p,"Y",false,"MONSTER",hops,"C")
-- A second crossing B-D-X: the crossed node is the one the squad came from, else the emptier one.
r,p=fixture();table.insert(r.graph.adjacency.B,"D");r.graph.adjacency.D={"B","X"};table.insert(r.graph.adjacency.X,"D")
table.insert(r.graph.edgeOrder,{edgeId="BD",fromNodeId="B",toNodeId="D"});table.insert(r.graph.edgeOrder,{edgeId="DX",fromNodeId="D",toNodeId="X"})
check("via_prefers_came_from",r,p,"X",false,"MONSTER",hops,"A")
r.environment.closedEdges.CY=true;p.lastNodeId="C";p.allianceId="G";other(r,"Q","A","ACTIVE","G")
check("via_prefers_emptier_hop",r,p,"X",false,"MONSTER",hops,"D")
log("BOSS_RETREAT_CHECK COMPLETE count="..tostring(count))
