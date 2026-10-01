"""Resolved combat injuries survive abandon atomically; rewards and RAM flags do not change."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw'))
from mlua_test_harness import create_harness
h=create_harness()
for name in ['MasterDataValueLogic','CharacterPersistencePolicyLogic','SettlementRewardPolicyLogic','SettlementRewardSupportLogic','PersistenceUnitOfWorkLogic']:
    h.load_class(name)
h.load_class('CharacterDataComponent', {'CreateWorkingCopy','ReplaceData','RestorePayload','ClearRunLock'})
h.load_class('PlayerRunStateComponent', {'GetData','CreateWorkingCopy','RestorePayload','EnsureEphemeralRuntimeState','IsEphemeralHeader','GetEphemeralRuntimeData','GetAuthoritativeRunData','CreateEphemeralRuntimeWorkingCopy','PrepareEphemeralAbandon','PrepareEphemeralDisconnectAbandon','FinalizeEphemeralAbandon','ReleaseEphemeralRuntime','Failure'})
h.load_class('ManualExplorationApplicationLogic', {'ManualCommand','Failure','Result'})
h.load_class('PlayerSaveCoordinatorComponent', {'AbandonEphemeralActiveOnLeave'})
h.load_class('PlayerBootstrapLogic', {'BuildLeaveLeagueHooks'})
h.lua.execute(r'''
_PersistenceRuntimePolicyCatalogLogic={GetInteger=function() return 256 end}
_PersistencePayloadCacheLogic={Resolve=function(self,key,raw) return _HttpService:JSONDecode(raw) end}
_ExplorationResultCodecLogic={Result=function(self,result) return result end,
 Failure=function(self,code,key,version) return {ok=false,code=code,version=version} end}
_RequestPayloadCodecLogic={ValidateExplorationCommand=function() return {ok=true} end}
_PersistenceDomainRegistryLogic={ActiveRunKey='ActiveRun',CharactersKey='Characters',PendingJobsKey='PendingJobs',
 GetDescriptor=function(self,key) return {componentType=({ActiveRun='script.PlayerRunStateComponent',Characters='script.CharacterDataComponent',PendingJobs='script.PendingJobComponent'})[key]} end}
_PersistenceHooksLogic={SaveCoordinatorState=function() return {present=true,writeInProgress=false} end}
_UtilLogic={NewGuid=function() return 'probe' end}
_PendingJobSupportLogic={SupportPrepareEphemeralDisconnectAbandon=function() return {ok=true,changed=false,removed={}} end}
_LeagueApplicationLogic={ResolveEntryAfterAbandon=function() return {ok=true} end}
local chars=_CharacterDataComponent
local state=_PlayerRunStateComponent
state.Success=function(self,run,version,mutated) return {ok=true,run=run,version=version,mutated=mutated} end
local pending={PayloadJson='{}',RestorePayload=function(self,p) self.PayloadJson=p end,BuildSupportHandle=function(self) return self end}
local manager={LoadComplete=true,LoadSucceeded=true,fail=false,saveCount=0,
 MarkDomainsDirty=function() end,
 SaveDomainsAtomicAndWait=function(self,keys,reason)
   self.saveCount=self.saveCount+1
   assert(chars:CreateWorkingCopy().characters[1].injury.severity=='HEAVY')
   assert(state:GetData().state=='NONE')
   return not self.fail
 end}
local owner={PlayerComponent={ProfileCode='profile'}}
function owner:GetComponent(name)
 return ({['script.PlayerRunStateComponent']=state,['script.CharacterDataComponent']=chars,
 ['script.PlayerDBManagerComponent']=manager,['script.PendingJobComponent']=pending})[name]
end
_PlayerSaveCoordinatorComponent.Entity=owner
local function setup(mode)
 state._T={ephemeralRuns={}}
 local runtime={schemaVersion=1,dataVersion=1,version=4,state='ACTIVE_WAITING_INPUT',lastActionId='battle-ack',
   run={runId='run-injury',ownerProfileCode='profile',state='ACTIVE_WAITING_INPUT',version=4,
   rewardMode=mode or 'STANDARD',memberIds={'c1'},manual={resolvedCombatInjuries={
   a={characterId='c1',severity='HEAVY',cause='MONSTER_DEFEAT'},
   b={characterId='outsider',severity='HEAVY',cause='MONSTER_DEFEAT'}}}}}
 state._T.ephemeralRuns['run-injury']={data=runtime}
 state:RestorePayload(_HttpService:JSONEncode({schemaVersion=1,dataVersion=1,version=4,state=runtime.state,ownerProfileCode='profile',
 run={runId='run-injury',storageModel='EPHEMERAL_RUN_V1',state=runtime.state,squadId='s1',memberIds={'c1'}}}))
 chars:ReplaceData({schemaVersion=1,dataVersion=1,characters={{characterId='c1',runLockId='run-injury',injury={severity='NONE'},exp=77},
   {characterId='outsider',injury={severity='NONE'},exp=31}}})
 manager.fail=false
 return runtime
end
local function abandon(version,command)
 return _ManualExplorationApplicationLogic:ManualCommand(owner,'run-injury',command or 'ABANDON_RUN','',version or 4,'abandon-1',nil)
end
local live=setup()
local oldChars,oldHeader=chars.PayloadJson,state.PayloadJson
assert(abandon(3).code=='VERSION_CONFLICT')
assert(chars.PayloadJson==oldChars and state.PayloadJson==oldHeader)
owner.PlayerComponent.ProfileCode='other'
assert(abandon().code=='NOT_OWNER')
owner.PlayerComponent.ProfileCode='profile'
manager.fail=true
assert(abandon().code=='SAVE_FAILED')
assert(chars.PayloadJson==oldChars and state.PayloadJson==oldHeader)
assert(live.run.manual.resolvedCombatInjuries.a.applied==nil)
assert(state:GetEphemeralRuntimeData('run-injury')==live)
manager.fail=false
assert(abandon().ok)
local saved=chars:CreateWorkingCopy()
assert(saved.characters[1].injury.severity=='HEAVY')
assert(saved.characters[1].runLockId=='')
assert(saved.characters[1].exp==77 and saved.characters[2].exp==31)
assert(saved.characters[2].injury.severity=='NONE')
assert(state:GetEphemeralRuntimeData('run-injury')==nil)
assert(live.run.manual.resolvedCombatInjuries.a.applied==nil)
-- Exactly-once replay cannot injure an already healed character again.
saved.characters[1].injury={severity='NONE'}; chars:ReplaceData(saved)
assert(_SettlementRewardSupportLogic:SupportApplyAbandonedCombatInjuries(live.run,chars)==0)
assert(chars:CreateWorkingCopy().characters[1].injury.severity=='NONE')
-- Cancel alias, practice exemption, and a run without injury outcomes.
setup(); assert(abandon(4,'CANCEL_RUN').ok)
setup('PRACTICE'); manager.SaveDomainsAtomicAndWait=function() return true end
assert(abandon().ok and chars:CreateWorkingCopy().characters[1].injury.severity=='NONE')
live=setup(); live.run.manual.resolvedCombatInjuries={}
assert(abandon().ok and chars:CreateWorkingCopy().characters[1].injury.severity=='NONE')
-- Existing heavy treatment must not restart, even if the run contains a lesser injury.
live=setup(); live.run.manual.resolvedCombatInjuries.a.severity='LIGHT'
local data=chars:CreateWorkingCopy(); data.characters[1].injury={severity='HEAVY',healCompleteAtUtcMs=12345}; chars:ReplaceData(data)
assert(abandon().ok)
assert(chars:CreateWorkingCopy().characters[1].injury.healCompleteAtUtcMs==12345)
-- Leave uses the real application-injected hook BEFORE committing and releasing RAM.
live=setup()
local hooks=_PlayerBootstrapLogic:BuildLeaveLeagueHooks(owner)
local left=_PlayerSaveCoordinatorComponent:AbandonEphemeralActiveOnLeave(hooks)
assert(left.ok and left.manual.injuryCount==1)
assert(chars:CreateWorkingCopy().characters[1].injury.severity=='HEAVY')
assert(chars:CreateWorkingCopy().characters[2].injury.severity=='NONE')
assert(state:GetEphemeralRuntimeData('run-injury')==nil)
''')
print('PASS: abandon/cancel/leave preserve confirmed injuries; ownership/version/save rollback, retry, practice, membership, no reward, treatment and idempotence verified')
