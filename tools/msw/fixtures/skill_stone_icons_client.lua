-- Run after Navigate("OPEN_WAREHOUSE", "") has completed in client.
-- This renders sample visuals only; it does not grant, consume, or save items.
assert(_UIScreenStateLogic.CurrentLayer == "MODAL" and _UIScreenStateLogic.CurrentScreen == "MANAGEMENT")
local prefix = "/ui/ExpeditionMaintenanceUI/ScreenRoot/Window"
local parent = _EntityService:GetEntityByPath(prefix)
local template = _EntityService:GetEntityByPath(prefix .. "/GrowthItemsTab/GrowthItemScroll/GrowthItemSlot1/MotionContent/Icon")
assert(isvalid(parent) and isvalid(template))
local examples = {
    {"COMMON", "skill_monster_mon_slime"},
    {"RARE", "skill_monster_mon_stump"},
    {"EPIC", "skill_monster_mon_forest_copper_drake_elite"},
    {"LEGENDARY", "skill_monster_boss_dimensional_forest"},
    {"ULTIMATE", "skill_monster_boss_crimson_balrog"},
}
local failures = 0
local samples = {}
local resources = {}
for index, sample in ipairs(examples) do
    local itemId = "skill_stone." .. sample[2]
    local visual = _GrowthItemCatalogLogic:GetSkillStoneVisual(itemId)
    assert(visual ~= nil)
    table.insert(resources, {grade = sample[1], stone = visual.stoneRuid, icon = visual.iconRuid})
    local icon = _SpawnService:SpawnByEntity(template, "StoneReview" .. tostring(index), Vector3.zero, parent)
    table.insert(samples, icon)
    icon.UITransformComponent.RectSize = Vector2(86, 86)
    icon.UITransformComponent.anchoredPosition = Vector2((index - 3) * 100, 0)
    icon.UITransformComponent.UIScale = Vector3.one
    icon.Enable = true
    local applied = _SkillStoneIconPresentationLogic:Apply(icon, itemId)
    local inset = icon:GetChildByName("SkillStoneSkillIcon", false)
    local image = inset:GetChildByName("Image", false)
    local backing = inset:GetChildByName("Backing", false)
    local ok = applied and visual.grade == sample[1]
        and inset.Enable and image.SpriteGUIRendererComponent.ImageRUID.DataId == visual.iconRuid
        and icon.SpriteGUIRendererComponent.ImageRUID.DataId == visual.stoneRuid
        and math.abs(inset.UITransformComponent.UIScale.x - 46.44) < 0.01
        and backing.PolygonGUIRendererComponent.Color.a == 1
    if not ok then failures = failures + 1 end
    log("SKILL_STONE_UI grade=" .. sample[1] .. " ok=" .. tostring(ok)
        .. " stone=" .. tostring(icon.SpriteGUIRendererComponent.ImageRUID.DataId)
        .. " icon=" .. tostring(image.SpriteGUIRendererComponent.ImageRUID.DataId)
        .. " side=" .. tostring(inset.UITransformComponent.UIScale.x))
    _SkillStoneIconPresentationLogic:Apply(icon, "mastery_stone")
    if inset.Enable then failures = failures + 1 end
end
log("SKILL_STONE_ALL_DONE grades=5 failures=" .. tostring(failures))
for _, resource in ipairs(resources) do
    local loaded = _ResourceService:LoadSpriteAndWait(resource.stone)
    local skillLoaded = _ResourceService:LoadSpriteAndWait(resource.icon)
    log("SKILL_STONE_RESOURCE grade=" .. resource.grade .. " stone=" .. tostring(loaded ~= nil)
        .. " icon=" .. tostring(skillLoaded ~= nil))
end
wait(3)
for _, icon in ipairs(samples) do if isvalid(icon) then _EntityService:Destroy(icon) end end
