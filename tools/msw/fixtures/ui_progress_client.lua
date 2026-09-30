-- Presentation-only samples cloned from registered UI; no gameplay/account writes.
assert(_UIScreenStateLogic.CurrentLayer == "MODAL" and _UIScreenStateLogic.CurrentScreen == "OBJECTIVES")
local parent = _EntityService:GetEntityByPath("/ui/QuestAchievementUI/ScreenRoot/SafeArea/Window")
local samples, failures, checks = {}, 0, 0
local function record(name, ratio, ok, width)
    checks = checks + 1
    if not ok then failures = failures + 1 end
    log("UI_PROGRESS_SAMPLE name=" .. name .. " ratio=" .. tostring(ratio) .. " ok=" .. tostring(ok) .. " width=" .. tostring(width))
end
local function sample(path, name, y)
    local original = _EntityService:GetEntityByPath(path)
    assert(isvalid(original), path)
    local clone = _SpawnService:SpawnByEntity(original, name, Vector3.zero, parent)
    clone.UITransformComponent.AlignmentOption = AlignmentType.Center
    clone.UITransformComponent.Pivot = Vector2(0.5, 0.5)
    clone.UITransformComponent.anchoredPosition = Vector2(176, y)
    clone.Enable = true
    table.insert(samples, clone)
    return clone
end
local power = sample("/ui/ExpeditionDispatchUI/ScreenRoot/Window/Content/MembersStep/SquadAnalysis/PowerBar", "PowerSample", 180)
local mastery = sample("/ui/SkillMasteryUI/Window/RowContainer/Row1/ExpBarBg", "MasterySample", 140)
local hp = sample("/ui/PartyStatusHudUI/ScreenRoot/PlayerPartyRoot/Member1/HPBar", "HpSample", 100)
wait(0.1)
---@type UIFilledProgressBar
local widget = hp:GetComponent("script.UIFilledProgressBar")
-- Native Clone preserves resolved component references from the source instance.
widget.Img_Value = hp:GetChildByName("Fill", false).SpriteGUIRendererComponent
widget.Text = hp:GetChildByName("Text", false).TextGUIRendererComponent
widget.IsInitialized = false
widget:Init()
widget.MaxValue = 100
widget.RenderTextType = 0
widget.RenderPrecision = 0
for _, ratio in ipairs({0, 0.01, 0.5, 1, 1.5, -0.1, 0}) do
    local clamped = math.max(0, math.min(1, ratio))
    _ExpeditionDispatchRosterViewSupportLogic:SetAnalysisGauge(power, ratio)
    _SkillMasteryUILogic:ApplyFill(mastery:GetChildByName("ExpBarFill", false), ratio * 1000, 1000)
    widget:SetValue(ratio * 100)
    wait(0.05)
    local fill = power:GetChildByName("Fill", false)
    record("dispatch", ratio, math.abs(fill.UITransformComponent.RectSize.x - power.UITransformComponent.RectSize.x * clamped) < 0.01
        and fill.Enable == (ratio > 0) and fill.SpriteGUIRendererComponent.Type == ImageType.Sliced
        and fill.SpriteGUIRendererComponent.ImageRUID.DataId == "c26a3cc43a2347979a54ad4d35292271", fill.UITransformComponent.RectSize.x)
    fill = mastery:GetChildByName("ExpBarFill", false)
    record("mastery", ratio, math.abs(fill.UITransformComponent.RectSize.x - mastery.UITransformComponent.RectSize.x * clamped) < 0.01
        and fill.Enable == (clamped > 0), fill.UITransformComponent.RectSize.x)
    fill = hp:GetChildByName("Fill", false)
    record("widget", ratio, math.abs(fill.SpriteGUIRendererComponent.FillAmount - clamped) < 0.001
        and fill.Enable == (clamped > 0) and hp:GetChildByName("Text", false).TextGUIRendererComponent.Text == tostring(math.floor(clamped * 100)) .. "%", fill.UITransformComponent.RectSize.x)
end
-- Read-only inspection of all reskinned probability/loyalty/slider controls.
for i = 0, 5 do
    local fill = _EntityService:GetEntityByPath("/ui/ExpeditionMaintenanceUI/ScreenRoot/Window/GrowthTab/Probability" .. tostring(i) .. "/Fill")
    record("growth-art", i, fill.SpriteGUIRendererComponent.Type == ImageType.Sliced
        and fill.SpriteGUIRendererComponent.ImageRUID.DataId == "c26a3cc43a2347979a54ad4d35292271", fill.UITransformComponent.RectSize.x)
end
local loyalty = _EntityService:GetEntityByPath("/ui/ExpeditionMaintenanceUI/ScreenRoot/Window/CharacterTab/AvatarPanel/LoyaltyBar/Fill")
record("loyalty-art", 0, loyalty.SpriteGUIRendererComponent.Type == ImageType.Sliced
    and loyalty.SpriteGUIRendererComponent.ImageRUID.DataId == "c26a3cc43a2347979a54ad4d35292271", loyalty.UITransformComponent.RectSize.x)
for _, name in ipairs({"VolumeSlider", "BGMVolumeSlider", "SFXVolumeSlider"}) do
    local slider = _EntityService:GetEntityByPath("/ui/HeadquartersUI/SettingsRoot/Window/Content/" .. name .. "/Slider")
    record("slider-art", 0, slider.SpriteGUIRendererComponent.Type == ImageType.Sliced
        and slider.SliderComponent.FillRectImageRUID.DataId == "c26a3cc43a2347979a54ad4d35292271", slider.UITransformComponent.RectSize.x)
end
log("UI_PROGRESS_ALL_DONE checks=" .. tostring(checks) .. " failures=" .. tostring(failures))
for _, clone in ipairs(samples) do if isvalid(clone) then _EntityService:Destroy(clone) end end
