# Oracle Review Mission: League Settlement Feature Code Review & Startup Error Resolution

## 1. Goal
1. Perform an adversarial code review of the newly implemented League Match Settlement (Stage 1) & Standings Transition (Stage 2) feature.
2. Provide exact root cause analysis and remediation for the startup crash error (`ROW_COUNT_NOT_EXACT`).
3. Output concrete, actionable code and data catalog fixes for all identified issues.

---

## 2. Context & Observed Server Error Logs

### Error Logs on Scene Startup
```text
[13:49:59] [SERVER] DE-ARCH PROJECT_READINESS_INVALID code=ROW_COUNT_NOT_EXACT
ProjectReadinessLogic.Require (at MyDesk/ProjectReadinessLogic:27)
ProjectReadinessLogic.EnsureReady (at MyDesk/ProjectReadinessLogic:109)
ProjectReadinessLogic.OnBeginPlay (at MyDesk/ProjectReadinessLogic:12)

[13:49:59] [SERVER] DE-ARCH PROJECT_NOT_READY code=ROW_COUNT_NOT_EXACT
ProjectReadinessLogic.OnBeginPlay (at MyDesk/ProjectReadinessLogic:15)

[13:50:00] [SERVER] DE-PH10 STARTUP_CONTENT_FAILED code=ROW_COUNT_NOT_EXACT data=RequestRateLimitData
ContentValidatorLogic.RunStartupValidation (at MyDesk/ContentValidatorLogic:770)

[13:50:00] [SERVER] DE-PH3 LOAD_FAILED reason=CATALOG_NOT_READY attempt=1 saveCalls=0
PlayerDBManagerComponent.FailLoad (at MyDesk/PlayerDBManagerComponent:708)
```

### Initial Root Cause Investigation
- `ContentValidatorLogic.mlua` checks each dataset against `DataSetManifestData.csv`.
- `RequestRateLimitData.csv` had a new row `RequestAcknowledgeLeagueSettlement` added (total 121 data rows), but `DataSetManifestData.csv` specifies `RequestRateLimitData,SYSTEM,functionName,120,EXACT`.
- `UITransitionRouteData.csv` had 2 new rows `OPEN_LEAGUE_MATCH_SETTLEMENT` and `OPEN_LEAGUE_STANDINGS_TRANSITION` added (total 45 data rows), but `DataSetManifestData.csv` specifies `UITransitionRouteData,BALANCE,action,43,EXACT`.

---

## 3. Files Implemented / Modified for Review

Please inspect the following files through `@DevSpace`:

### Data & Catalogs
- `RootDesk/MyDesk/Data/Catalogs/DataSetManifestData.csv`
- `RootDesk/MyDesk/Data/Catalogs/RequestRateLimitData.csv`
- `RootDesk/MyDesk/Data/Catalogs/UITransitionRouteData.csv`
- `RootDesk/MyDesk/Data/Catalogs/UIMotionPresetData.csv`
- `RootDesk/MyDesk/Data/Catalogs/LocaleHeadquartersData.csv`
- `RootDesk/MyDesk/Data/Catalogs/ContentLocaleKeys.csv`

### Server Domain, Application & Persistence
- `RootDesk/MyDesk/League/State/PlayerLeagueComponent.mlua` (`pendingSettlement`, `lastAcknowledgedSettlementId`)
- `RootDesk/MyDesk/League/Domain/LeagueMatchDomainLogic.mlua` (`BuildPerformanceScoreBreakdown`, `ScorePerformance`)
- `RootDesk/MyDesk/League/Domain/LeagueSeasonDomainLogic.mlua` (`ApplyRegularRound`, `ApplyPlayoffMatch`)
- `RootDesk/MyDesk/League/Application/LeagueApplicationLogic.mlua` (`EnsureSeason`, `BeginMatch`, `ApplyMatchSettlement`, `AcknowledgeSettlement`)
- `RootDesk/MyDesk/League/LeagueSettlementProjectionSupportLogic.mlua` (Settlement DTO projection)
- `RootDesk/MyDesk/League/LeagueProjectionSupportLogic.mlua` (League view projection)
- `RootDesk/MyDesk/Shared/Networking/GameRequestBridgeLeagueLogic.mlua` (`RequestAcknowledgeLeagueSettlement`)
- `RootDesk/MyDesk/Shared/Persistence/PersistenceRuntimePolicyCatalogLogic.mlua`

### Client UI, Animation & Flow
- `RootDesk/MyDesk/League/UI/LeagueMatchSettlementUILogic.mlua` (Stage 1 match settlement controller)
- `RootDesk/MyDesk/League/UI/LeagueStandingsTransitionAnimatorLogic.mlua` (Stage 2 score rolling & row slide animation)
- `RootDesk/MyDesk/League/UI/LeagueStandingsTransitionUILogic.mlua` (Stage 2 UI controller)
- `RootDesk/MyDesk/League/UI/LeagueSettlementFlowLogic.mlua` (Flow manager)
- `RootDesk/MyDesk/Shared/UIShell/Screen/UIMotionLogic.mlua` (`CancelCountUp`)
- `RootDesk/MyDesk/Shared/UIShell/Screen/UIScreenStateLogic.mlua` & `UIScreenRouteLogic.mlua`

### Exploration & Presenter Hooks
- `RootDesk/MyDesk/Expedition/Presentation/ExpeditionPresentationSupportLogic.mlua`
- `RootDesk/MyDesk/Exploration/Auto/UI/AutoExplorationUILogic.mlua`
- `RootDesk/MyDesk/Exploration/UI/ManualExplorationUILogic.mlua` & `ManualExplorationRequestPollSupportLogic.mlua`
- `RootDesk/MyDesk/Expedition/Presentation/HeadquartersLeaguePresenterLogic.mlua`

---

## 4. Review Checklist & Focus Areas

1. **Catalog & Manifest Validation**:
   - Confirm exact row count synchronization for all modified CSV catalogs in `DataSetManifestData.csv` and any secondary manifest checks.
2. **Server-Side Safety**:
   - Is `AcknowledgeSettlement` fully idempotent?
   - Does season rollover cleanly pause when `pendingSettlement` exists on final round, and does it cleanly proceed once ACKed?
   - Are there any nil index / key errors during ghost or AI rival score breakdown calculations?
3. **Client-Side Presentation & Lifecycle**:
   - Check timer lifecycle in `LeagueStandingsTransitionAnimatorLogic`: are timers cleanly tracked and cleared if the screen is closed or skipped?
   - Check entity reference caching and nil-safety across `LeagueMatchSettlementUILogic` and `LeagueStandingsTransitionUILogic`.
   - Check event handler connections: do `ButtonClickEvent` handlers risk duplicate connections or leak across reopenings?
   - Check coordinate / math calculation for row slot positions (`SlotY(rank)`).
4. **Integration Flow**:
   - Does the sequence `Manual Claim / Auto Claim -> Stage 1 (Match Settlement) -> Stage 2 (Standings Transition) -> ACK RPC -> Growth Queue / Return Route` work without getting stuck?
   - What happens if the network drops during ACK or if the user resumes from Headquarters?

---

## 5. Output Format
Please provide:
1. **Judgment / Verdict**: (`PASS_WITH_CONDITIONS` / `REVISE_LOCAL` etc.)
2. **Startup Crash Fix**: Exact manifest line updates and explanations.
3. **Code Review Findings**:
   - Major Issues / Edge Cases (with file path, line number, bug description, impact)
   - Minor Issues / Improvements
4. **Concrete Code & Data Modifications**: Complete drop-in code snippets or diffs for every file that requires fixing.
