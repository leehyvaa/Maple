-- Small frozen graph covering public geometry, hidden seats and live RANDOM/erosion changes.
_AsyncSnapshotLogic={CopyValue=function(_,value) return _MasterDataValueLogic:CopyValue(value) end}
_ManualExplorationNodeFunctionLedgerSupportLogic={IsArrivalReady=function(manualSelf,manual,party,nodeId,altarReady)
    -- Function seats only (START/BOSS have none), all sharing the fixture's one ready tick.
    local node=manual.frozenNodeLayout[nodeId]
    if node==nil or node.nodeType=='START' or node.nodeType=='BOSS' then return false end
    return (manual.elapsedTicks or 0)>=(manual.readyTick or 0)
end}
_HiddenBossAltarDomainLogic={OfferingState=function() return {flowerEnabled=false,crystalEnabled=false} end}
-- Danger skulls have their own regression; graph caching is checked here with no reads.
_ExplorationDangerSensePolicyLogic={BuildAdjacentDangerReads=function() return {tier='NONE',reads={}} end}
function projectionInput()
    local run={playerPartyId='P01',elapsedTicks=0,readyTick=0,
        parties={P01={partyId='P01',nodeId='N1',state='ACTIVE',visited={N1=true},discoveredNodeTypes={N2='RANDOM'}},
                 P02={partyId='P02',nodeId='N2',state='ACTIVE'}},
        graph={schemaVersion=1,graphId='test-graph',nodeCount=5,bossNodeId='N4',hiddenBossNodeId='N5',
            nodeOrder={'N1','N2','N3','N4','N5'},
            adjacency={N1={'N2'},N2={'N1','N3'},N3={'N2','N4'},N4={'N3','N5'},N5={'N4'}},
            edgeOrder={},presentationNodes={},presentationEdges={}},
        frozenNodeLayout={},environment={}}
    local kinds={'START','RANDOM','FARMING','BOSS','MONSTER'}
    for i=1,5 do
        local id='N'..i
        run.frozenNodeLayout[id]={nodeId=id,nodeType=kinds[i],resourceSiteKind=i==3 and 'ORE' or 'NONE',
            x=i*80,y=i%2*32,presentationOrder=i,presentationKey='node.'..id,seed=111+i}
        run.graph.presentationNodes[i]={nodeId=id,presentationOrder=i,presentationKey='node.'..id}
        if i<5 then
            local edge={edgeId='E'..i,fromNodeId=id,toNodeId='N'..(i+1),risk=i,
                labels={public='road',seed='hidden'},seed=999,ownerProfileCode='private-owner'}
            run.graph.edgeOrder[i]=edge
            run.graph.presentationEdges[i]={edgeId=edge.edgeId,fromNodeId=id,toNodeId=edge.toNodeId,
                presentationOrder=i,presentationKey='edge.'..i}
        end
    end
    return run
end
-- Each step deliberately preserves the outer run version: cache correctness cannot rely on it.
projectionChanges={
    {'initial',function() end},
    {'unchanged_copy',function(run) end},
    {'event_reveal',function(run) run.parties.P01.eventRevealedNodes={N3=true} end},
    {'random_visited',function(run) run.parties.P01.visited.N2=true end},
    {'random_cooldown',function(run) run.readyTick=20 end},
    {'random_ready',function(run) run.elapsedTicks=20 end},
    {'move_own_random',function(run)
        run.parties.P01.nodeId='N2'
        run.randomNodeReveals={N2={partyId='P01',kind='FARMING',resourceSiteKind='SEALED_CHEST',resolving=true}}
    end},
    {'other_random_roll',function(run) run.randomNodeReveals.N2.partyId='P02' end},
    {'roll_expired',function(run) run.randomNodeReveals.N2.resolving=false end},
    {'eroded_random',function(run) run.environment.erodedNodes={N2={tick=1}} end},
    {'boss_gate',function(run) run.environment.invasionActive=true;run.parties.P01.eventRevealedNodes.N4=true end},
    {'geometry',function(run) run.frozenNodeLayout.N3.x=321;run.frozenNodeLayout.N3.presentationKey='changed' end},
    {'node_removed',function(run) run.frozenNodeLayout.N3=nil end},
    {'edge_nested_public',function(run) run.graph.edgeOrder[1].labels.public='bridge' end},
    {'edge_private',function(run) run.graph.edgeOrder[1].labels.snapshot='hidden-new' end},
    {'presentation_order',function(run) run.graph.presentationNodes[1].presentationOrder=99 end},
    {'presentation_edge',function(run) run.graph.presentationEdges[1].presentationKey='changed-edge' end},
    {'adjacency',function(run) run.graph.adjacency.N1={'N5'} end},
    {'node_order',function(run) run.graph.nodeOrder={'N5','N4','N3','N2','N1'} end},
    {'graph_metadata',function(run) run.graph.graphId='replaced';run.graph.nodeCount=6;run.graph.schemaVersion=2 end},
    {'knowledge_removed',function(run)
        run.parties.P01.nodeId='N1';run.parties.P01.visited={};run.parties.P01.eventRevealedNodes={}
    end},
    {'no_player',function(run) run.parties.P01=nil end}
}
