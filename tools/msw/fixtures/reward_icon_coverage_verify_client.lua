-- Run only after OPEN_REWARD_SUMMARY transition completion/ownership is confirmed in normal logs.
assert(_UIScreenStateLogic.CurrentLayer == "MODAL" and _UIScreenStateLogic.CurrentScreen == "REWARD_SUMMARY")
local view = _RewardSummaryUILogic
local failures, checked = 0, 0
for index, data in ipairs(view.CurrentSummary.rows or {}) do
    local row = (view.RowEntityByIndex or {})[index]
    if isvalid(row) then
        local icon = row:GetChildByName("Icon", false)
        -- Grid slots carry no label; the name lives in the hover card (RewardRowPresenterLogic.DetailCard).
        local ok = isvalid(icon) and icon.Enable and icon.SpriteGUIRendererComponent.Color.a == 1
            and icon.SpriteGUIRendererComponent.ImageRUID.DataId ~= ""
            and _RewardRowPresenterLogic:DetailCard(data).title ~= ""
        if data.kind == "SUPPLY" then
            ok = ok and icon.SpriteGUIRendererComponent.ImageRUID.DataId == "8f60ea094565421192284c7b364382d5"
        end
        if not ok then failures = failures + 1 end
        checked = checked + 1
        log("REWARD_ICON_UI kind=" .. data.kind .. " id=" .. tostring(data.resourceId or data.templateId or "supply")
            .. " ok=" .. tostring(ok) .. " ruid=" .. tostring(icon.SpriteGUIRendererComponent.ImageRUID.DataId))
    end
end
-- One recycled authored row exercises every resource, including the three converted mana types.
local row = _EntityService:GetEntityByPath("/ui/RewardSummaryUI/ScreenRoot/Window/ScrollViewport/Content/ItemTemplate")
for _, data in ipairs(view.CurrentSummary.rows or {}) do
    view:BindResourceIcon(row, data)
    local icon = row:GetChildByName("Icon", false)
    local ok = icon.Enable and icon.SpriteGUIRendererComponent.ImageRUID.DataId ~= ""
        and _RewardRowPresenterLogic:LabelText(data) ~= ""
    if not ok then failures = failures + 1 end
    log("REWARD_ICON_CASE kind=" .. data.kind .. " id=" .. tostring(data.resourceId or data.templateId or "supply")
        .. " ok=" .. tostring(ok))
end
for _, id in ipairs(_ManualProgressionCargoSupportLogic:GetOrderedResourceIds()) do
    view:BindResourceIcon(row, {kind = "RESOURCE_ITEM", resourceId = id, quantity = 1})
    local icon = row:GetChildByName("Icon", false)
    local ok = icon.Enable and icon.SpriteGUIRendererComponent.ImageRUID.DataId ~= ""
    if not ok then failures = failures + 1 end
    log("REWARD_ICON_RESOURCE id=" .. id .. " ok=" .. tostring(ok))
end
view:BindResourceIcon(row, {kind = "SKILL_STONE", templateId = "skill_stone.skill_monster_mon_slime", quantity = 1})
view:BindResourceIcon(row, {kind = "SUPPLY", quantity = -25})
local icon = row:GetChildByName("Icon", false)
local inset = icon:GetChildByName("SkillStoneSkillIcon", false)
if not icon.Enable or inset.Enable then failures = failures + 1 end
log("REWARD_ICON_RECYCLE ok=" .. tostring(icon.Enable and not inset.Enable))
local loaded = _ResourceService:LoadSpriteAndWait("8f60ea094565421192284c7b364382d5")
if loaded == nil then failures = failures + 1 end
log("REWARD_ICON_ALL_DONE visible=" .. tostring(checked) .. " failures=" .. tostring(failures)
    .. " meatLoaded=" .. tostring(loaded ~= nil))
