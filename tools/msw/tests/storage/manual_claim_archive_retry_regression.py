"""Preserve confirmed manual replay availability across failed claim retries.

This is a host-only investigation. Native IO/JSON, identity/readiness, catalog
delivery, unrelated rewards, geometry and transport remain explicit ports.
Neither fixture's existing test bodies are run. No repository output is written.
"""
import csv
import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw/tests/league"))
sys.path.insert(0, str(ROOT / "tools/msw/tests/storage"))
from manual_claim_recovery_regression import ManualClaimRecoveryRegression as ClaimFixture
from manual_replay_identity_regression import ManualReplayIdentityRegression as ArchiveFixture

SELECTIONS = {
    "MasterDataValueLogic": {"CopyValue", "CopyJsonSafe"},
    "GameRequestBridgeClientCompositionLogic": {"OnUpdate"},
    "ExplorationSettlementServiceLogic": {"ClaimManual", "BuildNextSettlementDraftKey", "RecordClaimEvidence", "SaveManualReplayArchive", "ValidateManualReplayArchive", "LoadManualReplay", "ExpandManualReplayArchive", "SaveLargeManualReplay", "DeleteManualReplayArchive"},
    "ManualExplorationLogic": {"EnsureActivityToken"},
    "ManualExplorationActivityDomainLogic": {"EnsureActivityToken"},
    "ManualRewardSummaryDomainLogic": {"ValidateRunRecoveredResources", "EnsureRunRecoveredResourcesForRun"},
    "ManualProgressionCargoSupportLogic": {"GetOrderedResourceIds"},
    "ExplorationRunVersionLogic": set(), "DeterministicRandomLogic": {"HashV1"},
    "DungeonExplorationRulesSupportLogic": {"BuildNodeLayoutFingerprint", "ValidateManualReplayArchive"},
    "ExplorationFrozenLayoutSupportLogic": {"CollectNodeEncounterRefs"},
    "SharedEndgameStorageLogic": {"SaveUserJson", "LoadUserJson"},
    "SettlementLogic": {"EnsureSettlement", "ResumeAll", "ApplyCurrentStage"},
    "SettlementRewardSupportLogic": {"SupportApplyCurrentStage", "SupportUpdateHistory", "BuildHistorySummary", "SupportGrantInventory", "SupportGrantInventoryData", "SupportResolveBossMaterialPityOnce", "SupportMarkFirstNormalEscapeEligibilityOnce"},
    "SettlementRewardPolicyLogic": {"GetExplorationParty", "FinishStage", "AddFact", "HasBlockedSkillChoice", "Contains", "BuildBossMaterialPityContext", "NormalizeProgressionGrade"},
    "ExplorationRunQueryLogic": {"IsPlayerTerminalForSettlement"},
    "RunHistoryComponent": {"GetData", "RestorePayload", "ReplaceData", "BuildBoundedPayload", "CreateWorkingCopy"},
    "OperatorRestrictionLogic": {"Check"},
    "PlayerSaveCoordinatorComponent": {"RunAccountOperation"},
    "PlayerRunStateClientProjectionSupportLogic": {"ProjectClientManual", "ProjectClientManualWithGraphCache"},
    "ManualExplorationProjectionPolicyLogic": {"ProjectClientCombatDefeat"},
    "ExpeditionPresentationSupportLogic": {"SupportApplyExpeditionRequestEnvelope"},
    "RewardSummaryUILogic": {"IsPendingSettlement"},
    "ExpeditionPresentationViewRegistryLogic": {"Install", "GetContext"},
    "UIPresentationBridgeSupportLogic": {"Publish", "RememberSnapshot", "DecodeObject"},
    "ManualRewardSummaryHandoffLogic": {"StageFinalSettlement"},
    "ExpeditionPresentationUILogic": {"OnResultClaim", "BuildPresentationContext", "AddPresentationStateAccessors", "PopulateRegistryContext1", "PopulateRegistryContext2"}, "RunHistoryPresenterLogic": {"SetEntries"},
    "PlayerClientSnapshotProjectorLogic": {"CopyValue", "BuildRunHistoryJson"},
    "LiveAutoExplorationApplicationLogic": {"BuildRun"},
    # Settlement inventory grants skip dungeon-only identities through the authored predicate.
    "InventoryOperationCatalogLogic": {"IsDungeonOnlyItem", "IsDungeonOnlyFlower"},
    # The claim button owns its original request through the authored client recovery guard.
    "ManualSettlementRequestRecoveryLogic": {"Blocked", "Begin", "Consume", "OnEndPlay"},
    "UIRequestWaitLogic": {"Track", "Advance", "Resolve", "Close", "DeferRead", "CancelRead", "OnEndPlay"},
    "AutoRequestRecoveryLogic": {"Uncertain"},
}

SETUP = r'''
owner=claimOwner;owner.Id='archive-claim-owner'
owner.PlayerComponent={ProfileCode='manual-owner',UserId='claim-user'}
components['script.PlayerIdentityComponent']={MatchesCurrentPlayer=function() return true end}
_ProjectReadinessLogic={EnsureReady=function() return true end}
_UserService={GetUserEntityByUserId=function(_,id) return id=='claim-user' and owner or nil end}
_PersistenceRuntimePolicyCatalogLogic.GetRequestRateLimitSpec=function(_,name)
 assert(name=='RequestClaimResult');return claimRate
end
_PersistenceRuntimePolicyCatalogLogic.GetInteger=function(_,key) return policyNumber(key) end
_PersistenceRuntimePolicyCatalogLogic.GetClientLoadPollPolicy=function()
 return {maxAttempts=policyNumber('CLIENT_LOAD_POLL_MAX_ATTEMPTS'),
  delayMs=policyNumber('CLIENT_LOAD_POLL_DELAY_MS'),millisecondsPerSecond=1000}
end
_ManualExplorationPresentationCatalogLogic={GetNumber=function()return 10 end}
_GameRequestBridgeSupportLogic._T={}
_ResourceEconomyCatalogLogic={GetSettlementNumber=function(_,key)
 assert(key=='SETTLEMENT_GUARD_LIMIT');return 64 end,
 NormalizeSettlementGrade=function(_,grade) return grade end}
_CharacterLifecycleCatalogLogic={GetLifecycleRule=function() return {historyMaxEntries=100} end}
-- These ports do not choose stages or publish the archive/history result.
_SettlementRewardSupportLogic.SupportGrantExperience=function() return {ok=true,code='OK'} end
_SettlementRewardSupportLogic.SupportApplyInjuries=function() return {ok=true,code='OK'} end
_PlayerResourceSupportLogic.SupportAddWalletOnce=function() return {ok=true} end
_PlayerResourceSupportLogic.SupportAddGoldOnce=function() return {ok=true} end
_EquipmentCatalogLogic={Get=function(_,id) return id=='fixture-equipment' and {templateId=id} or nil end,
 BuildInventoryItem=function(_,id,template) return {itemInstanceId=id,templateId=template,kind='EQUIPMENT'} end}
_PlayerRunStateClientProjectionSupportLogic.BuildClientPartyProjection=function() return {schemaVersion=1} end
_PlayerRunStateClientProjectionSupportLogic.BuildClientGraphProjection=function() return {graph={schemaVersion=1}} end
_PlayerRunStateClientProjectionSupportLogic.BuildClientGraphProjectionWithCache=
 _PlayerRunStateClientProjectionSupportLogic.BuildClientGraphProjection
_ManualExplorationProjectionPolicyLogic.ProjectClientCombatDefeat=function() return {schemaVersion=1} end
_ExplorationRunQueryLogic.BuildAvailableMoves=function() return {} end
_ExplorationRunQueryLogic.GetBossNodeId=function() return "" end
_ExplorationRunQueryLogic.GetNodeForRun=function(_,r,id) return r.frozenNodeLayout and r.frozenNodeLayout[id] or nil end
_PlayerRunStateClientProjectionSupportLogic.ProjectClientNodeStates=function() return {schemaVersion=1} end
_PlayerRunStateClientProjectionSupportLogic.ProjectClientEnvironment=function() return {schemaVersion=1} end
for _,comp in ipairs({resources,inventory,characters}) do
 comp.CreateWorkingCopy=comp.GetData
 comp.ReplaceData=function(self,data) self:RestorePayload(_HttpService:JSONEncode(data)) end
end
characters:ReplaceData({schemaVersion=1,characters={{characterId='C1'}}})
history=setmetatable({Entity=owner,CachedJson='',CachedData=nil},{__index=_RunHistoryComponent})
history:ReplaceData({schemaVersion=1,dataVersion=1,maxEntries=100,entries={schemaVersion=1}})
components['script.RunHistoryComponent']=history
local data=runState:GetData()
data.run.manual=makeRun('run-league','D-LEAGUE').manual
data.run.manual.parties.P1.state='FINISHED_PORT'
data.run.ownerProfileCode=owner.PlayerComponent.ProfileCode
data.run.seed=7;data.run.rewardMode='PRACTICE'
data.run.settlement.state='UPDATE_HISTORY'
data.run.settlement.appliedStages={schemaVersion=1}
runState:RestorePayload(_HttpService:JSONEncode(data))
inventory:ReplaceData({schemaVersion=1,dataVersion=1,capacity=1,items={schemaVersion=1},appliedOps={schemaVersion=1}})
archiveAttempts=0;saveError=0;writeBeforeError=false;throwSave=false
aggregateAttempts=0;commitError=false;blocked=0;responses={};requestFrames={};growthCalls=0;observedException=''
local saveArchive=_ExplorationSettlementServiceLogic.SaveManualReplayArchive
_ExplorationSettlementServiceLogic.SaveManualReplayArchive=function(self,entity,run)
 lastArchiveResult=saveArchive(self,entity,run)
 return lastArchiveResult
end
local nativeFactory=_DataStorageService.GetUserDataStorage
_DataStorageService.GetUserDataStorage=function(self,profile)
 local store=nativeFactory(self,profile);local set=store.SetAndWait
 store.SetAndWait=function(self,key,raw)
  archiveAttempts=archiveAttempts+1
  if throwSave then error('injected archive storage exception') end
  if saveError~=0 then
   if writeBeforeError then set(self,key,raw) end
   return saveError
  end
  return set(self,key,raw)
 end
 return store
end
coordinator=setmetatable({Entity=owner,OperationInProgress=false,WriteInProgress=false,Closing=false,DomainGenerations={}},
 {__index=_PlayerSaveCoordinatorComponent})
-- Observe exceptions while preserving the authored account wrapper's decision.
local accountOperation=_PlayerSaveCoordinatorComponent.RunAccountOperation
coordinator.RunAccountOperation=function(self,reason,waitForTurn,invoke)
 return accountOperation(self,reason,waitForTurn,function()
  local ok,result=xpcall(invoke,debug.traceback)
  if not ok then observedException=result;error(result) end
  return result
 end)
end
components['script.PlayerSaveCoordinatorComponent']=coordinator
manager.RequestReady=true;manager.LoadAttempt=1
manager.BlockUnsafeSaves=function(self,reason) blocked=blocked+1;self.RequestReady=false;blockReason=reason end
	local domainKeys={'ActiveRun','Resources','Inventory','Characters','RunHistory','GameplayFactOutbox',
	 'QuestProgress','AchievementProgress','PlayerCore'}
durable={}
function checkpointDomains()
 for _,key in ipairs(domainKeys) do durable[key]=components[_PersistenceDomainRegistryLogic:GetDescriptor(key).componentType].PayloadJson end
end
function restoreDomains()
 for _,key in ipairs(domainKeys) do components[_PersistenceDomainRegistryLogic:GetDescriptor(key).componentType]:RestorePayload(durable[key]) end
end
function manager:SaveDomainsAtomicAndWait(keys,reason)
 assert(reason=='SETTLEMENT_ACK');aggregateAttempts=aggregateAttempts+1
 if commitError then return false end
 for _,key in ipairs(keys) do durable[key]=components[_PersistenceDomainRegistryLogic:GetDescriptor(key).componentType].PayloadJson end
 return true
end
function manager:BuildClientSnapshotJson()
 return _HttpService:JSONEncode({gold=resources:GetData().gold,activeRun={state=runState:GetData().state}})
end
_LeagueApplicationLogic.SettleMatch=function() return {ok=true,code='LEAGUE_NO_PENDING_MATCH'} end
_PersistenceDomainRegistryLogic.SquadsKey='Squads'
bridge=setmetatable({Entity=owner,_T={},SecurityReady=true,ResultSequence=0,LastRequestContext='',CachedDomainStamp=''},
 {__index=_GameRequestBridgeComponent})
components['script.GameRequestBridgeComponent']=bridge
_UserService.LocalPlayer=owner
Environment.IsMakerPlay=function() return false end
_GameRequestBridgeClientCompositionLogic._T.wiredBridge=nil
_GameRequestBridgeClientCompositionLogic:OnUpdate(0)
view=setmetatable({SettlementShown=false,LeagueSettlementFlowOwnsResult=false,CurrentRunId='run-league',
 CurrentRunVersion=7,FormationSquadId='',SnapshotJson='{"gold":20}',uiState='',
 GetBridge=function() return bridge end,PlayClick=function() end,
 SetUiState=function(self,state,code) self.uiState=state;self.errorCode=code end,
 ApplyResourceHud=function() end}, {__index=_ExpeditionPresentationUILogic})
_ExpeditionPresentationViewRegistryLogic.InstalledContexts={}
_ExpeditionPresentationViewRegistryLogic:Install('claim-check',view:BuildPresentationContext())
-- OnResultClaim registers its original request with the production 'default' context.
_ExpeditionPresentationViewRegistryLogic:Install('default',view:BuildPresentationContext())
_ManualSettlementRequestRecoveryLogic:OnEndPlay();_UIRequestWaitLogic:OnEndPlay()
_TimerService={SetTimerOnce=function()return 1 end,SetTimerRepeat=function()return 2 end,ClearTimer=function()end}
_PostSettlementGrowthQueueLogic={Active=false,BeginWithSnapshotWithOptions=function() growthCalls=growthCalls+1 end,
 BeginWithLoadWithOptions=function() growthCalls=growthCalls+1 end}
-- A retry reuses the original request ID from the source, so the claim guard owns that same ID.
claimIdOverride=nil
_SupportDiagnosticLogic={BeginRequest=function(_,action,id) return claimIdOverride or id end}
_ManualRewardSummaryHandoffLogic.PendingFinalSettlement=nil
-- Operations observations are outside the archive/claim transaction under test.
_OperatorAccountInspectionLogic={ObserveOperations=function() end,CaseObserveResponse=function(_,prior) return prior end}
_DimensionCrystalTooltipPresenterLogic={Hide=function() end,Remember=function() end}
_UIScreenStateLogic={Navigate=function() end}
_UIPresentationEventBusLogic={DecodeObject=function(_,raw) return _HttpService:JSONDecode(raw) end,
 Publish=function(_,topic,op,raw)
  assert(topic=='REQUEST_RESULT' and op=='ClaimResult')
  local envelope=_HttpService:JSONDecode(raw);table.insert(responses,envelope)
  _ExpeditionPresentationSupportLogic:SupportApplyExpeditionRequestEnvelope('claim-check',op,envelope)
  local pending=_ManualRewardSummaryHandoffLogic.PendingFinalSettlement
  if pending then _ManualRewardSummaryHandoffLogic.PendingFinalSettlement=nil;pending.onCompleted() end
 end}
_UIPresentationBridgeSupportLogic.Publish=function(_,topic,op,raw)
 _UIPresentationEventBusLogic:Publish(topic,op,raw)
end
function sendClaim(reuseId)
 -- Defer generated RPC dispatch until OnResultClaim returns, as with asynchronous transport.
 view.SettlementShown=false
 local request=_GameRequestBridgeExplorationLogic.RequestClaimResult
 local args=nil
 _GameRequestBridgeExplorationLogic.RequestClaimResult=function(_,...) args={...} end
 if reuseId then
  -- An uncertain original claim cannot be resubmitted by the same client session.
  if _ManualSettlementRequestRecoveryLogic:Blocked(view.CurrentRunId) then
   view:OnResultClaim()
   assert(args==nil,'uncertain claim was resubmitted in the same session')
  end
  -- The same-ID retry arrives from a later client session; the server receipt decides it.
  _ManualSettlementRequestRecoveryLogic:OnEndPlay();_UIRequestWaitLogic:OnEndPlay()
  view.ClaimRequestPending=false
 end
 claimIdOverride=reuseId
 view:OnResultClaim()
 claimIdOverride=nil
 _GameRequestBridgeExplorationLogic.RequestClaimResult=request
 assert(args and view.uiState=='SUBMITTING')
 assert(reuseId==nil or (args[4]==reuseId and view.ClaimRequestId==reuseId))
 table.insert(requestFrames,{runId=args[2],version=args[3],requestId=args[4]})
 DateTime.UtcNow.Elapsed=DateTime.UtcNow.Elapsed+10000
 senderUserId='claim-user';local before=#responses
 request(_GameRequestBridgeExplorationLogic,table.unpack(args))
 assert(not coordinator.OperationInProgress and next(_GameRequestBridgeSupportLogic._T.requestQueues)==nil)
 if #responses==before then return nil end
 assert(#responses==before+1 and responses[#responses].clientActionId==args[4])
 return responses[#responses]
end
function assertFlags(available,hasHistory)
 local saved=_HttpService:JSONDecode(durable.ActiveRun)
 assert(saved.run.manual.replayAvailable==available,'saved availability did not match this attempt')
 assert(saved.run.manual.replayStorageKey==(available and 'manual-replay:run-league' or ''),'stale replay key')
 local storedHistory=_HttpService:JSONDecode(durable.RunHistory)
 local row=storedHistory.entries['private-settlement']
 assert((row~=nil)==hasHistory,'history presence differs')
 if hasHistory then
  assert(row.claimEvidenceVersion==1 and row.claimState=='COMPLETE')
  assert(type(row.requestId)=='string' and row.requestId~='')
  assert(row.replayAvailable==available and row.replayStorageKey==saved.run.manual.replayStorageKey)
  _RunHistoryPresenterLogic:SetEntries(storedHistory.entries)
  assert(#_RunHistoryPresenterLogic.Entries==1 and _RunHistoryPresenterLogic.Entries[1].runId=='run-league')
 end
 if available then
  local loaded=_ExplorationSettlementServiceLogic:LoadManualReplay(owner,'run-league')
  assert(loaded.ok and loaded.replay.runId=='run-league')
 end
end
function assertReply(envelope,ok,code)
 assert(envelope and envelope.ok==ok and envelope.code==code,
 'reply='..tostring(envelope and envelope.code)..' exception='..observedException)
 local result=_HttpService:JSONDecode(envelope.payloadJson)
 assert(result.ok==ok and result.code==code,
  'payload result='..tostring(result.code)..' ok='..tostring(result.ok))
 if not ok then
  -- The claim guard releases the cover; only an uncertain reply keeps the original claim protected.
  assert(view.uiState=='CONTENT' and not view.ClaimRequestPending and not view.SettlementShown,
   'failure view state='..tostring(view.uiState)..' shown='..tostring(view.SettlementShown))
  assert(_ManualSettlementRequestRecoveryLogic:Blocked(view.CurrentRunId)==_AutoRequestRecoveryLogic:Uncertain(code),
   'claim guard after '..tostring(code))
  assert(result.snapshot==nil and result.cargo==nil,'failure exposed snapshot/cargo')
 else
  assert(view.uiState=='CONTENT',
   'success view state='..tostring(view.uiState)..' shown='..tostring(view.SettlementShown))
  assert(result.run.manual.replayAvailable==nil and result.run.manual.replayStorageKey==nil,
   'public result exposed replay storage metadata')
 end
 return result
end
checkpointDomains()
'''

SCENARIOS = {
    "inherited_auto_id_retains_readable_archive_across_claim_retry": r'''
-- Only the run wrapper and ID input differ from the existing claim fixture.
-- The producer's auto:<guid> format is established in PendingJobSupportLogic.
local id='auto:'.._UtilLogic:NewGuid()
local data=runState:GetData()
_HeadlessCombatLogic={SimRuleVersion='fixture'}
_ManualExplorationLogic.BalanceVersion='fixture'
_ManualExplorationLogic.ContentVersion='fixture'
local inherited=_LiveAutoExplorationApplicationLogic:BuildRun(owner,
 {jobId=id,seed=7,dungeonId='D-LEAGUE',rewardMode='PRACTICE',
  snapshot={squadId='S01',memberIds={'C1','C2','C3'}}}, {run=data.run.manual},data.version)
inherited.state='FINISHED_UNCLAIMED';inherited.winner='PARTY'
inherited.settlement=data.run.settlement;inherited.transferredFromAuto=true
data.run=inherited
runState:RestorePayload(_HttpService:JSONEncode(data));checkpointDomains()
view.CurrentRunId=id
commitError=true
assertReply(sendClaim(),false,'SAVE_FAILED')
local key='manual-replay:'..id
local retained=records['manual-owner'][key]
assert(retained and _HttpService:JSONDecode(retained).runId==id)
restoreDomains();commitError=false;saveError=1000004
assertReply(sendClaim(requestFrames[1].requestId),true,'OK')
local stored=_HttpService:JSONDecode(durable.ActiveRun)
local projected=_HttpService:JSONDecode(_PlayerClientSnapshotProjectorLogic:BuildRunHistoryJson(owner))
local row=projected.runHistory['private-settlement']
local loaded=_ExplorationSettlementServiceLogic:LoadManualReplay(owner,id)
assert(stored.run.manual.replayAvailable and stored.run.manual.replayStorageKey==key,
 'confirmed takeover archive was marked unavailable after retry')
assert(row.runId==id and row.replayAvailable and row.replayStorageKey==key)
assert(loaded.ok and loaded.replay.runId==id and records['manual-owner'][key]==retained)
assert(archiveAttempts==2 and writes==1 and aggregateAttempts==2)
''',
    "readable_retained_archive_matches_published_history": r'''
commitError=true
local initialRun,initialHistory=durable.ActiveRun,durable.RunHistory
assertReply(sendClaim(),false,'SAVE_FAILED')
assert(runState.PayloadJson==initialRun and history.PayloadJson==initialHistory and #reads==0)
local raw=records['manual-owner']['manual-replay:run-league']
restoreDomains();commitError=false;saveError=1000004
assertReply(sendClaim(requestFrames[1].requestId),true,'OK')
local loaded=_ExplorationSettlementServiceLogic:LoadManualReplay(owner,'run-league')
local projected=_HttpService:JSONDecode(_PlayerClientSnapshotProjectorLogic:BuildRunHistoryJson(owner))
local row=projected.runHistory['private-settlement']
assert(loaded.ok and loaded.replay.runId=='run-league' and records['manual-owner']['manual-replay:run-league']==raw)
print(_HttpService:JSONEncode({retainedReplayReadable=loaded.ok,historyAvailable=row.replayAvailable,
 historyKey=row.replayStorageKey,archiveAttempts=archiveAttempts,archiveWrites=writes}))
assert(row.replayAvailable==true and row.replayStorageKey=='manual-replay:run-league',
 'readable retained replay was published as unavailable after failed replacement')
assertFlags(true,true)
assert(archiveAttempts==2 and writes==1)
''',
    "archive_error_then_successful_settlement_and_duplicate": r'''
saveError=1000004
assertReply(sendClaim(),true,'OK');assertFlags(false,true)
local oldHistory=durable.RunHistory;local count=aggregateAttempts
restoreDomains();saveError=0
assertReply(sendClaim(requestFrames[1].requestId),true,'OK');assertFlags(false,true)
assert(archiveAttempts==1 and aggregateAttempts==count and durable.RunHistory==oldHistory and writes==0)
''',
    "archive_error_then_commit_error_then_full_retry_success": r'''
saveError=1000004;commitError=true
local before=durable.ActiveRun
assertReply(sendClaim(),false,'SAVE_FAILED');assert(runState.PayloadJson==before)
restoreDomains();saveError=0;commitError=false
assertReply(sendClaim(requestFrames[1].requestId),true,'OK');assertFlags(true,true)
assert(archiveAttempts==2 and writes==1 and aggregateAttempts==2)
''',
    "schema_refusal_clears_existing_success_metadata": r'''
local d=runState:GetData();d.run.manual.layoutRecoveryRequired=true
d.run.manual.replayAvailable=true;d.run.manual.replayStorageKey='manual-replay:stale'
runState:RestorePayload(_HttpService:JSONEncode(d));checkpointDomains()
assertReply(sendClaim(),true,'OK');assertFlags(false,true)
assert(archiveAttempts==0 and writes==0 and #reads==0)
''',
    "successful_duplicate_does_not_rewrite_archive_or_history": r'''
assertReply(sendClaim(),true,'OK');assertFlags(true,true)
local before=durable.RunHistory;local count=aggregateAttempts
restoreDomains();saveError=1000004
assertReply(sendClaim(requestFrames[1].requestId),true,'OK');assertFlags(true,true)
assert(archiveAttempts==1 and writes==1 and aggregateAttempts==count and durable.RunHistory==before)
''',
    "read_confirms_archive_after_uncertain_write_ack": r'''
saveError=1000004;writeBeforeError=true
assertReply(sendClaim(),true,'OK');assertFlags(true,true)
assert(archiveAttempts==1 and writes==1 and records['manual-owner']['manual-replay:run-league']~=nil)
''',
    "inventory_pause_refreshes_flags_before_history": r'''
local d=runState:GetData();d.run.settlement.state='GRANT_INVENTORY'
d.run.settlement.cargo.items={{kind='EQUIPMENT',templateId='fixture-equipment',quantity=1}}
runState:RestorePayload(_HttpService:JSONEncode(d))
inventory:ReplaceData({schemaVersion=1,dataVersion=1,capacity=1,items={occupied={itemInstanceId='occupied'}},appliedOps={schemaVersion=1}})
checkpointDomains()
assertReply(sendClaim(),false,'INVENTORY_FULL');assertFlags(true,false)
assert(runState:GetData().run.settlement.state=='BLOCKED_INVENTORY')
restoreDomains();saveError=1000004
assertReply(sendClaim(requestFrames[1].requestId),false,'INVENTORY_FULL');assertFlags(true,false)
local inv=inventory:GetData();inv.items={schemaVersion=1};inventory:ReplaceData(inv);checkpointDomains()
restoreDomains();saveError=0
assertReply(sendClaim(requestFrames[1].requestId),true,'OK');assertFlags(true,true)
assert(archiveAttempts==3 and writes==2 and aggregateAttempts==3)
''',
    "failed_confirmation_does_not_trust_an_old_key": r'''
commitError=true
assertReply(sendClaim(),false,'SAVE_FAILED')
local raw=records['manual-owner']['manual-replay:run-league']
restoreDomains();commitError=false;saveError=1000004;readFailure=1000004
assertReply(sendClaim(requestFrames[1].requestId),true,'OK');assertFlags(false,true)
assert(archiveAttempts==2 and writes==1 and records['manual-owner']['manual-replay:run-league']==raw)
assert(lastArchiveResult.code=='MANUAL_REPLAY_SAVE_USER_JSON_SAVE_1000004')
''',
    "corrupt_archive_confirmation_preserves_primary_failure": r'''
commitError=true
assertReply(sendClaim(),false,'SAVE_FAILED')
records['manual-owner']['manual-replay:run-league']='{broken'
restoreDomains();commitError=false;saveError=1000004
assertReply(sendClaim(requestFrames[1].requestId),true,'OK');assertFlags(false,true)
assert(archiveAttempts==2 and writes==1 and blocked==0 and records['manual-owner']['manual-replay:run-league']=='{broken')
assert(lastArchiveResult.code=='MANUAL_REPLAY_SAVE_USER_JSON_SAVE_1000004')
''',
    "confirmation_rejects_another_run_under_the_same_key": r'''
commitError=true
assertReply(sendClaim(),false,'SAVE_FAILED')
local other=_HttpService:JSONDecode(records['manual-owner']['manual-replay:run-league'])
other.runId='other-run'
local raw=_HttpService:JSONEncode(other)
records['manual-owner']['manual-replay:run-league']=raw
restoreDomains();commitError=false;saveError=1000004
assertReply(sendClaim(requestFrames[1].requestId),true,'OK');assertFlags(false,true)
assert(archiveAttempts==2 and writes==1 and records['manual-owner']['manual-replay:run-league']==raw)
''',
    "archive_exception_cannot_publish_a_successful_claim": r'''
local before=durable.ActiveRun;throwSave=true
assert(sendClaim()==nil and #responses==0 and blocked==1 and not manager.RequestReady)
assert(blockReason=='ACCOUNT_OPERATION_EXCEPTION' and writes==0 and runState.PayloadJson==before)
assert(durable.ActiveRun==before and growthCalls==0)
''',
}


def main():
    ClaimFixture.setUpClass()
    case = ClaimFixture()
    h, lua = case.harness, case.lua
    h.load_class("PersistencePayloadCodecLogic")
    globals_ = lua.globals()
    actual = {}
    for name, methods in SELECTIONS.items():
        previous = h.classes.pop(name, None)
        obj = h.load_class(name, methods)
        if previous is not None:
            for key, value in previous.items():
                if obj[key] is None:
                    obj[key] = value
        functions = {method: obj[method] for method in methods}
        assert all(value is not None for value in functions.values()), name
        actual[name] = obj, functions
    with (ROOT / "RootDesk/MyDesk/Data/Catalogs/RequestRateLimitData.csv").open(encoding="utf-8-sig", newline="") as source:
        rate = next(row for row in csv.DictReader(source) if row["functionName"] == "RequestClaimResult")
    with (ROOT / "RootDesk/MyDesk/Data/Catalogs/PersistenceRuntimePolicyData.csv").open(encoding="utf-8-sig", newline="") as source:
        policy = {row["policyKey"]: int(row["numberValue"]) for row in csv.DictReader(source) if row["valueType"] == "INTEGER"}
    globals_.claimRate = lua.table_from({"maxCalls": float(rate["maxCalls"]), "refillPerSecond": float(rate["refillPerSecond"])})
    globals_.policyNumber = lambda key: policy[key]
    results = []
    selected = sys.argv[1:] or list(SCENARIOS)
    for name in selected:
        case.setUp()
        lua.execute("claimOwner=owner")
        ArchiveFixture.setUp(case)
        for class_name, (obj, methods) in actual.items():
            globals_["_" + class_name] = obj
            for method, function in methods.items():
                obj[method] = function
        lua.execute(SETUP)
        lua.execute(SCENARIOS[name])
        result = {"case": name, "passed": True, "archive_attempts": globals_.archiveAttempts,
                  "archive_writes": globals_.writes, "aggregate_attempts": globals_.aggregateAttempts,
                  "responses": len(globals_.responses), "blocked": globals_.blocked}
        results.append(result)
        print(json.dumps(result), flush=True)
    print(json.dumps({"at": datetime.now().astimezone().isoformat(), "cases": len(results),
                      "all_passed": True, "prior_test_bodies_run": 0, "results": results}, indent=2))


if __name__ == "__main__":
    main()
