# Mission: League & Expedition Squad Architecture Revamp & Main Screen Fix Plan

## 1. Original User Request
> "지금 메인화면에서 리그 진행하기 버튼이 안눌려, 그리고 저번에 보니까 리그가 진행중인데 강제종료나 뭐 그런걸로 메인화면으로 나온 경우 탐험하기 들어갔을때 1소대 자리에 리그 진행중인 소대가 진행중이라고 나오고 이어하기 버튼이 되더라고? 이건 구조상 잘못됐어 리그는 일반 탐험하기랑 따로 봐야하고 다른 소대라고 봐야해 즉 리그를 이어하려면 메인화면에서 리그 진행하기를 눌러야 하는거고 리그가 진행중이어도 탐험하기에서 3개 소대 자리에 리그 진행중인 소대가 보여선 안되고 이어하기가 나와서도 안돼, 다만 리그 진행중인것도 탐험대가 던전에 있는것이기 때문에 탐험하기에서 일반 던전에 들어갈 대원을 고를때 리그 진행중인 대원은 탐험중이라고 뜨고 선택이 안되어야해. 정리하자면 소대를 총 4개 굴리는 느낌으로 리그 소대, 그리고 탐험하기에서 3개소대 이렇게 있는 느낌이야 근데 애초에 탐험하기에서 소대가 3개가 있었던 이유도 원래 자동탐험을 현실 시간으로 몇시간씩 걸리게 하는 초기 기획으로 인해 이랬던건데 지금은 자동탐험은 무조건 바로 시뮬레이션으로 진행하게끔 수정됐기 때문에 소대가 3개가 있을 필요도 없어 따라서 탐험하기엔 소대 1개만 남기고, 리그에도 소대 1개 남기는 식으로 이렇게 2개만 남기면 될것같아. ui상으로도 탐험하기에서 소대 3개 있을 필요 없이 1개만 있게끔 수정해야해 이 내용들에 대해 gpt 계획모드로 매우 상세한 수정계획을 짜달라고 하고 답변이 오면 너가 그대로 수정해"

---

## 2. Problem Breakdown & Core Requirements

### A. Issue 1: Main Screen "리그 진행하기" (League Start / Enter) Button Unresponsive
1. **Root Cause Analysis**:
   - `HeadquartersUILogic.mlua` declares `LeagueStartButton`, `LeagueRechargeButton`, `LeagueProfileButton`, and `LeagueSummaryText` properties with default UI UUID strings.
   - However, in `HeadquartersUIViewBindingLogic.mlua` (`Bind` method), these properties were never mapped from entities via `_EntityService:GetEntity(...)`.
   - Consequently, `view.LeagueStartButton` remains a raw string at runtime.
   - When `HeadquartersLifecycleSupportLogic:SupportWireHeadquartersLeague` evaluates `if isvalid(view.LeagueStartButton)`, the check returns false, and the `ButtonClickEvent` handler is never connected.
2. **Requirement**:
   - Ensure all league-related UI controls (`LeagueStartButton`, `LeagueRechargeButton`, `LeagueProfileButton`, `LeagueSummaryText`) are properly bound in `HeadquartersUIViewBindingLogic.mlua`.
   - When clicking "리그 진행하기" on HOME (`HeadquartersUI`):
     - If a league match is already in progress (`league.pendingMatchOpen == true` / `pendingMatch.active == true`), handle resume smoothly (re-enter the ongoing Manual or Auto match directly or through the entry/resume protocol).
     - If a league settlement is pending (`league.settlement.available == true`), route to `_LeagueSettlementFlowLogic`.
     - Otherwise, open `LeagueEntryUI` to select 3 members and start a new match.

---

### B. Issue 2: Strict Separation of League Squad vs Regular Expedition Squad
1. **Current Architectural Flaw**:
   - `_LeagueApplicationLogic:AssignLeagueSquad` currently assigns the league roster directly to `squadData.activeSquadId or squadData.squads[1].squadId` (overwriting regular Squad 1 in `SquadDataComponent`).
   - When starting a manual league match, `_ManualExplorationApplicationLogic:StartRun` runs with `squadId = "squad-1"`, binding the `ActiveRun` to `squad-1`.
   - If the player leaves mid-run (or disconnects) and navigates to "탐험하기" (`ExpeditionDispatchUI`), the UI sees `activeRun.squadId == "squad-1"` and displays "진행 중" (In Progress) on Squad 1 with a continue button (`OpenManualForRun`).
2. **New Requirement & Architectural Contract**:
   - **Independent Squads**: The game concept maintains **2 distinct active squads**:
     1. **1 Regular Squad (`squad-1`)**: Exclusively for normal Dungeon Expeditions (`ExpeditionDispatchUI`).
     2. **1 League Squad (`squad-league` or `specialFormations.LEAGUE` / `pendingMatch`)**: Exclusively for League matches.
   - **No Overwriting**: League match dispatch must **NEVER** overwrite regular Squad 1 (`squad-1`).
   - **No League Run on Regular Squad Card**:
     - `ExpeditionDispatchUI` manages and inspects only the 1 regular squad (`squad-1`).
     - A league `ActiveRun` (or pending league auto job) belongs to the League squad, so `ExpeditionDispatchUI` MUST NOT show "진행 중" or provide an "이어하기" (Continue) action for a League run.
   - **Member In-Dungeon Lock Enforcement ("탐험중")**:
     - Even though squads are separated, members dispatched to a League match are physically inside a dungeon.
     - Their characters are marked with `character.runLockId` (or active job lock), making `GetEligibility` return `false` (`CHARACTER_RUN_LOCKED` / `CHARACTER_JOB_LOCKED`).
     - In `ExpeditionDispatchUI`, when selecting characters for a regular dungeon expedition, any member currently deployed in an active League match must display the "탐험중" (In Dungeon / Locked) label and be blocked from selection.
   - **League Match Resumption Ownership**:
     - Continuing an in-progress League match must ONLY happen through the Main Screen's "리그 진행하기" button.

---

### C. Issue 3: Reduction of Regular Squads (3 Squads -> 1 Squad) & UI Simplification
1. **Rationale**:
   - In the initial game design, 3 regular squads were provided because auto explorations took multiple real-world hours.
   - Since auto exploration has been refactored into instant simulation, having 3 regular squads is obsolete and confusing.
   - We reduce regular squads from 3 to **1 regular squad**.
2. **Catalog & Domain Changes**:
   - In `Data/Catalogs/SquadRuleData.csv`: update `REGULAR_SQUAD_COUNT` from `3` to `1`.
   - In `SquadDataComponent.mlua`: `MigrateToCurrent` / `SupportMigrateRegularSquads` adjusts the regular squad count to 1 (`squad-1`).
3. **UI Layout & Presentation Changes**:
   - In `ui/ExpeditionDispatchUI.ui`:
     - Update the `SquadStep` layout so that instead of 3 vertical squad buttons (`Squad1Button`, `Squad2Button`, `Squad3Button`), only **1 squad** (`Squad1Button`) is displayed in a clean, balanced presentation (e.g., centered or full-width single squad card).
   - In `ExpeditionDispatchUILogic.mlua` and `ExpeditionDispatchLifecycleSupportLogic.mlua`:
     - Update references, loops, and handlers that previously iterated over squads 1..3.
     - Adjust avatar preview bindings and countdown tickers for 1 squad.
     - Update bindings in `ExpeditionDispatchUIViewBindingLogic.mlua`, `LocalizedUIBindingData.csv`, and `TutorialFlowLogic.mlua` to maintain clean schema consistency.

---

## 3. Key Codebase Files & Existing Architecture

1. **Headquarters UI & Lifecycle**:
   - `RootDesk/MyDesk/Expedition/UI/HeadquartersUILogic.mlua`
   - `RootDesk/MyDesk/Expedition/UI/HeadquartersLifecycleSupportLogic.mlua`
   - `RootDesk/MyDesk/Shared/UIShell/Bindings/HeadquartersUIViewBindingLogic.mlua`
   - `RootDesk/MyDesk/Expedition/Presentation/HeadquartersLeaguePresenterLogic.mlua`

2. **League Domain, Application, and Networking**:
   - `RootDesk/MyDesk/League/Application/LeagueApplicationLogic.mlua` (Check `AssignLeagueSquad`, `BeginMatch`, `ResolvePendingMatchResume`, `IsRunSlotFree`)
   - `RootDesk/MyDesk/League/State/PlayerLeagueComponent.mlua`
   - `RootDesk/MyDesk/League/LeagueProjectionSupportLogic.mlua`
   - `RootDesk/MyDesk/Shared/Networking/GameRequestBridgeLeagueLogic.mlua`
   - `RootDesk/MyDesk/League/UI/LeagueEntryUILogic.mlua`

3. **Squad Domain & Policies**:
   - `RootDesk/MyDesk/Data/Catalogs/SquadRuleData.csv` (`REGULAR_SQUAD_COUNT`)
   - `RootDesk/MyDesk/Squad/Catalog/SquadRuleCatalogLogic.mlua`
   - `RootDesk/MyDesk/Squad/SquadDataComponent.mlua`
   - `RootDesk/MyDesk/Squad/Policy/SpecialFormationRulesLogic.mlua`

4. **Expedition Dispatch UI & Policies**:
   - `ui/ExpeditionDispatchUI.ui`
   - `RootDesk/MyDesk/Expedition/UI/ExpeditionDispatchUILogic.mlua`
   - `RootDesk/MyDesk/Expedition/UI/ExpeditionDispatchLifecycleSupportLogic.mlua`
   - `RootDesk/MyDesk/Expedition/UI/ExpeditionDispatchRosterViewSupportLogic.mlua`
   - `RootDesk/MyDesk/Expedition/Policy/ExpeditionDispatchSelectionPolicyLogic.mlua`
   - `RootDesk/MyDesk/Shared/UIShell/Bindings/ExpeditionDispatchUIViewBindingLogic.mlua`

5. **Character & Run State Domains**:
   - `RootDesk/MyDesk/Character/State/CharacterDataComponent.mlua` (`ReconcileRunLocks`, `SetRunLock`, `ClearRunLock`, `GetEligibility`)
   - `RootDesk/MyDesk/Character/Domain/CharacterDomainLogic.mlua` (`GetExpeditionEligibility`)
   - `RootDesk/MyDesk/Exploration/State/PlayerRunStateComponent.mlua`
   - `RootDesk/MyDesk/Exploration/State/PlayerRunStateSupportLogic.mlua`
   - `RootDesk/MyDesk/Exploration/Application/ManualExplorationApplicationLogic.mlua`

---

## 4. Expected Output from Planning Mode

Please provide a comprehensive, rigorous architectural and implementation plan covering:

1. **Domain & Data Contract Design**:
   - How `SquadDataComponent` and `PlayerLeagueComponent` structure the 1 Regular Squad (`squad-1`) and the dedicated League Squad (`squad-league` or `specialFormations.LEAGUE`).
   - How `_LeagueApplicationLogic:AssignLeagueSquad` and `_LeagueApplicationLogic:BeginMatch` manage the League roster without touching or mutating `squad-1`.
   - How `_ManualExplorationApplicationLogic:StartRun` and `PlayerRunStateComponent` handle `squadId = "squad-league"` and ensure character run-locks are correctly set, reconciled, and cleared upon match settlement or abort.

2. **Main Screen & League Entry / Resume Flow**:
   - Exact binding fixes for `HeadquartersUIViewBindingLogic.mlua` (`LeagueStartButton`, `LeagueRechargeButton`, `LeagueProfileButton`, `LeagueSummaryText`).
   - Navigation and resume sequence when clicking "리그 진행하기" on HOME when:
     - (a) A Manual League match is in progress (`OPEN_MANUAL` resume).
     - (b) An Auto League match is in progress (`OPEN_AUTO` or `OPEN_AUTO_CLAIM` resume).
     - (c) A settlement is pending (`_LeagueSettlementFlowLogic`).
     - (d) No match is active (`OPEN_LEAGUE_ENTRY`).

3. **Expedition Dispatch UI (탐험하기) Overhaul (3 Squads -> 1 Squad)**:
   - Modifications to `ui/ExpeditionDispatchUI.ui` node hierarchy and layout for `SquadStep`.
   - Adjustments to `ExpeditionDispatchUILogic.mlua`, `ExpeditionDispatchLifecycleSupportLogic.mlua`, `ExpeditionDispatchRosterViewSupportLogic.mlua`, `ExpeditionDispatchSelectionPolicyLogic.mlua`, and `ExpeditionDispatchUIViewBindingLogic.mlua`.
   - Ensuring `ExpeditionDispatchUI` only monitors `squad-1`, completely isolating it from any active `squad-league` run, while still rendering League combatants with the "탐험중" (In Dungeon / Locked) badge in member selection.

4. **Detailed Implementation Checklist**:
   - Ordered, step-by-step task breakdown across:
     - Data Catalogs (`SquadRuleData.csv`, `LocalizedUIBindingData.csv`, etc.)
     - Server / Domain / Application Scripts (`SquadDataComponent.mlua`, `LeagueApplicationLogic.mlua`, `GameRequestBridgeLeagueLogic.mlua`, etc.)
     - UI Files & UI Builders (`ui/ExpeditionDispatchUI.ui`, `HeadquartersUIViewBindingLogic.mlua`, `ExpeditionDispatchUIViewBindingLogic.mlua`)
     - Client Presenters & UI Support Logics (`HeadquartersLeaguePresenterLogic.mlua`, `ExpeditionDispatchLifecycleSupportLogic.mlua`, `ExpeditionDispatchSelectionPolicyLogic.mlua`, etc.)
     - Verification & Test Plan (Main screen click test, League manual/auto start & resume test, Expedition dispatch 1-squad test, Member lock test).
