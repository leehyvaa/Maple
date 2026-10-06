-- Run only after Navigate("OPEN_MANUAL", "") has completed. Presentation-only fixture:
-- no exploration command, reward claim, inventory mutation or account save is issued.
assert(_UIScreenStateLogic.CurrentScreen == "MANUAL_DUNGEON", "Navigate OPEN_MANUAL first")
local view = _ManualExplorationUILogic
local presenter = _ManualExplorationMapPresenterLogic
local themes = {"FOREST", "LAVA", "SNOW", "RUINS", "UNDERWATER", "CANYON", "VOLCANO", "GLACIER"}
local grades = {"LOW", "MID", "UP", "TOP"}
local loaded = {}
local inspected = 0
for _, grade in ipairs(grades) do
    for _, theme in ipairs(themes) do
        local dungeonId = "DUN_" .. grade .. "_" .. theme
        local dto = _ManualExplorationMapViewPolicyLogic:BuildTheme(dungeonId)
        presenter:ApplyTheme(dto, view.ThemeBackdrop, view.ThemeBadge, view.ThemeBadgeText,
            view.ActivityForest, view.EventForest)
        for _, host in ipairs({view.ActivityForest, view.EventForest}) do
            assert(not isvalid(host:GetChildByName("SNOW_HARBOR")), "snow B must be removed")
            local active = 0
            for _, variant in ipairs(host.Children:ToTable()) do
                if variant.Enable then
                    active = active + 1
                    local expected = ({UNDERWATER="CANYON", VOLCANO="LAVA", GLACIER="SNOW"})[theme] or theme
                    if expected == "SNOW" then
                        expected = "SNOW_FOREST"
                    end
                    assert(variant.Name == expected, "wrong landscape for " .. dungeonId)
                    local floor = variant:GetChildByName("Ground")
                    local expectedFloor = ({FOREST=1,LAVA=5,CANYON=23,SNOW_FOREST=4,RUINS=23})[variant.Name]
                    assert(isvalid(floor) and #floor.Children:ToTable() == expectedFloor, "unexpected platform composition")
                    local slots = {FLOOR=true}
                    if variant.Name == "CANYON" or variant.Name == "RUINS" then slots.SURFACE = true end
                    for _, layer in ipairs(variant.Children:ToTable()) do
                        local slot = string.match(layer.Name, "^([A-Z]+)_")
                        if slot ~= nil then
                            slots[slot] = true
                            local artwork = layer:GetChildByName("Artwork")
                            if isvalid(artwork) then
                                assert(layer.SpriteGUIRendererComponent.Color.a == 0, "clip must stay invisible")
                                layer = artwork
                            end
                            assert(layer.Enable and not layer.SpriteGUIRendererComponent.RaycastTarget)
                            assert(layer.SpriteGUIRendererComponent.Type == ImageType.Simple)
                        end
                    end
                    for slot in pairs(slots) do
                        local key = "UI.SCENE_" .. variant.Name .. "." .. slot
                        local ruid = _PresentationAssetCatalogLogic:GetRuid(key)
                        assert(ruid ~= "", "missing " .. key)
                        if not loaded[ruid] then
                            assert(_ResourceService:LoadSpriteAndWait(ruid) ~= nil, "sprite failed " .. key)
                            loaded[ruid] = true
                        end
                    end
                    for _, tile in ipairs(floor.Children:ToTable()) do
                        local artwork = tile:GetChildByName("Artwork")
                        if isvalid(artwork) then
                            assert(tile.SpriteGUIRendererComponent.Color.a == 0, "clip must stay invisible")
                            tile = artwork
                        end
                        assert(tile.Enable and not tile.SpriteGUIRendererComponent.RaycastTarget)
                        assert(tile.SpriteGUIRendererComponent.Type == ImageType.Simple)
                    end
                    if theme == "SNOW" or theme == "GLACIER" then
                        assert(variant.Name == "SNOW_FOREST")
                    end
                end
            end
            assert(active == 1, "exactly one landscape must be active")
            inspected = inspected + 1
        end
    end
end
local dto = _ManualExplorationMapViewPolicyLogic:BuildTheme("DUN_LOW_FOREST")
presenter:ApplyTheme(dto, view.ThemeBackdrop, view.ThemeBadge, view.ThemeBadgeText,
    view.ActivityForest, view.EventForest)
local gatheringView = {mapWindow=view:GetMapWindow(), activityRoot=view.ActivityRoot,
    dungeonId="DUN_LOW_FOREST",
    eventRoot=view.EventRoot, miniGamePopup=view.MiniGamePopup, trapNotice=view.TrapNotice,
    titleText=view.ActivityTitle, logText=view.ActivityLog, ore1=view.Ore1, ore2=view.Ore2,
    ore3=view.Ore3, sealedChest=view.SealedChest, guardian=view.GatherGuardian,
    scout=view.GatherScout, mage=view.GatherMage}
_ManualExplorationActivityPresenterLogic:ApplyGatheringSceneStart({siteKind="ORE"}, gatheringView)
assert(view.ActivityRoot.Enable and not view.EventRoot.Enable)
local floor = view.ActivityForest:GetChildByName("FOREST"):GetChildByName("Ground")
assert(floor.UITransformComponent.anchoredPosition.y == view.Ore1.UITransformComponent.anchoredPosition.y)
assert(view.GatherGuardian.UITransformComponent.anchoredPosition.y == floor.UITransformComponent.anchoredPosition.y)
presenter:AlignActivityGround(view.ActivityRoot,
    _ManualExplorationPresentationCatalogLogic:GetInteger("SQUAD_APPROACH_ACTOR_Y_BASE"))
assert(floor.UITransformComponent.anchoredPosition.y == -120)
_ManualExplorationActivityPresenterLogic:ApplyGatheringSceneStart({siteKind="ORE"}, gatheringView)
assert(floor.UITransformComponent.anchoredPosition.y == -310, "gathering must reset squad platform height")
-- The activity entry must work independently of ApplyTheme and its cached dungeon signature.
gatheringView.dungeonId = "DUN_MID_RUINS"
view.ActivityForest.Enable = false
_ManualExplorationActivityPresenterLogic:ApplyGatheringSceneStart({siteKind="ORE"}, gatheringView)
assert(view.ActivityForest.Enable and view.ActivityForest:GetChildByName("RUINS").Enable)
assert(not view.ActivityForest:GetChildByName("FOREST").Enable)
assert(view.ActivityForest:GetChildByName("RUINS"):GetChildByName("Ground").UITransformComponent.anchoredPosition.y == -310)
view:StartEventPresentation({eventId="evt_abandoned_cart", nodeId="FIXTURE", displayName="Landscape verification",
    hasMultipleChoices=true, choiceLabel="Continue", choice2Label="Pass"})
assert(view.EventRoot.Enable and view.EventForest.Enable and not view.ActivityRoot.Enable)
local c = view:BuildFacadeContext()
_ManualExplorationEventPresentationSupportLogic:ApplyEventLayout(c, true, false, nil)
assert(not view.EventForest.Enable, "altar must hide the landscape stage")
_ManualExplorationEventPresentationSupportLogic:ApplyEventLayout(c, false, false, {})
assert(view.EventForest.Enable, "normal event must restore its landscape")
local count = 0
for _ in pairs(loaded) do count = count + 1 end
log("DE-TEST LANDSCAPE_PASS scenes=" .. tostring(inspected) .. " uniqueSprites=" .. tostring(count)
    .. " oreBaseline=-310 squadBaseline=-120 eventRestore=true")
