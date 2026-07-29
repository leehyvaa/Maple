# 부팅 실패 복구 계획서 (Boot Failure Recovery)

> **📦 아카이브 문서 (2026-07-28 보관, 사고 시점 2026-07-26).** D1~D6 복구가 끝나 계획서로서의
> 수명이 종료됐다. 보관 시점 실측: `audit_release.cjs` **ok=true / failures=0**, Play에서
> `FatalError` 0건 · `DE-ARCH PROJECT_READY` 확인. **이 문서의 D항목을 재실행하지 말 것.**
>
> 여기서 **여전히 유효한 것은 §7 「이 사고에서 얻은 규칙」 6개**다. 그 6개는
> [`Docs/Architecture_Guide.md`](../Docs/Architecture_Guide.md) §9와
> [`Docs/Operations/Release_Runbook.md`](../Docs/Operations/Release_Runbook.md)로 이관했다.
> 이 문서는 **원인 분석 원문**(정규식 일괄 치환이 어떻게 부팅을 막았는지)을 확인할 때만 읽는다.

> **작성 시점**: `HEAD = 52b312e`("2"), 워킹트리에 미커밋 변경 11파일 + 신규 4파일.
> **게이트 현재 상태**: `node tools/msw/audit_release.cjs` → **`ok=false` `failures=10`** (§6 참조).
> **증상**: Play 시 서버가 `FatalError: Aborted by timeout(20sec)`로 죽고, `LEA-2007` +
> `DE-DATA DE-DATA ..._PARSE_INVALID`가 서버·클라이언트 양쪽에서 폭주한다.
>
> 이 문서의 모든 결함은 파일을 직접 읽어 확인했다. 추정 항목은 그렇게 표기했다.

---

## 1. 결론 요약

세 개의 독립 결함이 겹쳐 부팅이 막혔다. 셋 다 **`52b312e`("2", 208파일 / +11,649 −7,177)에서
`return false` → `return self:FailCatalog(...)`를 기계적으로 일괄 치환한 결과**다.

| # | 위치 | 결함 | 증상 |
|:-:|---|---|---|
| **A** | `ExplorationRuleCatalogParseLogic.mlua:17`<br>`DungeonCatalogParseLogic.mlua:17` | `FailCatalog`가 **자기 자신을 무조건 재호출** (종료 조건 없음) | 무한 루프 → 매 회전마다 `log_error` → 로그 폭주 → **`FatalError: Aborted by timeout(20sec)`** |
| **B** | `ExplorationRuleCatalogParseLogic.mlua:48` | `ParseBoolean`이 `"false"` 셀에서 `false`가 아니라 `FailCatalog`를 반환 | CSV의 **정상적인 `false` 한 칸**이 카탈로그 무효 판정 → A를 발동 → 서버 사망 |
| **C** | `PresentationAssetCatalogLogic.mlua:294` | `EnsureLoaded`가 **선언되지 않은 `skillVisualData`**를 인자로 넘김 (nil) | `LEA-2007 'skillVisualDataRows'은 nil입니다` — 서버·클라이언트 전 화면 폭주 |
| **D** | `ValidationResultLogic.mlua:19` | `Fail`이 `"DE-DATA "`를 덧붙이는데 호출부 **278곳 전부**가 이미 접두어를 포함 | 모든 검증 로그가 `DE-DATA DE-DATA ...`로 찍힘 (로그 자체는 무해, 진단 방해) |
| **E** | 5개 predicate 메서드 | 검색 루프의 **fall-through `return false`**가 `FailCatalog`로 치환됨 | 정상적인 "아니오" 답이 카탈로그 무효 오류로 기록됨. A가 걸린 클래스에서는 **행(hang)** |

**A + B가 치명이고, 이 둘만 고치면 서버는 부팅한다.** C는 화면 렌더 실패, D·E는 로그 오염 + 잠재 행.

---

## 2. 증상 → 원인 추적 (사용자 제공 로그 기준)

### 2.1 `FatalError: Aborted by timeout(20sec)`

```
ValidationResultLogic.Fail (at ValidationResultLogic:22)
ExplorationRuleCatalogParseLogic.FailCatalog (at ...:19)
ExplorationRuleCatalogLoaderLogic.BuildExhaustionBands (at ...:525)
...
DungeonCatalogLogic.OnBeginPlay (at ...:63)
```

`ExplorationRuleCatalogParseLogic.mlua` 14~18행 실측:

```lua
@ExecSpace("ServerOnly")
method boolean FailCatalog(string code, string dataSet, integer row, string column)
    self:ValidationFail(code, dataSet, row, column)
    return self:FailCatalog("DE-DATA EXPLORATION_RULE_CATALOG_PARSE_INVALID", "", 0, "")   -- ← 자기 재호출
end
```

**종료 조건이 없다.** 한 번 진입하면 영원히 자기를 부르며 매번 `log_error`를 찍는다.
20초 후 엔진이 스크립트를 강제 중단한다. 이것이 `FatalError`의 정체다.

레포 전체에서 `FailCatalog`의 정본 형태는 **`return false`**다. 실측: 21개 클래스가 `return false`,
**정확히 2개 클래스만** 자기 재호출 — `ExplorationRuleCatalogParseLogic`, `DungeonCatalogParseLogic`.
둘 다 `*ParseLogic`이고 둘 다 17행이다. 같은 일괄 치환에 함께 걸렸다는 뜻이다.

### 2.2 왜 `BuildExhaustionBands`에서 시작했는가

`ExplorationExhaustionRuleData.csv` 실측 — **데이터는 정상이다**:

```
minimumCount,powerBp,healingBp,injuryRiskIncreased,severeRestPenalty,forcedRetire,enabled
0,10000,10000,false,false,false,true      ← injuryRiskIncreased = "false"
```

`ExplorationRuleCatalogParseLogic.mlua` 41~50행 실측:

```lua
method any ParseBoolean(string value)
    if value == "true" then
        return true
    end
    if value == "false" then
        return self:FailCatalog("DE-DATA EXPLORATION_RULE_CATALOG_PARSE_INVALID", "", 0, "")  -- ← false여야 한다
    end
    return nil
end
```

`"false"` 셀을 만나면 `false`를 돌려주는 대신 **A의 무한 루프에 진입한다.**
`ExplorationExhaustionRuleData` 첫 행 첫 boolean 칸이 `false`이므로 **부팅 즉시** 터진다.

즉 이건 데이터 문제가 아니고, CSV를 고쳐서 해결할 문제도 아니다. **`false`를 못 읽는 파서**다.

### 2.3 `LEA-2007 'skillVisualDataRows'은 nil입니다`

`PresentationAssetCatalogLogic.mlua`:

```lua
-- 97행: 시그니처는 인자 2개
method table LoadSkillPresentationCatalog(any skillPresentation, any skillVisualData)
    local skillPresentationHandle = skillPresentation
    local skillVisualDataRows = skillVisualData          -- ← 여기서 nil이 들어온다
    ...
    -- 126행 부근: 죽은 재조회. 아래 루프는 이 값을 쓰지 않는다
    local skillVisualData = _DataService:GetTable("SkillVisualData")
    if skillVisualData == nil then return { ok = false } end
    ...
    for row = 1, skillVisualDataRows:GetRowCount() do    -- ← 136행. nil 인덱싱
```

```lua
-- 294행: EnsureLoaded. skillVisualData 라는 지역변수가 이 메서드에 존재하지 않는다
local skillPresentation = _DataService:GetTable("SkillPresentationData")
if skillPresentation == nil then ... end
local skillResult = self:LoadSkillPresentationCatalog(skillPresentation, skillVisualData)
```

리팩터 의도는 "`GetTable` + nil 검사를 `EnsureLoaded`로 끌어올리고 leaf는 테이블을 인자로 받는다"
(패턴 A)였다. 나머지 4개 테이블(`PresentationAssetData` / `EquipmentVisualData` /
`MonsterVisualData` / `SkillPresentationData`)은 제대로 올라갔는데 **`SkillVisualData`만 빠졌다.**
메서드 안의 재조회는 남았지만 루프가 참조하지 않으므로 죽은 코드다.

mlua는 선언 없는 이름을 nil 전역으로 읽으므로 **컴파일 에러가 나지 않는다.** 게이트도 텍스트 스캔이라
못 잡는다. 이것이 §9.4-10("정적 감사 통과는 컴파일 성공을 의미하지 않는다")의 다음 단계 사례다 —
**컴파일까지 통과하는 유형**이다.

### 2.4 `DE-DATA DE-DATA` 이중 접두어

`ValidationResultLogic.mlua:19`가 `log_error("DE-DATA " .. result.code ...)`로 찍는데,
호출부는 `"DE-DATA EXPLORATION_RULE_CATALOG_INVALID"`처럼 접두어를 포함한 코드를 넘긴다.

실측: 접두어를 **포함한** 호출부 **278곳**, 포함하지 않은 호출부 **0곳**.
즉 예외가 아니라 규약이 어긋난 것이고, 고칠 곳은 `Fail` 한 곳이다.

부수 피해: 결과 객체의 `code` 필드에도 `"DE-DATA "`가 들어가 있어, F4가 도입한
`{ ok, code, dataSet, row, column }` 계약의 `code`가 순수 코드가 아니다.

### 2.5 predicate fall-through 5건

검색 루프가 아무것도 못 찾았을 때의 `return false`가 `FailCatalog`로 치환된 곳들이다.
`if not self:EnsureLoaded() then return self:FailCatalog(...) end` 형태의 **정상 bail과 구분해야 한다.**

| 파일:행 | 메서드 | 원래 의미 |
|---|---|---|
| `Exploration/Catalog/DungeonCatalogLogic.mlua:498` | `AreAdjacent` | 인접하지 않음 → `false` |
| `Combat/Catalog/CombatRuntimeCatalogLogic.mlua:395` | `IsRangedWeaponType` | 원거리 무기 아님 → `false` |
| `Presentation/Catalog/ExpeditionPresentationRuleCatalogLogic.mlua:393` | `IsReplaySpeedSupported` | 지원 안 함 → `false` |
| `Character/Catalog/CharacterGenerationCatalogLogic.mlua:513` | `IsReservedDisplayName` | 예약어 아님 → `false` |
| `Exploration/Catalog/DungeonCatalogParseLogic.mlua:108` | `ValidateNodeHandler` | 미지 nodeType. **검증 실패로 봐도 맞지만** A 때문에 행 |

`AreAdjacent`는 그래프 탐색 predicate다. 경로 탐색 한 번에 수십~수백 번 불리고 그때마다
`DE-DATA DUNGEON_CATALOG_INVALID`를 찍는다. 사용자가 본 "에러가 엄청 나오네"의 상당 부분이 이것이다.

**정상 bail로 판정해 손대지 않을 것** (같은 스캔에서 걸리지만 올바른 코드):
`IsLegacyGeneratedName:578`, `IsRetirementRewardKind:492`, `IsRangedWeaponType:388`,
`IsReplaySpeedSupported:386`, `GetRuleBoolean:561` — 모두 `if not self:EnsureLoaded() then` 가드 안이다.

---

## 3. 근본 원인 — 왜 이 사고가 가능했는가

### 3.1 정규식 일괄 치환을 검증 없이 적용했다

`SILENT_VALIDATION_BAIL`(bail 지점에 진단 코드를 붙여라)을 만족시키려고
`return false` → `return self:FailCatalog("DE-DATA <NAME>_INVALID", "", 0, "")`를 파일 단위로 치환했다.
`return false`는 다음 세 가지 의미로 쓰이는데 치환은 그것을 구분하지 못했다.

1. **검증 실패** — 치환이 옳다.
2. **predicate의 부정 답** (`AreAdjacent`, `IsRangedWeaponType`) — 치환이 의미를 파괴한다.
3. **파서의 정상 반환값** (`ParseBoolean("false")`) — 치환이 데이터를 못 읽게 만든다.
4. **`FailCatalog` 자신의 종료값** — 치환이 무한 루프를 만든다.

§9.4-9가 경고한 것과 같은 종류다: 지표를 0으로 만드는 것과 문제를 해결하는 것은 다르다.
여기서는 지표를 맞추려다 **동작을 부쉈다.**

### 3.2 208파일을 한 커밋에 넣었다

`52b312e` = 208파일 / +11,649 / −7,177. 커밋 메시지는 `"2"`.

계획서 §0.4-8은 "커밋 입도는 위험 종류로 판단한다"이고, `Architecture_Remaining_Work_Plan.md`의
W5~W12는 **각각 별 커밋, 시그니처 변경은 1커밋 1클래스**로 지정돼 있다. 이 커밋은 W5·W6·W7·W8·W9·W10을
한 번에 담았다. 결과:

- 어느 변경이 부팅을 깼는지 커밋 단위로 이분할 수 없다 (`git bisect` 무력).
- 되돌리면 정상 작업까지 전부 날아간다.
- 리뷰가 불가능하다.

### 3.3 검증 1단위를 실행하지 않았다

`Architecture_Remaining_Work_Plan.md` §0.3의 5단계 중 **4·5번(Play → normal Error 0)을 돌리지 않았다.**
A·B·C는 전부 Play 첫 화면에서 즉시 나타나는 결함이다. Play를 한 번만 켜 봤으면 커밋 전에 잡혔다.

`.mlua` 전체 재작성 금지(§0.4-1)도 지켜지지 않았을 가능성이 높다 —
`AllianceCatalogLogic.mlua | 250 ++++---`, `DungeonCatalogLoaderLogic.mlua | 783 ++++----`는
부분 편집의 diff 모양이 아니다. (추정: 커밋 내용만으로는 편집 수단을 단정할 수 없다.)

---

## 4. 복구 계획

### 원칙

- **되돌리지 않고 전진한다.** `52b312e`를 revert하면 W5~W10의 정상 작업까지 사라진다.
- **결함 종류별로 커밋을 나눈다.** D1(치명) → D2(렌더) → D3(로그 규약) → D4(predicate) → D5(게이트) → D6(게이트 red 정리).
- **D1을 끝낸 직후 Play를 켠다.** 나머지를 다 고치고 한 번에 확인하지 않는다.
- 모든 편집은 **부분 문자열 치환**만. 파일 재작성 금지.

---

### D1 — 치명 결함 2건 (부팅 차단 해제) · 최우선

**대상 3곳, 전부 한 줄 치환이다.**

`RootDesk/MyDesk/Exploration/Catalog/ExplorationRuleCatalogParseLogic.mlua:17`

```lua
-- before
		return self:FailCatalog("DE-DATA EXPLORATION_RULE_CATALOG_PARSE_INVALID", "", 0, "")
-- after
		return false
```

`RootDesk/MyDesk/Exploration/Catalog/DungeonCatalogParseLogic.mlua:17`

```lua
-- before
		return self:FailCatalog("DE-DATA DUNGEON_CATALOG_PARSE_INVALID", "", 0, "")
-- after
		return false
```

`RootDesk/MyDesk/Exploration/Catalog/ExplorationRuleCatalogParseLogic.mlua:48` (`ParseBoolean`)

```lua
-- before
		if value == "false" then
			return self:FailCatalog("DE-DATA EXPLORATION_RULE_CATALOG_PARSE_INVALID", "", 0, "")
		end
-- after
		if value == "false" then
			return false
		end
```

**주의**: 17행 두 곳은 `method boolean FailCatalog`의 마지막 문장이다. 위 21개 정본 클래스와 동일한
형태가 된다. `ParseBoolean`은 `method any`이므로 `false` 반환이 시그니처와 맞는다.

**검증**

1. `node .builder-work/fallthru.cjs` → `FailCatalog` 항목 2건이 목록에서 사라진다.
2. `node tools/msw/audit_release.cjs` (게이트 red는 D6에서 정리하므로 이 단계에서는
   **failures 목록에 새 항목이 추가되지 않았는지**만 본다).
3. Maker Stop → Refresh → `maker_logs(kind="build")` **Error 개수 기록**.
4. Play → `maker_logs(kind="normal")` **전량 판독**. 확인 항목:
   - `FatalError: Aborted by timeout` **소멸**
   - `DE-DATA ..._PARSE_INVALID` **소멸**
   - `DE-ARCH EXPLORATION_RULE_CATALOG_LOADER_READY` / `..._PARSE_READY` 존재
   - `ProjectReady` 존재
5. 커밋 1건. 메시지에 "무한 재귀 + ParseBoolean false 반환 복구"를 명시하고 `52b312e`를 원인으로 링크.

이 시점에 **서버가 부팅해야 한다.** 부팅하지 않으면 D2로 넘어가지 말고 로그를 다시 읽는다.

---

### D2 — `skillVisualData` 미선언 (화면 렌더 복구)

`RootDesk/MyDesk/Presentation/Catalog/PresentationAssetCatalogLogic.mlua`

**(1) `EnsureLoaded`(294행 직전)에 조회 + nil 검사를 추가한다.** 앞뒤 4개 테이블과 같은 형태로 맞춘다.

```lua
		local skillPresentation = _DataService:GetTable("SkillPresentationData")
		if skillPresentation == nil then
			return self:FailCatalog("DE-DATA PRESENTATION_ASSET_CATALOG_INVALID", "", 0, "")
		end
+		local skillVisualData = _DataService:GetTable("SkillVisualData")
+		if skillVisualData == nil then
+			return self:FailCatalog("DE-DATA PRESENTATION_ASSET_CATALOG_INVALID", "", 0, "")
+		end
		local skillResult = self:LoadSkillPresentationCatalog(skillPresentation, skillVisualData)
```

**(2) `LoadSkillPresentationCatalog` 안의 죽은 재조회(126행 부근 3줄)를 제거한다.**

```lua
-		local skillVisualData = _DataService:GetTable("SkillVisualData")
-		if skillVisualData == nil then
-			return { ok = false }
-		end
```

같은 이름의 지역변수가 파라미터를 가리는 상태이므로, 남겨 두면 다음 작업자가 다시 헷갈린다.

**(3) 같은 파일의 다른 `Load*` 메서드도 같은 실수가 있는지 확인한다.**
`LoadPresentationAssetEntries` / `LoadEquipmentAndAvatarVisuals` / `LoadMonsterVisualCatalog`는
인자 1개이고 `EnsureLoaded`에서 조회·검사 후 넘긴다 — 실측상 정상이다.

**검증**

1. `node .builder-work/scanbugs.cjs` → `UNDECLARED_ARG`에서 `skillVisualData` 소멸.
   (참고: 같은 출력의 `pushSlot` 5건은 **오탐**이다. `local function pushSlot(entry)` 형태를
   스캐너 정규식이 놓친 것으로, `ExpeditionMaintenanceGrowthItemPolicyLogic:426`에 정상 선언돼 있다.)
2. 게이트 → Refresh → build Error 개수 기록 → Play → normal 전량 판독.
   `LEA-2007 skillVisualDataRows` **0건** + 아래 화면이 뜨는지 확인:
   `ExpeditionMaintenanceUI`(탭 선택), `ExpeditionPresentationUI`, `ManualExplorationUI`,
   `PresentationEffectCatalogLogic` READY.
3. 커밋 1건.

---

### D3 — `DE-DATA` 이중 접두어 (호출부 278곳 무변경)

`RootDesk/MyDesk/Shared/Common/ValidationResultLogic.mlua` **한 파일만** 고친다.

권장(계약을 깨끗하게 만드는 쪽):

```lua
	method table Fail(string code, string dataSet, integer row, string column)
		local normalized, replacementCount = string.gsub(code or "VALIDATION_FAILED", "^DE%-DATA ", "")
		local result = {
			ok = false,
			code = normalized,
			dataSet = dataSet or "",
			row = row or 0,
			column = column or ""
		}
		log_error("DE-DATA " .. result.code
			.. " dataSet=" .. result.dataSet
			.. " row=" .. tostring(result.row)
			.. " column=" .. result.column)
		return result
	end
```

이러면 로그는 `DE-DATA EXPLORATION_RULE_CATALOG_INVALID`로 한 번만 찍히고, 결과 객체의 `code`는
접두어 없는 순수 코드가 된다(F4 계약의 원래 의도).

최소안(1줄): `log_error(result.code .. " dataSet=" ...)`로 접두어 붙이기를 없앤다.
단 `code` 필드에 `"DE-DATA "`가 남는다. 어느 쪽을 택하든 커밋 메시지에 근거를 적는다.

**검증**: `node .builder-work/prefix.cjs`로 호출부 278곳이 그대로임을 확인(호출부는 고치지 않는다).
Play 로그에서 `DE-DATA DE-DATA`가 0건. `.mlua` 1파일 변경이므로 Refresh + Play 필요.

---

### D4 — predicate fall-through 4건

D1에서 무한 루프가 사라지면 이 4건은 "행"이 아니라 "가짜 오류 로그"로 격하된다.
그래서 D1보다 뒤에 둔다. 하지만 `AreAdjacent`는 호출 빈도가 높아 로그를 덮어버리므로 미룰 수 없다.

| 파일:행 | 치환 |
|---|---|
| `Exploration/Catalog/DungeonCatalogLogic.mlua:498` | `return self:FailCatalog(...)` → `return false` |
| `Combat/Catalog/CombatRuntimeCatalogLogic.mlua:395` | 같음 |
| `Presentation/Catalog/ExpeditionPresentationRuleCatalogLogic.mlua:393` | 같음 |
| `Character/Catalog/CharacterGenerationCatalogLogic.mlua:513` | 같음 |

`DungeonCatalogParseLogic.mlua:88`·`:108`(`ValidateNodeHandler`)는 **그대로 둔다.**
"미지 nodeType" / "encounter 없음"은 진짜 검증 실패이고, D1이 재귀를 없앴으므로 정상 동작한다.

**주의 — 손대면 안 되는 것들**(같은 스캔에 걸리지만 올바른 bail):
`CharacterGenerationCatalogLogic:578`, `CharacterLifecycleCatalogLogic:492`,
`CombatRuntimeCatalogLogic:388`, `ExpeditionPresentationRuleCatalogLogic:386`,
`AllianceCatalogLogic:561`. 전부 `if not self:EnsureLoaded() then` 가드 안이다.

**검증**: `node .builder-work/fallthru.cjs` → 남는 항목은 `ValidateNodeHandler:108` 1건.
Play 로그에서 `DE-DATA DUNGEON_CATALOG_INVALID` 0건 + 자동/수동 탐험 경로 탐색 1회 동작.

---

### D5 — 재발 방지 게이트 (이 사고를 정적으로 잡는 규칙 4종)

D1~D4는 증상 제거다. 같은 일괄 치환이 다시 들어오는 것을 막지 않으면 재발한다.
`tools/msw/` 아래 감사 스크립트로 추가하고 **`regressionScripts`에 배선**한다
(배선하지 않으면 `GATE_SCRIPT_UNWIRED`로 게이트가 실패한다).

| 규칙 ID | 검사 | 초기 모드 | 근거 |
|---|---|:--:|---|
| `SELF_RECURSIVE_FAIL` | 이름이 `Fail*` / `*Fail`인 메서드가 자기 자신을 호출 | **실패** | A. 오탐 여지가 없다 |
| `PREDICATE_FAIL_FALLTHROUGH` | 반환형이 `boolean`/`any`인 메서드의 **마지막 문장**이 `return self:FailCatalog(...)`이고 `EnsureLoaded` 가드 밖 | 실패 (허용목록 1건: `ValidateNodeHandler`) | E. 실측 오탐 0 |
| `UNDECLARED_CALL_ARG` | `self:X(...)`의 인자 식별자가 같은 메서드에서 선언된 적 없음 | **실패** | C. `local function` 형태를 반드시 선언으로 인식할 것 (오탐 원인) |
| `VALIDATION_CODE_PREFIX` | `ValidationFail`/`FailCatalog` 인자 코드의 `"DE-DATA "` 포함 여부가 레포 내에서 일관되지 않음 | 실패 | D. 지금은 278/0으로 일관되므로 즉시 실패로 켤 수 있다 |

프로토타입은 이미 `.builder-work/`에 있다. 그대로 옮기지 말고 다음을 고쳐서 이관한다.

- `scanbugs.cjs`의 `local` 선언 정규식이 `local function name(...)`을 놓친다 → `pushSlot` 오탐 5건.
- `fallthru.cjs`는 `ParseBoolean:48`처럼 **마지막 문장이 아닌** 치환을 못 잡는다.
  `if <literal 비교> then return self:FailCatalog` 형태를 추가로 잡아야 B를 정적으로 검출한다.
- 세 스캐너 모두 `stripMluaForScan`(주석·문자열 제거)을 거치게 한다. `tools/msw/lib/audit_mlua_extract.cjs`에 있다.

**이 항목은 `.cjs` + `.csv`만 건드리므로 Maker 검증 면제 대상**이다(엔진 파일 무변경).

---

### D6 — 게이트 red 10건 정리

현재 `ok=false failures=10`이다. **D1~D4를 먼저 끝낸 뒤** 손댄다.
부팅이 안 되는 상태에서 게이트를 초록으로 만드는 것은 순서가 뒤바뀐 작업이다.

```
MUTUAL_DEPENDENCY:ResourceEconomyCatalogLogic<->ResourceEconomyCatalogSupportLogic
DEPENDENCY_SCC:ResourceEconomyCatalogLogic->ResourceEconomyCatalogSupportLogic
ROLE_DEPENDENCY:LOADER->SUPPORT:ExplorationRuleCatalogLoaderLogic->ExplorationRuleCatalogLoaderSupportLogic
SELF_INJECTION_PARAM_BUDGET:95:limit=0
SELF_INJECTION_WRITE_BUDGET:700:limit=0
SELF_INJECTION_ANY_WRITE_BUDGET:182:limit=0
CLASS_LINE_BUDGET:HeadlessCombatUnitTargetLogic:role=DOMAIN:actual=635:limit=600
CLASS_LINE_BUDGET:AutoExplorationPolicyCatalogLogic:role=CATALOG:actual=859:limit=850
CLASS_LINE_BUDGET:ManualExplorationRunDomainLogic:role=DOMAIN:actual=603:limit=600
CLASS_LINE_BUDGET:ExpeditionMaintenanceGrowthItemPolicyLogic:role=PRESENTATION:actual=549:limit=450
```

분류와 처리:

**(a) 새로 만든 Support 클래스가 순환/역할 위반을 만들었다 — 3건.**
`52b312e`가 `ResourceEconomyCatalogSupportLogic`, `ExplorationRuleCatalogLoaderSupportLogic`,
`ManualExplorationMapGraphRequestPresenterLogic`,
`PersistenceIterativePackedCodecSupportLogic` 4개를 신설했다.
그중 2개가 **부모를 역참조**해 순환을 만들었다.

이것은 `Architecture_Remaining_Work_Plan.md` §0.4-6이 금지한 바로 그 행위다 —
"줄 수를 맞추려고 `any s` Support 클래스를 새로 만들지 않는다. 예산 초과 시 상태와 행동을 함께 옮긴다."
Support가 부모를 되부르면 분리한 것이 아니라 순환만 추가한 것이다.

→ **패턴 A로 고친다.** Support는 순수 입력만 받아 결과 테이블을 반환하고, 부모가 자기 필드에 대입한다.
Support 안의 부모 참조(`_ResourceEconomyCatalogLogic` / `_ExplorationRuleCatalogLoaderLogic` 토큰)를
0으로 만든다. 각 1커밋.

**(b) 기준선을 0으로 내려놓고 잔여를 남겼다 — 3건.**
`selfInjectionParam` 95 / `Write` 700 / `AnyWrite` 182가 남았는데 `audit_baseline.json`의
`*Max`가 **0**으로 되어 있다. 207/1774/116에서 95/700/182로 줄인 것은 큰 진척이지만,
기준선을 실측이 아니라 **목표치**로 적었기 때문에 게이트가 red다.

→ 두 선택지 중 하나를 고르고 근거를 커밋에 남긴다.
   1. `*Max`를 실측 95/700/182로 되돌린다. 게이트가 초록이 되고 감소는 이후 커밋에서 잇는다.
      (`AnyWrite`는 116 → 182로 **늘었다**. 이건 회귀이므로 되돌리기 전에 원인을 찾아야 한다.)
   2. 잔여 95/700/182를 지금 0으로 만든다. W7이 원래 이 규모를 여러 커밋으로 나누도록 지정했다.
   
   권장은 1번이다. 부팅 복구가 끝나기 전에 대규모 리팩터를 재개하면 D1~D4와 원인이 섞인다.
   **단 `selfInjectionAnyWrite` 116 → 182 증가는 별건으로 조사한다** — 감소 작업에서 늘어난 값이다.

**(c) 클래스 예산 초과 4건.**
메서드 분해(W8)가 클래스를 키운 결과다. `ExpeditionMaintenanceGrowthItemPolicyLogic`은
549줄 / 한도 450으로 **99줄 초과**가 가장 크다.

→ `classBudgetOverrides`에 예외를 추가하지 않는다(§0.4-5, 현재 예외 3개가 상한).
   상태와 행동을 함께 옮겨 실제로 분리하거나, 분해로 늘어난 위임 래퍼를 제거한다.
   **통과 래퍼를 만들어 줄 수만 옮기는 것은 이 프로젝트가 이미 겪은 실패(F1)다.**

---

## 5. 실행 순서와 커밋 계획

| 단계 | 커밋 수 | 엔진 파일 변경 | Play 검증 | 완료 신호 |
|:--:|:--:|:--:|:--:|---|
| **D1** | 1 | 2파일 | **필수** | `FatalError` 소멸, `ProjectReady` 확인 |
| **D2** | 1 | 1파일 | **필수** | `LEA-2007 skillVisualDataRows` 0건, 4화면 렌더 |
| **D3** | 1 | 1파일 | **필수** | `DE-DATA DE-DATA` 0건 |
| **D4** | 1 | 4파일 | **필수** | `DUNGEON_CATALOG_INVALID` 0건, 탐험 경로 탐색 동작 |
| **D5** | 1~2 | 없음 | 면제 | 규칙 4종 배선 + 각 규칙이 실제 발동함을 실증 |
| **D6(a)** | 2 | 2파일 | **필수** | `mutual=0 scc=0`, `ROLE_DEPENDENCY` 0 |
| **D6(b)** | 1 | 없음 | 면제 | 기준선 실측 기록 + `AnyWrite` 증가 원인 규명 |
| **D6(c)** | 4 | 4파일 | **필수** | `oversizedClasses=0` |

**D5의 규칙 발동 실증 방법**: 일부러 위반을 하나 만들어 게이트가 실패하는지 확인하고 되돌린다.
규칙을 추가했다는 사실만으로는 그 규칙이 동작한다고 볼 수 없다 —
`cf5d49c` 때 `ROLE_DEPENDENCY`가 경고여서 258건을 통과시킨 사례가 있다.

---

## 6. 매 단계 보고 형식

```
### <D번호> <작업명>  (커밋 <sha>)

작업 전 빌드 에러: N건        작업 후 빌드 에러: M건
(엔진 파일 무변경이면: "무변경 → Maker 검증 면제")

게이트: ok=<t/f>  failures=<n>   (직전 대비 증감과 항목명)
Play normal 로그: 총 <n>건 / Error <n>건 / Warning <n>건
  FatalError: <없음|있음>
  ProjectReady: <확인|미확인>
  대상 오류 메시지: "<메시지>" <n>건 (목표 0)
  대상 클래스 READY 프로브: <클래스명> <확인|미확인>

변경 파일: <목록>
```

---

## 7. 이 사고에서 얻은 규칙 (계획서 §7 / §9.4에 추가할 것)

1. **`return false`를 일괄 치환하지 않는다.** `false`는 최소 네 가지 의미로 쓰인다:
   검증 실패 / predicate의 부정 답 / 파서의 정상 반환값 / 실패 헬퍼 자신의 종료값.
   진단 코드를 붙일 대상은 첫 번째뿐이다. 치환 후 **각 지점의 의미를 하나씩 읽어** 확인한다.
2. **실패 헬퍼(`Fail*`)가 자기 자신을 부르는지 항상 확인한다.** mlua는 이걸 컴파일 에러로 잡지 않고,
   증상은 스택 오버플로가 아니라 **20초 타임아웃**으로 나타나 원인이 가려진다.
3. **선언되지 않은 이름을 인자로 넘겨도 컴파일이 통과한다.** nil 전역으로 읽힌다.
   `GetTable` 조회를 호출부로 끌어올리는 리팩터에서는 **끌어올린 조회의 개수와 인자의 개수를 센다.**
4. **208파일 단일 커밋은 디버깅 수단을 스스로 없앤다.** `git bisect`가 무력해지고 revert가 불가능해진다.
   커밋 입도 규칙은 리뷰 편의가 아니라 **사고 복구 수단**이다.
5. **기준선에 목표치를 적지 않는다. 실측을 적는다.** `*Max = 0`은 "0을 지킨다"가 아니라
   "다음 커밋부터 게이트가 red"라는 뜻이다. 감소는 값을 내리는 커밋으로 증명한다.
6. **Play를 켜지 않은 커밋은 완료가 아니다.** A·B·C 셋 다 Play 첫 화면에서 즉시 드러난다.
   게이트 통과 + 빌드 에러 0으로는 하나도 잡히지 않았다.

---

## 8. 부록 — 이 분석에 쓴 스캐너 (`.builder-work/`, gitignore됨)

| 스크립트 | 산출물 | 용도 |
|---|---|---|
| `scanbugs.cjs` | `scanbugs.txt` | 자기 재귀 메서드 11건(진짜 2건) + 미선언 인자 6건(진짜 1건) |
| `fallthru.cjs` | `fallthru.txt` | boolean/any 메서드의 fall-through `FailCatalog` 7건 |
| `scanfail.cjs` | `scanfail.txt` | `FailCatalog`/`ValidationFail` 반환 324곳을 `<반환형> <메서드명>`으로 그룹화 |
| `prefix.cjs` | `prefix.txt` | 검증 코드 접두어 일관성 (278 / 0) |
| `annot.cjs` | `annot.txt` | `@Logic`/`@Component` 애노테이션 누락 (268파일 중 0건, `@Event` 1건은 정상) |
| `peek.cjs` | `peek.txt` | `파일@행@범위`로 코드 창 출력 |

D5에서 앞 4개를 `tools/msw/`로 이관한다. 이관 전 §D5의 오탐 수정을 반영할 것.
