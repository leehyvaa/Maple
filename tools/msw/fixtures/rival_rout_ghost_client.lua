-- Run in client after Navigate("OPEN_MANUAL", "") has completed with
-- TRANSITION_DONE ... MODAL/MANUAL_DUNGEON and the node map is rendered.
-- Synthesizes the command-result flag a routed rival produces (result.rivalRouted) for a
-- QA-only party id, through the production StageCommand -> OnUpdate path. No game command,
-- no server write; the QA marker is a pooled clone that stays disabled afterwards.
-- Expected normal logs (in order, ~1.35 s apart at default rules):
--   DE-MAP RIVAL_GHOST_STAGED party=QA_GHOST node=<player node>
--   DE-MAP RIVAL_GHOST_READY party=QA_GHOST source=MAP_VISIBLE
--   [VRF] DE-MAP RIVAL_GHOST_START party=QA_GHOST reduced=false dead=true hold=1 fade=0.35
--   [VRF] DE-MAP RIVAL_GHOST_DONE party=QA_GHOST reason=DONE
-- Then run the CHK snippet at the bottom (separate execute_script) to confirm the pin was released.
assert(_UIScreenStateLogic.CurrentLayer == "MODAL"
    and _UIScreenStateLogic.CurrentScreen == "MANUAL_DUNGEON", "manual screen ownership required")
local view = _ManualExplorationUILogic
local manual = view.Manual
assert(manual ~= nil and manual.parties ~= nil, "manual projection missing")
local player = manual.parties[manual.playerPartyId]
assert(player ~= nil and (player.nodeId or "") ~= "", "player node missing")
local outcome = _ManualCombatOutcomePresenterLogic
outcome.Seen["rival-rout:QA_GHOST"] = nil
outcome:StageCommand("default", { action = "NONE" },
    { rivalRouted = { partyId = "QA_GHOST", nodeId = player.nodeId } })
local presenter = _ManualExplorationMapPresenterLogic
local marker = presenter:GetRivalMarker("QA_GHOST")
assert(isvalid(marker) and marker.Enable and presenter:IsRivalMarkerHeld("QA_GHOST"), "QA marker not pinned")
log("CHK RIVAL_GHOST staged=true node=" .. tostring(player.nodeId)
    .. " pos=" .. tostring(marker.UITransformComponent.anchoredPosition))

-- Second execute_script, >= 2 s later:
-- local m = _ManualExplorationMapPresenterLogic:GetRivalMarker("QA_GHOST")
-- log("CHK RIVAL_GHOST released held=" .. tostring(_ManualExplorationMapPresenterLogic:IsRivalMarkerHeld("QA_GHOST"))
--     .. " enabled=" .. tostring(isvalid(m) and m.Enable)
--     .. " avatarAlpha=" .. tostring(isvalid(m) and m:GetChildByName("Avatar").AvatarGUIRendererComponent.Color.a)
--     .. " ghost=" .. tostring(_ManualCombatOutcomePresenterLogic.RivalGhost ~= nil))
-- Expected: CHK RIVAL_GHOST released held=false enabled=false avatarAlpha=1 ghost=false
