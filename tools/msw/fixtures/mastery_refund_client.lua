-- Navigate into the real popup, confirm locally, restore the view; never send a mutation RPC.
_UIScreenStateLogic:Navigate("OPEN_MANAGEMENT", "")
local ready = false
for i=1,200 do
    wait(0.1)
    if _UITransitionStatusLogic:IsIdle() and _UIScreenStateLogic.CurrentScreen=="MANAGEMENT"
        and _ExpeditionMaintenanceUILogic.Snapshot~=nil then ready=true break end
end
assert(ready,"management transition/load required")
local snapshot = _ExpeditionMaintenanceUILogic.Snapshot
assert(snapshot.characters[1] ~= nil,"owned character required")
local id = snapshot.characters[1].characterId
_UIScreenStateLogic:Navigate("OPEN_CHARACTER_SKILLS",_HttpService:JSONEncode({characterId=id}))
local view = _SkillLoadoutUILogic
ready = false
for i=1,100 do
    wait(0.1)
    if view.IsOpen and view.PendingId=="" and view.Character~=nil then ready=true break end
end
assert(ready and _UIScreenStateLogic.CurrentScreen=="MANAGEMENT","skill popup load required")
local original = _HttpService:JSONEncode(view.Snapshot)
local ok, failure = pcall(function()
    local draft = _HttpService:JSONDecode(original)
    local character = nil
    for _, c in ipairs(draft.characters) do if c.characterId==id then character=c break end end
    character.promotion=4 character.runLockId="" character.retired=false
    local rule = draft.skillRules.skillStoneOptions[1]
    assert(rule ~= nil,"skill book required")
    character.skillSlots = {slot1="",slot2="",slot3="",slot4="",slot5=""}
    character.skillSlotMetadata={schemaVersion=1,slot5={skillId=rule.skillId,masteryLevel=7,masteryExp=90}}
    character.skillSlots.slot5=rule.skillId
    local chosen = nil
    for _, option in ipairs(draft.skillRules.skillStoneOptions) do
        if option.skillId~=rule.skillId then chosen=option break end
    end
    assert(chosen ~= nil,"replacement book required")
    draft.inventory.stackables[chosen.itemId]=1 draft.pendingJobs={schemaVersion=1}
    view:AcceptSnapshot(_HttpService:JSONEncode(draft))
    view:SelectSlot(5)
    local index = nil
    for i,candidate in ipairs(view.Candidates) do if candidate.rule.skillId==chosen.skillId then index=i break end end
    assert(index ~= nil,"candidate required")
    view.Page=math.floor((index-1)/4)+1
    view:SelectStone((index-1)%4+1)
    -- OnBeginPlay wires this exact Apply call; first press only confirms.
    view:Find("Apply"):SendEvent(ButtonClickEvent())
    assert(view.Confirming and view.PendingId=="","confirm only; no mutation")
    local label=view:Find("Status").TextGUIRendererComponent
    assert(string.find(label.Text,"10개",1,true),"refund amount visible")
    local detail=view:Find("Detail").TextGUIRendererComponent
    assert(string.find(detail.Text,"50%",1,true) and not string.find(detail.Text,"{",1,true),"live ratio resolved")
    local size=label.Entity.UITransformComponent.RectSize
    local height=label:GetPreferredHeight(label.Text,size.x)
    assert(height<=size.y,"refund confirmation text clipped: "..tostring(height).."/"..tostring(size.y))
    local detailSize=detail.Entity.UITransformComponent.RectSize
    assert(detail:GetPreferredHeight(detail.Text,detailSize.x)<=detailSize.y,"refund policy clipped")
    log("MASTERY_REFUND_CLIENT_PASS amount=10 ratio=50% confirm=true noMutation=true textFits=true height="..tostring(height).." available="..tostring(size.y))
end)
view:AcceptSnapshot(original)
view.PendingId=""
view:Close()
assert(ok,failure)
log("MASTERY_REFUND_CLIENT_RESTORED")

-- The maintenance callback wires this exact button to OpenForMaintenance.
_ExpeditionMaintenanceUILogic.MasteryOpenButton.Entity:SendEvent(ButtonClickEvent())
local masteryView=_SkillMasteryUILogic
assert(masteryView.IsOpen,"mastery button open")
local footer=masteryView.refundNoticeText
local footerSize=footer.Entity.UITransformComponent.RectSize
assert(string.find(footer.Text,"50%",1,true) and not string.find(footer.Text,"{",1,true),"mastery live policy")
assert(footer:GetPreferredHeight(footer.Text,footerSize.x)<=footerSize.y,"mastery footer clipped")
masteryView.closeButton.Entity:SendEvent(ButtonClickEvent())
log("MASTERY_REFUND_FOOTER_PASS ratio=50% textFits=true")

local options=snapshot.skillRules.skillStoneOptions
local old=options[1].skillId
local new=options[2].skillId
_UIScreenStateLogic:Navigate("OPEN_SKILL_CHOICE",_HttpService:JSONEncode({characterId=id,offerId="preview-only",
    generalSkillId=new,skillSlots={slot1=old,slot2="",slot3="",slot4="",slot5=""},
    skillMastery={slot1={level=7,exp=90}},skillRules=snapshot.skillRules,unlockedSlotCount=5}))
ready=false
for i=1,100 do
    wait(0.1)
    if _UITransitionStatusLogic:IsIdle() and _UIScreenStateLogic.CurrentScreen=="SKILL_CHOICE" then ready=true break end
end
assert(ready,"skill choice owner")
local choice=_SkillChoiceUILogic
choice.SkillStep="SLOT" choice.SelectedSkillId=new
choice.Slot1Button.Entity:SendEvent(ButtonClickEvent())
assert(choice.SkillPopupMode=="REPLACE" and choice.SkillConfirmPopup.Enable,"replacement confirm only")
local message=choice.SkillConfirmMessage
local messageSize=message.Entity.UITransformComponent.RectSize
assert(string.find(message.Text,"10개",1,true),"growth preview amount")
assert(message:GetPreferredHeight(message.Text,messageSize.x)<=messageSize.y,"growth confirmation clipped")
log("MASTERY_REFUND_GROWTH_UI_PASS amount=10 textFits=true noMutation=true")
local en=_LocalizationService:GetTranslatorForLocale("en")
local enPolicy=en:GetText("ui.skillmastery.refund_notice")
enPolicy=string.gsub(enPolicy,"{refundPercent}","50")
enPolicy=string.gsub(enPolicy,"{stoneExp}","100")
local enPreview=string.gsub(en:GetText("ui.skillmastery.refund_preview"),"{count}","10")
for _,target in ipairs({{label=footer,text=enPolicy,name="footer"},
    {label=view:Find("Detail").TextGUIRendererComponent,text=enPreview.."\n"..enPolicy,name="detail"},
    {label=message,text="Existing skill -> Replacement skill\n"..enPreview.."\n"..enPolicy,name="growth"}}) do
    local size=target.label.Entity.UITransformComponent.RectSize
    local height=target.label:GetPreferredHeight(target.text,size.x)
    assert(height<=size.y,"English refund clipped "..target.name)
    log("MASTERY_REFUND_EN_FIT name="..target.name.." height="..tostring(height).." available="..tostring(size.y))
end
choice.SkillCancelButton.Entity:SendEvent(ButtonClickEvent())
_UIScreenStateLogic:Navigate("OPEN_MANAGEMENT", "")
