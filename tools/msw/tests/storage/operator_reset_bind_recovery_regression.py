"""Actual reset Commit/audit/job storage code; all native/identity/preparation ports are memory-only."""
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness

class OperatorResetBindRecoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = create_harness()
        for name, only in [
            ("OperatorAccountResetLogic", {"Commit"}),
            ("OperatorAccountResetScopeLogic", {"Resolve"}),
            ("OperatorAccountFieldCatalogLogic", None),
            ("OperatorAccountAuditStorageLogic", {"Append", "ReadKey", "EventKey"}),
            ("OperatorOperationStorageLogic", None),
            ("MasterDataValueLogic", {"CopyJsonSafe"}),
        ]:
            cls.h.load_class(name, only)
        cls.h.lua.execute(r'''
reset, jobs, audit = _OperatorAccountResetLogic, _OperatorOperationStorageLogic, _OperatorAccountAuditStorageLogic
nativeWriteNew = jobs.WriteNew
function setup(scopes)
 store, actorStore, readErrors, auditErrors = {}, {}, {}, {}
 creates, auditWrites, starts, effects = 0, 0, 0, 0
 failCreates, revoked, revokeOnIntent, appearOnCreate = 1, false, false, nil
 now = 1000
 _UtcSchedulePolicyLogic={NowUtcMs=function() return now end}
 _OperationalFlagLogic={IsSnapshotVerified=function() return true end}
 _OperatorFeatureGateSupportLogic={IsEnabled=function() return true end}
 _OperatorAuthorizationLogic={ResolveCapability=function(_,user,cap)
  assert(user=='actor-user' and (cap=='ACCOUNT_RESET' or cap=='ACCOUNT_READ'))
  return {ok=not revoked,code=revoked and 'FORBIDDEN' or 'OK'}
 end}
 _OperatorActorIdentitySupportLogic={ResolveActor=function(_,user)
  assert(user=='actor-user');return {ok=true,profileCode='ACTOR1',displayName='dummy'}
 end}
 _OperatorProfileCodeLogic={IsValid=function(_,p) return p=='ACTOR1' or p=='TARGET1' end}
 _OperatorInspectionPolicyLogic={IsProfileCode=function(_,p) return p=='TARGET1' end}
 _UtilLogic={NewGuid=function() error('retry must not mint an identifier') end}
 Environment={WorldId='dummy',IsPublishedPlay=function() return false end}
 DataStorageKeyInfo=function(k,v,t) return {Key=k,Tag=t} end
 _OperatorAccountFieldCatalogLogic.PolicyRules={OPS_REASON_MIN=3,OPS_REASON_MAX=500}
 jobs.PolicyRules={OPS_INBOX_MAX=60}
 _SharedStorageLogic={
  MissingCode=function() return 1000002 end,
  Get=function(_,name,k)
   if readErrors[k] then return {ok=false,code='STORAGE_READ_FAILED'} end
   return {ok=true,value=store[k] or ''}
  end,
  CompareAndSwap=function(_,name,k,expected,value)
   if (store[k] or '')~=expected then return {ok=false,conflict=true} end
   store[k]=value; return {ok=true}
  end}
 _DataStorageService={
  GetGlobalDataStorage=function(_,name)
   return {SetByInfoAndWait=function(_,info,value)
    creates=creates+1
    if creates<=failCreates then return 1000005 end
    store[info.Key]=value;return 0
   end}
  end,
  GetUserDataStorage=function(_,p)
   assert(p=='ACTOR1')
   return {GetAndWait=function(_,k)
    if revokeOnIntent and k==intentKey then revoked=true end
    if auditErrors[k] then return 1000005,nil end
    return actorStore[k] and 0 or 1000002,actorStore[k]
   end,
   SetByInfoAndWait=function(_,info,value)
    auditWrites=auditWrites+1;actorStore[info.Key]=value;return 0
   end}
  end}
 jobs.WriteNew=function(s,k,t,record)
  if appearOnCreate then store[k]=appearOnCreate;appearOnCreate=nil end
  return nativeWriteNew(s,k,t,record)
 end
 _OperatorAccountResetPreparationLogic={Start=function(_,job)
  starts=starts+1
  assert(job.id=='reset-bind-0001' and job.actorUserId=='actor-user')
  return {ok=true,code='BACKUP_PENDING',operationId=job.id}
 end}
 local resolved=_OperatorAccountResetScopeLogic:Resolve(scopes or {'CURRENCY'})
 assert(resolved.ok)
 local plan={action='RESET_ACCOUNT',targetProfileCode='TARGET1',operationId='reset-bind-0001',
  scopes=resolved.scopes,addedScopes=resolved.added,all=resolved.all,reason='original reason',
  caseId='case-original',resetEpoch=2,impact={paidRisk=false},highRisk=resolved.all,backupMode='COLLECTOR'}
 reset.Previews={['preview-original']={actorUserId='actor-user',actorProfileCode='ACTOR1',expires=2000,plan=plan}}
 request={clientActionId='client-bind-0001',previewId='preview-original',
  confirmProfileCode='TARGET1',acknowledgeHighRisk=true}
 intentKey=audit:EventKey(plan.operationId,'INTENT','')
 bindKey=audit:EventKey('','BIND',request.clientActionId)
 jobKey=jobs:JobKey(plan.operationId)
 store[jobs:InboxKey('TARGET1')]=_HttpService:JSONEncode({kind='DE_OPERATOR_INBOX',
  schemaVersion=1,profileCode='TARGET1',operationIds={}})
end
function commit() return reset:Commit('actor-user',request) end
function failedFirst()
 local first=commit()
 assert(not first.ok and first.code=='OPERATION_OUTCOME_UNKNOWN')
 assert(creates==1 and store[jobKey]==nil and auditWrites==2 and effects==0)
 savedIntent,savedBind=actorStore[intentKey],actorStore[bindKey]
end
function untouchedLedger()
 assert(actorStore[intentKey]==savedIntent and actorStore[bindKey]==savedBind)
 assert(auditWrites==2 and effects==0)
end
function rejected(code)
 local n=creates
 local r=commit()
 assert(not r.ok and r.code==code,r.code)
 assert(creates==n and starts==0 and effects==0)
end
''')

    def setUp(self):
        self.h.lua.execute("setup()")

    def lua(self, code):
        self.h.lua.execute(code)

    def test_failed_create_same_action_recovers_original_intent(self):
        self.lua("""failedFirst(); reset.Previews={}; now=5000
request.scopes={'ALL'};request.targetProfileCode='OTHER1';request.reason='changed'
assert(commit().ok);assert(creates==2 and starts==1)
local job=jobs:Read(jobKey).data
assert(job.id=='reset-bind-0001' and job.plan.operationId==job.id and job.intentKey==intentKey)
assert(job.plan.targetProfileCode=='TARGET1' and job.plan.reason=='original reason')
assert(job.plan.caseId=='case-original' and job.plan.scopes[1]=='CURRENCY' and #job.plan.scopes==1)
assert(job.plan.resetEpoch==2 and job.plan.backupMode=='COLLECTOR' and job.preDisconnectRequired)
untouchedLedger()""")

    def test_retry_failure_then_eventual_create(self):
        self.lua("""failCreates=2;failedFirst()
assert(commit().code=='OPERATION_OUTCOME_UNKNOWN' and creates==2)
assert(commit().ok and creates==3);untouchedLedger()""")

    def test_existing_body_preserves_backup_and_duplicate_ids(self):
        self.lua("""failCreates=0;assert(commit().ok);savedIntent,savedBind=actorStore[intentKey],actorStore[bindKey]
local job=jobs:Read(jobKey).data
job.state='WAITING_TARGET';job.backup={id='backup-existing',mode='COLLECTOR'}
store[jobKey]=_HttpService:JSONEncode(job);local original=store[jobKey]
assert(commit().ok and creates==1 and store[jobKey]==original)
assert(jobs:Read(jobKey).data.backup.id=='backup-existing');untouchedLedger()""")

    def test_preview_fingerprint_mismatch(self):
        self.lua("failedFirst();request.previewId='different-preview';rejected('PREVIEW_STALE');untouchedLedger()")

    def test_failed_and_malformed_body_reads_never_recreate(self):
        for mode in ["read_failure", "malformed", "conflicting"]:
            with self.subTest(mode=mode):
                self.setUp()
                self.h.lua.globals().mode = mode
                self.lua("""failedFirst()
if mode=='read_failure' then readErrors[jobKey]=true
elseif mode=='malformed' then store[jobKey]='{'
else store[jobKey]=_HttpService:JSONEncode({kind='DE_OPERATOR_OPERATION',schemaVersion=1,id='reset-bind-0001',
 action='RECLAIM_ASSETS',state='READY',targetProfileCode='TARGET1'}) end
local original=store[jobKey]
rejected(mode=='read_failure' and 'STORAGE_READ_FAILED' or (mode=='malformed' and 'RECORD_INVALID' or 'PREVIEW_STALE'))
assert(store[jobKey]==original);untouchedLedger()""")

    def test_missing_failed_or_invalid_intent_never_recreates(self):
        for mode in ["missing", "read_failure", "malformed", "actor", "operation", "scope"]:
            with self.subTest(mode=mode):
                self.setUp()
                self.h.lua.globals().mode = mode
                self.lua("""failedFirst()
if mode=='missing' then actorStore[intentKey]=nil
elseif mode=='read_failure' then auditErrors[intentKey]=true
elseif mode=='malformed' then actorStore[intentKey]='{'
else
 local intent=_HttpService:JSONDecode(actorStore[intentKey])
 if mode=='actor' then intent.actor.userId='other-user'
 elseif mode=='operation' then intent.operationId='other-operation'
 else intent.scopes={'INVENTORY'} end
 actorStore[intentKey]=_HttpService:JSONEncode(intent)
end
rejected(mode=='missing' and 'INBOX_LINK_PENDING' or (mode=='read_failure' and 'AUDIT_UNAVAILABLE' or 'PREVIEW_STALE'))""")

    def test_authority_revoked_during_intent_read(self):
        self.lua("failedFirst();revokeOnIntent=true;rejected('OPERATOR_FORBIDDEN');untouchedLedger()")

    def test_other_pending_reset_keeps_admission_contract(self):
        self.lua("""failedFirst()
store['op:other-reset-1']=_HttpService:JSONEncode({kind='DE_OPERATOR_OPERATION',schemaVersion=1,
 id='other-reset-1',action='RESET_ACCOUNT',state='BACKUP_PENDING',targetProfileCode='TARGET1'})
store[jobs:InboxKey('TARGET1')]=_HttpService:JSONEncode({kind='DE_OPERATOR_INBOX',schemaVersion=1,
 profileCode='TARGET1',operationIds={'other-reset-1'}})
rejected('RESET_ALREADY_PENDING');untouchedLedger()""")

    def test_body_appearing_before_write_is_not_overwritten(self):
        self.lua("""failedFirst()
local original=_HttpService:JSONEncode({kind='DE_OPERATOR_OPERATION',schemaVersion=1,id='reset-bind-0001',
 action='RESET_ACCOUNT',state='COMPLETED',targetProfileCode='TARGET1'})
appearOnCreate=original
rejected('STORAGE_CONFLICT');assert(store[jobKey]==original);untouchedLedger()""")

    def test_all_flag_uses_existing_canonical_scope_resolution(self):
        self.lua("""setup({'ALL'});failedFirst();assert(commit().ok)
assert(jobs:Read(jobKey).data.plan.all==true);untouchedLedger()""")

if __name__ == "__main__":
    unittest.main()
