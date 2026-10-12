-- Read-only Maker display fixture for the league match reward chest opening (2026-10-11).
-- No pick request, grant, ACK or save is issued: the committed pick is simulated on the client view only.
-- Run as two maker_execute_script calls, reading maker_logs(kind="normal") after each:
--   STEP = 1 : opens Stage 1 through the real route. Wait for
--              "DE-UI TRANSITION_DONE action=OPEN_LEAGUE_MATCH_SETTLEMENT".
--   STEP = 2 : opens the chest popup and plays the opening for a pick of slot 3. Expected [VRF] lines:
--              DE-LEAGUE CHEST_OPENING_BEGIN cards=3 openedAt=1.95
--              -> CHEST_BURST slot=1 (~0.75 s) -> slot=2 (~1.35 s) -> slot=3 picked=true (~1.95 s)
--              -> CHEST_FOCUS_BEGIN elapsed≈3.95 -> CHEST_REWARD_READY elapsed≈4.4.
-- Leave the popup with Navigate("OPEN_PRODUCT_HOME", "") rather than its close button: this synthetic
-- settlement is not the flow's real settlement, so the close button's Stage 1 continuation has nothing to ACK.
local STEP = 1

if STEP == 1 then
    local settlement = {
        settlementId = "fixture-chest-opening", available = true, tierId = "BRONZE", phase = "REGULAR", roundIndex = 3,
        playerEntries = {
            {placement = 1, displayName = "Fixture", score = 1230, gainedPoints = 10, isPlayer = true},
            {placement = 2, displayName = "Rival B", score = 980, gainedPoints = 7},
        },
        playerSummary = {placement = 1, score = 1230, gainedPoints = 10,
            scoreBreakdown = {base = 300, resource = 610, token = 0, rivalDefeat = 120, bossBonus = 200, total = 1230}},
        rewardChest = {available = true, count = 3, picked = false},
    }
    _UIScreenStateLogic:Navigate("OPEN_LEAGUE_MATCH_SETTLEMENT", _HttpService:JSONEncode({settlement = settlement}))
else
    local view = _LeagueMatchSettlementUILogic
    assert(_UIScreenStateLogic.CurrentScreen == "LEAGUE_MATCH_SETTLEMENT", "WRONG_OWNER")
    view:OnNextButtonClicked()
    -- labelKey mirrors LeagueRewardChestData: the server rejects a row without one, so real slots always carry it.
    local chest = {available = true, count = 3, picked = true, pickedSlot = 3, slots = {
        {slot = 1, itemId = "gold", amount = 30000, labelKey = "ui.runhistory.gold",
            iconRuid = "af1d69e034b449bfb12a736c42bb9c72", picked = false},
        {slot = 2, itemId = "expedition_token", amount = 100, labelKey = "shop.currency.expedition_token",
            iconRuid = "cdb33c8958134b088627c56ba0731bbd", picked = false},
        {slot = 3, itemId = "dimension_crystal_fragment", amount = 10, labelKey = "ui.growthitem.dimension_crystal_fragment.name",
            iconRuid = "b45fe7d3211b45098181611996872848", picked = true},
    }}
    view.CachedSettlement.rewardChest = chest
    -- Same order as OnRewardChestResult for an on-screen pick: start the opening, then render.
    view:BeginChestOpening(chest)
    view:RenderRewardChest(chest)
    local homeX = view.ChestButtons[3].UITransformComponent.anchoredPosition.x
    assert(homeX > 0, "RIGHT_CARD_HOME")
    for slot=1,3 do
        assert(view:ChestChild(slot,"AmountText").TextGUIRendererComponent.Text == "", "INITIAL_LABEL")
    end
    local prompt = _EntityService:GetEntityByPath(view.ChestPopupPath .. "/Panel/Prompt")
    log("[VRF] CHEST_COPY prompt=" .. prompt.TextGUIRendererComponent.Text .. " initialLabels=empty")
    _TimerService:SetTimerOnce(function()
        assert(view:ChestChild(1,"OpenIcon").Enable and not view:ChestChild(2,"OpenIcon").Enable, "LEFT_FIRST")
        log("[VRF] CHEST_LEFT_FIRST_PASS")
    end, 0.9)
    _TimerService:SetTimerOnce(function()
        for slot=1,3 do assert(view.ChestButtons[slot].Enable, "HOLD_ALL_CARDS") end
        assert(not _LeagueChestOpeningPresenterLogic.Sequence.notified, "EARLY_REWARD")
        log("[VRF] CHEST_HOLD_PASS allCards=true reward=false")
    end, 3.7)
    _TimerService:SetTimerOnce(function()
        local x = view.ChestButtons[3].UITransformComponent.anchoredPosition.x
        assert(not view.ChestButtons[1].Enable and not view.ChestButtons[2].Enable, "DISCARD_CARDS")
        assert(x > 0 and x < homeX, "SLIDE_PROGRESS")
        view:RenderRewardChest(chest)
        assert(not view.ChestButtons[1].Enable and not view.ChestButtons[2].Enable, "REPAINT_DISCARDED")
        log("[VRF] CHEST_SLIDE_PASS x=" .. tostring(x) .. " homeX=" .. tostring(homeX))
    end, 4.1)
    _TimerService:SetTimerOnce(function()
        assert(math.abs(view.ChestButtons[3].UITransformComponent.anchoredPosition.x) < 0.01, "CENTERED")
        assert(_LeagueChestOpeningPresenterLogic.Sequence.notified, "REWARD_AFTER_CENTER")
        for slot=1,3 do assert(view:ChestChild(slot,"StateText").TextGUIRendererComponent.Text == "", "STATE_LABEL") end
        local status = _EntityService:GetEntityByPath(view.ChestPopupPath .. "/Panel/StatusText")
        assert(status.TextGUIRendererComponent.Text == "", "SUCCESS_LABEL")
        log("[VRF] CHEST_CENTER_REWARD_PASS x=" .. tostring(view.ChestButtons[3].UITransformComponent.anchoredPosition.x) .. " removedLabels=empty")
    end, 4.7)
end
