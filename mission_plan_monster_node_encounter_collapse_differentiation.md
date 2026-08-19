# Mission: Plan Implementation for Normal vs Collapse Monster Node Encounter Formations

## 1. Goal
Design a clean, robust, and implementation-ready plan to configure monster encounter pack sizes and species diversity depending on whether the dungeon is in its normal state or in a sudden collapse state (`collapseActive`).

## 2. Requirement Specification (User's Exact Design Intent)
1. **평상시 (Normal State / Non-Collapse, `collapseActive == false`)**:
   - **일반 몬스터 노드 (NORMAL / MONSTER)**:
     - 몬스터 수: **3~4마리** (랜덤 3 또는 4)
     - 종류 구성: **동일한 종류(단일 종)** 1종류가 3~4마리 등장 (예: 슬라임 3마리 또는 주황버섯 4마리)
   - **엘리트 몬스터 노드 (ELITE)**:
     - 몬스터 수: **총 3마리**
     - 종류 구성: **엘리트 몬스터 1마리 + 일반 몬스터 2마리** (미니언 2마리)

2. **던전 붕괴 시 (Dungeon Collapse State, `collapseActive == true`)**:
   - **일반 몬스터 노드 (NORMAL / MONSTER)**:
     - 몬스터 수: **5마리**
     - 종류 구성: **랜덤한 종류(혼합 종)** 5마리 (각 슬롯별 독립 가중치 추첨)
   - **엘리트 몬스터 노드 (ELITE)**:
     - 몬스터 수: **총 5마리**
     - 종류 구성: **엘리트 몬스터 1마리 + 일반 몬스터 4마리** (미니언 4마리)

## 3. Current Codebase State & Root Cause Analysis
1. In commit `b078d542`, `CombatRuntimeRuleData.csv` lines 60-63 were changed to hardcoded 4 and 5:
   - `DUNGEON_ELITE_MINION_COUNT_MIN: 1 -> 4`, `DUNGEON_ELITE_MINION_COUNT_MAX: 2 -> 4`
   - `DUNGEON_NORMAL_MONSTER_COUNT_MIN: 3 -> 5`, `DUNGEON_NORMAL_MONSTER_COUNT_MAX: 4 -> 5`
2. `DungeonCombatCatalogLogic.mlua` -> `SelectDungeonEncounterMonsters`:
   - Normal monster loop (`index = 1, normalCount`) currently uses `slotSeed = seed + index * 41 + (index - 1) * 19` which picks a different random species for every slot, producing mixed packs in all cases.
   - `BuildDungeonCombatEncounter` signature: `(string dungeonId, string encounterKind, integer seed, integer gradeOrder, string themeId, string explicitMonsterId)` does not currently accept or evaluate `collapseActive`.
3. Call sites in exploration:
   - `PlayerRunStateSupportLogic.mlua:781`: `BuildDungeonCombatEncounter(...)`
   - `AutoExplorationCombatLogic.mlua:125`: `BuildDungeonCombatEncounter(...)`

## 4. Key Files to Inspect
- `RootDesk/MyDesk/Combat/Catalog/DungeonCombatCatalogLogic.mlua`
- `RootDesk/MyDesk/Data/Catalogs/CombatRuntimeRuleData.csv`
- `RootDesk/MyDesk/Exploration/State/PlayerRunStateSupportLogic.mlua`
- `RootDesk/MyDesk/Exploration/Auto/Domain/AutoExplorationCombatLogic.mlua`
- `RootDesk/MyDesk/Shared/Compat/MasterDataRepositoryLogic.mlua`
- `Docs/GDD_Appendices/10_Dungeon_Exploration_Details.md`

## 5. Plan Output Requirements (Plan Mode)
1. Propose clean architectural approach for `BuildDungeonCombatEncounter` signature / parameterization (e.g. extending signature with `boolean collapseActive` or options, respecting project typing conventions).
2. Detail the exact rule keys and values for `CombatRuntimeRuleData.csv` (normal min/max vs collapse min/max, same-species vs mixed-species rules).
3. Detail the deterministic pack generation algorithm in `SelectDungeonEncounterMonsters`:
   - Non-collapse normal node: pick 1 species from `normalPool`, duplicate into 3~4 units.
   - Non-collapse elite node: 1 elite + 2 normal minions.
   - Collapse normal node: 5 independent picks from `normalPool`.
   - Collapse elite node: 1 elite + 4 normal minions.
4. Call-site update plan across manual and auto exploration run states.
5. Verification & regression testing plan.
