-- Maker client, after Navigate OPEN_PRODUCT_HOME and its TRANSITION_DONE log.
-- Real button component, isolated entry context, no game requests or manual-screen render.
assert(_UIScreenStateLogic.CurrentScreen=="PRODUCT_HOME", "HOME_OWNER_REQUIRED")
local home = _HeadquartersExplorationEntryLogic:GetContext("default")
local button = home.ManualButton
local priorEnabled = button.Enable
local poll = _ManualExplorationRequestPollSupportLogic
local key = "boss-lock-regression"
local previous = poll:GetContext(key)
local recovery, pending, enabledCalls = true, "", 0
local context = {ScreenRoot=home.ScreenRoot,InventoryButton=button,
    GetSessionActive=function() return true end,GetBridge=home.GetBridge,
    GetRequestDeadline=function() return 0 end,GetRequestPhase=function() return "IDLE" end,
    GetManual=function() return {currentNodeType="BOSS"} end,GetPlayerParty=function() return {} end,
    GetRun=function() return {runId="poll-fixture",pendingBattleId=pending} end,
    GetInventoryOpen=function() return false end,GetNodeFunctionChoiceOpen=function() return false end,
    GetAbandonConfirmOpen=function() return false end,IsSharedBossRecoveryActive=function() return recovery end,
    SetRunInteractionEnabled=function(enabled) enabledCalls=enabledCalls+1;button.Enable=enabled end}
local ok, err=pcall(function()
    button.Enable=false
    poll:Install(key,context)
    for i=1,20 do poll:SupportPoll(key) end
    assert(enabledCalls==0 and not button.Enable,"RECOVERY_LOCK_RELEASED")
    recovery=false;pending="pending-replay"
    for i=1,20 do poll:SupportPoll(key) end
    assert(enabledCalls==0 and not button.Enable,"REPLAY_LOCK_RELEASED")
    pending=""
    _UITransitionStatusLogic:SetBusy(key,true)
    for i=1,20 do poll:SupportPoll(key) end
    assert(enabledCalls==0 and not button.Enable,"TRANSITION_LOCK_RELEASED")
    _UITransitionStatusLogic:SetBusy(key,false)
    for i=1,20 do poll:SupportPoll(key) end
    assert(enabledCalls==1 and button.Enable,"ORPHAN_LOCK_NOT_RECOVERED_ONCE")
    log("[VRF] BOSS_LOCK_POLL_PASS intentionalChecks=60 enabledCalls=1 orphanChecks=20")
end)
_UITransitionStatusLogic:SetBusy(key,false)
poll:Install(key,previous)
button.Enable=priorEnabled
assert(ok,tostring(err))
