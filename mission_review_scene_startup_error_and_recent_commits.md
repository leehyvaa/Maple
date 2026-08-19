# Mission: Scene Startup Error & Recent Commits (Dimensional Boss / Rival Symmetry) Comprehensive Review

## 1. Goal
Analyze and provide concrete, actionable fix proposals for:
1. The MSW scene startup crash: `[LEA-3001] NotSupported : 'JsonToLuaTable.UnknownType'` during `DungeonContentRepositoryParseLogic.DecodeRequiredJson` / `DungeonContentRepositoryLoaderLogic.BuildMonsterCatalog`
2. The startup validation failure: `DE-PH10 STARTUP_CONTENT_FAILED code=DATASET_MANIFEST_SELF_CARDINALITY_INVALID data=DataSetManifestData`
3. Comprehensive review of the recent two commits:
   - `b078d542 Feat : 차원보스 기획 추가` (Dimensional Boss feature, data catalogs, scripts)
   - `87a6552d Feat : 라이벌들 플레이어와 동일로직으로 움직이게 동기화` (Rival symmetry & AI synchronization)
   - Current working tree changes (party-generic regular defeat core, NPC battle proxy, manual goal AI, GDD updates).

## 2. Observed Error Logs and Stack Trace
```text
[17:18:41] [SERVER] [Interrupted] [LEA-3001] NotSupported : 'JsonToLuaTable.UnknownType'은/는 지원하지 않습니다.
DungeonContentRepositoryParseLogic.DecodeRequiredJson (at MyDesk/DungeonContentRepositoryParseLogic:71)
DungeonContentRepositoryLoaderLogic.BuildMonsterCatalog (at MyDesk/DungeonContentRepositoryLoaderLogic:373)
DungeonContentRepositoryLoaderLogic.BuildDungeonContentCatalogs (at MyDesk/DungeonContentRepositoryLoaderLogic:583)
DungeonContentRepositoryLoaderLogic.BuildDungeonContent (at MyDesk/DungeonContentRepositoryLoaderLogic:660)
DungeonContentRepositoryLogic.LoadDungeonContent (at MyDesk/DungeonContentRepositoryLogic:114)
DungeonCatalogLoaderLogic.SupportLoadDungeonCatalogDatasets (at MyDesk/DungeonCatalogLoaderLogic:55)
DungeonCatalogLoaderLogic.BuildCatalog (at MyDesk/DungeonCatalogLoaderLogic:14)
DungeonCatalogLogic.LoadAndValidate (at MyDesk/DungeonCatalogLogic:127)
DungeonCatalogLogic.ReloadAndValidate (at MyDesk/DungeonCatalogLogic:115)
DungeonCatalogLogic.OnBeginPlay (at MyDesk/DungeonCatalogLogic:50)

[17:18:41] [SERVER] [Interrupted] [LEA-3001] NotSupported : 'JsonToLuaTable.UnknownType'은/는 지원하지 않습니다.
DungeonContentRepositoryParseLogic.DecodeRequiredJson (at MyDesk/DungeonContentRepositoryParseLogic:71)
DungeonContentRepositoryLoaderLogic.BuildMonsterCatalog (at MyDesk/DungeonContentRepositoryLoaderLogic:373)
...
MasterDataRepositoryLogic.EnsureLoaded (at MyDesk/MasterDataRepositoryLogic:48)
ProjectReadinessLogic.EnsureReady (at MyDesk/ProjectReadinessLogic:75)
ProjectReadinessLogic.OnBeginPlay (at MyDesk/ProjectReadinessLogic:12)

[17:18:42] [SERVER] DE-PH10 STARTUP_CONTENT_FAILED code=DATASET_MANIFEST_SELF_CARDINALITY_INVALID data=DataSetManifestData
ContentValidatorLogic.RunStartupValidation (at MyDesk/ContentValidatorLogic:765)
```

## 3. Local Audit Findings
When running local audit tools:
1. `node tools/msw/audit_phase10_data.cjs`:
   - `LOCALE_KEY_UNSORTED:RootDesk/MyDesk/Data/Catalogs/LocaleAdventureData.csv:row=135:previous=monster.boss_zakum:key=monster.boss_dimensional_forest`
   - `LOCALE_KEY_UNSORTED:RootDesk/MyDesk/Data/Catalogs/LocaleAdventureData.csv:row=138:previous=monster.boss_dimensional_snow:key=monster.boss_dimensional_lava`
2. `node tools/msw/audit_canonical_dungeon_content.cjs`:
   - `MonsterFullData expected 56, got 61`
   - `MonsterDropData expected 142, got 157`
   - `boss_dimensional_* invalid drop context DIMENSIONAL`
3. `DataSetManifestData.csv`:
   - Row for `DataSetManifestData` declares `160,EXACT`, but adding `DungeonDimensionalBossPoolData` increased total rows to 161.
4. `MonsterFullData.csv` vs `DungeonContentRepositoryParseLogic.DecodeRequiredJson`:
   - `DecodeRequiredJson` directly executes `_HttpService:JSONDecode(raw)` without `pcall` protection.
   - `_HttpService:JSONDecode` in MSW Lua runtime fails with `LEA-3001 JsonToLuaTable.UnknownType` on certain JSON structures or empty arrays/objects or boolean types.

## 4. Key Files to Inspect via DevSpace
- `RootDesk/MyDesk/Exploration/Catalog/DungeonContentRepositoryParseLogic.mlua`
- `RootDesk/MyDesk/Exploration/Catalog/DungeonContentRepositoryLoaderLogic.mlua`
- `RootDesk/MyDesk/Data/Catalogs/MonsterFullData.csv`
- `RootDesk/MyDesk/Data/Catalogs/MonsterDropData.csv`
- `RootDesk/MyDesk/Data/Catalogs/DataSetManifestData.csv`
- `RootDesk/MyDesk/Data/Catalogs/LocaleAdventureData.csv`
- `RootDesk/MyDesk/Shared/Catalog/ContentValidatorLogic.mlua`
- `RootDesk/MyDesk/Exploration/Domain/ExplorationCombatDefeatDomainLogic.mlua`
- `RootDesk/MyDesk/Exploration/Domain/ManualExplorationEncounterDomainLogic.mlua`
- `RootDesk/MyDesk/Exploration/Auto/Domain/AutoExplorationEncounterLogic.mlua`
- `RootDesk/MyDesk/Exploration/Domain/ManualExplorationSimulationDomainLogic.mlua`
- `Docs/GDD_Appendices/06_Auto_Exploration_AI.md`
- `Docs/GDD_Appendices/10_Dungeon_Exploration_Details.md`

## 5. Review Requirements
1. **Root Cause Analysis**:
   - Exactly why `_HttpService:JSONDecode` threw `JsonToLuaTable.UnknownType` in `DungeonContentRepositoryParseLogic.DecodeRequiredJson`.
   - Exactly why `DATASET_MANIFEST_SELF_CARDINALITY_INVALID` was triggered.
   - Any other latent schema / audit / dataset / runtime breaks in the recent commits.
2. **Review Assessment of Recent Commits**:
   - Assess commit `b078d542` (Dimensional Boss): architecture, dataset consistency, drop table context, runtime FSM/events.
   - Assess commit `87a6552d` & working tree changes (Rival symmetry & AI): defeat symmetry, order-independent proxy, goal AI integration.
3. **Actionable Remediation Plan**:
   - Provide concrete file-by-file modifications, code diffs, and dataset fixes so the local agent can execute them immediately.
