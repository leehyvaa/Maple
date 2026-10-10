-- Maker server_main. Generated, detached expedition tables; no account or DataStorage writes.
local invasion = _DimensionalInvasionDomainLogic
local shared = _SharedBossEncounterDomainLogic
local function makeRun()
    local snapshots = {}
    for index=1,3 do
        snapshots[index]={characterId='fixture-'..tostring(index),level=10,power=50,maxHp=100,hp=100,
            currentHpBp=10000,attack=20,defense=10,speed=10,
            stats={str=10,agi=10,int=10,vit=10,sense=10,luck=10}}
    end
    local built = _ManualExplorationRunDomainLogic:BuildInitialPartyState({
        partyId='P01', sourceKind='PLAYER', displayName='Invasion regression', startNodeId='C',
        snapshots=snapshots, startingSupply=100, partyMobility=10, gaugeReady=100, percentCap=100, bpFull=10000})
    assert(built.ok, built.code)
    local graph={bossNodeId='C',nodeOrder={'NW','NE','SW','SE','C'},startOrder={'C'},
        adjacency={NW={'C'},NE={'C'},SW={'C'},SE={'C'},C={'NW','NE','SW','SE'}}}
    local r=_ManualExplorationRunDomainLogic:BuildInitialRunState({seed=83,partyCount=1,
        graph=graph,built={parties={P01=built.party},partyOrder={'P01'},userRivalCount=0,generatedRivalCount=0},
        graphSchemaVersion=_ExplorationRunVersionLogic.GraphSchemaVersion,
        runRuleVersion=_ExplorationRunVersionLogic.RunRuleVersion,runRulesVersion=_ExplorationRunVersionLogic.RunRulesVersion})
    r.runId='invasion-native-detached';r.frozenNodeLayout={
        NW={nodeId='NW',x=0,y=0,nodeType='NORMAL'},NE={nodeId='NE',x=4,y=0,nodeType='NORMAL'},
        SW={nodeId='SW',x=0,y=4,nodeType='NORMAL'},SE={nodeId='SE',x=4,y=4,nodeType='NORMAL'},
        C={nodeId='C',x=2,y=2,nodeType='BOSS',encounterId='BOSS'}}
    r.environment.testForceInvasion=true
    return r,built.party
end

local r,p=makeRun()
p.recoveredResources.dimension_crystal_fragment=29
p.retainedReceipt={id='earned',amount=1}
-- Enter at the persisted encounter boundary; combat construction is covered separately.
local bossUnit={id='boss-main',boss=true,team='MONSTER',hp=600,maxHp=600,alive=true,partyThreat={}}
local units={bossUnit}
for _,snapshot in ipairs(p.snapshots) do
    table.insert(units,{id=snapshot.characterId,characterId=snapshot.characterId,team='PARTY',partyId='P01',
        participationId='native-participation',maxHp=100,hp=100,alive=true})
end
local enc={schemaVersion=1,bossInstanceId=shared:InstanceId(r,'MAIN'),bossKind='MAIN',tier='STANDARD',nodeId='C',
    hp=600,maxHp=600,state='ENGAGED',bossUnit=bossUnit,combatSerial=1,slots={'P01','',''},contributionLedger={},
    participantsByParty={P01={active=true,participationId='native-participation',slotId=1}},
    runtime={units=units,cues={},currentTick=1,nextTickToProcess=2,projectiles={},winner=''}}
r.environment.bossEncounters={[enc.bossInstanceId]=enc}
p.bossEngaged=true;p.bossBattleParticipationId='native-participation'
local hp=enc.hp
local changedCharacter=''
for _,unit in ipairs(enc.runtime.units) do
    if unit.team=='PARTY' then unit.hp=math.floor(unit.maxHp/2);changedCharacter=unit.characterId;break end
end
r.elapsedTicks=1
assert(invasion:Advance(r).ok,'MAIN_WITHDRAWAL')
assert(enc.state=='EXPIRED' and enc.hp==hp and enc.settlementReceipt==nil,'NO_FAKE_KILL')
assert(not p.bossEngaged and p.state=='ACTIVE' and p.lastCombatDefeat==nil,'NEUTRAL_END')
assert(p.memberHpBp[changedCharacter]>0 and p.memberHpBp[changedCharacter]<=5000,'PARTICIPANT_HP_COMMITTED')
assert(r.environment.centralGateOpen and not r.environment.bossDefeated,'CENTRAL_GATE')
local endings=0
for _,cue in ipairs(enc.runtime.cues) do
    if cue.type=='END' then endings=endings+1;assert(cue.winner=='CANCELLED' and cue.reason=='INVASION','END_REASON') end
end
assert(endings==1,'END_ONCE')
assert(shared:WithdrawMainBossForInvasion(r).ok,'WITHDRAW_RETRY')
assert(shared:TryJoinFromLegacy(r,p,'MAIN',{}).code=='BOSS_REMOVED_BY_INVASION','REJOIN_REJECTED')
assert(shared:FinalizeDefeat(r,enc.bossInstanceId,'stale').code=='BOSS_REMOVED_BY_INVASION','LATE_REWARD_REJECTED')
assert(_ExplorationRunQueryLogic:GetNodeForRun(r,'C').nodeType=='BOSS_GATE','GATE_PROJECTION')
assert(r.frozenNodeLayout.C.nodeType=='BOSS','FROZEN_LAYOUT')
local exit=_ManualExplorationCommandDomainLogic:ExecuteApplyCommandAction(r,p,'USE_CENTRAL_GATE','',100,'C')
assert(exit.ok and p.state=='FINISHED_CENTRAL_GATE' and p.retainedRewardBp==10000,'CENTRAL_ESCAPE')
assert(p.recoveredResources.dimension_crystal_fragment==29 and p.retainedReceipt.id=='earned','LOOT_PRESERVED')
log('[VRF] DE-INVASION FLOW_WITHDRAWAL_PASS hp=true neutralEnd=true gateEscape=true earnedLoot=true')

local preparing,prepParty=makeRun()
assert(shared:TryJoinFromLegacy(preparing,prepParty,'MAIN',{}).code=='BOSS_PREPARATION_REQUIRED','MAIN_PREPARE')
preparing.preparedCombat={sharedBoss=prepParty.pendingSharedBoss,preview={preparation=true}}
preparing.elapsedTicks=1
assert(invasion:Advance(preparing).ok)
assert(prepParty.pendingSharedBoss==nil and preparing.preparedCombat==nil,'PREPARATION_CANCEL')
local stale=_PlayerRunStateSupportLogic:SupportStartPreparedCombat({version=1,run={manual=preparing}},nil,
    {Failure=function(_,code) return {ok=false,code=code} end},'[1,2,3]','detached-stale')
assert(stale.code=='COMBAT_NOT_PREPARED','STALE_PREPARATION_RECOVERY')

local pending,pendingParty=makeRun()
pendingParty.nodeId=invasion:ChooseCornerNode(pending)
pendingParty.actionGauge=0
pending.elapsedTicks=1
local spawned=invasion:Advance(pending)
assert(spawned.ok and spawned.stopReason=='REPLAY' and pendingParty.pendingSharedBoss.bossKind=='DIMENSIONAL','SHARED_SPAWN_PAUSE')
local gauge=_ManualExplorationRunDomainLogic:PrepareActionGauge(pending,pendingParty)
assert(gauge.interrupted and not gauge.ready and pending.elapsedTicks==1,'SHARED_GAUGE_PAUSE')
assert(_ManualExplorationSimulationDomainLogic:SelectNextSimulationActor(pending,100)==nil and pending.elapsedTicks==1,'SHARED_SCHEDULER_PAUSE')
log('[VRF] DE-INVASION FLOW_PREPARATION_PASS mainCancelled=true sharedPending=true gaugeTick=1 selectorPaused=true')

pending.parties={};pending.partyOrder={};pending.environment.dimensionalBoss.defeated=true
pending.environment.dimensionalBoss.hp=0;pending.environment.invasionNextSpreadTick=nil
pending.elapsedTicks=100
local stored=_MasterDataValueLogic:CopyJsonSafe(pending)
assert(stored~=nil,'PERSISTENCE_NORMALIZATION')
local restored=_HttpService:JSONDecode(_HttpService:JSONEncode(stored))
assert(invasion:Advance(restored).ok and restored.environment.invasionNextSpreadTick==140,'OLD_CLOCK_BACKFILL')
local before=restored.environment.erosionRevision
restored.elapsedTicks=140
assert(invasion:Advance(restored).ok and restored.environment.erosionRevision==before+1,'ONE_NODE_BATCH')
assert(invasion:Advance(restored).ok and restored.environment.erosionRevision==before+1,'SAME_TICK_IDEMPOTENT')
assert(restored.environment.portOpenTick==pending.environment.portOpenTick,'REST_PORT_CLOCK_PRESERVED')
assert(restored.environment.dimensionalBoss.defeated,'DEAD_BOSS_PRESERVED')
log('[VRF] DE-INVASION FLOW_RUNTIME_PASS oldClock=140 spread=1 restPortsPreserved=true chance=0')

-- Real native preview/join/combat initialization before withdrawal, using detached combatants.
local live,liveParty=makeRun()
assert(shared:TryJoinFromLegacy(live,liveParty,'MAIN',{}).code=='BOSS_PREPARATION_REQUIRED','NATIVE_MAIN_PREPARATION')
local preview=shared:BuildPreparationReplay(live,liveParty,liveParty.snapshots)
assert(preview.ok and preview.replay.preparation and #preview.replay.cues>=4,'NATIVE_PREVIEW_ROSTER')
assert(not liveParty.bossEngaged,'PREVIEW_MUST_NOT_JOIN_AUTHORITY')
local confirmed=shared:TryJoinFromLegacy(live,liveParty,'MAIN',{confirmPreparation=true})
assert(confirmed.ok and confirmed.joined,'NATIVE_MAIN_JOIN')
liveParty.pendingSharedBoss=nil
local liveEncounter=shared:GetEncounter(live,confirmed.bossInstanceId)
assert(liveEncounter.runtime~=nil and #liveEncounter.runtime.units>=4,'NATIVE_COMBAT_CONSTRUCTION')
shared:AdvanceActiveCombats(live,5)
assert((liveEncounter.runtime.currentTick or 0)>=5,'NATIVE_COMBAT_ADVANCE')
liveParty.sharedBossReplayInstanceId=liveEncounter.bossInstanceId
liveParty.sharedBossReplayCombatId=liveEncounter.combatSerial
liveParty.sharedBossReplayReady=true
liveParty.sharedBossReplayCursor=0
live.elapsedTicks=1
assert(invasion:Advance(live).ok and liveEncounter.state=='EXPIRED','NATIVE_COMBAT_WITHDRAWAL')
local chunk=shared:TakeReplayChunk(live,liveParty)
assert(chunk~=nil and chunk.terminal==true,'NATIVE_TERMINAL_REPLAY')
local neutral=false
for _,cue in ipairs(chunk.cues or {}) do
    if cue.type=='END' then neutral=cue.winner=='CANCELLED' and cue.reason=='INVASION' end
end
assert(neutral and not liveParty.bossEngaged and liveEncounter.settlementReceipt==nil,'NATIVE_NEUTRAL_REPLAY')
liveParty.sharedBossReplayInstanceId=liveEncounter.bossInstanceId
liveParty.sharedBossReplayCursor=#liveEncounter.runtime.cues
local retried=shared:TakeReplayChunk(live,liveParty)
assert(retried.terminal and #retried.cues==1 and retried.cues[1].winner=='CANCELLED'
    and retried.cues[1].reason=='INVASION','NATIVE_TERMINAL_RETRY_NEUTRAL')
log('[VRF] DE-INVASION NATIVE_COMBAT_PASS preview=true joined=true advancedTick='..tostring(liveEncounter.runtime.currentTick)..' terminal=true neutralEnd=true neutralRetry=true noKillReward=true')
