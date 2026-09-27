"""CANCEL_RUN keeps automatic handoffs out of healthy first-action refunds.

Executes authored RPC, TakeOver, cancellation, energy refund, lock, UoW and
save-coordinator methods. Frozen initial run data and the initial manual control
are fixtures; JSON/Entity/clock/catalog/projection/native storage and fresh load
are ports. This does not run Maker, full generation, codec or native persistence.
"""
from pathlib import Path
import json
import sys
import unittest
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw/tests/lifecycle'))
import auto_meta_receipt_lifetime_regression as t
lua,g=t.lua,t.g
for name,methods in {
 'FacilityJobApplicationLogic':{'CancelAutoExploration'},
 'PendingJobComponent':{'CancelAutoExploration','PublishCheckpointSession'},
 'PlayerDBManagerComponent':{'SaveDomainsAtomicAndWait','BlockUnsafeSaves'},
 'LiveOpsJournalStorageLogic':{'Balances','Prepare','Write'},
 'OperatorOperationReceiptLogic':{'Normalize'},
 'PlayerSaveCoordinatorComponent':{'Initialize','GetStorageKeys','MarkDomainDirty','MarkDomainsDirty','SnapshotGenerations','AcknowledgeSaved','IsDirty','SaveAtomicKeysAndWait','RunSerializedSave','CanUseSingleKeyBatch','PrepareInlineCheckpoints','WriteAtomicKeysAndWait','CollectWritePayloads','RunAccountOperation','IncludeBufferedExploration','GetDirtyKeys','ConfirmExplorationPreparation'},
 'MasterDataValueLogic':{'ContainsEveryKey'},
}.items(): t.base.base.extend(name,methods)
descriptors={}
for row in t.base.base.rows('PersistenceDomainData.csv'):
 if row['enabled']=='true':
  descriptors[row['domainKey']]={k:int(v) if k in {'schemaVersion','warnBytes','maxBytes'} else v for k,v in row.items()}
g.cancelDescriptors=lua.table_from(descriptors,recursive=True)
rules={r['ruleId']:int(r['numberValue']) for r in t.base.base.rows('PlayerResourceRuleData.csv') if r['enabled']=='true'}
g.cancelRules=lua.table_from(rules)

for name,methods in {
 'LiveAutoExplorationApplicationLogic':{'Execute','TakeOver','LoadSession','SaveSession','BuildRun','Response','PendingBattle','MaterializeTakeoverProgression','MaterializeDeferredCargo','RecoverDeferredCargo','ReplayReferences','DeleteSupersededReplays','LoadSegmentedReplays'},
 'PendingJobSupportLogic':{'SupportIsEphemeralAutoHeader','SupportGetEphemeralAutoRuntime','SupportRemoveEphemeralAutoRuntime'},
 'ManualExplorationApplicationLogic':{'ManualCommand','Failure','Result'},
 'PlayerRunStateComponent':{'GetData','CreateWorkingCopy','RestorePayload','ReplaceData','EncodeData','Success','BuildClientRun','ValidatePayload','ValidateRunMemberIds','IsNonNegativeInteger'},
 'PlayerLeagueComponent':{'CreateWorkingCopy','RestorePayload','ReplaceData'},
 'CharacterDataComponent':{'SetRunLock'},
 'LeagueApplicationSupportLogic':{'Failure','ResolveDomains','ResolveProfile','ResolveProgressMode','ResolveSettlementTarget','SettleMatch','ApplyMatchSettlement','PreserveClaimedRunBeforeDispatch'},
 'LeagueApplicationLogic':{'PreserveClaimedRunBeforeDispatch'},
 'AsyncSnapshotLogic':{'CopyValue'},
 'MasterDataValueLogic':{'CopyJsonSafe'},
}.items(): t.base.base.extend(name,methods)
lua.execute("""
-- Operator policy lookup is outside this cancellation fixture; no manual restriction is present.
_OperatorRestrictionLogic={Check=function()return "OK" end}
DataStorageKeyInfo=function(key,version,tag)return {Key=key,Tag=tag}end
function adaptJournalStorage(native)
 function native:TransactSetByInfoAndWait(tagged)
  local gameValues,journals={},{}
  for info,raw in pairs(tagged)do
   if info.Tag=='opsjournal' then table.insert(journals,info) else gameValues[info.Key]=raw end
  end
  assert(#journals==1,'one journal must share this native transaction')
  local code,keys=self:TransactSetAndWait(gameValues)
  local infos={};for _,key in ipairs(keys or {})do table.insert(infos,{Key=key})end
  if code==0 then table.insert(infos,journals[1])end
  return code,infos
 end
 return native
end
function _PersistenceDomainRegistryLogic:GetDescriptor(key) return cancelDescriptors[key] end
cancelKeys={"PendingJobs","Resources"}
function _PersistenceDomainRegistryLogic:GetStorageKeys() return cancelKeys end
function _PersistenceDomainRegistryLogic:CollectPayloadsResult(owner,keys)
 local values={}
 for _,key in ipairs(keys) do values[key]=owner:GetComponent(self:GetDescriptor(key).componentType).PayloadJson end
 return {ok=true,values=values}
end
_ResourceEconomyCatalogLogic={GetNumber=function(_,key) return cancelRules[key] end}
_UtcSchedulePolicyLogic={NowUtcMs=function() return 100000 end}
function _PersistenceRuntimePolicyCatalogLogic:GetRequestRateLimitSpec(name)
 return {maxCalls=100,refillPerSecond=100}
end
_ProjectReadinessLogic={EnsureReady=function() return true end}
bridge=_GameRequestBridgeComponent
bridge.SecurityReady=true;bridge.Entity=owner
function bridge:SendApplicationResult(operation,result,userId)
 table.insert(replies,{operation=operation,ok=result.ok,code=result.code,payloadJson=result.payloadJson})
end
function bridge:SendLegacyResult(operation,ok,code,message,payload,version,userId)
 table.insert(replies,{operation=operation,ok=ok,code=code})
end
function cancelRequest()
 local count=#replies
 _GameRequestBridgeExplorationLogic:RequestCancelAutoExploration(bridge,"B","cancel-job","cancel-action")
 assert(#replies==count+1,"no cancellation response")
 return replies[#replies]
end
function cancelPayloads()
 local result={}
 for _,key in ipairs(cancelKeys) do result[key]=components[cancelDescriptors[key].componentType].PayloadJson end
 return result
end
function assertPayloads(expected)
 for key,value in pairs(cancelPayloads()) do assert(value==expected[key],"payload mismatch: "..key) end
end

_PersistenceDomainRegistryLogic.ActiveRunKey="ActiveRun"
_PersistenceDomainRegistryLogic.LeagueKey="League"
takeoverKeys={"PendingJobs","ActiveRun","Characters","League"}
function _PersistenceDomainRegistryLogic:GetStorageKeys() return takeoverKeys end
_HeadlessCombatLogic={SimRuleVersion="fixture"}
_ManualExplorationLogic={BalanceVersion="fixture",ContentVersion="fixture"}
_PlayerRunStateClientProjectionSupportLogic={CopyClientSafe=function(_,value) return copy(value) end}
function _PlayerRunStateComponent:ProjectClientManual(manual)
 -- Client disclosure projection is outside the ownership transaction.
 return {fixture=true}
end
function bridge:SendTrackedResult(operation,ok,code,message,payload,version,action,user)
 table.insert(replies,{ok=ok,code=code,payloadJson=payload,version=version})
end
function takeoverRequest(command,action,version)
 local count=#replies
 _GameRequestBridgeExplorationLogic:RequestManualCommand(bridge,"takeover-job",command or "AUTO_TAKEOVER",
  _HttpService:JSONEncode({squadId=selectedSquad,battleId="takeover-job:1"}),version or 1,action or "takeover-action")
 assert(#replies==count+1,"no takeover response: "..tostring(blockedReason).." logs="..table.concat(security_error_logs," | "))
 return replies[#replies]
end
function takeoverPayloads()
 local result={}
 for _,key in ipairs(takeoverKeys) do result[key]=components[cancelDescriptors[key].componentType].PayloadJson end
 result.Resources=resources.PayloadJson;result.Inventory=inventory.PayloadJson
 return result
end
function assertTakeoverPayloads(expected)
 for key,value in pairs(takeoverPayloads()) do assert(value==expected[key],"payload mismatch: "..key) end
end
local actualPreserve=_LeagueApplicationSupportLogic.PreserveClaimedRunBeforeDispatch
function _LeagueApplicationSupportLogic:PreserveClaimedRunBeforeDispatch(owner)
 preserveCalls=preserveCalls+1
 local result=actualPreserve(self,owner)
 if failureMode=="PRESERVE" then
  return {ok=false,code="INJECTED_PRESERVE_FAILURE"}
 end
 return result
end
local actualLock=characters.SetRunLock
function characters:SetRunLock(members,id)
 lockCalls=lockCalls+1
 local result=actualLock(self,members,id)
 if failureMode=="LOCK" then
  -- Inject failure after the authored lock mutation to stress UoW rollback.
  assert(result)
  return false
 end
 return result
end
_ExplorationCheckpointStorageLogic={
 Load=function(_,owner,reference)
  loadCalls=loadCalls+1
  if failureMode=="LOAD" then return {ok=false,code="INJECTED_CHECKPOINT_LOAD"} end
  local value=checkpointRecords[reference.prefix]
  return {ok=value~=nil,value=value~=nil and copy(value) or nil}
 end,
 Save=function(_,owner,value)
  checkpointSaveCalls=checkpointSaveCalls+1
  local prefix="checkpoint:"..checkpointSaveCalls
  checkpointRecords[prefix]=copy(value)
  return {ok=true,reference={prefix=prefix,count=1,bytes=1}}
 end,
 Delete=function(_,owner,reference)
  if reference==nil then return {ok=true} end
  deleteCalls=deleteCalls+1
  assert(_HttpService:JSONDecode(durable.PendingJobs).jobs["AUTO:"..selectedSquad]==nil,
   "checkpoint deleted before durable transfer")
  checkpointRecords[reference.prefix]=nil
  return {ok=true}
 end
}
function setupTakeover(kind,mode,queued)
 receiptFixture()
 failureMode=mode;selectedSquad=kind=="LEAGUE" and "squad-league" or "B";isLeague=kind=="LEAGUE"
 owner.Id="takeover-owner";owner.PlayerComponent.UserId="test-user";senderUserId="test-user"
 _UserService.GetUserEntityByUserId=function(_,id) return id=="test-user" and owner or nil end
 components["script.GameRequestBridgeComponent"]=bridge
 runState=_PlayerRunStateComponent;runState.Entity=owner
 components["script.PlayerRunStateComponent"]=runState
 runState:ReplaceData({schemaVersion=1,dataVersion=1,ownerProfileCode=owner.PlayerComponent.ProfileCode,
  version=0,state="NONE",run={runId=""}})
 league=_PlayerLeagueComponent;league.Entity=owner
 components["script.PlayerLeagueComponent"]=league
 members={};snapshots={}
 local cd=characters:CreateWorkingCopy();local original=copy(cd.characters[1]);cd.characters={}
 for n=1,_ExplorationRuleCatalogLogic:GetInteger("MANUAL_RUN_SQUAD_MEMBER_COUNT") do
  local id="member-"..n;members[n]=id;snapshots[n]={characterId=id,hp=23+n}
  local character=copy(original);character.characterId=id;character.runLockId="";cd.characters[n]=character
 end
 characters:ReplaceData(cd)
 league:ReplaceData({schemaVersion=1,dataVersion=1,ticket={balance=4},pendingMatch={
  active=isLeague,progressMode="AUTO",squadId=selectedSquad,dungeonId="fixture-dungeon",
  clientActionId="league-entry",memberIds=members}})
 local rd=resources:CreateWorkingCopy()
 rd.energy={current=100,max=100,nextRechargeAtUtcMs=0,rechargeIntervalMs=360000}
 resources:ReplaceData(rd);assert(resources:ConsumeEnergy("auto-energy:prior-start",100000).ok)
 local session={schemaVersion=1,jobId="takeover-job",acknowledgedBattles=0,finished=false,steps=2,
  summary={schemaVersion=1,playerMoveCount=0,rivalMoveCount=0,nodeResolutionCount=0,
   miniGameCount=0,eventCount=0,combatCount=0,encounterCount=0,cooperationCount=0,
   rivalBattleCount=0,obstacleRetryCount=0},
  run={schemaVersion=1,runId="takeover-job",runRulesVersion="fixture",autoMode=true,liveAuto=true,
   playerPartyId="P01",state="ACTIVE",tick=12,parties={P01={state="ACTIVE",nodeId="node-1",
    supplies=17,hp=31,cargo={gold=7,exp=3},snapshots=snapshots,gauge=43}}}}
 if queued then session.run.autoBattleReplays={{replay={fixture=true}}} end
 checkpointRecords={["checkpoint:live"]=copy(session)}
 local pd=pending:CreateWorkingCopy()
 pd.jobs["AUTO:"..selectedSquad]={jobId="takeover-job",jobType="AUTO_EXPLORATION",version=1,
  state="RUNNING",liveAuto=true,entryEnergyOperationId="auto-energy:prior-start",dungeonId="fixture-dungeon",
  seed=1,rewardMode="STANDARD",dungeonGrade="LOWER",dungeonName="Fixture",
  snapshot={schemaVersion=1,squadId=selectedSquad,memberIds=members},
  liveCheckpoint={prefix="checkpoint:live",count=1,bytes=1},result={status="PENDING"}}
 pending:ReplaceData(pd);pending._T.liveAutoSessions={}
 coordinator=_PlayerSaveCoordinatorComponent;coordinator.Entity=owner
 coordinator.OperationInProgress=false;coordinator.WriteInProgress=false;coordinator.Closing=false
 components["script.PlayerSaveCoordinatorComponent"]=coordinator;coordinator:Initialize()
 manager.Entity=owner;manager.LoadComplete=true;manager.LoadSucceeded=true;manager.RequestReady=true;manager.AutosaveTimerId=0
 manager.SaveDomainsAtomicAndWait=_PlayerDBManagerComponent.SaveDomainsAtomicAndWait
 manager.BlockUnsafeSaves=_PlayerDBManagerComponent.BlockUnsafeSaves
 function manager:HandleTerminalLoadFailure(reason) blockedReason=reason end
 function manager:MarkDomainsDirty(keys) coordinator:MarkDomainsDirty(keys) end
 replies={};transacts={};blockedReason="";preserveCalls=0;lockCalls=0;deleteCalls=0;loadCalls=0;checkpointSaveCalls=0
 _GameRequestBridgeSupportLogic._T.requestQueues={};_GameRequestBridgeSupportLogic._T.requestRateBuckets={}
 opening=takeoverPayloads();durable=copy(opening);originalSession=copy(session)
 storage={TransactSetAndWait=function(_,values)
  local keys={};for key in pairs(values) do table.insert(keys,key) end;table.sort(keys)
  table.insert(transacts,keys)
  if values.ActiveRun~=nil then
   assert(#keys==(isLeague and 4 or 3),"takeover keys incomplete")
   assert(values.PendingJobs and values.Characters and (not isLeague or values.League))
  else assert(#keys==1 and values.PendingJobs,"unexpected reservation save keys") end
  assert(values.Resources==nil and values.Inventory==nil,"takeover charged or rewarded")
  if failureMode=="REJECT" then return 1000006,{} end
  for key,value in pairs(values) do durable[key]=value end
  if failureMode=="ACK_MISSING" then return 0,{"PendingJobs"} end
  return 0,keys
 end}
 adaptJournalStorage(storage)
 _DataStorageService={GetUserDataStorage=function() return storage end}
end
function freshTakeoverLoad()
 for key,raw in pairs(durable) do components[cancelDescriptors[key].componentType]:RestorePayload(raw) end
 manager.LoadComplete=true;manager.LoadSucceeded=true;manager.RequestReady=true
 coordinator.WriteInProgress=false;pending._T.liveAutoSessions={}
end
""")

checkpoint_storage_port = g._ExplorationCheckpointStorageLogic
for name, methods in {
    "LiveExplorationCheckpointStorageLogic": {"LoadSession", "DeleteSupersededReplays", "DeleteSession", "SaveSessionForJob", "PrepareSession", "SaveSession", "SaveJournalSession", "GetFlag", "GetLimit"},
    "ExplorationCheckpointCodecLogic": {"DecodeInlineCheckpoint", "IsInlineCheckpoint", "ReplayReferences", "RunRecordReferences", "PendingBattle", "SameTableValue"},
    "ExplorationResultCodecLogic": {"Result", "Failure"},
    "ManualProgressionCargoSupportLogic": {"MaterializeDeferredCargo", "MaterializeTakeoverProgression", "ValidateDeferredCargoPlunderHistory", "MaterializeCombatRewards", "MaterializePendingRewards", "MaterializeBossRewards"},
    "ExplorationCheckpointStorageLogic": {"ExpandRunRecords", "RunRecordReferences"},
    "PlayerRunStateComponent": {"ReconcileMemberIdentities", "CancelBeforeFirstAction", "Failure"},
    "PlayerRunStateSupportLogic": {"SupportCancelBeforeFirstAction"},
    "CharacterDataComponent": {"ClearRunLock"},
    "ExplorationBattleReplayPersistenceLogic": {"Prepare"},
}.items():
    t.base.base.extend(name, methods)
for method in ("Load", "Save", "Delete"):
    g._ExplorationCheckpointStorageLogic[method] = checkpoint_storage_port[method]
lua.execute("""
local actualRewardRefund=resources.RefundConsumedRewardCharge
function resources:RefundConsumedRewardCharge(consume,refund,now)
 refundCalls=refundCalls+1
 return actualRewardRefund(self,consume,refund,now)
end
function cancellationFixture(origin,mode,recovery,progressed)
 setupTakeover(origin=="LEAGUE" and "LEAGUE" or "NORMAL","SUCCESS",false)
 local session=checkpointRecords["checkpoint:live"]
 -- Initial producer contract: BuildInitialRunState/BuildInitialParty and
 -- CreateFrozenSession leave turn/commandIndex zero and exactly one START trace.
 session.run.turn=0;session.run.decisionTrace={{turn=0,partyId="SYSTEM",command="AUTO_START"}}
 session.run.parties.P01.commandIndex=0
 session.run.parties.P01.pendingActivity={kind="NONE"}
 session.run.parties.P01.pendingEncounter={kind="NONE"}
 for _,snap in ipairs(session.run.parties.P01.snapshots) do snap.displayName="Fixture";snap.baseName="Fixture" end
 assert(takeoverRequest().ok,"authored handoff failed")
 local active=runState:CreateWorkingCopy()
 if origin=="MANUAL" then
  -- Initial manual dispatch control; full dispatch generation is outside this test.
  active.run.transferredFromAuto=nil;active.run.startActionId="first-start"
  active.run.entryChargeOperationId="manual-charge:first-start"
  active.run.manual.decisionTrace={{turn=0,partyId="SYSTEM",command="RUN_START"}}
  local rd=resources:CreateWorkingCopy()
  rd.energy.current=100;rd.energy.nextRechargeAtUtcMs=0
  rd.appliedOps={schemaVersion=1};rd.appliedOpOrder={"__ORDER_SENTINEL__"}
  rd.energySpendAmounts={schemaVersion=1};rd.energyRefunds={schemaVersion=1}
  resources:ReplaceData(rd)
  assert(resources:ConsumeRewardCharge("manual-charge:first-start",100000).ok)
 end
 active.run.manual.layoutRecoveryRequired=recovery
 if progressed then active.run.manual.turn=1 end
 runState:ReplaceData(active)
 opening=takeoverPayloads();durable=copy(opening)
 refundCalls=0;transacts={};failureMode=mode;blockedReason=""
 storage.TransactSetAndWait=function(_,values)
  local keys={};for key in pairs(values) do table.insert(keys,key) end;table.sort(keys)
  assert(#keys==3 and values.ActiveRun and values.Characters and values.Resources,
   "cancel must atomically save run, locks and resources")
  assert(not values.PendingJobs and not values.League and not values.Inventory)
  table.insert(transacts,keys)
  if failureMode=="REJECT" then return 1000006,{} end
  for key,value in pairs(values) do durable[key]=value end
  if failureMode=="ACK_MISSING" then return 0,{"ActiveRun"} end
  return 0,keys
 end
end
function cancelManual()
 return takeoverRequest("CANCEL_RUN","cancel-action",1)
end
function assertCancelled(recovery,origin)
 local active=runState:CreateWorkingCopy()
 assert(active.state=="NONE" and active.run.runId=="")
 assert(active.lastActionKind==(recovery and "DISCARD_RECOVERY_RUN" or "CANCEL_BEFORE_FIRST_ACTION"))
 assert(active.lastActionId=="cancel-action")
 assert(resources:CreateWorkingCopy().energy.current==100)
 local consume=origin=="MANUAL" and "manual-charge:first-start" or "auto-energy:prior-start"
 assert(resources:CreateWorkingCopy().energyRefunds[consume]=="manual-charge-cancel:takeover-job")
 for _,ch in ipairs(characters:CreateWorkingCopy().characters) do assert(ch.runLockId=="") end
 assert(pending.PayloadJson==opening.PendingJobs and league.PayloadJson==opening.League)
 assert(inventory.PayloadJson==opening.Inventory)
 assertTakeoverPayloads(durable)
end
""")

class TakeoverCancelRegression(unittest.TestCase):
    def test_healthy_handoff_never_refunds_or_reaches_storage(self):
        for origin in ("AUTO", "LEAGUE"):
            for mode in ("SUCCESS", "REJECT", "ACK_MISSING"):
                with self.subTest(origin=origin, mode=mode):
                    g.origin, g.mode = origin, mode
                    lua.execute("""
                        cancellationFixture(origin,mode,false,false)
                        local result=cancelManual()
                        assert(not result.ok and result.code=="FIRST_ACTION_ALREADY_TAKEN",
                            "healthy handoff cancelled: "..tostring(result.code))
                        assertTakeoverPayloads(opening)
                        assert(refundCalls==0 and #transacts==0)
                        freshTakeoverLoad();failureMode="SUCCESS"
                        local retry=cancelManual()
                        assert(not retry.ok and retry.code=="FIRST_ACTION_ALREADY_TAKEN")
                        assertTakeoverPayloads(opening)
                        assert(refundCalls==0 and #transacts==0)
                    """)

    def check_allowed_cancel(self, origin, recovery, mode):
        g.origin, g.recovery, g.mode = origin, recovery, mode
        lua.execute("""
            cancellationFixture(origin,mode,recovery,false)
            local first=cancelManual()
            if mode=="SUCCESS" then
                assert(first.ok);assertCancelled(recovery,origin)
            else
                assert(not first.ok and first.code=="SAVE_FAILED")
                assertTakeoverPayloads(opening)
                assert(not manager.RequestReady and blockedReason=="ATOMIC_COMMIT_UNCERTAIN")
                if mode=="REJECT" then
                    for key,value in pairs(durable) do assert(value==opening[key]) end
                else
                    assert(_HttpService:JSONDecode(durable.ActiveRun).state=="NONE")
                    assert(_HttpService:JSONDecode(durable.Resources).energy.current==100)
                end
            end
            freshTakeoverLoad();failureMode="SUCCESS"
            assert(cancelManual().ok);assertCancelled(recovery,origin)
            local refunds=refundCalls;local before=takeoverPayloads()
            assert(cancelManual().ok);assertTakeoverPayloads(before)
            assert(refundCalls==refunds,"duplicate cancellation refunded twice")
            -- Existing requiresSave recovery intentionally confirms three domains again.
            assert(#transacts==3)
        """)

    def test_initial_manual_cancel_preserves_failure_and_reload_retry_contract(self):
        for mode in ("SUCCESS", "REJECT", "ACK_MISSING"):
            with self.subTest(mode=mode):
                self.check_allowed_cancel("MANUAL", False, mode)

    def test_explicit_layout_recovery_exit_remains_available(self):
        for origin in ("MANUAL", "AUTO"):
            for mode in ("SUCCESS", "REJECT", "ACK_MISSING"):
                with self.subTest(origin=origin, mode=mode):
                    self.check_allowed_cancel(origin, True, mode)

    def test_initial_manual_after_first_action_still_rejected(self):
        lua.execute("""
            cancellationFixture("MANUAL","SUCCESS",false,true)
            local result=cancelManual()
            assert(not result.ok and result.code=="FIRST_ACTION_ALREADY_TAKEN")
            assertTakeoverPayloads(opening)
            assert(refundCalls==0 and #transacts==0)
        """)

if __name__ == "__main__":
    unittest.main(verbosity=2)

