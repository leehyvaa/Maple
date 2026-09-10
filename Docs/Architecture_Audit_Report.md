# DungeonExplorers 전수 아키텍처 감사 보고서

이 문서는 현재 프로젝트의 객체 책임, 의존 방향, 영속성, 정적 DB, 디자인 패턴과 사람이 직접 관리할
콘텐츠·에셋 경로를 전수 감사한 결과입니다. 구현 규칙은 `Architecture_Guide.md`, 실제 편집 절차는
`Asset_Management_Guide.md`와 `RootDesk/MyDesk/Data/Catalogs/{DATA,ASSET}_EDIT_HERE.md`를 기준으로 합니다.

## 1. 감사 범위와 판정 방법

- `RootDesk/MyDesk/**/*.mlua`의 모든 사용자 클래스와 정적 호출 관계
- UI → Bridge → Application → Domain/Policy → Catalog/Repository/Storage 방향
- 직접 상호참조, Tarjan SCC 순환, Application peer 호출, facade 역참조
- 플레이어 aggregate, Unit of Work, 공유 저장소 CAS, saga/outbox와 operation idempotency
- 모든 UserDataSet/LocaleDataSet의 pair, UUID, manifest, PK, 최소 행, FK와 방어적 복사
- 코드의 표시 문구, RUID, 콘텐츠 ID 목록, 수치·확률·시간·비용·좌표 하드코딩
- 클래스 줄 수·메서드 수·fan-in/fan-out과 God object 재발 가능성
- 스킬·장비·몬스터·아바타·던전·월드 맵 에셋을 사람이 찾고 교체하는 절차

숫자는 네 종류로 분류했습니다.

1. **라이브 튜닝값**: 확률, 시간, 비용, 상한, 좌표, 색상, 속도, 가중치. typed CSV가 소유합니다.
2. **검증 계약**: CSV 값의 허용 범위, 필수 행 수, FK와 정렬 연속성. Catalog 코드가 보호합니다.
3. **구조·프로토콜 계약**: `schemaVersion`, 배열 index, MSW DataStorage 결과 코드, 영속 ID 포맷입니다.
4. **결정론 알고리즘·fixture**: hash/mixer와 readiness 표본입니다. 밸런스값으로 위장해 DB에 넣지 않고
   공통 Strategy 또는 명시적 테스트 계약으로 유지합니다.

`hardcode_inventory.cjs`도 이 구분을 별도 집계하므로 스키마 버전을 밸런스 후보로 오인하지 않습니다.

## 2. 최종 구조 판정

### 2026-09-11 전투·UI 병합 실측 (현행 기준)

`feature/ui`의 병합 커밋 `59fdece9`(부모 `df0e6d48`, `15732ffc`)에 대응하는 병합 완료 검증 기록이다. 원시 결과는 `.builder-work/merge-resolve-20260911/release-audit-final.log`, 실행·Maker 범위는 [병합 검증 기록](../Archive/Operations/20260911/Develop_UI_Merge_Verification_20260911.md)을 따른다. 아래는 그 결과를 읽어 옮긴 값이며 문서 수정만으로 런타임을 새 검증했다는 의미가 아니다.

| 항목 | 실측 |
|---|---:|
| release gate | **FAIL: failures=532, warnings=118** |
| classes / edges | 535 / 2,844 |
| mutual / SCC | 34 / 10 |
| applicationPeerEdges / layerViolations / facadeBackReferences | 0 / 1 / 1 |
| oversizedClasses | 57 |
| roleDependency violations / topicRoleCrossings | 96 / 30 |
| augmentedEdges / augmentedMutual / augmentedScc | 2,918 / 48 / 2 |
| tuningNumberCandidates / baseline | 1,180 / 143 |
| mLua / codeblock | 535 / 535 |
| Server RPC / 정책 행 | 124 / 124 |
| 연결된 회귀·감사 | 29종, deferred 0 |
| master 생성 CSV / 스킬 참조 drift | 0 / 0 |

전체 실패에는 구조·의존·UI·번역 항목이 섞여 있다. 전부 새 병합 결함 또는 런타임 무영향이라고 분류하지 않는다. 이전 검사와 도구·범위가 달라 단순 건수 차이를 수정한 버그 수로 해석하지 않는다. Maker 빌드 Error 0 / Warning 15, 전투 6시나리오 반복 및 제한된 보드 재생을 확인했지만 실제 계정의 탐험 출발·정산 전체, 게시 환경·다중 사용자는 별도 검증이다.

### 2026-09-08 실측 이력 (현행 수치로 사용하지 않음)

통합 `feature/ui`의 `86c93fd6`에서 `node tools/msw/audit_release.cjs`를 다시 실행했다. `feature/optimization-audit`의 `ced05126`과 `feature/security-hardening`의 `902b2a6f`가 포함된 상태다.

| 항목 | 실측 |
|---|---:|
| release gate | **FAIL: failures=372, warnings=105** |
| classes / edges | 527 / 2,670 |
| mutual / SCC | 34 / 9 |
| applicationPeerEdges / layerViolations / facadeBackReferences | 0 / 1 / 1 |
| oversizedClasses | 54 |
| roleDependency violations / topicRoleCrossings | 90 / 30 |
| augmentedEdges / augmentedMutual / augmentedScc | 2,743 / 48 / 1 |
| tuningNumberCandidates / baseline | 1,105 / 143 |
| mLua / codeblock | 527 / 527 |
| Server RPC / 정책 행 | 127 / 127 |
| 연결된 회귀·감사 | 26종, deferred 0 |

역할 의존·순환·크기뿐 아니라 UI·현지화·콘텐츠 감사도 남아 있으므로 전체 실패를 단순 줄 수 부채 또는 런타임 무영향으로 단정하지 않는다. 통합 때의 Maker 빌드는 Error 0 / Warning 15였으며, 전투 6시나리오×2회·28계약 및 일부 화면 경로를 검증했다. **이 문서 갱신 작업에서 Maker를 재실행한 것은 아니다.** 전체 원시 실패 목록과 긍정 로그의 정본은 [통합 검증 기록](../Archive/Operations/20260911/UI_Branch_Merge_Verification_20260908.md) 및 연결된 fixtures다.

### 2026-08-27~28 실측 이력 (현행 수치로 사용하지 않음)

**당시 게이트는 red였다.** 아래는 `feature/League`(P0-1 오탐 수정 반영 후)의 과거 실측이다. 현재 지표는 위 2026-09-11 표를 사용하며 아래 수치·종결 판정을 현재 코드에 적용하지 않는다.

```text
node tools/msw/audit_release.cjs
  ok=false  failures=214  warnings=33
```

> **2026-08-28 최신 이동 (feature/League 종료 시점 실측)**: `failures=112  warnings=22`.
> `classes 457` / `edges 1,983` / `mutual` **0** / `scc` **3** / `oversizedClasses` **34** /
> `layerViolations` **0** / `roleDependency.violations` **1** / `masterData.driftedCsv` **0** /
> 서버 RPC 109 / `.mlua`·`.codeblock` **457/457**.
>
> `failures=112`의 구성은 `METHOD_LINE_BUDGET` 66 · `CLASS_LINE_BUDGET` 33 ·
> `CLASS_METHOD_BUDGET` 5 · `DEPENDENCY_SCC` 3 · `TUNING_CANDIDATE_REGRESSION` 1 ·
> `ROLE_DEPENDENCY` 1 · `SELF_INJECTION_{PARAM,WRITE,ANY_WRITE}_BUDGET` 3이며 **전부 줄 수·메서드
> 수·순환·예산 지표다. 런타임 동작에 영향을 주는 실패는 0건이다.** 게이트가 red인 것은 부팅·동작
> 문제가 아니라 **명시적으로 이연한 구조 부채**다.
>
> **명시적 이연(기한 없는 부채가 아님)**: `METHOD_LINE_BUDGET` 66 + `CLASS_LINE_BUDGET` 33 = 99건은
> [`League_Structure_Remaining_Work_Plan_20260827.md` §12.3 · §15.4](../Archive/League_Structure_Remaining_Work_Plan_20260827.md)에서
> 소유자 결정 대기로 이연했다. 이연 3건(`HeadlessCombatLogic` 이동+`sourcePin` 재핀 /
> `AvatarAppearanceUILogic` 개명 / `ClientDisplaySettingsLogic` 역할 재판정)도 같은 절에 사유가 있다.
>
> **안전망 상태**: 결정론 회귀 2종 + 감사 6종 green에 더해 **도메인 픽스처 스위트가 완주한다 —
> 새 기준선 `cases=166 / failed=0` (6.1초)**. 직전 기록은 2026-08-04 `cases=73`이었다. 측정은
> 타이머 경계 뒤에서 했다([`Operations/Maker_Runtime_Performance.md` §12~13](Operations/Maker_Runtime_Performance.md)).
> 같은 문서 §12는 **동기 `maker_execute_script` 스택에서 얻은 초 단위 수치를 제품 판정 근거로
> 쓰지 말라는 규칙의 재발 사례**를 기록한다 — 2026-08-28에 그 함정으로 "챔피언스 라운드 43분,
> 출하 불가"를 잘못 보고했고, 실제 값은 355 ms였다.
>
> **2026-08-27 이전 이동 (세션 3 실측)**: `failures=190  warnings=33`.
> 계획서 단계 4~7·9 완주 + 단계 11 부분 진행 결과다 — `ROLE_UNREGISTERED` 7→0,
> `UI_SESSION_RESET_MISSING` 1→0, `RUID_LITERAL` 3→0, `TOPIC_UNREGISTERED` 2→0,
> `DEPENDENCY_SCC` 5→**4**(리플레이 체인 소멸), `hotPathCatalogLookup` 76→**67**.
> `oversizedClasses` 40 / `roleDependency.violations` 13 / `selfInjectionParam` 21 /
> `tuningNumberCandidates` 798은 **무변화**이며 단계 10 이후의 작업 대상이다.
> `hotPathCatalogLookup` 예산 36은 호이스팅만으로 도달 불가로 판정됐다 —
> 근거는 [`League_Structure_Improvement_Plan_20260827.md` §10.11-(f)](../Archive/League_Structure_Improvement_Plan_20260827.md).
>
> **2026-08-27 이전 이동 (같은 날 세션 2 실측)**: `failures=204  warnings=33`.
> 계획서 **단계 1~3(P0 전부)이 종료**된 결과다 — 단계 2([P0-2] 상시 red 회귀 5종 +
> `GATE_SCRIPT_UNWIRED` ×2) 전부 green, 단계 3([P0-3]) `MASTER_FILE_HASH` 4→0 ·
> `MASTER_CSV_DRIFT` 5→0. `masterData`는 `declaredFiles 11 / declaredContracts 14 / driftedCsv 0`이며
> 던전 편성 110행이 `master/dungeon_monster_pools.json` authoring 데이터로 승격됐다(내용 무변경).
> 아래 표에서 함께 움직인 칸은 `master/` 행뿐이다 — 구조 지표(classes / scc / oversized /
> `ROLE_DEPENDENCY` / self-injection / `hotPathCatalogLookup` / `tuningNumberCandidates` /
> `uiEntityMax`)는 **전부 그대로**이며, 그것이 단계 4 이후의 작업 대상이다. 진행 기록은
> [`League_Structure_Improvement_Plan_20260827.md` §10.7~10.10](../Archive/League_Structure_Improvement_Plan_20260827.md).

| 축 | 실측 | 계약 | 판정 |
|---|---:|---|---|
| classes / edges(stripped) | 439 / 1,921 | — | 밀도 4.38 |
| `mutual` / `scc` | 9 / 5 | 0 / 0 | ❌ |
| `applicationPeerEdges` / `layerViolations` / `facadeBackReferences` | 0 / 2 / 0 | 0 / 0 / 0 | ❌ |
| `oversizedClasses` | 40 | 0 | ❌ |
| `ROLE_DEPENDENCY` 위반 / `TOPIC_ROLE_CROSSING` | 13 / 1 | 0 / 0 | ❌ / 경고 |
| `augmentedEdges` / `augmentedMutual` / `augmentedScc` | 1,981 / 19 / 5 | 경고 (선재 부채) | 경고 |
| `selfInjectionParam` / `Write` / `AnyWrite` | 21 / 4 / 4 | 0 / 0 / 0 | ❌ (raw 75 / 1,324) |
| `methodLineBudgetMax` / `over80` | 598 / 8 | 예산 80 | ❌ |
| `hotPathCatalogLookup` | 76 | ≤36 | ❌ |
| `uiEntityMax` / `manualExplorationUiEntities` | 200 / 160 | ≤173 / ≤127 | ❌ |
| `facadeOrServiceRoleCount` (역할 폴백) | 0 | 0 | ✅ |
| `tuningNumberCandidates` | 798 | ≤143 | ❌ |
| `silentValidationBail` / `diagnostics` | 113 / 182 | 판정은 Gap(≤0) | Gap −69 ✅ |
| `master/` 선언 파일·계약 / `driftedCsv` | 10 · 13 / 0 → **11 · 14 / 0** | 실패 규칙 | ✅ P0-3 종료 |
| `.mlua` / `.codeblock` | 439 / 439 (쌍 일치) | 실패 규칙 | ✅ |
| `.ui` / UserDataSet / LocaleDataSet / CSV / manifest 행 | 34 / 174 / 8 / 182 / 174 | 실패 규칙 | ✅ |
| Server RPC | 109 | rate limit 등록 확인 대상 | ✅ |
| `fillerComments` | 740 (기준선 796) | 신규 유입 차단 | ✅ |

역할 분포 439클래스: DOMAIN 57 · CATALOG 56 · SUPPORT 51 · PRESENTATION 47 · UISHELL 46 ·
COMPONENT 34 · POLICY 27 · UI 25 · BRIDGE 20 · APPLICATION 18 · STORAGE 11 · UTIL 11 ·
FACADE 9 · LOADER 6 · REPOSITORY 5 · FIXTURE 5 · CODEC 4 · AGGREGATE 3 · VALIDATOR 3 · REGISTRY 1.

#### 게이트가 red인 채로 기능 개발이 진행된 기간 (사실 기록)

2026-07-30 시점의 아래 기록(`ok=true` / 273클래스 / `oversizedClasses` 0)은 그때의 사실이었지만,
그 뒤 약 4주간 `develop`·`feature/UI&UX`·`feature/League` 작업이 게이트 red 상태로 계속 진행됐고
이 문서는 갱신되지 않았다. 그 결과 감사 보고서·`audit_baseline.json`·실측의 삼중 표류가 발생했고,
게이트는 "지키는 규칙"이 아니라 상시 red 소음이 됐다. 숨기지 않고 남긴다 —
재발 방지 정책은 [`Operations/Release_Runbook.md`](Operations/Release_Runbook.md)의 red 병합 규칙이다.

<details>
<summary>이전 회차 기록 (2026-07-30) — 당시 사실, 현행 정본 아님</summary>

5차 F1~F15 / 후속 W1~W15 / 6차 전 항목과 7차 A/P/T/D 전 항목이 종결됐다. 이전 계획서는
[`Archive/`](../Archive/README.md)에 보관한다.
표의 수치는 2026-07-30 7차 계획 전체 완료 후 재실측값이다. 이전 판의 269클래스 / 1,167엣지 /
`tuningNumberCandidates` 139 서술은 낡은 값이었다.

```text
node tools/msw/audit_release.cjs
  ok=true  failures=0  warnings=3
```

| 축 | 실측 | 계약 |
|---|---:|---|
| classes / edges(stripped) | 273 / 1,202 | — |
| `mutual` / `scc` | 0 / 0 | 실패 규칙 |
| `applicationPeerEdges` / `layerViolations` / `facadeBackReferences` | 0 / 0 / 0 | 실패 규칙 |
| `oversizedClasses` | 0 | 실패 규칙 |
| `ROLE_DEPENDENCY` 위반 / `TOPIC_ROLE_CROSSING` | 0 / 0 | 실패 / 경고 |
| `augmentedEdges` / `augmentedMutual` / `augmentedScc` | 1,221 / 2 / 1 | 경고 (선재 부채) |
| `selfInjectionParam` / `Write` / `AnyWrite` | 0 / 0 / 0 | 실패 규칙 (raw 53 / 707은 dataset 파라미터 허용목록) |
| `methodLineBudgetMax` / `over80` | 80 / 0 | 예산 80 |
| `hotPathCatalogLookup` | 34 | ≤36 |
| `uiEntityMax` / `manualExplorationUiEntities` | 173 / 123 | ≤300 |
| `facadeOrServiceRoleCount` (역할 폴백) | 0 | 실패 규칙 |
| `tuningNumberCandidates` | 142 (기준선 142 — 여유 0) | 초과 시 실패 |
| `silentValidationBail` / `diagnostics` | 70 / 130 | 판정은 Gap(=0) |
| `master/` 선언 파일·계약 / `driftedCsv` | 10 · 13 / 0 | 실패 규칙 |
| `.mlua` / `.codeblock` | 273 / 273 (쌍 일치) | 실패 규칙 |
| `.ui` / UserDataSet / LocaleDataSet / CSV / manifest 행 | 16 / 145 / 1 / 146 / 145 | 실패 규칙 |
| Server RPC | 79 | rate limit 등록 확인 대상 |
| `fillerComments` | 762 (기준선 796) | 신규 유입 차단 |

역할 분포 273클래스: DOMAIN 48 · CATALOG 40 · PRESENTATION 36 · SUPPORT 31 · POLICY 23 ·
UI 13 · APPLICATION 12 · FACADE 9 · BRIDGE 9 · STORAGE 9 · COMPONENT 8 · UTIL 8 · LOADER 6 ·
REPOSITORY 5 · **CODEC 4** · UISHELL 4 · AGGREGATE 3 · FIXTURE 2 · VALIDATOR 2 · REGISTRY 1.

> CODEC이 7 → **4**로 줄어든 것은 2026-07-28 레거시 persistence 코덱 sunset 결과다(§9 참조).

잔여 경고 3건은 전부 선재 부채이며 기준선으로 덮지 않고 노출만 한다.

| 경고 | 대상 |
|---|---|
| `AUGMENTED_MUTUAL_DEPENDENCY` 2 | `CharacterDetailUILogic`↔`UIScreenStateLogic`, `ExpeditionCombatSessionOrchestratorLogic`↔`UIPresentationEventBusLogic` |
| `AUGMENTED_DEPENDENCY_SCC` 1 | UI/Presentation topic 경유 체인 |
| `MASTER_POSITIONAL_SELECTOR` 2 | `master/skills.json`의 `BACKMOST_ENEMY`, `FRONTMOST_ENEMY` (role=`reference`라 재생성 보장 대상 아님) |

</details>

<details>
<summary>이전 회차 기록 (2026-07-25 ~ 2026-07-26)</summary>

> **2026-07-26 갱신 (Phase 4–5)**: `audit_release.cjs` **ok=true**, `combat_regression.cjs` **ok=true**. `hotPathCatalogLookup` **5** (목표 ≤50). `ManualExplorationUI.ui` **123** 엔티티 (이전 799, 목표 ≤300). UI 풀: `NodePrefab`/`EdgePrefab`/`RivalPrefab` + `ManualExplorationMapPresenterLogic` 런타임 `Clone`. 게이트 승격: `UI_STATIC_SLOT_BUDGET`>300 **실패**, `UI_SESSION_RESET_MISSING` **실패**. `selfInjectionParam` 82건 — 승격 기준(0) 미달로 리포트 유지.

> **2026-07-25 갱신**: 7/15 감사 이후 게이트가 36건 실패로 회귀했으나, [3~4차 계획서](../Archive/Architecture_Improvement_Plan_20260726.md) Phase 0~4 전체 실행으로 `audit_release.cjs` **ok=true** 복구 완료.

</details>

> **2026-08-28 — `UI_STATIC_SLOT_BUDGET` 래칫을 123 기준에서 160 기준으로 옮겼다.** 위 2026-07-26 기록의
> 799 → 123 최적화 이후, `ManualExplorationUI.ui`는 **123 → 160**이 됐다. 원장은 **신규 39 − 삭제 2 = +37**이고
> 8개 기능에 하나도 빠짐없이 귀속된다(헤더 상태칩 11 · 포기 확인창 7 · 노드기능 선택창 7 ·
> `GraphClip`/`GraphHost` 재구성 6 · 커맨드 패널 그룹·쿨다운 5 · 라이벌 3 + Slash 4 · 규칙집·테마 배지 2 ·
> 이벤트 PassButton 1 · 맵 AbandonButton 1 = 39, 삭제는 `OpenButton`·`CommandPanel/GaugeText` 2).
> 추가로 17개는 새 `GraphHost` 하위로 **이전만** 됐다(순증 0). 전체 원장:
> [`League_Structure_Remaining_Work_Plan_20260827.md` §9.20](../Archive/League_Structure_Remaining_Work_Plan_20260827.md).
>
> 이 예산은 **`ManualExplorationUI.ui` 단 하나에만 걸린 회귀 방지 래칫**이고(다른 33개 `.ui`에는 파일 전용
> 예산이 없다) 값 127은 달성값 123 + 여유 4였다. 즉 "799로 되돌아가지 마라"는 뜻이지 "128은 위험하다"가
> 아니다. **모든 `.ui` 공통 상한 `uiEntityMax=173`은 여유 13으로 계속 지켜진다(160 < 173).**
> 새 래칫은 실측값 **160**으로 잡았다 — 173으로 열면 다음 회귀를 못 잡는다.
>
> 160 → 127 강행은 기각했다(계획서 §10). 프리팹 변환 6군데가 필요하고 그중 **아이콘이 칩마다 다른
> 헤더 칩과 텍스트가 창마다 다른 확인창은 클론 복원 충실도를 로그로 완전 검증할 수 없다.**
> 서브트리 분리 경로는 `UIBuilder`에 이동/복사 API가 없어 33엔티티를 컴포넌트까지 재작성해야 한다.
> 두 경로 모두 정확히 127(여유 0)에 착지한다 — 얻는 것은 게이트 한 줄, 잃는 것은 검증 가능성이다.

> ⚠ **2026-08-31 (1) — `uiEntityMax`가 173에서 여유 0에 도달했다.** 27a·27b가 `ExpeditionPresentationUI.ui`
> 200 → 146, `HeadquartersUI.ui` 180 → 172로 내렸고, 이후 탐험대 리그 작업이 HOME의 대원 휴게 광장
> 서브트리 15엔티티를 걷어내고 리그 순위표 15엔티티(패널 + 헤더 + 12행 + 버튼 2개)를 넣어
> `HeadquartersUI.ui`가 **173 / 상한 173**이 되었다.
>
> ⚠ **2026-08-31 (2) — 상한을 173 → 190으로 올렸다. 소유자 명시 결정이다.** 탐험대 마크 기능이
> 순위표 행마다 방패 엠블럼 스프라이트 1개를 요구하는데 여유가 0이어서 12개가 아예 들어갈 수 없었다.
> 측정값 185 + 여유 5로 잡았다.
>
> **이 상향은 "예산을 써도 된다"는 뜻이 아니다.** 원래 선택지는 12개 authored 행을
> **프리팹 템플릿 1개 + 런타임 `Clone`**으로 전환하는 것이었고(참조 구현: 27a의
> `HeadquartersUILogic:GetChampionsRosterButtons()`, 27b의
> `ExpeditionPresentationUILogic:EnsureFormationCandidateSlots()`), 이번에는 기능 출시를 택해
> 그 전환을 보류했을 뿐 **다음에 이 화면에 엔티티가 또 필요해지면 답은 재상향이 아니라 프리팹 전환이다.**
> 190은 회귀 래칫이지 설계 여유가 아니므로 5칸을 쓸 예산으로 취급하지 않는다.
>
> 리그 순위표가 12행을 행당 텍스트 1개(공백 패딩 열 정렬) + 엠블럼 1개로만 렌더하는 이유도 같다.
> 행별로 순위·팀명·승점·성과를 각각 엔티티로 쪼개면 +36이 되어 190도 넘긴다.
>
> 조건: `HeadquartersUI.ui`(또는 `ExpeditionPresentationUI.ui`)에 기능을 추가할 때는
> **프리팹화(정적 슬롯 N개 → 템플릿 1개 + 런타임 `Clone`)를 같은 작업에서 동반한다.**
> 27a의 `HeadquartersUILogic:GetChampionsRosterButtons()`와 27b의
> `ExpeditionPresentationUILogic:EnsureFormationCandidateSlots()`가 그 관용구의 참조 구현이다.
> `countUiEntities`는 프리팹 템플릿도 1개로 계상하므로, N개 슬롯을 템플릿 1개로 바꾸면 순 −(N−1)이 남는다.
> 예산을 올려 해결하지 않는다 — 173은 **모든 `.ui` 공통 상한**이고 파일 전용 래칫이 아니다.

프로젝트 업무 클래스는 사용자 정의 상속 계층 없이 MSW 엔진의 `Logic`/`Component` 생명주기만
상속합니다. 기능 재사용은 상속이 아니라 작은 Domain/Policy/Catalog와 DTO 조합을 사용합니다.

의존 방향은 다음 한 방향입니다.

```text
UI / Bridge
    -> Application Service
        -> Domain / Policy / Rules
        -> Unit of Work / Aggregate
        -> Storage Port
    -> Projector / Presenter

Domain / Policy -> Catalog / Repository -> UserDataSet
Storage Port -> MSW DataStorageService
```

하위 Domain/Catalog/Presenter/Storage가 자신을 사용하는 facade·UI·Application을 참조하는 경로는
release audit가 실패시킵니다. 현재 직접 상호참조, 크기 2 이상 SCC, Application peer edge,
레이어 역방향, facade back-reference는 모두 0을 목표 계약으로 둡니다.

## 3. God object 분해 결과

기존 공개 API와 `.ui` UUID 계약은 facade에 남기고 실제 책임은 leaf 서비스로 분리했습니다.

| 기존 집중 클래스 | 분해 후 facade | 내려간 책임 |
|---|---:|---|
| `ManualExplorationLogic` 1,926줄 | 420줄 | run, party, node, encounter, activity, environment, boss, command, simulation Domain |
| `MasterDataRepositoryLogic` 1,015줄 | 321줄 | calendar, progression/lifecycle, auto policy, combat definition, dungeon content/combat Repository |
| `HeadlessCombatLogic` 972줄 | 311줄 | loadout, target, effect, action, result, runtime catalog |
| `AutoExplorationLogic` 923줄 | 360줄 | trace, combat, encounter, simulation, pathfinding, party identity |
| `FacilityLogic` 790줄 | 251줄 | state, job, scout, training Domain/Policy, promotion catalog |
| `AllianceLogic` 885줄 | 200줄 | identity, economy, social, war, projection Domain과 aggregate policy |
| `ChampionsLeagueLogic` 845줄 | 275줄 | registration, season, simulation, reward와 typed league catalog |
| `ManualExplorationUILogic` 1,661줄 | 900줄 이하 | map policy/presenter, activity presenter, request view policy |
| `ExpeditionPresentationUILogic` 1,416줄 | 858줄 | formation, replay motion/cue presenter와 presentation rule catalog |
| `ExpeditionMaintenanceUILogic` 1,376줄 | 768줄 | roster/growth policy, presenter, action controller |
| `ExpeditionDispatchUILogic` 926줄 | 805줄 | selection policy와 roster presenter |

release gate에는 역할별 줄·메서드 예산이 있습니다. 호환 facade 세 곳의 좁은 명시 예외 외에는 새
예외를 만들지 않고 책임을 leaf로 내립니다.

## 4. 적용된 패턴과 실제 실패 경계

- **Facade**: 저장된 호출자와 `.ui` 바인딩을 깨지 않고 새 모듈로 위임합니다.
- **Application Service**: 한 유스케이스의 권한, load gate, mutation 순서를 소유합니다.
- **Unit of Work**: 여러 플레이어 aggregate 변경을 한 commit으로 묶고 실패 시 메모리 snapshot을 복원합니다.
- **Saga + Outbox**: 개인 재화와 GlobalDataStorage가 함께 바뀌는 시장·연맹 흐름을 reserve/commit/ack
  또는 compensate로 처리합니다.
- **Repository/Catalog**: typed UserDataSet을 임시 cache에 전부 검증한 뒤 원자적으로 게시하고 getter는
  재귀 복사 DTO를 반환합니다.
- **Ports and Adapters**: Storage는 raw JSON, opaque token, CAS만 알며 alliance/market 업무 명령을 모릅니다.
- **Strategy/Policy**: 성장, 성격, 탐험, 전투 선택과 결정론 random 정책을 교체 가능한 작은 역할로 둡니다.
- **Observer/Event Bus**: UI 응답은 sequence polling 대신 topic+operation id를 구독합니다.
- **Projector/Presenter**: aggregate나 Entity를 Client로 넘기지 않고 화면에 필요한 DTO만 만듭니다.
- **Registry**: 저장 domain key·component·schema·크기 정책은 `PersistenceDomainData.csv`가 소유합니다.

### 등록 경계와 공통 단위 감사

MSW `Logic`은 `.mlua`와 Maker가 생성한 `.codeblock` 쌍이 있어야 런타임 singleton으로 등록됩니다.
따라서 `.mlua`만 있던 과도기 Catalog를 별도 서비스나 호환 alias로 남기지 않고, 이미 등록된 가장 가까운
소유자에 책임을 흡수한 뒤 미등록 파일을 제거했습니다.

| 제거된 과도기 명칭 | 최종 등록 소유자 | 흡수 근거 |
|---|---|---|
| `InventoryCatalogLogic` | `InventoryOperationCatalogLogic` | 기본 stackable, inventory operation rule, 장비 분해 보상은 같은 인벤토리 연산·검증 경계입니다. |
| `RequestRateLimitCatalogLogic` | `PersistenceRuntimePolicyCatalogLogic` | 요청 제한과 load/save/retry 정책은 bootstrap이 소비하는 서버 런타임 정책이라는 같은 변경 이유를 가집니다. |
| `SettlementRewardCatalogLogic` | `ResourceEconomyCatalogLogic` | 지갑·보상 선택·정산 등급과 지급 계산은 하나의 재화·보상 경제 경계입니다. |

이 구조는 미등록 singleton 호출과 중복 cache 생명주기를 없애고, 이 세 책임에서 소비자 → 등록 Catalog
방향만 남깁니다.
등록 Catalog는 자신을 사용하는 Component/Application/Domain을 역참조하지 않으며, 제거된 명칭을 향하는
호환 wrapper도 두지 않습니다.

`EquipmentCatalogLogic`은 별도의 데이터 오류가 아니라 **Maker active registry가 stale한 등록 문제**도 실제로 겪었습니다. 당시 디스크의 `.mlua`/`.codeblock` 쌍과 metadata는 정상이었고 build Error/Warning도 0이었지만, 런타임의 `_EquipmentCatalogLogic`이 `nil`이어서 `OnBeginPlay` positive log가 나오지 않았습니다. 해결할 때 기존 property와 method 이름·signature·`@ExecSpace`를 그대로 보존하고, 52개 인라인 장비 정의만 `EquipmentCatalogData`/`EquipmentAliasData` 로더로 바꾼 뒤 Maker Stop → Refresh Workspace로 codeblock을 재등록했습니다. `.codeblock`은 직접 편집하지 않았습니다. 최신 Play에서는 `DE-GDD09 EQUIPMENT_DATA_OK templates=52 weapons=20 armor=15 accessories=17 source=EquipmentCatalogData+EquipmentAliasData`가 확인되어 singleton 등록과 실제 데이터 로드를 함께 입증합니다.

이 사례를 release 규칙으로 고정했습니다. method body만 바꾸고 선언 표면을 유지한 변경은 기존 등록 identity를 보존하는 body-only 변경이며 정상 Refresh로 충분합니다. property/method 추가·삭제·rename, 타입·signature·`@ExecSpace`, script 종류·상속 변경은 공개 표면 변경이므로 Maker가 해당 `.mlua`를 다시 import해 `.codeblock`을 재등록한 뒤 실제 조회·호출 로그를 확인해야 합니다. 디스크 pair 존재만으로 등록 성공이라 판정하지 않습니다.

프로젝트 공통 basis-points 분모는 하위 Catalog끼리 서로 참조해 맞추지 않습니다. 상위 composition root인
`ProjectReadinessLogic`이 모든 대상의 load 성공 뒤
`_CombatDefinitionRepositoryLogic:GetCombatInteger("BASIS_POINTS")`를 canonical로 읽고, Resource Settlement의
`BASIS_POINTS`, Exploration의 `BASIS_POINTS_FULL`, Champions League와 Snapshot
Match의 `BASIS_POINTS_DENOMINATOR`를 비교합니다. canonical이 유효하지 않으면
`BASIS_POINTS_CANONICAL_INVALID`, 값이 다르면 `BASIS_POINTS_MISMATCH_<SOURCE>`로 준비도를 닫습니다. 따라서
공통 convention 검증을 추가해도 하위 Catalog 상호참조나 순환 의존은 생기지 않습니다.

## 5. DB·데이터 구조 판정

정적 DB는 한 표당 한 책임을 지며 `DataSetManifestData.csv`가 전체 디렉터리 역할을 합니다.
새 표는 CSV와 동일 basename의 UserDataSet, 고유 UUID, manifest 행, strict Catalog, readiness gate를
동시에 추가해야 합니다.

주요 소유 경계는 다음과 같습니다.

| 변경 종류 | 단일 진실 원천 |
|---|---|
| 캐릭터 이름·외형·생성·관계 레벨 | `CharacterNamePoolData`, `CharacterGenerationRuleData`, `CharacterRelationshipLevelData`, `AvatarPart*Data` |
| 성장·스킬 | `Growth*Data`, `SkillCatalog/Presentation/Visual/SystemRuleData` |
| 공용 UTC 일·주 단위 | `CalendarRuleData` |
| 장비 | `EquipmentCatalog/Visual/AliasData`, 분해는 `EquipmentDismantleRewardData` |
| 던전·탐험 | `Dungeon*Data`, `Exploration*Data`, `AutoDirectiveData`, `AutoExploration*Data` |
| 전투 | `CombatFormulaData`, `CombatRuntimeRuleData`, `CombatSkill/EffectData` |
| 시설·생명주기 | `Lifecycle*Data`, `CharacterLifecycleRuleData`, 승급·은퇴 typed data |
| 플레이어 저장 런타임 정책 | `PersistenceRuntimePolicyData` |
| 공유 저장 정책 | `SharedStoragePolicyData` |
| entitlement·상점·시장 | `Entitlement*Data`, `ShopProductData`, `Market*Data` |
| 클라이언트 화면 튜닝 | `UIPresentationRuleData`, `FacilityPresentationRuleData`, `ManualPresentation*Data`, `ExpeditionPresentation*Data` |
| UI·서버 문구 | `Locale*Data` 8개(도메인별 분할), `SystemTextData`, `ContentLocaleKeys` |
| RUID | 전용 `*VisualData`, 공용 logical/default `PresentationAssetData`, PC/mobile 최종값 `PresentationAssetVariantData`, BGM `BGMTrackData` |

코드에 있던 정찰/전투/탐험/시설/시즌/연맹/시장/정산/캐릭터 수치와 프레젠테이션 좌표·색상은
도메인별 typed rule로 이동했습니다. basis-point와 percent 단위처럼 persisted schema를 정의하는 행은
`min=max`와 exact 검증으로 잠가 일반 밸런스 조정과 구분합니다.

장비·인벤토리 경계도 다음과 같이 정리했습니다.

- `EquipmentCatalogData`가 52개 canonical 장비를, `EquipmentAliasData`가 구버전 alias → `templateId` 호환 FK를 소유합니다. 조회 결과는 alias로 접근해도 항상 canonical `id`를 유지하므로 저장 payload에 호환 alias가 새로 기록되지 않습니다.
- `ResourceLedgerData`가 메소(골드)·지갑 재화·창고 stackable을 한 표에서 소유합니다(`store` = 물리 저장 위치, `category` = 의미 태그). 장비 분해 산출물은 이 표의 `store=WALLET` 행입니다. 예전의 `WalletCurrencyData` / `InventoryStackableData` 두 표는 삭제되었습니다.
- 기존 `EQUIPMENT_DISMANTLE_REWARD_DATA_INVALID`의 원인은 `EquipmentDismantleRewardData.rewardId`를 stackable ID로 검증한 잘못된 FK였습니다. 현재 `InventoryOperationCatalogLogic`은 `_ResourceEconomyCatalogLogic:GetWalletDefinition(rewardId)`로 원장의 `store=WALLET` 행을 검증하고, 레벨 1~10의 연속성·동일 reward 집합·레벨별 양수 보상·복합 key 중복도 함께 검사합니다. 이 카탈로그는 `DE-DATA INVENTORY_OPERATION_CATALOG_READY dismantleLevels=1-10 stackables=<N> source=UserDataSet`로 원자 로드를 알립니다. `<N>`은 원장의 `store=STACKABLE` 활성 행 수이므로 원장 표를 늘리면 함께 올라갑니다 — 아래 2026-07-15 관측 블록의 `stackables=24`는 `InventoryStackableData` 시절 수치이고, 원장 통합 후 기준값은 46입니다.

성장방침 저장 계약은 CUSTOM을 **주력 1개 + 서로 다른 보조 2개**로 고정했습니다. 구버전 payload가 여러 주력/보조를 갖거나 중복·무효 stat을 포함하면 `CharacterDataComponent.MigrateToCurrent()`가 모든 지원 schema에서 `CharacterDomainLogic.BackfillCharacter()`를 호출합니다. `GrowthPolicyRulesLogic.NormalizeCustomPolicy()`는 유효한 기존 주력의 첫 값을 주력으로 보존하고, 남은 기존 주력 → 기존 보조 → canonical stat 순서로 보조 2개를 결정론적으로 채워 초기화나 무작위 재선택 없이 이관합니다. 실제 이관 시 `DE-GROWTH CUSTOM_POLICY_MIGRATED character=<id>`를 남깁니다.

MSW의 `LuaTableToJsonType.UnknownType`은 완전히 빈 중첩 `{}`가 배열인지 객체인지 encoder가 추론하지 못할 때 발생했습니다. ActiveRun·PendingJob·Bridge 저장/전송 경계는 JSON primitive, 순수 dense array, string-key object만 재귀 복사하고 비어 있는 optional branch와 engine value를 생략하며, reader가 `or {}`로 복원합니다. 공유 공개 snapshot은 `SharedEndgameStorageLogic.NormalizePublicJsonValue()`가 같은 정규화를 수행하면서 mixed/sparse table, 순환, 비정상 number, 깊이 초과를 명시적으로 거부하고 `pcall(JSONEncode)` 뒤에만 게시합니다. 따라서 이전처럼 원시 aggregate를 곧바로 JSON encoder에 넘기지 않습니다.

최종 diff의 계약 회귀도 함께 수정했습니다. 장비 read-model은 Catalog의 canonical 필드 `name`을 Client DTO의 `displayName`으로 투영하고 저장 aggregate에는 표시 필드를 섞지 않습니다. 소유권 이관은 `CharacterDomainLogic.SanitizeTransferCharacter()`에서 `pendingLevelUps`와 구버전 단수 필드 `pendingLevelUp`을 모두 제거합니다. 자동 정산은 `SETTLEMENT + result.status=COMPLETE`만 terminal/중복 완료로 취급합니다. 일반 실패는 Unit of Work를 rollback하고 작업을 `CLAIMABLE`로 복원해 재시도하며, `BLOCKED_USER_CHOICE`만 이미 만든 경험치·선택지 checkpoint를 보존한 채 선택 완료 후 재청구하게 합니다. 과거에 저장된 `SETTLEMENT + BLOCKED` 작업은 개별 호출자가 해석하지 않고 `PendingJobComponent.RefreshAutoExploration()`에서 transition/result를 정리해 `CLAIMABLE`로 중앙 이관합니다.

PRESENTATION 전수 감사에서는 대상 10개 UI facade의 라이브 튜닝 후보를 0으로 만들었습니다. 화면 값은 client-safe typed catalog가, 서버 업무 규칙은 snapshot/listing/activity/season DTO가 소유합니다. 남아 있는 `3`/`4`는 고정 버튼·후보 위치 계약, smoothstep의 `3-2t`는 수학식, 시간 단위는 공용 변환 계약으로 별도 분류되어 밸런스 데이터와 섞이지 않습니다.

## 6. 사람이 직접 하는 콘텐츠·에셋 유지보수

- `node tools/msw/inventory/data_inventory.cjs --summary`: 표 이름, category, PK, 실제/최소 행과 설명
- `node tools/msw/inventory/skill_inventory.cjs --summary`: 스킬 등급·종류별 개수와 Definition/Presentation/Visual 문제
- `node tools/msw/inventory/skill_inventory.cjs --id=<skillId>`: 한 스킬의 수치·별칭·액션·RUID·전투 연결
- `node tools/msw/inventory/asset_inventory.cjs map01 --summary`: 맵 모델 사용량, RUID 개수와 가장 많이 쓰는 10개
- `node tools/msw/inventory/asset_inventory.cjs map01 --ruid=<RUID>`: 정확한 entity path와 사용처

현재 `map01`은 MapleTile(`TileMapMode=0`)입니다. `.map`/`.ui`/`.model` JSON은 직접 수정하지 않고
MapBuilder/UIBuilder/ModelBuilder 또는 Maker를 사용합니다. 코드에는 32자리 raw RUID를 허용하지 않으며
release audit가 발견 즉시 실패합니다.

## 7. 의도적으로 코드에 남는 값

- payload `schemaVersion`과 migration 분기
- DTO 배열 index와 empty/identity 값
- MSW DataStorage 결과 코드 `1000002`(미존재), `2000000`(CAS 충돌)
- 출시된 영속 ID의 prefix·길이 호환 계약
- hash/mixer의 결정론 알고리즘 상수와 테스트 fixture
- Catalog가 데이터 오염을 막는 안전 범위

이 값은 운영자가 밸런스처럼 바꾸면 저장 호환이나 replay 결정론이 깨집니다. 주석과 문서로 이유를
남기고, 반복 알고리즘은 공통 Strategy로 모읍니다.

## 8. 검증 완료 조건

정적 완료 조건:

1. `audit_release.cjs` 결과 `ok=true`
2. mutual/SCC/application-peer/layer/back-reference/oversized 전부 0
3. manifest 미등록·행 부족·PK 중복·UUID 중복 0
4. 한국어 코드 문구, raw RUID, UI 직접 DataService, Application UoW 우회 0
5. 각 도메인 결정론·공개 계약 회귀 mismatch 0

런타임 완료 조건:

1. Maker Stop → Refresh Workspace
2. build error 0
3. Play 후 runtime error 0
4. `ProjectReadinessLogic:EnsureReady()` 성공
5. 주요 신규 Catalog load, 방어적 복사, UoW/CAS와 대표 UI 흐름 probe 성공

2026-07-15 12:49 최신 통합 Play의 직접 근거는 다음과 같습니다.

- build: Error 0, Warning 0; runtime: Error 0, Warning 0
- `DE-GDD09 EQUIPMENT_DATA_OK templates=52 weapons=20 armor=15 accessories=17 ...`
- `DE-DATA INVENTORY_OPERATION_CATALOG_READY dismantleLevels=1-10 stackables=24 ...`
- `DE-ARCH PROJECT_READY source=MANIFEST_AND_TYPED_CATALOGS`
- `DE-PH10 CONTENT_OK datasets=141 rows=5789 ... refs=true ruids=true actionLayers=true`
- `DE-PH3 LOAD_OK keys=8 migratedKeys=0 schemaMigrated=0 ...`
- 동일 로그 버킷에서 `LEA-3001`, `LuaTableToJsonType.UnknownType`는 0건

증거 범위도 과장하지 않습니다. 이 로그인 프로필은 `migratedKeys=0`이므로 CUSTOM 레거시 이관 branch를 이번 Play에서 직접 실행한 것은 아니며, 전용 `DE-GROWTH CUSTOM_POLICY_MIGRATED` 로그가 회귀 증거입니다.

**2026-07-27 W5 갱신 — `DomainFixtureData` + `TestingFixtureRunnerLogic` 직접 계약 fixture로 §8 미증명 항목을 회귀 고정했다.**

| 계약 (§8 미증명 목록) | fixtureId | 검증 방식 |
|---|---|---|
| 장비 표시 투영 | `EQUIP_DISPLAY_PROJECT` | `PlayerClientSnapshotProjectorLogic:ProjectInventory` → catalog `displayName` |
| 양쪽 pending 필드 제거 | `AUDIT_DUAL_PENDING_CLEAR` | command + move from/to 동시 클리어 |
| 자동 정산 `COMPLETE` | `SETTLEMENT_RESUME_COMPLETE` | `SettlementLogic:ResumeAll` terminal state |
| 자동 정산 일반 실패 | `SETTLEMENT_RESUME_FAIL_GENERIC` | `BLOCKED_INVENTORY` → `INVENTORY_FULL` |
| `BLOCKED_USER_CHOICE` | `SETTLEMENT_RESUME_BLOCKED_CHOICE` | blocked choice terminal state |
| 레거시 `SETTLEMENT+BLOCKED` | `SETTLEMENT_LEGACY_JOB_BLOCKED` | `JOB_NOT_READY` gate |
| 공개 snapshot publish | `PUBLIC_SNAPSHOT_PUBLISH` | `SharedEndgameStorageLogic:PublishSnapshot` (maker-local) |

`MINIGAME_RESOLVE_SITE` 1건도 같은 회차에 추가했다.

> **2026-07-28 갱신**: fixture는 **54건 / failed 0**이다. 2026-07-27의 58건에서 4건이 줄어든 것은
> W13 sunset으로 레거시 코덱 왕복 fixture(`ITER_CODEC_*`)를 제거했기 때문이다 — 검증 대상 코드가
> 사라졌으므로 fixture도 함께 은퇴시켰다. Play 로그 마커: `DE-TEST DOMAIN_FIXTURE_OK cases=54 failed=0`.

레거시 fixture 로그인과 실제 수동 탐험 dispatch/publish도 최종 회귀 시나리오에 유지합니다. 정적 감사만 통과하고 “실행된다”고 결론 내리지 않습니다.

### 2026-07-28 sunset 후 런타임 근거

- build: Error 0 (전량 Info 383건); runtime: Error 0, Warning 0 (normal 170건)
- `DE-ARCH PERSISTENCE_CODEC_READY pattern=Strategy characters=TEXT_KEYS_2 activeRun=TEXT_KEYS_2`
  — 이전의 `legacy=PACKED_1,PACKED_3` 절이 소멸했다
- `DE-PERSIST CODEC_PROFILE_CENSUS state=REWRITE_COMPLETE keys=8 legacy=0 unwrapped=0 clean=8`
- `DE-PH3 LOAD_OK keys=8 migratedKeys=0 schemaMigrated=0 storage=ProfileCode owner=ProfileCode` — 세이브 유실 0
- `DE-DATA PERSISTENCE_CODEC_ALIASES_READY characters=103 activeRun=197` (별칭 CSV 300행 무변경)
- `DE-ARCH PROJECT_READY source=MANIFEST_AND_TYPED_CATALOGS`

## 9. 미결 항목(구조·운영 후속)

구조 개선 계획서는 전부 [`Archive/`](../Archive/README.md)로 보관됐다
(3~4차 / 5차 F1~F15 / 후속 W1~W15 / 6차 / 7차).
출시 전 확인은 `Docs/Operations/Release_Runbook.md`와 연동한다.

**하드 실패로 남은 구조 부채는 없다** (`failures=0`). 아래는 경고 수준의 관찰 항목이다.

| 항목 | 상태 | 관리 주체 |
|---|---|---|
| 확장 그래프 순환 (`augmentedMutual` 2 / `augmentedScc` 1) | 경고 유지. topic 경유 런타임 도달성이며 토큰 그래프는 `mutual=0 scc=0` | 해소는 구독자 이동 또는 topic 재지정. 기준선으로 덮지 않는다 |
| `master/skills.json` 위치 선택자 2건 | 경고 유지. `role=reference`라 재생성 보장 대상이 아니고, 선택자 교정은 콘텐츠 저작 판단이므로 게이트가 추측하지 않는다 | `MASTER_POSITIONAL_SELECTOR` |
| `silentValidationBail` 70 / `diagnostics` 130 | 게이트 판정 대상은 `silentValidationBailGap`(=0)이다. 절대값은 참고 지표 | `audit_baseline.json`의 Gap 계약 |
| `tuningNumberCandidates` 142 vs 기준선 142 | 여유 0. 1건만 늘어도 실패하며 추가 하향은 실제 후보 제거 후에만 가능 | `Docs/Hardcode_Tuning_Exceptions.md` |
| `CombatDeterminismFixtureLogic`의 `PATROL_BEGIN`/`PATROL_STEP` 분기 | 발화측 0건이라 도달 불가. "patrol cue가 다시 생기지 않음"을 지키는 회귀 가드로 존치 | 삭제하면 재도입을 잡을 곳이 없어진다 |


### 2026-07-29 실측 — 6차 개선 계획서 종결분

6차 계획서(`Archive/Architecture_Improvement_Plan_6th_20260728.md`) 집행이 끝났다.
게이트는 `ok=true failures=0 warnings=3`으로 시작·종료 시점이 동일하다(§2 기준선 불변).

| 커밋 | 항목 | 실측 근거 |
|---|---|---|
| `251478b` | DE-S6 상시 로그 9건 제거 | 전투 지문 바이트 동일 |
| `8b99da6` | SettlementLogic 죽은 표면 18개 제거 | 486→266줄, 28→10메서드 |
| `0ee618f` | 결정론 보상 룰 복제 3건 제거 (V-3) | POLICY를 소유자 확정. 266→234줄 |
| `faf6d36` | 순수 위임 래퍼 3개 제거 (V-5) | 6시나리오 `match=true`, 핀 `be8b586f` |
| `5a6a8fb` | `any` 파라미터 필드 쓰기 5건 타입 노출 (V-2) | 빌드 Error 델타 **0** (HEAD 0 vs 변경후 0) |
| `bc8315a` | 수동 RPC 템플릿 10건 → `DispatchMutation` (V-4) | 272→237줄, `RATE_LIMITS_READY functions=77` 불변 |

**Phase 3 (U-1~U-8) 판정 — 계획서 표기가 낡았을 뿐 구현은 완료 상태였다.**
2026-07-29 Play 1회로 런타임 발화를 확인했다:

```
DE-U2 TAB_SELECTED tab=CHARACTER                      (활성 탭만 렌더)
DE-U4 DISPATCH_REQUEST_PHASE_READY phase=IDLE          (phase enum 통합)
DE-U4 MANUAL_REQUEST_PHASE_READY phase=IDLE
DE-U6 SESSION_RESET layer=BASE screen=HOME             (ResetSession 축소)
DE-U7 DISPATCH_UNWIRED / DE-DISPATCH UI_READY steps=4  (공용 헬퍼)
DE-U8 REPLAY_CUE_DISPATCH_READY routes=20              (문자열 디스패치 테이블화)
DE-U8 SKILL_MODE_DISPATCH_READY modes=4
```

U-1(카운트다운 부분 패치)은 마커가 없으나 `SupportTickSquadOverviewCountdown`이
signature 비교로 상태 전이 시에만 풀 렌더하고 그 외에는 라벨만 패치한다(코드 판독).
U-3은 `DE-U3 TIMER_STATE`, U-5는 타이머 id 저장(`unitMotionTimerIds` /
`PortraitEmotionTimerId`) + `table.concat` + `IsPublishedPlay` 게이트로 확인했다.

**기각된 항목:** S-3·S-4·S-5(전투 미시 최적화) — 실측(전투 6판 합 31ms, 런 1회 66~80ms)이
계획서의 High/Medium 등급을 기각. **현재 콘텐츠 규모 조건부**이며 G-6이 재평가 트리거다.

**영구 포기:** C-1(개선 전/후 카운트 비교) — 개선 전 수치가 기록되지 않아 재구성 불가.

#### G-6 성능 기준선 — 실측과 불일치하나 유지 결정

`TestingFixtureRunnerLogic:19-20`의 `baselineWorstMs=80` / `warnThresholdMs=240`.
같은 날 7회 부팅 `worstRunMs` 관측:

| 회차 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|--:|--:|--:|--:|--:|--:|--:|
| ms | 164 | 85 | 99 | 95 | 88 | 89 | **134** |

정렬 85 / 88 / 89 / 95 / 99 / 134 / 164 · median 95. **80은 7회 전부보다 작다.**

7회차(134)가 나오면서 "85~99가 정상 범위"라는 6회차 시점의 판단도 **약화됐다** —
164를 단발 이상치로 본 근거가 흔들린다. 분포는 85~164로 넓다.

기준선을 올리지 않은 이유는 Guide §9.1-5(기준선 상향 금지)와 외형이 동일하기 때문이며,
예외 판단을 작업자가 단독으로 하지 않았다(유지 결정).

**남는 부채:** warn 임계 240은 최대 관측 164보다 크므로 **7회 모두 침묵**했다.
정상 범위가 넓고(85~164) 임계가 그보다 위에 있어, G-6이 의도한 "콘텐츠 규모 성장이
S-3~S-5 기각을 뒤집는 시점 검출"의 민감도가 낮다. 분산의 원인(머신 상태 / 시드 편차 /
실제 코드 경로)은 **특정하지 못했다.**

### 2026-07-30 실측 — 7차 개선 계획서 종결분

7차 계획서(`Archive/Architecture_Improvement_Plan_7th_20260730.md`)의 A/P/T/D 전 항목을
종결했다. 세부 전후 수치와 항목별 로그는 보관 계획서에 남기고, 현재 구조 판정은 §2가 소유한다.

| 범위 | 반영 결과 | 검증 근거 |
|---|---|---|
| A-1~A-3 | Catalog 검증 실패 소유권 통합, Skill 유령 facade 제거, Character Meta RPC를 인증 파생 규칙이 있는 공용 dispatch로 통일 | rate limit 79개 등록, 인증 게이트 생존 시험, build Error 0 |
| A-4~A-6 | `GrowthLogic` 죽은 표면 6개 삭제, 공개 snapshot 실패를 envelope로 통일, 무정보 `AutoExplorationFacadeSupportLogic` 제거 | 역할·레이어 위반 0, Application public bare nil/false 0 |
| P-1~P-3 | replay ordered-unit 재사용, 수동 탐험 tick entity 캐시, published play 성공 로그 게이트 | 100 tick scratch table 0, tick `GetEntityByPath` 0, runtime severe 0 |
| P-4 | 수동 탐험 graph/detail을 raw dirty signature로 조기 종료 | 동일 상태 20회 평균 603.65ms → 222.6ms (**63.1% 감소**) |
| T-1~T-2 | Snapshot/Skill Catalog와 Rival Policy를 역할 폴더로 이동, legacy 역할-이름 불일치 3곳에 의도 고정 | `.mlua`/`.codeblock` 273쌍 일치, 이동 등록 positive log |
| D-1~D-6 | 정본 수치 동기화, tuning 142/142 유지, G-6 사용자 결정 유지, 저장 write 예산 7 fixture, 경고 3건 관찰, 필러 주석 762로 감소 | `STORAGE_WRITE_BUDGET_OK cases=7`, gate `ok=true failures=0 warnings=3`, build 368 Info / Error 0 |

런타임 최종 증거는 `PROJECT_READY`, `LOAD_OK keys=8`,
`LOGIN_WRITE_BUDGET calls=0 max=2 ok=true`, severe 0이다. D-5의 augmented 경고 3건은
topic 경유 런타임 도달성으로 분류해 기준선으로 숨기거나 억지 재배선하지 않았다.

### 종결된 항목 (이력)

| 항목 | 종결 |
|---|---|
| 레거시 persistence 코덱 물리 제거 | **완료 (2026-07-28)**. `LEGACY_CODEC_SUNSET_ENABLED=1`, 레거시 디코더 3파일(697줄) + `.codeblock` 쌍 제거, `codec_sunset_status.cjs` → `operationalGate="SUNSET_COMPLETE"`. 집행 근거는 [`Archive/Codec_Sunset_Execution_Plan_20260728.md`](../Archive/Codec_Sunset_Execution_Plan_20260728.md) |
| `PlayerResource` 에너지·지갑 행위 로직 이관 | **완료 (2026-07-27)**. 판정: Component(163행)는 payload 캐시·`GetData`/`Hydrate`·Support 위임만 담당하고 행위는 이미 `PlayerResourceSupportLogic`에 있어 추가 이관 불필요. `any owner` 15건을 `table data` in / `payloadJson` out으로 전환해 self-injection 엣지 0 |

## 2026-07-26 전투 전환 감사

서버 권위 x축 콜라이더와 cue-only 클라이언트로 전환했다. 전투 소스와 전투 CSV의 구형 위치 순서 선택자 검색 결과는 0건이다. 결정론 게이트는 실제 mLua 메서드/CSV 계약 및 Maker 지문 로그를 대조한다.

## 2026-08-04 세션 노드 레이아웃 결함 수정 집행

- 소비처 미배선 표면(의도적): 진입점 `GameRequestBridgeExplorationLogic:RequestGetManualReplay`와 `ExplorationSettlementApplicationLogic:LoadManualReplay`는 저장·검증·조회 표면까지만 제공하며 클라이언트 소비처는 만들지 않았다. 향후 배선은 `OPEN_MANUAL`로 진입하는 수동 탐험 이력 화면이 선택한 `runId`와 요청 추적용 `requestId`를 payload로 전달하고, `ManualReplay` 응답의 `payloadJson`을 검증 후 재생 프리젠터에 넘기는 계약이 먼저 확정돼야 한다.
- 레이아웃 알고리즘은 `session-role-shuffle-v2`로 상향했고 ELITE를 역할 셔플에 포함했다. PORT는 휴식 노드이며 `DUNGEON_RUNTIME_REST_*` 키는 호환성을 위해 유지한다.
- 지문 시드 17은 `ExplorationNumericRuleData.csv`의 `DUNGEON_NODE_LAYOUT_FINGERPRINT_SEED`로 이관했다. 하드코드 감사의 tuning 후보는 143에서 142로 복귀했다.
- `SelectNodeLayoutPorts`의 restart별 `_AsyncSnapshotLogic:CopyValue`를 재사용 배열의 얕은 초기화로 교체했다. 시드 도메인 `PORT_GREEDY:<distance>:<restart>`는 유지했다.
- 후속 구간 계측(2026-08-04): `DE-PERF AUTO_BASELINE_WARN samples=12 worstRunMs=846 worstSeed=11 worstLayoutMs=6 layoutSumMs=43 sumMs=3962 ... runOk=true replayMatch=true`. 레이아웃 생성 최악값은 전체 최악 실행의 약 0.7%이고 합계도 약 1.1%이므로 레이아웃 생성은 지배 구간이 아니다. 임계값(`baselineWorstMs=80`, `warnThresholdMs=240`)은 올리지 않았고, 남은 경고는 이번 레이아웃 변경과 무관한 기존 시뮬레이션 비용 특성으로 기록한다.
- 로컬 검증: 레이아웃 회귀 `failures: []`, release audit 실패 배열은 기존 15건과 문자열 단위 동일, `tuningNumberCandidates=142`.
- 후속 호스트 검증(2026-08-04): `RunHistoryComponent` 수신 타입과 호출부 정적 캐스트를 정합화한 뒤 Stop → Refresh → Build Console 388건 중 Error 0. Play에서 `DE-TEST DOMAIN_FIXTURE_OK cases=73 failed=0`, `DE-ARCH PROJECT_READY source=MANIFEST_AND_TYPED_CATALOGS`, 위 구간 계측과 `runOk=true replayMatch=true`를 확인했다. `Navigate("OPEN_MANUAL", "")`는 `DE-UI OWNER layer=MODAL screen=MANUAL_DUNGEON modalCount=1` 및 `CHK layer=MODAL screen=MANUAL_DUNGEON`을 남겼고 `ROUTE_UNKNOWN`/런타임 Error는 없었다.
- 계획서 `Session_Node_Layout_Fix_Plan_20260804.md`는 R1에 따라 `Archive/Session_Node_Layout_Fix_Plan_20260804.md`로 보관했다(N2가 이미 `ExploreNodes` join 동아리식 번호라 변경하지 않음).
