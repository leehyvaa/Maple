"""Authored Commit/Cancel/Resume/Recovery with explicit in-memory IO/auth ports.

No game database, assets, product sources or common tests are modified.
The only written file is this probe's sibling JSON evidence.
"""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[6]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness

FILES = [
    'RootDesk/MyDesk/Operator/Storage/OperatorOperationStorageLogic.mlua',
    'RootDesk/MyDesk/Operator/Application/OperatorOperationLogic.mlua',
    'RootDesk/MyDesk/Operator/Application/OperatorOperationRecoveryLogic.mlua',
    'RootDesk/MyDesk/Operator/Catalog/OperatorAccountFieldCatalogLogic.mlua',
    'tools/msw/mlua_test_harness.py',
]


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT).decode('utf-8').strip()


def hashes():
    return {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in FILES}


before, head_before = hashes(), git('rev-parse', 'HEAD')
h = create_harness()
h.load_class('MasterDataValueLogic', {'CopyJsonSafe'})
h.load_class('OperatorAccountFieldCatalogLogic')
h.load_class('OperatorOperationStorageLogic')
h.load_class('OperatorOperationLogic', {'Commit', 'Cancel', 'Resume', 'RequireReclaim', 'FindOwner', 'NotifyOtherInstances'})
h.load_class('OperatorOperationRecoveryLogic', {'OnAccountLogin'})
h.lua.execute('''
store = {}; audits = {}; casWrites = 0; nativeSets = 0; readKeys = {}; applyCalls = 0
now = 1000000
_UtcSchedulePolicyLogic = {NowUtcMs=function() return now end}
_OperatorAuthorizationLogic = {HasCapability=function() return true end}
_OperatorAccountFieldCatalogLogic.FeatureOn = function() return true end
_OperatorPlayerDirectoryLogic = {ObservedUserId=function() return '' end}
_UserService = {UserEntities={Values={}}}
DataStorageKeyInfo = function(key, version, tag) return {Key=key,Tag=tag} end
_SharedStorageLogic = {
  Get=function(_, name, key)
    table.insert(readKeys,key)
    return {ok=true,value=store[key] or '',stale=false}
  end,
  CompareAndSwap=function(_, name, key, expected, raw)
    if (store[key] or '') ~= expected then return {ok=false,conflict=true} end
    casWrites = casWrites + 1; store[key] = raw; return {ok=true}
  end
}
_DataStorageService = {GetGlobalDataStorage=function()
  return {SetByInfoAndWait=function(_,info,raw)
    nativeSets = nativeSets + 1; store[info.Key] = raw; return 0
  end}
end}
_OperatorAccountAuditStorageLogic = {
  ResolveActor=function() return {ok=true,profileCode='review-actor',displayName='review'} end,
  EventKey=function(_,op,phase,suffix) return phase..':'..op..':'..suffix end,
  ReadKey=function(_,actor,key) return {ok=true,missing=audits[key]==nil,value=audits[key] or ''} end,
  Append=function(_,actor,key,record)
    local raw = _HttpService:JSONEncode(record)
    if audits[key] and audits[key] ~= raw then return {ok=false,code='CONFLICT'} end
    audits[key] = raw; return {ok=true}
  end
}
ops = _OperatorOperationLogic
function commit(n)
  local id = 'review-operation-'..tostring(n)
  local preview = 'review-preview-'..tostring(n)
  ops.Previews[preview] = {actorUserId='actor-user',expires=now+10000,
    plan={action='RECLAIM_ASSETS',targetProfileCode='review-target',operationId=id,
      assets={{kind='GOLD',id='gold',quantity=1}},reason='Controlled review only',caseId='review-case',
      changes={},resetEpoch=0,highRisk=false,allowEquipped=false}}
  return ops:Commit('actor-user',{previewId=preview,clientActionId='review-client-'..tostring(n)})
end
for i=1,32 do
  local c=commit(i); assert(c.ok and c.code=='WAITING_TARGET')
  local canceled=ops:Cancel('actor-user',c.operationId,'Review cancellation')
  assert(canceled.ok and canceled.code=='CANCELED')
end
local inbox = _OperatorOperationStorageLogic:Read('inbox:review-target').data
assert(#inbox.operationIds==32)
local canceledCount=0
for _,id in ipairs(inbox.operationIds) do
  assert(_OperatorOperationStorageLogic:Read('op:'..id).data.state=='CANCELED')
  canceledCount=canceledCount+1
end
local failed=commit(33)
assert(not failed.ok and failed.code=='AUDIT_CAPACITY_EXCEEDED')
local orphan=_OperatorOperationStorageLogic:Read('op:review-operation-33')
assert(orphan.ok and not orphan.missing and orphan.data.state=='READY')
local repeated=commit(33)
assert(repeated.ok and repeated.effectState=='READY')
local linked=false
for _,id in ipairs(_OperatorOperationStorageLogic:Read('inbox:review-target').data.operationIds) do
  if id=='review-operation-33' then linked=true end
end
assert(not linked)
-- Recovery executes original code. Only ApplyReserved is an effect-counting port.
ops.ApplyReserved=function() applyCalls=applyCalls+1; return {ok=true} end
local save={RequestReady=false,Closing=false,WriteInProgress=false,OperationInProgress=false}
local owner={PlayerComponent={ProfileCode='review-target'},GetComponent=function() return save end}
readKeys={}
_OperatorOperationRecoveryLogic:OnAccountLogin(owner)
local orphanRead=false
for _,key in ipairs(readKeys) do if key=='op:review-operation-33' then orphanRead=true end end
assert(applyCalls==0 and not orphanRead and not save.OperationInProgress)
result={canceledOperations=canceledCount,inboxSize=#inbox.operationIds,
  thirtyThirdCode=failed.code,thirtyThirdOk=failed.ok,orphanState=orphan.data.state,
  sameClientRetryOk=repeated.ok,sameClientRetryCode=repeated.code,
  sameClientRetryEffectState=repeated.effectState,orphanLinked=linked,
  loginReadOrphan=orphanRead,loginApplyCalls=applyCalls,loginReadCalls=#readKeys,
  nativeSets=nativeSets,casWrites=casWrites}
''')
result = json.loads(h.lua.eval('_HttpService:JSONEncode(result)'))
after, head_after = hashes(), git('rev-parse', 'HEAD')
assert before == after, 'Source changed during probe'
assert head_before == head_after, 'HEAD changed during probe'
output = {'kind':'READ_ONLY_REVIEW_OPERATOR_INBOX_PROBE',
    'completedAt':datetime.now(timezone.utc).isoformat(),
    'headBefore':head_before,'headAfter':head_after,'sourceStable':True,'sourceSha256':before,
    'result':'CURRENT_DEFECT_REPRODUCED_NOT_A_FIX','case':result,
    'boundary':'Production storage facade, Commit/Cancel/Resume and login Recovery; synthesized approved previews, in-memory native IO/audit/auth/entity ports; no asset effects or platform IO.',
    'workingTreeChangedSourceFiles':git('diff','--name-only','HEAD','--',*FILES).splitlines()}
Path(__file__).with_name('operator_inbox_result.json').write_text(json.dumps(output,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(output,ensure_ascii=False,indent=2))
