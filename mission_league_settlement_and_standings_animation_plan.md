# Mission: League Match Settlement UI & Animated Standings Rank Transition Plan

## 1. Original User Request
> "리그전 탐험이 끝나면 내 점수랑 해당 탐험에서 다른 리그팀들이 얻은 점수랑 해서 해당 탐험에 대한 순위결산이 나와야해 지금은 안나오고 있어, 그리고 그 화면을 닫고 나면 다른 ui가 나와야 하고 거기선 기존 리그 순위대로 나열되어 있다가 전체 순위변동이 진행되어야해 내 탐험6팀의 대한 결산과 그 6팀을 제외하고 다른 6팀이 진행한 탐험에서의 점수변화가 적용되면서 세로로 순위대로 나열되어있던 팀들이 팀 이름 오른쪽에 승점과 탐험점수가 촤르륵 숫자가 올라가는 연출과 함께 해당 팀들이 적힌 줄이 위 아래로 움직이면서 새로운 순위표대로 자기 자리로 찾아가는 연출이 필요해"

---

## 2. Context & Problem Breakdown

### A. Current State in Codebase
1. **Match Resolution on Server**:
   - `RootDesk/MyDesk/League/Domain/LeagueMatchDomainLogic.mlua`:
     - `ResolveRound` splits the 12 tier teams into two 6-team groups: `playerGroup` and `otherGroup`.
     - `ResolveMatch` scores and ranks the 6 teams in each group (placements 1..6, assigning victory points).
     - Returns `{ ok = true, playerEntries = playerMatch.entries, otherEntries = otherMatch.entries }`.
   - `RootDesk/MyDesk/League/Domain/LeagueSeasonDomainLogic.mlua`:
     - `ApplyRegularRound` updates season stats for all 12 teams via `ApplyEntries`.
     - Sets `season.lastMatch = { roundIndex, phase = "REGULAR", placement, points, score, entries = resolved.playerEntries }`.
     - Notice: Currently, `season.lastMatch` only stores the 6 player-group entries (`entries`), and does not retain the pre-round standings (`beforeStandings`) or `otherEntries`.
   - `RootDesk/MyDesk/League/Application/LeagueApplicationLogic.mlua`:
     - `SettleMatch` (for manual exploration) and `SettleAutoMatch` (for auto exploration) invoke `ApplyMatchSettlement`.
     - Encapsulates settled results and builds client projection via `_LeagueProjectionSupportLogic:BuildLeagueView`.
   - `RootDesk/MyDesk/Shared/Networking/GameRequestBridgeExplorationLogic.mlua`:
     - `RequestClaimResult` (manual) and `RequestClaimAutoExploration` / `SettleAutoLeagueEntry` (auto) trigger league settlement.
2. **Missing UI Flow & Presentation**:
   - When a manual or auto league expedition completes, the client currently only shows the standard dungeon reward/cargo settlement (`RewardSummaryUI` or `AutoExplorationUI`), completely skipping the dedicated **League Match Round Settlement** screen.
   - There is no **League Standings Dynamic Rank Transition UI** where pre-round standings are displayed, score/points roll up with animation, and team rows smoothly animate/slide vertically to their new post-round rank positions.

---

## 3. Core Functional Requirements

### Stage 1: League Match Round Settlement UI (탐험 6팀 순위 결산 화면)
1. **Trigger Condition**:
   - Upon completing a League expedition (both Manual exploration completion & Auto exploration completion), if the run was a League match (`pendingMatch` or league claim), display the League Match Round Settlement screen.
2. **Presentation Contents**:
   - **Header/Title**: e.g., "리그전 탐험 결과 (Round X 결산)" and Phase / Tier info.
   - **6-Team Match Placements (1st ~ 6th)**:
     - Rank (1위 ~ 6위) with visual badge/highlight for top ranks.
     - Team Name & Emblem (Player's team distinctly highlighted with custom badge / glow).
     - Match Exploration Score (이번 탐험 점수 / score).
     - Gained Victory Points (획득 승점 / points, e.g., +10, +7, +5, +3, +2, +1).
   - **Player Summary Card**:
     - Player's final placement, score breakdown, and victory points earned in this round.
   - **Action Button**:
     - `[확인 / 다음]` (Confirm / Next) button.
     - Clicking this button closes the match settlement screen and smoothly transitions into Stage 2 (Standings Rank Transition UI).

### Stage 2: Full League Standings Dynamic Rank Transition UI (12팀 전체 순위 변동 연출 화면)
1. **Initial State (이전 순위 상태)**:
   - Displays all 12 teams in the tier ordered by their **pre-round standings** (기존 순위, 1위 ~ 12위).
   - Each row displays:
     - Pre-round Rank Number (1 ~ 12).
     - Team Emblem & Team Name (Player row highlighted).
     - Pre-round Accumulated Victory Points (승점).
     - Pre-round Accumulated Exploration Score (탐험점수 / performance).
     - Rank change indicator icon (initially `-`).
2. **Animation Sequence (순위 변동 연출)**:
   - **Phase 2-1: Value Count-Up (숫자 촤르륵 연출)**:
     - For all 12 teams (the 6 teams from the player's match + the 6 teams from the other match):
     - Gained points (`+points`) and gained score (`+score`) are added with a rapid count-up rolling animation over ~1.0 - 1.5 seconds.
     - Sound/visual pop effect on the numbers as they count up.
   - **Phase 2-2: Row Reordering & Positional Slide Animation (자리 찾아가기 연출)**:
     - Once values finish counting up (or concurrently in a polished sequence), calculate target positions for the **new post-round standings**.
     - Team rows smoothly animate (slide up / slide down using interpolation/tweening) from their old vertical Y positions to their new ranking Y positions.
     - Rank numbers update to the new ranks (1위 ~ 12위).
     - Rank change indicators display delta (e.g., ▲2 in green, ▼1 in red, - in gray).
     - Tier boundary lines (Direct Promotion zone, Playoff zone, Relegation zone) remain clearly visible.
3. **Completion & Dismissal**:
   - A `[확인]` (Confirm / Complete) button becomes active after the animation finishes (or can be clicked to skip animation to end state).
   - Clicking Confirm navigates back to Headquarters / Product Home or League Hub with refreshed league view.

---

## 4. Key Files in Codebase for Reference

1. **League Domain & Application**:
   - `RootDesk/MyDesk/League/Domain/LeagueMatchDomainLogic.mlua`
   - `RootDesk/MyDesk/League/Domain/LeagueSeasonDomainLogic.mlua`
   - `RootDesk/MyDesk/League/Domain/LeagueScheduleDomainLogic.mlua`
   - `RootDesk/MyDesk/League/Domain/LeaguePromotionDomainLogic.mlua`
   - `RootDesk/MyDesk/League/Application/LeagueApplicationLogic.mlua`
   - `RootDesk/MyDesk/League/LeagueProjectionSupportLogic.mlua`
   - `RootDesk/MyDesk/League/State/PlayerLeagueComponent.mlua`

2. **Exploration & Settlement Integration**:
   - `RootDesk/MyDesk/Shared/Networking/GameRequestBridgeExplorationLogic.mlua`
   - `RootDesk/MyDesk/Shared/Networking/GameRequestBridgeLeagueLogic.mlua`
   - `RootDesk/MyDesk/Exploration/UI/RewardSummaryUILogic.mlua`
   - `RootDesk/MyDesk/Exploration/Auto/UI/AutoExplorationUILogic.mlua`
   - `RootDesk/MyDesk/Expedition/Presentation/ExpeditionPresentationSupportLogic.mlua`
   - `RootDesk/MyDesk/Expedition/Presentation/HeadquartersLeaguePresenterLogic.mlua`

3. **UI & Layouts**:
   - `ui/LeagueEntryUI.ui`, `RootDesk/MyDesk/League/UI/LeagueEntryUILogic.mlua`
   - `ui/HeadquartersUI.ui`, `RootDesk/MyDesk/Headquarters/UI/HeadquartersUILogic.mlua`
   - `ui/RewardSummaryUI.ui`, `ui/AutoExplorationUI.ui`
   - `RootDesk/MyDesk/Shared/UIShell/UIScreenStateLogic.mlua`
   - `RootDesk/MyDesk/Shared/UIShell/UIPresentationMotionLogic.mlua` / `UIMotionOverlayPresenterLogic.mlua`

---

## 5. Expected Output from Planning Mode

Please provide a comprehensive, rigorous architectural and implementation plan covering:

1. **Data Contract & Server DTO Design**:
   - How `LeagueSeasonDomainLogic` and `LeagueApplicationLogic` capture and package:
     - The 6-team player match results (`playerEntries`).
     - The 6-team other match results (`otherEntries`).
     - Pre-round standings snapshot (`beforeStandings`).
     - Post-round standings snapshot (`afterStandings`).
   - The exact JSON schema returned in `ClaimResult` / `ClaimAutoExploration` and `BuildLeagueView`.

2. **UI Architecture & Screen Flow Design**:
   - Should Stage 1 (Match Settlement) and Stage 2 (Standings Transition) be separate `.ui` files/modals or a unified League Settlement UI with a multi-step sequence controller?
   - Exact navigation flow between:
     - Manual/Auto exploration finish -> Match Settlement UI -> Standings Transition UI -> Headquarters / League Hub.
   - Clean handling of edge cases (auto-exploration background claims, reconnects, playoff matches).

3. **Animation & Presentation Engineering (UI Motion & Tweening)**:
   - Precise mechanism for the number count-up roll ("촤르륵 숫자가 올라가는 연출").
   - Precise mechanism for smooth vertical row sliding / tweening in MSW (`UITransformComponent.anchoredPosition`, easing curves, animation durations, skip-on-click).
   - Layout & hierarchy specification for the 12 animated standings rows.

4. **Detailed Implementation Checklist**:
   - Ordered, step-by-step tasks categorized by domain:
     - Server / Domain / DTO logic
     - UI Builders (`.ui` files and Node layout)
     - Client Presenters / Animators / Controllers (`.mlua`)
     - Screen navigation and event wiring
     - Localization entries (`Data/Catalogs/PresentationCopyData.csv` or equivalent)
     - Verification test plan (Manual match test, Auto match test, Standings animation verification).
