"""A cancelled/abandoned first STANDARD run still opens the tutorial's first-expedition achievement (2026-10-16).

Only that one-time eligibility is recorded, in the same atomic abandon save; accounts that already hold the
eligibility or the claim add no extra domain write, and practice runs never qualify.
"""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw'))
from mlua_test_harness import create_harness
h=create_harness()
for name in ['MasterDataValueLogic','CharacterPersistencePolicyLogic','SettlementRewardPolicyLogic','SettlementRewardSupportLogic','PersistenceUnitOfWorkLogic']:
    h.load_class(name)
h.load_class('CharacterDataComponent', {'CreateWorkingCopy','ReplaceData','RestorePayload','ClearRunLock'})
h.load_class('PlayerRunStateComponent', {'GetData','CreateWorkingCopy','RestorePayload','EnsureEphemeralRuntimeState','IsEphemeralHeader','GetEphemeralRuntimeData','GetAuthoritativeRunData','CreateEphemeralRuntimeWorkingCopy','PrepareEphemeralAbandon','FinalizeEphemeralAbandon','ReleaseEphemeralRuntime','Failure'})
h.load_class('PlayerResourceComponent', {'GetData','CreateWorkingCopy','ReplaceData','RestorePayload'})
h.load_class('ManualExplorationApplicationLogic', {'ManualCommand','Failure','Result'})
h.lua.execute(r'''
_PersistenceRuntimePolicyCatalogLogic={GetInteger=function() return 256 end}
_PersistencePayloadCacheLogic={Resolve=function(self,key,raw) return _HttpService:JSONDecode(raw) end}
_ExplorationResultCodecLogic={Result=function(self,result) return result end,
 Failure=function(self,code,key,version) return {ok=false,code=code,version=version} end}
_RequestPayloadCodecLogic={ValidateExplorationCommand=function() return {ok=true} end}
_PersistenceDomainRegistryLogic={ActiveRunKey='ActiveRun',CharactersKey='Characters',ResourcesKey='Resources',
 GetDescriptor=function(self,key) return {componentType=({ActiveRun='script.PlayerRunStateComponent',
 Characters='script.CharacterDataComponent',Resources='script.PlayerResourceComponent'})[key]} end}
_UtilLogic={NewGuid=function() return 'probe' end}
_PersistenceHooksLogic={SaveCoordinatorState=function() return {present=true,writeInProgress=false} end}
_LeagueApplicationSupportLogic={ResolveManualAbandonMatch=function() return {ok=true} end}
chars,state,resources=_CharacterDataComponent,_PlayerRunStateComponent,_PlayerResourceComponent
state.Success=function(self,run,version,mutated) return {ok=true,run=run,version=version,mutated=mutated} end
manager={LoadComplete=true,LoadSucceeded=true,fail=false,saves={},MarkDomainsDirty=function() end,
 SaveDomainsAtomicAndWait=function(self,keys,reason) table.insert(self.saves,table.concat(keys,',')) return not self.fail end}
local owner={PlayerComponent={ProfileCode='profile'}}
function owner:GetComponent(name)
 return ({['script.PlayerRunStateComponent']=state,['script.CharacterDataComponent']=chars,
 ['script.PlayerResourceComponent']=resources,['script.PlayerDBManagerComponent']=manager})[name]
end
function setup(mode, resourceData)
 state._T={ephemeralRuns={}}
 local runtime={schemaVersion=1,dataVersion=1,version=4,state='ACTIVE_WAITING_INPUT',lastActionId='start',
   run={runId='run-first',ownerProfileCode='profile',state='ACTIVE_WAITING_INPUT',version=4,
   rewardMode=mode or 'STANDARD',memberIds={'c1'},manual={}}}
 state._T.ephemeralRuns['run-first']={data=runtime}
 state:RestorePayload(_HttpService:JSONEncode({schemaVersion=1,dataVersion=1,version=4,state=runtime.state,ownerProfileCode='profile',
 run={runId='run-first',storageModel='EPHEMERAL_RUN_V1',state=runtime.state,squadId='s1',memberIds={'c1'}}}))
 chars:ReplaceData({schemaVersion=1,dataVersion=1,characters={{characterId='c1',runLockId='run-first',injury={severity='NONE'}}}})
 resources:ReplaceData(resourceData or {schemaVersion=4,dataVersion=7,gold=50,rewardClaims={schemaVersion=1}})
 manager.fail=false manager.saves={}
end
function quit(command)
 return _ManualExplorationApplicationLogic:ManualCommand(owner,'run-first',command or 'ABANDON_RUN','',4,'quit-1',nil)
end
function eligible() local d=resources:GetData() return d.objectiveEligibility~=nil and d.objectiveEligibility.FIRST_NORMAL_ESCAPE==true end
''')


def run(lua):
    h.lua.execute(lua)


# A fresh beginner abandons the first STANDARD run: eligibility rides the one atomic abandon save.
run('''setup(); assert(quit().ok); assert(eligible())
 assert(resources:GetData().dataVersion==8 and resources:GetData().gold==50)
 assert(#manager.saves==1 and string.find(manager.saves[1],'Resources',1,true))''')
# A retry of the committed abandon is a duplicate and changes nothing further.
run('''local before=resources.PayloadJson; local again=quit(); assert(again.duplicate and resources.PayloadJson==before)''')
# Cancel before the first action is the same request family.
run('''setup(); assert(quit('CANCEL_RUN').ok and eligible())''')
# Already eligible or already claimed: no extra domain joins the save, nothing is rewritten.
run('''setup('STANDARD',{schemaVersion=4,dataVersion=7,gold=50,objectiveEligibility={schemaVersion=1,FIRST_NORMAL_ESCAPE=true}})
 local before=resources.PayloadJson; assert(quit().ok and resources.PayloadJson==before)
 assert(#manager.saves==1 and not string.find(manager.saves[1],'Resources',1,true))''')
run('''setup('STANDARD',{schemaVersion=4,dataVersion=7,gold=50,rewardClaims={schemaVersion=1,FIRST_NORMAL_ESCAPE=true}})
 local before=resources.PayloadJson; assert(quit().ok and resources.PayloadJson==before and not eligible())
 assert(not string.find(manager.saves[1],'Resources',1,true))''')
# Practice never qualifies.
run('''setup('PRACTICE'); assert(quit().ok and not eligible())''')
# A failed abandon save restores the resources payload together with the run.
run('''setup(); manager.fail=true; local before=resources.PayloadJson
 assert(quit().code=='SAVE_FAILED' and resources.PayloadJson==before and not eligible())''')
print('PASS: abandon/cancel open first-expedition eligibility once, atomically; eligible/claimed/practice unchanged; save failure rolls back')
