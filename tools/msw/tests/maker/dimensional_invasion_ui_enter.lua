-- Maker client: isolated presentation DTO, then the real registered navigation route.
-- Execute dimensional_invasion_ui_verify.lua only after RESUME_MANUAL TRANSITION_DONE.
local view=_ManualExplorationUILogic
assert(view.SessionActive~=true,'AN_ACTIVE_MANUAL_SESSION_MUST_NOT_BE_REPLACED')
view._T.invasionUiPrevious={run=view.Run,manual=view.Manual,sessionActive=view.SessionActive,
    requestPhase=view.RequestPhase,selectedDungeonId=view.SelectedDungeonId}
local party={partyId='P',state='ACTIVE',nodeId='C',supply=100,maxSupply=100,mobility=10,hpPercent=100,
    trace=0,actionGauge=100,snapshots={},visited={C=true},discoveredNodeTypes={C='BOSS_GATE',R='PORT'},
    pendingActivity={kind='NONE'},pendingEncounter={kind='NONE'},recoveredResources={},recoveredItems={rows={}}}
local edge={edgeId='E',fromNodeId='C',toNodeId='R'}
local manual={runId='invasion-ui-detached',state='ACTIVE',turn=1,elapsedTicks=1,playerPartyId='P',
    parties={P=party},partyOrder={'P'},nodeStates={},traces={},
    graph={bossNodeId='C',nodeOrder={'C','R'},activeNodes={C=true,R=true},adjacency={C={'R'},R={'C'}},
        edgeOrder={edge},presentationEdges={edge},presentationNodes={{nodeId='C'},{nodeId='R'}},
        nodeLayout={C={nodeId='C',x=0,y=0,nodeType='BOSS_GATE'},R={nodeId='R',x=280,y=0,nodeType='PORT'}}},
    environment={invasionActive=true,invasionStartTick=1,centralGateOpen=true,bossDefeated=false,
        erodedNodes={},erosionRevision=0,portClockVersion=2,portOpenTick=360,portsUsed={},
        closureClockVersion=2,collapseTick=10000,closedEdges={},bossHealth={hpPercent=100,defeated=false}}}
view.Run={runId=manual.runId,state='ACTIVE_WAITING_INPUT',dungeonId='DUN_LOW_FOREST',manual=manual}
view.Manual=manual
view.SelectedDungeonId='DUN_LOW_FOREST'
view.SessionActive=true
view.RequestPhase='IDLE'
_UIScreenStateLogic:Navigate('RESUME_MANUAL','')
