-- Navigate preview and wired callbacks. Open replacement confirmation only; never confirm a mutation.
_UIScreenStateLogic:Navigate("OPEN_MANAGEMENT","")
local ready=false
for i=1,150 do
 wait(0.1)
 if _UITransitionStatusLogic:IsIdle() and _UIScreenStateLogic.CurrentScreen=="MANAGEMENT"
  and _ExpeditionMaintenanceUILogic.Snapshot~=nil then ready=true break end
end
assert(ready,"management owner/load missing")
local rules=_ExpeditionMaintenanceUILogic.Snapshot.skillRules
local base="unique_v2_frost"
assert(_SkillRulePresentationLogic:SameProjectedSkillAtLevels(rules,base,4,base.."_s4",4),"same stage alias mismatch")
assert(not _SkillRulePresentationLogic:SameProjectedSkillAtLevels(rules,base,2,base,4),"different inherited levels collapsed")
local payload=_HttpService:JSONEncode({characterId="stage-preview-".._UtilLogic:NewGuid(),
 offerId="stage-preview-".._UtilLogic:NewGuid(),inheritedSkillId=base,inheritedSkillLevel=4,
 skillSlots={slot1=base,slot2="",slot3="",slot4="",slot5=""},
 skillMastery={schemaVersion=1,slot1={inheritedLevel=2,level=7,exp=90}},skillRules=rules,unlockedSlotCount=5})
_UIScreenStateLogic:Navigate("OPEN_SKILL_CHOICE",payload)
ready=false
for i=1,100 do
 wait(0.1)
 if _UITransitionStatusLogic:IsIdle() and _UIScreenStateLogic.CurrentScreen=="SKILL_CHOICE" then ready=true break end
end
local v=_SkillChoiceUILogic
assert(ready and v.ScreenRoot.Enable,"choice owner missing")
local oldName=_UniqueSkillEvolutionCatalogLogic:Get(base,2).name
local newName=_UniqueSkillEvolutionCatalogLogic:Get(base,4).name
assert(oldName~=newName and v:DisplaySkillName(base)==newName,"incoming stage name incorrect")
assert(v:SlotSkillLabel(1)==oldName,"equipped stage name incorrect")
assert(v:GetSkillKind(base)=="ACTIVE" and v:GetEquippedSkillKind("slot1")=="PASSIVE","incoming stage changed equipped kind")
assert(v:CountProjectedEquippedKind("ACTIVE","")==0,"old passive counted as incoming mixed stage")
wait(0.4)
-- OnBeginPlay binds GeneralButton to OnGeneral and Slot1Button directly to Submit("slot1").
v:OnGeneral()
assert(v.SkillStep=="SLOT","accept callback did not enter slot selection")
v:Submit("slot1")
assert(v.PendingRequestId=="" and v.SkillConfirmPopup.Enable and v.SkillPopupMode=="REPLACE","replacement confirmation was skipped")
assert(string.find(v.SkillConfirmMessage.Text,oldName,1,true)
 and string.find(v.SkillConfirmMessage.Text,newName,1,true),"confirmation did not distinguish stage names")
local expected=_SkillRulePresentationLogic:MasteryRefundAmountText(10,true)
assert(string.find(v.SkillConfirmMessage.Text,expected,1,true),"actual replacement refund preview missing")
assert(not string.find(v.SkillConfirmMessage.Text,_PresentationCopyCatalogLogic:Text("ui.skillmastery.same_skill"),1,true),"different stage claims mastery preserved")
v:CloseSkillConfirmPopup()
_UIScreenStateLogic:Navigate("RETURN_SKILL_PARENT","")
ready=false
for i=1,100 do
 wait(0.1)
 if _UITransitionStatusLogic:IsIdle() and _UIScreenStateLogic.CurrentScreen=="MANAGEMENT" then ready=true break end
end
assert(ready and not v.ScreenRoot.Enable and v.PendingRequestId=="","preview cleanup missing")
log("INHERITED_STAGE_IDENTITY_CLIENT_PASS sameStageAlias=true differentLevelConfirmed=true equippedPassiveSeparate=true namesSeparated=true refundPreview=10 owner=MANAGEMENT noMutationRequest=true")
