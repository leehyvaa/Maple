-- Maker server_main. Detached run and summary tables only; no player mutations.
local summary={schemaVersion=4,sourceKind='MONSTER',sourceActionId='review-battle',runId='review-run',version=1,
 rows={{kind='RESOURCE_ITEM',resourceId='dimension_crystal_fragment',quantity=15},
       {kind='RESOURCE_ITEM',resourceId='dimension_crystal',quantity=1}}}
local roundTrip=_HttpService:JSONDecode(_HttpService:JSONEncode(summary))
assert(_ManualRewardSummaryDomainLogic:ValidateSummaryContract(roundTrip).ok,'INVASION_V4_ROUND_TRIP')
local party={partyId='P',bossContributionBp=0}
local environment={dimensionalBossDefeated=true,dimensionalBoss={defeatedByPartyId='P'}}
local wrapper={dungeonGrade='LOWER',manual={environment=environment}}
local grade=_ResourceEconomyCatalogLogic:GetSettlementGrade('LOWER')
assert(_SettlementLogic:ComputeCargoExperience(wrapper,{},party)==grade.bossExpDimensional,'INVADER_KILL_XP')
environment.dimensionalBoss.defeatedByPartyId='R'
assert(_SettlementLogic:ComputeCargoExperience(wrapper,{},party)==0,'RIVAL_KILL_XP')
party.bossContributionBp=10000;environment.bossDefeated=true
assert(_SettlementLogic:ComputeCargoExperience(wrapper,{},party)==grade.bossExpStandard,'STANDARD_XP_PRESERVED')
local p={partyId='P',nodeId='A',state='ACTIVE',snapshots={},actionGauge=0,mobility=6,
 pendingActivity={kind='MINING',claimToken='mining-claim'},
 pendingNodeBattle={nodeId='A',encounterKind='MONSTER',eroded=true,repeatRewardBp=10000,battleKey='review-1'},
 rewardEligibleMonsterKills=0,lastBattleMonsterDefeated=3}
local run={runId='review-node',seed=1,turn=1,elapsedTicks=1,playerPartyId='P',parties={P=p},partyOrder={'P'},
 nodeStates={},resourceStages={},graph={nodeOrder={'A','B'},adjacency={A={'B'},B={'A'}}},
 frozenNodeLayout={A={nodeId='A',nodeType='FARMING',resourceSiteKind='MINE'},B={nodeId='B',nodeType='REST'}},
 environment={invasionActive=true,collapseTick=10000,portsUsed={}}}
assert(_DimensionalInvasionDomainLogic:ErodeNode(run,'A',1),'EROSION')
assert(p.pendingActivity.kind=='NONE' and p.pendingNodeBattle.battleKey=='review-1','EROSION_PRESERVES_COMBAT')
assert(_ManualExplorationNodeDomainLogic:ResolveNodeBattle(run,p,true).ok,'INVASION_CLEAR')
assert(p.rewardEligibleMonsterKills==0 and p.monsterRewardLedger==nil,'NO_NORMAL_GEAR_ROLL')
assert(_ManualExplorationPartyDomainLogic:ApplyForcedRoutExit(run,p,'FORCED_ROUT',3000,'').ok,'FORCED_ROUT')
assert(p.nodeId=='A' and p.invasionCargoLost and p.retainedRewardBp==0,'FAILURE_NODE_LOSS')
log('DE-INVASION REVIEW_RUNTIME_PASS summaryV4=true killerXp=true rivalXp=false ordinaryGear=false erosionPreservesCombat=true routedCargo=0')
