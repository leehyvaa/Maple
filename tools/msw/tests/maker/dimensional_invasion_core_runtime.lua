
-- Maker server_main. Detached fixtures only; wait for TEST_CORE_PASS.
local invasion=_DimensionalInvasionDomainLogic
local p={partyId='P',state='ACTIVE',nodeId='A',pendingActivity={kind='NONE'},recoveredResources={schemaVersion=2,low_ore=50,dimension_crystal_fragment=20},
 snapshots={},resourceScore=100,retainedRewardBp=10000,actionGauge=0,mobility=6,commandIndex=0}
local run={runId='invasion-core',seed=1,dungeonId='DUN_LOW_FOREST',dungeonGrade='LOWER',turn=1,elapsedTicks=1,state='ACTIVE',
 playerPartyId='P',parties={P=p},partyOrder={'P'},nodeStates={},resourceStages={},graph={nodeOrder={'A','B','C'},adjacency={A={'B'},B={'A','C'},C={'B'}}},
 frozenNodeLayout={A={nodeId='A',nodeType='REST',resourceSiteKind='NONE',x=0,y=0},B={nodeId='B',nodeType='FARMING',resourceSiteKind='MINE',x=1,y=0},C={nodeId='C',nodeType='BOSS',resourceSiteKind='NONE',x=2,y=0}},
 environment={invasionActive=true,invasionNextSpreadTick=41,collapseTick=10000,closureClockVersion=2,portsUsed={},dimensionalBoss={active=true,defeated=false,nodeId='A',hp=100,maxHp=100}}}
assert(invasion:ErodeNode(run,'A',1),'ERODE_A')
run.elapsedTicks=40;invasion:Advance(run);assert(not invasion:IsEroded(run,'B'),'SPREAD_EARLY')
run.elapsedTicks=41;invasion:Advance(run);assert(invasion:IsEroded(run,'B'),'SPREAD_NEIGHBOR')
assert(not invasion:IsEroded(run,'C'),'SPREAD_SINGLE_HOP')
_ManualExplorationBossDomainLogic:ResolveDimensionalBossBattle(run,p,true)
_ManualExplorationBossDomainLogic:ResolveDimensionalBossBattle(run,p,true)
assert(p.recoveredResources.dimension_crystal==1,'CRYSTAL_ONCE')
run.elapsedTicks=81;invasion:Advance(run);assert(invasion:IsEroded(run,'C'),'DEAD_BOSS_SPREAD')
local node=_ExplorationRunQueryLogic:GetNodeForRun(run,'A')
assert(node.nodeType=='MONSTER' and run.frozenNodeLayout.A.nodeType=='REST','FROZEN_OVERLAY')
for _,command in ipairs({'EMERGENCY_ESCAPE','OPEN_REST_PORTS','USE_CENTRAL_GATE'}) do
 local result=_ManualExplorationCommandDomainLogic:ExecuteApplyCommandAction(run,p,command,'',100,'C')
 assert(not result.ok,'ESCAPE_BLOCK_'..command)
end
log('[VRF] DE-INVASION TEST_SPREAD_PASS interval=40 bossDead=true crystalOnce=1 escapeBlocked=3')
p.state='ROUTED';invasion:ApplyFailureLoss(run,p)
assert(p.invasionCargoLost and p.retainedRewardBp==0,'FAILURE_LOSS')
p.recoveredItems={schemaVersion=1,rows={{kind='EQUIPMENT',templateId='fixture-equipment',quantity=1},{kind='CONSUMABLE',templateId='fixture-consumable',quantity=2}}}
run.carriedItemRuleVersion='manual-carried-items-v1'
local wrapper={runId='invasion-cargo',seed=1,winner='DEFEAT',dungeonGrade='LOWER',manual=run}
local cargo=_SettlementLogic:BuildRewardCargo(wrapper)
assert(cargo.retainedBp==0 and cargo.gold==0 and #(cargo.items or {})==0,'FULL_CARGO_LOSS')
for key,quantity in pairs(cargo.walletRewards) do if key~='schemaVersion' then assert(quantity==0,'WALLET_LOSS_'..key) end end
local data={schemaVersion=1,dataVersion=1,wallet={dimension_crystal_fragment=99,dimension_crystal=0},appliedOps={schemaVersion=1}}
assert(not _PlayerResourceSupportLogic:SupportExchangeDimensionFragments(data,'too-few').ok,'EXCHANGE_99')
data.wallet.dimension_crystal_fragment=200
local exchanged=_PlayerResourceSupportLogic:SupportExchangeDimensionFragments(data,'once')
assert(exchanged.ok and exchanged.mutated,'EXCHANGE_OK')
local retry=_PlayerResourceSupportLogic:SupportExchangeDimensionFragments(data,'once')
assert(retry.ok and not retry.mutated and data.wallet.dimension_crystal_fragment==100 and data.wallet.dimension_crystal==1,'EXCHANGE_RETRY')
log('DE-INVASION TEST_CARGO_PASS allLoot=0 exchange=100:1 retry=true')
local function occupied()
 local party={partyId='P',state='ACTIVE',nodeId='NE',pendingActivity={kind='NONE'},actionGauge=0,mobility=6,commandIndex=0}
 local fixture={runId='occupied',seed=93,dungeonId='DUN_LOW_FOREST',dungeonGrade='LOWER',turn=1,elapsedTicks=7,state='ACTIVE',
 playerPartyId='P',parties={P=party},partyOrder={'P'},nodeStates={},environment={testForceInvasion=true,collapseTick=10000,closureClockVersion=2},
 graph={nodeOrder={'NW','NE','SW','SE'},adjacency={}},
 frozenNodeLayout={NW={nodeId='NW',nodeType='NORMAL',x=0,y=0},NE={nodeId='NE',nodeType='NORMAL',x=4,y=0},SW={nodeId='SW',nodeType='NORMAL',x=0,y=4},SE={nodeId='SE',nodeType='NORMAL',x=4,y=4}}}
 return fixture,party
end
local waiting,party=occupied()
local prepared=_ManualExplorationRunDomainLogic:PrepareActionGauge(waiting,party)
assert(prepared.interrupted and not prepared.ready and waiting.elapsedTicks==8 and waiting.stopReason=='REPLAY','GAUGE_INTERRUPT')
assert(party.nodeId=='NE' and party.commandIndex==0 and party.pendingNodeBattle.encounterKind=='DIMENSIONAL_BOSS','BATTLE_PRESERVED')
local scheduled=occupied()
assert(_ManualExplorationSimulationDomainLogic:SelectNextSimulationActor(scheduled,100)==nil and scheduled.elapsedTicks==8 and scheduled.stopReason=='REPLAY','SCHEDULER_INTERRUPT')
log('[VRF] DE-INVASION TEST_CORE_PASS spread=40 bossDeathContinues=true allLoot=0 exchange=100:1 gaugeInterrupt=true schedulerInterrupt=true')
