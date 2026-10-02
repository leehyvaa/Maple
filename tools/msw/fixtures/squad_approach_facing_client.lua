-- First Navigate("OPEN_MANUAL", "") and verify TRANSITION_DONE / MANUAL_DUNGEON in normal logs.
-- Detached presentation context: no encounter choice, expedition command or account save is sent.
assert(_UIScreenStateLogic.CurrentLayer == "MODAL"
    and _UIScreenStateLogic.CurrentScreen == "MANUAL_DUNGEON", "manual screen ownership required")
local view = _ManualExplorationUILogic
assert(isvalid(view.ScreenRoot) and view.ScreenRoot.Enable, "manual root must be enabled")
local presenter = _ManualExplorationEncounterScenePresenterLogic
local context = view:BuildFacadeContext()
local session = "FIXTURE_SQUAD_FACING"
local state = {elapsed=0, timer=0, ready=false}
context.GetSessionActive = function() return true end
context.GetEncounterSceneKey = function() return session end
context.GetEncounterSceneElapsed = function() return state.elapsed end
context.SetEncounterSceneElapsed = function(value) state.elapsed=value end
context.GetEncounterSceneTimerId = function() return state.timer end
context.SetEncounterSceneTimerId = function(value) state.timer=value end
context.SetEncounterSceneReady = function(value) state.ready=value end
context.SetEncounterChoiceButtonsVisible = function() end
context.EncounterRoot, context.EncounterTitle, context.EncounterBody = nil, nil, nil
local allies = {context.GatherGuardian,context.GatherScout,context.GatherMage}
local rivals = {context.EncounterRival1,context.EncounterRival2,context.EncounterRival3}
local saved = {}
for _, actors in ipairs({allies,rivals}) do
    for _, actor in ipairs(actors) do
        assert(isvalid(actor) and isvalid(actor.AvatarGUIRendererComponent), "native avatar missing")
        table.insert(saved, {entity=actor,enabled=actor.Enable,
            position=actor.UITransformComponent.anchoredPosition,flipX=actor.AvatarGUIRendererComponent.FlipX})
    end
end
local activityEnabled = context.ActivityRoot.Enable
local window = context.GetMapWindow()
local windowEnabled = isvalid(window) and window.Enable or false
local dto = {encounter={otherPartyId=session,retreatAvailable=false}}
local layout = presenter:SupportComputeSquadApproachLayout(dto)
presenter:Install(session,context)
context.ActivityRoot.Enable = true
if isvalid(window) then window.Enable=false end
local check = function(phase, arrived)
    for index, actor in ipairs(allies) do
        assert(actor.AvatarGUIRendererComponent.FlipX, "ally faces left")
        if arrived then
            assert(math.abs(actor.UITransformComponent.anchoredPosition.x-layout.allyTarget[index])<0.01)
        end
    end
    for index, actor in ipairs(rivals) do
        assert(not actor.AvatarGUIRendererComponent.FlipX, "rival faces right")
        if arrived then
            assert(math.abs(actor.UITransformComponent.anchoredPosition.x-layout.rivalTarget[index])<0.01)
        end
    end
    log("DE-TEST SQUAD_FACING_"..phase.." actors=6 allyFlipX=true rivalFlipX=false"
        .." allyX="..tostring(allies[1].UITransformComponent.anchoredPosition.x)
        .." rivalX="..tostring(rivals[1].UITransformComponent.anchoredPosition.x))
end
local ok, detail = pcall(function()
    presenter:SupportStartSquadApproachAnimation(session,dto,layout,session)
    check("START",false)
    wait(layout.approachDuration+0.5)
    assert(state.ready and state.timer==0, "approach timer did not complete")
    check("PASS",true)
end)
if state.timer>0 then _TimerService:ClearTimer(state.timer) end
presenter.InstalledContexts[session]=nil
for _, record in ipairs(saved) do
    if isvalid(record.entity) then
        record.entity.UITransformComponent.anchoredPosition=record.position
        record.entity.AvatarGUIRendererComponent.FlipX=record.flipX
        record.entity.Enable=record.enabled
        _AvatarMotionPresenterLogic:PlayBodyActionState(record.entity,MapleAvatarBodyActionState.Stand,false,1)
    end
end
context.ActivityRoot.Enable=activityEnabled
if isvalid(window) then window.Enable=windowEnabled end
assert(ok,tostring(detail))
