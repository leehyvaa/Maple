-- Maker client from PRODUCT_HOME. Isolated presentation only: no claim, grant, ACK or save.
-- Run once, then read normal logs after ~9 seconds. All screens enter via registered Navigate routes.
assert(_UIScreenStateLogic.CurrentScreen=="PRODUCT_HOME", "HOME_REQUIRED")
local context=_ExpeditionPresentationViewRegistryLogic:GetContext("default")
assert(context~=nil and not context.GetClaimRequestPending(), "REAL_CLAIM_ACTIVE")
local original=context.GetClaimRequestPending
local blocked=0
local function restore() context.GetClaimRequestPending=original end
local function later(seconds,fn)
    _TimerService:SetTimerOnce(function()
        local ok,err=pcall(fn)
        if not ok then restore();error(tostring(err)) end
    end,seconds)
end
-- SupportApplyManualSettlement returns before OnResultClaim for every synthetic pending route.
context.GetClaimRequestPending=function() blocked=blocked+1;return true end
_UIScreenStateLogic:Navigate("SHOW_MANUAL_SETTLEMENT",_HttpService:JSONEncode({runId="receipt-ui-fixture",version=1}))
later(1.2,function()
    local view=_RewardSummaryUILogic
    assert(_UIScreenStateLogic.CurrentScreen=="REWARD_SUMMARY" and _UITransitionStatusLogic:IsIdle(), "PENDING_OWNER")
    assert(view.PresentationMode=="SETTLEMENT_PENDING" and view.PendingSettlementRunId=="receipt-ui-fixture", "PENDING_STATE")
    assert(view.RewardWindow.CanvasGroupComponent.GroupAlpha==0 and not view.RewardWindow.CanvasGroupComponent.Interactable, "PENDING_VISIBLE")
    assert(blocked>0, "CLAIM_NOT_BLOCKED")
    log("[VRF] RECEIPT_PENDING_HIDDEN alpha=0 interactable=false")
    view:OnUpdate(10.1)
    assert(view.PresentationMode=="SETTLEMENT_RETRY" and view.RewardWindow.CanvasGroupComponent.GroupAlpha==1, "RETRY_HIDDEN")
    assert(view.ConfirmButton.Enable and view.SettlementCloseButton.Enable, "RETRY_INPUT_DISABLED")
    log("[VRF] RECEIPT_FAILURE_VISIBLE retry=true close=true")
    -- Same method as the Confirm button binding; no request can escape the scoped pending port.
    view:Confirm()
    assert(view.RewardWindow.CanvasGroupComponent.GroupAlpha==0, "RETRY_TRANSITION_FLASH")
    later(1.2,function()
        assert(_UIScreenStateLogic.CurrentScreen=="REWARD_SUMMARY" and _UITransitionStatusLogic:IsIdle(), "RETRY_OWNER")
        assert(view.PresentationMode=="SETTLEMENT_PENDING" and view.RewardWindow.CanvasGroupComponent.GroupAlpha==0, "RETRY_VISIBLE")
        assert(blocked>=2, "RETRY_CLAIM_NOT_BLOCKED")
        restore()
        log("[VRF] RECEIPT_RETRY_HIDDEN alpha=0")
        local cargo={gold=0,leagueConversion={schemaVersion=1,rule="LEAGUE_SCORE_ONLY_V1",rows={}}}
        _ManualRewardSummaryHandoffLogic:StageFinalSettlement({cargo=cargo,
            leagueScore={base=1200,resource=0,rivalDefeat=0,bossBonus=0,total=1200},previousGold=0,newGold=0})
        _UIScreenStateLogic:Navigate("OPEN_REWARD_SUMMARY","FINAL_SETTLEMENT")
        later(1.2,function()
            assert(_UIScreenStateLogic.CurrentScreen=="REWARD_SUMMARY" and _UITransitionStatusLogic:IsIdle(), "FINAL_OWNER")
            assert(view.PresentationMode=="FINAL_SETTLEMENT" and view.RewardWindow.CanvasGroupComponent.GroupAlpha==1, "FINAL_HIDDEN")
            assert(view.RewardWindow.CanvasGroupComponent.Interactable, "FINAL_INPUT_DISABLED")
            log("[VRF] RECEIPT_ENTRANCE_VISIBLE phase="..tostring(view._T.settlementPhase).." alpha=1")
            later(5,function()
                assert(not view.SettlementSequenceRunning and view:LeagueFinalScore()==1200, "FINAL_NOT_SETTLED")
                assert(view.RewardWindow.UITransformComponent.anchoredPosition==view:WindowHome(), "FINAL_POSE")
                assert(view.ConfirmButton.Enable and context.GetClaimRequestPending==original, "RESTORE_FAILED")
                log("[VRF] RECEIPT_PENDING_FLOW_PASS finalScore=1200 claimDispatchBlocked="..tostring(blocked))
                _UIScreenStateLogic:Navigate("OPEN_PRODUCT_HOME","")
            end)
        end)
    end)
end)
