-- Real navigation and presentation events; no mutation RPC or account writes.
_UIScreenStateLogic:Navigate("OPEN_MANAGEMENT","")
local ready=false
for i=1,200 do
    wait(0.1)
    if _UITransitionStatusLogic:IsIdle() and _UIScreenStateLogic.CurrentScreen=="MANAGEMENT"
        and _ExpeditionMaintenanceUILogic.Snapshot~=nil then ready=true break end
end
assert(ready,"management owner/load")
local snapshot=_ExpeditionMaintenanceUILogic.Snapshot
local id=snapshot.characters[1].characterId
local rules=snapshot.skillRules
assert(rules.schemaVersion==7 and rules.skillAliases~=nil,"alias identity DTO")
_UIScreenStateLogic:Navigate("OPEN_CHARACTER_SKILLS",_HttpService:JSONEncode({characterId=id}))
local loadout=_SkillLoadoutUILogic
ready=false
for i=1,100 do
    wait(0.1)
    if loadout.IsOpen and loadout.PendingId=="" and loadout.Character~=nil then ready=true break end
end
assert(ready and _UIScreenStateLogic.CurrentScreen=="MANAGEMENT","loadout visit loaded")
-- Simulate a lost read response locally; no change command is dispatched.
local snapshotJson=_HttpService:JSONEncode(loadout.Snapshot)
rules=_HttpService:JSONDecode(snapshotJson).skillRules
loadout.PendingId="review-read-only-".._UtilLogic:NewGuid()
loadout.PendingOperation="Load"
loadout.PendingRemaining=12
loadout:OnUpdate(12)
assert(loadout.PendingRetryReady and loadout:Find("Apply").ButtonComponent.Enable,"read recheck enabled")
assert(loadout:Find("Apply").TextGUIRendererComponent.Text==_PresentationCopyCatalogLogic:Text("ui.skillchoice.retry_request"),"read recheck copy")
_UIPresentationEventBusLogic:Publish("REQUEST_RESULT","Load",_HttpService:JSONEncode({ok=true,code="OK",
    clientActionId=loadout.PendingId,payloadJson=snapshotJson}))
assert(loadout.PendingId=="" and not loadout.PendingRetryReady,"read recovered")
local absent=_HttpService:JSONDecode(snapshotJson)
for index=#absent.characters,1,-1 do
    if absent.characters[index].characterId==id then table.remove(absent.characters,index) end
end
loadout.SelectedSkillId=loadout.Character.equippedUniqueSkillId or loadout.Character.uniqueSkillId
loadout.Confirming=true
loadout.PendingId="review-member-gone-".._UtilLogic:NewGuid()
loadout.PendingOperation="Load"
_UIPresentationEventBusLogic:Publish("REQUEST_RESULT","Load",_HttpService:JSONEncode({ok=true,code="OK",
    clientActionId=loadout.PendingId,payloadJson=_HttpService:JSONEncode(absent)}))
assert(loadout.Character==nil and loadout.Snapshot==nil and #loadout.Entries==0 and #loadout.Candidates==0,"stale member cleared")
assert(loadout.SelectedSkillId=="" and not loadout.Confirming and not loadout:Find("Apply").ButtonComponent.Enable,"stale selection disabled")
assert(loadout:Find("Status").TextGUIRendererComponent.Text==_PresentationCopyCatalogLogic:Text("ui.skillchoice.loadout.character_missing"),"member missing copy")
assert(loadout:AcceptSnapshot(snapshotJson),"original client view restored")
log("MASTERY_REFUND_MEMBER_GONE_PASS oldSkillsCleared=true confirmCleared=true applyDisabled=true noMutation=true")
loadout:Close()
log("MASTERY_REFUND_LOADOUT_TIMEOUT_PASS recheckVisible=true originalReadConsumed=true noMutation=true")
local function visit(offer)
    _UIScreenStateLogic:Navigate("OPEN_SKILL_CHOICE",_HttpService:JSONEncode({characterId=id,offerId=offer,
        generalSkillId=rules.skillStoneOptions[1].skillId,
        skillSlots={slot1="",slot2="",slot3="",slot4="",slot5=""},skillRules=rules,unlockedSlotCount=5}))
    local done=false
    for i=1,100 do
        wait(0.1)
        if _UITransitionStatusLogic:IsIdle() and _UIScreenStateLogic.CurrentScreen=="SKILL_CHOICE"
            and _SkillChoiceUILogic.OfferId==offer then done=true break end
    end
    assert(done,"choice owner and offer")
end
local function reply(action,request,ok)
    _UIPresentationEventBusLogic:Publish("REQUEST_RESULT",action,_HttpService:JSONEncode({ok=ok,code="VERSION_CONFLICT",
        clientActionId=request,payloadJson=_HttpService:JSONEncode({masteryRefund={stones=10}})}))
end
visit("refund-review-A")
local view=_SkillChoiceUILogic
local old=view:BeginOwnedRequest("ResolveSkillChoice","review-only-")
assert(old~="" and view.PendingRemaining>0 and not view.PendingRetryReady
    and not view.GeneralButton.Enable and not view.Slot1Button.Enable,"pending controls locked with armed deadline")
log("MASTERY_REFUND_DEADLINE_PASS armedBeforeRender=true pendingControlsLocked=true noMutation=true")
visit("refund-review-B")
assert(view.PendingRequestId=="" and view.GeneralButton.Enable,"new visit unlocked")
reply("ResolveSkillChoice",old,true)
assert(view.ScreenRoot.Enable and view.OfferId=="refund-review-B" and view.PendingRequestId=="","old reply ignored")
local current=view:BeginOwnedRequest("ResolveSkillChoice","review-only-")
view.PendingRemaining=12
view:OnUpdate(12)
assert(view.PendingRetryReady and view.GeneralButton.Enable,"choice recheck enabled")
assert(view.GeneralButton.Entity.TextGUIRendererComponent.Text==_PresentationCopyCatalogLogic:Text("ui.skillchoice.retry_request"),"choice recheck copy")
reply("RejectSkillChoice",current,true)
assert(view.ScreenRoot.Enable and view.PendingRequestId==current,"wrong operation ignored")
reply("ResolveSkillChoice",current,false)
assert(view.ScreenRoot.Enable and view.PendingRequestId=="" and view.GeneralButton.Enable,"failure allows retry")
local retry=view:BeginOwnedRequest("ResolveSkillChoice","review-only-")
reply("ResolveSkillChoice",current,true)
assert(view.ScreenRoot.Enable and view.PendingRequestId==retry,"old attempt ignored")
reply("ResolveSkillChoice",retry,true)
assert(view.PendingRequestId=="","owned success consumed")
-- Navigate keeps the outgoing root alive during its fade; judge dismissal after transition completion.
ready=false
for i=1,100 do
    wait(0.1)
    if _UITransitionStatusLogic:IsIdle() and _UIScreenStateLogic.CurrentScreen=="MANAGEMENT"
        and not view.ScreenRoot.Enable then ready=true break end
end
assert(ready,"owned success returned to management")
reply("ResolveSkillChoice",retry,true)
assert(view.PendingRequestId=="" and not view.ScreenRoot.Enable
    and _UIScreenStateLogic.CurrentScreen=="MANAGEMENT","duplicate reply ignored after return")
log("MASTERY_REFUND_REPLY_OWNER_PASS foreignIgnored=true wrongOperationIgnored=true retryUnlocked=true duplicateIgnored=true noMutation=true")
_UIScreenStateLogic:Navigate("OPEN_MANAGEMENT","")
