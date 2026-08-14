# Mission: Fourth-Round Final Verification Review of Champions League System

## 1. Review Objectives
Conduct the fourth-round final verification review of the **Champions League (챔피언십)** system after addressing all 4 items from round 3 (`output.md`).

## 2. Work Done in Round 4 Fixes
1. **[P0] Replay DTO Contract Restored**:
   - In `ChampionsMatchDomainLogic.mlua:ResolveOwnerChampionshipJob`, restored `result = { status = "COMPLETE", replay = ownerReplay }`, `snapshot = viewer.snapshot`, and `replay = ownerReplay`, satisfying the DTO contract required by `HeadquartersUILogic.mlua:736` (`result.championshipJob.result.replay`) and `ManualExplorationRequestPollSupportLogic.mlua:68` (`job.result.replay`).
2. **[P0] Replay Trace Privacy Scrubbing for Arguments**:
   - In `AutoSnapshotRetentionLogic.mlua:BuildScrubbedReplayDecisionTrace`, scrubbed `safeRow.argument = ""` for non-player parties on `AUTO_EVENT`, `AUTO_RIVAL_BATTLE`, and `AUTO_PENDING_ENCOUNTER`, preventing any residual rival node coordinates from leaking into RPC payloads.
3. **[P1] GDD 4+2+2 Days (8-Day Total) Schedule Alignment**:
   - In `ChampionsSchedulePhaseData.csv`, set `FINALS_END=9900` (7.92 days), `SETTLEMENT=9950` (7.96 days), and `END=10000` (8 days), fully satisfying GDD's 4-day registration + 2-day preliminary + 2-day finals structure while maintaining strict monotonic ordering.
4. **[P1] Corrected Storage Policy Key to MAX_PAYLOAD_BYTES**:
   - In `SharedEndgameStorageLogic.mlua:527`, corrected the queried key from `_SharedStoragePolicyCatalogLogic` to `MAX_PAYLOAD_BYTES` (matching `SharedStoragePolicyData.csv:5`).
5. **Static Audits and Tests**:
   - `node tools/msw/audit_localization.cjs` -> `ok: true, failures: []`
   - `node tools/msw/audit_phase10_data.cjs` -> `ok: true, failures: []`
   - MSW Maker Play Mode -> 101/101 domain fixtures pass, 0 runtime errors.

## 3. Target Files for Verification
- `RootDesk/MyDesk/Champions/Catalog/ChampionsLeagueCatalogLogic.mlua`
- `RootDesk/MyDesk/Champions/Catalog/ChampionsLeagueCatalogSupportLogic.mlua`
- `RootDesk/MyDesk/Champions/Policy/ChampionsLeaguePolicyLogic.mlua`
- `RootDesk/MyDesk/Champions/Domain/ChampionsRegistrationDomainLogic.mlua`
- `RootDesk/MyDesk/Champions/Domain/ChampionsSeasonDomainLogic.mlua`
- `RootDesk/MyDesk/Champions/Domain/ChampionsBracketDomainLogic.mlua`
- `RootDesk/MyDesk/Champions/Domain/ChampionsMatchDomainLogic.mlua`
- `RootDesk/MyDesk/Champions/Domain/ChampionsSimulationDomainLogic.mlua`
- `RootDesk/MyDesk/Champions/ChampionsLeagueLogic.mlua`
- `RootDesk/MyDesk/Season/Domain/SeasonRewardDomainLogic.mlua`
- `RootDesk/MyDesk/Endgame/EndgameApplicationLogic.mlua`
- `RootDesk/MyDesk/Endgame/EndgameApplicationSupportLogic.mlua`
- `RootDesk/MyDesk/Shared/Storage/SharedEndgameStorageLogic.mlua`
- `RootDesk/MyDesk/Shared/Storage/AutoSnapshotRetentionLogic.mlua`
- `RootDesk/MyDesk/Exploration/UI/ManualExplorationRequestPollSupportLogic.mlua`
- `RootDesk/MyDesk/Expedition/UI/HeadquartersUILogic.mlua`
- `RootDesk/MyDesk/Data/Catalogs/Champions*Data.csv`

## 4. Evaluation Criteria
1. Confirm whether all previously raised points are fully and cleanly resolved.
2. Confirm whether the Champions League implementation meets release standards.
3. Provide final verdict: `PASS` / `REVISE_LOCAL` / `REVISE_GLOBAL`.
