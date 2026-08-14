# Mission: Second-Round Verification Review of Champions League System

## 1. Review Objectives
Conduct a final verification review of the **Champions League (챔피언십)** system after addressing all 6 major issues identified in the first review round (`output.md`).

## 2. Work Done Since First Round
1. **[P0] Unified Ranking & Complete Settlement (`ReconcileLeagueSettlement`)**:
   - Implemented `ReconcileLeagueSettlement(season, league)` in `ChampionsMatchDomainLogic.mlua`.
   - Guaranteed deterministic ranking (`rank 1..N`) and reward tier assignment (`rewardTier`) across ALL registered entrants for any number of players (0~5, 6, 7, 12, etc.), eliminating perpetual `RESULTS_PENDING` issues.
   - Connected `ReconcileLeagueSettlement` to `FinishMatch`, `AdvanceLeague`, and `EndgameApplicationSupportLogic.mlua`.
2. **[P0] Idempotency Key for Round Submissions (`SubmitRound`)**:
   - Passed `clientActionId` from `EndgameApplicationLogic.mlua:SubmitChampionsRound` to `ChampionsMatchDomainLogic.mlua:SubmitRound`.
   - Wired `{matchId, roundIndex, ownerToken, clientActionId}` based deduplication into `season.appliedOps`.
3. **[P0/P1] Complete Replay Privacy & Rival Scrubbing**:
   - Removed `includeRivalMoves` from `ManualExplorationRequestPollSupportLogic.mlua:BuildPlayerAutoReplayTrace`.
   - Hidden all unobserved rival starting positions from client auto replay initialization (`nodeId = nil`).
4. **[P1] Replay Storage Boundary & Payload Ceiling Enforcement**:
   - Added `GLOBAL_RECORD_PAYLOAD_MAX_BYTES` (32,768 bytes) ceiling check in `SharedEndgameStorageLogic.mlua:SaveChampionshipReplay`.
5. **[P2] Schedule Phase Offsets Separation**:
   - Updated `ChampionsSchedulePhaseData.csv` to separate `FINALS_END` (8500 BP), `SETTLEMENT` (9000 BP), and `END` (10000 BP), ensuring `RESULTS_READY` phase is reliably reached.
6. **[P2] UI Master Data Drift Resolution**:
   - In `HeadquartersUILogic.mlua`, updated mutation name mapping for all 8 catalog mutations and 6 terrains.
   - Replaced literal `"/3"` with dynamic `prelimLimit` projection.

## 3. Target Files for Re-Verification
- `RootDesk/MyDesk/Champions/Catalog/ChampionsLeagueCatalogLogic.mlua`
- `RootDesk/MyDesk/Champions/Catalog/ChampionsLeagueCatalogSupportLogic.mlua`
- `RootDesk/MyDesk/Champions/Policy/ChampionsLeaguePolicyLogic.mlua`
- `RootDesk/MyDesk/Champions/Domain/ChampionsRegistrationDomainLogic.mlua`
- `RootDesk/MyDesk/Champions/Domain/ChampionsSeasonDomainLogic.mlua`
- `RootDesk/MyDesk/Champions/Domain/ChampionsBracketDomainLogic.mlua`
- `RootDesk/MyDesk/Champions/Domain/ChampionsMatchDomainLogic.mlua`
- `RootDesk/MyDesk/Champions/Domain/ChampionsSimulationDomainLogic.mlua`
- `RootDesk/MyDesk/Champions/ChampionsLeagueLogic.mlua`
- `RootDesk/MyDesk/Endgame/EndgameApplicationLogic.mlua`
- `RootDesk/MyDesk/Endgame/EndgameApplicationSupportLogic.mlua`
- `RootDesk/MyDesk/Shared/Storage/SharedEndgameStorageLogic.mlua`
- `RootDesk/MyDesk/Exploration/UI/ManualExplorationRequestPollSupportLogic.mlua`
- `RootDesk/MyDesk/Expedition/UI/HeadquartersUILogic.mlua`
- `RootDesk/MyDesk/Data/Catalogs/Champions*Data.csv`

## 4. Evaluation Criteria
1. Confirm whether all 6 deficiencies from the first review are fully and safely resolved.
2. Check for any remaining architectural, functional, performance, security, or convention flaws.
3. Provide final verdict: `PASS` / `REVISE_LOCAL` / `REVISE_GLOBAL`.
