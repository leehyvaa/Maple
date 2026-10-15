-- Maker client: synthetic replay DTOs only, Navigate entry, no server requests/reward grants.
-- The completion callback is held locally so synthetic replays cannot resume or settle a real run.
-- Run after login has finished and PRODUCT_HOME owns the screen; startup navigation replaces test replays.
assert(Environment:IsMakerPlay(), "Maker only")
assert(_UIScreenStateLogic.CurrentScreen == "PRODUCT_HOME" and _UITransitionStatusLogic:IsIdle(), "wait for login/home")
local p = _PlacementCombatPresenterLogic
assert(p._T.lootPickupVerify == nil, "pickup probe already active")
local savedSummary = _ManualRewardSummaryHandoffLogic.PendingSummary
local savedStaged = _ManualRewardSummaryHandoffLogic._T.replayStaged
local savedSpeed = _CombatReplayDirectorLogic.Speed
local state = { timer = 0, index = 0, passed = 0, checks = {}, started = _UtilLogic.ElapsedSeconds }
p._T.lootPickupVerify = state
local cases = { { kind = "MONSTER", winner = "PARTY" }, { kind = "RIVAL", winner = "PARTY" },
    { kind = "BOSS", winner = "PARTY", boss = true }, { kind = "MONSTER", winner = "MONSTER" } }

local cleanup = function()
    if state.timer > 0 then _TimerService:ClearTimer(state.timer) state.timer = 0 end
    _CombatReplayDirectorLogic:StopReplay()
    _PlacementCombatPresenterLogic:Stop()
    _ManualRewardSummaryHandoffLogic.PendingSummary = savedSummary
    _ManualRewardSummaryHandoffLogic._T.replayStaged = savedStaged
    _CombatReplayDirectorLogic.Speed = savedSpeed
    p._T.lootPickupVerify = nil
    _UIScreenStateLogic:Navigate("OPEN_PRODUCT_HOME", "")
end

local nextCase = function()
    state.index += 1
    state.c = cases[state.index]
    if state.c == nil then
        local count = state.passed
        cleanup()
        log("[VRF] LOOT_PICKUP_SUITE_PASS scenarios=" .. tostring(count) .. " rewardWrites=0")
        return
    end
    state.bound, state.done, state.outroAt, state.flightAt, state.arc, state.arrived = false, false, nil, nil, false, false
    state.icons, state.bannerAt = {}, nil
    state.caseStart = _UtilLogic.ElapsedSeconds
    local c = state.c
    local enemy = { type = "SPAWN", tick = 0, unitId = "M01", team = "MONSTER", monsterId = "mon_slime",
        cell = 30, currentHp = 10, maxHp = 10, boss = c.boss == true }
    if c.kind == "RIVAL" then enemy.appearance = { bodyRuid = "" } end
    local killed = c.winner == "PARTY" and "M01" or "P01"
    local cues = {
        { type = "SPAWN", tick = 0, unitId = "P01", team = "PARTY", cell = 25, currentHp = 100, maxHp = 100 },
        { type = "SPAWN", tick = 0, unitId = "P02", team = "PARTY", cell = 26, currentHp = 10, maxHp = 10 },
        enemy,
        { type = "DEATH", tick = 1, unitId = "P02" },
        { type = "DEATH", tick = 4, unitId = killed, drops = {
            { kind = "RESOURCE_ITEM", resourceId = "low_ore", quantity = 2, topGrade = true },
            { kind = "RESOURCE_ITEM", resourceId = "high_ore", quantity = 1 } } },
        { type = "END", tick = 4, winner = c.winner }
    }
    _ManualRewardSummaryHandoffLogic.PendingSummary = c.kind == "RIVAL" and {
        sourceKind = "RIVAL", outcome = "WIN", rows = {
            { kind = "RESOURCE_ITEM", resourceId = "low_ore", quantity = 2 },
            { kind = "RESOURCE_ITEM", resourceId = "high_ore", quantity = 1 } } } or nil
    _CombatReplayDirectorLogic.Speed = 1
    log("[VRF] LOOT_PICKUP_CASE_BEGIN index=" .. tostring(state.index) .. " kind=" .. c.kind .. " winner=" .. c.winner)
    _UIScreenStateLogic:Navigate("START_MANUAL_REPLAY", _HttpService:JSONEncode({ replay = {
        simRuleVersion = "placement-hex-56-rival-loadout-v13", presentationKind = c.kind,
        boss = c.boss == true, stepSeconds = 0.2, cues = cues, endTick = 4, winner = c.winner } }))
end

state.timer = _TimerService:SetTimerRepeat(function()
    local ok, reason = pcall(function()
        if _UtilLogic.ElapsedSeconds - state.started > 65 then error("pickup probe timed out") end
        if not state.bound then
            if not p.Active or not isvalid(p.Units["M01"] ~= nil and p.Units["M01"].entity or nil) then return end
            assert(_UIScreenStateLogic.CurrentLayer == "BASE" and _UIScreenStateLogic.CurrentScreen == "NODE", "replay owner")
            p.CompletionCallback = function() state.done = true end
            state.bound = true
        end
        assert(p.Active, "replay replaced by another navigation")
        if not _UITransitionStatusLogic:IsIdle() then return end
        local list = _UIFloatingIconFxLogic.ActiveByOwner[tostring(p.DropRoot.Id)] or {}
        for _, icon in ipairs(list) do
            if icon.drop then state.icons[icon.sequenceId] = icon end
        end
        if p.OutroArmed and state.outroAt == nil then
            state.outroAt = _UtilLogic.ElapsedSeconds
            log("[VRF] LOOT_PICKUP_OUTRO kind=" .. state.c.kind .. " owned=true icons=" .. tostring(#list))
        end
        local banner = p._T.resultBanner
        for _, icon in pairs(state.icons) do
            if icon.pickup ~= nil then
                assert(state.c.winner == "PARTY" and not state.c.boss, "ineligible pickup")
                if state.flightAt == nil then
                    state.flightAt = _UtilLogic.ElapsedSeconds
                    local gap = state.flightAt - state.outroAt
                    assert(gap > 0.8 and gap < 1.25, "pickup start delay " .. tostring(gap))
                    log("[VRF] LOOT_PICKUP_TIMING kind=" .. state.c.kind .. " delay=" .. tostring(gap))
                end
                if isvalid(icon.clone) then
                    assert(icon.clone.EnabledInHierarchy and icon.visual.EnabledInHierarchy, "pickup hidden")
                    local point = icon.clone.UITransformComponent.anchoredPosition
                    local a, b = icon.pickup.origin, icon.pickup.target
                    local t = math.abs(b.x - a.x) > 0.01 and (point.x - a.x) / (b.x - a.x) or 0
                    if t > 0.1 and t < 0.9 then
                        assert(point.y > a.y + (b.y - a.y) * t + 2, "flat pickup path")
                        state.arc = true
                    end
                    local actor = p.Units["P01"].entity.UITransformComponent
                    local expected = p.DropRoot.UITransformComponent:ToLocalPoint(actor:ToWorldPoint(Vector3(0, 32, 0)))
                    assert(math.abs(b.x - expected.x) < 0.01 and math.abs(b.y - expected.y) < 0.01, "survivor destination")
                else
                    state.arrived = true
                end
            end
        end
        if banner ~= nil and banner.shown and state.bannerAt == nil then
            state.bannerAt = _UtilLogic.ElapsedSeconds
            if state.c.winner == "PARTY" then
                assert(state.arc and state.arrived and #list == 0, "pickup must finish before banner")
            end
        end
        if state.done then
            if state.c.winner == "PARTY" and not state.c.boss then
                assert(state.arc and state.arrived and state.bannerAt ~= nil, "missing pickup evidence")
            else
                assert(state.flightAt == nil, "boss or defeat changed")
            end
            state.passed += 1
            log("[VRF] LOOT_PICKUP_CASE_PASS kind=" .. state.c.kind .. " winner=" .. state.c.winner
                .. " arc=" .. tostring(state.arc) .. " arrived=" .. tostring(state.arrived))
            _CombatReplayDirectorLogic:StopReplay()
            p:Stop()
            nextCase()
        end
    end)
    if not ok then cleanup() log_error("[VRF] LOOT_PICKUP_SUITE_FAIL " .. tostring(reason)) end
end, 0.02)
assert(state.timer > 0, "pickup probe timer")
nextCase()
