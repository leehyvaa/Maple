"""Alliance donation RPC/storage retry and terminal receipt eviction regressions.

Runs authored RPC/application/domain/UoW and SharedEndgameStorage CAS mapping.
JSON, Entity, personal/global native storage and unrelated catalog, succession
and projection boundaries are explicit ports. No Maker or native runtime runs.
Shared ERROR_COMMITTED is not asserted as an engine-supported return contract.
"""
import csv
import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SPEC = importlib.util.spec_from_file_location(
    "donation_login_fixture", ROOT / "tools/msw/tests/storage/login_hook_failure_regression.py"
)
FIXTURE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(FIXTURE)


class AllianceDonationRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        FIXTURE.LoginHookFailureRegression.setUpClass()
        cls.h = FIXTURE.LoginHookFailureRegression.h
        cls.lua = FIXTURE.LoginHookFailureRegression.lua
        cls.h.load_class('PlayerDBManagerComponent', {'HoldUnconfirmedWrite', 'ResumeConfirmedWriteRecovery'})
        # Run the authored authorization gate; donation is not a restricted scope.
        cls.h.load_class("OperatorRestrictionLogic", {"Check"})
        cls.h.load_class("EndgameAllianceCommandLogic")
        cls.h.load_class("AllianceLogic", {"Donate", "EnsureSchema"})
        cls.h.load_class("AllianceEconomyDomainLogic", {"Donate"})
        cls.h.load_class("AllianceAggregatePolicyLogic")
        cls.h.load_class("SharedEndgameStorageLogic", {"GetAlliance", "CompareAndSwapAlliance"})

        def rows(name):
            with (ROOT / "RootDesk/MyDesk/Data/Catalogs" / name).open(
                encoding="utf-8-sig", newline=""
            ) as stream:
                return list(csv.DictReader(stream))

        cls.rules = {
            row["ruleId"]: int(row["numberValue"]) for row in rows("AllianceRuleData.csv")
            if row["valueType"] == "NUMBER"
        }
        cls.wallet_ids = {
            row["itemId"]: True for row in rows("ResourceLedgerData.csv")
            if row["enabled"] == "true" and row["store"] == "WALLET"
        }
        cls.limit = next(int(row["numberValue"]) for row in rows(
            "PersistenceRuntimePolicyData.csv"
        ) if row["policyKey"] == "RESOURCE_OPERATION_HISTORY_MAX")
        cls.poll_policy = {
            row["policyKey"]: int(row["numberValue"]) for row in rows("PersistenceRuntimePolicyData.csv")
            if row["policyKey"] in ("CLIENT_LOAD_POLL_MAX_ATTEMPTS", "CLIENT_LOAD_POLL_DELAY_MS")
        }

    def setUp(self):
        FIXTURE.LoginHookFailureRegression().setUp()
        # Load-poll transport is outside this donation fixture; keep its policy port data-backed.
        self.lua.globals().donation_poll_policy = self.lua.table_from(self.poll_policy)
        self.lua.execute("""
            _UtilLogic.ElapsedSeconds=0
            coordinator.RecoveryTimerId=0
            _PersistenceDomainRegistryLogic.QuestProgressKey='QuestProgress'
            _PersistenceDomainRegistryLogic.AchievementProgressKey='AchievementProgress'
            _PersistenceDomainRegistryLogic.GameplayFactOutboxKey='GameplayFactOutbox'
            _PersistenceDomainRegistryLogic.ActiveRunKey='ActiveRun'
            _PersistenceDomainRegistryLogic.PendingJobsKey='PendingJobs'
            _PersistenceRuntimePolicyCatalogLogic.GetClientLoadPollPolicy=function()
                return {maxAttempts=donation_poll_policy.CLIENT_LOAD_POLL_MAX_ATTEMPTS,
                    delayMs=donation_poll_policy.CLIENT_LOAD_POLL_DELAY_MS,
                    millisecondsPerSecond=authoredCombatRuntimeRules.MILLISECONDS_PER_SECOND}
            end
        """)
        self.lua.globals().alliance_rules = self.lua.table_from(self.rules)
        self.lua.globals().wallet_ids = self.lua.table_from(self.wallet_ids)
        self.lua.globals().probe_limit = self.limit
        self.lua.execute(r"""
DateTime={UtcNow={Elapsed=62135596800000+20000*86400000+1000}}
_PersistenceRuntimePolicyCatalogLogic.GetInteger=function(self,key)
 assert(key=="RESOURCE_OPERATION_HISTORY_MAX");return probe_limit
end
_PersistenceDomainRegistryLogic.ResourcesKey="Resources"
_PersistenceDomainRegistryLogic.GetStorageKeys=function() return {"Resources"} end
resources=setmetatable({Entity=owner,_T={}},{__index=_PlayerResourceComponent})
components["script.PlayerResourceComponent"]=resources
resources:ReplaceData({
 schemaVersion=4,dataVersion=1,gold=100,wallet={dimension_crystal=10,expedition_token=100},
 appliedOps={schemaVersion=1},appliedOpOrder={"__ORDER_SENTINEL__"},
 convenience={schemaVersion=1,cosmetics={schemaVersion=1}}
})
manager.RequestReady,manager.LoadComplete,manager.LoadSucceeded,manager.IsLoading=true,true,true,false
coordinator._T={}
coordinator:Initialize()
function fresh_load()
 resources:RestorePayload(durable)
 coordinator._T={};manager._T={}
 manager.RequestReady,manager.LoadComplete,manager.LoadSucceeded,manager.IsLoading=true,true,true,false
 coordinator.Closing,coordinator.WriteInProgress,coordinator.OperationInProgress=false,false,false
 coordinator:Initialize()
end
""" + DONATION_SETUP)

    def assert_state(self, wallet, contribution, receipt):
        state = dict(self.lua.eval("balances()").items())
        self.assertEqual(state["wallet"], wallet)
        self.assertEqual(state["contribution"], contribution)
        self.assertEqual(state["treasury"], 1000 + contribution - 30)
        self.assertEqual(state["receipt"], receipt)
        return state

    def test_completed_receipt_eviction_reuses_shared_donation(self):
        self.lua.execute(r"""
local first=donate()
assert(first~=nil,table.concat(test_logs or {},"|").."|"..table.concat(security_error_logs or {},"|"))
assert(first.ok,first.code)
for n=1,probe_limit do assert(donate("other-donation:"..n,1).ok) end
assert(resources:GetData().financialOps[financial_key]==nil,"terminal receipt not evicted")
local before=balances()
fresh_load()
local duplicate=donate()
assert(duplicate.ok and duplicate.payload.duplicate and duplicate.payload.personalSaveOk)
local after=balances()
assert(after.wallet==before.wallet,"replayed completed donation debited wallet again")
assert(after.contribution==before.contribution and after.treasury==before.treasury)
assert(after.personal_writes==before.personal_writes and after.shared_writes==before.shared_writes)
""")
        self.assert_state(100 - 10 - self.limit, 30 + 10 + self.limit, "NONE")

    def test_evicted_receipt_rejects_changed_amount_without_saves(self):
        # A conflicting request can create a COMPENSATED receipt in the old
        # implementation. Keep it separate so it cannot mask exact-replay debit.
        self.lua.execute(r"""
assert(donate().ok)
for n=1,probe_limit do assert(donate("other-donation:"..n,1).ok) end
assert(resources:GetData().financialOps[financial_key]==nil)
fresh_load()
local before=balances()
local conflict=donate(nil,11)
assert(not conflict.ok and conflict.code=="OPERATION_FINGERPRINT_CONFLICT")
local after=balances()
assert(after.wallet==before.wallet and after.contribution==before.contribution
 and after.treasury==before.treasury and after.receipt=="NONE")
assert(after.personal_writes==before.personal_writes and after.shared_writes==before.shared_writes)
""")

    def test_personal_debit_failures_reload_once(self):
        for mode in PERSONAL_MODES:
            with self.subTest(mode=mode):
                self.setUp()
                self.lua.globals().failure_mode = mode
                self.lua.execute(r"""
stage_modes.DEBITED=failure_mode
local failed=donate()
assert(failed and not failed.ok and failed.code=="DONATION_DEBIT_SAVE_FAILED")
assert(resources.PayloadJson==beforeR and shared_durable==shared_before and shared_writes==0)
if failure_mode=="CODEC" then
 assert(manager.RequestReady and writes==0)
else
 assert(manager.RequestReady and manager.LoadComplete and manager.LoadSucceeded)
 assert(not coordinator:CanWriteDomains({'Resources'}))
 local blocked=donate()
 assert(blocked and (blocked.code=="PERSISTENCE_DOMAIN_UNAVAILABLE" or blocked.code=="LOAD_NOT_READY"))
end
fresh_load();stage_modes={}
assert(donate().ok)
local saved=balances()
assert(donate().ok and balances().personal_writes==saved.personal_writes
 and balances().shared_writes==saved.shared_writes)
""")
                self.assert_state(90, 40, "COMMITTED")

    def test_personal_commit_failures_reload_once(self):
        for mode in PERSONAL_MODES:
            with self.subTest(mode=mode):
                self.setUp()
                self.lua.globals().failure_mode = mode
                self.lua.execute(r"""
stage_modes.COMMITTED=failure_mode
local failed=donate()
assert(failed and not failed.ok and failed.code=="DONATION_COMMIT_SAVE_FAILED")
local localData=resources:GetData()
assert(localData.gold==90 and localData.financialOps[financial_key].status=="DEBITED")
assert(shared_writes==1 and balances().contribution==40)
fresh_load();stage_modes={}
assert(donate().ok)
local saved=balances()
assert(donate().ok and balances().personal_writes==saved.personal_writes
 and balances().shared_writes==saved.shared_writes)
""")
                self.assert_state(90, 40, "COMMITTED")

    def test_confirmed_shared_rejection_and_compensation_failures(self):
        for mode in PERSONAL_MODES:
            with self.subTest(mode=mode):
                self.setUp()
                self.lua.globals().failure_mode = mode
                self.lua.execute(r"""
dissolve_after_debit=true
stage_modes.COMPENSATED=failure_mode
local failed=donate()
assert(failed and not failed.ok and failed.code=="DONATION_COMPENSATION_SAVE_FAILED")
assert(_HttpService:JSONDecode(shared_durable).status=='DISSOLVED')
local localData=resources:GetData()
assert(localData.gold==90 and localData.financialOps[financial_key].status=="DEBITED")
fresh_load();stage_modes={}
local retried=donate()
assert(retried and not retried.ok
 and (retried.code=="ALLIANCE_DISSOLVED" or retried.code=="DONATION_COMPENSATED" or retried.code=="ALLIANCE_NOT_FOUND"))
local saved=balances()
local duplicate=donate()
assert(duplicate and not duplicate.ok and (duplicate.code=="DONATION_COMPENSATED" or duplicate.code=="ALLIANCE_DISSOLVED" or duplicate.code=="ALLIANCE_NOT_FOUND"))
assert(balances().personal_writes==saved.personal_writes and balances().shared_writes==saved.shared_writes)
""")
                self.assert_state(100, 30, "COMPENSATED")

    def test_departure_after_debit_keeps_failed_refund_retryable(self):
        self.lua.execute(r"""
local alliance=_HttpService:JSONDecode(shared_durable)
alliance.members["other-owner"]={publicId="M002",displayName="Other",contribution=0}
alliance.ownerId="other-owner"
shared_durable=_HttpService:JSONEncode(alliance)
depart_after_debit=true
stage_modes.COMPENSATED="ERROR"
local failed=donate()
assert(failed and not failed.ok and failed.code=="DONATION_COMPENSATION_SAVE_FAILED")
assert(_HttpService:JSONDecode(shared_durable).members["login-test-profile"]==nil)
assert(_HttpService:JSONDecode(durable).gold==90)
assert(_HttpService:JSONDecode(durable).financialOps[financial_key].status=="DEBITED")
fresh_load();stage_modes={}
shared_read_mode="ERROR"
local unavailable=donate()
assert(unavailable and not unavailable.ok and _HttpService:JSONDecode(durable).gold==90)
shared_read_mode="OK"
local wrong=donate(nil,11)
assert(wrong and not wrong.ok and wrong.code=="OPERATION_FINGERPRINT_CONFLICT")
local otherAlliance=donate(nil,10,"other-alliance")
assert(otherAlliance and not otherAlliance.ok and otherAlliance.code=="OPERATION_FINGERPRINT_CONFLICT")
local other=donate("new-action-0002",10)
assert(other and not other.ok and other.code=="MEMBER_NOT_FOUND")
local retried=donate()
-- This retry performs the refund and retains the domain's rejection. Only a later
-- already-compensated debit can return DONATION_COMPENSATED; the RPC payload proves this save.
assert(retried and not retried.ok and retried.code=="DONATION_INVALID",
 tostring(retried and retried.code))
assert(retried.payload and retried.payload.personalSaveOk==true)
local personal=_HttpService:JSONDecode(durable)
local shared=_HttpService:JSONDecode(shared_durable)
assert(personal.gold==100 and personal.financialOps[financial_key].status=="COMPENSATED")
assert(shared.treasury==1000 and shared.operationFingerprints["donation-action-0001"]==nil)
local saved_writes=writes
local repeated=donate()
assert(repeated and not repeated.ok and repeated.code=="MEMBER_NOT_FOUND")
assert(writes==saved_writes and _HttpService:JSONDecode(durable).gold==100,'refund paid twice')
""")

    def test_second_shared_read_failure_keeps_debit_for_retry(self):
        self.lua.execute(r"""
shared_read_mode="SECOND_ERROR"
local failed=donate()
assert(failed and not failed.ok and failed.code=="ALLIANCE_LOAD_1000001")
assert(failed.payload.retryable and not failed.payload.personalSaveOk)
local personal=_HttpService:JSONDecode(durable)
local shared=_HttpService:JSONDecode(shared_durable)
assert(shared_reads==2 and shared_writes==0)
assert(personal.gold==90 and personal.financialOps[financial_key].status=="DEBITED")
assert(shared.treasury==1000 and shared.operationFingerprints["donation-action-0001"]==nil)
fresh_load();shared_read_mode="OK"
local retried=donate()
assert(retried and retried.ok and retried.payload.personalSaveOk)
local saved=balances()
assert(saved.wallet==90 and saved.contribution==40 and saved.treasury==1010)
assert(saved.receipt=="COMMITTED" and shared_writes==1)
assert(donate().ok and balances().personal_writes==saved.personal_writes
 and balances().shared_writes==saved.shared_writes)
""")

    def test_departure_after_shared_credit_finishes_personal_receipt(self):
        self.lua.execute(r"""
local original=_HttpService:JSONDecode(shared_durable)
original.ownerId="login-test-profile"
shared_durable=_HttpService:JSONEncode(original)
stage_modes.COMMITTED="ERROR"
local failed=donate()
assert(failed and not failed.ok and failed.code=="DONATION_COMMIT_SAVE_FAILED")
local shared=_HttpService:JSONDecode(shared_durable)
shared.status="DISSOLVED"
shared.dissolvedAtUtcMs=DateTime.UtcNow.Elapsed
shared_durable=_HttpService:JSONEncode(shared)
local writesBefore=shared_writes
fresh_load();stage_modes={}
local retried=donate()
assert(retried and retried.ok and retried.payload.personalSaveOk)
local personal=_HttpService:JSONDecode(durable)
assert(personal.gold==90 and personal.financialOps[financial_key].status=="COMMITTED")
assert(shared_writes==writesBefore,"confirmed credit was written again")
""")

    def test_shared_outcomes_and_retry(self):
        for mode in ("ERROR", "CONFLICT", "EXCEPTION", "EXCEPTION_COMMITTED", "ACK_COMMITTED"):
            with self.subTest(mode=mode):
                self.setUp()
                self.lua.globals().failure_mode = mode
                self.lua.execute(r"""
shared_mode=failure_mode
first=donate()
if failure_mode=="ERROR" or failure_mode=="CONFLICT" then
 assert(first and not first.ok)
 assert(shared_durable==shared_before)
 assert(balances().wallet==90 and balances().receipt=="DEBITED")
 fresh_load();shared_mode="OK"
 local retry=donate()
 assert(retry and retry.ok)
elseif failure_mode=="ACK_COMMITTED" then
 assert(first and first.ok)
 fresh_load();shared_mode="OK"
 assert(donate().ok)
else
 assert(first and not first.ok and manager.RequestReady)
 assert(resources:GetData().gold==90)
 fresh_load();shared_mode="OK"
 assert(donate().ok)
end
""")
                self.assert_state(90, 40, "COMMITTED")


PERSONAL_MODES = ("CODEC", "ERROR", "ERROR_COMMITTED", "ACK_COMMITTED", "EXCEPTION", "EXCEPTION_COMMITTED")

DONATION_SETUP = r"""
_ResourceLedgerCatalogLogic={AcceptsIntoStore=function(self,store,key)
 return store=="WALLET" and wallet_ids[key]==true
end,GetStore=function(self,key)
 if key=="gold" then return "GOLD" end
 return wallet_ids[key]==true and "WALLET" or ""
end}
_AllianceCatalogLogic={
 GetRuleInteger=function(self,key) assert(alliance_rules[key],key);return alliance_rules[key] end,
 GetDefaultIdentityByCategory=function() return {} end,
 BuildDefaultIdentity=function() return {} end
}
_AllianceLogic.EnsureSuccessionState=function() return {mutated=false} end
_AllianceLogic.EvaluateAutoSuccession=function() return {mutated=false} end
_AllianceLogic.TouchMemberActivity=function() return false end
_AllianceLogic.BuildClientDto=function(self,a) return {allianceId=a.allianceId} end
-- Succession/activity/DTO moved behind extracted owners; keep them as out-of-scope ports.
_AllianceOwnershipDomainLogic={
 EnsureSuccessionState=function() return {mutated=false} end,
 EvaluateAutoSuccession=function() return {mutated=false} end,
 TouchMemberActivity=function() return false end
}
_AllianceProjectionDomainLogic={BuildClientDto=function(self,a) return {allianceId=a.allianceId} end}
-- Donations are paid in gold; the expedition token balance must never move.
local d=resources:CreateWorkingCopy();d.gold=100;d.wallet.expedition_token=100
resources:ReplaceData(d);beforeR=resources.PayloadJson;durable=beforeR
shared_state={allianceId="probe-alliance",status="ACTIVE",treasury=1000,
 members={["login-test-profile"]={publicId="M001",displayName="Fixture",contribution=30}}}
_AllianceLogic:EnsureSchema(shared_state)
shared_durable=_HttpService:JSONEncode(shared_state)
shared_before=shared_durable
shared_writes,shared_reads=0,0
shared_mode="OK";shared_read_mode="OK";stage_modes={};events={};depart_after_debit=false;dissolve_after_debit=false
financial_key="alliance-donate:donation-action-0001"
_SharedEndgameStorageLogic.EnsurePolicy=function() return true end
_SharedEndgameStorageLogic.EnsureMakerCaches=function() end
_SharedEndgameStorageLogic.IsDurableRelease=function() return true end
_SharedEndgameStorageLogic.GetMaxCasRetries=function() return 3 end
_SharedEndgameStorageLogic.ValidateAlliancePayload=function(self,data)
 return {ok=true,raw=_HttpService:JSONEncode(data)}
end
_SharedEndgameStorageLogic.AllianceStorageName="probe-shared"
_SharedStoragePolicyCatalogLogic={WaitBeforeCasRetry=function() end}
local function stage_of(raw)
 local state=_HttpService:JSONDecode(raw)
 local entry=state.financialOps and state.financialOps[financial_key]
 return entry and entry.status or "OTHER"
end
_PersistenceDomainRegistryLogic.CollectPayloadsResult=function(self,entity,keys)
 assert(#keys==1 and keys[1]=="Resources")
 current_stage=stage_of(resources.PayloadJson)
 if stage_modes[current_stage]=="CODEC" then return {ok=false,key="Resources",code="PROBE_CODEC_REFUSAL"} end
 return {ok=true,values={Resources=resources.PayloadJson}}
end
_DataStorageService.GetGlobalDataStorage=function(self,name)
 assert(name=="probe-shared")
 return {
  GetAndWait=function(self,key)
   assert(key=="alliance:probe-alliance")
   shared_reads=shared_reads+1
   if shared_read_mode=="ERROR" or (shared_read_mode=="SECOND_ERROR" and shared_reads==2) then
    return 1000001,nil
   end
   return 0,shared_durable
  end,
  UpdateAndWait=function(self,key,expected,nextValue)
   assert(key=="alliance:probe-alliance" and expected==shared_durable)
   shared_writes=shared_writes+1
   table.insert(events,"SHARED_"..shared_mode)
   if shared_mode=="EXCEPTION" then error("injected shared exception before commit") end
   if shared_mode=="ERROR" then return 1000001,nil end
   if shared_mode=="CONFLICT" then return 2000000,nil end
   shared_durable=nextValue
   if shared_mode=="EXCEPTION_COMMITTED" then error("injected shared exception after commit") end
   if shared_mode=="ERROR_COMMITTED" then return 1000001,nil end
   if shared_mode=="ACK_COMMITTED" then return 0,nil end
   assert(shared_mode=="OK",shared_mode)
   return 0,nextValue
  end
 }
end
_DataStorageService.GetUserDataStorage=function(self,profile)
 assert(profile=="login-test-profile")
 return {TransactSetByInfoAndWait=function(self,tagged)
  local values,infos,journalCount={},{},0
  for info,raw in pairs(tagged) do
   assert(type(info)=="table" and type(info.Key)=="string" and values[info.Key]==nil)
   values[info.Key]=raw;table.insert(infos,info)
   if info.Key=="Resources" then assert(info.Tag=="")
   else
    assert(info.Key:sub(1,11)=="opsjournal:" and info.Tag=="opsjournal")
    local document=_HttpService:JSONDecode(raw)
    assert(document.kind=="DE_ACCOUNT_JOURNAL" and document.profileCode==profile
     and info.Key=="opsjournal:"..document.eventId)
    journalCount=journalCount+1
   end
  end
  assert(values.Resources and #infos==2 and journalCount==1)
  writes=writes+1
  local stage=stage_of(values.Resources)
  local selected=stage_modes[stage] or "OK"
  table.insert(events,stage.."_"..selected)
  if selected=="EXCEPTION" then error("injected personal exception before commit") end
  if selected=="ERROR" then return 1000001,nil end
  durable=values.Resources
  if stage=="DEBITED" and dissolve_after_debit then
   local alliance=_HttpService:JSONDecode(shared_durable)
   alliance.status='DISSOLVED';shared_durable=_HttpService:JSONEncode(alliance)
   dissolve_after_debit=false
  end
  if stage=="DEBITED" and depart_after_debit then
   local alliance=_HttpService:JSONDecode(shared_durable)
   alliance.members["login-test-profile"]=nil
   shared_durable=_HttpService:JSONEncode(alliance)
   depart_after_debit=false
  end
  if selected=="EXCEPTION_COMMITTED" then error("injected personal exception after commit") end
  if selected=="ERROR_COMMITTED" then return 1000001,nil end
  if selected=="ACK_COMMITTED" then return 0,{} end
  assert(selected=="OK",selected)
  return 0,infos
 end}
end
bridge=setmetatable({Entity=owner,SecurityReady=true,_T={}},{__index=_GameRequestBridgeComponent})
components["script.GameRequestBridgeComponent"]=bridge
components["script.PlayerIdentityComponent"]={MatchesCurrentPlayer=function() return true end}
_ProjectReadinessLogic={EnsureReady=function() return true end}
_UserService.GetUserEntityByUserId=function(self,userId) return userId==owner.PlayerComponent.UserId and owner or nil end
_GameRequestBridgeSupportLogic._T={}
_GameRequestBridgeSupportLogic.AdmitRequest=function() return true end
owner.Id="alliance-donation-probe"
senderUserId=owner.PlayerComponent.UserId
responses={}
bridge.SendTrackedResult=function(self,operation,ok,code,msg,raw,version,action,user)
 assert(operation=="DonateAlliance" and user==senderUserId)
 table.insert(responses,{ok=ok,code=code,raw=raw,action=action})
end
function donate(action,amount,allianceId)
 local count=#responses
 _GameRequestBridgeAllianceLogic:RequestDonateAlliance(bridge,allianceId or "probe-alliance",amount or 10,action or "donation-action-0001")
 assert(not coordinator.OperationInProgress and not coordinator.WriteInProgress)
 if #responses==count then return nil end
 assert(#responses==count+1,"extra response")
 local result=responses[#responses]
 if result.raw~="" then result.payload=_HttpService:JSONDecode(result.raw) end
 return result
end
function balances()
 local personal=_HttpService:JSONDecode(durable)
 local shared=_HttpService:JSONDecode(shared_durable)
 assert(personal.wallet.expedition_token==100,"donation touched expedition tokens")
 return {wallet=personal.gold,treasury=shared.treasury,
 contribution=shared.members["login-test-profile"].contribution,
 receipt=personal.financialOps and personal.financialOps[financial_key] and personal.financialOps[financial_key].status or "NONE",
 personal_writes=writes,shared_writes=shared_writes,ready=manager.RequestReady}
end

"""


if __name__ == "__main__":
    unittest.main()
