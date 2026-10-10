-- Maker client fixture (read-only presentation check). Run only after
--   _UIScreenStateLogic:Navigate("OPEN_MANUAL", "")
-- has logged "DE-UI TRANSITION_DONE action=OPEN_MANUAL layer=MODAL screen=MANUAL_DUNGEON" for an active manual run.
-- It appends one synthetic row to the client's manual snapshot (view.Manual.routedRivalNotices) exactly as a
-- server projection would carry it, lets the outcome presenter turn it into a map ghost, then removes the row.
-- No game command, no server request, no DataStorage write; the next server snapshot replaces view.Manual anyway.
-- The temporary QA_GHOST rival marker stays a disabled pooled clone until the map pool resets.
--
-- Expected normal log lines (in order, no error):
--   [VRF] ROUT_NOTICE_CLIENT staged node=<player node> baseline=true
--   DE-MAP RIVAL_GHOST_STAGED party=QA_GHOST node=<player node> source=NOTICE
--   [VRF] DE-MAP RIVAL_GHOST_START party=QA_GHOST reduced=false dead=true hold=1 fade=0.35
--   [VRF] ROUT_NOTICE_CLIENT playing held=true enabled=true atNode=true
--   [VRF] DE-MAP RIVAL_GHOST_DONE party=QA_GHOST reason=DONE
--   [VRF] ROUT_NOTICE_CLIENT PASS released=true replayed=false
assert(_UIScreenStateLogic.CurrentLayer == "MODAL"
    and _UIScreenStateLogic.CurrentScreen == "MANUAL_DUNGEON", "manual screen ownership required")
local view = _ManualExplorationUILogic
local manual = view.Manual
local run = view.Run
assert(manual ~= nil and run ~= nil and (run.runId or "") ~= "", "active manual run required")
local party = manual.parties ~= nil and manual.parties[manual.playerPartyId or "P01"] or nil
local nodeId = party ~= nil and party.nodeId or ""
assert(nodeId ~= "" and manual.graph ~= nil and manual.graph.nodeLayout ~= nil
    and manual.graph.nodeLayout[nodeId] ~= nil, "player node must be on the client map")
local presenter = _ManualCombatOutcomePresenterLogic
local map = _ManualExplorationMapPresenterLogic
-- The session must already have seen this run once, otherwise the row would be treated as history.
if manual.routedRivalNotices == nil then manual.routedRivalNotices = {} end
local baseline = presenter.NoticeRunId == run.runId
if not baseline then
    -- Same history rule as the presenter: rows already present never replay.
    presenter:UseRun(run.runId)
    for _, old in ipairs(manual.routedRivalNotices) do presenter.Seen["rival-rout:" .. tostring(old.partyId)] = true end
    presenter.NoticeRunId = run.runId
end
local row = { partyId = "QA_GHOST", nodeId = nodeId }
table.insert(manual.routedRivalNotices, row)
log("[VRF] ROUT_NOTICE_CLIENT staged node=" .. nodeId .. " baseline=" .. tostring(baseline))
local expected = _ManualExplorationMapViewPolicyLogic:GetRivalMarkerPosition(manual, "QA_GHOST", nodeId)
local hold = _UIPresentationRuleCatalogLogic:GetNumber("MAP_RIVAL_GHOST_HOLD_SECONDS")
local fade = _UIPresentationRuleCatalogLogic:GetNumber("MAP_RIVAL_GHOST_FADE_SECONDS")
_TimerService:SetTimerOnce(function()
    local marker = map:GetRivalMarker("QA_GHOST")
    local position = isvalid(marker) and marker.UITransformComponent.anchoredPosition or nil
    local atNode = position ~= nil and math.abs(position.x - expected.x) < 0.01 and math.abs(position.y - expected.y) < 0.01
    log("[VRF] ROUT_NOTICE_CLIENT playing held=" .. tostring(map:IsRivalMarkerHeld("QA_GHOST"))
        .. " enabled=" .. tostring(isvalid(marker) and marker.Enable) .. " atNode=" .. tostring(atNode))
end, hold * 0.5)
_TimerService:SetTimerOnce(function()
    local marker = map:GetRivalMarker("QA_GHOST")
    local released = not map:IsRivalMarkerHeld("QA_GHOST") and not (isvalid(marker) and marker.Enable)
    local replayed = presenter.RivalGhosts ~= nil and presenter.RivalGhosts.QA_GHOST ~= nil
    for index = #(manual.routedRivalNotices or {}), 1, -1 do
        if manual.routedRivalNotices[index] == row then table.remove(manual.routedRivalNotices, index) end
    end
    log((released and not replayed and "[VRF] ROUT_NOTICE_CLIENT PASS" or "[VRF] ROUT_NOTICE_CLIENT FAIL")
        .. " released=" .. tostring(released) .. " replayed=" .. tostring(replayed))
end, hold + fade + 1)
