"""Regression for reward, offline delivery, readiness and attachment defects. Native ports are simulated."""
import sys, csv, json, re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/"tools/msw"))
sys.path.insert(0,str(ROOT/"tools/msw/tests/economy"))
from mail_working_copy_regression import MailWorkingCopyRegression
case=MailWorkingCopyRegression()
case.setUp()
h=case.h
lua=h.lua
lua.globals()._MailCatalogLogic=h.classes["MailCatalogLogic"]
for name in ("PlayerInventoryComponent","PlayerInventorySupportLogic","InventoryOperationCatalogLogic","SkillProjectionDomainLogic","OperatorAccountFieldCatalogLogic","OperatorAssetMutationLogic","PlayerSaveCoordinatorComponent","OperatorOperationRecoveryLogic","MailCatalogLogic","MonsterSkillCatalogLogic"):
    h.load_class(name)
lua.execute("""
inventory = _PlayerInventoryComponent
inventory.GetData = inventory.CreateWorkingCopy -- cache-independent getter; writers remain authored
local originalGet = owner.GetComponent
owner.GetComponent = function(self,name)
    if name == "script.PlayerInventoryComponent" then return inventory end
    return originalGet(self,name)
end
inventory.Entity = owner
equipmentIds = {}
_SkillDefinitionCatalogLogic = { GetSkill=function(_,id) return skillIds[id] end }
_EquipmentCatalogLogic = { Get=function(_,id) return equipmentIds[id] and {id=id} or nil end, BuildInventoryItem=function(_, instanceId, templateId)
    if not equipmentIds[templateId] then return nil end
    return {itemInstanceId=instanceId,templateId=templateId,locked=false}
end }
function resetMail(attachment)
    fixture({audit=entry("audit",now+100000,false)},false)
    local rd=resources:CreateWorkingCopy(); rd.wallet={schemaVersion=1}; resources:ReplaceData(rd)
    local data=mail:CreateWorkingCopy()
    data.mails.audit.attachmentJson=attachment
    mail:Store(data)
    inventory:RestorePayload('{"schemaVersion":1,"dataVersion":1,"capacity":200,"items":{},"stackables":{},"appliedOps":{}}')
    saved.Inventory=inventory.PayloadJson
end
function claimAudit()
    return _GeneralMailLogic:Claim(owner,"audit","audit-action")
end
function balanceOf(itemId)
    return _ResourceLedgerSupportLogic:GetAmount(resources,inventory,itemId)
end
""")
rows=list(csv.DictReader((ROOT/"RootDesk/MyDesk/Data/Catalogs/ResourceLedgerData.csv").open(encoding="utf-8-sig",newline="")))
active=[x for x in rows if x["enabled"]=="true"
       and not lua.globals()._InventoryOperationCatalogLogic.IsRetiredUnusedMaterial(
           lua.globals()._InventoryOperationCatalogLogic, x["itemId"])
       and lua.globals()._SkillProjectionDomainLogic.LegacyFragmentStoneRate(
           lua.globals()._SkillProjectionDomainLogic, x["itemId"]) == 0
       and lua.globals()._InventoryOperationCatalogLogic.CanonicalEngravingScrollId(
           lua.globals()._InventoryOperationCatalogLogic, x["itemId"]) == x["itemId"]]
all_items={x["itemId"]:3 for x in active}
skills=list(csv.DictReader((ROOT/"RootDesk/MyDesk/Data/Catalogs/SkillCatalogData.csv").open(encoding="utf-8-sig",newline="")))
stone="skill_stone."+next(x["skillId"] for x in skills if x["enabled"]=="true")
all_items[stone]=3
# Released scout-ticket IDs route to the same time-accelerator balances (1:1, with paid/free origin retained).
aliases={"scout_instant_ticket":"promotion_speed_ticket", "scout_instant_ticket_free":"promotion_speed_ticket_free"}
expected_balances={}
for item, amount in all_items.items():
    current=aliases.get(item,item)
    expected_balances[current]=expected_balances.get(current,0)+amount
for legacy in aliases:
    expected_balances[legacy]=0
# Since c88beb9d dungeon-only (run-scoped) identities are accepted by the claim but never enter account
# ownership (PlayerInventoryComponent single-item writer skips IsDungeonOnlyItem ids).
catalog=lua.globals()._InventoryOperationCatalogLogic
dungeon_only=[item for item in all_items if catalog.IsDungeonOnlyItem(catalog, item)]
assert dungeon_only, "fixture should still exercise at least one dungeon-only ledger id"
for item in dungeon_only:
    expected_balances[item]=0
lua.globals().skillIds=lua.table_from({x["skillId"]:{"id":x["skillId"]} for x in skills if x["enabled"]=="true" and x["skillClass"]=="SLOT"},recursive=True)
equipment=list(csv.DictReader((ROOT/"RootDesk/MyDesk/Data/Catalogs/EquipmentCatalogData.csv").open(encoding="utf-8-sig",newline="")))
eqids=[x["templateId"] for x in equipment if x["enabled"]=="true"]
lua.globals().equipmentIds=lua.table_from({x:True for x in eqids})
results=[]
def record(name,value): results.append({"name":name,**value}); print(json.dumps(results[-1],ensure_ascii=False),flush=True)
for shape in ["items","wallet","stackables"]:
    lua.globals().resetMail(json.dumps({shape:all_items}))
    result=lua.globals().claimAudit()
    assert result.ok,result.code
    for k in all_items:
        assert lua.globals().balanceOf(k)==expected_balances[k],(k,lua.globals().balanceOf(k))
    retry=lua.globals().claimAudit()
    assert retry.ok and retry.code=="ALREADY_CLAIMED"
    record("all_resource_routes_"+shape,{"pass":True,"catalog_ids":len(active),"dynamic_stones":1,"repeat":"ALREADY_CLAIMED"})
payload={"items":all_items,"equipment":[{"templateId":x} for x in eqids]}
lua.globals().resetMail(json.dumps(payload))
assert lua.globals().claimAudit().ok
assert lua.eval("inventory:EquipmentItemCount(inventory:GetData())")==len(eqids)
record("mixed_resource_equipment_dispatch",{"pass":True,"equipment_ids":len(eqids),"note":"Equipment construction is a catalog-backed stub; real attachment/ledger/inventory/UoW methods executed."})
lua.globals().resetMail(json.dumps(payload))
lua.execute("local data=inventory:CreateWorkingCopy(); data.capacity=1; inventory:ReplaceData(data); beforeInv=inventory.PayloadJson; beforeRes=resources.PayloadJson; beforeMail=mail.PayloadJson")
failed=lua.globals().claimAudit()
assert not failed.ok and failed.code=="INVENTORY_FULL"
assert lua.eval("inventory.PayloadJson==beforeInv and resources.PayloadJson==beforeRes and mail.PayloadJson==beforeMail")
record("equipment_full_rolls_back_all_assets",{"pass":True,"code":failed.code})
lua.globals().resetMail(json.dumps(payload))
lua.execute("saveFails=true; beforeInv=inventory.PayloadJson; beforeRes=resources.PayloadJson; beforeMail=mail.PayloadJson")
failed=lua.globals().claimAudit()
assert not failed.ok and failed.code=="SAVE_FAILED"
assert lua.eval("inventory.PayloadJson==beforeInv and resources.PayloadJson==beforeRes and mail.PayloadJson==beforeMail")
lua.execute("saveFails=false")
assert lua.globals().claimAudit().ok
for k in all_items: assert lua.globals().balanceOf(k)==expected_balances[k]
record("mixed_failed_save_retry_pays_once",{"pass":True})
lua.globals().stoneId=stone
policy=lua.eval("_OperatorAccountFieldCatalogLogic:AssetPolicy('STACKABLE',stoneId)")
evaluation=lua.eval("_OperatorAssetMutationLogic:Evaluate({gold=0},{stackables={[stoneId]=3}},nil,nil,{{kind='STACKABLE',id=stoneId,quantity='1'}},true)")
assert policy.reclaimAllowed and evaluation.ok, evaluation.code
lua.execute("""
local resourceData,inventoryData={gold=0},{stackables={[stoneId]=3}}
local plan=_OperatorAssetMutationLogic:Evaluate(resourceData,inventoryData,nil,nil,{{kind='STACKABLE',id=stoneId,quantity='1'}},true)
assert(_OperatorAssetMutationLogic:Apply(resourceData,inventoryData,nil,nil,plan,true).ok)
assert(inventoryData.stackables[stoneId]==2)
for id,_ in pairs(skillIds) do
    assert(_OperatorAccountFieldCatalogLogic:AssetPolicy('STACKABLE','skill_stone.'..id).reclaimAllowed)
end
for _,id in ipairs({'skill_stone.','skill_stone.NOT_REGISTERED','arbitrary.dotted','skill_stone.skill_power_strike.extra'}) do
    assert(not _OperatorAccountFieldCatalogLogic:AssetPolicy('STACKABLE',id).reclaimAllowed)
end
-- Released legacy wallet balances remain reclaimable through the stored-asset boundary.
assert(_OperatorAccountFieldCatalogLogic:AssetPolicy('WALLET','major_remedy').reclaimAllowed)
""")
record("skill_stone_reclaim",{"pass":True,"code":evaluation.code,"id":stone})
# Execute the authored event body; stock harness extracts methods only.
source=(ROOT/"RootDesk/MyDesk/Operator/Application/OperatorOperationRecoveryLogic.mlua").read_text(encoding="utf8")
body=re.search(r"handler OnOperatorHint\(LiveOpsRevisionChangedEvent event\)\s*\n(.*?)^\tend",source,re.M|re.S).group(1)
lua.globals().hintBody=lua.eval("function(self,event)\n"+body+"\nend")
lua.globals().operatorInboxReader=h.load_class("OperatorOperationStorageLogic", {"ReadInbox"}).ReadInbox
lua.execute("""
remoteReads, remoteExecutions = 0, 0
reservedActionEnabled = true
remoteJobProfile = 'remote-profile'
_OperatorFeatureGateSupportLogic={IsEnabled=function(_,flag)
    return flag=='OPERATOR_RESERVED_ACTION_ENABLED' and reservedActionEnabled
end}
remoteSave = _PlayerSaveCoordinatorComponent
remoteManager = {RequestReady=true}
remoteOwner = {PlayerComponent={UserId="remote-user",ProfileCode="remote-profile"},
    GetComponent=function(_,name)
        if name=="script.PlayerSaveCoordinatorComponent" then return remoteSave end
        if name=="script.PlayerDBManagerComponent" then return remoteManager end
    end}
_UserService={GetUserEntityByUserId=function() return remoteOwner end}
_OperatorOperationStorageLogic={
    ReadInbox=operatorInboxReader,
    InboxKey=function(_,p) return "inbox:"..p end,JobKey=function(_,id) return "op:"..id end,
    Read=function(_,key)
        remoteReads=remoteReads+1
        if key=="inbox:remote-profile" then return {ok=true,data={kind="DE_OPERATOR_INBOX",schemaVersion=1,profileCode="remote-profile",operationIds={"remote-op"}}} end
        return {ok=true,data={state="WAITING_TARGET",targetProfileCode=remoteJobProfile},raw="fixture"}
    end}
_OperatorOperationLogic={ExecuteOnline=function() remoteExecutions=remoteExecutions+1 end}
hint={PolicyKey="OPERATOR_PLAYER_ACTION",TargetUserId="remote-user"}
hintBody(_OperatorOperationRecoveryLogic,hint)
""")
assert lua.globals().remoteReads==2 and lua.globals().remoteExecutions==1
assert lua.globals().remoteSave.RequestReady is None
record("cross_instance_hint_readiness",{"pass":True,"reads":2,"executions":1})
lua.execute("""
remoteManager.RequestReady=false
hintBody(_OperatorOperationRecoveryLogic,hint)
assert(remoteExecutions==1 and remoteReads==2)
remoteManager.RequestReady=true; remoteSave.Closing=true
hintBody(_OperatorOperationRecoveryLogic,hint)
assert(remoteExecutions==1 and remoteReads==2)
remoteSave.Closing=false
hint.PolicyKey='OTHER'; hintBody(_OperatorOperationRecoveryLogic,hint)
assert(remoteExecutions==1 and remoteReads==2)
hint.PolicyKey='OPERATOR_PLAYER_ACTION'
""")
record("hint_rejects_unready_closing_or_unrelated",{"pass":True})
lua.execute("""
reservedActionEnabled=false
hintBody(_OperatorOperationRecoveryLogic,hint)
assert(remoteReads==2 and remoteExecutions==1)
reservedActionEnabled=true
remoteJobProfile='different-profile'
hintBody(_OperatorOperationRecoveryLogic,hint)
assert(remoteReads==4 and remoteExecutions==1)
remoteJobProfile='remote-profile'
""")
record("hint_respects_feature_gate_and_bound_target",{"pass":True})
# Reject malformed equipment before either catalog publication or any reward mutation.
lua.execute("""
_DataService={GetTable=function()
 return {GetRowCount=function() return 1 end,GetCell=function(_,row,col)
    local data={templateId="AUDIT_ONLY",title="audit",sender="audit",retentionDays="7",attachmentJson=badAttachment,enabled="true"}
    return data[col] or ""
 end}
end}
""")
bad_equipment=[{"templateId":eqids[0]},"wrong",7,False,[False],[{}],
               [{"templateId":7}],[{"templateId":""}],
               [{"templateId":"AUDIT_NONEXISTENT_TEMPLATE"}],
               {"1":{"templateId":eqids[0]}},
               [{"templateId":eqids[0]},False]]
for equipment_value in bad_equipment:
    bad={"items":{"gold":5},"equipment":equipment_value}
    lua.globals().badAttachment=json.dumps(bad)
    candidate=lua.eval("_MailCatalogLogic:BuildCandidate()")
    assert not candidate.ok and candidate.code.startswith('MAIL_ATTACHMENT_EQUIPMENT_INVALID:'),candidate.code
    for mode in ('Claim','ClaimAll'):
        lua.globals().resetMail(json.dumps(bad))
        lua.execute("beforeInv=inventory.PayloadJson; beforeRes=resources.PayloadJson; beforeMail=mail.PayloadJson")
        result=lua.globals().claimAudit() if mode=='Claim' else lua.eval('_GeneralMailLogic:ClaimAll(owner,"bad-all")')
        assert not result.ok and result.code=='MAIL_ATTACHMENT_EQUIPMENT_INVALID',result.code
        assert lua.eval('inventory.PayloadJson==beforeInv and resources.PayloadJson==beforeRes and mail.PayloadJson==beforeMail and saveAttempts==0')
record("invalid_equipment_rejected_without_mutation",{"pass":True,"shapes":len(bad_equipment),"claim_paths":2})
lua.globals().validEquipmentId=eqids[0]
lua.execute("""
for _,equipment in ipairs({{[2]={templateId=validEquipmentId}}, {[1]={templateId=validEquipmentId},[3]={templateId=validEquipmentId}}, {[0]={templateId=validEquipmentId}}, {[1.5]={templateId=validEquipmentId}}}) do
    assert(_MailCatalogLogic:FindInvalidEquipmentAttachment({equipment=equipment})~='')
end
assert(_MailCatalogLogic:FindInvalidEquipmentAttachment({equipment={}})=='')
assert(_MailCatalogLogic:FindInvalidEquipmentAttachment({items={gold=5}})=='')
""")
record("sparse_equipment_array_rejected",{"pass":True})
lua.globals().badAttachment=json.dumps(payload)
assert lua.eval('_MailCatalogLogic:BuildCandidate().ok')
record("valid_mixed_catalog_attachment",{"pass":True})

# A disconnected recipient still receives the same frozen payload on a later login.
sys.path.insert(0,str(ROOT/"tools/msw/tests/storage"))
from operator_compensation_contract_regression import OperatorCompensationContractRegression
offline=OperatorCompensationContractRegression()
offline.setUp()
offline.lua.execute("""
resetPorts()
local savedRecipient=users["recipient-user"]
users["recipient-user"]=nil
offlineQueued=command("operator-user","recipient-user","FIXTURE_A","offline-review-1")
assert(offlineQueued.ok,offlineQueued.code)
local queued=queueState("recipient-user")
_MailCatalogLogic.MailTemplates.FIXTURE_A.attachmentJson='{"gold":999}'
users["recipient-user"]=savedRecipient
local mailbox={mails={},delivered={},claimed={}}
local staged=compensation:StageFrozen(savedRecipient,mailbox,queued.data.deliveries[1])
assert(staged.ok,staged.code)
assert(mailbox.mails["mail:offline-review-1"].attachmentJson=='{"gold":10}')
local repeated=compensation:StageFrozen(savedRecipient,mailbox,queued.data.deliveries[1])
assert(repeated.ok and repeated.duplicate)
""")
record("offline_frozen_queue_then_login_stage",{"pass":True,"note":"Native user absence and storage are ports; actual queue/staging methods execute. Attachment is retained unchanged."})
# Serialize claims with distinct action IDs across a yielding save.
lua.execute("""
resetMail('{"items":{"gold":5}}')
manager.RequestReady=true
manager.BlockUnsafeSaves=function(_,reason) print("BLOCK_PORT",reason) end
-- The real RunAccountOperation records request context on the manager's engine _T table.
manager._T=manager._T or {}
local realCoordinator=_PlayerSaveCoordinatorComponent
realCoordinator.RequestReady=nil -- remove synthetic defect-control field
realCoordinator.Entity=owner
realCoordinator.DomainGenerations={GeneralMail=0,Resources=0,Inventory=0}
realCoordinator.SavedDomainGenerations={GeneralMail=0,Resources=0,Inventory=0}
realCoordinator.OperationInProgress=false
realCoordinator.WriteInProgress=false
realCoordinator.Closing=false
local previousGet=owner.GetComponent
owner.GetComponent=function(self,name)
    if name=="script.PlayerSaveCoordinatorComponent" then return realCoordinator end
    return previousGet(self,name)
end
local oldSave=manager.SaveDomainsAtomicAndWait
local firstSave=true
manager.SaveDomainsAtomicAndWait=function(self,keys,reason)
    if firstSave then firstSave=false; coroutine.yield("saving-first-claim") end
    return oldSave(self,keys,reason)
end
wait=function() coroutine.yield("waiting-for-account") end
local firstResult,secondResult
local first=coroutine.create(function()
    firstResult=realCoordinator:RunAccountOperation("claim-a",true,function()
        local ok,res=xpcall(function() return _GeneralMailLogic:Claim(owner,"audit","first-action") end,debug.traceback)
        if not ok then print(res); error(res) end
        return res
    end)
end)
local second=coroutine.create(function()
    secondResult=realCoordinator:RunAccountOperation("claim-b",true,function()
        return _GeneralMailLogic:Claim(owner,"audit","second-action")
    end)
end)
local ok,phase=coroutine.resume(first); assert(ok and phase=="saving-first-claim",tostring(phase))
ok,phase=coroutine.resume(second); assert(ok and phase=="waiting-for-account",tostring(phase))
assert(saveAttempts==0)
ok,phase=coroutine.resume(first); assert(ok,tostring(phase))
ok,phase=coroutine.resume(second); assert(ok,tostring(phase))
assert(firstResult.ok and secondResult.ok and secondResult.code=="ALREADY_CLAIMED")
assert(balanceOf("gold")==5 and saveAttempts==1)
assert(not realCoordinator.OperationInProgress)
""")
record("overlapping_claims_different_action_ids",{"pass":True,"gold":5,"commits":1,"second":"ALREADY_CLAIMED","note":"Authored RunAccountOperation and Claim; coroutine schedules native-yield test ports."})
print("PASS: %d reward/offline/concurrency regression scenarios" % len(results))
