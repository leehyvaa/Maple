# GPT Review Mission: plan0814.md Implementation & Catalog Integrity Audit

## 1. Goal
Adversarially review the implementation of the plan documented in `Docs/plan0814.md` and verify the catalog/bootstrap integrity of the project `DungeonExplorers`.

## 2. Original User Request
- "docs 폴더의 plan0814.md 계획서를 읽고 계획서대로 전부 수정해"
- "씬 시작하니까 이런 에러 뜨면서 시작이 안되는데? 이 오류 문제랑, 좀 전의 계획서로 인한 구현이 잘 됐는지 gpt 검토모드로 검토해보고 답변대로 너가 수정해 [SERVER] DE-PH3 LOAD_FAILED reason=CATALOG_NOT_READY attempt=2"

## 3. Cognitive Profile & Mode
- **Mode**: `review` (Adversarial Code & Architecture Review)
- **Role**: Staff MSW Engine & Persistence Architect / Adversarial Verifier
- **Output Verdicts**: `PASS`, `PASS_WITH_CONDITIONS`, `REVISE_LOCAL`, `REOPEN_DESIGN`, or `BLOCK`

## 4. Scope & Key Files for Review via @DevSpace
1. **Plan & Specifications**:
   - `Docs/plan0814.md` (The primary implementation specification)
   - `Docs/GDD_Appendices/10_Dungeon_Exploration_Details.md`
   - `Docs/GDD_Appendices/17_Runtime_Implementation_Contract.md`
   - `Docs/GDD_Appendices/18_Technical_Design_Document.md`
   - `Docs/StateMachine_Matrix.md`
   - `Docs/Architecture_Guide.md`

2. **Catalogs & Schemas**:
   - `RootDesk/MyDesk/Data/Catalogs/AutoExplorationScalarRuleData.csv`
   - `RootDesk/MyDesk/Data/Catalogs/ExplorationNumericRuleData.csv`
   - `RootDesk/MyDesk/Data/Catalogs/ExplorationActionRuleData.csv`
   - `RootDesk/MyDesk/Data/Catalogs/ChampionsScoreData.csv`
   - `RootDesk/MyDesk/Data/Catalogs/PersistenceCodecAliasData.csv`
   - `RootDesk/MyDesk/Data/Catalogs/DataSetManifestData.csv`
   - `RootDesk/MyDesk/Data/Catalogs/DomainFixtureData.csv`

3. **Domain & Policy Scripts**:
   - `RootDesk/MyDesk/Exploration/Domain/ManualExplorationPartyDomainLogic.mlua`
   - `RootDesk/MyDesk/Exploration/Domain/ManualExplorationCommandDomainLogic.mlua`
   - `RootDesk/MyDesk/Exploration/Domain/ManualExplorationEncounterDomainLogic.mlua`
   - `RootDesk/MyDesk/Exploration/Domain/ManualExplorationActivityDomainLogic.mlua`
   - `RootDesk/MyDesk/Exploration/Policy/RivalEncounterPolicyLogic.mlua`
   - `RootDesk/MyDesk/Exploration/State/PlayerRunStateComponent.mlua`
   - `RootDesk/MyDesk/Exploration/Auto/Domain/AutoExplorationSimulationLogic.mlua`
   - `RootDesk/MyDesk/Exploration/Auto/Policy/AutoExplorationDecisionLogic.mlua`
   - `RootDesk/MyDesk/Exploration/Presentation/ManualExplorationMapViewPolicyLogic.mlua`
   - `RootDesk/MyDesk/Exploration/Presentation/DungeonResultReportLogic.mlua`
   - `RootDesk/MyDesk/Exploration/UI/RewardSummaryUILogic.mlua`
   - `RootDesk/MyDesk/Shared/Persistence/PersistencePayloadCodecLogic.mlua`
   - `RootDesk/MyDesk/Shared/Persistence/PersistenceCodecAliasCatalogLogic.mlua`

## 5. Specific Verification Points
1. **Total Eradication of `party.knowledge`**:
   - Is `party.knowledge` completely eliminated across all domain models, schemas, and persistence payloads without any latent compatibility aliases or surrogate layers?
2. **Intel System Compliance**:
   - Are `party.rivalIntelByPartyId` and `run.intelEvents` correctly structured?
   - Does arrival at a node automatically resolve trace intel (`ResolveArrivalTraceIntel`)?
   - Is manual `SCOUT` / `SCOUT_NODE` completely eliminated from actions and UI commands?
   - Is proximity sensing independent (`CanSenseAdjacentRival`, `diff >= -5`) with 3-tier fallback in `GetKnownRivalNodeId`?
3. **Catalog & Bootstrap Integrity**:
   - Verify that all CSV files match their manifest-declared row counts and sort order constraints.
   - Verify that `ActiveRunCodecId = "ACTIVE_RUN_TEXT_KEYS_3"` is properly wired in codec and alias loaders.
   - Verify whether `_ProjectReadinessLogic:EnsureReady()` passes and no `CATALOG_NOT_READY` or `MASTER_REPOSITORY_INVALID` exceptions occur.
4. **Preservation of Core Safety Nets**:
   - Verify preservation of `AUTO_NO_PROGRESS_REPEAT_LIMIT`, incidental decline BT fall-through, no-progress watchdog, and starvation mitigations.

## 6. Required Output Format
- **Summary Verdict**: `PASS`, `PASS_WITH_CONDITIONS`, `REVISE_LOCAL`, `REOPEN_DESIGN`, or `BLOCK`
- **Strengths & Verified Items**: Detailed evidence from code.
- **Findings / Deficiencies (if any)**: Specific file, line numbers, severity, and actionable remediation steps.
