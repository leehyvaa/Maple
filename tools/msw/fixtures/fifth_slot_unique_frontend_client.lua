-- Run in client: Navigate -> member detail -> actual Skill Management button -> slot/candidate/replace events.
-- The unlocked character is a client-only view model. Only the first confirmation button press runs; no mutation RPC.
_UIScreenStateLogic:Navigate("OPEN_MANAGEMENT", "")
local ready = false
for i = 1, 100 do
    if _UIScreenStateLogic.CurrentScreen == "MANAGEMENT" and _UITransitionStatusLogic:IsIdle()
        and (_ExpeditionMaintenanceUILogic.SelectedCharacterId or "") ~= "" then ready = true break end
    wait(0.1)
end
assert(ready, "management load unavailable")
log("DE-TEST FIFTH_FRONTEND_PARENT_READY screen=MANAGEMENT")
_UIScreenStateLogic:Navigate("OPEN_MEMBER_DETAIL", _HttpService:JSONEncode({
    characterId = _ExpeditionMaintenanceUILogic.SelectedCharacterId, tab = "OVERVIEW"}))
ready = false
for i = 1, 100 do
    if _UIScreenStateLogic.CurrentScreen == "MEMBER_DETAIL" and _UITransitionStatusLogic:IsIdle() then ready = true break end
    wait(0.1)
end
assert(ready, "member-detail entry unavailable")
log("DE-TEST FIFTH_FRONTEND_PARENT_READY screen=MEMBER_DETAIL")
local entry = _SkillLoadoutUILogic.ManagementButton.Entity
assert(entry.EnabledInHierarchy and entry.VisibleInHierarchy and entry.ButtonComponent.Enable, "skill management button hidden")
log("DE-TEST FIFTH_FRONTEND_ENTRY button=" .. entry.TextGUIRendererComponent.Text .. " enabled=true visible=true")
entry:SendEvent(ButtonClickEvent())
ready = false
for i = 1, 100 do
    local view = _SkillLoadoutUILogic
    if view.IsOpen and view.PendingId == "" and view.Character ~= nil then ready = true break end
    wait(0.1)
end
assert(ready, "loadout data unavailable")
local v = _SkillLoadoutUILogic
assert(_UIScreenStateLogic.CurrentScreen=="MEMBER_DETAIL" and v.ParentScreen=="MEMBER_DETAIL"
    and v.IsOpen and v.PendingId=="" and v.Character~=nil,"member-detail loadout required")
local saved = {Snapshot=v.Snapshot,Character=v.Character,Entries=v.Entries,Candidates=v.Candidates,
    SelectedSlot=v.SelectedSlot,SelectedSkillId=v.SelectedSkillId,Page=v.Page,Confirming=v.Confirming}
local ok, failure = pcall(function()
    local ch = _MasterDataValueLogic:CopyValue(v.Character)
    ch.promotion,ch.uniqueSkillLevel,ch.runLockId,ch.retired=4,5,"",false
    ch.uniqueSkillId,ch.equippedUniqueSkillId="unique_v2_flurry_s1","unique_v2_flurry_s1"
    ch.uniqueSkillsByStage={stage1="unique_v2_flurry_s1",stage2="unique_v2_frost_s2",
        stage3="unique_v2_shadow_s3",stage4="unique_v2_gravity_s4",stage5="unique_v2_resonance_s5"}
    local inventory={stackables={},dataVersion=saved.Snapshot.inventory.dataVersion}
    local stone=saved.Snapshot.skillRules.skillStoneOptions[1]
    assert(stone~=nil,"projected monster stone required")
    inventory.stackables[stone.itemId]=1
    v.Snapshot={inventory=inventory,skillRules=saved.Snapshot.skillRules,
        characterDataVersion=saved.Snapshot.characterDataVersion,pendingJobs={}}
    v.Character=ch
    v.Entries=_ExpeditionMaintenanceRosterPolicyLogic:BuildCharacterSkillEntries(v.Snapshot,ch)
    v:Find("Slot5"):SendEvent(ButtonClickEvent())
    assert(v.SelectedSlot==5 and not v.Entries[5].locked and #v.Candidates==6,"unlocked mixed list")
    v:Find("Stone2"):SendEvent(ButtonClickEvent())
    assert(v.SelectedSkillId=="unique_v2_frost_s2","candidate button")
    local apply=v:Find("Apply")
    assert(apply.EnabledInHierarchy and apply.VisibleInHierarchy and apply.ButtonComponent.Enable,"visible enabled replace button")
    log("DE-TEST FIFTH_FRONTEND_READY caption="..apply.TextGUIRendererComponent.Text
        .." uniqueCandidates=5 monsterCandidates=1 selected="..v.SelectedSkillId)
    apply:SendEvent(ButtonClickEvent())
    assert(v.Confirming and v.PendingId=="" and apply.ButtonComponent.Enable,"review confirmation without mutation")
    local status=v:Find("Status").TextGUIRendererComponent.Text
    assert(string.find(status,"숙련도가 사라",1,true)~=nil,"mastery-loss warning")
    log("DE-TEST FIFTH_FRONTEND_CONFIRM caption="..apply.TextGUIRendererComponent.Text
        .." enabled=true visible=true warning=true mutationRequests=0")
end)
v.Snapshot,v.Character,v.Entries,v.Candidates=saved.Snapshot,saved.Character,saved.Entries,saved.Candidates
v.SelectedSlot,v.SelectedSkillId,v.Page,v.Confirming=saved.SelectedSlot,saved.SelectedSkillId,saved.Page,saved.Confirming
v:Render()
assert(ok,tostring(failure))
log("DE-TEST FIFTH_FRONTEND_RESTORED clientView=true")
