-- Isolated tables only. Run in Maker server_main or boss_retreat_regression.py.
local function fixture()
    local p = {partyId="P",state="ACTIVE",nodeId="B",lastNodeId="A",visited={},discoveredNodeTypes={}}
    local r = {graph={bossNodeId="B",adjacency={},edgeOrder={}},environment={closedEdges={}},parties={P=p},partyOrder={"P"}}
    local function edge(a,b)
        r.graph.adjacency[a]=r.graph.adjacency[a] or {}
        r.graph.adjacency[b]=r.graph.adjacency[b] or {}
        table.insert(r.graph.adjacency[a],b);table.insert(r.graph.adjacency[b],a)
        table.insert(r.graph.edgeOrder,{edgeId=a..b,fromNodeId=a,toNodeId=b})
    end
    edge("B","A");edge("B","C");edge("A","X");edge("C","Y");edge("X","Z");edge("Y","W")
    return r,p
end
local function occupy(r,id,node,state,alliance)
    r.parties[id]={partyId=id,nodeId=node,state=state or "ACTIVE",allianceId=alliance or ""}
    table.insert(r.partyOrder,id)
end
local count=0
local function check(name,r,p,expected,blocked)
    local result=_AutoExplorationPathfindingLogic:ChooseVacantRetreatNeighbor(r,p,"B",p.lastNodeId or "","")
    assert(result.nodeId==expected and result.blocked==blocked,name.." got="..tostring(result.nodeId))
    count=count+1;log("ORDINARY_RETREAT_CHECK PASS "..name.." to="..result.nodeId)
end
local r,p=fixture();check("previous_safe",r,p,"A",false)
occupy(r,"R","A");check("previous_occupied",r,p,"C",false)
occupy(r,"S","C");check("surrounded_two_hops",r,p,"X",false)
occupy(r,"T","X");check("second_destination_occupied",r,p,"Y",false)
occupy(r,"U","Y");check("all_destinations_occupied",r,p,"B",true)
r,p=fixture();r.environment.closedEdges.AX=true;check("previous_dead_end",r,p,"C",false)
r,p=fixture();r.environment.closedEdges.CY=true;occupy(r,"R","A")
check("adjacent_trap_two_hops",r,p,"X",false)
r,p=fixture();r.environment.closedEdges.BA=true;check("closed_origin_edge",r,p,"C",false)
r,p=fixture();p.allianceId="G";occupy(r,"R","A","ACTIVE","G")
check("allied_occupancy",r,p,"C",false)
r,p=fixture();occupy(r,"R","A","RETIRED");check("inactive_does_not_block",r,p,"A",false)
r,p=fixture();p.lastNodeId="";check("no_previous_node",r,p,"A",false)
r,p=fixture();r.environment.closedEdges.AX=true;r.environment.closedEdges.CY=true
check("only_dead_ends_best_effort",r,p,"A",false)
r,p=fixture();r.environment.closedEdges.BA=true;r.environment.closedEdges.BC=true
check("closed_all_paths",r,p,"B",true)
r,p=fixture();p.lastNodeId="";occupy(r,"R","X")
check("less_crowded_with_onward_exit",r,p,"C",false)
log("ORDINARY_RETREAT_CHECK COMPLETE count="..tostring(count))
