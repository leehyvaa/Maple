# Oracle Review Mission (Pass 1): Fix League Settlement UI Layout & Runtime Errors

## 1. Goal
Review the bugs, layout misalignment, and runtime crash errors occurring in the League Match Settlement and Standings Transition screens, and provide exact code and UI builder fixes.

---

## 2. Reported User Issues & Observed Client Error Logs

### 1) Runtime Crash Logs on Screen Navigation & Close
```text
[14:13:00] [CLIENT] DE-UI TRANSITION_ROUTE_FAILED action=OPEN_LEAGUE_MATCH_SETTLEMENT error=[string "LeagueMatchSettlementUILogic.RenderSettlement"]:11: attempt to call a nil value (method 'GetTierName')
UITransitionLogic.DispatchPendingRoute (at MyDesk/UITransitionLogic:193)

[14:13:53] [CLIENT] DE-UI TRANSITION_ROUTE_FAILED action=OPEN_LEAGUE_STANDINGS_TRANSITION error=[string "LeagueStandingsTransitionUILogic.Open"]:24: attempt to call a nil value (method 'GetTierName')
UITransitionLogic.DispatchPendingRoute (at MyDesk/UITransitionLogic:193)

[14:14:00] [CLIENT] [LEA-2007] AttemptToIndex : '_ClientActionIdGeneratorLogic'을 인덱싱할 수 없습니다. '_ClientActionIdGeneratorLogic'은 nil입니다.
LeagueSettlementFlowLogic.RequestSettlementAck (at MyDesk/LeagueSettlementFlowLogic:90)
LeagueSettlementFlowLogic.OnStage2ConfirmClicked (at MyDesk/LeagueSettlementFlowLogic:73)
LeagueStandingsTransitionUILogic.OnActionButtonClicked (at MyDesk/LeagueStandingsTransitionUILogic:148)
```

### 2) Visual / Presentation Symptoms
- **Data Not Populated**: All team names showed default template placeholder "원정대 01"~"05", emblems and scores were empty or 0. This happened because `RenderSettlement` / `Open` failed at line 11 on `_LeagueCatalogLogic:GetTierName` before populating entries.
- **Layout Shifted & Misaligned**:
  - In `LeagueMatchSettlementUI.ui` (`build_league_match_settlement_ui.cjs`), `MatchPanel` rows were positioned using `anchor: "top"` with negative Y coordinates (`-80` to `-560`), causing them to render way down at the bottom and overlap with the `NextButton`.
  - `PlayerSummary` (Right panel) placement card and breakdown panel layout also had overlapping coordinates.

---

## 3. Analysis & Identified Fixes

### 1) `_LeagueCatalogLogic:GetTierName` vs `_PresentationCopyCatalogLogic:ContentText`
- `LeagueCatalogLogic.mlua` is `@ExecSpace("ServerOnly")`. It cannot be called on client.
- On client, tier names must be resolved via:
  `_PresentationCopyCatalogLogic:ContentText("league_tier", tierId or "", tostring(tierId or ""))`
- This fix applies to `LeagueMatchSettlementUILogic.mlua` and `LeagueStandingsTransitionUILogic.mlua`.

### 2) `_ClientActionIdGeneratorLogic` vs `_UtilLogic:NewGuid()`
- `_ClientActionIdGeneratorLogic` does not exist in the codebase.
- Throughout the project, client action IDs are generated via:
  `"league-ack-" .. _UtilLogic:NewGuid()`
- This fix applies to `LeagueSettlementFlowLogic.mlua:RequestSettlementAck`.

### 3) Layout Coordinate Fix in `tools/msw/builders/build_league_match_settlement_ui.cjs`
- Convert all internal components of `MatchPanel` and `PlayerSummary` to `anchor: "center"`, `pivot: [0.5, 0.5]` with exact local offsets centered in the parent.
- `MatchPanel` (`rect_size: [1060, 680]`, center at `pos: [-290, 20]`):
  - `HeaderRank`, `HeaderTeam`, `HeaderScore`, `HeaderPoints`: `pos Y = +290`
  - 6 Rows (`rect_size: [1000, 76]`, spacing = 88):
    - `Row01`: `pos: [0, +220]`
    - `Row02`: `pos: [0, +132]`
    - `Row03`: `pos: [0, +44]`
    - `Row04`: `pos: [0, -44]`
    - `Row05`: `pos: [0, -132]`
    - `Row06`: `pos: [0, -220]`
- `PlayerSummary` (`rect_size: [520, 680]`, center at `pos: [540, 20]`):
  - `SummaryTitle`: `pos: [0, +295]`
  - `PlacementCard` (`rect_size: [460, 80]`): `pos: [0, +225]`
  - `BreakdownPanel` (`rect_size: [460, 420]`): `pos: [0, -65]`
- `NextButton` (`rect_size: [360, 72]`):
  - Positioned at `pos: [0, -415]` inside `ScreenRoot/Window` (center anchor, window height = 940).

---

## 4. Files for Review & Inspection

Please inspect via `@DevSpace`:
- `tools/msw/builders/build_league_match_settlement_ui.cjs`
- `tools/msw/builders/build_league_standings_transition_ui.cjs`
- `RootDesk/MyDesk/League/UI/LeagueMatchSettlementUILogic.mlua`
- `RootDesk/MyDesk/League/UI/LeagueStandingsTransitionUILogic.mlua`
- `RootDesk/MyDesk/League/UI/LeagueStandingsTransitionAnimatorLogic.mlua`
- `RootDesk/MyDesk/League/UI/LeagueSettlementFlowLogic.mlua`

---

## 5. Required Output
1. Review Verdict and validation of the above root cause analysis.
2. Complete, exact code and builder scripts for all affected files.
3. Any additional subtle bugs or edge cases in the settlement/transition flow.
