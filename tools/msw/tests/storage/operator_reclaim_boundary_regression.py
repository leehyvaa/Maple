"""Actual reclaim and UoW code; identity/storage/audit/save ports are isolated in memory."""
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness

class OperatorReclaimBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        for name in ["OperatorOperationLogic", "OperatorAssetMutationLogic",
                     "OperatorAccountFieldCatalogLogic", "OperatorOperationReceiptLogic",
                     "PersistencePayloadCacheLogic", "PersistenceUnitOfWorkLogic"]:
            self.h.load_class(name)
        self.h.load_class("OperatorAuthorizationLogic", {"CapabilitiesForEntry"})
        self.h.load_class("OperatorOperationRecoveryLogic", {"OnAccountLogin"})
        self.h.load_class("OperatorOperationStorageLogic", {"ReadInbox"})
        for name in ["PlayerRunStateComponent", "PendingJobComponent", "CharacterDataComponent"]:
            self.h.load_class(name, {"GetData", "CreateWorkingCopy", "RestorePayload"})
        self.h.lua.execute(r'''
ops = _OperatorOperationLogic
local validatedInboxReader = _OperatorOperationStorageLogic.ReadInbox
_OperatorAccountFieldCatalogLogic.PolicyRules = {OPS_ASSET_SELECTION_MAX=20,
 OPS_RECLAIM_CURRENCY_MAX=1000000, OPS_RECLAIM_ITEM_MAX=100, OPS_RECLAIM_CRYSTAL_MAX=1000000}
function setup(equipment)
 saves, effects, before = 0, {}, {}
 role, rosterOk, revokeAt, rejectUnit, failSave = 'PLAYER_OPS', true, '', false, false
 reclaimEnabled, disableDuringRoster, rosterReads = true, false, 0
 _UtcSchedulePolicyLogic = {NowUtcMs=function() return 1000 end}
 _OperatorFeatureGateSupportLogic = {IsEnabled=function(_,flag)
  return flag~='OPERATOR_ASSET_RECLAIM_ENABLED' or reclaimEnabled end}
 _OperatorRosterStorageLogic = {Resolve=function(_, user, profile)
  assert(user=='actor-user' and profile=='actor-profile')
  rosterReads=rosterReads+1
  if disableDuringRoster then reclaimEnabled=false end
  if not rosterOk then return {ok=false, code='OPERATOR_AUTH_UNAVAILABLE'} end
  if role=='ABSENT' then return {ok=false, code='FORBIDDEN'} end
  return {ok=true, entry={roles={[role]=true}}}
 end}
 function component(data)
  return {PayloadJson=_HttpService:JSONEncode(data),
   GetData=function(s) return _HttpService:JSONDecode(s.PayloadJson) end,
   CreateWorkingCopy=function(s) return _HttpService:JSONDecode(s.PayloadJson) end,
   RestorePayload=function(s, raw) s.PayloadJson=raw end}
 end
 resources=component({gold=100, energy=7, wallet={token=2}, dataVersion=1})
 inventory=component({items={sword={locked=true}, spare={locked=false}},
  equippedByCharacter={hero={weapon='sword'}}, dataVersion=1})
 run, pending, chars = _PlayerRunStateComponent, _PendingJobComponent, _CharacterDataComponent
 run:RestorePayload(_HttpService:JSONEncode({state='ACTIVE',run={runId='run-1',memberIds={'hero'}},dataVersion=1}))
 pending:RestorePayload(_HttpService:JSONEncode({jobs={['AUTO:party']={snapshot={memberIds={'hero'}}},
  TRAINING={characterId='other'}},dataVersion=1}))
 chars:RestorePayload(_HttpService:JSONEncode({characters={hero={characterId='hero',runLockId='run-1'}},dataVersion=1}))
 run._T={pendingBattleReplay={token='keep'},ephemeralRuns={['run-1']={token='live'}}}
 -- _T is the engine per-instance table every component has; the UoW request-unit port writes to it.
 save={_T={},Closing=false,WriteInProgress=false,OperationInProgress=false,
  RunAccountOperation=function(s, reason, wait, fn)
   assert(not s.OperationInProgress)
   s.OperationInProgress=true
   local result=fn()
   s.OperationInProgress=false
   return result
  end}
 manager={LoadComplete=true,LoadSucceeded=true,RequestReady=false,UnsafeSession=false,MarkDomainsDirty=function() end}
 components={Resources=resources,Inventory=inventory,ActiveRun=run,PendingJobs=pending,Characters=chars}
 local names={Resources='PlayerResourceComponent',Inventory='PlayerInventoryComponent',ActiveRun='PlayerRunStateComponent',
  PendingJobs='PendingJobComponent',Characters='CharacterDataComponent'}
 local byName={['script.PlayerCoreDataComponent']=component({resetEpoch=0}),
  ['script.PlayerDBManagerComponent']=manager,['script.PlayerSaveCoordinatorComponent']=save}
 for key,c in pairs(components) do byName['script.'..names[key]]=c; before[key]=c.PayloadJson end
 owner={PlayerComponent={ProfileCode='target-profile'},GetComponent=function(_, n) return byName[n] end}
 _PersistenceDomainRegistryLogic={GetDescriptor=function(_, k) return {componentType='script.'..names[k]} end}
 _PersistenceHooksLogic={SaveCoordinatorState=function() return {present=true,writeInProgress=false} end}
 manager.SaveOperatorReceiptAndWait=function(_, keys, reason, entry)
  assert(reason=='OPERATOR_RECLAIM')
  saves=saves+1
  if failSave then return false end
  effects[entry.key]=entry.raw
  return true
 end
 _SharedStorageLogic={MissingCode=function() return 1000002 end}
 _OperatorOperationReceiptStorageLogic={ReadRaw=function(_, p,k)
  assert(p=='target-profile')
  if revokeAt=='receipt' then role='ABSENT' end
  return {nativeCode=effects[k] and 0 or 1000002,value=effects[k]}
 end}
 _OperatorAccountAuditStorageLogic={EventKey=function(_, id,phase,suffix) return phase end,
  Append=function(_, p,k,record)
   if record.phase=='EXECUTION_PREPARED' then
    if revokeAt=='audit' then role='ABSENT' end
    if revokeAt=='audit-feature' then reclaimEnabled=false end
    if rejectUnit then manager.LoadSucceeded=false end
   end
   return {ok=true}
  end}
 job={kind='DE_OPERATOR_OPERATION',schemaVersion=1,id='reclaim-boundary-1',action='RECLAIM_ASSETS',state='READY',actorUserId='actor-user',
  actorProfileCode='actor-profile',targetProfileCode='target-profile',
  plan={resetEpoch=0,assets={{kind='GOLD',id='gold',quantity='10'}}}}
 if equipment then
  job.plan.assets={{kind='EQUIPMENT',id='sword',quantity='1'}}
  job.plan.impact={endedRunId='run-1',wouldUnequip=true,wouldUnlock=true}
 end
 raw=_HttpService:JSONEncode(job)
 _OperatorOperationStorageLogic={JobKey=function(_, id) return 'op:'..id end,
  InboxKey=function() return 'inbox' end,UnlinkInbox=function() return {ok=true} end,
  ReadInbox=validatedInboxReader,
  Transition=function(_,key,expected,nextJob)
   assert(expected==raw)
   raw=_HttpService:JSONEncode(nextJob)
   return {ok=true,raw=raw}
  end,
  Read=function(_,key)
   if key=='inbox' then return {ok=true,data={kind='DE_OPERATOR_INBOX',schemaVersion=1,
    profileCode='target-profile',operationIds={job.id}}} end
   return {ok=true,data=_HttpService:JSONDecode(raw),raw=raw}
  end}
 cached={run=run:GetData(),pending=pending:GetData(),chars=chars:GetData()}
end
function unchanged()
 assert(saves==0 and next(effects)==nil)
 for k,c in pairs(components) do assert(c.PayloadJson==before[k], k) end
 assert(resources:GetData().gold==100 and not save.OperationInProgress)
end
function unchangedReads()
 assert(run:GetData().state=='ACTIVE' and pending:GetData().jobs['AUTO:party']~=nil)
 assert(chars:GetData().characters.hero.runLockId=='run-1')
end
function apply() return ops:ExecuteOnline(owner,job,raw) end
''')

    def run_lua(self, code):
        self.h.lua.execute(code)

    def test_absent_authority_login(self):
        self.run_lua("setup(false); role='ABSENT'; _OperatorOperationRecoveryLogic:OnAccountLogin(owner); unchanged(); assert(rosterReads==1)")

    def test_roster_read_failure_login(self):
        self.run_lua("setup(false); rosterOk=false; _OperatorOperationRecoveryLogic:OnAccountLogin(owner); unchanged(); assert(rosterReads==1)")

    def test_read_role_cannot_reclaim(self):
        self.run_lua("setup(false); role='READ'; local r=apply(); assert(not r.ok and r.code=='OPERATOR_FORBIDDEN'); unchanged()")

    def test_revocation_during_receipt(self):
        self.run_lua("setup(false); revokeAt='receipt'; local r=apply(); assert(not r.ok and r.code=='OPERATOR_FORBIDDEN'); unchanged()")

    def test_revocation_during_audit(self):
        self.run_lua("setup(false); revokeAt='audit'; local r=apply(); assert(not r.ok and r.code=='OPERATOR_FORBIDDEN'); unchanged()")

    def test_admission_failure_preserves_caches_and_runtime(self):
        self.run_lua("""setup(true); rejectUnit=true; local r=apply()
assert(not r.ok and r.code=='PERSISTENCE_NOT_READY'); unchanged(); unchangedReads()
assert(run:GetData()==cached.run and pending:GetData()==cached.pending and chars:GetData()==cached.chars)
assert(run._T.pendingBattleReplay.token=='keep' and run._T.ephemeralRuns['run-1'].token=='live')""")

    def test_save_failure_rolls_back(self):
        self.run_lua("""setup(true); failSave=true; local r=apply()
assert(not r.ok and r.code=='SAVE_FAILED' and saves==1 and next(effects)==nil)
for k,c in pairs(components) do assert(c.PayloadJson==before[k],k) end
unchangedReads(); assert(not save.OperationInProgress)""")

    def test_authorized_reclaim_and_duplicate_receipt(self):
        self.run_lua("""setup(false); assert(apply().ok); assert(saves==1 and resources:GetData().gold==90)
role='ABSENT'; reclaimEnabled=false; assert(ops:ApplyReserved(owner,job,raw).ok)
assert(saves==1 and resources:GetData().gold==90)""")

    def test_equipment_save_zero_reward_no_refund(self):
        self.run_lua("""setup(true); assert(apply().ok and saves==1)
assert(inventory:GetData().items.sword==nil and inventory:GetData().items.spare~=nil)
assert(run:GetData().state=='NONE' and pending:GetData().jobs['AUTO:party']==nil)
assert(pending:GetData().jobs.TRAINING~=nil and chars:GetData().characters.hero.runLockId=='')
assert(resources:GetData().gold==100 and resources:GetData().energy==7 and resources.PayloadJson==before.Resources)""")

    def test_disabled_feature_blocks_stored_reclaim_before_effect(self):
        self.run_lua("""setup(false); reclaimEnabled=false
local result=apply(); assert(not result.ok and result.code=='FEATURE_DISABLED',result.code); unchanged()""")

    def test_feature_disabled_during_roster_read_blocks_stored_reclaim(self):
        self.run_lua("""setup(false); disableDuringRoster=true
local result=apply(); assert(not result.ok and result.code=='FEATURE_DISABLED',result.code); unchanged()""")

    def test_feature_disabled_during_audit_blocks_final_effect(self):
        self.run_lua("""setup(true); revokeAt='audit-feature'
local result=apply(); assert(not result.ok and result.code=='FEATURE_DISABLED',result.code)
unchanged(); unchangedReads()
assert(run:GetData()==cached.run and pending:GetData()==cached.pending and chars:GetData()==cached.chars)
assert(run._T.pendingBattleReplay.token=='keep' and run._T.ephemeralRuns['run-1'].token=='live')""")

if __name__ == "__main__":
    unittest.main()
