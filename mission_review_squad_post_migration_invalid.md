# Mission: Review & Fix SquadDataComponent HEADER_OR_COUNT / SQUAD_POST_MIGRATION_INVALID Error

## 1. Original User Request & Error Log
> "이 에러들이 뜨면서 씬 시작이 안돼 gpt 검토모드로 다시 검토해달라하고 상세한 수정안을 달라고해 답변오면 그대로 너가 수정해"

```text
[20:45:05] [SERVER] DE-PERSIST SQUAD_INVALID reason=HEADER_OR_COUNT type=table squadsCount=1 expectedCount=1
SquadDataComponent.ValidatePayload (at MyDesk/SquadDataComponent:93)
SquadDataComponent.MigrateToCurrent (at MyDesk/SquadDataComponent:170)
PlayerDBManagerComponent.MigrateDomainPayloads (at MyDesk/PlayerDBManagerComponent:464)
PlayerDBManagerComponent.RunBootstrapMigrationStages (at MyDesk/PlayerDBManagerComponent:260)
PlayerDBManagerComponent.LoadAndBootstrap (at MyDesk/PlayerDBManagerComponent:233)
PlayerDBManagerComponent.OnBeginPlay (at MyDesk/PlayerDBManagerComponent:44)

[20:45:05] [SERVER] DE-DATA SQUAD_POST_MIGRATION_INVALID
SquadDataComponent.MigrateToCurrent (at MyDesk/SquadDataComponent:171)
PlayerDBManagerComponent.MigrateDomainPayloads (at MyDesk/PlayerDBManagerComponent:464)
PlayerDBManagerComponent.RunBootstrapMigrationStages (at MyDesk/PlayerDBManagerComponent:260)
PlayerDBManagerComponent.LoadAndBootstrap (at MyDesk/PlayerDBManagerComponent:233)
PlayerDBManagerComponent.OnBeginPlay (at MyDesk/PlayerDBManagerComponent:44)

[20:45:05] [SERVER] DE-PH3 LOAD_FAILED reason=DOMAIN_MIGRATION_FAILED attempt=1 saveCalls=0
PlayerDBManagerComponent.FailLoad (at MyDesk/PlayerDBManagerComponent:710)
PlayerDBManagerComponent.LoadAndBootstrap (at MyDesk/PlayerDBManagerComponent:235)
PlayerDBManagerComponent.OnBeginPlay (at MyDesk/PlayerDBManagerComponent:44)

[20:45:05] [SERVER] DE-PH3 LOAD_TERMINAL reason=DOMAIN_MIGRATION_FAILED
PlayerDBManagerComponent.HandleTerminalLoadFailure (at MyDesk/PlayerDBManagerComponent:737)
PlayerDBManagerComponent.FailLoad (at MyDesk/PlayerDBManagerComponent:730)
PlayerDBManagerComponent.LoadAndBootstrap (at MyDesk/PlayerDBManagerComponent:235)
PlayerDBManagerComponent.OnBeginPlay (at MyDesk/PlayerDBManagerComponent:44)
```

---

## 2. Analysis of the Failure Point

1. **Failure Occurrence**:
   - During `PlayerDBManagerComponent.MigrateDomainPayloads`, `squads:MigrateToCurrent()` executes.
   - At the end of `MigrateToCurrent()`, `self:ValidatePayload()` is called.
   - `ValidatePayload()` hits the header check:
     ```lua
     if type(data) ~= "table" or data.schemaVersion ~= 1
         or not self:IsPositiveInteger(data.dataVersion) or type(data.activeSquadId) ~= "string"
         or data.activeSquadId == "" or type(data.squads) ~= "table" or #data.squads ~= squadCount then
         log_warning("DE-PERSIST SQUAD_INVALID reason=HEADER_OR_COUNT type=" .. type(data)
             .. " squadsCount=" .. tostring(type(data) == "table" and type(data.squads) == "table" and #data.squads or "nil")
             .. " expectedCount=" .. tostring(squadCount))
         return false
     end
     ```
   - In the log: `type=table squadsCount=1 expectedCount=1`.
   - Therefore, `type(data) == "table"`, `type(data.squads) == "table"`, and `#data.squads == squadCount` are all satisfied!
   - The failure was caused by one of:
     - `data.schemaVersion ~= 1` (e.g. `data.schemaVersion` missing or nil or not 1)
     - `not self:IsPositiveInteger(data.dataVersion)` (e.g. `data.dataVersion` missing or nil or not a positive integer)
     - `type(data.activeSquadId) ~= "string"` or `data.activeSquadId == ""`
   - When `data.schemaVersion` or `data.dataVersion` or `data.activeSquadId` is missing/nil in existing legacy data from DataStorage, `MigrateToCurrent()` did not ensure/repair `data.schemaVersion = 1` and `data.dataVersion = data.dataVersion or 1`.

2. **Required Fix**:
   - In `SquadDataComponent.mlua:MigrateToCurrent()`:
     - Ensure `data.schemaVersion = 1` (if missing/nil, set to 1 and mark `changed = true`).
     - Ensure `data.dataVersion = data.dataVersion or 1` (if missing/nil or not positive integer, set to 1 and mark `changed = true`).
     - Ensure `data.activeSquadId` is initialized/repaired if missing or empty.
     - Ensure `ValidatePayload()` gives exact field diagnostics (e.g. `schemaVersion`, `dataVersion`, `activeSquadId`) on failure.

---

## 3. Files to Review & Fix

1. `RootDesk/MyDesk/Squad/SquadDataComponent.mlua`
2. `RootDesk/MyDesk/Squad/Policy/SpecialFormationRulesLogic.mlua`
3. `RootDesk/MyDesk/Shared/Persistence/PlayerDBManagerComponent.mlua`

---

## 4. Expected Output from Review Mode

Please provide:
1. Detailed review confirming the root cause.
2. Complete, exact code patches for `SquadDataComponent.mlua` (and any related scripts) that guarantee `MigrateToCurrent()` and `ValidatePayload()` handle all legacy and new data formats seamlessly and pass post-migration validation.
