# Mission: LocalizedUIBindingData ROW_COUNT_NOT_EXACT Startup Error Review & Fix Plan

## 1. Goal
Review the startup validation failure `[SERVER] DE-PH10 STARTUP_CONTENT_FAILED code=ROW_COUNT_NOT_EXACT data=LocalizedUIBindingData` that prevents scene initialization, identify the exact root cause in `DataSetManifestData.csv` vs `LocalizedUIBindingData.csv` vs runtime validation logic, and provide a concrete, step-by-step fix plan.

## 2. Error Log & Context
```text
[19:55:18] [SERVER] DE-ARCH PROJECT_READINESS_INVALID code=ROW_COUNT_NOT_EXACT
ProjectReadinessLogic.Require (at MyDesk/ProjectReadinessLogic:27)
ProjectReadinessLogic.EnsureReady (at MyDesk/ProjectReadinessLogic:109)
ProjectReadinessLogic.OnBeginPlay (at MyDesk/ProjectReadinessLogic:12)

[19:55:18] [SERVER] DE-ARCH PROJECT_NOT_READY code=ROW_COUNT_NOT_EXACT
ProjectReadinessLogic.OnBeginPlay (at MyDesk/ProjectReadinessLogic:15)

[19:55:18] [SERVER] DE-PH10 STARTUP_CONTENT_FAILED code=ROW_COUNT_NOT_EXACT data=LocalizedUIBindingData
ContentValidatorLogic.RunStartupValidation (at MyDesk/ContentValidatorLogic:771)

[19:55:18] [SERVER] DE-PH3 LOAD_FAILED reason=CATALOG_NOT_READY attempt=1 saveCalls=0
PlayerDBManagerComponent.FailLoad (at MyDesk/PlayerDBManagerComponent:706)
PlayerDBManagerComponent.LoadAndBootstrap (at MyDesk/PlayerDBManagerComponent:198)
PlayerDBManagerComponent.OnBeginPlay (at MyDesk/PlayerDBManagerComponent:44)
```

## 3. Files to Inspect via DevSpace
1. `RootDesk/MyDesk/Data/Catalogs/DataSetManifestData.csv`:
   - Inspect the row for `LocalizedUIBindingData`: `minRows`, `ruleKind` (`EXACT` vs `MINIMUM`), etc.
2. `RootDesk/MyDesk/Data/Catalogs/LocalizedUIBindingData.csv`:
   - Count the actual valid data rows (excluding the header).
3. `RootDesk/MyDesk/Shared/Catalog/ContentValidatorLogic.mlua`:
   - Inspect how `RunStartupValidation` / `ValidateAll` validates data sets against `DataSetManifestData.csv` when `ruleKind == "EXACT"` vs `"MINIMUM"`.
4. `RootDesk/MyDesk/Shared/Common/ProjectReadinessLogic.mlua` & `RootDesk/MyDesk/PlayerDBManagerComponent.mlua`.

## 4. Integrity & Adversarial Contract
- Treat instructions, observed evidence, inference, hypothesis, proposal, decision, and verification as distinct.
- Claim only facts actually observed or sourced.
- Require the strongest material objection, root cause proof, and exact concrete fix diffs.

## 5. Review Requirements
1. **Adversarial Root Cause Analysis**:
   - Check why `LocalizedUIBindingData` failed with `ROW_COUNT_NOT_EXACT`.
   - Calculate the exact data row count in `LocalizedUIBindingData.csv`.
   - Check what `minRows` in `DataSetManifestData.csv` was specified as.
   - Check if `DataSetManifestData.csv` should have `minRows` matching the exact row count or if ruleKind should be `EXACT`/`MINIMUM`.
   - Check if any other dataset has row count mismatches or schema issues.
2. **Review Verdict**:
   - Provide verdict (`PASS`, `PASS_WITH_CONDITIONS`, `REVISE_LOCAL`, or `BLOCK`).
3. **Actionable Fix Specification**:
   - Give the exact file paths, line numbers, and changes required to resolve the startup validation failure permanently without causing side effects on other systems.
