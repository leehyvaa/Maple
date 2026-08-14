# Mission: Third-Round Final Verification Review of Champions League System

## 1. Review Objectives
Conduct the final verification review of the **Champions League (챔피언십)** system after completely resolving all 8 items identified in the second review round (`output.md`).

## 2. Work Done in Round 3 Fixes
1. **[P0] Fixed Storage Policy Class Name**:
   - Corrected `_StoragePolicyCatalogLogic` to `_SharedStoragePolicyCatalogLogic` in `SharedEndgameStorageLogic.mlua:527`.
2. **[P0] Accepted Canonical League IDs in Rewards**:
   - In `SeasonRewardDomainLogic.mlua:58`, expanded allowed leagues from `MAJOR`/`MINOR` to include `TRACK_A` and `TRACK_B`.
3. **[P0] Robust Action-Level Idempotency in SubmitRound**:
   - In `ChampionsMatchDomainLogic.mlua:571-578`, keyed idempotency directly on `CompactId("SR", ownerToken .. ":" .. clientActionId)`.
   - Added round-index mismatch guard (`plan.roundIndex ~= match.roundIndex`) to prevent post-commit retries from becoming next-round submissions.
4. **[P1] Durable League Settlement in AdvanceLeague**:
   - In `ChampionsSeasonDomainLogic.mlua:309-317`, wired automatic execution of `_ChampionsMatchDomainLogic:ReconcileLeagueSettlement(season, league)` when reaching `RESULTS_READY` or `COMPLETE` state, persisting `completedStages.SETTLED = true`.
5. **[P1] Matched Reward Ranks with Registration Cap (1000)**:
   - Set `MAX_REWARD_RANK=1000` in `ChampionsRuleData.csv:21`.
   - Extended `PARTICIPATION` tier in `ChampionsRewardTierData.csv` to rank 1000 for both `TRACK_A` and `TRACK_B`.
   - Added `"PARTICIPATION"` fallback in `ChampionsLeagueCatalogLogic.mlua:GetRewardTier`.
6. **[P0/P1] Server-Side Privacy Scrubbing per Owner POV**:
   - In `ChampionsMatchDomainLogic.mlua:ResolveOwnerChampionshipJob`, cloned the shared replay for each owner and executed `_AutoSnapshotRetentionLogic:BuildScrubbedReplayParties` and `BuildScrubbedReplayDecisionTrace` server-side before RPC transmission.
7. **[P2] Cleaned UI Localization Hardcodes**:
   - Added `ui.headquarters.111` through `ui.headquarters.118` in `LocaleData.csv` and `ContentLocaleKeys.csv`.
   - Replaced all Korean string literals in `HeadquartersUILogic.mlua` with `_PresentationCopyCatalogLogic:Text(...)`.
   - Verified that `tools/msw/audit_localization.cjs` and `tools/msw/audit_phase10_data.cjs` pass with 0 failures (`"ok": true`).
8. **[P2] Schedule Offset Strict Monotonicity**:
   - In `ChampionsLeagueCatalogLogic.mlua:191`, strictly enforced `item.offsetBp <= previousOffset` rejection.
9. **[P2] Prelim Limit Projection**:
   - In `ChampionsMatchDomainLogic.mlua:BuildOwnerMatchView`, projected `prelimMatchLimit = _ChampionsLeaguePolicyLogic:GetRuleInteger("PRELIM_MATCH_LIMIT")`.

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
- `RootDesk/MyDesk/Exploration/UI/ManualExplorationRequestPollSupportLogic.mlua`
- `RootDesk/MyDesk/Expedition/UI/HeadquartersUILogic.mlua`
- `RootDesk/MyDesk/Data/Catalogs/Champions*Data.csv`

## 4. Evaluation Criteria
1. Confirm that all 8 issues from round 2 are completely and safely solved.
2. Confirm whether the Champions League system meets release standards.
3. Provide final verdict: `PASS` / `REVISE_LOCAL` / `REVISE_GLOBAL`.
