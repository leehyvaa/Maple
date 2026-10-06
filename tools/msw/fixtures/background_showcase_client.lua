-- Run after the HOME button has navigated to BACKGROUND_SHOWCASE.
-- Exercises registered ButtonClickEvent callbacks, not physical mouse hit testing.
assert(_UIScreenStateLogic.CurrentScreen == "BACKGROUND_SHOWCASE", "wait for navigation")
local demo = _BackgroundShowcaseUILogic
assert(demo.IsOpen and demo:Find("").EnabledInHierarchy)
assert(#demo.Variants == 5 and not isvalid(demo:Find("/TabSNOW_HARBOR")))
local function click(entity)
    assert(isvalid(entity) and entity.EnabledInHierarchy and isvalid(entity.ButtonComponent))
    entity:SendEvent(ButtonClickEvent(entity))
end
local cases = 0
for _, mode in ipairs({"ORE", "EVENT"}) do
    click(demo:Find("/Mode" .. mode))
    assert(demo.Mode == mode)
    for _, variant in ipairs(demo.Variants) do
        click(demo:Find("/Tab" .. variant))
        assert(demo.Variant == variant)
        local activity, event = demo:Find("/ActivityPreview"), demo:Find("/EventPreview")
        assert(activity.Enable == (mode == "ORE") and event.Enable == (mode == "EVENT"))
        local scene = (mode == "ORE" and activity or event):GetChildByName("Forest")
        local active = 0
        for _, child in ipairs(scene.Children:ToTable()) do
            if child.Enable then active = active + 1 assert(child.Name == variant) end
        end
        assert(active == 1)
        local floor = scene:GetChildByName(variant):GetChildByName("Ground")
        assert(not isvalid(scene:GetChildByName("SNOW_HARBOR")))
        local expectedFloor = ({FOREST=1,LAVA=5,CANYON=23,SNOW_FOREST=4,RUINS=23})[variant]
        assert(#floor.Children:ToTable() == expectedFloor)
        if mode == "ORE" then
            assert(floor.UITransformComponent.anchoredPosition.y == -217)
            for i = 1, 3 do
                local ore = demo:Find("/ActivityPreview/Ore" .. tostring(i))
                assert(ore.EnabledInHierarchy and ore.UITransformComponent.anchoredPosition.y == -217)
            end
        else
            assert(demo:Find("/EventPreview/Illustration").EnabledInHierarchy)
        end
        local label = demo:Find("/Selection").TextGUIRendererComponent.Text
        assert(not string.find(label, "ui.background_showcase.", 1, true), "unresolved localization")
        cases = cases + 1
    end
end
assert(#demo.Handlers.__clickBindings == 8, "one connection per control")
click(demo:Find("/Close"))
log("DE-TEST BACKGROUND_SHOWCASE_PASS cases=" .. tostring(cases) .. " callbacks=8 closeRequested=true snowBRemoved=true")
