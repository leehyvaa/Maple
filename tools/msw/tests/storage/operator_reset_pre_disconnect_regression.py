"""Exercise pre-disconnect reset backup ordering with native IO replaced by ports."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'ui'))
from operator_ui_fixture import bind_handlers

h = create_harness()
h.load_class('OperatorAccountResetPreparationLogic')
h.load_class('OperatorAccountResetLogic', {'KickForReset', 'Park', 'FindOwner'})
h.load_class('PlayerSaveCoordinatorComponent', {'RunAccountOperation', 'GetBlockedDomains'})
h.load_class('PlayerRunStateComponent', {'OnUpdate'})
h.lua.execute(r'''
local prep,reset=_OperatorAccountResetPreparationLogic,_OperatorAccountResetLogic
local events,job,save,owner,backupOk,flushOk,conflict,cancelDuringWait,allowed
local function record(value) table.insert(events,value) end
Environment.IsPublishedPlay=function()return true end
KickReason={WorldContent=1}
local manager={_T={},RequestReady=true,BlockUnsafeSaves=function()error('unexpected unsafe save')end}
_DiagnosticLogLogic={BeginStorageObservation=function()end,FinishStorageObservation=function()end}
reset.GetPolicy=function()return {OPS_RESET_KICK_DELAY_SECONDS=1.5}end
_OperatorFeatureGateSupportLogic={IsEnabled=function()return true end}
_OperatorRosterStorageLogic={Resolve=function(_,user,profile)
 assert(user=='operator' and profile=='operator-profile')
 return {ok=allowed,code='FORBIDDEN',entry={capabilities={ACCOUNT_RESET=true}}}
end}
_OperatorAuthorizationLogic={CapabilitiesForEntry=function(_,entry)return entry.capabilities end}
reset.Backup=function()
 assert(save.OperationInProgress,'backup must hold target operation')
 assert(save._T.resetBackupPreparing,'background run clock must be paused during backup')
 _PlayerRunStateComponent.Entity=owner
 _PlayerRunStateComponent.IsServer=function()return true end
 _PlayerRunStateComponent.GetData=function()error('run clock advanced during reset backup')end
 _PlayerRunStateComponent.PayloadJson='SHARED_INCREMENTAL_V1'
 _PlayerRunStateComponent:OnUpdate(1)
 record('backup');return {ok=backupOk,code='BACKUP_DEFERRED',backupId='confirmed-copy',mode='COLLECTOR'}
end
_OperatorOperationStorageLogic={JobKey=function(_,id)return id end,
 Read=function()return {ok=true,data=job,raw='raw'}end,
 Transition=function(_,key,raw,value)
  if conflict then return {ok=false,code='STORAGE_CONFLICT'}end
  job=value;record('state:'..job.state);return {ok=true}
 end}
prep.Notify=function(_,j,stage)record(stage)end
reset.Execute=function(_,target,j,raw)
 assert(save.OperationInProgress,'reset must still hold the target operation')
 assert(j.preDisconnectBackup.id=='confirmed-copy','reset cannot precede backup ACK')
 record('apply');j.state='COMPLETED'
 return {ok=true,code='COMPLETED',operationId=j.id,accountApplied=true,effectState='COMPLETED'}
end
_UserService={GetUserEntityByUserId=function()return owner end,KickUser=function()
 assert(not save.OperationInProgress,'leave-save must not wait on the reset callback')
 assert(save._T.resetBackupReady==true)
 assert(job.preDisconnectBackup.id=='confirmed-copy')
 record('kick')
end}
wait=function()
 assert(save.OperationInProgress,'success-message delay must keep gameplay serialized')
 record('wait');if cancelDuringWait then job.state='CANCELED'end
end
local function setup()
 manager._T={};manager.RequestReady=true
 events={};backupOk=true;flushOk=true;conflict=false;cancelDuringWait=false;allowed=true
 job={id='operation',action='RESET_ACCOUNT',targetProfileCode='target',actorUserId='operator',actorProfileCode='operator-profile',
  state='BACKUP_PENDING',revision=1,plan={resetEpoch=1,scopes={'ALL'}}}
 save={_T={},Closing=false,OperationInProgress=false,WriteInProgress=false,
  RunAccountOperation=_PlayerSaveCoordinatorComponent.RunAccountOperation,
  GetBlockedDomains=_PlayerSaveCoordinatorComponent.GetBlockedDomains,
  SaveAtomicAndWait=function()assert(save.OperationInProgress);record('flush');return flushOk end}
 owner={PlayerComponent={ProfileCode='target',UserId='user'},GetComponent=function(_,n)
  if n=='script.PlayerSaveCoordinatorComponent'then return save end
  if n=='script.PlayerDBManagerComponent'then return manager end
  if n=='script.PlayerCoreDataComponent'then return {GetData=function()return {resetEpoch=1,publicOwnerId='public'}end}end
 end}
 save.Entity=owner;_UserService.UserEntities={Values={owner}}
end
local function absent(value)for _,v in ipairs(events)do assert(v~=value,value..' must not occur')end end
setup();local r=prep:Start(job)
assert(r.ok and r.delivery=='KICK_SCHEDULED')
assert(table.concat(events,',')=='BACKUP_IN_PROGRESS,flush,backup,state:WAITING_TARGET,BACKUP_READY,wait,apply,RESET_FINISHED,kick',table.concat(events,','))
assert(not manager.RequestReady and manager._T.accountResetDisconnectPending)
assert(not save.OperationInProgress and save._T.resetBackupReady==nil and save._T.resetBackupPreparing==nil)
setup();backupOk=false;r=prep:Start(job)
assert(not r.ok and job.state=='BACKUP_FAILED');absent('kick');assert(not save.OperationInProgress and save._T.resetBackupPreparing==nil)
setup();flushOk=false;r=prep:Start(job)
assert(not r.ok and job.state=='BACKUP_FAILED');absent('backup');absent('kick')
setup();conflict=true;r=prep:Start(job);assert(not r.ok and r.code=='OPERATION_OUTCOME_UNKNOWN');absent('kick');absent('BACKUP_READY')
setup();cancelDuringWait=true;r=prep:Start(job);assert(not r.ok and r.code=='CANCELED');absent('kick')
setup();allowed=false;r=prep:Start(job);assert(not r.ok);absent('flush');absent('backup');absent('kick')
setup();assert(reset:KickForReset(owner)=='BACKUP_REQUIRED');absent('kick')
setup();local nativeLookup=_UserService.GetUserEntityByUserId
_UserService.GetUserEntityByUserId=function(_,id)if id=='operator'then error('actor cannot be required on target instance')end return owner end
assert(prep:RequireStoredActor(job).ok,'stored authorized actor must work across instances')
allowed=false;assert(prep:RequireStoredActor(job).code=='OPERATOR_FORBIDDEN','revocation must still be enforced')
_UserService.GetUserEntityByUserId=nativeLookup
-- A timed-out duplicate waiter must not unfreeze or fail the active preparation.
setup();local held={};save.OperationInProgress=true
save._T.resetBackupPreparing=held;save._T.resetBackupReady=true
r=prep:Start(job)
assert(not r.ok and r.code=='ACCOUNT_BUSY' and job.state=='BACKUP_PENDING')
assert(save._T.resetBackupPreparing==held and save._T.resetBackupReady==true)
absent('backup');absent('BACKUP_FAILED');absent('BACKUP_IN_PROGRESS');absent('kick')
-- Failure is durably stopped while the operation still owns the account.
setup();backupOk=false
local originalRead=_OperatorOperationStorageLogic.Read
_OperatorOperationStorageLogic.Read=function()
 assert(save.OperationInProgress,'failure reconciliation ran after releasing account ownership')
 return originalRead()
end
r=prep:Start(job);assert(not r.ok and job.state=='BACKUP_FAILED')
_OperatorOperationStorageLogic.Read=originalRead
-- Explicit retry for an offline target must re-arm BACKUP_FAILED, then send the exact operation id.
setup();job.state='BACKUP_FAILED';job.lastError='BACKUP_DEFERRED'
_UserService.UserEntities.Values={}
reset.NotifyOtherInstances=function(_,profile,id)assert(profile=='target' and id=='operation');record('hint')end
r=prep:Start(job)
assert(r.ok and job.state=='BACKUP_PENDING' and job.lastError=='' and job.revision==2)
assert(table.concat(events,',')=='state:BACKUP_PENDING,hint')
setup();job.state='BACKUP_FAILED';_UserService.UserEntities.Values={};conflict=true
r=prep:Start(job);assert(not r.ok and r.code=='STORAGE_CONFLICT');absent('hint')
-- Stale cross-instance failure and progress messages must not overwrite durable success/terminal states.
setup();local progress=0
_OperatorAccountFieldCatalogLogic={IsOperationId=function()return true end}
_OperatorOperationPresenterLogic={PublishResetProgress=function()progress=progress+1 end}
local hint={TargetUserId='operator',OperationId='operation',ProgressStage='BACKUP_FAILED',ProgressCode='old'}
job.state='WAITING_TARGET';job.preDisconnectBackup={id='confirmed-copy'}
prep:ReceiveHint(hint);assert(progress==0)
hint.ProgressStage='BACKUP_READY';prep:ReceiveHint(hint);assert(progress==1)
job.state='CANCELED';prep:ReceiveHint(hint);assert(progress==1)
hint.ProgressStage='BACKUP_READY_MAKER';prep:ReceiveHint(hint);assert(progress==1)
job.state='BACKUP_FAILED';hint.ProgressStage='BACKUP_IN_PROGRESS';prep:ReceiveHint(hint);assert(progress==1)
setup();Environment.IsPublishedPlay=function()return false end;r=prep:Start(job)
assert(r.ok and r.delivery=='RELOGIN_REQUIRED');absent('kick');absent('wait')
reviewOwner,reviewSave,reviewJob=owner,save,job
''')
h.load_class('OperatorOperationRecoveryLogic')
storage_port = h.lua.globals()._OperatorOperationStorageLogic
h.lua.globals().testReadInbox = h.load_class('OperatorOperationStorageLogic', {'ReadInbox'}).ReadInbox
h.lua.globals()._OperatorOperationStorageLogic = storage_port
bind_handlers(h, 'OperatorOperationRecoveryLogic')
h.lua.execute(r'''
local calls=0
_OperatorAccountResetPreparationLogic.Start=function()calls=calls+1 end
_OperatorFeatureGateSupportLogic={IsEnabled=function()return true end}
_OperatorOperationStorageLogic.InboxKey=function()return 'inbox'end
_OperatorOperationStorageLogic.ReadInbox=testReadInbox
_OperatorOperationStorageLogic.Read=function(_,key)
 if key=='inbox'then return {ok=true,data={kind='DE_OPERATOR_INBOX',schemaVersion=1,profileCode='target',operationIds={'operation'}}}end
 return {ok=true,data=reviewJob}
end
local hint={PolicyKey='OPERATOR_PLAYER_ACTION',TargetUserId='user',OperationId='different-operation'}
reviewJob.state='BACKUP_PENDING'
_OperatorOperationRecoveryLogic:OnOperatorHint(hint);assert(calls==0,'an unrelated operator hint restarted this reset')
hint.OperationId='operation';reviewJob.state='BACKUP_FAILED'
_OperatorOperationRecoveryLogic:OnOperatorHint(hint);assert(calls==0,'a stale reset hint retried failed work')
reviewJob.state='BACKUP_PENDING'
_OperatorOperationRecoveryLogic:OnOperatorHint(hint);assert(calls==1)
hint.TargetUserId='';hint.TargetProfileCode='target'
_OperatorOperationRecoveryLogic:OnOperatorHint(hint);assert(calls==2,'profile-routed remote targets need no actor-local UserId')
''')
h.load_class('OperatorAccountResetUILogic', {'ReceiveProgress', 'ShowOperation', 'PresentAccountBlock'})
h.load_class('OperatorCommandWaitLogic')
h.load_class('AccountMaintenanceOverlayLogic')
h.lua.execute(r'''
local ui=_OperatorAccountResetUILogic
_UIScreenStateLogic={AccountMaintenanceBlocked=false}
_UIPresentationOverlayOrderLogic={EnsureGlobalOrder=function()return true end}
ui.AccountBlocker={Enable=false};ui.AccountBlockerText={Text=''}
_AccountMaintenanceOverlayLogic.Blocker=ui.AccountBlocker
_AccountMaintenanceOverlayLogic.Message=ui.AccountBlockerText
local text=''
ui.C=function(_,key)return key end
ui.IsVisible=function()return true end
ui.RequestTimeoutSeconds=0
ui.CommitRequest='same-request'
ui.ReviewedTarget='target'
ui.OperationId=''
_OperationsPolicyCatalogLogic={GetRules=function()return {OPS_UI_RESET_TIMEOUT_SECONDS=60}end}
_OperatorWorkspaceViewSupportLogic={SetText=function(_,path,value)text=value end}
ui.SetError=function()end
_UserService={LocalPlayer={PlayerComponent={ProfileCode='target'}}}
ui.RequestWaitScope.operatorIntents={CommitRequest={id='same-request',actor=_UserService.LocalPlayer,
 ports={businessId='operation',targetProfileCode='target',current=function()return true end}}}
local duration=0
_ToastPresenterLogic={Clear=function()end,ShowText=function(_,message,args,severity,key,seconds)duration=seconds end}
ui:ReceiveProgress('operation','target','BACKUP_IN_PROGRESS','')
assert(text=='backup_in_progress' and duration==2 and ui.RequestTimeoutSeconds==60)
assert(ui.OperationId=='operation' and ui.CommitRequest=='same-request','progress must not consume the final response')
ui:ReceiveProgress('operation','target','PREPARATION_UNKNOWN','')
assert(text=='preparation_unknown','uncertain pause cannot be labeled stopped')
ui.Render=function()end
ui:ShowOperation({operationId='operation',effectState='BACKUP_PENDING'},true,'BACKUP_PENDING')
assert(text=='preparation_unknown','a delayed initial pending reply overwrote newer progress')
assert(_UIScreenStateLogic.AccountMaintenanceBlocked and ui.AccountBlocker.Enable)
ui:ReceiveProgress('stale-operation','target','BACKUP_FAILED','OLD')
assert(_UIScreenStateLogic.AccountMaintenanceBlocked,'a different operation cannot dismiss the blocker')
ui:ReceiveProgress('operation','target','RESET_FINISHED','')
assert(_UIScreenStateLogic.AccountMaintenanceBlocked,'published success stays blocked until disconnect')
ui:ShowOperation({operationId='operation',effectState='BACKUP_PENDING'},true,'BACKUP_PENDING')
assert(text=='reset_finished','a delayed accepted reply overwrote completed reset progress')
ui:ReceiveProgress('operation','target','RESET_FINISHED_MAKER','')
ui:ShowOperation({operationId='operation',effectState='BACKUP_PENDING'},true,'BACKUP_PENDING')
assert(text=='reset_finished_maker','a delayed accepted reply overwrote Maker completion')
assert(not _UIScreenStateLogic.AccountMaintenanceBlocked)
ui:ReceiveProgress('operation','target','BACKUP_IN_PROGRESS','')
ui:ReceiveProgress('operation','target','BACKUP_FAILED','FAILED')
assert(not _UIScreenStateLogic.AccountMaintenanceBlocked and not ui.AccountBlocker.Enable)
''')
h2=create_harness()
h2.load_class('OperatorAccountResetLogic', {'OnAccountLogin', 'KickForReset'})
h2.load_class('PlayerSaveCoordinatorComponent', {'FlushOnLeave', 'CanWriteDomains', 'GetBlockedDomains'})
h2.lua.globals().testReadInbox = h2.load_class('OperatorOperationStorageLogic', {'ReadInbox'}).ReadInbox
h2.lua.execute(r'''
local reset=_OperatorAccountResetLogic
local events={}
local function record(s)table.insert(events,s)end
local job={id='login-reset',action='RESET_ACCOUNT',state='BACKUP_PENDING',targetProfileCode='target'}
local manager={_T={},RequestReady=false,IsLoading=true,LoadSucceeded=true,LoadComplete=true}
local save={_T={},RecoveryTimerId=0,Closing=false,WriteInProgress=false,OperationInProgress=false,
 CanWriteDomains=_PlayerSaveCoordinatorComponent.CanWriteDomains,
 GetBlockedDomains=_PlayerSaveCoordinatorComponent.GetBlockedDomains,
 FenceEphemeralTerminalsOnLeave=function()return{ok=true}end,
 TrySettleFencedEphemeralRuns=function()end,AbandonEphemeralActiveOnLeave=function()return{ok=true}end,
 SaveDirtyAndWait=function()record('leave-save');return true end}
local owner={PlayerComponent={ProfileCode='target',UserId='user'},GetComponent=function(_,kind)
 if kind=='script.PlayerDBManagerComponent'then return manager end
 if kind=='script.PlayerSaveCoordinatorComponent'then return save end
end}
save.Entity=owner
_OperatorFeatureGateSupportLogic={IsEnabled=function()return true end}
_OperationalFlagLogic={LastVerifiedAt=1}
_OperatorOperationStorageLogic={InboxKey=function()return'inbox'end,JobKey=function()return'job'end,
 ReadInbox=testReadInbox,
 Read=function(_,key)return{ok=true,raw='raw',data=key=='inbox'and{kind='DE_OPERATOR_INBOX',schemaVersion=1,profileCode='target',operationIds={'login-reset'}}or job}end}
_OperatorAccountResetPreparationLogic={RequireStoredActor=function()return{ok=true}end,
 Notify=function(_,j,stage)record(stage)end}
reset.GetPolicy=function()return{OPS_RESET_KICK_DELAY_SECONDS=1.5}end
reset.Execute=function()
 assert(save.OperationInProgress and save._T.resetBackupPreparing)
 assert(not manager.RequestReady,'login must not admit gameplay before applying reset')
 record('apply');return{ok=true,accountApplied=true}
end
Environment.IsPublishedPlay=function()return true end
KickReason={WorldContent=1}
wait=function()record('success-delay')end
_UserService={GetUserEntityByUserId=function()return owner end,KickUser=function()
 assert(not save.OperationInProgress and manager._T.accountResetDisconnectPending)
 record('kick')
 assert(_PlayerSaveCoordinatorComponent.FlushOnLeave(save,{}),'leave must not wait for the login that kicked it')
end}
reset:OnAccountLogin(owner)
assert(table.concat(events,',')=='BACKUP_IN_PROGRESS,apply,RESET_FINISHED,success-delay,kick,leave-save',table.concat(events,','))
assert(save._T.resetBackupPreparing==nil and not save.OperationInProgress and not manager.RequestReady)
''')
print('PASS pre-disconnect backup ordering, failure/cancel/no-ACK no-kick, leave-save boundary, Maker replay')
