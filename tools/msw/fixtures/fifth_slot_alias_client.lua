-- Navigate + client Load response injection. Never Apply or send a character mutation.
_SkillLoadoutUILogic:Close()
_UIScreenStateLogic:Navigate("OPEN_MANAGEMENT","")
local ready=false
for i=1,150 do
 wait(0.1)
 if _UITransitionStatusLogic:IsIdle() and _UIScreenStateLogic.CurrentScreen=="MANAGEMENT"
  and _ExpeditionMaintenanceUILogic.Snapshot~=nil then ready=true break end
end
assert(ready,"management owner/load missing")
local id=_ExpeditionMaintenanceUILogic.Snapshot.characters[1].characterId
_UIScreenStateLogic:Navigate("OPEN_CHARACTER_SKILLS",_HttpService:JSONEncode({characterId=id}))
local view=_SkillLoadoutUILogic
ready=false
for i=1,100 do
 wait(0.1)
 if view.IsOpen and view.PendingId=="" and view.Character~=nil then ready=true break end
end
assert(ready and _UIScreenStateLogic.CurrentScreen=="MANAGEMENT","loadout owner/load missing")
local originalJson=_HttpService:JSONEncode(view.Snapshot)
local fake=_HttpService:JSONDecode(originalJson)
local character=nil
for _,c in ipairs(fake.characters) do if c.characterId==id then character=c break end end
assert(character~=nil,"preview member missing")
character.promotion=4 character.uniqueSkillLevel=5 character.runLockId="" character.retired=false
character.uniqueSkillId="unique_v2_vitality_s1" character.equippedUniqueSkillId="unique_v2_vitality_s1"
character.uniqueSkillsByStage={stage1="unique_v2_vitality_s1",stage2="unique_v2_vitality_s2",
 stage3="unique_v2_vitality_s3",stage4="unique_v2_vitality_s4",stage5="unique_v2_vitality_s5"}
character.skillSlots={slot1="",slot2="",slot3="",slot4="",slot5="unique_v2_vitality"}
character.skillSlotMetadata={schemaVersion=1,slot5={skillId="unique_v2_vitality",source="INHERITED",
 inheritedLevel=4,masteryLevel=7,masteryExp=90}}
fake.pendingJobs={schemaVersion=1}
view.PendingId="alias-preview-".._UtilLogic:NewGuid() view.PendingOperation="Load"
_UIPresentationEventBusLogic:Publish("REQUEST_RESULT","Load",_HttpService:JSONEncode({ok=true,code="OK",
 clientActionId=view.PendingId,payloadJson=_HttpService:JSONEncode(fake)}))
assert(view.PendingId=="" and view.Character.skillSlotMetadata.slot5.inheritedLevel==4,"preview response missing")
-- OnBeginPlay wires these methods unchanged to Slot6 and Stone1..4.
view:SelectSlot(6) view:SelectStone(4)
assert(view.SelectedSkillId=="unique_v2_vitality_s4" and not view:CanChange())
assert(not view:Find("Apply").ButtonComponent.Enable,"duplicate Apply still enabled")
view:SelectStone(3)
assert(view.SelectedSkillId=="unique_v2_vitality_s3" and view:CanChange())
assert(view:Find("Apply").ButtonComponent.Enable and view.PendingId=="","distinct stage unavailable or mutation submitted")
view:SelectSlot(5) view:SelectStone(4)
assert(view.SelectedSkillId=="unique_v2_vitality_s4" and view.Entries[5].level==4 and view:CanChange(),"same fifth-stage candidate missing")
local preserved=_PresentationCopyCatalogLogic:Text("ui.skillmastery.same_skill")
assert(view:MasteryRefundConfirmation()==preserved,"same fifth-stage offered destructive refund")
-- Apply's first click only reviews; do not invoke its confirmation click.
view:Apply()
assert(view.Confirming and view.PendingId=="" and view:Find("Detail").TextGUIRendererComponent.Text==preserved,
 "same fifth-stage review submitted a mutation or lost preservation text")
view:SelectStone(3)
local refund=_SkillRulePresentationLogic:MasteryRefundAmountText(10,true)
assert(view:MasteryRefundConfirmation()~=preserved
 and string.find(view:MasteryRefundConfirmation(),refund,1,true),"different fifth-stage refund missing")
view:Apply()
assert(view.Confirming and view.PendingId==""
 and string.find(view:Find("Detail").TextGUIRendererComponent.Text,refund,1,true),"different fifth-stage review invalid")
assert(view:AcceptSnapshot(originalJson),"original client projection not restored")
view:Close()
assert(not view.IsOpen and not view.Root.Enable,"preview popup not closed")
log("FIFTH_SLOT_ALIAS_CLIENT_PASS owner=MANAGEMENT duplicateApplyDisabled=true distinctStageEnabled=true sameFifthStagePreserved=true differentFifthStageRefund=10 originalViewRestored=true noMutationRequest=true")
