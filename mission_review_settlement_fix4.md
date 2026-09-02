# Oracle Review Mission (Pass 4): League Exploration Settlement Flow & Post-Match Return Route

## 1. Goal
Review and validate the fixes for two critical issues reported by the user:
1. **League Match Failure / Elimination Did Not Show League Settlement**: When a player was eliminated/failed in a League exploration match, the League Match Settlement UI did not pop up, and instead the game immediately navigated to the regular Exploration Dispatch screen (`OPEN_DUNGEON_EXPEDITION`).
2. **Post-Match Return Destination**: When a League exploration match finishes (and settlement is acknowledged), it must return to the **Main screen (`OPEN_HEADQUARTERS`)**, NOT the regular exploration dispatch screen (`OPEN_DUNGEON_EXPEDITION`).

---

## 2. Detailed Root Cause Analysis

### 1) Hardcoded Navigation in `ExpeditionPresentationUILogic.mlua:OnResultClaim`
- In `ExpeditionPresentationUILogic.mlua`:
  - Step 1: When exploration ends (win or loss/elimination), the user clicks the claim button. `OnResultClaim` calls `RequestClaimResult`.
  - Step 2: Server returns `ClaimResult` (including `result.league` with `pendingSettlement`). `ExpeditionPresentationSupportLogic` sets `view.SettlementShown = true`.
  - Step 3: The user clicks the button again on the result screen to dismiss/claim.
  - Step 4: `ExpeditionPresentationUILogic.mlua:OnResultClaim()` hits line 374:
    `_UIScreenStateLogic:Navigate("OPEN_DUNGEON_EXPEDITION", "")`
    This **unconditionally navigates to `OPEN_DUNGEON_EXPEDITION`**, closing or bypassing any League settlement flow!

### 2) Hardcoded `nextRoute = "OPEN_DUNGEON_EXPEDITION"` in `ExpeditionPresentationSupportLogic.mlua`
- In `ExpeditionPresentationSupportLogic.mlua` line 104:
  `local nextRoute = "OPEN_DUNGEON_EXPEDITION"`
- For League exploration, `nextRoute` should be `"OPEN_HEADQUARTERS"` so that when `PostSettlementGrowthQueueLogic` or settlement callback finishes, it returns to Headquarters (Main screen), not Expedition Dispatch.

### 3) Timing of `TryStartSettlementFlow` in Manual Exploration Claim Flow
- In `ExpeditionPresentationSupportLogic.mlua`:
  - When `ClaimResult` arrives with `result.league.settlement.available == true`:
  - If `TryStartSettlementFlow` is invoked immediately while `view.SettlementShown` is still true on the underlying `ExpeditionPresentationUI`:
    - The player may see both screens or clicking "확인" on `ExpeditionPresentationUI` navigates away to `OPEN_DUNGEON_EXPEDITION`.
  - We need a clean sequence:
    - If `result.league` has an active settlement:
      - Either immediately navigate to `OPEN_LEAGUE_MATCH_SETTLEMENT` with completion callback that routes to `PostSettlementGrowthQueueLogic(..., "OPEN_HEADQUARTERS")` -> `OPEN_HEADQUARTERS`.
      - Or when the user dismisses the result card, route into `_LeagueSettlementFlowLogic:TryStartSettlementFlow(..., "OPEN_HEADQUARTERS")`.
    - Ensure `view.SettlementShown` cleanup and that `OnResultClaim()` does NOT override the route with `OPEN_DUNGEON_EXPEDITION` when `result.league` is present.

### 4) Auto Exploration Return Route in `AutoExplorationUILogic.mlua`
- In `AutoExplorationUILogic.mlua`:
  - When claiming auto exploration with `payload.league`, `nextRoute` should be `"OPEN_HEADQUARTERS"`.

---

## 3. Scope of Inspection via @DevSpace

- `RootDesk/MyDesk/Expedition/UI/ExpeditionPresentationUILogic.mlua`
- `RootDesk/MyDesk/Expedition/Presentation/ExpeditionPresentationSupportLogic.mlua`
- `RootDesk/MyDesk/Exploration/Auto/UI/AutoExplorationUILogic.mlua`
- `RootDesk/MyDesk/League/UI/LeagueSettlementFlowLogic.mlua`
- `RootDesk/MyDesk/League/Application/LeagueApplicationLogic.mlua`
- `RootDesk/MyDesk/Expedition/Presentation/PostSettlementGrowthQueueLogic.mlua`

---

## 4. Required Output
1. Review Verdict on the analysis and proposed flow adjustments.
2. Exact code modifications for `ExpeditionPresentationUILogic.mlua`, `ExpeditionPresentationSupportLogic.mlua`, and `AutoExplorationUILogic.mlua`.
3. Confirmation that both clear and defeat/elimination in League mode cleanly present the League Settlement screens and seamlessly return to Headquarters (`OPEN_HEADQUARTERS`).
