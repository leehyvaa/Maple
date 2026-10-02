-- Client-only preview input; route normally and never submit a growth mutation.
_UIScreenStateLogic:Navigate("OPEN_MANAGEMENT","")
local remaining=6
while not _UITransitionStatusLogic:IsIdle() and remaining>0 do wait(0.1) remaining=remaining-0.1 end
assert(_UIScreenStateLogic.CurrentScreen=="MANAGEMENT" and _UITransitionStatusLogic:IsIdle(),"management owner missing")
local payload=[=[{"characterId":"preflight-review","offerId":"preview-only","inheritedSkillId":"unique_v2_frost","inheritedSkillLevel":4,"skillSlots":{"slot1":"unique_v2_shadow_s4","slot2":"unique_v2_frost","slot3":"","slot4":"","slot5":""},"skillMastery":{"slot2":{"inheritedLevel":4}},"unlockedSlotCount":5,"skillRules":{"schemaVersion":7,"maxSkillSlots":5,"maxEquippedActive":3,"skillStoneOptions":[],"slotUnlocks":[{"minPromotion":0,"slotCount":1,"activeAllowed":true,"topAllowed":false},{"minPromotion":1,"slotCount":2,"activeAllowed":false,"topAllowed":false},{"minPromotion":2,"slotCount":3,"activeAllowed":true,"topAllowed":false},{"minPromotion":3,"slotCount":4,"activeAllowed":false,"topAllowed":false},{"minPromotion":4,"slotCount":5,"activeAllowed":true,"topAllowed":true}]}}]=]
_UIScreenStateLogic:Navigate("OPEN_SKILL_CHOICE",payload)
remaining=6
while not _UITransitionStatusLogic:IsIdle() and remaining>0 do wait(0.1) remaining=remaining-0.1 end
local v=_SkillChoiceUILogic
assert(_UIScreenStateLogic.CurrentScreen=="SKILL_CHOICE" and _UITransitionStatusLogic:IsIdle() and v.ScreenRoot.Enable,"choice owner missing")
assert(v:GetSkillKind("unique_v2_frost_s1")=="PASSIVE")
assert(v:GetSkillKind("unique_v2_frost_s4")=="ACTIVE")
assert(v:GetSkillKind("unique_v2_frost")=="ACTIVE")
assert(v:EligibleSlotText("unique_v2_frost_s4")=="1, 3, 5")
assert(v:EligibleSlotText("unique_v2_frost_s1")=="1, 2, 3, 4, 5")
assert(v:CountProjectedEquippedKind("ACTIVE","")==2)
assert(v:CountProjectedEquippedKind("ACTIVE","slot1")==1)
assert(v.PendingRequestId=="","preview submitted a request")
log("INHERITED_SKILL_PREFLIGHT_PASS mixedActive=true legacyLevel=true slotsMatched=true owner=SKILL_CHOICE noMutationRequest=true")
_UIScreenStateLogic:Navigate("RETURN_SKILL_PARENT","")
remaining=6
while not _UITransitionStatusLogic:IsIdle() and remaining>0 do wait(0.1) remaining=remaining-0.1 end
assert(_UIScreenStateLogic.CurrentScreen=="MANAGEMENT" and not v.ScreenRoot.Enable and _UITransitionStatusLogic:IsIdle(),"preview cleanup missing")
log("INHERITED_SKILL_PREFLIGHT_CLOSED owner=MANAGEMENT")
