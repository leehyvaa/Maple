"""Actual reset execution/authority checkpoints; backup/effect/storage ports are dummy only."""
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness

class OperatorResetAuthorizationBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class("OperatorAccountResetLogic", {"Execute"})
        self.h.load_class("OperatorAccountResetScopeLogic", {"ScopeSet"})
        self.h.load_class("OperatorAccountResetPreparationLogic", {"RequireStoredActor", "ResumeOffline"})
        self.h.load_class("OperatorAuthorizationLogic", {"CapabilitiesForEntry"})
        self.h.lua.execute(r'''
reset = _OperatorAccountResetLogic
role, rosterOk, revokeAt, committed = 'SECURITY_ADMIN', true, '', false
resetEnabled, disableDuringRoster = true, false
effects, saves, finishes, backups = 0, 0, 0, 0
balance = 100
_OperatorFeatureGateSupportLogic={IsEnabled=function() return resetEnabled end}
_UtcSchedulePolicyLogic={NowUtcMs=function() return 1000 end}
_OperatorRosterStorageLogic={Resolve=function(_, user, profile)
 assert(user=='actor-user' and profile=='actor-profile')
 if disableDuringRoster then resetEnabled=false end
 if not rosterOk then return {ok=false,code='OPERATOR_AUTH_UNAVAILABLE'} end
 if role=='ABSENT' then return {ok=false,code='FORBIDDEN'} end
 return {ok=true,entry={roles={[role]=true}}}
end}
job={id='reset-boundary-1',action='RESET_ACCOUNT',state='WAITING_TARGET',revision=1,
 actorUserId='actor-user',actorProfileCode='actor-profile',targetProfileCode='target-profile',
 plan={resetEpoch=0,scopes={'CURRENCY'}}}
raw='initial'
core={GetData=function() return {resetEpoch=0} end}
owner={PlayerComponent={ProfileCode='target-profile',UserId='target-user'},
 GetComponent=function(_,name)
  if name=='script.PlayerCoreDataComponent' then return core end
  return nil
 end}
_OperatorOperationStorageLogic={JobKey=function(_,id) return id end,
 Transition=function(_,key,expected,nextJob)
  assert(expected==raw)
  raw=raw..'-next'
  return {ok=true,raw=raw}
 end}
_OperatorOperationReceiptLogic={Key=function() return 'dummy-receipt' end,
 Read=function()
  if revokeAt=='receipt' then role='ABSENT' end
  return {ok=true,missing=not committed,value='committed-receipt'}
 end}
reset.Backup=function()
 backups=backups+1
 if revokeAt=='backup' then role='ABSENT' end
 return {ok=true,backupId='dummy-backup',mode='COLLECTOR'}
end
_OperatorAccountAuditStorageLogic={EventKey=function() return 'dummy-audit' end,
 Append=function()
  if revokeAt=='audit' then role='ABSENT' end
  if revokeAt=='audit-read-failure' then rosterOk=false end
  return {ok=true}
 end}
-- This is a dummy account effect boundary, never a native or connected reset.
reset.ApplyAccount=function()
 effects=effects+1; saves=saves+1; balance=0; committed=true
 return {ok=true,receiptRaw='committed-receipt'}
end
reset.Finish=function(_,target,stored,expected,receipt)
 assert(receipt=='committed-receipt')
 finishes=finishes+1
 return {ok=true,code='COMPLETED'}
end
function execute() return reset:Execute(owner,job,raw) end
function noEffect(code)
 local result=execute()
 assert(not result.ok and result.code==code,result.code)
 assert(effects==0 and saves==0 and finishes==0 and balance==100 and not committed)
end
''')

    def test_absent_read_and_receipt_revocation(self):
        for mode in ["ABSENT", "READ", "receipt"]:
            with self.subTest(mode=mode):
                self.setUp()
                self.h.lua.globals().mode = mode
                self.h.lua.execute("""
if mode=='receipt' then revokeAt=mode else role=mode end
noEffect('OPERATOR_FORBIDDEN')
""")

    def test_revocation_during_backup(self):
        self.h.lua.execute("revokeAt='backup'; noEffect('OPERATOR_FORBIDDEN'); assert(backups==1)")

    def test_audit_revocation_and_roster_failure(self):
        for mode, code in [("audit", "OPERATOR_FORBIDDEN"), ("audit-read-failure", "OPERATOR_AUTH_UNAVAILABLE")]:
            with self.subTest(mode=mode):
                self.setUp()
                self.h.lua.globals().mode = mode
                self.h.lua.globals().expectedCode = code
                self.h.lua.execute("revokeAt=mode; noEffect(expectedCode)")

    def test_current_authority_normal_path(self):
        self.h.lua.execute("""assert(execute().ok)
assert(effects==1 and saves==1 and finishes==1 and backups==1 and balance==0)""")

    def test_committed_receipt_recovery_without_authority(self):
        self.h.lua.execute("""committed=true; role='ABSENT'
assert(execute().ok and effects==0 and saves==0 and finishes==1 and backups==0 and balance==100)""")

    def test_stored_actor_verdict_uses_gate_after_roster_read(self):
        self.h.lua.execute("""disableDuringRoster=true
local result=_OperatorAccountResetPreparationLogic:RequireStoredActor(job)
assert(not result.ok and result.code=='FEATURE_DISABLED',result.code)
assert(effects==0 and saves==0 and balance==100)""")

    def test_execution_cannot_apply_if_gate_closes_during_final_roster_read(self):
        self.h.lua.execute("disableDuringRoster=true; noEffect('FEATURE_DISABLED'); assert(backups==1)")

    def test_offline_retry_cannot_rearm_or_hint_if_gate_closes_during_roster_read(self):
        self.h.lua.execute("""disableDuringRoster=true; job.state='BACKUP_FAILED'
local transitions,hints=0,0
_OperatorOperationStorageLogic.Read=function() return {ok=true,data=job,raw=raw} end
_OperatorOperationStorageLogic.Transition=function() transitions=transitions+1; error('retry must not write') end
reset.NotifyOtherInstances=function() hints=hints+1 end
local result=_OperatorAccountResetPreparationLogic:ResumeOffline(job)
assert(not result.ok and result.code=='FEATURE_DISABLED',result.code)
assert(job.state=='BACKUP_FAILED' and job.revision==1 and transitions==0 and hints==0)
assert(raw=='initial' and not committed and balance==100)""")

if __name__ == "__main__":
    unittest.main()
