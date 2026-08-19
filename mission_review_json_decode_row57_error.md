# Mission: Fix DE-DATA JSON_DECODE_FAILED row=57 column=elementDefenseJson (boss_dimensional_forest)

## 1. Goal
Review the scene startup failure logs and provide an exact, robust fix for `JSON_DECODE_FAILED` at row 57 (`boss_dimensional_forest`) in `DungeonContentRepositoryParseLogic.DecodeRequiredJson` / `MonsterFullData.csv`.

## 2. Observed Error Logs and Stack Trace
```text
[17:48:14] [SERVER] DE-DATA JSON_DECODE_FAILED row=57 column=elementDefenseJson error=<MESSAGE>[DISPLAY]<MODIssueFormat>LEA&Default&3001&0</MODIssueFormat><MODIssueArg>JsonToLuaTable.UnknownType</MODIssueArg></MESSAGE>
DungeonContentRepositoryParseLogic.DecodeRequiredJson (at MyDesk/DungeonContentRepositoryParseLogic:79)
DungeonContentRepositoryLoaderLogic.BuildMonsterCatalog (at MyDesk/DungeonContentRepositoryLoaderLogic:373)
DungeonContentRepositoryLoaderLogic.BuildDungeonContentCatalogs (at MyDesk/DungeonContentRepositoryLoaderLogic:583)
DungeonContentRepositoryLoaderLogic.BuildDungeonContent (at MyDesk/DungeonContentRepositoryLoaderLogic:660)
DungeonContentRepositoryLogic.LoadDungeonContent (at MyDesk/DungeonContentRepositoryLogic:114)
DungeonCatalogLoaderLogic.SupportLoadDungeonCatalogDatasets (at MyDesk/DungeonCatalogLoaderLogic:55)
DungeonCatalogLoaderLogic.BuildCatalog (at MyDesk/DungeonCatalogLoaderLogic:14)
DungeonCatalogLogic.LoadAndValidate (at MyDesk/DungeonCatalogLogic:127)
DungeonCatalogLogic.ReloadAndValidate (at MyDesk/DungeonCatalogLogic:115)
DungeonCatalogLogic.OnBeginPlay (at MyDesk/DungeonCatalogLogic:50)

[17:48:14] [SERVER] DE-DATA MONSTER_ROW_INVALID row=57 id=boss_dimensional_forest
DungeonContentRepositoryLoaderLogic.BuildMonsterCatalog (at MyDesk/DungeonContentRepositoryLoaderLogic:388)
DungeonContentRepositoryLoaderLogic.BuildDungeonContentCatalogs (at MyDesk/DungeonContentRepositoryLoaderLogic:583)
DungeonContentRepositoryLoaderLogic.BuildDungeonContent (at MyDesk/DungeonContentRepositoryLoaderLogic:660)
DungeonContentRepositoryLogic.LoadDungeonContent (at MyDesk/DungeonContentRepositoryLogic:114)
...
[17:48:14] [SERVER] DE-ARCH PROJECT_READINESS_INVALID code=MASTER_REPOSITORY_INVALID
```

## 3. Findings & Evidence
1. **`MonsterFullData.csv`**:
   - In row 58 (`boss_dimensional_forest`), column 14 (`elementDefenseJson`) is written as `"\"{}\""` (quoted `"{}"` in CSV), whereas all other rows with empty defense (e.g. `mon_slime`, `mon_orange_mushroom`, `mon_curse_eye`, `boss_mix_golem`) have unquoted `{}`.
   - When MSW UserDataSet reads CSV cells with quotes `"{}"`, `dataHandle:GetCell(row, column)` returns `"{}"` (with double quotes) or string token.
2. **`DungeonContentRepositoryParseLogic.mlua`**:
   - `DecodeRequiredJson` currently checks `normalized == "[]" or normalized == "{}"`.
   - If `normalized` contains surrounding quotes like `"{}"` or `""` or unescaped tokens, `_HttpService:JSONDecode` receives `"\"{}\""`, which decodes to a string rather than a Lua table, triggering `JsonToLuaTable.UnknownType` in MSW C++ engine.
3. Check all other catalogs (e.g., `MonsterFullData.csv`, `EventChoiceData.csv`, etc.) for similar quoted empty JSON tokens or malformed strings.

## 4. Key Files to Inspect
- `RootDesk/MyDesk/Exploration/Catalog/DungeonContentRepositoryParseLogic.mlua`
- `RootDesk/MyDesk/Data/Catalogs/MonsterFullData.csv`
- `RootDesk/MyDesk/Exploration/Catalog/DungeonContentRepositoryLoaderLogic.mlua`

## 5. Review Output Contract
1. Detail the exact root cause of why `elementDefenseJson` at row 57 failed `DecodeRequiredJson`.
2. Review the data in `MonsterFullData.csv` and any other CSV catalogs for consistency.
3. Provide concrete code diffs for `DungeonContentRepositoryParseLogic.mlua` and CSV data updates for `MonsterFullData.csv` so the local agent can execute them immediately.
