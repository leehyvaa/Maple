# Oracle Review Mission (Pass 3): Startup Flow, Navigation Fallback, Team Name & Emblem Display

## 1. Goal
Review and validate the fixes for three critical presentation and navigation issues reported by the user:
1. **Startup Auto-Popup & Empty Screen on Close**: When launching the game, it went straight into the League Settlement screen instead of the Main (Headquarters) screen, and clicking "Next / Confirm" left the user on a blank screen with no UI.
2. **Missing Team Names**: Rival team names in the settlement/transition tables were invisible/blank.
3. **Missing Emblems**: All team emblems/crests were blank/invisible.

---

## 2. Root Cause Analysis

### 1) Emblem Resolution Bug
- In `LeagueMatchSettlementUILogic.mlua` and `LeagueStandingsTransitionAnimatorLogic.mlua`:
  `local ruid = entry.emblemId` was used directly as `ImageRUID = DataRef(ruid)`.
- `emblemId` is an ID string like `"EMBLEM_01"` or `"EMBLEM_02"`, NOT a 32-character sprite RUID.
- Correct API: `_LeagueEmblemCatalogLogic:GetEmblemRuid(entry.emblemId or "")` (which is shared/Client-accessible and returns the actual sprite RUID).

### 2) Team Name Resolution Bug
- For generated rival teams, `team.displayName` is stored as empty string `""` on the server, while `team.teamNameId` carries the catalog key (e.g. `"LEAGUE_TEAM_01"`).
- In `LeagueMatchSettlementUILogic.mlua` and `LeagueStandingsTransitionAnimatorLogic.mlua`:
  `teamName.TextGUIRendererComponent.Text = entry.displayName or ""` rendered empty string `""`.
- Correct resolution:
  ```lua
  local name = entry.displayName or ""
  if name == "" and entry.teamNameId ~= nil and entry.teamNameId ~= "" then
      name = _PresentationCopyCatalogLogic:ContentText("league_team", entry.teamNameId, entry.teamNameId)
  end
  if name == "" then
      name = "원정대 " .. tostring(entry.teamIndex or index)
  end
  teamName.TextGUIRendererComponent.Text = name
  ```

### 3) Startup Auto-Popup & Empty Screen Recovery
- **Startup Auto-Popup**: In `HeadquartersLeaguePresenterLogic.mlua:RenderLeague()`, receiving `league.settlement.available == true` on HOME screen startup immediately invoked `_LeagueSettlementFlowLogic:TryStartSettlementFlow()`.
  - Fix: HOME screen startup should NOT pop up settlement modally. Settlement flow for unacknowledged past matches should only be triggered when the player actively enters League mode (`LeagueEntryUI` / `OPEN_LEAGUE_ENTRY`), or immediately after finishing a match in `ExpeditionPresentationSupportLogic`.
- **Empty Screen on Settlement Close**:
  - In `LeagueSettlementFlowLogic.mlua`, when settlement ACK succeeds and `onFinished()` is called, if no custom navigation was performed, the client remained on closed modal roots.
  - In `HeadquartersLeaguePresenterLogic.mlua` (or `LeagueEntryUILogic.mlua`), `onFinished` only refreshed data without calling `_UIScreenStateLogic:Navigate("OPEN_LEAGUE_ENTRY", ...)` or `_UIScreenStateLogic:Navigate("OPEN_HEADQUARTERS", ...)`.
  - Fix: When `LeagueSettlementFlowLogic` completes, ensure clean navigation back to the originating/target screen (`OPEN_LEAGUE_ENTRY` or `OPEN_HEADQUARTERS`).

---

## 3. Files to Inspect via @DevSpace

- `RootDesk/MyDesk/Expedition/Presentation/HeadquartersLeaguePresenterLogic.mlua`
- `RootDesk/MyDesk/League/UI/LeagueEntryUILogic.mlua`
- `RootDesk/MyDesk/League/UI/LeagueSettlementFlowLogic.mlua`
- `RootDesk/MyDesk/League/UI/LeagueMatchSettlementUILogic.mlua`
- `RootDesk/MyDesk/League/UI/LeagueStandingsTransitionUILogic.mlua`
- `RootDesk/MyDesk/League/UI/LeagueStandingsTransitionAnimatorLogic.mlua`
- `RootDesk/MyDesk/League/LeagueSettlementProjectionSupportLogic.mlua`
- `RootDesk/MyDesk/League/Catalog/LeagueEmblemCatalogLogic.mlua`

---

## 4. Required Output
1. Review Verdict and validation of the above root cause analysis and design decisions.
2. Complete, exact code changes for all affected files.
3. Verification that game start ALWAYS lands on Headquarters (HOME) without premature popup, that entering League mode resumes pending settlement properly, and that completion cleanly returns to the League / Headquarters UI with all team names and crests properly displayed.
