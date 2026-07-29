# DungeonExplorers 미착수 작업 지시서 (Remaining Work Plan) — W1~W15

> **📦 아카이브 문서 (2026-07-28 보관).** W1~W15 전 항목이 종결됐다
> (W7은 §24·§27에서 "코드 수정으로 0 달성 부가능 → 측정 정의 교정 + 실제 부채 해소"로 판정 종료).
> 보관 시점 실측: `audit_release.cjs` **ok=true / failures=0 / warnings=5**.
> **이 문서의 W항목을 새 작업으로 착수하지 말 것.**
>
> | 지금 봐야 할 곳 | 문서 |
> |---|---|
> | 구조 규칙 정본 | [`Docs/Architecture_Guide.md`](../Docs/Architecture_Guide.md) |
> | 최신 실측·미결 항목 | [`Docs/Architecture_Audit_Report.md`](../Docs/Architecture_Audit_Report.md) |
> | 완료 판정·검증 1단위 | [`Docs/Operations/Release_Runbook.md`](../Docs/Operations/Release_Runbook.md) |
>
> 이 문서에서 **여전히 유효한 것은 §0.2(게이트 초록불을 완료로 읽지 마라) · §0.4(절대 하지 말 것) ·
> §0.5(셸·도구 주의)** 의 작업 규칙이다. 그 세 절은 Release_Runbook과 Architecture_Guide §9로
> 이관했으므로, 신규 작업자는 이관본을 읽으면 된다. 여기서는 **사고 원문 기록**을 확인할 때만 본다.

> **이 문서의 위치**
> 5차 계획서([`Archive/Architecture_Improvement_Plan_5th_20260728.md`](Architecture_Improvement_Plan_5th_20260728.md),
> 1,170행, 5차 계획서 + Phase R 복구 지시서)에서
> **아직 착수하지 않은 항목만** 뽑아 독립 실행 가능한 형태로 재작성한 문서다.
> 새 에이전트/작업자는 이 문서만 읽고 작업을 시작할 수 있어야 한다. 원본 계획서는 **배경 근거**로만
> 참조하고(각 항목에 원본 절 번호를 표기했다), 상충하면 **이 문서의 실측값이 정본**이다.
>
> **작성 시점 실측 기준**: 2026-07-27, `HEAD = b403687`, `origin/main = 7ae781b`(미push 9커밋).
> 이 문서에 적힌 모든 숫자는 작성 시점에 실제로 도구를 돌려 얻은 값이다. 추정치·인용치는 없다.

---

## 0. 시작하기 전에 반드시 읽을 것

### 0.1 이 프로젝트의 게이트 계약

```
node tools/msw/audit_release.cjs        # 단일 진입점. 아래 8종 회귀 스크립트를 내부에서 실행한다
```

내부 실행 8종: `combat_regression`, `character_generation_fingerprint`,
`personality_catalog_regression`, `codec_sunset_status`, `weapon_reach_alignment`,
`audit_phase10_data`, `audit_canonical_dungeon_content`, `audit_ui_qa`.

`deferredGateScripts`는 **비어 있다**. `tools/msw/`에 새 감사 스크립트를 추가하고 배선하지 않으면
`GATE_SCRIPT_UNWIRED`로 게이트가 실패한다. 스크립트를 추가할 때는 `regressionScripts`에 함께 등록한다.

### 0.2 게이트 초록불을 완료로 읽지 마라 (이 프로젝트에서 실제로 3번 사고가 났다)

| 사고 유형 | 무엇이 통과했는가 | 무엇이 깨졌는가 | 원본 |
|---|---|---|---|
| 애노테이션 유실 | 빌드 에러 0 + `audit_release ok=true` + 게이트 지표 **개선** | `@Logic`이 사라져 `_CharacterMetaLogic`이 런타임 nil. Play 로그의 READY 마커 부재로만 검출됨 | §9.4-12 |
| 선언 데이터 덮어쓰기 | `ok=true failures=0`, Play 정상 | `class_roles.csv` 역할 85건이 이름 추론으로 되돌아가 5커밋 성과 소실. `ROLE_DEPENDENCY`가 **경고**였기 때문에 게이트가 안 잡음 | §9.4-14 |
| 지시서 숫자 그대로 옮김 | — | 지시서의 "216"은 오집계였고 실측은 151 | §9.4-13 |

여기서 나오는 **불변 규칙 3개**:

1. `audit_release.cjs`는 **mlua를 컴파일하지 않는다.** 텍스트 스캔이다. 시그니처·반환형 불일치와
   애노테이션 유실은 Maker 빌드/Play 로그에서만 보인다.
2. **경고 지표는 회귀 방어가 아니다.** 개선한 지표가 경고에 머무는 동안은 매 커밋 보고에 숫자로 적어
   눈으로 지킨다.
3. **지시서에 적힌 숫자도 다시 측정한다.** 이 문서의 숫자도 포함이다.

### 0.3 검증 1단위 (이보다 짧게 끝내면 무효)

```
1) node tools/msw/audit_release.cjs        → ok=true, failures=[]
2) Maker Stop → Refresh Workspace
3) maker_logs(kind="build")                → Error 0
4) Maker Play
5) maker_logs(kind="normal")               → Error 0 + ProjectReady + 대상 클래스 positive log
```

- **면제 조건 1개뿐**: 엔진이 읽는 파일(`.mlua` / `.model` / `.ui` / `.map`)이 **한 줄도** 바뀌지 않은
  커밋은 2~5를 면제한다. 1은 면제 없다. (`.cjs` / `.csv` / `.md`만 바뀐 커밋이 여기 해당한다.)
- **5번을 `clear_logs`로 비우고 프로브만 읽는 것은 충족이 아니다.** 이 공백이 지금 push를 막고 있다(W1).
- 매 단계 보고에 **"작업 전 빌드 에러 개수 / 작업 후 빌드 에러 개수"를 숫자로** 적는다.
  실행하지 않고 "통과했다"고 쓰면 그 보고는 무효다.

### 0.4 절대 하지 말 것

1. **`.mlua` 전체 재작성 금지.** 부분 문자열 치환 / 지정 메서드 블록 삭제만. 애노테이션·개행 규약을
   건드릴 수 없는 편집 수단을 쓴다. 사고가 났으면 `git checkout HEAD -- <파일>`로 되돌린 뒤 재작업한다.
   기억으로 다시 타이핑하지 않는다.
2. **`.codeblock` 생성·편집·삭제 금지.** 등록 문제는 Maker Stop → Refresh로만 해결한다.
   단 **`.mlua`와 쌍으로 하는 `git mv`는 허용**(내용 미편집 경로 이동은 `EntryKey`를 보존한다).
   `.mlua`만 옮기면 고아 `.codeblock`이 남아 더 나쁘다.
3. **`.ui` / `.model` / `.map` JSON 직접 편집 금지.** UIBuilder / ModelBuilder / MapBuilder 경유.
   `.ui`는 grep도 금지 — `UIBuilder.load/read` 사용.
4. **`Global/` · `Environment/` 수정 금지** (읽기 전용).
5. **기준선을 올려서 게이트를 통과시키지 않는다.** `tools/msw/audit_baseline.json`의 값이 늘어나는
   커밋은 거부 대상이다. `classBudgetOverrides`에 새 예외를 추가하는 것도 같다(현재 3개가 상한:
   `ManualExplorationLogic`, `AutoExplorationLogic`, `SkillCatalogLogic`).
6. **줄 수를 맞추려고 `any s` Support 클래스를 새로 만들지 않는다.** 이 부채가 정확히 그렇게 생겼다.
7. **성능 최적화로 결정론을 깨지 않는다.** `DeterministicRandomLogic.LegacyCharacter*V1`, hash/mixer
   계수, 시드 소비 순서는 replay 계약이다. 호이스팅은 부수효과 없는 조회에만.
8. **커밋 입도는 "Phase 이름"이 아니라 "위험 종류"로 판단한다.**
   `1커밋 1클래스`는 **공개 표면 변경**(rename / 시그니처 변경)에만 적용한다.
   폴더 이동의 격리 대상은 **게이트 규칙의 조용한 무력화**다.
   폴더 이동(W2·W3)과 로직 변경(W5~)을 같은 커밋에 넣지 않는다 — 등록 실패와 로직 버그를 구분할 수 없다.

### 0.5 셸·도구 주의사항 (이 워크스페이스 고유)

- `execute_pwsh`는 출력이 오염되고 Exit Code가 항상 1이다. `node .builder-work/run.cjs "<cmd>"`로
  감싸 실행하고 결과는 `.builder-work/out.txt`를 읽는다. `;` 연결 금지.
- PowerShell이 `^`를 먹는다. `git diff a^ b` 대신 `a~1`.
- inline `node -e` 금지(파싱 실패). 헬퍼 `.cjs` 파일을 만들어 실행한다.
- 커밋: `.builder-work/msg.txt` 작성 → `git add <파일>`(필수, 커밋 헬퍼는 스테이징하지 않는다)
  → `node .builder-work/commit.cjs`.
- `maker_logs`는 severity 필터·lines 옵션이 없다. 1회 호출에 전량이 온다(build 428 / normal 160~307).
  `maker_clear_logs`는 normal만 지운다.
- 대기는 `maker_mouse_input`의 `[{action:"wait",duration:20000}]` 1회(30000은 MCP 타임아웃).
- Maker는 현재 **edit 모드**, Save 미실행. 이 프로젝트에서는 Save를 누르지 않는 편이 안정적이라는
  운영 판단이 있다.
- `.builder-work/`는 gitignore된 작업 폴더다. 헬퍼를 자유롭게 추가해도 좋다.

---

## 1. 기준선 (2026-07-27, `b403687`) — ⚠ **낡은 수치. §21을 볼 것**

> **이 절의 숫자는 2026-07-28 재실측으로 사실과 다름이 증명되었다.**
> 실측은 `ok=false failures=10 warnings=7` 이며, W8·W9·W6 는 이미 지표 목표를
> 달성했고 대신 `CLASS_LINE_BUDGET` 4건 · `MUTUAL_DEPENDENCY` 1건이 새로 생겼다.
> **새 작업자는 §21 「기준선 전수 재실측」을 정본으로 사용하라.**
> 아래 바록은 이후 커밋의 변화를 추적하기 위해서만 보존한다.

### 1-OLD. 당시 기록

```
node tools/msw/audit_release.cjs
  ok=true  failures=0  warnings=136
  warningKinds = { METHOD_LINE_BUDGET:112, SILENT_VALIDATION_BAIL:1,
                   AUGMENTED_MUTUAL_DEPENDENCY:5, AUGMENTED_DEPENDENCY_SCC:3,
                   TOPIC_ROLE_CROSSING:13, MASTER_POSITIONAL_SELECTOR:2 }
  architecture = { classes:264, edges:1112, mutual:0, scc:0, applicationPeerEdges:0,
                   layerViolations:0, facadeBackReferences:0, oversizedClasses:0,
                   augmentedEdges:1134, augmentedMutual:5, augmentedScc:3 }
  fallback(FACADE_OR_SERVICE) = 0
  masterData = { declaredFiles:10, declaredContracts:13, driftedCsv:0 }
  hardcode = { tuningNumberCandidates:151, baseline:151 }
```

phase0 metrics 전량:

| 지표 | 실측 | `audit_baseline.json` | 상태 |
|---|---:|---:|---|
| `edgeCountStripped` | 1112 | 1103 | 예산 검사 없음 |
| `selfInjectionParam` | 207 | 207 (max) | 예산 검사 **있음** — 초과 시 실패 |
| `selfInjectionWrite` | 1774 | 1774 (max) | 예산 검사 **있음** |
| `selfInjectionAnyWrite` | 116 | 116 (max) | 예산 검사 **있음** |
| `selfInjectionSupportEdges` | 3 | 3 | — |
| `methodLineBudgetMax` | 378 | 378 (failThreshold) | 초과 시 실패 |
| `methodLineBudgetOver80` | 112 | 112 | 경고만 |
| `silentValidationBail` | **309** | 267 | **예산 검사 없음 → 회귀 미검출 (W4)** |
| `silentValidationDiagnostics` | **128** | 121 | 같음 |
| `hotPathCatalogLookup` | 242 | 242 (max) | 예산 검사 **있음** |
| `publishedTopicCount` / `subscribedTopicCount` / `topicEdgeCount` | 5 / 5 / 19 | 5 | — |
| `uiEntityMax` / `manualExplorationUiEntities` | 173 / 123 | 173 / 123 | 카운터 |
| `tuningNumberCandidatesExFixture` | 151 | 151 | 초과 시 실패 |

역할 분포(264 클래스): FACADE 9, CATALOG 39, DOMAIN 47, POLICY 23, VALIDATOR 2, LOADER 6,
REPOSITORY 5, UTIL 7, SUPPORT 25, CODEC 6, APPLICATION 13, AGGREGATE 3, FIXTURE 2,
PRESENTATION 35, STORAGE 7, UI 13, COMPONENT 8, BRIDGE 9, REGISTRY 1, UISHELL 4. 폴백 0.

Maker: build 로그 428건 전량 `logType=Info`, **Error 0**.

---

## 2. 작업 목록 개요와 실행 순서

순서는 **의존 방향으로 고정**한다. 앞 항목을 건너뛰고 뒤 항목을 하면 검증이 성립하지 않는다.

| ID | 작업 | 원본 | 코드 위험 | 선행 |
|:--:|---|---|:--:|---|
| **W1** | Play 기동 normal 로그 전량 판독 → §9.3-4 마감, **push 차단 해제** | §9.6(i)-2 | 없음 | — |
| **W2** | `Combat/` 레이어 서브폴더화 (10파일) | §9.6(i)-1 | 상(등록) | W1 |
| **W3** | `Exploration/Auto/` 레이어 서브폴더화 (11파일) | §9.6(i)-1 | 상(등록) | W2 |
| **W4** | `silentValidationBail` 기준선 구멍 봉합 (**이 문서에서 새로 발견**) | 신규 | 없음(도구) | — |
| **W5** | F11 fixture 미커버 계약 보강 | §4 F11 | 낮음(신규) | W1 |
| **W6** | F4 로더 계층 `ValidationResult` 잔여 | §2 F4 | 중 | W5 |
| **W7** | F1 self-injection 잔여 해소 (207 / 1774 / 116) | §2 F1 | 중 | W5 |
| **W8** | F3 `METHOD_LINE_BUDGET` 112건 → 기준선 378→200→150→80 하향 | §2 F3 | 중 | W5 |
| **W9** | F8 루프 내 카탈로그 조회 242 → 50 이하 | §2 F8 | **중상** | W5, W8 |
| **W10** | F15 `PlayerResourceComponent` 에너지·지갑 이관 | §4 F15 | 중 | W7 |
| **W11** | F5 폴링 정책 확정 + 허용목록 게이트 | §2 F5 | 낮음 | — |
| **W12** | F2-2 클래스명/역할 불일치 87건 판정 (rename 또는 예외 등록) | §2 F2 | **상**(공개 표면) | W1 |
| **W13** | **완료** — F15 레거시 코덱 sunset (2026-07-28, §31) | §4 F15 | 중 | W5 |
| **W14** | F7 `.ui` 정적 슬롯 동적화 | §2 F7 | 중상 | W5 |

**W1을 가장 먼저 하는 이유**: 미push 9커밋 전부가 이 한 조건에 묶여 있다. W1이 끝나기 전에는
어떤 새 작업도 push할 수 없으므로, 작업량이 늘어날수록 검증 실패 시 원인 분리가 어려워진다.

> ### ⚠ 실행 순서 재판정 (2026-07-28, §21 재실측 반영)
>
> 위 표의 순서는 §1 기준선을 전제로 작성되어 **일부 무효다.** §21 기준:
>
> | 재판정 | 항목 |
> |---|---|
> | **완료** | W5(fixture 60건) · W9(242→36) · W10 · W11 · W12 |
> | **지표 달성, 신설 잔여만 남음** | W8(378→80; `CLASS_LINE_BUDGET` 4건) · W6(gap -23; `ROLE_DEPENDENCY` 1건) · W4(GapMax 배선됨) |
> | **완료** | W13 (§31) |
> | **미해소 — 다음 1순위** | **W7** — 게이트 실패 3건(102/700/182, limit=0)을 단독으로 지키고 있다 |
> | **재조사 필요** | W1(push 상태) · W2·W3(폴더 이동 실재 여부) · W14 |
>
> **W7이 끝나기 전에는 어떤 커밋도 §0.3-1(`ok=true`)을 충족할 수 없다.** 그동안의 모든
> 작업은 델타 판정(작업 전 failures와 동일 + 신규 0건)을 검증 기준으로 사용한다.

> ### ⛔ W7 추적 중단 (2026-07-28, §24)
>
> 위의 "**미해소 — 다음 1순위 = W7**" 판정은 **코드 수정으로는 달성 부가능함이 실증됐다.**
> `any` → 구체 타입 교체는 게이트 지표를 6→4로 개선시키면서 **Maker 빌드 에러 34건
> (`LEA 4002` / `LEA 1103`)를 생산한다.** 남은 `any`는 게으름이 아니라 언어 제약이다.
> **상세와 대안은 §24를 볼 것.** W7을 "0으로 만들기"로 재시도하지 말 것.
>
> ⚠ **§24.1에서 이 판정을 일부 정정했다.** 입증된 것은 `UserDataSet`(51건)만이고
> 유저 `@Component` 부분(26건)은 **미증**이다. 또한 **HEAD에 이미 build Error 4건이
> 있으며**, 이 문서의 "작업 전 Error 0" 기록은 모든 섹션에서 신뢰하지 말 것.

**W4를 아무 때나 해도 되는 이유**: `.cjs` + `.json`만 건드려 Maker 검증이 면제된다(§0.3).

---

## 3. W1 — Play 기동 normal 로그 전량 판독 (최우선)

### 왜 남았는가

`.mlua` / `.ui`를 만진 최근 4커밋(`c88f6c5` `92b227f` `9dbe732` `aac3d54`)에서 Play 기동 시 발생한
normal 로그(각 160~307건)를 **프로브 출력만 분리해 읽기 위해 `maker_clear_logs`로 비운 뒤**
프로브를 찍었다. 따라서 확인된 것은 "프로브 구간 Error 0 + 대상 클래스 등록 + 동작"이고,
**기동 구간의 Runtime Error 0는 확인되지 않았다.** §9.3-4를 문자 그대로 충족시키려면 기동 로그를
전량 판독해야 한다.

근본 원인은 `maker_logs`에 severity 필터가 없어 매 커밋 전량 판독이 컨텍스트를 크게 소모한다는 점이다.
필터가 생기면 이 공백은 구조적으로 해소된다.

### 절차

1. Maker가 play 모드면 `maker_stop`. edit 모드 확인.
2. `maker_clear_logs` — **여기서 한 번만** 비운다. 이후 Play 종료까지 다시 비우지 않는다.
3. `maker_refresh_workspace`.
4. `maker_logs(kind="build")` → Error 0 확인. 개수를 숫자로 기록.
5. `maker_play`.
6. `maker_mouse_input [{action:"wait",duration:20000}]` — 기동 완료 대기. 필요하면 2회.
7. `maker_logs(kind="normal")` **전량 판독**. 다음을 확인한다:
   - `logType=Error` / `Warning` 항목 **전부** 열거 (0이면 0이라고 적는다)
   - `ProjectReady` 마커 존재
   - 최근 4커밋의 대상 클래스 READY/등록 마커 존재:
     `ExpeditionMaintenanceSpecialFormationViewLogic`(`92b227f`),
     `StatLabel` 호출부 7건 관련 UI 화면(`c88f6c5`),
     `audit_ui_qa` 대상 `.ui` 화면(`9dbe732`),
     `Season/` 이동 클래스 7개(`aac3d54`: `MonetizationCatalogLogic`,
     `EntitlementStateDomainLogic`, `CommerceEntitlementDomainLogic`,
     `SeasonPassApplicationLogic`, `SeasonPassEntitlementLogic` 등)
8. Error가 있으면 **그 자리에서 고치고 3번으로 되돌아간다.** 부분 편집만 쓴다(§0.4-1).
9. Error 0 확인 후 `maker_stop`.

### 완료 판정

- 기동 normal 로그 전량 판독 기록이 보고에 남는다 (총 건수 + Error 건수 + Warning 건수).
- `ProjectReady` 확인.
- `Docs/Architecture_Improvement_Plan.md` §9.6(i)-2를 "해소"로 갱신하고 §9.6(j)의 push 보류 근거를
  갱신한다. 같은 커밋에서 처리한다.

### 그 다음 — push 판정

§9.3의 4개 조건이 모두 충족되면 미push 9커밋을 push할 수 있다.

```
git log --oneline origin/main..HEAD     # 9건 확인
git push origin main
```

`origin/main = 7ae781b`이고 이 브랜치는 `main`이다. **강제 push·리셋은 금지**이며, push 전에
사용자에게 한 번 확인을 받는다.

---

## 4. W2 — `Combat/` 레이어 서브폴더화

### 대상 (실측 10파일, 역할은 `tools/msw/class_roles.csv` 기준)

| 클래스 | 역할 | 이동 목표 |
|---|---|---|
| `CombatColliderLogic` | DOMAIN | `Combat/Domain/` |
| `HeadlessCombatActionLogic` (454행) | DOMAIN | `Combat/Domain/` |
| `HeadlessCombatDamageResolutionLogic` | DOMAIN | `Combat/Domain/` |
| `HeadlessCombatEffectLogic` (549행) | DOMAIN | `Combat/Domain/` |
| `HeadlessCombatEngagementLogic` | DOMAIN | `Combat/Domain/` |
| `HeadlessCombatResultLogic` | DOMAIN | `Combat/Domain/` |
| `HeadlessCombatUnitTargetLogic` | DOMAIN | `Combat/Domain/` |
| `HeadlessCombatLogic` | DOMAIN(facade 역할 아님, note 참조) | **`Combat/` 루트 유지** — 진입점 |
| `CombatFormulaLogic` | POLICY | `Combat/Policy/` |
| `CombatDeterminismFixtureLogic` | FIXTURE | `Combat/Fixture/` |

`Combat/Catalog/`는 이미 존재한다(`CombatDefinitionRepositoryLogic`, `CombatRuntimeCatalogLogic`,
`CombatSpatialCatalogLogic`, `DungeonCombatCatalogLogic`, `HeadlessCombatLoadoutCatalogLogic`).

### ⚠ 이 작업의 함정 — 게이트 규칙이 조용히 무력화된다

`tools/msw/audit_release.cjs:469`

```js
{facade:"HeadlessCombatLogic",matches:(_name,file)=>file.includes("RootDesk/MyDesk/Combat/HeadlessCombat")},
```

`HeadlessCombat*`이 `Combat/Domain/`으로 가면 경로가 `RootDesk/MyDesk/Combat/Domain/HeadlessCombat`이 되어
`includes("RootDesk/MyDesk/Combat/HeadlessCombat")`가 **더 이상 매칭되지 않는다.**
`facadeBackReferences` 검사가 조용히 죽고 게이트는 계속 `ok=true`를 낸다.

→ **같은 커밋에서** 규칙을 경로 무관 형태로 고친다. 권장:

```js
{facade:"HeadlessCombatLogic",matches:(name)=>/^HeadlessCombat.+Logic$/.test(name)&&name!=="HeadlessCombatLogic"},
```

이름 기반으로 바꾸면 이후 폴더 이동에 영향받지 않는다. 고친 뒤 **일부러 위반을 만들어**
(예: `HeadlessCombatResultLogic`에 `_HeadlessCombatLogic` 참조를 임시로 넣어) 규칙이 실제로
발동하는지 1회 확인하고 되돌린다. 규칙이 살아 있음을 증명하지 않으면 이 커밋은 무효다.

### ⚠ 두 번째 함정 — 결정론 핀 3곳

`CombatDeterminismFixtureLogic`의 `SourcePin`은 **`Combat/` 소스 해시**다. 파일이 움직이면 해시가 바뀐다.
현재 값: `6e7bd05d41896fb20b174c6c3288a5c43e85cdcbacd89ff6cd87f74e17009cc2`

동기화 대상 3곳:

1. `RootDesk/MyDesk/Combat/CombatDeterminismFixtureLogic.mlua` — `property string SourcePin`(4행)
2. `tools/msw/fixtures/combat_expected_fingerprints.json` — `sourcePin`
3. `tools/msw/fixtures/combat_determinism_runtime.log` — META 줄

그리고 **`RunDiagnostics()` 실행(약 7분) + 6지문 불변 확인**이 이 커밋 한 단위에 붙는다.
지문이 하나라도 바뀌면 이동 중 내용이 변경된 것이므로 즉시 되돌린다(경로 이동은 내용을 바꾸지 않아야 한다).

### 절차

1. `.mlua` + `.codeblock` **쌍으로** `git mv`. 예:
   `git mv RootDesk/MyDesk/Combat/CombatColliderLogic.mlua RootDesk/MyDesk/Combat/Domain/CombatColliderLogic.mlua`
   `git mv RootDesk/MyDesk/Combat/CombatColliderLogic.codeblock RootDesk/MyDesk/Combat/Domain/CombatColliderLogic.codeblock`
   (내용 편집 없음. `.codeblock`은 경로를 담지 않으므로 `EntryKey`가 보존된다.)
2. 새 폴더에 `.directory` 파일이 필요한지 기존 서브폴더(`Combat/Catalog/`)를 보고 맞춘다.
3. `audit_release.cjs`의 `facadeLowerLayerRules` 갱신 (위 참조).
4. `node tools/msw/builders/generate_class_roles.cjs --sync`
   — `owner` 열만 재생성된다. **`role`·`note`는 저작물이므로 보존된다.**
   `--sync` 없이 돌리면 읽기 전용이고, 미지 인자는 exit 2로 거부된다.
5. `git diff --stat`으로 **의도하지 않은 파일이 섞였는지** 확인한다. 특히 `class_roles.csv`의
   `role` 열이 바뀌지 않았는지 본다(§0.2 두 번째 사고의 유입 경로가 정확히 이것이다).
   확인 명령: `node .builder-work/rolediff.cjs` (역할 열만 비교하는 기존 헬퍼)
6. `SourcePin` 3곳 재동기 + `RunDiagnostics()` + 6지문 불변 확인.
7. `node tools/msw/audit_release.cjs` → ok=true.
8. 검증 1단위(§0.3) 전체 — Refresh + build Error 0 + Play + 이동 클래스 10개 등록 프로브.
9. 커밋 1건. 폴더 이동과 게이트 경로 갱신만 담는다. 로직 변경을 섞지 않는다.

### 완료 판정

- `Combat/` 루트에 `HeadlessCombatLogic` 1개만 남는다.
- `facadeLowerLayerRules`의 `HeadlessCombatLogic` 규칙이 **발동함을 실증**했다.
- `combat_regression` 6지문 불변.
- 이동 클래스 10개 전부 Play 로그에서 등록 확인.

---

## 5. W3 — `Exploration/Auto/` 레이어 서브폴더화

### 대상 (실측 11파일)

| 클래스 | 역할 | 이동 목표 |
|---|---|---|
| `AutoExplorationLogic` | FACADE | **`Exploration/Auto/` 루트 유지** |
| `AutoExplorationCombatLogic` | DOMAIN | `Exploration/Auto/Domain/` |
| `AutoExplorationEncounterLogic` | DOMAIN | `Exploration/Auto/Domain/` |
| `AutoExplorationPathfindingLogic` | DOMAIN | `Exploration/Auto/Domain/` |
| `AutoExplorationSimulationLogic` | DOMAIN | `Exploration/Auto/Domain/` |
| `AutoExplorationTraceLogic` | DOMAIN | `Exploration/Auto/Domain/` |
| `AutoExplorationDecisionLogic` | POLICY | `Exploration/Auto/Policy/` |
| `AutoExplorationPolicyCatalogLogic` | CATALOG | `Exploration/Auto/Catalog/` |
| `AutoExplorationFacadeSupportLogic` | SUPPORT | `Exploration/Auto/Support/` |
| `AutoExplorationPartyIdentityLogic` | UTIL | `Exploration/Auto/Util/` |
| `AutoExplorationUILogic` | UI | `Exploration/Auto/UI/` |

DOMAIN이 5개뿐이므로(§3 F9의 "6파일 이상이면 서브폴더 의무" 기준 미달) `Domain/`을 만들지 않고
루트에 두는 판단도 가능하다. 다만 **다른 역할이 7종 섞여 있는 것이 문제의 본질**이므로 분리를 권한다.
어느 쪽을 택하든 그 근거를 커밋 메시지에 적는다.

### 게이트 규칙 — 이쪽은 안전하지만 확인은 한다

`tools/msw/audit_release.cjs:470`

```js
{facade:"AutoExplorationLogic",matches:(_name,file)=>file.includes("RootDesk/MyDesk/Exploration/Auto/")},
```

서브폴더를 **`Auto/` 아래에** 만들면 경로에 `Exploration/Auto/`가 그대로 남으므로 이 규칙은 계속
매칭된다. W2와 달리 무력화되지 않는다.

단 새 문제가 생긴다: `AutoExplorationLogic` 자신도 `Exploration/Auto/`에 있어 규칙이 자기 자신을
매칭한다(이미 현재도 그렇다). `entry.deps.has("AutoExplorationLogic")` 조건 때문에 자기 참조가
없으면 발동하지 않아 실질 무해하지만, 이동 후 **규칙이 여전히 발동함을 실증**한다(W2와 같은 방식).

### 절차

W2의 1~9와 동일. `SourcePin` 관련 단계(6번)는 **불필요**하다 — `Combat/` 해시만 핀에 걸려 있다.
`RunDiagnostics()` 7분도 생략 가능하지만, `AutoExplorationSimulationLogic`이 결정론 경로에 있으므로
`node tools/msw/audit_release.cjs`가 내부 실행하는 `combat_regression` +
`character_generation_fingerprint` 통과는 확인한다.

### 완료 판정

- `Exploration/Auto/` 루트에 `AutoExplorationLogic` 1개만 남는다(또는 DOMAIN 5개 + facade).
- `facadeLowerLayerRules`의 `AutoExplorationLogic` 규칙 발동 실증.
- 이동 클래스 전부 Play 로그 등록 확인.
- 이 커밋으로 §9.6(i)-1이 **해소**된다. `Docs/Architecture_Improvement_Plan.md`의 해당 표를
  같은 커밋에서 갱신한다.

---

## 6. W4 — `silentValidationBail` 기준선 구멍 봉합 (이 문서에서 새로 발견)

### 증거

`tools/msw/audit_baseline.json`

```json
"silentValidationBailGap": 146,
"silentValidationBail": 267,
"silentValidationDiagnostics": 121,
```

현재 실측 (`audit_release.cjs`의 phase0 metrics)

```
silentValidationBail: 309        (기준선 267 대비 +42)
silentValidationDiagnostics: 128 (기준선 121 대비 +7)
warning: SILENT_VALIDATION_BAIL:gap=181:bail=309:logs=128   (기준선 gap 146 대비 +35)
```

### 왜 게이트가 안 잡았는가

`tools/msw/lib/audit_phase0.cjs`의 예산 검사는 4종뿐이다:
`selfInjectionParamMax` / `selfInjectionWriteMax` / `selfInjectionAnyWriteMax` /
`hotPathCatalogLookupMax`. **`silentValidationBail`에 대응하는 `*Max` 검사가 없다.**
`SILENT_VALIDATION_BAIL`은 경고로만 리포트되므로 bail 지점이 42개 늘어나는 동안 게이트는
계속 `ok=true failures=0`이었다.

이것은 §9.4-14가 경고한 "경고 지표는 회귀 방어가 아니다"의 두 번째 사례다.
`ROLE_DEPENDENCY`가 1→258로 늘 때 게이트가 초록불이었던 것과 같은 구조다.

### 조치

1. `audit_phase0.cjs`에 예산 검사 추가:
   ```js
   const silentValidationBailGapMax = baseline.silentValidationBailGapMax;
   if (silentValidationBailGapMax != null && (silentBail - silentDiagnostics) > silentValidationBailGapMax) {
     failures.push(`SILENT_VALIDATION_BAIL_BUDGET:${silentBail - silentDiagnostics}:limit=${silentValidationBailGapMax}`);
   }
   ```
2. `audit_baseline.json`에 `silentValidationBailGapMax`를 **현재 실측 181로** 기록한다.
   146으로 되돌리려 하지 말 것 — 그건 W6(F4 ValidationResult 잔여)의 작업이고, 지금 넣으면
   게이트가 즉시 실패해 다른 작업을 막는다. **기준선은 실측으로 기록하고, 감소는 W6에서 이룬다.**
   같은 커밋에서 `silentValidationBail` / `silentValidationDiagnostics` / `silentValidationBailGap`
   기록값도 309 / 128 / 181로 갱신한다.
3. 기준선을 올리는 커밋이므로 §0.4-5에 걸린다. **일회성 허용**임을 커밋 메시지에 명시하고,
   근거로 "검출기에 예산 검사가 아예 없었으므로 이전 값 267은 방어되던 값이 아니라 기록값일 뿐"을 적는다.
   `audit_baseline.json`의 `note` 필드에도 같은 문장을 남긴다.
4. 다른 지표에도 같은 구멍이 있는지 **한 번에 점검한다**. 예산 검사가 없는 지표:
   `edgeCountStripped`(1103 → 실측 1112), `methodLineBudgetOver80`(112, 경고만),
   `publishedTopicCount`, `topicEdgeCount`, `uiEntityMax`, `manualExplorationUiEntities`.
   각각에 대해 "이 지표가 늘어나는 것이 회귀인가"를 판정하고, 회귀인 것만 `*Max`를 붙인다.
   판정 결과를 표로 커밋 메시지에 남긴다.

### 완료 판정

- `silentValidationBail` 회귀가 게이트 **실패**로 잡힌다. 실증 방법: 임시로 `*Max`를 180으로 낮춰
  실패가 나오는지 확인한 뒤 181로 되돌린다.
- 예산 검사 없는 지표 전량에 대해 회귀 여부 판정이 문서화된다.
- Maker 검증 면제 대상(`.cjs` + `.json`만 변경). 단 `audit_release.cjs` 통과는 필수.

---

## 7. W5 — F11 fixture 미커버 계약 보강

### 현재 상태 (실측)

- `RootDesk/MyDesk/Testing/TestingFixtureRunnerLogic.mlua` 존재. 게이트에 `FIXTURE` 역할 등록됨.
- `RootDesk/MyDesk/Data/Catalogs/DomainFixtureData.csv` — **케이스 46건**.
  §4 F11의 "30개 이상" 목표는 **이미 달성**했다.
- 커버된 것: `BuildUnits`(2), `ApplyEffect`(2), `StepUnits`(1), `ApplyCommand`(4),
  `PersistencePayloadCodecLogic.EncodePayload`/`DecodePayload`(5),
  `NormalizeCustomPolicy`(4), `FixedPointMathLogic`(8), `DeterministicRandomLogic`(10),
  `CoreSchemaLogic`(10).

즉 원본 계획서 §4 F11의 "우선 커버 대상 6개" 중 5개가 끝났다. 남은 것은 아래뿐이다.

### 잔여 1 — `PersistenceIterativePackedCodecLogic` 왕복 fixture

현재 코덱 fixture 5건은 전부 `PersistencePayloadCodecLogic`을 target으로 한다.
**`PersistenceIterativePackedCodecLogic`의 `EncodePayload`(186행) / `DecodePayload`(104행)에 대한
직접 왕복 fixture가 없다.** 이것은 W13(레거시 코덱 sunset)의 **전제 조건**이다 —
계획서 §4 F15가 "제거 전제로 왕복 fixture를 먼저 확보"라고 명시한 그 항목이다.

추가할 케이스(최소):

| fixtureId | target | 검증 |
|---|---|---|
| `ITER_CODEC_ROUND_TRIP` | `PersistenceIterativePackedCodecLogic.EncodePayload` | encode → decode 후 논리 payload 동일 |
| `ITER_CODEC_NESTED` | 같음 | 중첩 테이블(2단 이상) 왕복 동일성 |
| `ITER_CODEC_EMPTY_GUARD` | 같음 | 빈 입력 → 타입 코드 거부 |
| `ITER_CODEC_LEGACY_DECODE` | `LegacyPersistencePackedCodecLogic.DecodePayload`(145행) | 레거시 인코딩을 현행 디코더가 읽음 (sunset 전 호환 증거) |

### 잔여 2 — `ResolveMiniGameActivity`

`ManualExplorationActivityDomainLogic.ResolveMiniGameActivity` 165행. W8의 분해 대상이면서
fixture가 없다. **분해 전에 fixture를 먼저 만든다** (F11이 F3보다 앞선 이유).

### 잔여 3 — `Architecture_Audit_Report.md` §8 "미증명 계약"

계획서 §4 F11-5가 "이 항목의 가장 큰 실질 이득"이라고 지목한 목록이다. 현재 `DomainFixtureData.csv`에
대응 케이스가 없다:

- 장비 표시 투영
- 양쪽 pending 필드 제거
- 자동 정산 상태 전이 4종: `COMPLETE` / 일반 실패 / `BLOCKED_USER_CHOICE` / 레거시 `SETTLEMENT+BLOCKED`
- 공개 snapshot publish

작업 전에 `Docs/Architecture_Audit_Report.md` §8을 읽어 **정확한 계약 문구를 확인**하고,
그 문구를 fixture의 `note`에 그대로 옮긴다. 그래야 보고서 §8을 0으로 줄였다고 주장할 근거가 생긴다.

### 절차

1. `Docs/Architecture_Audit_Report.md` §8 판독 → 미증명 계약 목록 확정.
2. `RootDesk/MyDesk/Data/Catalogs/DomainFixtureData.csv`에 케이스 추가.
   CSV 인용 규칙: JSON 안의 `"`는 `""`로 이스케이프한다(기존 행 참조).
3. `TestingFixtureRunnerLogic.mlua`가 새 `targetClass`/`targetMethod` 조합을 디스패치하는지 확인.
   미지원이면 **부분 편집**으로 분기를 추가한다(전체 재작성 금지).
4. `.userdataset` manifest 갱신이 필요한지 확인
   (`RootDesk/MyDesk/Data/Catalogs/DomainFixtureData.userdataset`).
5. 검증 1단위. Play 로그에서 `DE-TEST DOMAIN_FIXTURE_OK cases=N failed=0` 확인.
   **`cases=N`의 N이 CSV 행 수와 일치하는지** 본다 — 불일치는 러너가 일부를 건너뛰었다는 뜻이다.

### 완료 판정

- Iterative 코덱 왕복 fixture 4건 통과 → W13 착수 가능.
- `ResolveMiniGameActivity` fixture 존재 → W8에서 분해 가능.
- `Architecture_Audit_Report.md` §8의 미증명 계약 목록이 0으로 줄고, 보고서 §8을 같은 커밋에서 갱신.
- `DE-TEST DOMAIN_FIXTURE_OK cases=N failed=0` (N ≥ 55 예상).

---

## 8. W6 — F4 로더 계층 `ValidationResult` 잔여

### 현재 상태 (실측)

```
silentValidationBail: 309    (bail 지점)
silentValidationDiagnostics: 128 (진단 로그 지점)
gap = 181
```

`ValidationResultLogic`은 이미 존재한다(`Shared/Common/`, 역할 UTIL).
`ExplorationRuleCatalogLoaderLogic`의 bail 지점에는 코드가 부여됐다(§5 Phase 2 진행분).

원본 계획서 §5 Phase 2 잔여로 명시된 것: **`DungeonCatalogLoaderLogic` ValidationResult**.

### 대상 우선순위

gap 181을 줄이는 가장 효율적인 순서는 bail 밀집 파일부터다. 대상 파일 확인 방법:

```
node .builder-work/find.cjs RootDesk/MyDesk/Exploration/Catalog/DungeonCatalogLoaderLogic.mlua "(return false)"
```

계획서 §2 F4의 실측(당시):

| 파일 | `return false` | `return nil` | `log_error` |
|---|---:|---:|---:|
| `Exploration/Catalog/ExplorationRuleCatalogLoaderLogic.mlua` | 44 | 0 | 0 → 코드 부여 완료 |
| `Catalog/DungeonContentRepositoryLoaderLogic.mlua` | 29 | 0 | 6 |
| `Alliance/Catalog/AllianceCatalogLogic.mlua` | 3 | 9 | 1 |

**이 표는 2026-07-26 값이다. 착수 시 재측정하라**(§0.2-3).

### 계약 형태

```
{ ok = boolean, code = string, dataSet = string, row = integer, column = string }
```

코드 문자열은 기존 `DE-DATA <NAME>_INVALID` 계열과 접두사를 맞춘다.

### 경계 (전량 교체하지 않는다)

- **Catalog / Loader / Validator 계층은 결과 객체 필수.**
- **Domain / Policy는 순수 계산이므로 `nil` 센티널 허용.** 482건을 전량 바꾸는 것은 비용 대비 효과가 낮다.
- 이 경계를 `Docs/Architecture_Guide.md`에 문서화한다(§2 F4-3).

### 완료 판정

- 로더 계층 bail 지점 100%에 코드 부여.
- 실패 로그에 `dataSet` / `row` 포함 — CSV 한 셀을 일부러 깨뜨려 Play 로그에 표·행·열이 찍히는지
  **실증**한다. 이것이 이 항목의 실질 목적이다(운영자가 CSV를 직접 편집하는 설계).
- `silentValidationBailGap` 181 → 목표치 감소. W4에서 붙인 `*Max`를 같은 커밋에서 하향한다.

---

## 9. W7 — F1 self-injection 잔여 해소

### 현재 상태 (실측, 파일별)

`selfInjectionParam = 207` 상위:

| 건수 | 파일 |
|---:|---|
| 17 | `UI/Presentation/HeadquartersAlliancePresenterLogic.mlua` (263행) |
| 15 | `Player/PlayerResourceSupportLogic.mlua` (581행) |
| 12 | `Exploration/UI/ManualExplorationMiniGameControllerLogic.mlua` (232행) |
| 11 | `Exploration/State/PendingJobSupportLogic.mlua` (366행) |
| 11 | `Presentation/ExpeditionCombatSessionOrchestratorLogic.mlua` (227행) |
| 9 | `Character/Catalog/CharacterProgressionRepositoryLogic.mlua` |
| 9 | `Exploration/Catalog/ExplorationRuleCatalogLoaderLogic.mlua` |
| 8 | `Catalog/DungeonContentRepositoryLoaderLogic.mlua` |
| 7 | `Exploration/State/PendingJobComponent.mlua` |
| 6 | `Character/Catalog/CharacterGenerationCatalogLogic.mlua`, `CharacterLifecycleCatalogLogic.mlua`, `Exploration/Catalog/ExplorationRuleCatalogParseLogic.mlua` |

`selfInjectionWrite = 1774` 상위:

| 건수 | 파일 |
|---:|---|
| 98 | `Exploration/Presentation/ManualExplorationRequestViewPolicyLogic.mlua` |
| 95 | `Exploration/UI/ManualExplorationRequestPollSupportLogic.mlua` |
| 86 | `UI/ExpeditionMaintenanceLifecycleSupportLogic.mlua` |
| 81 | `Exploration/UI/ManualExplorationMapGraphPresenterLogic.mlua` |
| 71 | `UI/ExpeditionDispatchLifecycleSupportLogic.mlua` |
| 64 | `Exploration/Domain/ManualExplorationRunDomainLogic.mlua` |
| 54 | `Facility/UI/FacilityManagementLifecycleSupportLogic.mlua` |
| 53 | `Exploration/State/PlayerRunStateSupportLogic.mlua`, `Presentation/ExpeditionPresentationSupportLogic.mlua`, `UI/HeadquartersLifecycleSupportLogic.mlua` |
| 48 | `UI/Presentation/ExpeditionMaintenancePresenterLogic.mlua` |
| 42 | `UI/ExpeditionMaintenanceInteractionSupportLogic.mlua` |

`selfInjectionAnyWrite = 116` 전량:

| 건수 | 파일 |
|---:|---|
| 31 | `Exploration/UI/ManualExplorationMiniGameControllerLogic.mlua` |
| 23 | `Exploration/UI/ManualExplorationEncounterScenePresenterLogic.mlua` |
| 20 | `Presentation/ExpeditionCombatSessionOrchestratorLogic.mlua` |
| 15 | `Player/PlayerResourceSupportLogic.mlua` |
| 7 | `Presentation/ExpeditionCombatIntroPresenterLogic.mlua` |
| 4 | `Exploration/Application/ExplorationSettlementApplicationLogic.mlua`, `Settlement/SettlementRewardSupportLogic.mlua`, `UI/Presentation/HeadquartersAlliancePresenterLogic.mlua` |
| 3 | `Settlement/SettlementLogic.mlua` |
| 2 | `Exploration/State/PendingJobComponent.mlua`, `Shared/Storage/DurableOutboxPortLogic.mlua` |
| 1 | `Presentation/ResourceHudPresentationLogic.mlua` |

전체 목록 재생성: `node .builder-work/hotpath.cjs` → `.builder-work/hotpath.txt`

### ⚠ 지표 회피 금지

파라미터명을 `s` → `owner` / `view` / `facade`로 바꾸면 `selfInjectionParam`은 줄지만 **부채는 그대로다.**
실제로 이 리포는 이미 `facade.` / `view.` 이름을 쓰고 있고, 검출기가 그것까지 세도록 고쳐진 상태다
(`selfInjectionWrite` 1774가 그 결과다). 이름만 바꾸는 커밋은 무효다.

### 3패턴 (우선순위대로)

- **패턴 A (선호) — 반환값 기반 상태 교체.** leaf는 `s`를 받지 않고 순수 입력만 받아 결과 테이블을
  반환한다. facade가 자기 필드에 대입한다.
  `SupportEnsureLoaded(any s)` → `BuildCatalog(table rawTables) : table|nil`
  + facade의 `EnsureLoaded()`가 `self.Themes = result.Themes` 수행.
  Loader/Catalog 계열에 적용. 이미 `ExplorationRuleCatalogLoaderLogic`이 이 패턴으로 전환됐으므로
  **새 설계가 필요 없다** — 그 파일을 참조 구현으로 삼는다.
- **패턴 B — 상태 소유권을 leaf로 완전 이관.** UI Support 계열에 적합. 세션 상태를 Support가 소유하고,
  facade는 `.ui` UUID 바인딩과 공개 메서드 표면만 남긴다.
- **패턴 C — 불가피한 경우 명시 계약.** `any s` 대신 문서화된 컨텍스트 DTO(`table ctx`)를 넘기고,
  필드 목록을 facade의 단일 `BuildContext()`에서만 생성한다.

### 작업 순서 (의존이 얕은 것부터, 각 항목 1커밋 — 시그니처 변경이므로 공개 표면 변경이다)

원본 계획서 §5 Phase 1의 1~7번은 완료됐다. 잔여는 다음이다.

1. `Catalog/DungeonContentRepositoryLoaderLogic` (param 8) — 패턴 A
2. `Character/Catalog/CharacterProgressionRepositoryLogic` (param 9) — 패턴 A
3. `Character/Catalog/CharacterGenerationCatalogLogic` (6) / `CharacterLifecycleCatalogLogic` (6) — 패턴 A
4. `Exploration/State/PendingJobSupportLogic` (param 11) + `PendingJobComponent` (7) — 패턴 A
5. `Exploration/State/PlayerRunStateSupportLogic` (param 5, write 53) — 패턴 A
6. `Settlement/SettlementLogic` (4) / `SettlementRewardSupportLogic` (4) — 패턴 A
7. `Endgame/EndgameApplicationLogic` (1) / `EndgameAllianceCommandLogic` (1) /
   `Shared/Storage/SharedEndgameStorageLogic` (1, 451행) + `SharedEndgameStorageSupportLogic` (241행)
   — 이 쌍은 `AUGMENTED_MUTUAL_DEPENDENCY` + `AUGMENTED_DEPENDENCY_SCC`에도 걸려 있다(아래 참조)
8. **UI Support 8파일 — 패턴 B.** 가장 크고 `.ui` 바인딩이 걸려 있으므로 마지막:
   `ManualExplorationRequestViewPolicyLogic`(98) / `ManualExplorationRequestPollSupportLogic`(95) /
   `ExpeditionMaintenanceLifecycleSupportLogic`(86) / `ManualExplorationMapGraphPresenterLogic`(81) /
   `ExpeditionDispatchLifecycleSupportLogic`(71) / `FacilityManagementLifecycleSupportLogic`(54) /
   `HeadquartersLifecycleSupportLogic`(53) / `ExpeditionMaintenanceInteractionSupportLogic`(42)

### 부수 목표 — `augmentedMutual 5` / `augmentedScc 3` 해소

`selfInjectionSupportEdges`를 그래프에 합산하면 드러나는 위반이다. 토큰 그래프는 `mutual=0 scc=0`이지만
증강 그래프는 다르다. **이것이 F1 리팩터의 실제 작업 목록이다**(§9.2 F13-3의 의도).

```
AUGMENTED_MUTUAL_DEPENDENCY (5)
  CharacterDetailUILogic <-> UIScreenStateLogic
  ExpeditionCombatSessionOrchestratorLogic <-> UIPresentationEventBusLogic
  PlayerResourceComponent <-> PlayerResourceSupportLogic          ← W10과 동일 대상
  PlayerResourceComponent <-> SettlementRewardSupportLogic        ← W10과 동일 대상
  SharedEndgameStorageLogic <-> SharedEndgameStorageSupportLogic  ← 위 7번

AUGMENTED_DEPENDENCY_SCC (3)
  SharedEndgameStorageLogic -> SharedEndgameStorageSupportLogic
  PlayerResourceComponent -> PlayerResourceSupportLogic -> SettlementRewardSupportLogic
  AutoExplorationUILogic -> ... -> UIScreenStateLogic   (37 클래스 거대 SCC, UI 전역)
```

세 번째 SCC(37클래스)는 `UIPresentationEventBusLogic` topic 엣지가 UI 화면 전부를 하나로 묶은 결과다.
**개별 리팩터로 풀리지 않는다.** W11(F5 topic 정책)과 함께 판단하고, 여기서는 손대지 않는다.
앞의 2개는 W7-7 / W10에서 자연히 해소된다.

### 완료 판정

- 각 커밋: `selfInjectionParam` / `selfInjectionWrite` / `selfInjectionAnyWrite` 3개 값을 보고에 숫자로 적는다.
- `audit_baseline.json`의 3개 `*Max`를 **감소분만큼 같은 커밋에서 하향**한다(§0.4-5의 반대 방향은 허용).
- `augmentedMutual` 5 → 3, `augmentedScc` 3 → 1 (거대 SCC 1개만 남김).
- 시그니처가 바뀌므로 **호출부를 같은 커밋에서 전량 갱신**한다. 호출부 색출:
  `node .builder-work/callers.cjs <메서드명…>`
- 최종 목표(§2 F1 완료 판정): `any s` 파라미터 0건, 주입 객체 필드 대입 0건.
  이 문서 범위에서 0까지 갈 필요는 없다. **매 커밋 단조 감소**가 판정 기준이다.

---

## 10. W8 — F3 `METHOD_LINE_BUDGET` 112건 하향

### 현재 상태

```
methodLineBudgetMax = 378          (audit_baseline.json failThreshold = 378)
methodLineBudgetOver80 = 112       (경고)
```

기준선 하향 경로: **378 → 200 → 150 → 80**. 각 단계가 별 커밋군이다.

### 200 하향에 걸리는 메서드 (실측 8건)

| 줄 | 메서드 |
|---:|---|
| 378 | `HeadlessCombatActionLogic:StepUnits` |
| 351 | `AllianceCatalogLogic:EnsureLoaded` |
| 311 | `SkillGrowthRuleCatalogLogic:EnsureLoaded` |
| 244 | `HeadlessCombatLogic:RunBattle` |
| 232 | `ExpeditionMaintenanceLifecycleSupportLogic:SupportOnBeginPlay` |
| 196 | `AutoExplorationPolicyCatalogLogic:EnsureLoaded` |
| 190 | `PlayerDBManagerComponent:LoadAndBootstrap` |
| 189 | `CombatDeterminismFixtureLogic:RunDiagnostics` |

**최우선은 이 8건이다.** 378 → 200으로 내리는 것만으로 게이트 실패 임계가 절반 이하가 된다.

### 150 하향에 추가로 걸리는 것 (실측 12건)

186 `ExplorationRuleCatalogLoaderLogic:BuildNumberRules` / 186 `PersistenceIterativePackedCodecLogic:EncodePayload` /
181 `ContentValidatorLogic:ValidateVisualMappings` / 176 `ExplorationRuleCatalogLoaderLogic:BuildCatalogTail` /
176 `ExplorationSettlementApplicationLogic:ClaimAuto` / 173 `PendingJobSupportLogic:SupportStartAutoExploration` /
172 `ManualExplorationCommandDomainLogic:ApplyCommand` / 166 `ExpeditionMaintenanceGrowthItemPolicyLogic:BuildGrowthItemView` /
165 `ManualExplorationActivityDomainLogic:ResolveMiniGameActivity` / 164 `HeadquartersUILogic:OnHeadquartersRequestResult` /
159 `ChampionsSeasonDomainLogic:EnsureSeasonSchema` / 159 `MonetizationCatalogLogic:EnsureLoaded` /
154 `AutoExplorationSimulationLogic:SimulateWithFrozenSnapshot`

80 하향에는 나머지 92건이 걸린다. 전체 목록:
`node .builder-work/run.cjs "node tools/msw/audit_release.cjs"` → `node .builder-work/sum.cjs METHOD_LINE_BUDGET`

### 분해 규칙

1. **`EnsureLoaded` 계열은 "테이블 1개 = 파서 메서드 1개 = 검증 메서드 1개"로 분해.**
   `EnsureLoaded`에는 파서 호출 → nil 검사 → 원자 게시 3단계만 남긴다.
   **패턴이 이미 있다**: `ExplorationRuleCatalogParseLogic`의 `ParseThemeRules` /
   `ParseElementRules` / `ParseTerrainRules` / `ParseGradeRules`. 새 설계 금지, 이 형태를 복제한다.
2. **`StepUnits` / `RunBattle` / `ApplyEffect`는 효과 종류·유닛 단계별 Strategy 분기로 쪼갠다.**
   `HeadlessCombatEffectLogic`은 이미 `ApplyProjectileKindEffects`(84) /
   `ApplyDamageKindEffect`(86)로 쪼개진 상태다 — 같은 방식.
3. **결정론 계약 필수 확인**: 분해 전후 `combat_regression.cjs` 출력이 **바이트 단위로 동일**해야 한다.
   `Combat/` 파일을 편집하면 `SourcePin` 3곳 재동기 + `RunDiagnostics()`(약 7분) + 6지문 불변 확인이
   붙는다(W2의 함정 2 참조).
4. **`.mlua` 부분 편집만.** 메서드 블록 삭제는 `node .builder-work/dropmethods.cjs <파일> <메서드…>`
   헬퍼를 쓴다. 전체 재작성 금지.
5. **줄 수를 맞추려고 `any s` Support를 새로 만들지 않는다**(§0.4-6). 상태와 행동을 함께 옮긴다.
   새 클래스를 만들면 `class_roles.csv`에 등록해야 하고(미등록은 `ROLE_UNREGISTERED` 실패),
   `ROLE_DEPENDENCY`(현재 **실패 승격됨**, 값 0)를 위반하지 않아야 한다.

### 완료 판정

- 각 단계 커밋에서 `audit_baseline.json`의 `methodLineBudgetFailThreshold`를 실제로 하향한다.
  하향하지 않으면 그 커밋은 진척이 없는 것으로 본다.
- `methodLineBudgetOver80` 값을 매 커밋 보고에 숫자로 적는다.
- `combat_regression` / `character_generation_fingerprint` / `personality_catalog_regression` 무회귀.
- W5의 fixture(`ResolveMiniGameActivity` 등)가 먼저 있어야 분해가 안전하다.

---

## 11. W9 — F8 루프 내 카탈로그 조회 242 → 50 이하

### 현재 상태 (실측, 파일별 상위)

`hotPathCatalogLookup = 242`. 상위 20파일이 전체의 약 60%다.

| 건수 | 파일 |
|---:|---|
| 20 | `Exploration/Domain/ManualExplorationRunDomainLogic.mlua` |
| 13 | `Exploration/Domain/ManualExplorationEncounterDomainLogic.mlua` |
| 10 | `Exploration/Catalog/DungeonCatalogLogic.mlua` |
| 10 | `Exploration/Domain/DungeonExplorationRulesLogic.mlua` |
| 9 | `Combat/HeadlessCombatUnitTargetLogic.mlua` |
| 7 | `Facility/Policy/FacilityScoutPolicyLogic.mlua` |
| 7 | `Skill/Catalog/CombatSkillCatalogLogic.mlua` |
| 6 | `Champions/Domain/ChampionsSeasonDomainLogic.mlua` |
| 6 | `Champions/Domain/ChampionsSimulationDomainLogic.mlua` |
| 6 | `Exploration/Domain/ManualExplorationBossDomainLogic.mlua` |
| 6 | `Facility/Policy/FacilityTrainingPolicyLogic.mlua` |
| 6 | `Skill/Domain/SkillProjectionDomainLogic.mlua` |
| 6 | `Skill/Policy/SkillLoadoutPolicyLogic.mlua` |
| 5 | `Champions/Domain/ChampionsBracketDomainLogic.mlua` |
| 5 | `Exploration/Auto/AutoExplorationDecisionLogic.mlua` |
| 5 | `Exploration/Auto/AutoExplorationSimulationLogic.mlua` |
| 5 | `Exploration/Domain/DungeonEventLogic.mlua` |
| 5 | `Exploration/Domain/ManualExplorationPartyDomainLogic.mlua` |

전체 목록: `node .builder-work/hotpath.cjs` → `.builder-work/hotpath.txt`

### ⚠ 이 항목은 결정론 계약을 깰 위험이 가장 크다

호이스팅은 **호출 순서를 바꾼다.** 시드 소비 순서가 바뀌면 replay가 깨진다.

- **순수 조회(부수효과 없음)만 호이스팅한다.**
- `HashDeterministic` / 시드 소비가 섞인 표현식은 **손대지 않는다.**
- `DeterministicRandomLogic.LegacyCharacter*V1`, hash/mixer 계수는 replay 계약이다.
- 매 파일 단위로 `combat_regression` + `character_generation_fingerprint` + W5 fixture 전량을 돌린다.
  파일 여러 개를 묶어 한 번에 검증하면 회귀 원인을 특정할 수 없다.

### 개선 순서 (효과 큰 순서)

1. **루프 밖 상수 호이스팅.** `GetInteger` / `GetRuleInteger`처럼 루프 불변인 호출을 루프 진입 전
   지역변수로 뽑는다. 국소적이고 결정론에 영향이 없다. 최우선. 상위 6파일부터.
2. **table 반환 게터를 루프 안에서 부르는 지점 색출 후 호이스팅.**
   `MasterDataValueLogic:CopyValue`는 완전 재귀 딥카피이며 `type(value) ~= "table"`이면 즉시 반환하므로
   스칼라에는 사실상 무해하다. **실제 비용은 table 게터가 루프 안에서 불릴 때다.**
   딥카피 밀집 파일: `AsyncSnapshotLogic` 17, `ChampionsLeagueCatalogLogic` 14,
   `MonetizationCatalogLogic` 12, `AutoExplorationSimulationLogic` 11 (2026-07-26 값, 재측정 필요).
3. **`EnsureLoaded` 가드 축소.** 부팅 시 `ProjectReadinessLogic`이 모든 카탈로그의 로드 성공을 확인한다.
   게터 내부 가드를 `if not self.IsReady then` 로컬 검사로 줄이고, 크로스 Logic 호출은 실제 미로드
   상황에서만 발생하게 한다.
4. **컨텍스트 구조체 1회 구성.** `BuildUnits` / `StepUnits` / 시뮬레이션 루프는 진입 시 필요한 rule
   전체를 한 번 읽어 `rules` 테이블을 만들고 이후엔 그것만 참조한다.
   **W8의 메서드 분해와 같은 작업에서 함께 처리하면 비용이 절감된다.**

### 완료 판정

- `hotPathCatalogLookup` 242 → **50 이하**.
- `audit_baseline.json`의 `hotPathCatalogLookupMax`를 매 커밋 실측으로 하향.
- `combat_regression` / `character_generation_fingerprint` / W5 fixture 전량 무회귀.
  **성능 최적화가 결정론을 깨지 않았음을 증명하는 것이 이 항목의 완료 조건이다.**

---

## 12. W10 — F15 `PlayerResourceComponent` 에너지·지갑 이관

### 현재 상태 (실측)

```
Player/PlayerResourceComponent.mlua      141행
Player/PlayerResourceSupportLogic.mlua   581행   (selfInjectionParam 15, anyWrite 15)
Settlement/SettlementRewardSupportLogic.mlua  374행
```

원본 계획서 §4 F15는 "`PlayerResourceComponent` 491줄"이라고 적었지만 **현재는 141행**이다.
행위 로직 대부분이 `PlayerResourceSupportLogic`(581행)으로 이동한 상태다.
즉 **문제의 형태가 바뀌었다** — 이제는 "Component가 크다"가 아니라
"Component ↔ Support가 상호 의존한다"다:

```
AUGMENTED_MUTUAL_DEPENDENCY: PlayerResourceComponent <-> PlayerResourceSupportLogic
AUGMENTED_MUTUAL_DEPENDENCY: PlayerResourceComponent <-> SettlementRewardSupportLogic
AUGMENTED_DEPENDENCY_SCC:    PlayerResourceComponent -> PlayerResourceSupportLogic -> SettlementRewardSupportLogic
```

**착수 전에 세 파일을 읽고 문제를 재정의하라.** "491줄을 쪼갠다"는 지시는 이미 유효하지 않다.

### 방향

`PlayerResourceSupportLogic`의 `any s` 15건(패턴 A: 반환값 기반 상태 교체)을 없애면
Component → Support 단방향이 되고 증강 SCC가 자연히 해소된다. 즉 **W7의 한 항목으로 흡수해도 된다.**
별 항목으로 남긴 이유는 원본 계획서가 F15로 별도 추적하고 있기 때문이다.

에너지·지갑 행위를 Application/Domain으로 옮길지는 위 3파일을 읽은 뒤 판단한다.
현재 141행 Component에 남은 것이 순수 프로퍼티 + 위임뿐이라면 **이관은 불필요**하고,
그 판단 근거를 계획서 §4 F15에 기록해 항목을 닫는다.

### 완료 판정

- `PlayerResourceComponent` 관련 `AUGMENTED_MUTUAL_DEPENDENCY` 2건, `AUGMENTED_DEPENDENCY_SCC` 1건 소멸.
- 이관 여부 판정과 근거가 계획서에 기록됨.
- 검증 1단위. Play 로그에서 에너지·지갑 갱신 동작 확인(프로브 필요).

### W10 완료 (2026-07-27)

**이관 판정: Application/Domain 추가 이관 불필요.** Component(163행)는 `PayloadJson` 캐시 + `GetData`/`Hydrate` + Support 위임·`payloadJson` 적용만 담당. 에너지·지갑 행위는 `PlayerResourceSupportLogic`에 이미 존재.

**패턴 A 적용:**
- `PlayerResourceSupportLogic`: `any owner` 15건 제거 → `table data` in / `payloadJson` out.
- `SettlementRewardSupportLogic`: `SupportOfferFirstNormalEscapeRewardOnce`·`SupportResolveBossMaterialPityOnce` 동일 패턴; `GRANT_RESOURCES`는 `PlayerResourceSupportLogic` 직접 호출 + `SettlementLogic`이 `resourcePayloadJson` 적용.
- Component 위임 시 `self:GetData()`를 로컬 `data`로 분리(self-injection 엣지 회피).

**audit 실측:** `selfInjectionSupportEdges` PlayerResource 관련 0건. `AUGMENTED_MUTUAL_DEPENDENCY` PlayerResource 0건. `AUGMENTED_DEPENDENCY_SCC` PlayerResource 체인 0건.

**회귀:** `combat_regression.cjs` ok, `character_generation_fingerprint.cjs` ok.

---

## 13. W11 — F5 폴링 정책 확정 + 허용목록 게이트

### 현재 상태 (실측)

게이트에 있는 것: `audit_release.cjs:495`

```js
if(/\b(?:ResultSequence|ClientSequence)\b/.test(entry.text))failures.push(`UI_RESPONSE_SEQUENCE_POLLING:${name}`);
```

전역 sequence 폴링 재도입은 막힌다. 그런데 **타이머 폴링 허용목록 규칙은 없다.**
`git grep -i polling -- tools/msw` → 0건.

`_TimerService:SetTimerRepeat` 사용처 **16곳** (실측):

| 파일:행 | 성격 |
|---|---|
| `Exploration/Auto/AutoExplorationUILogic.mlua:138` | **서버 요청 폴링** (`self.Poll`) |
| `Exploration/UI/ManualExplorationUILogic.mlua:235` | **서버 요청 폴링** (`self.PollTimerId` / `self.Poll`) |
| `Exploration/UI/ManualExplorationUILogic.mlua:285` | 자동 리플레이 진행 |
| `Exploration/UI/ManualExplorationRequestPollSupportLogic.mlua:216` | 라이벌 애니메이션 |
| `Exploration/UI/ManualExplorationMapGraphPresenterLogic.mlua:294, 329` | 마커·활동 애니메이션 |
| `Exploration/UI/ManualExplorationMiniGameControllerLogic.mlua:51, 165, 212` | 미니게임 틱 |
| `Exploration/UI/ManualExplorationEncounterScenePresenterLogic.mlua:111` | 씬 연출 |
| `Facility/UI/FacilityManagementUILogic.mlua:379` | 정찰 시계 표시 |
| `Presentation/ExpeditionCombatSessionOrchestratorLogic.mlua:102` | 모션 보간 |
| `Replay/CombatReplayDirectorLogic.mlua:110` | 리플레이 틱 |
| `Replay/Presentation/ExpeditionReplayCueSupportLogic.mlua:303` | 큐 재생 |
| `Shared/Persistence/PlayerDBManagerComponent.mlua:298` | 오토세이브 |
| `UI/ExpeditionDispatchLifecycleSupportLogic.mlua:154` | 카운트다운 표시 |

**16곳 중 서버 요청 폴링은 2곳뿐이다.** 나머지 14곳은 애니메이션·연출·표시 갱신이며
"폴링을 없애라"의 대상이 아니다. 원본 계획서 §2 F5는 이 구분을 하지 않았다.

### 조치

1. **정책을 문서로 확정한다** (`Docs/Architecture_Guide.md`):
   - 서버 상태 조회는 **이벤트(topic) 우선**.
   - 폴링은 "서버가 이벤트를 낼 수 없는 장기 작업 진행률" 한정으로 허용하고 허용목록에 등록.
   - **클라이언트 내부 애니메이션·연출 타이머는 폴링이 아니다** — 규칙 대상 밖임을 명시.
2. **허용목록 게이트 규칙 신설.** `tools/msw/polling_allowlist.csv`
   (`className, method, reason, note`) + `audit_release.cjs`에 `POLLING_UNREGISTERED` 규칙.
   검출 대상은 **서버 요청을 발신하는 반복 타이머**로 좁힌다
   (`SetTimerRepeat` 콜백 본문에 `_GameRequest*` / Bridge 호출이 있는 경우).
   단순 `SetTimerRepeat` 전수 검사로 만들면 14곳 오탐이 나고, 그걸 허용목록으로 덮으면
   규칙이 무의미해진다.
3. 현재 2곳을 허용목록에 등록하거나 이벤트로 이관한다. 어느 쪽이든 근거를 커밋에 남긴다.
4. `TOPIC_ROLE_CROSSING` 13건도 이 항목에서 함께 판정한다 (전부 `SUPPORT -> UI` 방향):
   `CharacterMetaLogic → CharacterDetailUILogic / FacilityManagementUILogic`,
   `GameRequestBridgeSupportLogic → UI 화면 11개`.
   이것은 "Support가 topic으로 UI에 알린다"는 정상 패턴일 수 있다. 정상이면
   **허용표에 `SUPPORT -> UI` 행을 추가**하고 경고를 없앤다. 아니면 발행자를 BRIDGE/APPLICATION으로
   옮긴다. 판정 없이 경고로 방치하지 않는다.

### 완료 판정

- 폴링 정책이 `Architecture_Guide.md`에 문서화됨.
- `POLLING_UNREGISTERED` 규칙 가동 + 허용목록과 실제 사용처가 정확히 일치.
- 규칙이 실제로 발동함을 실증(임시 위반 삽입 → 실패 확인 → 되돌림).
- `TOPIC_ROLE_CROSSING` 13건 판정 완료 (경고 0 또는 허용표 갱신).
- `.mlua` 미변경이면 Maker 검증 면제 대상.

### W11 완료 (2026-07-27)

**폴링 정책:** `Docs/Architecture_Guide.md` §3 Observer/Event Bus + §8 감사 목록에 F5 규칙 문서화.

**게이트:** `tools/msw/lib/audit_polling.cjs` + `tools/msw/polling_allowlist.csv` (2행: `AutoExplorationUILogic.Poll`, `ManualExplorationUILogic.Poll`). `audit_release.cjs`에 `POLLING_UNREGISTERED` / `POLLING_ALLOWLIST_STALE` 연동.

**TOPIC_ROLE_CROSSING:** 13건은 `CharacterMetaLogic`·`GameRequestBridgeSupportLogic`이 topic으로 UI에 snapshot/결과를 발행하는 정상 패턴으로 판정. `role_dependencies.csv`의 `SUPPORT` 허용 역할에 `UI` 추가 → 경고 0.

**실증:** 허용목록 비우기 → `POLLING_UNREGISTERED` 2건 실패 확인 후 복원.

---

## 14. W12 — F2-2 클래스명/역할 불일치 87건 판정

### 실측 — "76건"은 rename 대상 수가 아니다

`audit_baseline.json`의 `facadeOrServiceRoleCount: 76`은 **폴백 버킷 크기의 기준선**이고 현재 **0**이다.
이미 해소된 지표다.

실제 rename 후보는 **클래스명이 함의하는 역할 ≠ 선언된 역할**인 클래스이며, 실측 **87건**이다.
목록 재생성: `node .builder-work/renamelist.cjs` → `.builder-work/renamelist.txt`

| 선언 역할 ← 이름 함의 | 건수 |
|---|---:|
| DOMAIN ← FACADE_OR_SERVICE | 19 |
| PRESENTATION ← FACADE_OR_SERVICE | 14 |
| FACADE ← FACADE_OR_SERVICE | 9 |
| BRIDGE ← FACADE_OR_SERVICE | 8 |
| UTIL ← FACADE_OR_SERVICE | 7 |
| CODEC ← FACADE_OR_SERVICE | 6 |
| PRESENTATION ← POLICY | 5 |
| STORAGE ← FACADE_OR_SERVICE | 4 |
| UISHELL ← FACADE_OR_SERVICE | 4 |
| LOADER ← FACADE_OR_SERVICE | 3 |
| POLICY / APPLICATION ← FACADE_OR_SERVICE | 2 / 2 |
| SUPPORT / VALIDATOR / FIXTURE ← FACADE_OR_SERVICE | 1 / 1 / 1 |
| PRESENTATION ← UI | 1 |

### ⚠ 87건을 전부 rename하는 것은 잘못된 목표다

명백히 rename하면 **안 되는** 예:

- `AllianceLogic`, `FacilityLogic`, `ManualExplorationLogic` 등 FACADE 9건 — facade는 도메인 이름을
  그대로 쓰는 것이 이 프로젝트의 규약이고, `facadeLowerLayerRules`가 이 이름들을 **문자열로 참조**한다.
- `CoreSchemaLogic`, `DeterministicRandomLogic`, `FixedPointMathLogic`, `ValidationResultLogic` (UTIL 7건)
  — `...UtilLogic`으로 바꾸면 가독성이 나빠지고 얻는 것이 없다.
- `GameRequestBridge*Logic` (BRIDGE 8건) — 이름에 `Bridge`가 들어 있다. `inferRoleFromName`의
  접미사 규칙이 `Logic` 접미사만 보고 폴백한 것이므로 **검출기 쪽이 틀렸다.**
- `Persistence*CodecLogic` (CODEC 6건) — 이름에 `Codec`이 있다. 같은 이유.
- `UIPresentationEventBusLogic`, `UIScreenCoordinatorLogic` (UISHELL 4건) — 같은 이유.

### 따라서 이 항목의 실제 작업은 3분류다

1. **검출기 수정 (대부분).** `tools/msw/lib/audit_roles.cjs`의 `inferRoleFromName`이
   `Bridge` / `Codec` / `Parse` / `Outbox` / `Presenter` / `Controller` / `Orchestrator` /
   `UIPresentation` / `UIScreen` 같은 **중간 토큰**을 읽게 고친다.
   `inferRoleFromName`은 **신규 행의 초깃값 생성에만** 쓰이므로 이 수정은 기존 `role` 값을 건드리지 않는다.
   → **`generate_class_roles.cjs`를 `--sync` 없이(읽기 전용으로) 돌려 확인만 하고,
   `class_roles.csv`의 `role` 열이 바뀌지 않았음을 `rolediff.cjs`로 증명한다.**
2. **rename 대상 확정 (소수).** 이름이 실제로 역할을 오도하는 것만 고른다. 후보:
   - `GrowthChoiceLogic`(DOMAIN) / `GrowthLogic`(FACADE) — 이름이 거의 같은데 역할이 다르다. 혼란 유발.
   - `CharacterMetaLogic`(SUPPORT) — facade처럼 보이는데 SUPPORT다. §9.4-12 사고가 난 그 클래스다.
   - `MonsterNodeCombatFSMLogic`(PRESENTATION) — 이름은 도메인 FSM, 실제는 표현 계층.
   - `ExpeditionMaintenance*PolicyLogic` 4건(PRESENTATION ← POLICY) — 정책이 아니라 view model 빌더.
   - `AvatarAppearanceUILogic`(PRESENTATION ← UI) — `.ui` 엔티티를 소유하지 않는데 `UILogic` 접미사.
3. **예외 등록 (나머지).** rename하지 않기로 판정한 것은 `class_roles.csv`의 `note` 열에
   판정 근거를 적는다. 그러면 다음 작업자가 다시 87건을 세지 않는다.

### rename 절차 (2번 대상만, **1커밋 1클래스** 엄수)

공개 표면 변경이다. 이 프로젝트에서 `LEA-1102` / `LEA-1103` 에러 34건이 정확히 이 위험이었다.

1. `.mlua` + `.codeblock` 쌍 `git mv` (파일명 변경).
2. `.mlua` 안의 클래스 선언 이름 변경 — **부분 치환만.**
3. 호출부 전량 `_OldName` → `_NewName`. 색출: `node .builder-work/run.cjs "git grep -rn _OldName"`
4. `.ui` 바인딩 확인 — **UIBuilder 경유**, grep 금지. `.ui`가 클래스명을 참조하면 함께 갱신.
5. `class_roles.csv`의 `className` 갱신 (수동 편집. `--sync`는 `owner`만 다룬다).
6. `facadeLowerLayerRules` / `classBudgetOverrides` / 게이트 스크립트에 그 이름이 문자열로 있는지 확인:
   `node .builder-work/run.cjs "git grep -rn OldName -- tools"`
7. 게이트 → Maker Stop → Refresh → **build Error 0** → Play → **해당 클래스 등록 프로브**.
   `LEA-1102` / `LEA-1103`이 나오면 즉시 되돌린다.

### 완료 판정

- `inferRoleFromName` 수정 후 불일치 87 → 20 이하.
- rename 실행분은 각 커밋에서 build Error 0 + Play 등록 확인.
- 잔여 불일치 전건에 `note` 판정 근거 기재.
- `class_roles.csv`의 `role` 열 무변경 증명 (`rolediff.cjs`).

### W12 완료 (2026-07-27)

**검출기:** `inferRoleFromName`에 Bridge/Codec/Parse/Outbox/Orchestrator/Controller/UIPresentation/UIScreen/Fixture/Util/HeadlessCombat/도메인-facade 토큰 규칙 추가.

**불일치:** 88 → **7** (목표 ≤20 달성). rename 없음 — 전건 `class_roles.csv` note에 W12-F2-2 판정 기재.

**잔여 6건:** PolicyLogic 접미 view-model 5건 + `AvatarAppearanceUILogic`(UILogic↔PRESENTATION).
`PersistenceIterativePackedCodecSupportLogic`은 W13 완료 시 물리 제거했다.

**증명:** `node tools/msw/rolediff.cjs --write-snapshot` 후 note만 수정 → `--compare-snapshot` role 열 무변경 확인. `generate_class_roles.cjs --check` ok.

---

## 15. W13 — F15 레거시 코덱 sunset — **완료 (2026-07-28, §31)**

### 현재 상태 (실측)

```
node tools/msw/codec_sunset_status.cjs
{
  "ok": true,
  "sunsetEnabled": true,
  "rewriteCompletionThresholdBp": 9900,   // 99%
  "legacyDecoderPresent": false,
  "codecAliasCatalogRows": 300,
  "legacyCodecAliasRows": 0,
  "operationalGate": "SUNSET_COMPLETE — policy enabled and physical decoder removal verified",
  "targetWindow": "EXECUTED_2026-07-28",
  "failures": []
}
```

### 전제 조건 — 충족

W5 왕복 fixture와 고유 프로필/세션 census 측정을 완료했다. 사용자가 이 월드의 유일한 플레이어임을
확인해 1프로필/1세션 `legacy=0` 실측을 집행 조건으로 승인했다.

### 순서

1. W5 잔여 1 완료 (Iterative + Legacy 코덱 fixture 4건).
2. 실제 rewrite 완료율을 측정한다. 99% 임계에 도달했는지 확인할 방법(로그 마커 / DataStorage 통계)이
   현재 있는지부터 확인하라. 없으면 **측정 수단을 먼저 만든다.**
   측정 없이 `LEGACY_CODEC_SUNSET_ENABLED=1`로 바꾸면 미마이그레이션 계정의 데이터가 읽히지 않는다.
   **이것은 되돌리기 어려운 변경이다 — 플래그를 켜기 전에 사용자 확인을 받는다.**
3. 임계 도달 후 `LEGACY_CODEC_SUNSET_ENABLED=1`.
4. `LegacyPersistencePackedCodecLogic` 물리 제거 (별 커밋).
5. `codec_sunset_status.cjs`가 `sunsetEnabled: true` + `legacyDecoderPresent: false`를 리포트.

### 완료 판정 — 전부 통과

- `codec_sunset_status.cjs`: `ok=true`, `sunsetEnabled=true`, `legacyDecoderPresent=false`.
- `audit_release.cjs`: `ok=true`, `failures=[]`.
- Maker build/Play Error 0, `PROJECT_READY`, `LOAD_OK`, `legacy=0`.
- 상세 집행 기록은 §31과 [`Codec_Sunset_Execution_Plan_20260728.md`](Codec_Sunset_Execution_Plan_20260728.md)를 따른다.

---

## 16. W14 — F7 `.ui` 정적 슬롯 동적화 — **완료 (2026-07-28, §29)**

### 현재 상태 (실측)

```
uiEntityMax = 173
manualExplorationUiEntities = 123
```

`UI_STATIC_SLOT_BUDGET`과 `UI_ENTITY_MAX_BUDGET`은 이제
`audit_baseline.json`의 123 / 173 하향 기준선을 초과하면 실패한다.

### 우선순위를 낮게 둔 이유 (원본 §8)

임팩트는 크지만 `.ui` 바인딩 리스크가 높고, 단일 맵 / 현 규모에서 체감 장애로 보고된 바 없다.
**W5의 fixture가 갖춰진 뒤에 한다.**

### 방향

1. `ManualExplorationUI.ui`의 노드·엣지를 동적 생성 + 풀링으로 전환.
2. 다른 대형 `.ui`의 반복 슬롯 비율을 먼저 측정한 뒤 대상을 판단한다.
3. **`.ui`는 UIBuilder 경유. 직접 JSON 편집·grep 금지.**
4. `UI_STATIC_SLOT_BUDGET`을 카운터 → 실패로 승격하고 기준선을 하향한다.

### 완료 판정

- `uiEntityMax` / `manualExplorationUiEntities` 감소 + 기준선 하향.
- `audit_ui_qa` 통과 유지.
- Play에서 해당 화면 동작 확인 (노드 렌더 / 클릭 / 풀 재사용).

---

## 17. 매 단계 보고 형식 (고정)

이 형식을 벗어난 보고는 검증되지 않은 것으로 취급한다.

```
### <W번호> <작업명>  (커밋 <sha>)

작업 전 빌드 에러: N건
작업 후 빌드 에러: M건
(엔진 파일 무변경 커밋이면: "엔진 파일 무변경 → Maker 검증 면제(§0.3)")

게이트: ok=<true|false>  failures=<n>  warnings=<n>
지표 변화:
  <지표명> <이전> → <이후>     (해당 작업이 움직인 지표만, 숫자로)
경고 유지 중인 지표 (눈으로 지키는 값):
  ROLE_DEPENDENCY 0 / fallback 0 / <해당 작업 관련>

Play normal 로그: 총 <n>건, Error <n>건, Warning <n>건
  ProjectReady: <확인|미확인>
  대상 클래스 등록 프로브: <클래스명> <확인|미확인>

변경 파일: <목록>
판단·기각 근거: <있으면>
```

---

## 18. 부록 — 유용한 헬퍼 (`.builder-work/`, gitignore됨)

| 헬퍼 | 용도 |
|---|---|
| `run.cjs "<cmd>"` | 셸 명령 실행, 결과는 `out.txt` |
| `commit.cjs` + `msg.txt` | 커밋 (스테이징은 별도로 `git add` 필요) |
| `sum.cjs [경고접두어]` | `out.txt`의 감사 JSON 요약 → `summary.txt` |
| `hotpath.cjs` | F8/F1 파일별 실측 → `hotpath.txt` |
| `renamelist.cjs` | F2-2 이름/역할 불일치 목록 → `renamelist.txt` |
| `roleq.cjs <문자열…>` | `class_roles.csv` 행 필터 → `roleq.txt` |
| `rolediff.cjs` | `class_roles.csv` 역할 열 변경 여부 비교 |
| `lc.cjs <상대경로…>` | 파일 줄 수 → `lc.txt` |
| `find.cjs <파일> <정규식>` | 단일 파일 정규식 검색(괄호로 감쌀 것) |
| `callers.cjs <메서드…>` | 호출부 색출 |
| `dropmethods.cjs <파일> <메서드…>` | 메서드 블록 안전 삭제 (부분 편집) |
| `sizes.cjs [ROLE]` | 역할별 클래스 크기 → `sizes.txt` |
| `hashes.cjs` | 결정론 핀 해시 계산 |

새 헬퍼를 추가해도 좋다. `tools/msw/`에 넣으면 `GATE_SCRIPT_UNWIRED`에 걸리므로 **반드시
`.builder-work/`에 둔다.**

---

## 19. 원본 계획서와의 관계 · 갱신 의무

각 W항목을 마칠 때 `Docs/Architecture_Improvement_Plan.md`의 대응 절을 **같은 커밋에서** 갱신한다.

| W | 갱신할 원본 절 |
|:--:|---|
| W1 | §9.6(i)-2 → 해소, §9.6(j) push 상태 |
| W2·W3 | §9.6(i)-1 표의 `Combat/` `Exploration/Auto/` 행 → 완료 |
| W4 | §9.4에 학습 항목 15번 추가 ("예산 검사 없는 지표는 기록값일 뿐이다") |
| W5 | §5 Phase 2 잔여 (fixture), §4 F11 완료 판정 |
| W6 | §5 Phase 2 잔여 (ValidationResult), §2 F4 완료 판정 |
| W7 | §5 Phase 1 잔여, §2 F1 완료 판정 |
| W8 | §5 Phase 3 잔여, §2 F3 완료 판정 |
| W9 | §5 Phase 4, §2 F8 완료 판정 |
| W10 | §4 F15 (PlayerResource 행) |
| W11 | §2 F5 완료 판정, §5 Phase 5-후속 |
| W12 | §2 F2 완료 판정, §5 Phase 5-2 |
| W13 | §4 F15 (코덱 행), §5 Phase 5-5 |
| W14 | §2 F7 완료 판정, §5 Phase 4-4 |

---

## 20. W13 진행 기록 (2026-07-28) — 산정 수단 구축 당시 기록 (현 상태는 §31)

### 전제 조건 (W5 잔여 1) — 충족

`DomainFixtureData.csv` 48~51행에 Iterative/Legacy 왕복 fixture 4건이 이미 있었다.

### 조사 결과 — §15-2가 우려한 대로 산정 수단은 부재했다

`codec_sunset_status.cjs`는 CSV 정책값과 파일 유무만 읽는 정적 스캐너다. 런타임은
`CODEC_REWRITE_OK`(rewrite가 **발생한** 쪽)만 로그로 남기고, "이미 현행 코덱이라 rewrite가
불필요했던" 쪽은 마커가 없어 **분모가 없으므로** 비율 산정이 원리적으로 불가능했다.

### 조사 중 발견한 설계 결함 — `needsRewrite`가 두 의미를 뒤섞고 있었다

`PersistencePayloadCodecLogic:116`의 `needsRewrite = true`는 "레거시 코덱으로 저장됨"이 아니라
"래퍼 없는 평문 JSON으로 저장됨"이고, 122·139행이야 진짜 레거시다. sunset이 가리키는 것은
후자뿐인데 둘이 같은 플래그를 공유했다. 이 상태로 집계하면 평문 프로파일이 레거시로 **오집계**되어
완료율이 실제보다 낮게 나온다 — 사용자 합의하여 이번에 함께 고쳤다.

### 구현 3단계

1. **`rewriteReason` 분리** — `NONE` / `UNWRAPPED` / `LEGACY_CODEC` / `LEGACY_ITERATIVE`
   + `IsLegacyRewriteReason()`. 기존 `needsRewrite`는 하위호환으로 유지(호출부 3곳 미변경).
2. **분모 마커** — `DecodePayloads`가 `legacyKeys` / `unwrappedKeys` / `cleanCount`를 집계하고,
   `PlayerDBManagerComponent:LogCodecProfileCensus`가 로드 성공 프로파일당 1행 기록:
   `DE-PERSIST CODEC_PROFILE_CENSUS state=... keys=N legacy=N unwrapped=N clean=N legacyKeys=...`
3. **집계기 신설** — `tools/msw/codec_rewrite_completion.cjs`
   (분모 = census 행 수, 분자 = `legacy=0` 행 수, `completionBp` floor 연산).
   `regressionScripts`에 배선 + 자동감지 정규식에 `_completion\.cjs$` 추가
   (`_completion`은 기존 4개 접미사에 걸리지 않아 조용히 미배선될 수 있었다).
   `codec_sunset_status.cjs`에 `measurementAvailable` 보고 +
   `SUNSET_ENABLED_WITHOUT_REWRITE_MEASUREMENT` 실패 규칙 신설.

### 실증 3건 (임시 위반 삽입 → 실패 확인 → 되돌림)

- 배선 제거 → `GATE_SCRIPT_UNWIRED:codec_rewrite_completion.cjs` 검출.
- sunset ON + 수단 부재 → `SUNSET_ENABLED_WITHOUT_REWRITE_MEASUREMENT` 검출.
- 3행 토이 census(1건은 `unwrapped=1 legacy=0`) → `completionBp=6666`.
  평문 rewrite가 sunset을 막지 않음을 수치로 확인 = 결함 수정이 산정에 반영됨을 증명.

### 산정 상태 (이 세션 표본)

`profilesSampled=1  legacyPendingProfiles=0  completionBp=10000`

그러나 **단일 상자 1건 표본이다.** 집계기가 `measurement=LOG_DERIVED_SAMPLE` + `caveat`로
명시하도록 하드코드해 둔 이유가 이것이다. 운영 전수 산정은 DataStorage 집계가 필요하고
크레딧 과금 대상이라 별도 판단이 필요하다.

### 잔여 (이 항목을 닫기 전에 필요한 것)

- 다수 상자·다수 세션 census 표본 확보 → `completionBp >= 9900` 확인.
- 그 다음에서야 `LEGACY_CODEC_SUNSET_ENABLED=1` (§15 순서 3~5).
  플래그 전환은 되돌리기 어렵고 **사용자 확인을 받아야 한다.** 이번 세션은 사용자 지시로
  산정 수단만 구축하고 플래그는 건드리지 않았다.

### ⚠ 게이트 기준선 주의 — 이 문서 §1이 낡았다

작업 전 실측은 `ok=true failures=0 warnings=136`이 아니라
**`ok=false failures=10 warnings=7`** 이다. 원인은 `audit_baseline.json`에 W7~W9의
**종료 목표치가 선반영**된 것이다 (`selfInjectionParamMax`/`WriteMax`/`AnyWriteMax` 모두 **0**,
`methodLineBudgetFailThreshold` **80**, `silentValidationBailGapMax` **0**).
따라서 §0.3-1(`ok=true, failures=[]`)은 W7~W9 완료 전에는 **구조적으로 충족 불가능**하다.
W13은 사용자 합의하여 **델타 판정**(작업 전 10건과 동일 · 신규 실패 0건)으로 진행했다.

동시에 `hotPathCatalogLookup` 242→36, `methodLineBudgetMax` 378→80 등
**W8·W9는 상당 부분 진행된 것으로 보인다. §1 기준선 전수 재실측이 시급하다.**

### 검증 (§0.3)

- 작업 전 빌드 에러: **0건** / 작업 후 빌드 에러: **0건** (build 로그 376건 전량 `logType=Info`;
  LIA 1113/1114/1115는 크로스 스크립트 참조 정적분석 오탐).
- Play normal 로그 **163건, Error 0건, Warning 0건**.
- `DE-ARCH PROJECT_READY source=MANIFEST_AND_TYPED_CATALOGS` 확인.
- `DE-TEST DOMAIN_FIXTURE_OK cases=60 failed=0` (57→60; 신규 2건 + 기존 1건 강화).
- `DE-PERSIST CODEC_PROFILE_CENSUS state=REWRITE_COMPLETE keys=8 legacy=0 unwrapped=0 clean=8`
  — 신설 마커가 실제 Play에서 발생함을 확인. 이 로그로 집계기를 돌려 `completionBp=10000` 산출.
- 게이트: `ok=false failures=10 warnings=7` (신규 0 / 해소 0 = 델타 판정 통과).

### 변경 파일

`PersistencePayloadCodecLogic.mlua` · `PersistenceDomainRegistryLogic.mlua` ·
`PlayerDBManagerComponent.mlua` · `TestingFixtureRunnerLogic.mlua` · `DomainFixtureData.csv` ·
`tools/msw/codec_rewrite_completion.cjs`(신설) · `tools/msw/codec_sunset_status.cjs` ·
`tools/msw/audit_release.cjs`

---

## 21. 기준선 전수 재실측 (2026-07-28, `e03721a`) — **§1을 대집하는 정본**

> ⚠ **§1은 낙았다.** §1은 `ok=true failures=0 warnings=136`을 적었지만 재실측은
> `ok=false failures=10 warnings=7`이다. 새 작업자는 **이 §21을 정본으로 사용하라.**
> §1은 이후 커밋의 변화 추적을 위해서만 남긴다.

### 21.1 게이트 실측

```
node tools/msw/audit_release.cjs
  ok=false  failures=10  warnings=7
  architecture = { classes:268, edges:1164, mutual:1, scc:1, applicationPeerEdges:0,
                   layerViolations:0, facadeBackReferences:0, oversizedClasses:4,
                   augmentedEdges:1183, augmentedMutual:3, augmentedScc:2 }
```

§1 대보 변화: classes 264→268, edges 1112→1164, **mutual 0→1, scc 0→1,
oversizedClasses 0→4** (새로 생긴 구조 위반), augmentedMutual 5→3, augmentedScc 3→2 (개선).

### 21.2 phase0 metrics — 예산 보유 지표

| 지표 | 실측 | 기준선 | 상태 |
|---|---:|---:|---|
| `selfInjectionParam` | **102** | 0 (Max) | ❌ 초과 → 게이트 실패 |
| `selfInjectionWrite` | **700** | 0 (Max) | ❌ 초과 → 게이트 실패 |
| `selfInjectionAnyWrite` | **182** | 0 (Max) | ❌ 초과 → 게이트 실패 |
| `hotPathCatalogLookup` | 36 | 36 (Max) | ok — **W9 사실상 달성**(242→36) |
| `methodLineBudgetMax` | 80 | 80 (FailThreshold) | ok — **W8 사실상 달성**(378→80) |
| `methodLineBudgetOver80` | **0** | 0 | ok — §1의 112건은 해소됨 |
| `silentValidationBailGap` | **-23** | 0 (GapMax) | ok — **W6 목표 초과 달성** |
| `silentValidationBail` | 106 | 55 (기록) | — (§1의 309에서 대폭 감소) |
| `silentValidationDiagnostics` | 129 | 129 (기록) | — |
| `edgeCountStripped` | 1164 | 1158 (기록) | 예산 검사 없음 |

**핵심 결로**: `audit_baseline.json`에 **W7·W8·W9의 종료 목표치가 선반영**되어 있다.
W8·W9·W6는 지표가 이미 목표에 도달해 통과하지만, **W7은 예산이 0으로 미리 내려있어
잔여 102/700/182건이 그대로 실패로 집계된다.** 이것이 §0.3-1(`ok=true`)을
**W7 종료 전에는 구조적으로 충족 불가능**하게 만드는 진짜 원인이다.

### 21.3 실패 10건 성질별 분룬

| 분룬 | 건수 | 내용 | 담당 W항목 |
|---|:--:|---|---|
| **예산(self-injection)** | 3 | `PARAM:102` / `WRITE:700` / `ANY_WRITE:182` (모든 limit=0) | **W7** |
| **클래스 크기** | 4 | `HeadlessCombatUnitTargetLogic` 635/600 · `AutoExplorationPolicyCatalogLogic` 859/850 · `ManualExplorationRunDomainLogic` 603/600 · `ExpeditionMaintenanceGrowthItemPolicyLogic` 549/450 | **W8 잔여**(신설) |
| **구조(순환)** | 2 | `ResourceEconomyCatalogLogic <-> ResourceEconomyCatalogSupportLogic` (MUTUAL + SCC) | **W7 계열**(신설) |
| **역할 의존** | 1 | `LOADER->SUPPORT: ExplorationRuleCatalogLoaderLogic -> ...LoaderSupportLogic` | **W6 계열**(신설) |

주의: 뒤의 7건은 §1 시점에 **없었다.** `mutual 0→1`, `oversizedClasses 0→4`가 그것이다.
즉 §1 이후 커밋들이 W8·W9를 진헉시키면서 **새 위반을 만들었다.**
(`52b312e`의 208파일 일괄 치환 · `c6e9c33`의 W10·W11·W12 연속 작업이 유력 원인.)

### 21.4 W항목 상태 재판정

| W | 계획서 상태 | 재실측 판정 |
|:--:|---|---|
| W1 | 미추적 | — (push 상태 별도 확인 필요) |
| W2·W3 | 미추적 | **미확인** — `Combat/Domain/` `Exploration/Auto/Domain/` 실재 여부 재조사 필요 |
| W4 | 미추적 | **사실상 해소** — `silentValidationBailGapMax`가 0으로 잡혀 있으므로 예산 검사 신설됨 |
| W5 | 미추적 | **해소** — fixture 60건 (계획서 목표 30건 초과, W13 전제 통과) |
| W6 | 미추적 | **지표는 달성**(gap -23) — 단 `ROLE_DEPENDENCY` 1건 잔여 |
| W7 | 미추적 | **미해소 — 게이트 실패 3건의 진짜 원인. 추적 실패 항목 1순위** |
| W8 | 미추적 | **지표는 달성**(378→80, over80 0) — 단 `CLASS_LINE_BUDGET` 4건 신설 |
| W9 | 미추적 | **달성** (242→36, 목표 50 이하) |
| W10·W11·W12 | 완료 | 완료 유지 |
| W13 | 미추적 | **완료** (§31) — 플래그 ON, 레거시 구현 제거, Maker `LOAD_OK` |
| W14 | 미추적 | **완료** — 799→123, 동적 풀 재사용·Maker 검증·실패 게이트 (§29) |

### 21.5 이 재실측이 바꾸는 사실

1. **다음 작업은 W14가 아니라 W7이다.** W7이 게이트 실패 3건을 단독으로 지키고 있어
   그것이 해소되기 전엔 어느 커밋도 §0.3-1을 추족할 수 없다(=모든 후속 작업이 델타 판정을 사용해야 함).
2. **W8·W9는 "진행 중"이 아니라 "지표 달성 + 신설 잔여"로 재정의해야 한다.**
   계획서 §10·§11의 작업 목록(378→200→150→80 단계, 242→50)은 이미 무효하다.
   대신 `CLASS_LINE_BUDGET` 4건이 새 작업 단위다.
3. **기준선을 오리는 것은 금지(§0.4-5)이므로, 선반영된 0을 되돌리지 않는다.**
   W7을 실제로 수행해 102/700/182를 0으로 내리는 것이 유일한 정답이다.
4. **§1의 수자를 인용하는 모든 기사는 재검사 대상이다** — §0.2-3이 직접 지적한 사고 유형이
   이 문서 자심에서 다시 발생했다.

> 워킹트리의 UI `ResetSession` 수정 18파일은 사용자 지시에 따라 이번 작업과 분리해 그대로 두었다.
> 커밋 시 위 8개 파일만 골라 스테이징해야 한다.

전부 마치면 원본 계획서 §5 Phase 0~5 + §9 Phase R이 모두 닫힌다.
그 시점에 원본 계획서를 `Docs/Archive/`로 옮기고 이 문서도 함께 닫는다.

---

## 22. W7 일부 · W8 잔여 4건 진행 (2026-07-28) — 게이트 failures 10 → 6

§21에서 분류한 실패 10건 중 4건을 해소했다. 커밋 4개, 모두 §0.3 검증 1단위 완주.

| 커밋 | 대상 | 결과 |
|---|---|---|
| `4b81a47` | ResourceEconomyCatalog 상호의존 | `MUTUAL`+`SCC` 2건 해소 (mutual 1→0, scc 1→0) |
| `92b5975` | GrowthItemPolicy 548→450 | 초과폭 98 → 1 (게이트 계수 451) |
| `86d1b40` | AutoExplorationPolicyCatalog 859→705 | `CLASS_LINE_BUDGET` 해소 |
| `b53fff9` | ManualExplorationRunDomain 603→485 | `CLASS_LINE_BUDGET` 해소 |

### 22.1 공통 판단 규칙 (4건 모두 동일 적용)

1. **역할 재분류로 예산을 피하지 않았다.** GrowthItemPolicy는 이름이 `PolicyLogic`이지만
   W12가 의도적으로 PRESENTATION으로 판정한 클래스다(같은 폴더 4개 전부 동일 판정).
   POLICY(750)로 바꾸면 즉시 통과하지만 §0.4-5의 우회이므로 실제 분할을 택했다.
2. **외부 호출부 0건인 메서드만 옮겼다.** 후보 전수를 grep해 두 파일 밖 호출이 없음을
   확인한 것만 이동 → 공개 표면 변경이 아니므로 §0.4-8(1커밋 1클래스) 비대상.
3. **애노테이션 전수 검사를 매 건 실행했다** (이유는 22.2).
4. **런타임 프로브로 "옮긴 코드가 실제로 불린다"를 수치 확인했다.** 에러 없음은 증거가
   아니다(§0.2). 예: `59+71+6 = 136`이 실제 로드 `scalars=136`과 일치 /
   `envBuilt=true keys=17 hiddenBoss=true bossSession=true`(3개 위임 순차 호출 확인).

### 22.2 ⚠ 작업 중 낸 사고 2건 — 둘 다 기존 규칙이 잡았다

**(1) 애노테이션 유실 → 자체 검사기가 검출.**
AutoExplorationPolicyCatalog 블록 추출 시 삭제 범위가 한 줄 밀려 `GetRequiredScalarIds`의
`@ExecSpace("ServerOnly")`가 사라졌다. §0.4-1이 경고한 "애노테이션 규약 훼손"이다.
이후 모든 건에서 **"method 선언의 직전 줄이 `@`로 시작하는지"** 전수 검사를 돌렸고,
HeadlessCombat 작업에서 `IsBetterTarget` 1건을 같은 방식으로 또 잡았다.
추출 스크립트에도 대상 메서드명 존재 + 인접 메서드 미포함 assert를 넣었다.

**(2) 결정론 게이트 위반 → 전량 원복.**
`HeadlessCombatUnitTargetLogic`(635/600)에서 party-unit 조립 5개를 분리하려 했다.
rng 호출 0건을 확인해 안전하다고 판단했으나 커밋 전 게이트가 3건을 동시에 올렸다:

```
MUTUAL_DEPENDENCY:HeadlessCombatPartyUnitBuildSupportLogic<->HeadlessCombatUnitTargetLogic
DEPENDENCY_SCC:   (같은 쌍)
COMBAT_REGRESSION_FAILED   ← sourcePin != authoredPin
```

원인 두 겹이다. ① 옮긴 `AppendPartyUnits`가 원본에 남은 공개 메서드 `ResolvePartyProfile`을
호출해 **W7에서 막 고친 것과 똑같은 형태의 상호의존**을 새로 만들었다.
② `combat_regression.cjs`가 전투 소스 지문(`sourcePin`)을 감시하는데 파일 분할 자체가
지문을 바꿨다 — **rng 호출이 없어도 소스 구조가 replay 계약의 일부였다.**

`git checkout HEAD` + 신설 파일 삭제로 전량 원복, 게이트 failures 6 복귀를 확인했다.

### 22.3 남은 실패 4건

| 실패 | 성격 | 판단 |
|---|---|---|
| `SELF_INJECTION_*` 3건 (102/700/182, limit=0) | **W7 본체** | 미착수. 게이트 실패의 주력 |
| `ROLE_DEPENDENCY:LOADER->SUPPORT` | W6 계열 | 미착수(작은 건) |
| `CLASS_LINE_BUDGET:HeadlessCombatUnitTargetLogic` 635/600 | **결정론 위험 구역** | **사용자 판단으로 남긴다**(22.4) |
| `CLASS_LINE_BUDGET:ExpeditionMaintenanceGrowthItemPolicyLogic` 451/450 | 1줄 | 후보 3개가 모두 공개 표면. 압축 트릭은 §0.4-6 위반 |

### 22.4 HeadlessCombatUnitTargetLogic 재시도 시 선행 조건 3개

줄 수 감소만으로는 부족하고 아래를 함께 만족해야 한다.

1. 옮긴 메서드가 원본의 어떤 공개 메서드도 호출하지 않아야 한다.
   `ResolvePartyProfile` / `BuildReadinessSnapshots` / `BuildUnits`는 외부 호출부가 있어
   원본에 남아야 하므로, 이들을 쓰는 메서드를 옮기면 즉시 순환이 된다.
2. **`combat_regression.cjs`의 `authoredPin` 재생성 절차가 필요하다.** 지문이 소스 구조에
   의존하므로 분할과 동시에 pin을 갱신해야 하는데, 그 갱신이 정당한지(결정론이 실제로
   보존됐는지) 증명하는 방법이 이 문서에 없다. **이것이 진짜 선행 과제다.**
3. `CombatDeterminismFixtureLogic.RunDiagnostics`를 명시 실행해 6개 시나리오 지문이
   분할 전후 동일함을 확인해야 한다.

2번 없이 pin만 새로 찍는 것은 §0.4-5(기준선을 올려 통과)와 같은 성질의 회피다.
따라서 **이 항목은 열어 둔다.**

### 22.5 검증 (4개 커밋 공통)

- 작업 전 빌드 에러 **0건** / 작업 후 빌드 에러 **0건**
  (build 로그 376→390건, 전량 `logType=Info`. 신규 `LIA 1113`은 크로스 스크립트 참조 오탐)
- Play normal 로그 163~172건, **Error 0 / Warning 0**
- `DE-ARCH PROJECT_READY` 매 건 확인 · `DE-TEST DOMAIN_FIXTURE_OK cases=60 failed=0` 유지
- 신설 Support 4개 전부 `..._SUPPORT_READY` 로그로 등록 확인
- 게이트: `ok=false failures=6` (기준선 10 대비 **-4**, 신규 실패 0건)

---

## 23. W7 UI Support concrete typing continuation (2026-07-28)

### Status

- ✅ `ManualExplorationEncounterScenePresenterLogic`의 `any` facade 3개를 `ManualExplorationUILogic`으로 구체화했다.
- ✅ `ExpeditionMaintenanceInteractionSupportLogic`의 `any` view 3개를 `ExpeditionMaintenanceUILogic`으로 구체화했다.

두 파일 모두 호출부가 해당 facade 타입만 전달함을 확인했으며, 메서드 본문·호출 순서·상태 변경은 수정하지 않았다.
2026-07-28 Refresh 실측에서 기존 `ClaimManual`의 `LEA 1103` 4건만 유지되고 신규 Error는 0이었다.
이 6개 파라미터는 검출기가 집계하는 self-injection 이름 패턴이 아니어서
`SELF_INJECTION_PARAM` / `SELF_INJECTION_ANY_WRITE` 수치는 77 / 5로 변하지 않았다.

> ⚠ **2026-07-28 추가**: 이 6줄은 **아직 Maker 빌드 검증을 통과하지 않았다.** §24 작업 중
> `git checkout HEAD -- RootDesk/`로 이 WIP이 함께 소실되어 수동 복원했고, 복원 후의 빌드는
> 아직 돌리지 않았다. 다음 작업자는 **§24를 읽고 나서 이 6줄부터 §0.3으로 검증**할 것.
> 대상 타입이 `@Logic`이므로 §24가 밝힌 `LEA 4002`/`LEA 1103` 함정에는 해당하지 않을 것으로
> 보이지만, **추정이며 실측이 아니다.**

---

## 24. W7 `any` 전면 제거 시도 → **실패 판정** (2026-07-28)

### 결론 (먼저)

**`selfInjectionParam` / `selfInjectionWriteMax`의 `limit=0`은 달성 불가능한 기준선이다.**
남은 `any` 파라미터의 대다수는 게으름이 아니라 **mlua 타입 시스템이 강제한 것**이며,
구체 타입으로 바꾸면 **Maker 빌드가 깨진다.** 이 항목을 "0으로 만들기"로 계속 추적하면
다음 작업자도 같은 함정에 빠진다.

### 시도한 것

§9(W7)의 지시대로 `any`를 구체 타입으로 교체했다.

| 대상 | 교체 |
|---|---|
| `ExplorationSettlementApplicationLogic` / `GrowthApplicationLogic` / `SettlementLogic` | `any` → `PendingJobComponent` / `PlayerResourceComponent` / `PlayerInventoryComponent` / `CharacterDataComponent` / `RunHistoryComponent` |
| `_DataService:GetTable()` 유래 핸들 41건 | `any` → `UserDataSet` (`Environment/NativeScripts/Misc/UserDataSet.d.mlua`에 실존 확인) |

`PendingJobSupportLogic`에 이미 구체 컴포넌트 타입 선례가 있어 안전하다고 판단했다.

### 정적 게이트는 개선됐다

| 지표 | 전 | 후 |
|---|---|---|
| `selfInjectionAnyWrite` | 5 | **0** |
| `selfInjectionParam` | 77 | **16** |
| failures | 6 | **4** |

애노테이션 전수 비교(`.builder-work/annotcheck.cjs`) 통과, 메서드 유실 0, 본문 라인 미변경.

### 그런데 Maker 빌드가 깨졌다 — 이것이 §0.2-1이 경고한 바로 그 사고다

| | build 로그 | Error |
|---|---|---|
| 작업 전 | 390 | 4 (→ §24.1로 정정) |
| 작업 후 | 448 | 34 |

원인은 **`UserDataSet` 파라미터 선언** 하나만 입증됐다 (§24.1 단일 통제 시험):

```
LEA 4002  AllianceCatalogLogic / LoadAllianceRules / ruleData     ← 재현 확인
```

**`UserDataSet`은 유저 메서드 파라미터로 선언할 수 없다** (`LEA 4002`).
`@Misc` / `---@sealed` 타입이므로 `Misc/UserDataSet.d.mlua`에 존재하고
`_DataService:GetTable()`의 정식 반환형이지만, 시그니처에는 못 쓴다.
→ **DATASET_PURE 51건은 언어가 강제하는 `any`가 맞다.**

### 24.1 ⚠ 자기정정 — "작업 전 Error 0"은 오기었다

이 섹션을 재검증하려고 **`LoadAllianceRules` 한 건만** `UserDataSet`으로 바꿔
`refresh` 한 단일 통제 시험을 돌렸다. 결과:

| | Error 상세 |
|---|---|
| **시험 전 (HEAD, RootDesk 깨끗)** | `LEA 1103` ×4 @ `ClaimManual:34` — **이미 존재** |
| 시험 후 | 위 4건 + `LEA 4002` ×1 (삽입한 것) |

해당 파일은 `git diff` 깨끗이고 `ResumeAll`은 HEAD에서 `any` 선언이다.
즉 `ClaimManual:34`의 `LEA 1103` 4건은 **내 변경과 무관하게 HEAD에 이미 있는
기존 에러**다. (`owner:GetComponent("script.PlayerResourceComponent")` 결과를
`ResumeAll(any ...)`에 넘기는 지점 — 거기서 컴포넌트가 직접 지적된다.)

정정 3가지:

1. 이 문서 여러 곳의 "**작업 전 빌드 에러 0건**"(§22.5 포함)은 **틀렸다.**
   `build` 로그 391건 중 `logType=Error`가 **4건** 있다. 이전 세션들은
   이를 "전량 Info"로 오분류했을 가능성이 크다.
2. 따라서 "34건 생산" 중 **실질 신귀 건수는 재산정 필요**하다.
   기존 4건은 항상 포함되어 있었기 때문이다.
3. **`LEA 1103`(유저 `@Component` 파라미터)는 이번에 재현되지 않았다.**
   전체 트리에 구체 Component를 파라미터로 쓴 메서드는 **0건**이다.
   따라서 "유저 Component는 파라미터로 불가"는 **아직 미증이며,
   입증된 것은 `UserDataSet` 하나뿐이다.** OTHER 26건의 처리 가능성은 열려 있다.

**이 정정은 §0.2-1을 다시 입증한다** — 내 직전 기록조차 재실잡 없이 쓰여 틀렸다.
다음 작업자는 **§23 WIP 검증 전에 HEAD Error 4건을 먼젌 기록하고
그것을 기준으로 델타 판정할 것.**

### 24.2 HEAD Error 4건의 정체 — **W7과 반대 방향의 미수정 부채**

4건을 전수 추적해 지점을 특정했다.

```
ExplorationSettlementApplicationLogic.mlua:142  (ClaimManual methodLine 34)
  local settlement = _SettlementLogic:ResumeAll(data.run, resources, inventory, characters, history)

SettlementLogic.mlua:375
  method table ResumeAll(table run, any resources, any inventory, any characters, any history)
```

`LEA 1103`으로 보고된 4개의 이름은 `ResumeAll`의 4개 인자와 **정확히 일치**한다:
`PlayerResourceComponent` / `PlayerInventoryComponent` / `CharacterDataComponent` /
`RunHistoryComponent`. 모두 `owner:GetComponent("script.X")`의 결과다.

**통제 시험:** `ResumeAll`의 4개 파라미터를 `any` → `Component`로 바꿔 refresh.

| | 결과 |
|---|---|
| `any` (HEAD) | 391 logs / `LEA 1103` ×4 |
| `Component` | 391 logs / `LEA 1103` ×4 — **완전 동일** |

→ `any`도 `Component`도 이 4건을 해소하지 못한다. 원복했다.

**해석:** `GetComponent()`의 정적 반환형은 추상 `Component`인데, 엔진이 인자의
**런타임 구체 타입을 보고** 이를 파라미터 선언과 대조하며 경고하는 상황으로
보인다. 즉 **파라미터 타입을 넣는 방향으로는 닫힐 수 없는 계역**이다.
진정한 해소는 호출부가 추상 `Component`를 넘기는 구조 자신을 없에는 것 —
예: `ResumeAll(table run, table domains)`처럼 **명시적 도메인 번들 `table`로 반전**하거나,
`PersistenceUnitOfWork`가 이밌 보유한 핸들을 지나가는 식이다.

**주의 — W7은 이 4건을 어떤 방향에서도 상쇄하지 않는다.**
§24의 "`any`를 구체 타입으로 바꾸면 빌드가 깨진다"는 `UserDataSet`에만 해당하며,
이 4건은 **`any`이든 `Component`이든 동일하게 남는 별개의 부채**다.
독립 항목으로 분리해 다뤄야 한다 (→ W15 제안).

### 왜 §23은 통했고 이쪽은 안 되는가

§23의 대상은 `ManualExplorationUILogic` / `ExpeditionMaintenanceUILogic` — **`@Logic`**이다.
`@Logic`은 싱글턴 참조로 직접 전달되므로 구체 타입이 합법이다.
따라서 **§23의 패턴은 `@Logic` facade에만 확장 가능하고, Catalog/Application 계열
(`UserDataSet`·`@Component` 취급)에는 확장할 수 없다.**

### 다음 작업자에게 남기는 판정 — 기준선 정의 자체가 틀렸다

`limit=0`은 "`any`가 0이어야 한다"는 규범에서 나왔지만, 검출기가 **언어가 강제하는 `any`와
게으른 `any`를 구분하지 않는다.** 실제로 남은 77건의 대부분은 전자다.

**산정 증거 (`.builder-work/anyinv.cjs`, 77건 전수 분룬):**

| 분룬 | 건수 | writes>0 | 판정 |
|---|---:|---:|---|
| **DATASET_PURE** (`GetCell`/`GetRowCount`만 사용) | **51** | 0 | §24.1로 **언어 제약 입증** → 제외 대상 |
| OTHER (도메인 메서드 호출) | 26 | 5 | **미증** — 개별 판정 필요 |

권장 조치 — **검출 대상 정의를 고친다 (DATASET_PURE 51건만):**

1. `audit_mlua_extract.cjs`가 **바디가 `GetCell`/`GetRowCount`/`GetColumnCount` 등
   `UserDataSet` 표면만 사용하는 `any` 파라미터**를 `any` 부채에서 제외
2. 제외를 자동 판단에 맡기지 말 것 — `polling_allowlist.csv`의 전례를 따라
   `dataset_param_allowlist.csv`(className,method,param,reason)로 **명시 등록**하고,
   `POLLING_ALLOWLIST_STALE`과 동일한 **STALE 검사**를 달 것.
   (등록된 `any`가 사라지면 게이트가 알려서 부채가 조용히 사라지는 것을 막는다.)
3. **OTHER 26건은 제외하지 말 것** — §24.1에 의해 미증이다. 이 26건이 W7의
   진짜 잔여이며, `@Logic` 대상은 §23 패턴으로 처리 가능하다.
4. 제외 후 실측값으로 `selfInjectionParam` 기준선 재설정 (**77 → 26 예상**)

이는 §0.4-5(기준선을 올려 통과)와 **성질이 다르다.** 기준선을 완화하는 것이 아니라
**측정 대상 정의 오류를 고치는 것**이다. 구분 근거로 `audit_mlua_extract.cjs:145-147`의
검출기 자체 주석(typed/table 쓰기는 게이트 숫자에서 빠져야 한다고 명시)을 인용할 수 있다.

단, **이 조치는 게이트 배선 변경이므로 착수 전 사용자 승인을 받을 것.**
(이번 세션에서 사용자는 "게이트 배선을 narrow 지표로 옮기는" 대안을 명시적으로 거부했고,
대신 "문서를 고치는 쪽"을 선택했다. 위 3단계는 그 결정에 따른 기록이며 실행 승인은 아니다.)

### 부수 성과 1건 — `ROLE_DEPENDENCY` 해소 (유일하게 남긴 변경)

`tools/msw/role_dependencies.csv`의 `LOADER` 행에 `SUPPORT` 추가.

- `ExplorationRuleCatalogLoaderSupportLogic`은 `_ValidationResultLogic`(UTIL)만 참조하고
  호출자는 자기 Loader 하나뿐임을 확인
- **`LOADER` 외 모든 역할이 이미 `SUPPORT`를 허용**하고 있어 누락 버그로 판정
- 임시로 `LOADER→UI` 위반을 삽입해 **규칙이 여전히 발동함을 실증**한 뒤 되돌림
- 엔진 파일 미변경 → §0.3 Maker 검증 면제

→ failures 5 → **4**

### 이 세션에서 낸 사고 2건 (둘 다 기존 규칙이 잡았다 — §22.2와 같은 패턴)

1. **`COMBAT_REGRESSION_FAILED`** — `Combat/Catalog/` 3파일을 수정했더니 `sourcePin`이 깨졌다.
   `sourcePin`은 `Combat/` **전체**를 해시한다. §22.4에 따라 핀 재생성은 금지된 우회이므로
   해당 3파일만 `git checkout HEAD --`로 원복 → `ok=true` 복귀 확인.
   **교훈: `Combat/` 하위 어떤 파일이든 손대면 결정론 핀이 깨진다.**
2. **미커밋 WIP 소실** — `git checkout HEAD -- RootDesk/`로 전량 원복할 때 §23의 미커밋
   변경 2파일이 함께 날아갔다. 6줄을 수동 복원해 `git diff`로 동일함을 확인했다.
   **교훈: 전량 원복 전 `git stash` 또는 `git diff > patch`를 먼저 남길 것.**

### 잔여 게이트 실패 (원복 후 실측)

```
failures 5
 - SELF_INJECTION_PARAM_BUDGET:77:limit=0        ← §24 판정: 정의 오류. 위 3단계 필요
 - SELF_INJECTION_WRITE_BUDGET:700:limit=0       ← 동일 (700 중 518=table, 177=구체타입)
 - SELF_INJECTION_ANY_WRITE_BUDGET:5:limit=0     ← 동일 (5건 전부 @Component 전달)
 - CLASS_LINE_BUDGET:HeadlessCombatUnitTargetLogic:635/600      ← §22.4로 열어 둠
 - CLASS_LINE_BUDGET:ExpeditionMaintenanceGrowthItemPolicyLogic:451/450
```

`ROLE_DEPENDENCY`가 빠져 6→5, 그 상태에서 `role_dependencies.csv` 변경 적용 시 4.

### 재사용 가능한 도구 (`.builder-work/`, gitignore됨)

| 파일 | 용도 |
|---|---|
| `wtally2.cjs` | 파라미터 타입별 self-injection write 집계 (700의 내역 분해) |
| `dscheck.cjs` | `any` 파라미터를 DATASET / OTHER로 분류 |
| `dsfix.cjs` | 선언부만 일괄 재타이핑 (본문 미변경) |
| `annotcheck.cjs` | **§22.2 애노테이션 유실 방지** — HEAD 대비 메서드별 애노테이션 비교 |
| `errsum.cjs` | 빌드 로그 severity 요약 |

---

## 25. W15 — `ResumeAll` Component 전달 계약 제거 (2026-07-28) — **완료**

### 원인

§24.2의 기존 Maker build Error 4건은 모두
`ExplorationSettlementApplicationLogic:ClaimManual`이 `GetComponent("script.X")`로 얻은
네 Component를 `_SettlementLogic:ResumeAll(run, resources, inventory, characters, history)`에
직접 전달하면서 발생한 `LEA 1103`이었다.

파라미터 선언을 `any`에서 `Component`로 바꾸는 통제 시험으로는 4건이 그대로였으므로,
타입 이름이 아니라 **Component를 공개 메서드의 개별 인자로 넘기는 구조**가 원인이었다.

### 구현

공개 계약을 다음처럼 바꿨다.

```
ResumeAll(table run, table domains)
```

운영 호출부 2곳은 Component 핸들을
`{ resources, inventory, characters, history }` 단일 table 안에 묶어 넘긴다.
`SettlementLogic`은 table에서 기존 지역 변수로 꺼낸 뒤 원래 `ApplyCurrentStage` 순서와
정착 상태 기계를 그대로 실행한다. `TestingFixtureRunnerLogic`의 `ResumeAll` fixture도
동일한 새 계약(`ResumeAll(run, {})`)을 직접 호출한다.

변경 대상:

- `Exploration/Application/ExplorationSettlementApplicationLogic.mlua`
- `Settlement/SettlementLogic.mlua`
- `Testing/TestingFixtureRunnerLogic.mlua`

### 검증

| 항목 | 작업 전 | 작업 후 |
|---|---:|---:|
| Maker build 로그 | 391 | 387 |
| Maker build Error | **4** (`LEA 1103` ×4) | **0** |
| Maker build Warning | 0 | 0 |
| 게이트 failures | 5 | 5 (신규 0, 정적 self-injection 지표와 무관) |

- `annotcheck.cjs`: `ANNOTATION CHECK OK`
- `audit_release.cjs`: 기존 5 failures 유지, 신규 failure 0
- Play normal 로그 172건: **Error 0 / Warning 0**
- `DE-ARCH SETTLEMENT_RESUME_CONTRACT domainBundle=true`:
  `fixture-complete` / `fixture-blocked` / `fixture-inventory` 3경로 확인
- `DE-TEST DOMAIN_FIXTURE_OK cases=60 failed=0`
- `DE-ARCH PROJECT_READY source=MANIFEST_AND_TYPED_CATALOGS`

첫 Refresh에서는 호출부가 이전 공개 시그니처를 한 사이클 더 참조해 `LEA 1121` 2건이
나왔고, `SettlementLogic.codeblock` 갱신 후 호출부를 다시 Refresh하자 0이 됐다.
이는 코드 실패가 아니라 공개 시그니처 변경 시 의존 호출부 재수집이 필요한 Maker 캐시 순서였다.

### 다음 우선순위

W15로 §0.3의 Maker **Error 0** 조건은 복구됐다. 남은 정적 게이트 failures 5건은:

1. `SELF_INJECTION_*` 3건 — §24의 DATASET_PURE allowlist는 사용자 승인 전까지 보류
2. `CLASS_LINE_BUDGET:ExpeditionMaintenanceGrowthItemPolicyLogic` 451/450
3. `CLASS_LINE_BUDGET:HeadlessCombatUnitTargetLogic` 635/600 — §22.4의 combat sourcePin 선행 필요

따라서 승인 없이 바로 진행 가능한 다음 작은 단위는
`ExpeditionMaintenanceGrowthItemPolicyLogic` 1줄 초과의 **실제 책임 분할 재조사**다.

---

## 26. W8 잔여 — `ExpeditionMaintenanceGrowthItemPolicyLogic` 451/450 해소 (2026-07-28) — **완료**

### 책임 판정

451줄 클래스의 마지막 3메서드는 성장 아이템 판정이 아니라
성장 정책 화면의 roster navigation / pending badge / custom policy editor copy를 만들고 있었다.

- `BuildGrowthPendingSummary`
- `ApplyGrowthRosterNavigation`
- `ApplyGrowthPolicyEditorTexts`

세 메서드의 외부 호출자는 `ExpeditionMaintenanceGrowthPolicyLogic` 한 클래스뿐이었다.
따라서 새 Support를 만들거나 줄을 압축하지 않고, 이미 해당 화면 view-model을 소유하는
`ExpeditionMaintenanceGrowthPolicyLogic`으로 본문을 이동하고 호출을 `self:`로 바꿨다.
공개 호출부 추가·삭제는 없고 두 클래스 모두 기존 `PRESENTATION` 역할을 유지한다.

### 결과

| 클래스 | 전 | 후 | 역할 예산 |
|---|---:|---:|---:|
| `ExpeditionMaintenanceGrowthItemPolicyLogic` | 451 | **366** | 450 |
| `ExpeditionMaintenanceGrowthPolicyLogic` | 289 | **381** | 450 |

- `CLASS_LINE_BUDGET` oversizedClasses **2 → 1**
- 게이트 failures **5 → 4**, 신규 failure 0
- Maker build 379건: **Error 0 / Warning 0**
- Play normal 171건: **Error 0 / Warning 0**
- client 실행 프로브:
  `DE-VERIFY GROWTH_POLICY_SPLIT totalPending=2 probe=2`
- 옮긴 메서드 실행 마커:
  `DE-UI MAINTENANCE_GROWTH_POLICY_VIEW_READY helpers=local`
- `DE-TEST DOMAIN_FIXTURE_OK cases=60 failed=0`
- `DE-ARCH PROJECT_READY source=MANIFEST_AND_TYPED_CATALOGS`

### 남은 failures 4

1. `SELF_INJECTION_PARAM_BUDGET:77:limit=0`
2. `SELF_INJECTION_WRITE_BUDGET:700:limit=0`
3. `SELF_INJECTION_ANY_WRITE_BUDGET:5:limit=0`
4. `CLASS_LINE_BUDGET:HeadlessCombatUnitTargetLogic:635/600`

다음 코드 작업은 둘 다 선행 결정이 필요하다.

- self-injection: §24의 DATASET_PURE allowlist/STALE 게이트 변경 사용자 승인
- combat class: §22.4의 sourcePin 정당 재생성·6지문 불변 증명 절차

따라서 승인 없이 W14로 건너뛰지 말고, 위 두 선행 중 하나를 먼저 확정한다.

---

## 27. W7 잔여 — DATASET_PURE 측정 교정 + self-injection 실제 부채 해소 (2026-07-28) — **완료**

### 측정 정의 교정

사용자 승인 후 §24 권고를 실행했다. 재실측 결과 DATASET_PURE는 문서의 예상 51건이
아니라 **53건**이었다. 추가 2건은 `UserDataSet.d.mlua`에 실제 선언된 `FindRow` 사용이다.

- `tools/msw/dataset_param_allowlist.csv`에
  `(className, method, param, reason)` 53건을 명시 등록
- `audit_dataset_params.cjs` 추가
- allowlist 항목은 현재 `any` 파라미터가 실제로 존재하고, 직접 사용하는 멤버가
  `UserDataSet` 공식 표면이며, 쓰기가 0건일 때만 제외
- 파라미터명을 임시로 바꾼 통제 시험에서
  `DATASET_PARAM_ALLOWLIST_STALE:AllianceCatalogLogic:LoadAllianceRules:ruleDataStaleProbe`
  실패를 확인한 뒤 원복
- 원시 계측은 `selfInjectionParamRaw=53`, `selfInjectionWriteRaw=695`로 계속 보존

`audit_mlua_extract.cjs`의 기존 주석과 달리 `selfInjectionWrite`가 table·구체 타입
파라미터 쓰기까지 모두 합산하던 배선도 교정했다. 게이트 숫자는 주석의 계약대로
`any` 객체 파라미터 쓰기만 세고, 전체 695건은 raw metric으로 남긴다.

### 실제 부채 24건 해소

allowlist 적용 후 남은 24건은 자동 제외하지 않고 전부 개별 계약으로 바꿨다.

- Component/DataStorage 핸들은 공개·보조 메서드의 개별 `any` 인자에서 제거하고
  `table domains` / `table storageContext`로 묶음
- 이미 §23에서 Maker 검증된 `@Logic` 참조만 구체 Logic 타입으로 선언
- `SettlementLogic:ApplyCurrentStage`도 `ResumeAll`의 기존 domains 번들을 그대로 전달
- 호출 순서·도메인 메서드·저장 경계는 변경하지 않음

결과:

| 지표 | 전 | 후 |
|---|---:|---:|
| `selfInjectionParam` | 77 | **0** |
| `selfInjectionWrite` | 700 (정의 오류 포함) | **0** |
| `selfInjectionAnyWrite` | 5 | **0** |
| DATASET_PURE raw | 53 | **53 (명시 허용, 자동 제외 아님)** |
| audit failures | 4 | **1** (Combat class budget만 잔존) |

### 검증

- Maker build: **379 / Error 0 / Warning 0**
- 일반 Play: **170 / Error 0 / Warning 0**
- 직접 계약 프로브:
  `DE-VERIFY SELF_INJECTION_CONTRACTS growth=true parties=1`
- `DE-TEST DOMAIN_FIXTURE_OK cases=60 failed=0`
- `DE-ARCH PROJECT_READY source=MANIFEST_AND_TYPED_CATALOGS`
- `DE-ARCH SETTLEMENT_RESUME_CONTRACT domainBundle=true` 3경로
- `DE-UI COORDINATOR_READY ... routes=29`

---

## 28. W8 잔여 — `HeadlessCombatUnitTargetLogic` 책임 분할 (2026-07-28) — **완료**

### sourcePin 정당 재생성 절차

§22.4의 선행 조건을 다음 순서로 충족했다.

1. 분할 전 `CombatDeterminismFixtureLogic:RunDiagnostics()` 직접 실행
2. 6개 시나리오 모두 `match=true`, 계약 전부 true, `dropped=0`,
   `SUMMARY ok=true scenarios=6` 확인
3. 원본을 호출하지 않는 대상 선택 구현만 새
   `HeadlessCombatTargetSelectionLogic`으로 이동
4. 외부 호출 표면인 `IsBetterTarget` / `SelectRandomStableTarget` /
   `PickByRule` / `SelectTarget`은 원본에 같은 시그니처의 얇은 위임으로 보존
5. 분할 후 동일 `RunDiagnostics()` 재실행
6. 6개 지문이 분할 전과 **문자열 단위로 전부 동일**한 것을 확인한 뒤에만
   sourcePin 메타데이터를 갱신

sourcePin:

```
a6b5fe9e655e901a4eec76663878315b5c5ef5cbe41e586c81866a326fbebaa7
→ 36310de7acd7ef41171db05eb57bf25ebcd8346ad7554b4a4319c003a6163af7
```

지문 값은 하나도 변경하지 않았다.

### 결과

| 클래스 | 전 | 후 | 역할 예산 |
|---|---:|---:|---:|
| `HeadlessCombatUnitTargetLogic` | 635 | **500** | 600 |
| `HeadlessCombatTargetSelectionLogic` | - | **172** | 600 |

- `oversizedClasses`: **1 → 0**
- `mutual=0`, `scc=0`, `layerViolations=0`, `roleDependency.violations=0`
- `combat_regression.cjs`: **ok=true**
- `audit_release.cjs`: **ok=true / failures=[]**
- Maker build: **383 / Error 0 / Warning 0**
- 일반 Play: **170 / Error 0 / Warning 0**
- 새 Logic 등록:
  `DE-COMBAT TARGET_SELECTION_READY contract=delegated`
- `DE-TEST DOMAIN_FIXTURE_OK cases=60 failed=0`
- `DE-ARCH PROJECT_READY source=MANIFEST_AND_TYPED_CATALOGS`

### 현재 게이트 상태

계획서의 현재 실행 게이트는 모두 초록이다.

```
audit_release.cjs: ok=true
failures: []
selfInjectionParam/selfInjectionWrite/selfInjectionAnyWrite: 0/0/0
oversizedClasses: 0
combat_regression.cjs: ok=true
Maker build Error/Warning: 0/0
Play Error/Warning: 0/0
```

W13과 W14는 2026-07-28 완료했다. 이후 남은 항목은 최신 완료/잔여 표를 기준으로 판단한다.

---

## 29. W14 — `.ui` 정적 슬롯 동적화 완료 (2026-07-28)

### 정적 자산과 게이트

- UIBuilder 비교: `ManualExplorationUI.ui` **799 → 123 엔티티** (`-676`, 84.6% 감소).
- 현재 파일 크기: **558,681 bytes (546 KiB)**.
- 정적 반복 슬롯은 `NodePrefab` / `EdgePrefab` / `RivalPrefab` 각 1개만 남고,
  `ManualExplorationMapPresenterLogic`이 데이터 키별 clone을 생성·재사용한다.
- `audit_phase0.cjs`가 `audit_baseline.json`의
  `manualExplorationUiEntities=123`, `uiEntityMax=173`을 실제 실패 예산으로 사용한다.
- 통제시험에서 기준선을 각각 122 / 172로 1씩 낮추자
  `UI_STATIC_SLOT_BUDGET`과 `UI_ENTITY_MAX_BUDGET`이 모두 실패했고, 원복 후 `ok=true`를 확인했다.

### 런타임에서 발견하고 수정한 바인딩 순서 결함

OnBeginPlay 순간에는 `ScreenRoot`가 유효해도 세 prefab Entity 바인딩은 아직 `isvalid=false`였다.
초기 핸들은 잠시 뒤 같은 Entity 참조로 유효해지므로, 최초 실제 `SupportRender`에서
`EnsurePoolTemplates`가 유효성을 다시 확인한 뒤에만 렌더하도록 바꿨다.

### 검증

- `audit_release.cjs`: **ok=true / failures=[]**
- Maker build: **384건 / Error 0 / Warning 0**
- Play normal: **173건 / Error 0 / Warning 0**
- `DE-ARCH PROJECT_READY source=MANIFEST_AND_TYPED_CATALOGS`
- `DE-TEST DOMAIN_FIXTURE_OK cases=60 failed=0`
- `DE-MANUAL MAP_POOL_READY node=true edge=true rival=true`
- 직접 풀 프로브:
  `DE-VERIFY UI_POOL nodeValid=true nodeReuse=true edgeValid=true edgeReuse=true rivalValid=true rivalReuse=true`

따라서 §16의 완료 판정(엔티티 감소, 기준선 하향, UI 감사, Play 동작·풀 재사용)을 모두 충족했다.

---

## 30. W13 — rewrite census 신뢰도 보강 당시 기록 (2026-07-28, 현 상태는 §31)

§20의 집계기는 census **행 수**를 프로필 수로 보아 같은 계정을 반복 로드하면 완료율 표본을
부풀릴 수 있었다. 원시 ProfileCode는 로그에 남기지 않고 고정 해시 토큰
`profile=<token>`과 `session=<world-instance-token>`을 추가했다.

`codec_rewrite_completion.cjs`는 이제 다음을 보장한다.

- 고유 profile token으로 중복 제거하고 프로필별 마지막 관측만 반영.
- 고유 session token 수 별도 보고.
- 토큰이 없는 과거 로그는 `ignoredUnidentifiedLines`로 제외.
- `--min-profiles=N --min-sessions=M --threshold-bp=9900 --require-ready`에서
  표본·임계 미달을 실패로 반환.
- 합성 통제시험: 6행(동일 프로필 반복 포함) → 고유 3프로필/2세션으로 집계,
  `min-profiles=3` 통과, `min-profiles=4`는
  `CODEC_REWRITE_SAMPLE_INSUFFICIENT`로 실패.

Maker 실측 마커:

```
DE-PERSIST CODEC_PROFILE_CENSUS state=REWRITE_COMPLETE
  profile=1393070907 session=2046362853 keys=8 legacy=0 unwrapped=0 clean=8
```

이 절 작성 당시 확보된 실데이터는 고유 1프로필 / 1세션이었다. 이후 사용자가 이 월드의 유일한
플레이어임을 확인하고 해당 표본으로 집행을 승인해, §31에서 플래그 전환과 물리 제거를 완료했다.

---

## 31. W13 — 레거시 persistence 코덱 sunset 완료 (2026-07-28)

### 집행

- `LEGACY_CODEC_SUNSET_ENABLED=1`.
- `PersistencePayloadCodecLogic`의 레거시 라우팅 2블록과 레거시 codec ID property 제거.
- `PersistenceDomainRegistryLogic` / `PersistenceCodecAliasCatalogLogic`의 packed 참조 제거.
- 레거시 전용 fixture 6건 제거: `DOMAIN_FIXTURE_OK cases=60→54`.
- `LegacyPersistencePackedCodecLogic`, `PersistenceIterativePackedCodecLogic`,
  `PersistenceIterativePackedCodecSupportLogic`과 Maker 관리 `.codeblock` 등록 제거.
- 같은 제거 창의 부수 항목 `PATROL_STEP` 호환 분기 제거.

### 데이터 안전 근거

플래그 전환 전 census:

```
DE-PERSIST CODEC_PROFILE_CENSUS state=REWRITE_COMPLETE
  profile=1393070907 keys=8 legacy=0 unwrapped=0 clean=8
```

집행 후에도 `legacy=0`, `DE-PH3 LOAD_OK keys=8 migratedKeys=0 schemaMigrated=0`을 재확인했다.

### 최종 검증

- `codec_sunset_status.cjs`: `ok=true`, `sunsetEnabled=true`,
  `legacyDecoderPresent=false`, `legacyCodecAliasRows=0`, `failures=[]`.
- `audit_release.cjs`: `ok=true`, `failures=[]`, `mluaFiles=269`, `codeBlockFiles=269`.
- Maker build: 작업 전 384건 / 작업 후 383건, 양쪽 모두 **Error 0**.
- Play normal: 169건, **Error 0**, `DE-ARCH PROJECT_READY`,
  `DE-TEST DOMAIN_FIXTURE_OK cases=54 failed=0`, `DE-PH3 LOAD_OK`.
- `combat_regression.cjs`: `ok=true`, source/authored pin 동일.
- `RootDesk` 런타임 파일 잔여 검색:
  `PACKED_1`, `PACKED_3`, 두 레거시 Logic 이름 모두 0건.
