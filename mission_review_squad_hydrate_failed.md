# Mission: Review & Fix SquadDataComponent Hydrate Failed (PAYLOAD_INVALID) Error

## 1. Original User Request & Error Log
> "이런 에러가 뜨면서 씬 시작이 안돼 gpt 검토모드로 검토하고 상세한 수정방안 달라고해 답변오면 그대로 수정해"

```text
[20:06:23] [SERVER] DE-PERSIST PAYLOAD_INVALID key=Squads component=script.SquadDataComponent schema=1
PersistenceDomainRegistryLogic.HydrateLogical (at MyDesk/PersistenceDomainRegistryLogic:298)
PlayerDBManagerComponent.LoadAndBootstrap (at MyDesk/PlayerDBManagerComponent:241)
PlayerDBManagerComponent.OnBeginPlay (at MyDesk/PlayerDBManagerComponent:44)

[20:06:23] [SERVER] DE-PH3 LOAD_FAILED reason=HYDRATE_FAILED attempt=1 saveCalls=0
PlayerDBManagerComponent.FailLoad (at MyDesk/PlayerDBManagerComponent:708)
PlayerDBManagerComponent.LoadAndBootstrap (at MyDesk/PlayerDBManagerComponent:242)
PlayerDBManagerComponent.OnBeginPlay (at MyDesk/PlayerDBManagerComponent:44)

[20:06:23] [SERVER] DE-PH3 LOAD_TERMINAL reason=HYDRATE_FAILED
PlayerDBManagerComponent.HandleTerminalLoadFailure (at MyDesk/PlayerDBManagerComponent:735)
PlayerDBManagerComponent.FailLoad (at MyDesk/PlayerDBManagerComponent:728)
PlayerDBManagerComponent.LoadAndBootstrap (at MyDesk/PlayerDBManagerComponent:242)
PlayerDBManagerComponent.OnBeginPlay (at MyDesk/PlayerDBManagerComponent:44)
```

---

## 2. Context & Root Cause Analysis

### A. Lifecycle Sequence in Persistence Loading
1. `PlayerDBManagerComponent:LoadAndBootstrap` loads raw storage JSON for each domain.
2. `PersistenceDomainRegistryLogic:HydrateLogical` iterates over domain descriptors:
   - Sets `component:Hydrate(logicalJson)`.
   - **Immediately executes `component:ValidatePayload()`** before any migration step!
   - If `component:ValidatePayload()` returns `false`, `HydrateLogical` logs `DE-PERSIST PAYLOAD_INVALID` and fails with `HYDRATE_FAILED`.
3. Only AFTER `HydrateLogical` succeeds does `PlayerDBManagerComponent` invoke `component:MigrateToCurrent()`.

### B. Why `SquadDataComponent:ValidatePayload()` Failed on Existing Saves
1. **Regular Squad Count Mismatch**:
   - In `SquadRuleData.csv`, `REGULAR_SQUAD_COUNT` was changed from `3` to `1`.
   - In `SquadDataComponent.mlua:ValidatePayload()`:
     ```lua
     local squadCount = _SquadRuleCatalogLogic:GetInteger("REGULAR_SQUAD_COUNT")
     if ... or type(data.squads) ~= "table" or #data.squads ~= squadCount then
         return false
     end
     ```
   - Existing players have saved data in DataStorage where `#data.squads == 3` (or anything > 1).
   - Because `ValidatePayload` runs *before* `MigrateToCurrent`, checking `#data.squads ~= squadCount` fails immediately for all existing player saves!
2. **Missing `LEAGUE` Special Formation Record in Existing Saves**:
   - In `SquadDataComponent.mlua:ValidatePayload()`:
     ```lua
     local special = data.specialFormations
     return type(special) == "table" and special.schemaVersion == 2
         and self:ValidateSpecialFormation(special, "RAID")
         and self:ValidateSpecialFormation(special, "LEAGUE")
         and self:ValidateSpecialFormation(special, "CHAMPIONS_A")
         and self:ValidateSpecialFormation(special, "CHAMPIONS_B")
     ```
   - Existing saves only contain `RAID`, `CHAMPIONS_A`, `CHAMPIONS_B` in `specialFormations`.
   - `special.LEAGUE` is `nil` in raw storage until `MigrateToCurrent()` -> `_SpecialFormationRulesLogic:EnsureSchema` creates it.
   - Therefore, `ValidateSpecialFormation(special, "LEAGUE")` fails on raw hydrate!

---

## 3. Files Involved

1. `RootDesk/MyDesk/Squad/SquadDataComponent.mlua`
2. `RootDesk/MyDesk/Squad/Policy/SpecialFormationRulesLogic.mlua`
3. `RootDesk/MyDesk/Squad/Catalog/SquadRuleCatalogLogic.mlua`
4. `RootDesk/MyDesk/Shared/Persistence/PersistenceDomainRegistryLogic.mlua`
5. `RootDesk/MyDesk/Shared/Persistence/PlayerDBManagerComponent.mlua`

---

## 4. Expected Output from Review Mode

Please provide an adversarial review and detailed remediation plan covering:
1. **Validation vs Migration Invariant**:
   - How `ValidatePayload` should safely validate pre-migration raw payloads (allowing `#data.squads >= 1` up to max squad limit, and optional/tolerated missing special formations before `MigrateToCurrent()` fills them).
   - How `MigrateToCurrent` guarantees post-migration structural integrity (strictly 1 regular squad, `activeSquadId` repaired, and all special formations including `LEAGUE` populated).
2. **Exact code changes**:
   - Specific patch for `SquadDataComponent.mlua` (and any related policy logic) to ensure both existing 3-squad saves and fresh accounts hydrate and migrate cleanly without `PAYLOAD_INVALID`.
