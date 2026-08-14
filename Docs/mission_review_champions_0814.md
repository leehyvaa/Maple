# Mission: Comprehensive Review of Champions League System and Recent Plan Changes

## 1. Review Objectives
Conduct an adversarial, thorough architectural, functional, performance, maintainability, and coding convention review of the **Champions League (챔피언십)** content in the DungeonExplorers MSW project, incorporating recent updates from `plan0814.md`.

## 2. Target Areas & Files
1. **Catalogs & Master Data**:
   - `RootDesk/MyDesk/Champions/Catalog/ChampionsLeagueCatalogLogic.mlua`
   - `RootDesk/MyDesk/Champions/Catalog/ChampionsLeagueCatalogSupportLogic.mlua`
   - `RootDesk/MyDesk/Data/Catalogs/ChampionsLeagueData.csv`
   - `RootDesk/MyDesk/Data/Catalogs/ChampionsRuleData.csv`
   - `RootDesk/MyDesk/Data/Catalogs/ChampionsSchedulePhaseData.csv`
   - `RootDesk/MyDesk/Data/Catalogs/ChampionsTerrainData.csv`
   - `RootDesk/MyDesk/Data/Catalogs/ChampionsMutationData.csv`
   - `RootDesk/MyDesk/Data/Catalogs/ChampionsScoreData.csv` (Note: `KNOWLEDGE` metric removed in plan0814)
   - `RootDesk/MyDesk/Data/Catalogs/ChampionsRewardTierData.csv`
   - `RootDesk/MyDesk/Data/Catalogs/ChampionsPlacementData.csv`
   - `RootDesk/MyDesk/Data/Catalogs/ChampionsSquadSlotData.csv`
2. **Policy & Rules**:
   - `RootDesk/MyDesk/Champions/Policy/ChampionsLeaguePolicyLogic.mlua`
3. **Domain Implementation**:
   - `RootDesk/MyDesk/Champions/Domain/ChampionsRegistrationDomainLogic.mlua`
   - `RootDesk/MyDesk/Champions/Domain/ChampionsSeasonDomainLogic.mlua`
   - `RootDesk/MyDesk/Champions/Domain/ChampionsBracketDomainLogic.mlua`
   - `RootDesk/MyDesk/Champions/Domain/ChampionsMatchDomainLogic.mlua`
   - `RootDesk/MyDesk/Champions/Domain/ChampionsSimulationDomainLogic.mlua`
4. **Facade & Integration**:
   - `RootDesk/MyDesk/Champions/ChampionsLeagueLogic.mlua`
   - `RootDesk/MyDesk/Headquarters/Presentation/HeadquartersChampionsPresenterLogic.mlua`
   - `RootDesk/MyDesk/Headquarters/UI/HeadquartersUILogic.mlua`

## 3. Evaluation Criteria
1. **Functional Alignment with Game Design**:
   - Verify that all phases (REGISTRATION -> SEEDING -> ROUND_ROBIN / BRACKET -> SETTLEMENT -> FINISHED) execute deterministically according to schedule and rules.
   - Verify that the total removal of `KNOWLEDGE` from Champions scoring is cleanly completed with no residual surrogate logic.
2. **Deficiencies & Edge Cases**:
   - Odd number of entrants / bye matches in brackets.
   - Tie-breaking rules for ranking/bracket seeding.
   - Idempotency of registration and tournament match simulations.
3. **Optimization & Performance**:
   - Simulation complexity and memory allocation in hot tournament execution loops.
   - Storage serialization safety, payload size, and byte limits.
4. **Maintainability & Architecture**:
   - Strict separation between Catalog -> Policy -> Domain -> Facade.
   - Server-Authoritative execution (`@ExecSpace("ServerOnly")`) and safe presentation projections.
5. **Extensibility & Data-Driven Design**:
   - Ease of adding new leagues, mutations, terrains, scoring rules, or bracket structures via CSV without code changes.
6. **MSW Platform Rules & Coding Conventions**:
   - Compliance with mLua coding conventions, nil-safety, integer arithmetic standards, and logging standards.

## 4. Required Output
- Explicit verdict: `PASS` / `REVISE_LOCAL` / `REVISE_GLOBAL`.
- Detailed breakdown across the 6 review dimensions.
- Ranked list of concrete, actionable deficiencies/recommendations with exact file and line references.
