# feature/League 구조 개선 계획서 (2026-08-27)

> **⛔ 이 문서는 2026-08-27 단계 12 완료 시점에 동결됐다.**
>
> 진행 중 계획은 [`League_Structure_Remaining_Work_Plan_20260827.md`](League_Structure_Remaining_Work_Plan_20260827.md)
> (이하 2차 계획서)가 승계한다. **새 작업은 2차 계획서의 실행 순서를 따른다.**
>
> 이 문서는 두 가지 이유로 정본으로 남는다 — ① §2~§6의 문제 서술과 근거 수치는 단계 1~12의 판단
> 근거이고, ② §10의 세션 1~5 진행 기록은 실측 사실의 기록이다. **소급 수정하지 않는다.**
>
> 단, 아래 다섯 곳은 실측으로 반증됐으므로 2차 계획서의 정정을 우선한다.
> §2.3(master 세대 표류 — 이 문서 내 정정 반영됨) · §3.3(74/110이 이미 헬퍼 경유) ·
> §5.1(표 수치는 로그 줄 수이지 반복 빈도가 아니다) · §5.2(상위 2파일은 이미 최적화됨) ·
> §8(locale 고아 39건을 "유의미하지 않다"고 제외한 판단 — 전체의 21%였다).
>
> **여섯 번째 (2026-08-27 추가): §0.1 · §6.6 · §7.1 · §7.2의 `feature/UI&UX` 병합 전제는
> 사실이 아니었다.** 그 브랜치는 계획서 작성 시점에 이미 `develop`에 병합(PR #1 `95105202`)되고
> `feature/League`가 흡수(`f82216ef`)한 상태였으며, 원격 브랜치도 삭제돼 있었다.
> `git branch -a`에 remote-tracking ref가 보이는 것을 "미병합"으로 오독한 것이다.
> 따라서 **단계 19(병합)는 존재하지 않는 작업이고, 단계 20·21의 선행 조건도 없다.**
> 근거와 근본 원인은 2차 계획서 §5.1.

이 문서는 `feature/League` 브랜치와 그 안에 흡수된 `develop`(→ `feature/UI&UX` PR #1 포함) 머지분을
대상으로 클래스 구조·객체지향 설계·폴더 구조·최적화·기타 유지보수 리스크를 검토한 결과와, 항목별
개선 지시서다.

> **진행 상황은 [§10 진행 현황](#10-진행-현황-2026-08-27-세션-1-기록)에 있다.** 이어서 작업하는 사람은
> §7.2 표와 §10을 함께 읽는다 — 어디까지 끝났고, 무엇이 실측으로 확인됐고, 무엇이 아직 추정인지가 거기에 있다.

**이 문서는 코드를 포함하지 않는다.** 각 항목은 다른 작업자(사람 또는 AI)가 그대로 실행할 수 있도록
"문제 / 근거(실측) / 개선 방향 / 영향 범위 / 완료 판정"으로 기술한다. 규칙의 정본은
[`Architecture_Guide.md`](Architecture_Guide.md)이고, 이 문서는 **그 규칙과 현재 코드의 격차**만 다룬다.

---

## 0. 검토 범위와 측정 방법

### 0.1 대상

| 항목 | 값 |
|---|---|
| 브랜치 | `feature/League` (HEAD `408f5a8d`, 2026-08-27) |
| 비교 기준 | `develop` (`15aed544`, 2026-08-19) = merge-base |
| 커밋 | `develop..feature/League` 26개(머지 4 포함, 비머지 22) / `feature/League..develop` 0개 (develop 완전 흡수) |
| diff | 286 파일, +120,116 / -72,706 |
| 흡수된 머지 | `f82216ef`(develop → League), 그 안에 `95105202`(PR #1 `feature/UI&UX` → develop) |

`origin/feature/UI&UX`는 아직 살아 있는 브랜치이므로, 이 문서의 폴더·`.ui` 관련 항목은
**그 브랜치와의 다음 병합 충돌 비용**을 함께 고려해 순서를 정했다(§7).

### 0.2 측정 방법

판정은 추측이 아니라 프로젝트가 이미 가지고 있는 감사 도구의 실측값을 근거로 한다. 재현 절차:

```text
# League 기준
node tools/msw/audit_release.cjs
node tools/msw/inventory/architecture_inventory.cjs --summary
node tools/msw/inventory/hardcode_inventory.cjs --summary

# develop 기준 (동일 명령을 develop worktree에서)
git worktree add ../DE_baseline_develop develop
```

두 결과의 `failures` 배열을 집합 차분해 **League가 새로 유발한 것 / develop에서 물려받은 것**을
분리했다. 이 구분이 이 문서 전체의 우선순위 근거다.

> 검토용으로 만든 `../DE_baseline_develop` worktree와 `.ai-bridge/_*` 임시 산출물은 이 계획서 작성
> 시점에 제거했다. 재검증이 필요하면 위 명령으로 다시 만든다.

> **검증 이력 (2026-08-27, 2차 교차 검증)**: 위 절차를 독립 재실행해 §0.3의 League/develop 지표
> 전부(219/307, 439/401, scc 5/6, oversized 40/41, 집합 차분 신규 48·해소 136), 오탐 3종의 원인
> 라인, 리플레이 SCC 폐쇄 엣지(:362), context 필드 33개·기록 클래스 10개, `Shared/UIShell` 67파일,
> 미등록 7클래스, 감사 보고서 표류를 모두 실측으로 재확인했다. 단 초판의 §3.1-④ "게이트 회피
> rebind" 판정은 게이트 파서(`countSelfInjection*`는 any 타입 한정) 실측으로 **오판으로 확인되어
> 본문을 정정**했고, 그에 딸린 단계 3 순서 제약과 완료 판정(`selfInjectionParam` 감소 기대)도 함께
> 고쳤다.

### 0.3 핵심 지표 실측 대조

| 지표 | develop | League | 계약/예산 | 판정 |
|---|---:|---:|---|---|
| `audit_release.cjs` `ok` | **false** | **false** | true | ❌ 양쪽 red |
| `failures` | 307 | 219 | 0 | ❌ |
| classes / edges | 401 / 1,767 | 439 / 1,921 | — | 밀도는 유지(4.41→4.38) |
| `oversizedClasses` | 41 | 40 | 0 | ❌ |
| `mutual` / `scc` | 10 / 6 | 9 / 5 | 0 / 0 | ❌ |
| `roleDependency.violations` | 15 | 13 | 0 | ❌ |
| `selfInjectionParam` | 21 | 21 | 0 | ❌ 정체 |
| `hotPathCatalogLookup` | 73 | 76 | ≤36 | ❌ 악화 |
| `tuningNumberCandidates` | 581 | 798 | ≤143 | ❌ 크게 악화 |
| `silentValidationBail` | 97 | 113 | Gap 0 | ❌ 악화 |
| `uiEntityMax` | 178 | 200 | ≤173 | ❌ 악화 |
| `.mlua` / `.ui` / CSV | 401 / 29 / 169 | 439 / 34 / 182 | — | +38 / +5 / +13 |
| 서버 RPC | 104 | 109 | — | +5 |

**League가 신규 유발한 failure는 48건, develop에서 해소한 것은 136건이다.** 즉 League는 순증가로는
개선(307→219)이지만, 개선분의 대부분(72건)은 `ManualExplorationActivityPresenterLogic`의 한국어
리터럴 제거와 `master/` 해시 재기록이라는 **일회성 정리**이고, 구조 지표(순환·역할 위반·예산 초과·
하드코딩)는 거의 그대로거나 악화됐다.

### 0.4 이 검토에서 발견한 가장 중요한 사실

`Docs/Architecture_Audit_Report.md`는 자신을 "현행 정본"이라 선언하며 다음을 서술한다.

```text
node tools/msw/audit_release.cjs
  ok=true  failures=0  warnings=3
classes 273 / oversizedClasses 0 / mutual 0 / scc 0
```

**실측은 `ok=false`, `failures=219`, `classes=439`, `oversizedClasses=40`, `scc=5`다.** 문서가 실제와
어긋난 상태에서 개발이 두 달 가까이 진행됐다는 뜻이며, 그 결과 게이트는 "지키는 규칙"이 아니라
"항상 빨간 배경 소음"이 됐다. 아래 모든 항목보다 **P0-1(게이트 신호 복구)이 먼저**인 이유가 이것이다.

---

## 1. 우선순위 요약

| ID | 항목 | 분류 | 심각도 | 근거 |
|---|---|---|---|---|
| **P0-1** | 게이트 신호 복구 — 오탐 제거 + baseline 실측 재기록 + 문서 표류 정정 | 프로세스 | 최상 | §2.1 |
| **P0-2** | 상시 red 회귀 5종 해소 (실제 원인은 3개) | 테스트 | 최상 | §2.2 |
| **P0-3** | `master/` 콘텐츠 생성기 복구 (`monster.mon_root_mite`) | 데이터 계약 | 최상 | §2.3 |
| **P1-1** | 리플레이 `context` 공유 가변 bag 해체 → 5-클래스 순환 제거 | OOP | 상 | §3.1 |
| **P1-2** | 한 줄 pass-through 위임 껍데기 제거 | OOP | 상 | §3.2 |
| **P1-3** | Bridge RPC 보일러플레이트 템플릿화 (109 RPC) | OOP | 상 | §3.3 |
| **P1-4** | `class_roles.csv` 미등록 7클래스 등록 (검사 우회 차단) | OOP | 상 | §3.4 |
| **P1-5** | 하드코딩 RUID 3파일 — 동일 3개 RUID가 두 클래스에 중복 | 데이터 계약 | 상 | §3.5 |
| **P2-1** | `Shared/UIShell` 67파일 단일 폴더 4개 관심사 분리 | 폴더 | 상 | §4.1 |
| **P2-2** | 역할 접미사 ↔ 폴더 불일치 정리 | 폴더 | 중 | §4.2 |
| **P2-3** | 도메인 루트 평면 배치 7곳 레이어화 | 폴더 | 중 | §4.3 |
| **P2-4** | `Priority2` / 마일스톤 이름 도메인화 해소 | 폴더 | 중 | §4.4 |
| **P2-5** | Tutorial 도메인 분열 봉합 | 폴더 | 중 | §4.5 |
| **P3-1** | 무가드 로그 문자열 결합 998개 → 가드 통일 | 최적화 | 상 | §5.1 |
| **P3-2** | 루프 내 카탈로그 조회 76건 호이스팅 | 최적화 | 중 | §5.2 |
| **P3-3** | `GetEntityByPath` 68회 캐시 정책 통일 | 최적화 | 중 | §5.3 |
| **P3-4** | 타이머 25개 소유권·허용목록 정합 | 최적화 | 중 | §5.4 |
| **P4-1** | `tuningNumberCandidates` 581→798 회귀 되돌리기 | 데이터 계약 | 중 | §6.1 |
| **P4-2** | 문자열 키 규칙 조회의 조용한 0 폴백 제거 | 견고성 | 중 | §6.2 |
| **P4-3** | 클래스 예산 초과 40건 — 신규 악화 4건 우선 | OOP | 중 | §6.3 |
| **P4-4** | `TestingFixtureRunnerLogic` 2,107줄 픽스처 분해 | 테스트 | 중 | §6.4 |
| **P4-5** | topic 레지스트리 표류 (`AUDIO_SETTINGS` 미등록) | 데이터 계약 | 하 | §6.5 |
| **P4-6** | UI 엔티티 예산 초과 3파일 | UI | 하 | §6.6 |
| **P4-7** | `silentValidationBail` 97→113 진단 누락 | 견고성 | 하 | §6.7 |

**분류별 총평**

- **객체지향 설계**: 큰 그림(단방향 계층 + 역할 접미사 + 의존 허용표)은 이 규모의 MSW 프로젝트에서
  드물게 잘 잡혀 있다. 문제는 설계가 아니라 **최근 2개월 신규 코드가 그 설계를 우회한 방식**이다.
  구체적으로 ① 무형식 공유 `table` bag으로 클래스 경계를 무력화, ② 줄 수 예산을 맞추기 위한
  위임 껍데기, ③ 검사표 미등록으로 규칙 자체를 건너뛴 신규 서브시스템 세 가지다.
- **유지보수성**: 최대 위협은 코드가 아니라 **게이트·baseline·감사 보고서의 삼중 표류**다. 신호가
  죽으면 위 ①②③ 같은 우회가 비용 없이 축적된다.
- **확장성**: 도메인 경계(Exploration/Expedition 분리, Catalog 소유권, UoW)는 확장에 잘 버티는 형태다.
  반면 `Shared/UIShell` 67파일과 `Priority2` 네이밍은 다음 기능이 들어올 자리를 알 수 없게 만든다.
- **최적화**: 알고리즘 병목보다 **상시 비용**이 문제다. 998개 무가드 로그 문자열 결합, 루프 내
  카탈로그 조회 76건, 프레임/틱 경로의 `GetEntityByPath` 반복이 상위 3개다.

---

## 2. P0 — 먼저 신호를 복구한다

이 절을 먼저 하지 않으면 §3~§6의 어떤 수정도 "고쳐졌는지" 증명할 수 없다. 게이트가 219건 red인
상태에서는 새 위반 1건이 220번째 줄로 묻힌다.

### 2.1 [P0-1] 게이트 신호 복구

#### (a) 오탐 3종 — 코드가 아니라 게이트를 고친다

검토 중 실제로 확인한 오탐이다. **코드를 고치지 마라.** 감사기의 판정 규칙이 틀렸다.

**① `RPC_AUTH` ×3 — 인증되어 있는데 실패로 찍힌다**

- 대상: `GameRequestBridgePriority2Logic`의 `RequestExecuteOperatorCommand` /
  `RequestGetOperatorCommands` / `RequestGetOperatorCandidates`
- 실제: 세 RPC는 `_GameRequestBridgeOperatorLogic:ExecuteCommand` / `GetCommands` / `GetCandidates`로
  위임하고, **그 leaf 메서드들은 각각 자기 본문 첫 줄에서 `AuthorizeMutation` / `AuthorizeRead`를
  호출한다.** 인증 누락이 아니다.
- 원인: `audit_release.cjs`의 `hasAuthorizedLeafDelegation()`이 leaf 본문에서
  `_GameRequestBridgeSupportLogic:Dispatch*(` 호출**만** 인증으로 인정한다. leaf가 `Authorize*`를
  직접 호출하는 형태는 인정하지 않는다.
- 개선: `hasAuthorizedLeafDelegation()`의 leaf 판정에 최상위 RPC와 동일한 직접 인증 검사
  (`AuthorizeMutation` / `AuthorizeRead` / `AuthorizeBootstrap`)를 추가한다. 두 경로가 같은 기준을
  쓰지 않는 것 자체가 버그다.
- 주의: 이때 "leaf가 인증하면 통과"를 넓게 열면 안 된다. 판정 대상은 **위임된 그 메서드의 본문**이며
  파일 전체가 아니다. 현재 구현이 이미 메서드 블록을 잘라내므로 그 범위를 유지한다.

**② `SENSITIVE_LOG:CharacterDetailUILogic` — `tokens`가 인증 토큰이 아니다**

- 대상 라인: `CharacterDetailUILogic.mlua:503`, `:1248`
- 실제: 두 로그의 `tokens=`는 **외형 변경권(재화 수량)** 이다. 인증 토큰·세션 토큰이 아니다.
- 원인: 감사 정규식이 `token`을 단어 경계 없이 부분 일치로 잡는다.
- 개선 방향 두 가지 중 하나를 고른다.
  - (권장) 감사 정규식을 민감 식별자에 한정한다 — `authToken` / `sessionToken` / `accessToken` /
    `bearer` 같은 실제 비밀 이름과, 값이 32자 이상 hex/base64로 보이는 패턴.
  - (대안) 재화 이름을 `appearanceTickets` 등으로 바꿔 충돌을 피한다. 단 이건 공개 표면 변경이므로
    `.codeblock` 재등록 절차를 타야 한다(§7 참조). 감사기 수정이 더 싸다.

**③ `MILESTONE_PREFIX_REFERENCE:TestingFixtureRunnerLogic` — 절반은 오탐, 절반은 진짜**

- 오탐: `:386 local m1 = {`, `:407 local m2 = {`, `:470`, `:486`, `:515-516` — 몬스터 픽스처
  **로컬 변수** `m1`/`m2`/`m3`다. 마일스톤 참조가 아니다.
- 진짜: `:1982 ownerToken = "AI:G:M1:S2"`, `:2059 -- 19. ... progression (M1)` — 마일스톤 라벨이
  실제로 남아 있다.
- 개선: 감사 정규식이 `local m1` / `m1.` 같은 **식별자 사용**을 제외하도록 좁히고(예: 대문자 `M1`이
  문자열 리터럴 또는 주석에 있을 때만 판정), 위 두 곳의 실제 잔존 라벨은 도메인 어휘로 교체한다.
  `ownerToken`은 저장/비교에 쓰이는 값일 수 있으므로 **교체 전에 이 토큰을 읽는 곳을 전수 확인**하고,
  기존 저장 데이터가 있으면 read-time alias를 함께 넣는다.

#### (b) `audit_baseline.json` 실측 재기록

`tools/msw/audit_baseline.json`은 `recordedAt: 2026-07-27` 스냅샷이고 지금 실측과 크게 벌어졌다.

| baseline 키 | 기록값 | 현재 실측 |
|---|---:|---:|
| `edgeCountStripped` | 1,158 | 1,921 |
| `publishedTopicCount` | 5 | 10 |
| `manualExplorationUiEntities` | 127 | 160 |
| `hotPathCatalogLookup` | 36 | 76 |
| `silentValidationBail` | 106 | 113 |

여기서 **반드시 구분해야 하는 두 종류의 값**이 있다. `Architecture_Guide.md` §9.1-5는 "기준선을
올려서 게이트를 통과시키지 않는다"고 못 박았고 그 원칙은 유효하다. 그러나 baseline 파일에는 성격이
다른 두 부류가 섞여 있다.

- **예산(`*Max` 계열)** — `hotPathCatalogLookupMax`, `selfInjectionParamMax`, `uiEntityMax`,
  `methodLineBudgetFailThreshold`. **이건 목표치다. 올리지 마라.** 초과분은 코드로 내린다.
- **관측 스냅샷(`edgeCountStripped`, `publishedTopicCount`, `silentValidationBail*` 등)** — 이건
  "그때의 사실"이다. 사실이 바뀌었으면 갱신하는 것이 맞고, 갱신하지 않으면 이 값을 참조하는 판정이
  영구히 무의미해진다.

개선: 두 부류를 파일 안에서 **명시적으로 분리**한다(예: `budgets` / `observed` 최상위 키). 그 뒤
`observed`만 현재 실측으로 재기록하고, `budgets`는 손대지 않는다. 분리하지 않고 값만 갱신하면
다음 사람이 어느 쪽을 만져도 되는지 알 수 없다 — 지금 상태가 정확히 그렇다.

`recordedAt`와 `plan` 필드도 함께 갱신하고, `supersededReading2026_07_26` 같은 죽은 키는 제거한다.

#### (c) `Architecture_Audit_Report.md` 표류 정정

- 문제: §0.4에 적은 대로 "현행 정본"이 실제와 정반대를 서술한다. 273클래스 / `ok=true` /
  `oversizedClasses 0`은 2026-07-30 시점의 사실이고, 지금은 439클래스 / `ok=false` / 40이다.
- 개선: 2026-07-30 블록을 `<details>` 과거 기록으로 내리고, **2026-08-27 실측 표를 새 정본으로
  올린다.** 이 문서 §0.3 표를 그대로 옮겨 쓸 수 있다.
- 함께 적을 것: "게이트가 red인 채로 기능 개발이 진행된 기간"을 사실로 남긴다. 숨기면 같은 일이
  반복된다. `Archive/`는 소급 수정하지 않는다(프로젝트 규칙).
- 이후 규칙: `audit_release.cjs`의 `ok`가 false인 상태로 `develop` 병합을 허용할지 여부를
  `Operations/Release_Runbook.md`에 명문화한다. 지금은 규칙이 없어서 red 병합이 자연스럽게 반복됐다.

**완료 판정**: 오탐 3종이 `failures`에서 사라지고(코드 무변경), `audit_baseline.json`이
`budgets`/`observed`로 분리되어 있고, 감사 보고서 상단 표가 재실측값이며, Runbook에 red 병합 정책이
한 문장으로 들어가 있다.

### 2.2 [P0-2] 상시 red 회귀 5종 — 실제 원인은 3개

`COMBAT_REGRESSION_FAILED` / `EXPLORATION_NODE_LAYOUT_REGRESSION_FAILED` / `UI_QA_AUDIT_FAILED` /
`PRIORITY1_ADOPTION_AUDIT_FAILED` / `PRIORITY2_ADOPTION_AUDIT_FAILED` 5건은 develop·League 양쪽에서
동일하게 실패한다. 개별 실행으로 원인을 분해했다.

**① `audit_ui_qa` — 실제 결함 (연쇄로 3건을 만든다)**

`ManualExplorationUI.ui`의 터치 타깃 7건이 모바일 최소 크기 미달이다.

| 경로 | 크기 |
|---|---|
| `ScreenRoot/AbandonConfirmRoot/Window/NoButton` | 220×80 |
| `ScreenRoot/AbandonConfirmRoot/Window/YesButton` | 220×80 |
| `ScreenRoot/Window/CommandPanel/Action1Button` | 186×76 |
| `ScreenRoot/Window/CommandPanel/Action2Button` | 186×76 |
| `ScreenRoot/Window/CommandPanel/EscapeButton` | 386×68 |
| `ScreenRoot/Window/CommandPanel/InventoryButton` | 386×76 |
| `ScreenRoot/Window/MapPanel/AbandonButton` | 170×60 |

- `PRIORITY1_ADOPTION_AUDIT_FAILED`와 `PRIORITY2_ADOPTION_AUDIT_FAILED`는 각각 `failures`가
  `INTEGRATION_AUDIT_FAILED:UI_QA` **한 줄뿐**이다. 즉 이 7건을 고치면 3건이 동시에 green이 된다.
- 개선: 세로 크기를 감사 기준 이상으로 올린다. **`UIBuilder`를 경유**하고 `.ui` JSON을 직접 편집하지
  않는다(프로젝트 절대 규칙). `CommandPanel`은 가로 폭 여유가 있으니 세로만 키우면 되고,
  `AbandonButton`(170×60)은 가로도 미달이므로 레이아웃 재배치가 필요하다.
- 함께 볼 경고: 같은 파일 `HeaderStatus`의 `ClosureChip/MobilityChip/SupplyChip`의 `Value` 텍스트가
  22px로 `SMALL_TEXT` 경고 3건이다. 실패는 아니지만 모바일 가독성 항목이니 같은 작업에서 처리한다.
- 검증: `node tools/msw/audit_ui_qa.cjs` → `ok=true`. 그리고 `.ui` 변경이므로 Maker에서 실제 Play로
  버튼이 눌리는지까지 확인한다(정적 통과 ≠ 동작).

**② `combat_regression` — 픽스처 핀이 코드보다 낡음**

- `failures`: `SOURCE_PIN_PROPERTY_STALE`, `RUNTIME_LOG_STALE:EXPECTED_METADATA`,
  `RUNTIME_LOG_STALE:CURRENT_METADATA`
- 성격: 전투 로직이 바뀌었는데 `tools/msw/fixtures/combat_determinism_runtime.log`와
  `combat_expected_fingerprints.json`의 핀이 갱신되지 않았다. League diff에도 두 파일이
  `7/7`, `9/9`로 소폭 변경만 있다.
- **여기서 판단이 갈린다.** 핀을 갱신하기 전에 반드시 다음을 먼저 확정한다.
  - 스크립트가 출력하는 `runtimeFingerprints` 6개 시나리오(`MIXED_ATTRIBUTES` / `TEMP_REDUCTION` /
    `BOSS` / `MANY_UNITS` / `RIVAL` / `ZERO_HP_ENTRY`)의 값 변화가 **의도한 밸런스 변경의 결과인가**,
    아니면 **회귀인가**.
  - `Architecture_Guide.md` §9.1-7: 결정론 계약(`DeterministicRandomLogic.LegacyCharacter*V1`,
    hash/mixer 계수, 시드 소비 순서)은 replay 계약이다. 핀이 바뀐 원인이 이 계약을 건드린 것이라면
    **핀 갱신이 아니라 코드 되돌리기**가 정답이다.
- 개선: 위 판단을 문서에 한 줄로 남긴 뒤(어느 커밋이 값을 바꿨는지 `git log -p`로 특정),
  의도한 변경이면 핀을 재생성하고, 의도하지 않았으면 원인 커밋을 좁혀 수정한다.
- 검증: `node tools/msw/combat_regression.cjs` → `ok=true`, 그리고 재생성 근거 커밋 해시를
  픽스처 파일 주석 또는 감사 보고서에 기록.

**③ `exploration_node_layout_regression` — 버전 핀 낡음**

- `failures`: `GRAPH_SCHEMA_VERSION`, `RUN_RULES_VERSION`, `RUN_RULE_VERSION`, `AUTO_SNAPSHOT_V4`
- 성격: 스키마/규칙 버전과 자동탐험 snapshot 버전 상수가 코드와 어긋난다. `AUTO_SNAPSHOT_V4`는
  이름 자체가 버전 고정이므로, 실제 snapshot이 V5 이상으로 갔거나 반대로 스크립트가 앞서 있다.
- 개선: 스크립트가 기대하는 버전 상수의 **소유자를 먼저 특정**한다(코드 상수인가, CSV 값인가).
  그다음 한쪽으로 통일하고, 저장 데이터 호환이 걸리면 migration을 같은 변경에 포함한다.
  버전 숫자만 맞춰 green을 만들면 다음 저장 실패로 되돌아온다.
- 검증: `node tools/msw/exploration_node_layout_regression.cjs` → `ok=true` + 기존 저장
  snapshot 로드 실측(Play).

**④ `GATE_SCRIPT_UNWIRED` ×2 — 배선 누락**

- 대상: `monster_formation_collapse_regression.cjs`, `rival_symmetry_ai_regression.cjs`
- 성격: 감사 스크립트를 추가했지만 `audit_release.cjs`의 실행 목록에도 `deferredGateScripts`에도
  넣지 않았다. 게이트에 이걸 잡는 규칙이 이미 있어서 정직하게 실패하고 있다(좋은 설계다).
- 개선: **먼저 두 스크립트를 단독 실행해 통과하는지 확인**한다. 통과하면 `wired` 목록에 추가한다.
  실패하면 원인을 고친 뒤 배선한다. `deferredGateScripts`(현재 비어 있음)에 넣어 미루는 선택은
  기한과 담당을 함께 적을 때만 허용한다 — 그렇지 않으면 두 번째 baseline이 된다.
- 검증: `gateScripts.wired`에 두 파일이 들어가고 `GATE_SCRIPT_UNWIRED`가 사라진다.

### 2.3 [P0-3] `master/` 콘텐츠 생성기 복구

- 문제: `node tools/msw/builders/generate_content_datasets.cjs`가 예외로 죽는다.

  ```text
  Error: [content-dataset] generated content references missing locale monster.mon_root_mite
  ```

- 파급: `Architecture_Guide.md` §6이 정의한 `master/` 이중 소스의 정당성은 **"게이트가 두 쪽의 일치를
  증명할 때만"** 성립한다. 생성기가 죽으면 `MASTER_CSV_DRIFT` 검증 자체가 불가능해지고,
  `master/*.json`(`generator-input` 역할)과 커밋된 CSV가 조용히 갈라진다. 이미 같은 사고가 있었다
  (§6: `master/monsters.json`이 flat-combat 이관 한 세대만큼 뒤처졌던 기록).
- 함께 나온 failure: `MASTER_FILE_HASH:master/equipment.json`,
  `MASTER_FILE_HASH:master/personality_tags.json` — `master/manifest.json`의 `sha256`이 실제 파일과
  불일치. League diff에 `master/personality_tags.json`이 `15/6`으로 변경됐는데 manifest 해시를
  갱신하지 않은 것으로 보인다.
> **⚠️ 2026-08-27 정정 — 이 항목의 최초 전제가 틀렸다.**
>
> 위 `mon_root_mite` 에러는 **locale 1행 누락이 아니었다.** 실행 결과 `master/monsters.json`이
> *32몬스터 창작이름 세대*(`mon_root_mite` / `boss_ancient_treant` / `boss_ash_wyrm` …)이고
> 커밋된 CSV는 *61몬스터 메이플이름 세대*(`mon_slime` / `boss_skelegon` / `boss_zakum` …)여서,
> **생성기 입력이 통째로 한 세대 뒤처져 있었다.** powers 스케일·테마 순회 순서·`promptLocaleKey`
> 컬럼·hidden-seal weight까지 5개 테이블에 걸쳐 표류했다.
>
> 커밋 CSV를 정답으로 두고 역방향 복구(CSV → master 역산, 왕복 바이트 동일로 충실성 증명) 후
> `MASTER_FILE_HASH` 4→0, `MASTER_CSV_DRIFT` 5→2, 10개 테이블 중 8개 바이트 동일까지 진행됐다.
> 아래 "잔여 2건"이 그 뒤에 남은 결정 사항이다.
>
> 교훈: `master/`의 이중 소스는 **생성기가 살아 있는 동안만** 계약이다. 생성기가 죽은 기간만큼
> 두 소스가 벌어지고, 그 폭은 에러 메시지가 알려주는 것보다 항상 크다.

- 개선 순서:
  1. `master/monsters.json`을 커밋 CSV 세대로 역산해 맞춘다. 왕복(master → CSV) 바이트 동일로
     변환 충실성을 증명한다. **단 바이트 동일은 변환이 맞다는 증거이고, 방향이 맞다는 증거가 아니다** —
     방향의 근거는 "런타임이 CSV를 읽는다"는 사실이다. 이 판단을 커밋 메시지에 남긴다.
  2. `master/manifest.json`의 `sha256` 전량 갱신
  3. `node tools/msw/builders/generate_content_datasets.cjs --publish`
  4. `node tools/msw/audit_release.cjs`로 `MASTER_*` 0건 확인
- 검증: 생성기가 정상 종료하고, `masterData.driftedCsv == 0`이며 `MASTER_FILE_HASH`가 사라진다.
  추가로 **생성기를 한 번 더 돌려 CSV가 바이트 동일하게 유지되는지** 확인한다(멱등성).

#### 잔여 2건 — 판정 (2026-08-27)

**① `DungeonMonsterPoolData.csv` (커밋 110행 vs 생성 244행) — 생성 규칙을 찾지 마라. 표를 authoring 데이터로 올린다.**

이 표는 "손으로 큐레이션된 표"가 아니라 **미완성 콘텐츠**다. 실측이 그렇게 말한다.

| 측정 | 값 | 해석 |
|---|---:|---|
| 테마 불일치 (`SNOW→glacier`, `LAVA→volcano` 매핑 기준) | **0 / 110** | 테마 축은 완벽하게 규칙적이다 |
| 등급 불일치 (던전 티어 vs 몬스터 `grade`) | **55 / 110** | 절반이 어긋난다 |
| `monsters.json` 등급 분포 | LOW 35 / MID 10 / HIGH 10 / **TOP 6** | 상위 티어를 채울 몬스터가 없다 |
| `forest` 테마 몬스터 | **8마리, 전원 LOW** | MID·UP·TOP forest에 쓸 몬스터가 존재하지 않는다 |

등급 불일치 55건의 **패턴이 결정적**이다. 무작위가 아니다.

- `DUN_MID_FOREST` · `DUN_UP_FOREST` = `DUN_LOW_FOREST`와 **6행 전부 동일**
- `DUN_MID_SNOW` = `DUN_LOW_SNOW` 동일, `DUN_MID_UNDERWATER` = `DUN_LOW_UNDERWATER` 동일
- `DUN_UP_RUINS` = `DUN_MID_RUINS` 동일, `DUN_UP_LAVA` = `DUN_MID_LAVA` 동일
- `DUN_TOP_RUINS`는 `mon_thanatos`(TOP) + `boss_papulatus`(TOP)만 교체되고 나머지 3행은 MID 잔류.
  `DUN_TOP_SNOW`(`mon_blue_centaur`만 TOP) · `DUN_TOP_LAVA`(`mon_fire_pyrope`만 TOP) ·
  `DUN_TOP_UNDERWATER`(`mon_cyti` + `boss_horntail`만 TOP)도 같은 형태

즉 **티어별로 하위 티어를 복사해 놓고 일부만 교체하다 멈춘 상태**다. `forest`에 LOW 8마리밖에 없고
TOP 등급이 전체 6마리뿐이므로, **어떤 생성 규칙도 존재하지 않는 몬스터를 만들어낼 수 없다.**
규칙을 찾지 못한 것이 정상이다.

세 후보안은 모두 부적합하다.

- **1안(`dungeons.json`에 authoring) 불가.** `master/dungeons.json`에는 던전이 **1개**
  (`dungeon_forest_low_01`)뿐이고 ID 규약도 다르다(`dungeon_forest_low_01` vs `DUN_LOW_FOREST`).
  20던전 편성을 옮기려면 먼저 20던전을 그쪽 namespace로 authoring해야 한다 — 제시된 것보다 훨씬 큰 변경이다.
  참고로 `monsters.json`에 이미 있는 `monster_pools`는 **다른 개념**이다(encounter 단위 members·count,
  `START_MONSTER_ENCOUNTER`가 참조). 혼동하지 않는다.
- **2안(생성기에 상수) 불가.** §6 정면 위반. 이 판단은 맞다.
- **3안(244행으로 덮어쓰기) 위험.** "밸런스 승인 필요" 수준이 아니다. 생성기는 테마 × 전 등급을
  순회하므로 **TOP 몬스터가 LOW 던전에 들어간다.** 승인 대상이 아니라 결함이다.

**채택: 4안 — 110행을 그대로 master authoring 데이터로 승격한다.**

새 `master/dungeon_monster_pools.json`(또는 `monsters.json`의 신규 키)에 현재 커밋 CSV 110행을
**한 줄도 바꾸지 않고** 옮기고, 생성기는 그것을 1:1로 emit한다. 결과:

- `MASTER_CSV_DRIFT` → 0 (master가 곧 그 110행이므로 정의상 일치)
- **게임플레이 변경 0** — 밸런스 승인이 필요 없다
- 생성기 코드에 상수를 박지 않는다 (§6 준수 — 코드가 아니라 데이터다)
- `DUN_*` ID 규약 유지, `dungeons.json` 무변경
- 콘텐츠 공백이 **생성기 동작 안에 숨지 않고 리뷰 가능한 데이터 파일로 드러난다**

**콘텐츠 공백 자체는 이 작업 범위가 아니다.** "forest 테마에 MID·HIGH·TOP 몬스터가 없다 /
TOP 등급이 6마리뿐이다"는 기획 결정이고, 별도 항목으로 기록만 한다. 데이터 배관 작업에서
몬스터를 임의로 채우거나 등급을 바꾸지 않는다.

**② `EventChoiceData.csv` (2행 순서 충돌) — 생성기 출력 순서로 재발행. 승인.**

`evt_treasure_key_cache`가 `EventChoiceData`에서는 `evt_lucky_fountain`보다 앞, `EventData`에서는
뒤여야 하는 충돌이다. 단일 master 배열 순서로 둘을 동시에 만족시킬 수 없다는 진단이 맞다.

행 순서가 의미를 갖지 않는다는 것을 확인했다 — `EventChoiceData.csv`에 **`sortOrder` 컬럼이
존재**하므로(header 5번째) 표시 순서는 데이터로 명시되고 행 순서에 의존하지 않는다. 따라서
생성기 출력 순서로 재발행해도 동작이 바뀌지 않는다.

- 조건: dataset 바이트가 바뀌므로 **Play 로드 확인 1회** 필수
- 확인할 것: 이벤트 노드 진입 시 선택지가 `sortOrder` 순으로 표시되는지 (재발행 후 순서가
  바뀌어 보이면 `sortOrder`를 읽지 않는 소비자가 있다는 뜻이므로 즉시 중단)

---

## 3. P1 — 객체지향 설계

### 3.1 [P1-1] 리플레이 `context` 공유 가변 bag 해체

**이 브랜치에서 가장 큰 구조 문제다.** 아래 모든 증상의 단일 원인이므로 먼저 읽는다.

#### 문제

전투 리플레이 프레젠테이션 계층이 무형식 `table context` 하나를 여러 클래스에 돌려 쓰며, 각 클래스가
그 위에 임의 필드를 쓴다. 스키마를 소유하는 클래스가 없다.

**실측**

- `context.<field> = ...` 형태로 쓰이는 **서로 다른 필드 33개**
- 그 중 3개 이상 클래스가 쓰는 필드: `unitWorldX`(4), `unitSpeedPxPerSec`(3), `unitVisualMode`(3),
  `unitAppearanceReady`(3), `projectileTimerIds`(3), `deathHideTimerIds`(3),
  `hitPresentationTimerIds`(3), `transientTimerId`(3), `replayComplete`(3)
- `context`에 쓰는 클래스 10개: `ExpeditionCombatIntroPresenterLogic`, `ExpeditionPresentationUILogic`,
  `ExpeditionReplayCuePresenterLogic`, `ExpeditionReplayCueSupportLogic`,
  `ExpeditionReplayHitPresenterLogic`, `ExpeditionReplayMotionPresenterLogic`,
  `ExpeditionReplaySpawnPresenterLogic`, `PresentationEffectPlayerLogic` (+ `SkillEquipmentApplicationLogic`,
  `SkillLoadoutPolicyLogic`은 동명 지역 변수일 가능성이 있으니 확인 후 제외)

#### 이것이 만드는 3차 피해

**① League가 새로 유발한 5-클래스 순환 (`DEPENDENCY_SCC`)**

측정한 엣지 방향은 이렇다.

```text
ExpeditionCombatIntroPresenterLogic   -> ExpeditionReplayCuePresenterLogic
ExpeditionReplayCuePresenterLogic     -> ExpeditionReplayCueSupportLogic
                                       , ExpeditionReplayHitPresenterLogic
                                       , ExpeditionReplayPiercePresenterLogic
ExpeditionReplayHitPresenterLogic     -> ExpeditionReplayCueSupportLogic
ExpeditionReplayPiercePresenterLogic  -> ExpeditionReplayCueSupportLogic
ExpeditionReplayCueSupportLogic       -> ExpeditionCombatIntroPresenterLogic   ← 순환을 닫는 단 하나의 엣지
```

순환을 닫는 것은 **한 줄**이다 — `ExpeditionReplayCueSupportLogic.mlua:362`의
`_ExpeditionCombatIntroPresenterLogic:ResetCamera(context)`. 카메라 리셋이라는 **상위 세션 관심사**를
cue 처리 support가 직접 호출하기 때문에 생겼다.

**② 단위 테스트 불가**: 어떤 presenter도 단독으로 검증할 수 없다. 입력이 "33개 필드 중 이번 경로에
필요한 것들이 이미 채워져 있는 table"이기 때문에, 픽스처를 만들려면 전체 파이프라인을 재현해야 한다.
실제로 `AutoBattlerPresentationFixtureLogic`은 68줄뿐이고 리플레이 본체를 덮지 못한다.

**③ 방어적 nil 초기화가 코드 전체에 흩어짐**: `if context.projectileTimerIds == nil then ... end`,
`if context.unitSpeedPxPerSec == nil then ... end` 류가 여러 클래스에 중복된다. 소유자가 없으니
호출 순서에 따라 어느 필드가 존재하는지 아무도 보장하지 못하고, 각자 방어하는 것이 유일한 수단이 됐다.

**④ 무의미한 rebind 관례 확산**: `local context = contextIn` 재바인딩이 리플레이·프레젠테이션
계층 **7개 파일 23곳**에 있다(`ExpeditionReplayCuePresenterLogic`에만 5곳). **이것은 게이트 회피가
아니다** — 게이트의 `selfInjectionParam`/`selfInjectionWrite`는 **`any` 타입 파라미터만** 센다
(`audit_mlua_extract.cjs`의 `countSelfInjectionParam`은 `type ~= "any"`를 건너뛰고, 게이트되는
`countSelfInjectionWrites`는 `onlyAnyTyped=true`며, 감사기 주석 자체가 "table aggregates are
canonical R-2 shapes"라고 명시한다). 이 파라미터들은 전부 `table contextIn`이므로 rebind 유무와
무관하게 판정값은 0이다. "table 타입 rebind가 게이트 회피 중"이라는 판정은
`Architecture_Guide.md` §9.4와 `Operations/Any_Parameter_Migration.md` §4가 **재발 방지 조항으로
기록해 둔 과거의 오판**(2026-07-29)이다. 남는 실제 문제는 스키마 소유자 부재(위 ①~③)와, 효과가
없는 관례가 복붙으로 확산되어 읽는 사람에게 별도 의미가 있는 것처럼 보인다는 가독성 비용뿐이다.

참고 — 게이트가 실제로 잡는 self-injection 실패 3건(`SELF_INJECTION_PARAM_BUDGET:21`,
`SELF_INJECTION_WRITE_BUDGET:4`, `SELF_INJECTION_ANY_WRITE_BUDGET:4`)의 출처는 리플레이 context가
아니다. any 쓰기 4건은 게이트 파서 실측으로 `RecycleScrollView`(2)·`UIDropdown`(2), 즉 §4.1-(a)
벤더드 위젯 킷 소속이고, any 파라미터 21건은 Catalog/Loader 계열에 분포한다. 이 부류를 손대려면
`Operations/Any_Parameter_Migration.md`의 절차(빌드 에러 델타 실측, `UserDataSet` 예외)를 먼저
따라야 하며, §3.1 작업은 이 세 지표를 움직이지 못하고 움직일 필요도 없다.

#### 개선 방향

**단계 1 — 순환만 먼저 끊는다 (저위험·즉시)**

`ExpeditionReplayCueSupportLogic → ExpeditionCombatIntroPresenterLogic` 한 엣지만 제거하면 SCC가
해체된다. 카메라 리셋은 cue support의 책임이 아니다. 두 방법 중 하나를 고른다.

- (권장) 호출을 **위로 올린다**. cue support가 "카메라 리셋이 필요하다"는 사실만 반환값 또는
  context 플래그로 알리고, 실제 `ResetCamera` 호출은 세션을 소유한
  `ExpeditionCombatSessionOrchestratorLogic` 또는 `ExpeditionReplayCuePresenterLogic`이 한다.
- (대안) 카메라 상태를 별도 leaf(`ExpeditionReplayCameraPresenterLogic` 등)로 분리해 양쪽이 그
  leaf만 아래 방향으로 참조한다. 단 §3.2와 충돌하지 않게 **위임 껍데기를 새로 만들지 않는다.**

이 단계만으로 `DEPENDENCY_SCC` 1건과 `AUGMENTED_DEPENDENCY_SCC` 일부가 사라진다.

**단계 2 — context에 소유자를 준다 (본질 해결)**

`table context`를 **명시적 세션 객체**로 바꾼다. MSW에서 실현 가능한 형태는 두 가지다.

- **(권장) `@Component` 세션 상태**: 리플레이 세션 상태를 컴포넌트가 소유하고, presenter들은 그
  컴포넌트의 **공개 조회/변경 메서드**만 호출한다. 컴포넌트가 `OnInitialize`에서 33개 필드를 한 곳에서
  초기화하므로 방어적 nil 검사가 전부 사라지고, 필드 오타가 곧 존재하지 않는 메서드 호출이 된다.
- **(대안) 소유 Logic + 접근자**: 새 컴포넌트 부착이 부담이면, `context`를 만드는 클래스(현재
  `ExpeditionPresentationUILogic` / `ExpeditionCombatSessionOrchestratorLogic` 계열)를 유일한 소유자로
  선언하고 `Get*/Set*` 표면을 통해서만 접근하게 한다. 이 경우 소유자가 상위이므로 leaf가 소유자를
  역참조하면 안 된다 — 값 전달 또는 반환으로만 흐르게 설계한다.

**필드를 33개 그대로 옮기지 마라.** 옮기기 전에 성격별로 4묶음으로 나눈다.

| 묶음 | 예 | 처리 |
|---|---|---|
| 엔티티 핸들 캐시 | `spriteEntities`, `rivalAvatarEntities`, `projectileEntities`, `damageText`, `skillText` | view 계층 소유. §5.3과 함께 |
| 타이머 원장 | `projectileTimerIds`, `deathHideTimerIds`, `hitPresentationTimerIds`, `unitMotionTimerIds`, `transientTimerId`, `effectTimerId` | 타이머 소유자 하나로 통합. §5.4 |
| 유닛 런타임 상태 | `unitWorldX`, `unitPositions`, `unitTargetX`, `unitMaxHp`, `unitMotionStates`, `unitVisualMode`, `deadUnits`, `attackCounts` | 유닛별 구조로 재구성(현재는 필드마다 별도 map이라 유닛 하나 정리에 8곳을 건드려야 한다) |
| 세션 메타 | `replayComplete`, `replayGeneration`, `replaySpeed`, `cameraState`, `battleGroundY`, `hideOpponentsForIntro` | 세션 소유자 직속 |

특히 **유닛 런타임 상태**는 지금 "필드별 map"(`unitMaxHp[id]`, `unitPositions[id]`, ...) 형태라서
유닛 1기 추가/제거가 8개 map을 동시에 건드리는 작업이 된다. 유닛 1기 = 레코드 1개로 뒤집으면
사망 정리·스폰·HP 갱신이 각각 한 지점이 된다. 이 재구성이 §3.1의 실질 이득이다.

**단계 3 — rebind 제거**

단계 2가 끝나면 `local context = contextIn`은 존재 이유가 없어진다. 7개 파일 23곳을 제거한다.
**순서 제약은 없다** — table 타입 rebind는 게이트 판정값(`selfInjectionParam`/`selfInjectionWrite`,
모두 any 한정)에 아무 영향이 없다. 제거로 오를 수 있는 것은 게이트되지 않는
`selfInjectionWriteRaw`뿐이고, `Architecture_Guide.md` §9.4는 Raw 증가를 "숨어 있던 쓰기가 드러난
성공 신호"로 규정한다. 다만 단계 2에서 메서드 시그니처가 어차피 바뀌므로 해당 메서드를 만지는
커밋에서 자연 소멸시키는 것이 가장 싸다.

#### 영향 범위

`Replay/Presentation/`(10파일) + `Expedition/Presentation/`(10파일) + `Effects/PresentationEffectPlayerLogic`.
전부 `ClientOnly` 프레젠테이션이므로 서버 권위 상태·저장 계약에는 닿지 않는다. **리플레이 시각 회귀
위험은 높다** — 단계별로 커밋을 쪼개고 각 단계마다 Play에서 실제 전투 리플레이를 끝까지 재생해 확인한다.

#### 완료 판정

- `DEPENDENCY_SCC` 중 리플레이 체인 1건 소멸
- `context.<field> = ` 직접 대입이 소유자 클래스 밖에서 0건
- `local context = contextIn` 0건 (게이트 self-injection 지표는 any 한정이므로 **무변화가 정상** —
  감소를 완료 조건으로 삼지 마라)
- Play에서 전투 리플레이 1회 완주(스폰 → 이동 → 피격/치명타 → 관통 → 사망 → 결산) + `maker_logs` Error 0

### 3.2 [P1-2] 한 줄 pass-through 위임 껍데기 제거

#### 문제

`ExpeditionReplayCuePresenterLogic`에 본문이 위임 한 줄뿐인 public 메서드가 **8개** 있다.

`PrepareReplay` · `ApplyAttackCue` · `ApplyProjectileCue` · `ApplyPierceCue` · `ApplyDamageCue` ·
`ApplyHealCue` · `ClearHitPresentationTimer` · `ClearAllHitPresentationTimers`

8개 모두 본문이 leaf 위임 한 줄이다(그중 3개 — `PrepareReplay`/`ApplyAttackCue`/`ApplyProjectileCue` —
에는 "Delegates X while this class preserves its public compatibility boundary." 주석까지 붙어 있다).
`develop`에서 이 클래스는 713줄이었고 League에서 330줄이 빠져 383줄이 되면서 **껍데기만 남았다.**

`Architecture_Guide.md`의 "Support 분리 원칙"은 이것을 명시적으로 금지한다.

> 역할 허용표 안에서 실제 소유자를 직접 호출할 수 있는 한 줄 pass-through는 이 패턴의 대상이
> 아니므로 만들지 않는다.

또한 §9.1-6이 금지한 "줄 수를 맞추려고 Support 클래스를 새로 만드는" 행위와 같은 동기다.
지표(`CLASS_LINE_BUDGET`)는 통과했지만 구조는 나빠졌다 — 호출자가 실제 구현을 찾으려면 한 단계
더 점프해야 하고, 두 클래스의 시그니처가 영구히 동기화 부채로 남는다.

#### 개선 방향

1. 8개 메서드의 **호출자를 전수 조사**한다. 호출자가 역할 허용표상 leaf를 직접 호출할 수 있는지
   확인한다(`PRESENTATION → 동급 PRESENTATION`은 허용).
2. 허용되면 호출부를 leaf 직접 호출로 바꾸고 껍데기를 **삭제**한다.
3. 허용되지 않는 호출자만 남으면, 껍데기를 유지하는 대신 **그 호출자의 역할 배치가 잘못된 것**이므로
   호출자 쪽을 옮긴다.
4. `Rule("...")` 같은 실제 로직이 있는 메서드는 대상이 아니다. **본문이 위임 한 줄인 것만** 센다.

#### 주의 — 공개 표면 변경이다

메서드 삭제는 `Architecture_Guide.md`가 정의한 **공개 표면 변경**이다. 단순 Play 재시작으로 끝내지
말고 Maker Refresh가 `.codeblock`을 재등록하게 한 뒤 singleton 조회와 대표 호출 로그까지 확인한다.
그리고 `.codeblock`을 직접 만들거나 편집하지 않는다.

커밋 입도: §9.1-8에 따라 공개 표면 변경은 **1커밋 1클래스**로 쪼갠다.

#### 완료 판정

`ExpeditionReplayCuePresenterLogic`에 본문 한 줄 위임 메서드 0개, 게이트
`CLASS_LINE_BUDGET`이 이 클래스에서 재발하지 않고, Play에서 리플레이 정상 동작.

### 3.3 [P1-3] Bridge RPC 보일러플레이트 템플릿화

#### 문제

서버 RPC 109개가 15개 `GameRequestBridge*Logic` 파일에 흩어져 있고, **인증·결과 반환 4행 패턴이
손으로 복제**되어 있다. 형태는 예외 없이 동일하다.

```text
local userId = senderUserId
local authCode = bridge ~= nil and _GameRequestBridgeSupportLogic:Authorize{Mutation|Read}(bridge, userId, requestId) or "AUTH_INVALID"
local result   = authCode == "OK" and <Application>:<Method>(...) or { ok = false, code = authCode, payloadJson = "", version = 0 }
bridge:ReceiveTrackedResult("<Op>", result.ok == true, result.code or "UNKNOWN", "", result.payloadJson or "", result.version or 0, requestId, userId)
```

League가 추가한 4개 Bridge(`Audio` / `Display` / `Notification` / `Tutorial`)는 각각 14~24줄이고
**본문이 이 패턴 그대로다.** 즉 새 기능마다 이 4행을 다시 타이핑한다.

#### 왜 이게 P1인가 — 보안 결함의 온상이다

`Architecture_Guide.md`가 인증을 규칙으로 정해 두고 게이트에 `RPC_AUTH` 검사까지 붙였다는 사실 자체가,
**이 4행 중 한 줄을 빠뜨리는 사고가 실제로 일어난다**는 증거다. 게이트가 없으면 109개 중 하나에서
`Authorize*` 한 줄이 빠져도 컴파일·런타임 모두 조용히 통과한다. 지금은 게이트가 오탐 3건을 내고
있어서(§2.1-a) 진짜 누락이 발생해도 "또 그 오탐"으로 무시될 위험이 있다.

즉 이 항목은 **오탐 제거(P0-1)와 짝**이다. 오탐을 없애고, 동시에 실수 자체가 불가능한 형태로 바꾼다.

#### 개선 방향

`GameRequestBridgeSupportLogic`에 **인증·결과 반환을 함께 소유하는 dispatch 헬퍼**를 두고, 개별 RPC는
"어떤 유스케이스를 부를지"만 넘긴다. 게이트가 이미 `Dispatch*` 헬퍼를 인증 경로로 인정하도록
설계되어 있으므로(`authorizingDispatchHelpers`), 감사기 변경 없이 규칙에 맞는다.

설계 시 지킬 것:

- 헬퍼는 **자기 본문에서 `Authorize*`를 호출**해야 한다. 게이트가 그것을 확인하고 인증으로
  인정한다(호출만 위임하고 인증을 빼면 게이트가 정확히 잡아낸다 — 좋은 설계다).
- mutation용과 read용을 분리한다. 실패 폴백의 `version`·`payloadJson` 기본값이 다르다
  (현재 `""`/`0`과 `"{}"`/`1`이 혼재 — 이 불일치도 복붙 흔적이다).
- 유스케이스 호출을 넘기는 수단은 mLua에서 실행 가능한 방식으로 고른다. 클로저 전달이 가능하면
  가장 단순하고, 어렵다면 `logicName` + `methodName` 문자열 디스패치보다 **operation key → 소유
  Application 매핑을 registry로 두는 쪽**이 안전하다(문자열 디스패치는 오타가 다시 조용한 실패가 된다).
- **`GameRequestBridgePriority2Logic` 같은 RPC 진입 파사드는 유지한다.** 이 파일은 18개 RPC를
  도메인별 leaf로 나눠 보내는 얇은 라우터이고, 그 자체는 좋은 구조다. 바꿀 것은 leaf 쪽 4행이다.

#### 부수 효과로 함께 정리되는 것

- 실패 폴백 기본값 불일치 (`""`/`0` vs `"{}"`/`1`)
- `result.code or "UNKNOWN"` 같은 방어 표현이 109곳에서 1곳으로 수렴
- `rateLimits 109 / serverRequests 109` 정합 유지가 자동화 가능해짐

#### 완료 판정

`Authorize{Mutation|Read}` 문자열이 개별 RPC 본문에서 사라지고 헬퍼에만 존재, `RPC_AUTH` 0건,
`serverRpcCount`는 그대로 109, Play에서 대표 RPC 3종(읽기/변경/실패) 왕복 확인.

### 3.4 [P1-4] `class_roles.csv` 미등록 7클래스 — 검사 우회 차단

#### 문제

`tools/msw/class_roles.csv`는 432행인데 실제 클래스는 439개다. **7개가 미등록**이다.

| 미등록 클래스 | 성격 |
|---|---|
| `PartyStatusHudUILogic` | 신규 UI 서브시스템 (`PartyStatusHudUI.ui` 109 엔티티) |
| `PartyStatusHudPresenterLogic` | 동 |
| `PartyStatusHudViewPolicyLogic` | 동 |
| `PartyStatusHudPresentationCatalogLogic` | 동 |
| `ChampionsMatchDomainLogic` | 1,458줄 — 프로젝트 최대 Domain |
| `ManualExplorationDimensionalBossDomainLogic` | 차원보스 |
| `ManualExplorationNodeFunctionChoicePresenterLogic` | 노드 기능 선택 |

역할이 없으면 `ROLE_DEPENDENCY` 판정 대상에서 **제외된다.** 즉 이 7개가 어떤 계층을 역참조하든
게이트가 침묵한다. `ROLE_UNREGISTERED`로 실패를 내주고 있는 건 잘 만든 안전장치지만, 219건 red에
묻혀 두 달간 방치됐다.

특히 심각한 조합:

- `PartyStatusHud*` 4개는 **파티 HUD 전체가 검사 밖**이라는 뜻이다. 게이트가 이미
  `ROLE_DEPENDENCY:PRESENTATION->UI:...->PartyStatusHudUILogic` 위반을 3건 보고하는데, 이건 반대편
  (참조하는 쪽)이 등록되어 있어서 잡힌 것이다. `PartyStatusHudUILogic` 자신이 무엇을 참조하는지는
  아무도 검사하지 않았다.
- `PartyStatusHudUILogic`은 `UI_SESSION_RESET_MISSING`도 함께 실패 중이다. `Architecture_Guide.md`
  §9.3이 기록한 실제 사고(세션 리셋과 `OnEndPlay` 혼용으로 14개 UI의 `ButtonClickEvent`가 전량
  해제된 사건)와 같은 영역이다.
- `ChampionsMatchDomainLogic` 1,458줄은 DOMAIN 예산(600)의 2.4배다. 등록되면
  `CLASS_LINE_BUDGET`·`ROLE_DEPENDENCY`가 동시에 켜진다.

#### 개선 방향

1. 7개에 역할을 선언한다. 접미사가 아니라 **실제 책임**으로 정한다
   (`Architecture_Guide.md` §2 판단 순서: 권위 상태를 바꾸는가 → 실패 시 무엇을 되돌리는가 →
   운영자가 코드 없이 바꿀 값인가).
2. 등록 직후 **게이트를 다시 돌려 새로 드러나는 위반을 목록화한다.** 여기서 늘어난 위반은 회귀가
   아니라 **이미 존재했던 부채가 보이게 된 것**이다. 이 사실을 커밋 메시지에 명시한다 —
   그렇지 않으면 다음 사람이 "이 커밋이 위반을 만들었다"고 오해한다.
3. 드러난 위반을 해소한다. `ChampionsMatchDomainLogic`의 예산 초과는 §6.3과 함께 처리한다.
4. `PartyStatusHudUILogic`의 `UI_SESSION_RESET_MISSING`을 해소할 때 §9.3을 먼저 읽는다.
   **세션 리셋에서 `OnBeginPlay` 등록 핸들러를 해제하지 않는다.** 일시 상태 정리와 구독 해제를
   별 메서드로 나누고 `OnEndPlay`만 후자를 부른다.
5. **재발 방지**: `.mlua` 신규 추가 시 `class_roles.csv` 행을 함께 요구하는 것은 이미
   `ROLE_UNREGISTERED`가 하고 있다. 필요한 건 규칙이 아니라 **red 병합 금지 정책**(P0-1-c)이다.

#### 완료 판정

`class_roles.csv` 행 수 == `.mlua` 클래스 수, `ROLE_UNREGISTERED` 0건, 새로 드러난 위반이 목록화되어
각각 해소 또는 명시적 기한 부여.

### 3.5 [P1-5] 하드코딩 RUID — 동일 3개 RUID가 두 클래스에 중복

#### 문제

`RUID_LITERAL` 3파일이 실제 위반이다(오탐 아님).

| 파일 | 위치 | 내용 |
|---|---|---|
| `Expedition/UI/ExpeditionDispatchUILogic.mlua` | `:137` | `property string OriginalContentImageRuid = "c26a3cc4..."` |
| 동 | `:462-464` | `DUN_LOW_FOREST` / `DUN_LOW_LAVA` / `DUN_LOW_RUINS` 3개 RUID |
| `Exploration/Presentation/ManualExplorationMapViewPolicyLogic.mlua` | `:61-63` | **위와 완전히 동일한 3개 RUID** |
| `Shared/Presentation/PartyStatusHudPresenterLogic.mlua` | `:197` | `local fallbackRuid = "be2df1ab..."` |

두 겹의 위반이다.

1. **소유권 위반**: `Architecture_Guide.md` §6이 이 값의 소유자를 명시한다 —
   `PresentationAssetData.csv`의 `DUNGEON.<dungeonId>.SELECT_BACKGROUND`가 `background` RUID를
   소유하고, 화면 로직은 `PresentationAssetCatalogLogic`으로 조회한다. 문서에 절차까지 적혀 있는데
   코드가 그것을 무시했다.
2. **DRY 위반**: 같은 3개 RUID가 서로 다른 계층의 두 클래스에 **복붙**되어 있다. 던전 배경을
   교체하면 두 곳을 바꿔야 하고, 한 곳만 바꾸면 파병 화면과 탐험 화면의 배경이 갈라진다.
   이건 §9의 리팩터링 체크리스트 "같은 규칙이나 ID가 두 파일에 복제되지 않았는가"에 정면으로 걸린다.

#### 개선 방향

1. 3개 던전 RUID를 `PresentationAssetData.csv`(또는 PC/mobile 분리가 필요하면
   `PresentationAssetVariantData.csv`)의 `DUNGEON.<dungeonId>.SELECT_BACKGROUND` 행으로 옮긴다.
   **이미 그 키 규약이 존재하므로 새 키 체계를 만들지 않는다.**
2. 두 클래스 모두 `PresentationAssetCatalogLogic` 조회로 바꾼다. `ManualExplorationMapViewPolicyLogic`은
   POLICY 역할이므로 허용표상 CATALOG 참조가 가능한지 확인한다(`DOMAIN/POLICY → Catalog` 허용).
3. `OriginalContentImageRuid`와 `fallbackRuid`도 같은 방식으로 데이터로 옮긴다. fallback은
   "값이 없을 때의 기본값"이므로 데이터 행 자체를 fallback 슬롯으로 두는 편이 낫다 — 코드 상수로
   두면 데이터가 비었을 때의 동작이 코드에 숨는다.
4. `package_adoption_manifest.json`의 `auditExemptions.ruidLiteralFiles`에 넣어 면제시키는 우회는
   쓰지 않는다. 그 면제는 외부 패키지 코드용이고, 이 3파일은 프로젝트 자체 코드다.

#### 완료 판정

`RUID_LITERAL` 0건, 던전 배경 RUID가 CSV 1곳에만 존재, 파병 화면과 수동 탐험 화면에서 같은 던전의
배경이 일치함을 Play로 확인.

---

## 4. P2 — 폴더 구조

### 4.0 폴더 이동의 전제 — 먼저 읽는다

`Architecture_Guide.md` §9.1-2와 §9.1-8이 이 절 전체를 제약한다.

- `.mlua`와 `.codeblock`을 **쌍으로 `git mv`** 한다. 내용을 편집하지 않는 경로 이동은 `EntryKey`를
  보존한다. `.mlua`만 옮기면 고아 `.codeblock`이 남아 더 나쁘다.
- **폴더 이동과 로직 변경을 같은 커밋에 넣지 않는다.** 등록 실패와 로직 버그를 구분할 수 없게 된다.
- 이동 후 Maker Stop → Refresh Workspace → Build Error 0 → Play → runtime Error 0 + `ProjectReady`.
- `origin/feature/UI&UX`가 살아 있으므로, 그 브랜치가 소유한 파일을 대량 이동하면 다음 병합이 지옥이
  된다. §7의 순서를 지킨다.

**폴더 이동은 기능적 이득이 0이고 리스크는 실재한다.** 그래서 이 절은 P2이며, "지금 당장 전부"가
아니라 **다음 기능이 들어올 자리를 만드는 최소 범위**만 권한다.

### 4.1 [P2-1] `Shared/UIShell` 67파일 단일 폴더

#### 문제

`RootDesk/MyDesk/Shared/UIShell/`에 `.mlua` **67개가 서브폴더 없이 평면 배치**되어 있다
(+`Bindings/` 7개). 프로젝트 전체 439클래스 중 **17%가 이 한 폴더**다. 역할 분포에서도
`UISHELL`이 36 → 46으로 League에서 가장 많이 늘었다.

내용을 보면 성격이 완전히 다른 **4개 관심사**가 섞여 있다.

**(a) 범용 위젯 킷 — 약 40개**

`UICheckBox` `UIRadioButton` `UISwitch` `UIToggle` `UIDropdown` `UIDropdownItem` `UISlider`
`UIProgressBar` `UIFilledProgressBar` `UIPagination` `UIPaginationItem` `UICenteredPagination`
`UIHorizontalSelector` `UILoadingSpinner` `ScrollBar` `ScrollItem` `ScrollLogic` `RecycleScrollView`
`UICompoundButton` `UICompoundButtonGroup` `UICompoundButtonStyleLogic` `UIStyleCheckBox`
`UIStyleRadioButton` `UIStyleSwitch` `UIStyleToggle` + `*StyleStruct` 4종 + `*Event` 5종 +
enum 4종(`ChildAlignmentType` `ScrollAlignmentType` `ScrollingType` `UIDropdownDirectionEnum`)

**이건 사실상 벤더드 라이브러리다.** 커밋 로그가 출처를 말한다 — `0c8cb219 Feat : 레퍼런스게임 기능
가져오기`, `4668dfd9 Feat : 오토배틀러 레퍼런스에서 괜찮은부분 추가중`. 프로젝트 도메인을 전혀 모르고,
알아서도 안 되는 코드다.

**(b) 스크린 셸·라우터 — 11개**

`UIScreenStateLogic` `UIScreenCoordinatorLogic` `UIScreenOverlayOwnerLogic` `UIScreenSessionResetLogic`
`UITransitionLogic` `UIScreenFocusPresenterLogic` `NoticePopupLogic` `NoticeQueuePolicyLogic`
`ToastPresenterLogic` `MaplestoryToast` `NotificationBadgeLogic`

프로젝트 고유의 화면 소유권·전환·알림 큐 아키텍처. `Docs/Operations/Runtime_UI_Verification.md`가
규정하는 `Navigate` 경로의 본체다.

**(c) 클라이언트 설정 — 4개**

`ClientDisplaySettingsLogic` `ClientAudioSettingsPersistenceLogic` `ClientDisplaySettingsPersistenceLogic`
`DisplaySettingsApplicationLogic`

`DisplaySettingsApplicationLogic`은 역할이 APPLICATION인데 UIShell 폴더에 있다. 서버 `Resources`
읽기·쓰기를 소유하는 클래스가 UI 셸 폴더에 있는 것은 배치 오류다.

**(d) 다른 도메인의 기능 — 6개**

| 클래스 | 실제 도메인 |
|---|---|
| `TutorialFlowLogic` (546줄) | Tutorial (§4.5) |
| `RuleCodexUILogic` | 도움말/도감 |
| `ContextAdviceLogic` | 상황 조언 |
| `PowerChangeFeedbackLogic` + `PowerChangeFeedbackSupportLogic` | 전투력/캐릭터 |
| `Priority2KeyboardInputComponent` `Priority2KeyboardRouterLogic` `Priority2UIScreenRouteLogic` | 입력 라우팅 (§4.4) |

#### 왜 문제인가

- **다음 UI 기능이 어디로 갈지 알 수 없다.** 67개 평면 목록에서는 "여기 넣으면 되겠지"가 유일한
  판단이 되고, 그래서 도메인 기능 6개가 흘러들어왔다. 이 폴더는 계속 커진다.
- **위젯 킷 갱신이 불가능하다.** 원본 레퍼런스에서 위젯을 다시 가져오려면 프로젝트 코드와 뒤섞인
  67개 중에서 어느 것이 외부 출처인지 손으로 골라야 한다. 지금은 그 경계가 문서에도 없다.
- **`feature/UI&UX` 병합 충돌 표면이 최대**다. 두 브랜치가 같은 폴더에 동시에 파일을 추가한다.

#### 개선 방향

폴더를 4개로 나눈다. 이름은 아래를 권하지만 프로젝트 어휘에 맞게 조정해도 된다.

```text
Shared/UIShell/Widgets/     (a) 벤더드 위젯 킷 + 스타일 struct + 위젯 이벤트 + enum
Shared/UIShell/Screen/      (b) 화면 상태·전환·오버레이·알림 큐·토스트·배지
Shared/UIShell/Bindings/    (기존 유지)
Settings/                   (c) 클라이언트 설정 — 새 도메인 폴더
```

(d)는 각 도메인으로 이동한다 — §4.4, §4.5 참조.

**`Widgets/`에는 규칙을 함께 문서화한다.**

- 이 폴더의 클래스는 프로젝트 도메인 클래스를 **참조하지 않는다**(현재 위반: `UICompoundButton` →
  `AudioCueLogic`, 게이트가 `ROLE_DEPENDENCY:COMPONENT->UISHELL`로 잡고 있다).
- 위 위반의 해소 방향: 클릭음을 위젯이 직접 재생하지 않고, **콜백/이벤트로 밖에 알린다.** 소비자가
  `AudioCueLogic`을 부른다. 그러면 위젯 킷이 순수해지고 원본 갱신도 가능해진다.
- 출처(어느 레퍼런스에서 가져왔는지)와 로컬 수정 여부를 폴더 README 또는
  `Asset_Management_Guide.md`에 한 줄로 남긴다. 지금은 커밋 메시지에만 있어서 곧 잊힌다.

#### 실행 시 주의

- 67개를 한 커밋에 옮기지 않는다. `Widgets/` → `Screen/` → `Settings/` 순으로 **3커밋**으로 쪼갠다.
  Maker 등록 실패가 나면 어느 묶음인지 즉시 알 수 있어야 한다.
- 각 커밋은 **경로 이동만** 포함한다. `UICompoundButton`의 `AudioCueLogic` 참조 제거는 별 커밋.
- `Priority2KeyboardInputComponent`는 `@Component`이므로 `.model`/`.map`에서 참조될 수 있다.
  이동 전에 참조처를 확인하고, 필요하면 `ModelBuilder`/`MapBuilder`로 함께 갱신한다.

#### 완료 판정

`Shared/UIShell/` 직속 `.mlua` 0개(전부 서브폴더), `.mlua`/`.codeblock` 쌍 439/439 유지,
Build Error 0, Play에서 스크롤 리스트·페이지네이션·토글·팝업·토스트 각 1회 동작 확인.

### 4.2 [P2-2] 역할 접미사 ↔ 폴더 불일치

#### 문제

프로젝트는 역할을 **접미사**로, 배치를 **폴더**로 표현하는데 둘이 어긋나 있다. 같은 역할이 흩어진 정도:

| 역할 | 서로 다른 디렉터리 수 |
|---|---:|
| `*CatalogLogic` | 21 |
| `*SupportLogic` | 23 |
| `*UILogic` | 15 |
| `*PolicyLogic` | 12 |

직접 모순인 배치:

| 사례 | 문제 |
|---|---|
| `Exploration/Presentation/` 에 Policy 3개 | `Exploration/Policy/`가 이미 존재한다 |
| `Exploration/UI/` 에 Presenter 4개 | `Exploration/Presentation/`이 이미 존재한다(Presenter 2개) |
| `Replay/Presentation/CombatReportUILogic` | UI 클래스가 Presentation 폴더에 |
| `Shared/Presentation/PartyStatusHudUILogic` | 동 |
| `Operator/Infrastructure/` 에 Storage 2개 | `Shared/Storage/`와 다른 이름의 같은 역할 |
| `Expedition/UI/Policy/` 4개 | UI 하위에 Policy — 다른 도메인은 도메인 직속 `Policy/` |
| `Shared/Time/` 에 Policy 1개 | 1회성 폴더 |

특히 **`Exploration/UI/` vs `Exploration/Presentation/`** 는 같은 도메인 안에서 Presenter가 두 폴더에
갈라진 상태다. 새 presenter를 어디 둘지 결정 불가능하고, 실제로 League에서
`ManualExplorationMapGraphPresenterLogic`(766줄)이 `Exploration/UI/`로 들어갔다.

#### 개선 방향

**규칙을 먼저 하나로 고정한다.** 두 후보 중 프로젝트 판단으로 하나를 고르고 문서에 적는다.

- **후보 A (권장): 도메인 → 레이어.** `Exploration/{Application,Domain,Policy,Catalog,Presentation,UI,State}`.
  이미 다수 도메인이 이 형태이므로 이동량이 가장 적다.
- 후보 B: 레이어 → 도메인. 이동량이 크고 MSW의 도메인 응집 이점을 잃는다. 권하지 않는다.

후보 A로 가면 규칙은 한 문장이다 — **"파일의 폴더는 그 클래스의 `class_roles.csv` 역할과 일치한다."**

그러면 다음이 자동으로 결정된다.

- `Exploration/UI/`의 Presenter 4개 → `Exploration/Presentation/`
- `Exploration/Presentation/`의 Policy 3개 → `Exploration/Policy/`
- `Replay/Presentation/CombatReportUILogic` → `Replay/UI/`
- `Shared/Presentation/PartyStatusHudUILogic` → 파티 HUD 전체를 한 도메인 폴더로(§3.4와 함께)
- `Operator/Infrastructure/` Storage 2개 → `Operator/Storage/`
- `Expedition/UI/Policy/` → `Expedition/Policy/`
- `Shared/Time/` Policy → `Shared/Common/` 또는 역할에 맞는 곳

**`*SupportLogic`은 예외로 명시한다.** Support는 정의상 "소유 클래스와 같은 자리"이므로 소유자 옆에
두는 것이 맞다. 이 예외를 문서에 적지 않으면 다음 사람이 23개를 한 폴더로 모으려 한다.

#### 자동 검증을 붙일 것

이 규칙은 사람이 지킬 수 없다. `audit_release.cjs` 또는 `architecture_inventory.cjs`에
**역할 ↔ 폴더 일치 검사**를 경고로 추가하는 것을 권한다(실패로 승격은 이동이 끝난 뒤).
`class_roles.csv`에 이미 역할이 있으므로 폴더명과 대조하는 것으로 충분하다.

#### 완료 판정

규칙 한 문장 + Support 예외가 `Architecture_Guide.md`에 기록, 위 7개 사례 이동 완료,
역할↔폴더 검사가 경고로 배선되고 신규 위반 0.

### 4.3 [P2-3] 도메인 루트 평면 배치 7곳

#### 문제

레이어 서브폴더 없이 도메인 루트에 `.mlua`를 직접 둔 도메인이 7개다.

| 도메인 | 루트 직속 파일 수 | 서브폴더 |
|---|---:|---|
| `Player` | 5 | 없음 |
| `Settlement` | 5 | 없음 |
| `Inventory` | 4 | 없음 |
| `Squad` | 4 | 없음 |
| `Endgame` | 4 | 없음 |
| `Market` | 4 | `UI/` 만 |
| `Effects` | 2 | 없음 |

`Endgame` 루트에는 Application·Storage·Support가 섞여 있고, `Inventory` 루트에는 Component·Catalog·
Support가, `Settlement` 루트에는 Policy·Catalog·Support가 섞여 있다. 반대로 `Alliance`(1) ·
`Champions`(1) · `Combat`(1) · `Season`(1) · `Character`(3) · `Facility`(3) · `Exploration`(2)은
레이어 폴더를 쓰면서 루트에도 파일을 남겼다 — **어느 쪽도 일관되지 않다.**

#### 개선 방향

§4.2의 규칙(폴더 = 역할)을 적용하면 자동으로 해결된다. 다만 **파일이 2~5개인 도메인에 5단 레이어
폴더를 만드는 것은 과설계**다. 실용 기준을 정한다.

- 도메인 파일 수 **≤3**: 루트 평면 유지 허용 (`Effects`)
- 도메인 파일 수 **≥4**: 역할별 서브폴더 (`Player` `Settlement` `Inventory` `Squad` `Endgame` `Market`)
- 레이어 폴더를 쓰는 도메인은 **루트에 파일을 남기지 않는다** (현재 위반 7곳)

이 기준도 문서에 적는다. 적지 않으면 다음에 또 갈린다.

#### 우선순위 근거

이 항목은 기능 이득이 0이고 이동 리스크만 있으므로 **§4.1보다 뒤**다. 다만 `Player`(5)와
`Settlement`(5)는 `PlayerResourceSupportLogic` 1,001줄 / `SettlementRewardSupportLogic` 636줄처럼
분해 대상 클래스를 안고 있어서, **§6.3 분해 작업 시 어차피 파일이 늘어난다.** 그때 함께 레이어화하는
것이 이동 비용을 절반으로 줄인다.

#### 완료 판정

파일 4개 이상 도메인의 루트 직속 `.mlua` 0개, 기준이 `Architecture_Guide.md`에 기록.

### 4.4 [P2-4] `Priority2` — 마일스톤 이름이 도메인 이름이 됐다

#### 문제

로드맵 단계 이름 `Priority2`가 클래스명과 폴더명에 박혀 있다.

```text
RootDesk/MyDesk/Priority2/Catalog/Priority2CatalogLogic.mlua
                                  Priority2DialogCatalogLogic.mlua
                                  Priority2LiveOpsCatalogLogic.mlua
                                  Priority2MailCatalogLogic.mlua
                                  Priority2ObjectiveCatalogLogic.mlua
                                  Priority2OperatorCatalogLogic.mlua
RootDesk/MyDesk/Shared/UIShell/Priority2KeyboardInputComponent.mlua
                               Priority2KeyboardRouterLogic.mlua
                               Priority2UIScreenRouteLogic.mlua
RootDesk/MyDesk/Shared/Networking/GameRequestBridgePriority2Logic.mlua
```

**프로젝트는 이 실수를 이미 알고 규칙까지 만들었다.** `audit_release.cjs`의
`MILESTONE_PREFIX_REFERENCE` / `MILESTONE_PREFIX_PATH` 검사가 `M1`/`M2` 접두사를 금지하며, 주석에
이유를 적어 뒀다 — *"Milestone labels are not part of the production naming contract."*
`Priority2`는 같은 범주의 실수인데 단어가 달라서 검사를 통과했다.

왜 실수인가:

- **6개월 뒤 의미가 없다.** "Priority 2"였던 기능이 출시되면 그건 그냥 기능이다.
- **응집이 가짜다.** `Priority2Catalog` 6개는 Dialog / LiveOps / Mail / Objective / Operator라는
  **서로 무관한 5개 도메인**의 카탈로그다. 묶인 이유가 "같은 시기에 만들었다"뿐이다.
  실제로 각 도메인 폴더(`Dialog/` `LiveOps/` `Mail/` `Objectives/` `Operator/`)가 이미 다 존재한다.
- **Priority3가 오면 또 폴더가 생긴다.**

#### 개선 방향

1. `Priority2/Catalog/` 6개를 **각자의 도메인 폴더로 분해**한다.
   `Priority2DialogCatalogLogic` → `Dialog/Catalog/DialogCatalogLogic` 식.
   `Priority2CatalogLogic`(통합 파사드로 보임)은 실제 역할을 확인한 뒤, 여러 도메인을 합치는
   호환 파사드라면 `Shared/Catalog/`로, 아니면 해체한다.
2. `Priority2Keyboard*` / `Priority2UIScreenRoute*`는 입력·라우팅 기능이므로 `Shared/UIShell/Screen/`
   (§4.1)로 옮기고 이름에서 마일스톤을 뗀다.
3. `GameRequestBridgePriority2Logic`은 **판단이 다르다.** 이 파일은 18개 RPC의 진입 라우터이고
   `RequestGetLiveOps` `RequestGetObjectives` `RequestGetGeneralMail` `RequestStartDialog`
   `RequestExecuteOperatorCommand` 등 여러 도메인을 걸친다. 이름만 바꾸면 되지만, **RPC 이름이
   클라이언트 호출 계약**이므로 파일명/클래스명 변경이 RPC 이름에 영향이 없는지 먼저 확인한다.
   영향이 있으면 이 파일은 마지막에 처리하거나 유지한다.
4. **이름 변경은 공개 표면 변경이다.** 클래스명 변경 → `.codeblock` 재등록 → singleton 조회 확인까지
   필수. §9.1-8에 따라 **1커밋 1클래스**.
5. `MILESTONE_PREFIX_*` 검사에 `Priority\d`를 추가할지는 **이동이 끝난 뒤** 결정한다. 먼저 켜면
   게이트가 즉시 10건 늘어난다.

#### 우선순위 근거

이동량이 크고 공개 표면 변경이 10건이다. 기능 리스크 대비 이득이 §4.1보다 낮으므로 P2 후순위.
다만 **Priority3 기능이 시작되기 전에** 해야 한다 — 그때는 20건이 된다.

#### 완료 판정

`Priority2` 문자열이 폴더명·클래스명에서 0건(RPC 계약 제약으로 유지하는 것은 이유를 문서에 명시),
`.mlua`/`.codeblock` 쌍 유지, Play에서 대화·우편·목표·라이브옵스·운영자 콘솔 각 1회 진입 확인.

### 4.5 [P2-5] Tutorial 도메인 분열

#### 문제

튜토리얼 구현이 두 곳으로 갈라져 있다.

```text
RootDesk/MyDesk/Tutorial/Application/TutorialProgressSupportLogic.mlua   (66줄)
RootDesk/MyDesk/Shared/UIShell/TutorialFlowLogic.mlua                    (546줄)  ← 본체
```

`Tutorial/` 도메인 폴더를 League에서 새로 만들었는데(`Tutorial.directory`,
`Tutorial/Application.directory` 신규), **정작 546줄 본체는 `Shared/UIShell/`에 뒀다.** 서버 측
진행 저장만 도메인 폴더로 갔다.

`Architecture_Guide.md`는 `TutorialFlowLogic`의 책임을 상세히 규정한다 — 12단계 `FLOW_MAIN`,
화면 소유권, 비동기 UI target retry/timeout, 4조각 dimmer, `grantGeneration` 중복 방지. 이건
**독립 도메인의 상태 기계**이고 UI 셸의 공용 기능이 아니다.

#### 개선 방향

```text
Tutorial/Application/TutorialProgressSupportLogic.mlua   (유지)
Tutorial/TutorialFlowLogic.mlua                          (이동)  또는
Tutorial/Flow/TutorialFlowLogic.mlua
```

- `TutorialFlowLogic`의 역할이 UISHELL로 선언되어 있다면 실제 책임(플로우 상태 기계 + 화면 지시)에
  맞는 역할로 재선언할지 함께 검토한다. 다만 **역할 변경은 허용표 판정을 바꾸므로** 이동과 별 커밋.
- `TutorialFlowLogic`은 `GetEntityByPath`를 6회 호출한다(§5.3 대상). 이동과 최적화를 같은 커밋에
  넣지 않는다.
- `AUGMENTED_MUTUAL_DEPENDENCY:ExpeditionDispatchUILogic<->TutorialFlowLogic` 경고가 이미 있다.
  튜토리얼이 특정 화면을 알고 그 화면이 튜토리얼을 아는 상태다. 이동 후에 이 순환을 **topic 경유로
  단방향화**하는 것을 검토한다(경고이지 실패는 아니므로 후순위).

#### 완료 판정

`Tutorial/` 아래에 플로우 본체와 진행 저장이 함께 존재, `Shared/UIShell/`에 튜토리얼 파일 0개,
Play에서 튜토리얼 12단계 중 최소 3단계(스카우트 → 편성 → 수동 탐험 진입) 진행 확인.

---

## 5. P3 — 최적화

### 5.0 전제 — 무엇을 최적화하지 말아야 하는가

`Architecture_Guide.md` §9.1-7이 이 절의 상한을 정한다.

> 성능 최적화로 결정론을 깨지 않습니다. `DeterministicRandomLogic.LegacyCharacter*V1`, hash/mixer
> 계수, 시드 소비 순서는 replay 계약입니다. 루프 불변 호이스팅은 부수효과 없는 조회에만 적용합니다.

따라서 이 절의 모든 항목은 **부수효과 없는 조회·문자열 생성·엔티티 탐색**만 대상이다. 전투 계산·
시드 소비·틱 순서는 건드리지 않는다. 그리고 이 프로젝트의 병목은 알고리즘이 아니라 **상시 비용**이다.

### 5.1 [P3-1] 무가드 로그 문자열 결합 — 이 절 최대 항목

#### 문제

**실측**

| 항목 | 값 |
|---|---:|
| `log()` / `log_error()` 호출 라인 | 1,398 |
| 그 중 문자열 결합(`..`)을 포함하는 라인 | **998** |
| `.. tostring(` 총 출현 | **2,781** |
| `_ClientDisplaySettingsLogic:ShouldLogHotPath()` 가드를 쓰는 파일 | 10 |
| `Environment:IsPublishedPlay()` 가드를 쓰는 파일 | 22 |

즉 **439개 클래스 중 32개만 로그 가드를 쓴다.** 나머지는 `log("... " .. tostring(x) .. " ...")`을
조건 없이 실행한다. Lua에서 이건 인자 평가가 먼저 일어나므로, 로그가 출력되지 않는 환경에서도
**문자열 결합과 `tostring` 변환 비용은 전액 발생한다.**

상위 파일:

| 파일 | log 라인 (결합) |
|---|---|
| `Testing/TestingFixtureRunnerLogic` | 160 (79) |
| `Exploration/Auto/Domain/AutoExplorationSimulationLogic` | 18 (18) |
| `Exploration/Domain/ManualExplorationNodeDomainLogic` | 20 (20) |
| `Exploration/Auto/Policy/AutoExplorationDecisionLogic` | 20 (20) |
| `Champions/Domain/ChampionsMatchDomainLogic` | 17 (15) |
| `Effects/PresentationEffectPlayerLogic` | 18 (17) |
| `Exploration/UI/ManualExplorationMapGraphPresenterLogic` | 18 (13) |

문제는 총량이 아니라 **위치**다. `AutoExplorationSimulationLogic`(틱 시뮬레이션),
`ManualExplorationNodeDomainLogic`(노드 처리), `PresentationEffectPlayerLogic`(이펙트 재생),
`ManualExplorationMapGraphPresenterLogic`(맵 렌더)은 **반복 경로**다. 여기의 무가드 결합은 틱/프레임당
비용이다.

가드 방식이 3가지로 갈라져 있는 것도 문제다.

- `_ClientDisplaySettingsLogic:ShouldLogHotPath()` — 의도적으로 만든 핫패스 가드
- `Environment:IsPublishedPlay()` — 배포 여부
- 무가드

같은 파일 안에서도 섞여 있다. 예를 들어 `ExpeditionReplayCuePresenterLogic`은 `ShouldLogHotPath`,
`not Environment:IsPublishedPlay()`, 무가드 세 형태를 모두 쓴다.

#### 개선 방향

**단계 1 — 정책을 한 문장으로 정한다.**

권장 3계층:

| 계층 | 조건 | 대상 |
|---|---|---|
| 항상 | 무가드 허용 | `log_error`, 부팅/준비도, 1회성 상태 전이(세션 시작·종료·저장 실패) |
| 진단 | `not Environment:IsPublishedPlay()` | 개발 중에만 필요한 흐름 추적 |
| 핫패스 | `ShouldLogHotPath()` | 틱·프레임·cue·노드·유닛 단위로 반복되는 것 |

**단계 2 — 반복 경로부터 적용한다.** 998개를 전부 손대는 것은 이득 대비 비용이 나쁘다.
아래 순서로 좁힌다.

1. `OnUpdate` / `SetTimerRepeat` 콜백 안 (7 + 25개 지점 — §5.4 목록과 동일)
2. 틱 시뮬레이션 — `AutoExplorationSimulationLogic`, `ManualExplorationSimulationDomainLogic`,
   `ChampionsSimulationDomainLogic`
3. cue/유닛 반복 — `Replay/Presentation/` 전체, `PresentationEffectPlayerLogic`
4. 맵 렌더 — `ManualExplorationMapGraphPresenterLogic`, `ManualExplorationMapPresenterLogic`
5. 노드/이벤트 처리 — `ManualExplorationNodeDomainLogic`, `DungeonEventLogic`

**단계 3 — 가드 안쪽으로 결합을 넣는다.** 핵심은 가드 반환값으로 로그를 끄는 것이 아니라
**결합 자체가 실행되지 않게** 하는 것이다. 즉 `if guard then log(...) end` 형태여야 하고,
`log(guard and (...) or "")` 형태는 결합이 그대로 실행되므로 무의미하다.

**단계 4 — 픽스처는 제외한다.** `TestingFixtureRunnerLogic` 160개는 픽스처 실행 시에만 도는
코드이고 로그가 곧 결과 보고다. 가드를 붙이면 오히려 나쁘다. §6.4에서 다른 이유로 다룬다.

#### 함께 정리되는 것

- `SENSITIVE_LOG` 오탐(§2.1-a-②)처럼 로그 내용 감사가 필요한 지점이 줄어든다.
- `Docs/Operations/Runtime_UI_Verification.md`가 규정한 "상태는 `log()`로 찍어 확인한다" 검증 방식은
  **개발 중**이므로 `IsPublishedPlay` 계층에 들어간다 — 검증 수단이 사라지지 않는다.

#### 완료 판정

`OnUpdate`/`SetTimerRepeat` 콜백 및 틱·cue·렌더 경로의 결합 로그가 전부 가드 안쪽,
가드 3형태의 사용 기준이 `Architecture_Guide.md`에 기록, Play에서 로그 출력이 여전히
디버깅 가능한 수준인지 확인(과도하게 지우면 §9.2-6의 교훈에 역행한다).

### 5.2 [P3-2] 루프 내 카탈로그 조회 76건

#### 문제

게이트 지표 `hotPathCatalogLookup`이 **76**(예산 36, develop 73). 감사기 정의는
"`for`/`while` 루프 안에서 `_*{Catalog|Repository|Policy|Rules}Logic:Get*` 또는 `:Ensure*` 호출".

파일별 실측:

| 건수 | 파일 |
|---:|---|
| 6 | `Exploration/Auto/Policy/AutoExplorationDecisionLogic` |
| 5 | `Exploration/Domain/ManualProgressionCargoSupportLogic` |
| 4 | `Character/Domain/CharacterDataSupportLogic` |
| 4 | `Exploration/Auto/Domain/AutoExplorationPathfindingLogic` |
| 4 | `Exploration/Domain/ManualExplorationDimensionalBossDomainLogic` |
| 4 | `Exploration/Domain/ManualExplorationHiddenBossDomainLogic` |
| 3 | `Exploration/Auto/Domain/AutoExplorationSimulationLogic` |
| 3 | `Exploration/Domain/ManualExplorationRunDomainLogic` |
| 3 | `Settlement/SettlementRewardPolicyLogic` |
| 2 | 8개 파일 |
| 1 | 26개 파일 |

비용이 조회 1회가 아니라는 점이 중요하다. `Architecture_Guide.md` §6이 규정한 대로
**카탈로그 조회 메서드는 mutable 노출을 막기 위해 table을 재귀 복사해 반환한다.** 따라서 루프 안
조회는 **반복 횟수 × 테이블 복사**다. `_MasterDataValueLogic:*Copy*` 계열 호출이 98회 관측되는 것이
같은 사실의 다른 단면이다.

가장 나쁜 조합은 `AutoExplorationPathfindingLogic`(956줄, 경로 탐색)과
`AutoExplorationDecisionLogic`(1,761줄, 의사결정)이다. 둘 다 후보 노드를 반복 평가하는 구조이므로
루프 반복 횟수가 노드 수에 비례한다.

#### 개선 방향

**단계 1 — 루프 불변인 것만 호이스팅한다.** §9.1-7의 제약이 정확히 이것이다.

- 루프 인덱스/요소에 **의존하지 않는** 조회 → 루프 밖으로 올린다. 이게 대부분이다.
- 요소에 의존하는 조회(`GetMonster(monsterId)` 등) → 호이스팅 불가. 대신 단계 2.

**단계 2 — 요소 의존 조회는 루프 전에 필요한 key를 모아 일괄 조회하거나, 호출 측에서 한 번
스냅샷을 받아 인덱싱한다.** 카탈로그에 이미 `Get*Snapshot()` 표면이 있고 38회 사용된다 — 이 패턴을
확장한다. 단 스냅샷도 복사이므로 **루프 밖 1회**여야 의미가 있다.

**단계 3 — 결정론 확인.** 호이스팅으로 **조회 순서가 바뀌면 안 된다.** 조회 자체는 부수효과가
없어야 하지만, `Ensure*` 계열은 이름 그대로 로드를 유발할 수 있다. `Ensure*` 호출을 루프 밖으로
옮기는 것은 오히려 정상이지만, **`Ensure*`를 지우면 안 된다** — 로드 게이트다.

**단계 4 — 예산으로 증명한다.** `hotPathCatalogLookupMax`(36)를 올려서 통과시키지 않는다.
76 → 36 이하로 내리는 커밋으로 증명한다. 중간 목표를 두려면 `observed`에 기록하고 `budgets`는
그대로 둔다(§2.1-b).

#### 우선순위 근거

지표는 예산의 2배지만, 실제 체감 비용은 §5.1보다 낮을 가능성이 있다(루프 반복 수가 작은 곳도 많다).
따라서 P3 중에서는 §5.1 다음. 단 `AutoExplorationPathfinding`/`Decision` 2파일은 반복 수가 크므로
**이 둘만 먼저** 처리하는 것이 비용 대비 효과가 가장 좋다.

#### 완료 판정

`hotPathCatalogLookup` ≤36, 자동 탐험 결과가 기존과 동일함을 결정론 픽스처로 확인
(`combat_regression` / `exploration_node_layout_regression` green — 즉 §2.2가 먼저 끝나야 한다).

### 5.3 [P3-3] `GetEntityByPath` 68회 — 캐시 정책 통일

#### 문제

`_EntityService:GetEntityByPath` 계열이 68회 호출된다.

| 건수 | 파일 |
|---:|---|
| 14 | `Facility/UI/FacilityManagementUILogic` |
| 11 | `Expedition/UI/ExpeditionDispatchLifecycleSupportLogic` |
| 8 | `Expedition/UI/ExpeditionDispatchUILogic` |
| 6 | `Exploration/UI/ManualExplorationUILogic` |
| 6 | `Shared/UIShell/TutorialFlowLogic` |
| 4 | `Expedition/UI/HeadquartersLifecycleSupportLogic` |
| 4 | `Shared/UIShell/NoticePopupLogic` |
| 3 | `Season/UI/ShopUILogic` |
| 1~2 | 나머지 |

경로 문자열로 엔티티를 찾는 것은 계층 탐색이므로 프레임/틱마다 하면 비용이 누적된다.
**프로젝트는 이미 정답을 알고 있다.** `Architecture_Guide.md`가 수동 탐험에 대해 명시한다.

> 엔티티 경로와 화살표는 화면 open 시 캐시하고 close 시 비워 tick마다 `GetEntityByPath`를
> 반복하지 않습니다.

문제는 이 정책이 **수동 탐험에만 적용**됐고 나머지 화면은 각자 다르다는 점이다.
`FacilityManagementUILogic`(14회)과 `ExpeditionDispatchLifecycleSupportLogic`(11회)은
같은 정책이 적용됐는지 문서에 기록이 없다.

#### 개선 방향

1. 68개 호출 지점을 **호출 시점**으로 분류한다.
   - `OnBeginPlay` / 화면 open 1회 → 문제 없음. 그대로 둔다.
   - 화면 refresh마다 → 캐시 대상.
   - 틱/프레임/타이머 콜백마다 → **최우선 캐시 대상.**
2. 캐시 정책을 수동 탐험과 동일하게 통일한다 — **open 시 캐시, close 시 비움.**
   close 시 비우는 것이 중요하다. 비우지 않으면 파괴된 엔티티 참조를 들고 있게 되고,
   `isvalid()` 검사가 곳곳에 필요해진다(현재 리플레이 계층이 그 상태다).
3. §3.1의 context 재구성과 **같은 문제**다. 리플레이의 `spriteEntities` / `projectileEntities` /
   `rivalAvatarEntities`가 바로 이 캐시다. §3.1 단계 2에서 "엔티티 핸들 캐시" 묶음으로 다루므로
   **중복 작업하지 않도록 순서를 맞춘다** — §3.1이 먼저.
4. `TutorialFlowLogic`의 6회는 성격이 다르다. 튜토리얼 highlight target은 **비동기로 나타나는
   엔티티를 retry로 찾는** 구조이므로 캐시가 아니라 retry 정책이 맞다. 이미
   `TutorialStepData`의 retry/timeout 규칙을 쓰고 있으므로 **건드리지 않는다.**

#### 완료 판정

틱/프레임/반복 타이머 경로의 `GetEntityByPath` 0건, 캐시 수명 규칙(open 캐시 / close 비움)이
`Architecture_Guide.md`에 화면 공통 규칙으로 기록, Play에서 화면 왕복 2회 후 버튼 동작 확인
(§9.3 사고 재발 방지 — 캐시 비움과 구독 해제를 혼동하면 입력이 죽는다).

### 5.4 [P3-4] 타이머 25개 — 소유권·허용목록 정합

#### 문제

`SetTimerRepeat` 25회, `OnUpdate` 7개. 그런데 `tools/msw/polling_allowlist.csv`에는 **2행만** 있다
(`AutoExplorationUILogic.Poll`, `ManualExplorationUILogic.Poll`).

게이트 규칙상 이건 정상일 수 있다 — 허용목록 대상은 "서버 요청을 반복 발신하는 타이머"뿐이고,
클라이언트 내부 연출·카운트다운 타이머는 대상이 아니다. `POLLING_UNREGISTERED`가 0건이므로
**등록 누락은 없다.**

실제 문제는 다른 것이다.

**① 타이머 소유권 분산.** `SetTimerRepeat` 보유 파일:

| 건수 | 파일 |
|---:|---|
| 3 | `Exploration/UI/ManualExplorationMiniGameControllerLogic` |
| 2 | `Exploration/Auto/UI/AutoExplorationUILogic` |
| 2 | `Exploration/UI/ManualExplorationMapGraphPresenterLogic` |
| 2 | `Exploration/UI/ManualExplorationUILogic` |
| 2 | `Shared/UIShell/UIPresentationWidgetMotionLogic` |
| 1 | 11개 파일 |

리플레이 계층은 여기에 `SetTimerOnce` 원장 6종(`projectileTimerIds` `deathHideTimerIds`
`hitPresentationTimerIds` `unitMotionTimerIds` `transientTimerId` `effectTimerId`)을 **context에
분산 저장**한다(§3.1). 즉 "이 세션에 살아 있는 타이머가 몇 개인가"를 한 곳에서 알 수 없다.

**② 정리 책임이 흩어짐.** 게이트에 `TIMER_CLEANUP` 검사(`SetTimerRepeat`가 있으면 `ClearTimer`도
있어야 함)가 있고 현재 실패 0건이다. 하지만 이 검사는 **파일 단위 존재 여부**만 본다. 실제 누출은
"조건 분기에서 특정 경로만 정리를 빠뜨림" 형태로 생기고, 정적 검사로는 잡히지 않는다.

**③ §9.3 사고 영역과 겹친다.** 실제 사고 기록이 있다 — `ResetSession`이 `OnEndPlay`를 호출해
라우팅 1회로 14개 UI의 `ButtonClickEvent`가 전량 해제됐고, 빌드 에러 0 · 게이트 `ok=true` ·
런타임 Error 0이었다. 타이머도 같은 구조다.

#### 개선 방향

1. **세션 타이머 원장을 하나로 모은다.** §3.1 단계 2의 "타이머 원장" 묶음이 그것이다.
   리플레이 세션이 자기 타이머 전부를 한 원장으로 갖고, 세션 종료 시 원장 순회 1회로 정리한다.
   현재는 `ClearAllProjectileTimers` / `ClearAllDeathHideTimers` / `ClearAllHitPresentationTimers` /
   `ClearAllUnitMotionTimers`를 각각 호출해야 하고, 하나를 잊으면 조용히 남는다.
2. **일시 상태 정리와 구독/타이머 해제를 별 메서드로 분리한다**(§9.3 규칙). 세션 리셋은 전자만,
   `OnEndPlay`는 후자까지.
3. **런타임 프로브로 검증한다.** 정적 감사로는 불가능하다. Play에서 화면/리플레이를 왕복한 뒤
   살아 있는 타이머 수를 `log()`로 찍어 0으로 돌아오는지 확인한다. 이 프로브를 픽스처로 남기는 것을
   권한다 — `AutoBattlerPresentationFixtureLogic`(68줄)이 커버하지 못하는 영역이다.
4. `polling_allowlist.csv`의 2행은 유지한다. 다만 `AutoExplorationUILogic.Poll`의 사유가
   "장기 자동 탐험에 서버 push 채널이 아직 없음"이므로, **push 채널이 생기면 제거 대상**이라는
   조건을 `note`에 남긴다. 지금은 조건이 없어서 영구 예외처럼 보인다.

#### 완료 판정

리플레이 세션 타이머가 단일 원장, 세션 리셋/생애 종료 정리 경로가 분리, Play 왕복 후 잔존 타이머 0을
로그로 증명, `TIMER_CLEANUP` 0건 유지.

---

## 6. P4 — 그 밖에 유의미한 항목

### 6.1 [P4-1] `tuningNumberCandidates` 581 → 798 회귀

#### 문제

기준선 143에 대해 develop 581, League **798**. League가 **+217을 새로 유입**했다.
`Architecture_Guide.md` §6은 확률·가중치·비용·시간·제한·점수·보상 계수를 CSV 소유로 규정하는데,
새 코드가 그 값을 코드 상수로 다시 넣었다.

`hardcode_inventory.cjs --summary`의 `highestPriority` 상위:

| 파일 | tuning | inlineTable | gameplayId |
|---|---:|---:|---:|
| `Shared/UIShell/UICompoundButtonStyleLogic` | **58** | 0 | 0 |
| `Champions/Domain/ChampionsMatchDomainLogic` | 56 | 97 | 136 |
| `Exploration/Presentation/ManualExplorationMapPresenterLogic` | 48 | 2 | 8 |
| `Expedition/UI/ExpeditionDispatchUILogic` | 45 | 9 | 102 |
| `Expedition/Presentation/ExpeditionFormationPresenterLogic` | 39 | 0 | 10 |
| `Shared/Presentation/PartyStatusHudPresenterLogic` | 24 | 1 | 15 |

#### 성격이 다른 두 부류로 나눠야 한다

**① 벤더드 위젯 킷의 스타일 수치 — `UICompoundButtonStyleLogic` 58건**

이 클래스는 §4.1-(a) 위젯 킷의 일부다. `InitSwitchStyle`(87줄) `InitCheckBoxStyle`(108줄)
`InitRadioButtonStyle`(108줄) `InitToggleStyle`(115줄) 4개 메서드가 전부 좌표·크기·색상 지정이고,
게이트가 `METHOD_LINE_BUDGET` 경고로도 잡고 있다.

**이걸 CSV로 옮기는 것을 권하지 않는다.** 이유:

- 외부 출처 코드이므로 원본 갱신 가능성을 남겨야 한다(§4.1). CSV화하면 갱신 시 병합이 불가능해진다.
- 위젯 기본 스타일은 "운영자가 코드 없이 바꿀 값"이 아니다. §6의 하드코딩 기준에서 벗어난다.
- 대신 **`hardcode_inventory`에서 벤더드 폴더를 별도 계층으로 분류**한다. 이미 `layer` 필터가 있으므로
  `Shared/UIShell/Widgets/`를 `VENDOR` 계층으로 태깅하면 프로젝트 코드의 실제 수치가 드러난다.
  이것이 §4.1 폴더 분리의 부수 이득이다.

**② 프로젝트 코드의 진짜 튜닝 수치 — 나머지**

`ManualExplorationMapPresenterLogic` 48건, `ExpeditionDispatchUILogic` 45건,
`ExpeditionFormationPresenterLogic` 39건, `PartyStatusHudPresenterLogic` 24건은 화면 좌표·간격·
연출 시간으로 보인다. **프로젝트에 이미 소유자가 있다** — client-safe `UIPresentationRuleData`
(29개 값)를 `UIPresentationRuleCatalogLogic`이 검증해 제공하고, 파티 HUD는
`PartyStatusHudPresentationRuleData.csv`가 있다.

즉 새 코드가 **기존 소유자를 쓰지 않고 상수를 다시 박았다.** 개선은 새 체계를 만드는 게 아니라
기존 표에 행을 추가하는 것이다.

`ChampionsMatchDomainLogic`은 별건이다(§6.3에서 분해와 함께).

#### 개선 방향

1. `hardcode_inventory.cjs --name=<클래스> --all`로 파일별 실제 목록을 뽑는다.
2. 각 값을 4분류한다(§Architecture_Audit_Report §1의 분류를 그대로 쓴다) — 라이브 튜닝 / 검증 계약 /
   구조·프로토콜 계약 / 결정론·픽스처. **옮길 것은 첫 번째만.**
3. 라이브 튜닝값을 기존 표(`UIPresentationRuleData`, `PartyStatusHudPresentationRuleData`,
   `ExpeditionPresentationRuleData`)에 추가한다. 새 CSV를 만들기 전에 기존 표의 소유 범위를 확인한다.
4. 벤더드 폴더를 `hardcode_inventory` 별도 계층으로 태깅한다.
5. **기준선 143을 올리지 않는다.** 798 → 감소하는 커밋으로 증명한다. 다만 143은
   2026-07-27 시점(273클래스)의 값이고 지금은 439클래스다. **벤더드 분리 후 재측정한 값**을
   새 목표로 삼되, `budgets`가 아니라 단계 목표로 문서에 적고 최종 목표는 143 수준을 유지한다.

#### 완료 판정

벤더드 계층 분리 후 프로젝트 코드 `tuningNumberCandidates`가 develop(581) 이하로 감소,
새로 옮긴 값이 기존 CSV 표에 들어가고 `DataSetManifestData` 행 수 계약과 정합.

### 6.2 [P4-2] 문자열 키 규칙 조회의 조용한 0 폴백

#### 문제

리플레이 프레젠테이션이 규칙 값을 문자열 키로 읽는다.

```text
method number Rule(string ruleId)
    if self.Rules == nil then self.Rules = <Catalog>:GetRuleSnapshot() end
    return self.Rules[ruleId] or 0
end
```

호출 예: `Rule("REPLAY_TICK_SECONDS")`, `Rule("ARENA_MAX_MILLI")`, `Rule("ARENA_MIN_MILLI")`,
`Rule("ARENA_TRAVEL_X")`, `Rule("HIT_RETURN_SECONDS")`, `Rule("DAMAGE_TEXT_Y_OFFSET")`,
`Rule("DEATH_PLAY_RATE")`, `Rule("MONSTER_DEATH_HIDE_SECONDS")`, `Rule("MIN_TIMING_SPEED")` 등.

세 가지 위험이 겹친다.

**① 오타·삭제가 조용히 0이 된다.** `or 0` 폴백 때문에 존재하지 않는 키가 에러가 아니라 0이다.
`ARENA_TRAVEL_X`가 0이면 유닛이 이동하지 않고, `DEATH_PLAY_RATE`가 0이면 사망 애니메이션이 멈춘다.
**로그도 남지 않는다.** MSW의 대표적 silent-failure 형태이며, `Architecture_Guide.md`가
Catalog에 요구하는 `ValidationResult` 계약(`Fail(code, dataSet, row, column)`)과 정반대다.

**② 나눗셈 가드가 일관되지 않다.** 같은 파일에서
`hideDelay / math.max(self:Rule("MIN_TIMING_SPEED"), context.replaySpeed)`는 가드가 있고,
`self:Rule("ARENA_TRAVEL_X") / arenaSpan` 계열은 분자 쪽이 무가드다. 어떤 값이 0이면 안 되는지가
코드에 표현되지 않는다.

**③ 캐시 무효화가 없다.** `self.Rules`는 지연 캐시되고 이후 갱신되지 않는다. 카탈로그가 재로드되거나
설정/로케일 변경으로 스냅샷이 바뀌면 presenter는 낡은 값을 계속 쓴다.

#### 개선 방향

1. **`or 0` 폴백을 제거하고 진단으로 바꾼다.** 키 부재는 데이터 계약 위반이므로
   `log_error`(+ `ValidationResult` 계약)로 드러낸다. 표시 계층이므로 예외로 죽이지는 말고,
   "0을 쓰되 반드시 에러 로그"가 최소선이다.
2. **필수 키를 Catalog 로드 시점에 검증한다.** 이게 본질 해결이다. presenter가 읽을 키 목록을
   Catalog가 알고 있고, `EnsureLoaded()`에서 전량 존재·범위를 확인하면 런타임 조회는 안전해진다.
   프로젝트가 이미 `ProjectReadinessLogic`에서 상위 convention gate를 하고 있으므로 같은 방식.
3. **0 불허 키를 데이터에 표시한다.** CSV에 min 값이 있으면 `min > 0`이 곧 그 선언이다.
   코드에 `math.max(1, ...)`를 흩뿌리는 대신 Catalog 검증이 보장한다.
4. **캐시 무효화 경로를 만든다.** 최소한 리플레이 세션 시작 시 `self.Rules = nil`로 재조회하거나,
   Catalog가 재로드 시 구독자에게 알린다. §3.1 단계 2에서 세션 객체가 생기면 세션 시작이 자연스러운
   무효화 지점이 된다.
5. 같은 패턴이 다른 곳에도 있는지 확인한다 — `GetSnapshot` 38회 사용처 중 문자열 키 조회 + `or 0`
   폴백 형태를 전수 조사한다.

#### 완료 판정

`or 0` 무진단 폴백 0건, 필수 규칙 키가 Catalog 로드 시 검증됨, 존재하지 않는 키로 호출했을 때
`log_error`가 뜨는 것을 실제로 확인(의도적 오타 1회 실험 후 복구).

### 6.3 [P4-3] 클래스 예산 초과 40건 — 신규 악화 4건 우선

#### 문제

`oversizedClasses` 40(develop 41). 총량은 비슷하지만 League에서 **악화된 것**이 있다.

| 클래스 | 역할 | develop | League | 예산 |
|---|---|---:|---:|---:|
| `ExpeditionDispatchUILogic` | UI | 962 | **1,323** | 900 |
| `CharacterDetailUILogic` | UI | 1,043 | **1,268** | 900 |
| `PlayerResourceSupportLogic` | SUPPORT | 884 | **1,001** | 650 |
| `PlayerRunStateComponent` | COMPONENT | 1,013 | **1,046** | 900 |
| `ChampionsMatchDomainLogic` | DOMAIN(미등록) | 1,458 | 1,458 | 600 |
| `AutoExplorationDecisionLogic` | POLICY | 1,761 | 1,761 | 750 |
| `TestingFixtureRunnerLogic` | FIXTURE | 2,072 | **2,107** | 900 |

반대로 개선된 것도 있다 — `HeadquartersUILogic` 1,037 → 816(Navigation/Settings/Lifecycle/Champions
Support 4개로 분리). **이 분리는 잘 된 사례다.** 각 Support가 실질 책임을 갖고 있고 §3.2의 껍데기와
다르다.

#### 개선 방향

**전부 하지 마라.** 40건을 일괄 처리하는 것은 §9.2-4가 경고한 대량 커밋 사고로 직행한다.
아래 순서로 좁힌다.

1. **League가 악화시킨 4건만** 먼저 처리한다(`ExpeditionDispatchUILogic` +361,
   `CharacterDetailUILogic` +225, `PlayerResourceSupportLogic` +117, `PlayerRunStateComponent` +33).
   "새 기능이 예산을 넘겼다"는 사실만 되돌리는 것이 목표다.
2. 분해 방향은 `HeadquartersUILogic` 사례를 그대로 따른다 — **Navigation / Settings / Lifecycle /
   Presenter 축으로 책임을 잘라 실질 로직을 가진 Support로 옮긴다.**
3. **§3.2의 껍데기를 만들지 않는다.** 판별 기준: 잘라낸 Support가 **자기 판단이나 상태를 갖는가.**
   갖지 않고 위임만 한다면 잘라낸 위치가 틀렸다.
4. **§9.1-6을 지킨다** — 줄 수를 맞추려고 `any` 파라미터 Support를 새로 만들지 않는다.
   `any` 파라미터를 손대야 하면 `Docs/Operations/Any_Parameter_Migration.md`를 먼저 읽는다(프로젝트
   강제 게이트).
5. `ChampionsMatchDomainLogic`(1,458줄, 예산의 2.4배)은 §3.4 등록 후 별도 항목으로 다룬다.
   메서드도 `TryResolveQueue`(117줄) `ResolveRound`(113줄) `SubmitRound`(135줄) 등 초과가 많다.
6. `AutoExplorationDecisionLogic`(1,761줄)은 develop 이전부터의 부채다. §5.2 최적화 대상과 겹치므로
   **최적화 시 함께 분해**하는 것이 효율적이다.
7. `TestingFixtureRunnerLogic`은 §6.4.

#### 완료 판정

League 악화 4건이 develop 수준 이하로 복귀, 새로 만든 Support가 전부 실질 책임 보유,
각 클래스 변경마다 Maker Refresh + Play 확인(공개 표면 변경이면 1커밋 1클래스).

### 6.4 [P4-4] `TestingFixtureRunnerLogic` 2,107줄

#### 문제

프로젝트 최대 파일이 **테스트 픽스처 러너**다.

- 2,107줄, 역할 FIXTURE, 예산 900
- `RunChampionsRevampFixture` **단일 메서드 598줄** (`methodLineBudgetMax`의 정체가 이것이다)
- `RunPierceSkillFixture` 238줄, `RunAllianceOwnershipFixture` 109줄, `RunManualRewardSummary` 100줄
- `log()` 호출 160개
- `MILESTONE_PREFIX_REFERENCE` 실패 원인 파일(§2.1-a-③)

`methodLineBudgetMax`가 develop·League 양쪽 598로 동일하다 — 즉 게이트의 이 지표는 **두 달간
이 한 메서드에만 고정**되어 다른 회귀를 보여주지 못했다.

#### 왜 이게 유의미한가

픽스처는 "고장을 알려주는 장치"다. 그 장치가 2,107줄 단일 파일이고 메서드 하나가 598줄이면:

- 어느 시나리오가 왜 깨졌는지 읽어내는 데 시간이 걸린다.
- 새 시나리오를 추가할 자리가 없어서 기존 메서드가 계속 길어진다(598줄이 그 결과다).
- `Champions` 픽스처가 `Alliance` 픽스처와 같은 파일에 있어서 관심사 격리가 없다.

반면 프로젝트에는 이미 분리된 픽스처가 있다 — `CombatDeterminismFixtureLogic`(785줄),
`ManualRewardSummaryFixtureLogic`, `SoulHeroAdoptionFixtureLogic`(232줄),
`AutoBattlerPresentationFixtureLogic`(68줄). **패턴은 존재하는데 러너가 흡수를 못 하고 있다.**

#### 개선 방향

1. 도메인별 픽스처 파일로 분해한다 — `ChampionsFixtureLogic`, `AllianceFixtureLogic`,
   `PierceSkillFixtureLogic` 등. `Shared/Testing/` 또는 `Testing/`에 둔다(§4.2 규칙 적용).
2. `TestingFixtureRunnerLogic`은 **시나리오 목록을 순회하는 러너**로만 남긴다. 이 경우 남는 위임은
   §3.2의 껍데기가 아니다 — 러너의 책임이 실제로 "실행 순서와 결과 집계"이기 때문이다.
   판별 기준: 러너가 실패 집계·중단 정책·보고 형식을 소유하는가. 소유하면 정당하다.
3. `RunChampionsRevampFixture` 598줄은 **시나리오 단위로** 쪼갠다. 지금은 여러 검증이 한 메서드에
   붙어 있어서 어느 것이 깨졌는지 로그를 읽어야 한다.
4. `MILESTONE_PREFIX_REFERENCE`의 실제 잔존 2곳(`ownerToken = "AI:G:M1:S2"`, `-- (M1)` 주석)을
   같은 작업에서 처리한다. `ownerToken`은 §2.1-a-③의 주의사항을 지킨다.
5. **§9.1-1을 지킨다** — `.mlua` 전체 재작성 금지. 지정 메서드 블록 이동/삭제만.
6. 픽스처 로그 160개에 §5.1의 가드를 붙이지 않는다(픽스처 로그는 결과 보고다).

#### 완료 판정

`TestingFixtureRunnerLogic` ≤900줄, 최대 메서드 ≤80줄, `methodLineBudgetMax`가 598에서 내려가고
**다른 회귀를 볼 수 있는 값**이 됨, 분해 후에도 모든 픽스처 시나리오가 동일 결과를 냄.

### 6.5 [P4-5] topic 레지스트리 표류

#### 문제

`TOPIC_UNREGISTERED:AUDIO_SETTINGS` ×2. `tools/msw/presentation_topics.csv`에 9행이 등록되어 있는데
코드는 10개 topic을 발행·구독한다. `AUDIO_SETTINGS`가 누락됐다.

발행/구독 위치:

| 클래스 | 역할 |
|---|---|
| `ClientDisplaySettingsLogic` | 발행 (`PublishAudioSettingsChanged`), 구독 (`SERVER_LOADED`) |
| `ClientAudioSettingsPersistenceLogic` | 발행 (`SAVE_FAILED`, `SERVER_LOADED`), 구독 |
| `Shared/Presentation/AudioCueLogic` | 구독 (볼륨 적용) |
| `Expedition/UI/HeadquartersUILogic` | 구독 (슬라이더 동기화) |

`DISPLAY_SETTINGS`는 등록되어 있는데 `AUDIO_SETTINGS`는 빠졌다 — 두 기능이 같은 커밋 계열에서
추가됐으므로 단순 누락이다.

#### 개선 방향

1. `presentation_topics.csv`에 행 추가: `topicId=AUDIO_SETTINGS`,
   `publisherRole=ClientDisplaySettingsLogic`(실제 발행 소유자 확인 후),
   `payloadShape=masterVolume+bgmVolume+sfxVolume+loaded`, `note`에 용도.
2. **발행자가 두 클래스인 점을 확인한다.** `ClientDisplaySettingsLogic`과
   `ClientAudioSettingsPersistenceLogic`이 모두 발행한다. CSV의 `publisherRole`이 단일 값이므로,
   실제로 발행 소유자가 둘이면 그것 자체가 설계 문제일 수 있다 —
   `Architecture_Guide.md`는 `AudioSettingsApplicationLogic`이 서버 읽기·쓰기만, 클라이언트
   bootstrap은 `ClientAudioSettingsPersistenceLogic`, 화면 렌더링은 `HeadquartersSettingsSupportLogic`로
   경계를 정했다. 발행 소유자도 한 곳으로 좁히는 것이 일관된다.
3. 관련 경고도 함께 본다 — `AUGMENTED_MUTUAL_DEPENDENCY:ClientAudioSettingsPersistenceLogic<->ClientDisplaySettingsLogic`
   및 `ClientDisplaySettingsLogic<->ClientDisplaySettingsPersistenceLogic`. topic 경유 순환이며
   경고이지만, 위 2번의 소유자 정리와 같은 문제다.
4. `publishedTopicCount` baseline 5 → 10 갱신은 §2.1-b의 `observed` 처리에 포함.

#### 완료 판정

`TOPIC_UNREGISTERED` 0건, `AUDIO_SETTINGS` 발행 소유자가 문서와 코드에서 일치.

### 6.6 [P4-6] UI 엔티티 예산 초과 3파일

#### 문제

| 파일 | 엔티티 | 예산 |
|---|---:|---:|
| `ui/ExpeditionPresentationUI.ui` | **200** | 173 |
| `ui/HeadquartersUI.ui` | **180** | 173 |
| `ui/ManualExplorationUI.ui` | 160 | 127 (static slot) |

`ExpeditionPresentationUI.ui`는 League diff에서 `+24,777 / -6,846`으로 가장 크게 재직렬화됐고
엔티티가 200으로 늘었다. develop에는 이 실패가 없었다(`uiEntityMax` 178 → 200).

#### 개선 방향

프로젝트는 이 문제의 정답을 이미 실행한 적이 있다. `Architecture_Audit_Report.md` 기록:
`ManualExplorationUI.ui`가 **799 → 123 엔티티**로 줄었고, 방법은 정적 슬롯을 프리팹 3종
(`NodePrefab`/`EdgePrefab`/`RivalPrefab`) + 런타임 `Clone` + `RecycleScrollView`로 대체한 것이었다.

1. 세 파일의 엔티티를 **정적 슬롯 / 동적 생성 대상**으로 분류한다. 반복 구조(명단 행, 유닛 슬롯,
   목록 항목)는 프리팹 + 런타임 Clone으로 뺀다.
2. `RecycleScrollView`가 이미 5곳(출정 명단·우편·보상 요약·전투 리포트 대원 행·규칙 도감)에서 쓰이고
   있다. 적용 가능한 목록이 남아 있는지 확인한다.
3. **`UIBuilder`를 경유한다.** `.ui` JSON 직접 편집·grep 금지(프로젝트 절대 규칙).
4. **`feature/UI&UX` 병합 순서에 유의한다.** `Architecture_Guide.md`가 이미 경고한다 —
   그 브랜치가 소유한 `AutoExplorationUI.ui` / `ExpeditionDispatchUI.ui` / `ManualExplorationUI.ui`의
   대량 Builder 재직렬화를 병합 전에 피하라고. `ExpeditionPresentationUI.ui`도 같은 취급이 안전하다.
   **즉 이 항목은 §7에서 병합 이후로 미룬다.**

#### 완료 판정

세 파일이 예산 이하, `UI_ENTITY_MAX_BUDGET`·`UI_STATIC_SLOT_BUDGET` 0건, Play에서 해당 화면의
목록·슬롯이 정상 렌더.

### 6.7 [P4-7] `silentValidationBail` 97 → 113

#### 문제

Catalog/Loader/Validator의 `return false` 개수가 113(develop 97). 게이트 판정은 Gap(=diagnostics와의
차이)이지만, 절대 수가 늘어난 것은 **진단 없는 검증 실패 경로가 16개 늘었다**는 뜻이다.

`Architecture_Guide.md`의 ValidationResult 계약은 명확하다.

> CSV·dataset 검증 실패는 `return false`만으로 끝내지 않습니다.
> `_ValidationResultLogic:Fail(code, dataSet, row, column)` … 를 호출해 `log_error`에
> `dataSet`·`row`·`column`을 남깁니다.

#### 왜 조심해야 하는가

**§9.2-1이 이 영역의 사고 기록이다.** `52b312e`(208파일 단일 커밋)가 `return false` →
`return self:FailCatalog(...)`를 기계적으로 일괄 치환해 **서버 부팅을 막았다.** `false`가 최소 4가지
의미로 쓰이기 때문이다 — 검증 실패 / predicate의 부정 답 / 파서의 정상 반환값 / 실패 헬퍼 자신의
종료값. 진단을 붙일 대상은 첫 번째뿐이다.

#### 개선 방향

1. **일괄 치환 절대 금지.** League가 늘린 16개만 특정한다
   (`git diff develop...HEAD`로 Catalog/Loader/Validator 파일의 `return false` 추가분).
2. 각 지점의 `false` 의미를 하나씩 읽어 분류한다. 검증 실패만 `Fail(code, dataSet, row, column)`로
   바꾼다.
3. **실패 헬퍼가 자기 자신을 부르는지 확인한다**(§9.2-2). mLua는 이걸 컴파일 에러로 잡지 않고,
   증상이 스택 오버플로가 아니라 **20초 타임아웃**으로 나타나 원인이 가려진다.
4. 변경 후 **반드시 Play로 서버 부팅과 `ProjectReady`를 확인한다.** 게이트 통과만으로는 이 사고가
   잡히지 않았다(§9.2-6).
5. Domain/Policy의 순수 predicate는 대상이 아니다 — `nil` 센티넬이 허용된다.

#### 완료 판정

League 유입 16개가 분류되고 검증 실패 경로만 진단 부착, `ProjectReady` 확인,
`silentValidationBail`이 develop(97) 수준 이하.

---

## 7. 실행 순서

### 7.1 순서를 이렇게 정한 이유

의존 관계가 실재한다. 임의로 바꾸면 앞 작업이 뒤 작업에 묻힌다.

- **P0-1(게이트 신호)이 최우선**인 이유: 219건 red에서는 새 위반이 220번째 줄이 된다. 이후 모든
  항목의 "완료 판정"이 게이트를 근거로 하므로 신호가 먼저 살아야 한다.
- **P0-2(회귀 5종)가 P3-2보다 먼저**인 이유: §5.2 최적화의 완료 판정이 결정론 픽스처 green이다.
  픽스처가 red면 최적화가 결정론을 깼는지 알 수 없다.
- **P1-1(context 해체)이 P3-3·P3-4보다 먼저**인 이유: 엔티티 캐시와 타이머 원장이 모두 context
  안에 있다. context를 먼저 정리하지 않으면 같은 코드를 두 번 만진다.
- **P4-1의 벤더드 분류가 P2-1 이후**인 이유: 폴더가 분리되기 전에는 `hardcode_inventory`에서
  벤더드 계층을 태깅할 대상 경로가 없다.
- **P4-6(UI 엔티티)이 `feature/UI&UX` 병합 이후**인 이유: `Architecture_Guide.md`가 그 브랜치 소유
  `.ui`의 대량 재직렬화를 병합 전에 하지 말라고 이미 규정했다.

### 7.2 권장 단계

| 단계 | 항목 | 성격 | 게이트 영향 |
|---|---|---|---|
| **1** | P0-1 게이트 신호 복구 | 도구·문서만 | 오탐 5건 감소, baseline 정합 |
| **2** | P0-2 회귀 5종 (`audit_ui_qa` 먼저 → 3건 동시 해소) | `.ui` + 픽스처 핀 | failures −5 |
| **3** | P0-3 `master/` 생성기 복구 | 데이터 | `MASTER_*` −3 |
| **4** | P1-4 역할 등록 7건 | CSV 1행씩 | `ROLE_UNREGISTERED` −7, **새 위반 드러남(정상)** |
| **5** | P1-5 RUID 데이터 이관 | 데이터 | `RUID_LITERAL` −3 |
| **6** | P1-1 단계 1 (순환 끊기 1엣지) | 코드 소규모 | `DEPENDENCY_SCC` −1 |
| **7** | P1-3 Bridge 템플릿화 | 코드 + 도구 | 보일러플레이트 소멸 |
| **8** | P1-1 단계 2~3 (context 세션화) | 코드 대규모 | 게이트 지표 무변화가 정상(any 한정) — Play 실측·순환 소멸로 증명 |
| **9** | P1-2 껍데기 제거 | 공개 표면 | 1커밋 1클래스 |
| **10** | P3-1 로그 가드 (반복 경로만) | 코드 광범위·저위험 | 지표 없음, 체감 개선 |
| **11** | P3-2 루프 조회 호이스팅 | 코드 | `hotPathCatalogLookup` ↓ |
| **12** | P3-3 · P3-4 엔티티 캐시 · 타이머 원장 | 코드 | 런타임 프로브로 증명 |
| **13** | P2-1 `Shared/UIShell` 분리 (3커밋) | 경로 이동만 | 없음 |
| **14** | P4-1 벤더드 태깅 + 튜닝값 이관 | 도구 + 데이터 | `tuningNumberCandidates` ↓ |
| **15** | P4-2 규칙 조회 진단화 | 코드 | 견고성 |
| **16** | P4-3 예산 초과 4건 분해 | 공개 표면 | `oversizedClasses` ↓ |
| **17** | P4-4 픽스처 분해 | 코드 | `methodLineBudgetMax` ↓ |
| **18** | P2-5 Tutorial 봉합 · P4-5 topic 등록 · P4-7 진단 | 소규모 | 정리 |
| **19** | **`feature/UI&UX` 병합** | — | — |
| **20** | P4-6 UI 엔티티 감축 | `.ui` | `UI_*_BUDGET` −3 |
| **21** | P2-2 역할↔폴더 정리 · P2-3 레이어화 · P2-4 `Priority2` 해소 | 경로·이름 | 없음 |

**1~5는 코드 리스크가 거의 없다.** 여기까지만 해도 failures가 219 → 약 200으로 내려가고, 무엇보다
**게이트가 다시 신호가 된다.** 6~9가 이 브랜치의 실질 구조 개선이다. 13·21은 리스크 대비 기능 이득이
0이므로 마지막이며, 21은 다음 기능 착수 전까지만 하면 된다.

### 7.3 모든 단계에 공통 적용

프로젝트 규칙이므로 항목마다 반복하지 않고 여기 한 번만 적는다.

- `.mlua` 전체 재작성 금지. 부분 치환 또는 지정 메서드 블록 삭제만 (§9.1-1)
- `.codeblock` 생성·편집·삭제 금지. `.mlua`와 **쌍으로 `git mv`** 만 허용 (§9.1-2)
- `.ui` / `.model` / `.map`은 `UIBuilder` / `ModelBuilder` / `MapBuilder` 경유. `.ui`는 grep도 금지 (§9.1-3)
- `Global/` · `Environment/` 수정 금지
- 기준선(`budgets`)을 올려 게이트를 통과시키지 않는다 (§9.1-5)
- 줄 수를 맞추려고 `any` 파라미터 Support를 새로 만들지 않는다 (§9.1-6).
  `any` 파라미터를 손대면 `Docs/Operations/Any_Parameter_Migration.md`를 **먼저 Read** (프로젝트 강제 게이트)
- 결정론(`LegacyCharacter*V1`, hash/mixer 계수, 시드 소비 순서)을 최적화로 깨지 않는다 (§9.1-7)
- 커밋 입도는 **위험 종류**로 판단. 폴더 이동과 로직 변경을 같은 커밋에 넣지 않는다 (§9.1-8)
- 일괄 치환 금지. 특히 `return false` (§9.2-1)
- 세션 리셋에서 `OnBeginPlay` 등록 핸들러를 해제하지 않는다 (§9.3)
- **완료 판정 순서**: Maker Stop → Refresh Workspace → Build Error 0 → Play → runtime Error 0 +
  `ProjectReady`. 정적 감사 통과만으로 완료를 주장하지 않는다 (§9.2-6 — 이 프로젝트의 치명 결함
  3건은 모두 Play 첫 화면에서 즉시 드러났고 게이트로는 하나도 잡히지 않았다)
- 런타임 UI 확인은 `_UIScreenStateLogic:Navigate(...)` 경로만 사용. 뷰의 `Open()` 직접 호출 금지.
  절차와 액션 목록은 `Docs/Operations/Runtime_UI_Verification.md` (프로젝트 규칙)
- **구현을 바꾸면 기획문서도 같이 고친다** (프로젝트 규칙). 변경한 식별자로 `Docs/` 및
  `DATA_EDIT_HERE.md` / `ASSET_EDIT_HERE.md`를 grep해 낡은 서술을 갱신한다. `Archive/` ·
  `.ai-bridge/`는 건드리지 않는다

### 7.4 단계별 종료 확인 명령

```text
node tools/msw/audit_release.cjs
node tools/msw/inventory/architecture_inventory.cjs --summary
node tools/msw/inventory/hardcode_inventory.cjs --summary
```

지표가 어느 방향으로 움직였는지 매 단계 기록한다. **`failures` 개수만 보지 말고** §0.3 표의 지표
목록을 함께 본다 — 일회성 정리로 개수는 줄면서 구조 지표가 나빠지는 것이 이번 브랜치에서 실제로
일어난 일이다.

---

## 8. 이 검토에서 다루지 않은 것

솔직하게 남긴다. 아래는 확인하지 못했거나 의도적으로 범위에서 뺐다.

- **런타임 실측을 하지 않았다.** 이 문서의 모든 판정은 정적 분석과 감사 도구 출력에 근거한다.
  Maker Play를 띄워 프레임 타임·메모리·실제 로그 부하를 측정하지 않았으므로, §5의 최적화 항목은
  **비용이 존재한다는 사실**은 근거가 있지만 **개선 폭**은 추정이다. 실측 없이 "몇 % 빨라진다"고
  쓰지 않았다.
- **`.ui` 내부 구조를 열지 않았다.** 프로젝트 규칙상 `.ui`는 `UIBuilder` 경유이므로 엔티티 수와
  `audit_ui_qa` 출력만 근거로 썼다. §6.6의 구체적 감축 대상은 실제 구조를 열어야 확정된다.
- **`.model` / `.map`을 검토하지 않았다.** League diff에 `.model`/`.map` 변경이 없어서 범위에서 뺐다.
- **개별 도메인 로직의 정합성을 검증하지 않았다.** 전투 수식, 확률 분포, 밸런스, 저장 migration의
  **내용**이 맞는지는 이 검토의 범위가 아니다. 구조와 경계만 봤다.
- **`ChampionsMatchDomainLogic` 1,458줄을 정독하지 않았다.** 지표(예산 2.4배, 미등록, 튜닝 56건,
  inline table 97건, gameplayId 136건)로만 판단했다. 분해 착수 전에 정독이 필요하다.
- **`Archive/` 과거 계획서를 전수 읽지 않았다.** `Architecture_Guide.md` §9가 인용한 사고 기록만
  참조했다. 과거 판정을 인용할 때 §24 → §24.1 같은 자기 정정을 놓칠 위험이 남아 있다.
- **작은 항목은 의도적으로 뺐다.** `fillerComments` 740건(기준선 796 이하로 관리됨),
  `TOPIC_ROLE_CROSSING` 1건(경고, 설계상 의도), `AUGMENTED_*` 경고 다수(선재 부채로 노출만 하는 정책),
  `PRESENTATION_COPY_ORPHAN` 38건(문구 정리 — 기계적이고 위험이 낮다),
  `SYSTEM_TEXT_ORPHAN` 1건. 유의미한 구조 개선이 아니라고 판단했다.

---

## 9. 참조

| 문서 | 이 계획서와의 관계 |
|---|---|
| [`Architecture_Guide.md`](Architecture_Guide.md) | **규칙의 정본.** 이 문서는 그 규칙과 현재 코드의 격차만 다룬다 |
| [`Architecture_Audit_Report.md`](Architecture_Audit_Report.md) | 지표 실측값의 정본. **현재 표류 중 — P0-1-c로 정정 대상** |
| [`Operations/Release_Runbook.md`](Operations/Release_Runbook.md) | 완료 판정 절차. P0-1-c에서 red 병합 정책 추가 대상 |
| [`Operations/Runtime_UI_Verification.md`](Operations/Runtime_UI_Verification.md) | 런타임 UI 확인 절차(`Navigate` 경로) |
| [`Operations/Any_Parameter_Migration.md`](Operations/Any_Parameter_Migration.md) | `any` 파라미터 작업 전 필수 Read |
| [`Asset_Management_Guide.md`](Asset_Management_Guide.md) | RUID·카탈로그 편집 절차 (P1-5) |
| `tools/msw/class_roles.csv` | 역할 선언 (P1-4) |
| `tools/msw/role_dependencies.csv` | 의존 허용표 정본 |
| `tools/msw/audit_baseline.json` | 예산·관측 스냅샷 (P0-1-b) |
| `tools/msw/presentation_topics.csv` | topic 레지스트리 (P4-5) |
| `tools/msw/polling_allowlist.csv` | 서버 요청 폴링 허용목록 (P3-4) |
| `Archive/Architecture_Remaining_Work_Plan_20260728.md` | 과거 판정 인용 시 §24 → **§24.1까지** 읽는다 |
| `Archive/Boot_Failure_Recovery_Plan_20260726.md` | 일괄 치환 사고 원문 (P4-7) |

---

## 10. 진행 현황 (2026-08-27 세션 1 기록)

§7.2 권장 단계 순서대로 착수했다. **아래는 실측으로 확인한 것만 적는다** — 추정은 "미확인"으로 표시했다.

### 10.1 지표 이동

| 시점 | `failures` | 비고 |
|---|---:|---|
| 착수 시점 | 219 | §0.3 표와 일치 |
| 단계1 완료 후 | **214** | 오탐 5건(RPC_AUTH ×3, SENSITIVE_LOG ×1, MILESTONE_PREFIX_REFERENCE ×1) 소멸 |
| 단계2 ① 완료 후 | 미재측정 | `audit_ui_qa` / `audit_priority1_adoption` / `audit_priority2_adoption` 3종을 개별 실행으로 `ok=true` 확인. `audit_release.cjs` 전체 재실행은 아직 안 함 |
| 단계2 전체 완료 후 | **213** | 세션 2 실측. 상시 red 회귀 5종 + `GATE_SCRIPT_UNWIRED` ×2 전부 소멸 |
| 단계3 부분 완료 후 | **206** | 세션 2 실측. `MASTER_FILE_HASH` 4→0, `MASTER_CSV_DRIFT` 5→2 |
| 단계3 완료 후 | **204** | 세션 2 실측. `masterData.driftedCsv = 0`, `MASTER_*` 실패 전무 |
| 단계4 완료 후 | **196** | `ROLE_UNREGISTERED` 7 → 0, `UI_SESSION_RESET_MISSING` 1 → 0 |
| 단계5 완료 후 | **193** | `RUID_LITERAL` 3 → 0 |
| 단계6 완료 후 | **192** | `DEPENDENCY_SCC` 5 → 4 (리플레이 체인 소멸) |
| 단계7·9 완료 후 | **192** | 지표 무변화가 정상 — 실수 가능성과 홉을 줄이는 변경 |
| 단계11 부분 + P4-5 후 | **190** | `TOPIC_UNREGISTERED` 2 → 0, `hotPathCatalogLookup` 76 → 67 |

### 10.2 단계 1 — [P0-1] 게이트 신호 복구 ✅ 완료

**(a) 오탐 3종 — 감사기만 수정, 대상 코드 무변경**

| 항목 | 수정 내용 |
|---|---|
| ① `RPC_AUTH` ×3 | `audit_release.cjs`의 `hasAuthorizedLeafDelegation()`에 **leaf 본문이 직접 `Authorize(Mutation|Read|Bootstrap)`를 호출하는 경우도 인증으로 인정**하는 분기를 추가. 판정 범위는 기존과 동일하게 위임된 메서드 블록으로 유지. `GameRequestBridgeOperatorLogic`의 `ExecuteCommand`/`GetCommands`/`GetCandidates`가 각자 본문 첫 줄에서 인증하는 것을 실측 확인한 뒤 적용 |
| ② `SENSITIVE_LOG:CharacterDetailUILogic` | 정규식의 부분 일치 `token`을 제거하고 **실제 비밀 식별자**(`authToken`/`sessionToken`/`accessToken`/`refreshToken`/`bearerToken`/`csrfToken` 대소문자 변형 + `\bbearer\b`)와 **32자 이상 hex 리터럴**로 한정. 계획서 권장안(감사기 수정) 채택 — 재화 이름은 바꾸지 않았다 |
| ③ `MILESTONE_PREFIX_REFERENCE` | `milestoneScanText()` 헬퍼를 추가해 **소스 파일(`.mlua`/`.cjs`)은 문자열 리터럴과 주석만** 검사하고, 데이터 파일(`.csv`/`.userdataset`)은 전문 검사. 이로써 `local m1` / `m1.hp` 같은 식별자 사용은 제외되고 리터럴·주석의 마일스톤 라벨은 계속 잡힌다. 대소문자 무시 판정은 유지(리터럴 안의 `squad-m1-default` 류를 계속 검출하기 위함) |

**③의 진짜 잔존 2곳도 같이 처리** (`RootDesk/MyDesk/Testing/TestingFixtureRunnerLogic.mlua`)

- `:1982` `ownerToken = "AI:G:M1:S2"` → `"AI:G:FIXTURE:S2"`.
  계획서 주의사항대로 **이 토큰을 읽는 곳을 먼저 전수 확인**했다 — `ownerToken`은 `ChampionsMatchDomainLogic`
  등에서 **동등 비교와 map 키로만** 쓰이고 포맷 파싱이 없으며, 이 픽스처의 `ghostPlayer`는 지역 테이블로
  영속되지 않고 `AutoPlanForFill`이 `frozenStrategyId` 분기를 타므로 값이 결과에 영향을 주지 않는다.
  따라서 read-time alias는 불필요.
- `:2059` 주석 `(M1)` → `(preliminary league)`.

**(b) `audit_baseline.json` 재구성**

- 최상위 키를 **`budgets`(목표치 — 올리지 않는다) / `observed`(그때의 사실 — 갱신한다)** 로 분리.
  파일 `note`에 두 부류의 차이와 "budgets만 게이트가 강제한다"를 명시.
- `budgets`: `methodLineBudgetFailThreshold` 80 / `selfInjection*Max` 0·0·0 / `hotPathCatalogLookupMax` 36 /
  `silentValidationBailGapMax` 0 / `tuningNumberCandidatesExFixture` 143 / `uiEntityMax` 173 /
  `manualExplorationUiEntities` 127 / `fillerCommentCounts` — **값 전부 무변경.**
  (`manualExplorationUiEntities`는 계획서 §2.1-b 표에 관측값처럼 적혀 있지만, 실측하니
  `audit_phase0.cjs:161`이 이것을 **static slot 예산 상한으로 소비**하고 있었다. 그래서 budgets에 남기고
  현재 실측 160은 `observed.manualExplorationUiEntitiesActual`로 따로 기록했다. `uiEntityMax`도 동일 처리.)
- `observed`: 현재 실측 재기록(classes 439 / edges 1,921 / scc 5 / oversized 40 / roleDependency 13 /
  selfInjectionParam 21·Raw 75 / Write 4·Raw 1,324 / methodLineBudgetMax 598 / silentValidationBail 113 ·
  diagnostics 182 · Gap −69 / hotPathCatalogLookup 76 / publishedTopicCount 10 / tuning 798 등).
- 죽은 키 `supersededReading2026_07_26` 제거. `recordedAt` 2026-08-27, `plan` 갱신.
- **소비자 2곳을 새 구조에 맞춤** — `audit_release.cjs`와 `lib/audit_phase0.cjs`가 `{...raw, ...raw.budgets}`
  로 **budgets만** flatten해 읽는다(`audit_phase0.cjs`에 `readAuditBudgets()` 헬퍼 추가). `observed`는
  게이트가 읽지 않는다. 이 구조에서 `AUDIT_BASELINE_*` 실패 0건 확인.

**(c) 문서 표류 정정**

- `Docs/Architecture_Audit_Report.md` — **2026-08-27 실측 표를 새 정본**으로 올리고
  (`ok=false failures=214 warnings=33`, 439클래스, 판정 열 포함), 2026-07-30 블록은 `<details>`
  "당시 사실, 현행 정본 아님"으로 내렸다. 함께 **"게이트가 red인 채로 기능 개발이 진행된 기간"** 을
  사실로 남겼다(약 4주, 삼중 표류). `Archive/`는 손대지 않았다.
- `Docs/Operations/Release_Runbook.md` — **"red 병합 정책 (2026-08-27 신설)"** 절 추가.
  `ok=false`로 `develop` 병합 금지, 예외는 "failures 집합을 한 건도 추가하지 않았음을 집합 차분으로
  증명하고 PR 본문에 실측 숫자를 적은 경우"뿐이며 그때도 감사 보고서 표를 먼저 갱신.

**부수 산출물**

- `tools/msw/_gatecheck.cjs` — 로컬 편의 러너(게이트 아님). `audit_release.cjs`를 실행해 지표 블록 +
  failure 목록을 BOM/인코딩 문제 없이 출력한다. PowerShell 리다이렉트가 UTF-16/BOM을 섞어
  `JSON.parse`가 깨지는 문제를 우회하려고 만들었다. **삭제해도 아무것도 깨지지 않는다.**

### 10.3 단계 2 — [P0-2] 회귀 5종

#### ① `audit_ui_qa` ✅ 완료 → 3건 동시 green

`ui/ManualExplorationUI.ui`를 **`UIBuilder` 경유로만** 수정(raw JSON 편집·grep 없음).
감사 기준을 실측하니 `size[0] < 88 || size[1] < 88`이라 **폭은 7건 전부 이미 통과**였고 높이만 미달이었다
(계획서의 "`AbandonButton`(170×60)은 가로도 미달" 서술은 오류 — 170 ≥ 88).

| 대상 | 변경 |
|---|---|
| `AbandonConfirmRoot/Window/YesButton` · `NoButton` | 220×80 → **220×92** |
| `CommandPanel/InventoryButton` | 386×76 → **386×92** |
| `CommandPanel/Action1Button` · `Action2Button` | 186×76 → **186×92**, y 160 → **200** |
| `CommandPanel/Action1CooldownText` · `Action2CooldownText` | y 120 → **140** (버튼과 겹치지 않게 재배치) |
| `CommandPanel/EscapeButton` | 386×68 → **386×92**, y 255 → **290** |
| `MapPanel/AbandonButton` | 170×60 → **170×92** |
| `HeaderStatus/{Closure,Mobility,Supply}Chip/Value` | `FontSize` 22 → **24**, `MinSize` 16 → 18 |

`CommandPanel`은 앵커가 하단(`AnchorsMin/Max.y = 0`)이라 y가 위로 증가한다. 실측 좌표로 재계산해
아래→위 순서를 **Inventory 32–124 / 쿨다운 라벨 127–153 / 액션 버튼 154–246**(ActionGroup 108–298 내부),
**EscapeButton 290–382**(EmergencyGroup 280–392 내부)로 정리했다. `EscapeButton`은 원래 255–323으로
`EmergencyGroup`(280–392) 바깥에 절반이 걸쳐 있던 **선재 어긋남도 같이 교정**했다.

`FontSize` 임계값은 `audit_ui_qa.cjs:91`의 `fontSize < 24` 실측으로 확인.

검증(실측):

- `node tools/msw/audit_ui_qa.cjs` → `ok=true`, `failures: []`, `warningCount: 0` (SMALL_TEXT 3건도 소멸)
- `node tools/msw/audit_priority1_adoption.cjs` → `ok=true`, `failures: []`
- `node tools/msw/audit_priority2_adoption.cjs` → `ok=true`, `failures: []`
- `write()`의 `ui_lint`는 error 0 / warning 13(선재 경고, strict 통과)

**아직 안 한 것**: 계획서가 요구한 **Maker Play에서 실제 버튼이 눌리는지 확인**(정적 통과 ≠ 동작).
`.ui` 변경이므로 `refresh → play → Navigate("...") → logs` 확인이 남아 있다.

#### ② `combat_regression` — 원인 규명 완료, 수정 미착수

계획서가 "핀을 갱신하기 전에 반드시 먼저 확정하라"고 한 판단을 실측으로 끝냈다. **결론: 의도한 변경이며
결정론 계약은 건드리지 않았다. 따라서 핀 재기록이 정답이고 코드 되돌리기가 아니다.**

근거:

1. `failures` 3건은 **전부 `sourcePin` 메타데이터 표류**다 — `SOURCE_PIN_PROPERTY_STALE`,
   `RUNTIME_LOG_STALE:EXPECTED_METADATA`, `RUNTIME_LOG_STALE:CURRENT_METADATA`.
   `RUNTIME_FINGERPRINT_MISMATCH` 계열은 **한 건도 없다.**
2. 6개 시나리오 지문이 `combat_expected_fingerprints.json`과 **완전히 동일**하다(문자열 대조 확인).
   예: `MIXED_ATTRIBUTES = PARTY:68:15:3:0:98:9:556:32:0:0:2:6:6:0:41`.
   즉 **동작은 안 바뀌고 소스 텍스트만 바뀌었다.**
3. 원인 커밋을 특정했다 — `bef0e4f1 "Fix : 전투결산 초상화버그 수정"`.
   핀이 기록된 커밋(`068b2dcc`) 이후 pin 대상 파일 집합의 diff는 **`HeadlessCombatLogic.mlua` 1파일 1줄
   추가**뿐이다: 결산 `partyStates` 항목에 `appearance = unit.appearance` 추가(전투 리포트 초상화용).
   `DeterministicRandomLogic.LegacyCharacter*V1`, hash/mixer 계수, 시드 소비 순서 어느 것도 닿지 않는다.
4. 실측 pin — 계산값 `e05e567c1c68815632d2ba6ce628fba76b33b2ed1f57526b60b601ed6039b012`,
   기록값 `56ce9e420c0aedfc16ef01605405f13cc3bfd76a439a76df8f8c7d6608562de0`.
   `simRuleVersion`은 양쪽 `headless-maple-flat-nopatrol-v9`로 **일치**한다.

남은 작업(다음 세션):

1. `CombatDeterminismFixtureLogic.mlua`의 `property string SourcePin`을 계산값으로 갱신.
   `computeSourcePin()`이 이 property를 `<SOURCE_PIN>`으로 마스킹하므로 **갱신해도 pin이 다시 바뀌지 않는다**(실측 확인).
2. `tools/msw/fixtures/combat_expected_fingerprints.json`의 `sourcePin` / `updatedAt` / `reason` 갱신.
   지문 6개는 **그대로 둔다**(값이 안 바뀌었다). `reason`에 원인 커밋 `bef0e4f1`과
   "결산 표시용 필드 추가로 소스 해시만 이동, 지문 불변"을 적는다.
3. `tools/msw/fixtures/combat_determinism_runtime.log`의 `DE-COMBAT-FIXTURE META ... sourcePin=` 갱신.
   **이 로그는 Play 실측 산출물이므로 손으로 고치지 말고 Maker Play에서 픽스처를 다시 돌려 재생성한다.**
   (게이트가 로그의 META 마지막 줄을 계산 pin과 대조한다.)
4. `node tools/msw/combat_regression.cjs` → `ok=true` 확인 + 근거 커밋 해시를 픽스처 주석 또는 감사 보고서에 기록.

#### ③ `exploration_node_layout_regression` — 미착수

`GRAPH_SCHEMA_VERSION` / `RUN_RULES_VERSION` / `RUN_RULE_VERSION` / `AUTO_SNAPSHOT_V4` 4건.
계획서 지시대로 **버전 상수의 소유자(코드 상수인가 CSV 값인가)를 먼저 특정**해야 한다. 아직 안 봤다.

#### ④ `GATE_SCRIPT_UNWIRED` ×2 — 미착수

`monster_formation_collapse_regression.cjs`, `rival_symmetry_ai_regression.cjs`.
**먼저 단독 실행해 통과 여부를 확인**한 뒤 `audit_release.cjs`의 실행 목록에 배선한다.

### 10.4 단계 3~21 — 전부 미착수

> 세션 2 정정: 단계 3은 부분 완료다. §10.7을 읽는다.

### 10.5 다음 세션이 알아야 할 것

- **`node tools/msw/audit_release.cjs`는 2분을 넘긴다.** 타임아웃을 넉넉히 주거나
  `node tools/msw/_gatecheck.cjs [필터문자열]`을 쓴다. PowerShell에서 `>` 리다이렉트로 받으면
  UTF-16/BOM이 섞여 `JSON.parse`가 깨진다.
- **`maker_logs(kind="build")`의 출력이 매우 크다**(현재 543건). 남용하면 컨텍스트가 날아간다.
  단계1 시점에 `refresh_workspace` → build 로그 확인 결과 **Error 0**(Info/Warning만)이었다.
- **`.ui`는 반드시 `UIBuilder` 경유.** 이 세션에서는 스킬 스크립트를
  `.kiro/skills/msw-ui-system/scripts/msw_ui_builder.cjs`로 `require`해서 썼다.
- **정리 대상 임시 파일**(작업 산출물 아님, 지워도 됨):
  `.audit_out.json`, `.arch.json`, `.builder-work/inspect_manual_expl.cjs`,
  `.builder-work/inspect_anchors.cjs`, `.builder-work/fix_manual_expl_touch.cjs`.
  `tools/msw/_gatecheck.cjs`는 유지하든 지우든 무해하다.
- **커밋은 아직 하나도 만들지 않았다.** 전부 워킹 트리 변경 상태다.

### 10.6 이 세션이 수정한 파일

| 파일 | 성격 |
|---|---|
| `tools/msw/audit_release.cjs` | 오탐 3종 판정 수정 + baseline budgets flatten |
| `tools/msw/lib/audit_phase0.cjs` | `readAuditBudgets()` 추가 |
| `tools/msw/audit_baseline.json` | `budgets`/`observed` 분리 재작성 |
| `tools/msw/_gatecheck.cjs` | 신규(로컬 편의 러너) |
| `RootDesk/MyDesk/Testing/TestingFixtureRunnerLogic.mlua` | 마일스톤 라벨 잔존 2곳 |
| `ui/ManualExplorationUI.ui` | 터치 타깃 7건 + 칩 폰트 3건 (UIBuilder 경유) |
| `Docs/Architecture_Audit_Report.md` | 실측 정본 교체 + red 기간 사실 기록 |
| `Docs/Operations/Release_Runbook.md` | red 병합 정책 신설 |
| `Docs/League_Structure_Improvement_Plan_20260827.md` | 이 §10 |

---

## 10.7 진행 현황 (2026-08-27 세션 2 기록)

세션 1이 남긴 워킹 트리를 이어받아 **단계 2를 완주하고 단계 3에 착수**했다. 여기도 실측한 것만 적는다.

### (a) 단계 2 — [P0-2] 상시 red 회귀 5종 ✅ 완료 (green 실측)

세션 1 §10.3이 "미착수"로 남긴 ②③④를 끝냈다. 착수 시점에 이미 워킹 트리에 있었던 부분(②의 1·2단계,
③, ④)은 §10.3/§10.6에 기록되지 않았던 것이므로 아래에 사실로 남긴다.

| 항목 | 결과 |
|---|---|
| ① `audit_ui_qa` | `ok=true` 재확인. **추가로 Play 런타임 실측**(§10.3이 "아직 안 한 것"으로 남긴 항목) — `refresh → play` 후 client 컨텍스트에서 7개 버튼의 `UITransformComponent`를 찍어 `YesButton/NoButton 220×92`, `InventoryButton 386×92 @y32`, `Action1/2Button 186×92 @y200`, `EscapeButton 386×92 @y290`, `AbandonButton 170×92` 및 7개 전부 `ButtonComponent` 존재를 확인. runtime Error 0. (프로젝트 규칙 R4대로 `mouse_input`으로 엔진 UI 버튼을 누르는 검증은 불가능하므로 시도하지 않았다 — 크기·배치·컴포넌트 존재까지가 실측 가능한 한계다.) |
| ② `combat_regression` | `ok=true`, `failures: []`. `SourcePin` property와 `combat_expected_fingerprints.json`의 `sourcePin`은 이미 계산값으로 갱신돼 있었고, 남은 `RUNTIME_LOG_STALE:CURRENT_METADATA` 1건을 **Maker Play에서 픽스처를 재실행해 재생성**했다(손으로 고치지 않았다). `_CombatDeterminismFixtureLogic:RunDiagnostics()` server_main 실행 → 6시나리오 지문이 **기존 핀과 전부 바이트 동일**, `SUMMARY ok=true scenarios=6` 확인 후 그 출력으로 `tools/msw/fixtures/combat_determinism_runtime.log`를 다시 씀. 즉 §10.3-②의 "의도한 변경이며 결정론 계약 무변경" 판정이 런타임으로 재확인됐다. |
| ③ `exploration_node_layout_regression` | `ok=true`. 버전 상수의 **소유자는 `ExplorationRunVersionLogic`** 단일 클래스이고, 게이트 스크립트가 같은 값을 두 번째로 하드코딩하고 있던 것이 표류 원인이었다. 스크립트가 `exploration_node_layout_expected.json`의 `versions` 블록에서 마커를 읽게 바꿔 **핀이 한 곳만 남게** 했고, 핀을 소유자 실측값(schema 8 / `RUNTIME_CONTRACT_2.1.0` / `manual-dungeon-v13-rival-symmetry-ai` / `auto-node-simulation-v6`)으로 갱신. 저장 데이터 migration은 불필요 — 모든 소비자가 소유자 property를 읽고 구버전 런은 `IsRivalSymmetryEnabled` / `IsAutoRivalSymmetryEnabled` 버전 게이팅으로 읽기 시점에 처리된다. |
| ④ `GATE_SCRIPT_UNWIRED` ×2 | 계획서 지시대로 **먼저 단독 실행**해 `MONSTER_FORMATION_COLLAPSE_REGRESSION_PASS` / `RIVAL_SYMMETRY_AI_REGRESSION_PASS`를 확인한 뒤 `audit_release.cjs`의 `regressionScripts`에 배선. `deferredGateScripts`는 비워 둔 채 유지. |

실측: `audit_release.cjs` `failures=213`. `COMBAT_REGRESSION_FAILED` /
`EXPLORATION_NODE_LAYOUT_REGRESSION_FAILED` / `UI_QA_AUDIT_FAILED` /
`PRIORITY1_ADOPTION_AUDIT_FAILED` / `PRIORITY2_ADOPTION_AUDIT_FAILED` / `GATE_SCRIPT_UNWIRED` ×2 —
**7건 전부 목록에서 사라졌다.**

**함정 기록(다음 사람이 반드시 알아야 함)**: Play 중 `maker_execute_script`를 같은 컨텍스트에
다시 호출하면 **직전 스크립트가 중단된다.** 픽스처가 도는 6~8분 동안 `server_main`에 진행 확인용
`log()` 프로브를 넣었다가 4번째 시나리오에서 픽스처를 죽였고, 전체를 재실행해야 했다. 장시간 픽스처
실행 중에는 그 컨텍스트를 건드리지 않는다.

### (b) 단계 3 — [P0-3] `master/` 생성기 복구 🟡 부분 완료

**계획서 §2.3의 전제가 틀렸다.** "`monster.mon_root_mite` locale 행 1개 누락"이 아니라,
`generate_content_datasets.cjs` + `master/*.json`이 커밋된 CSV보다 **여러 세대 뒤처져 있었다.**

실측한 표류의 실제 규모:

| 대상 | 실측 |
|---|---|
| `master/monsters.json` | 32몬스터(`mon_root_mite`·`mon_moss_wolf` 등 **창작 이름 세대**) vs 커밋 CSV 61몬스터(**메이플 이름 세대**). locale 키 32개 전부 부재. 생성기가 죽은 직접 원인 |
| 생성기 `dungeonThemes.powers` | `[90,220,480,980]` 계열 = flat-combat 이전 스케일. 커밋값은 1500/3400/5700/9000 기반 ladder |
| 생성기 테마 순회 순서 | 커밋 CSV에는 **두 가지 순서가 공존**한다 — `DungeonCatalogData`·`DungeonMonsterPoolData`는 FOREST→RUINS→SNOW→LAVA→UNDERWATER, `TrapPoolData`·hidden-seal `EventData` 행·`EventPoolData` 풀 순서는 FOREST→LAVA→SNOW→RUINS→UNDERWATER |
| `EventData` | 커밋 CSV에 9번째 컬럼 `promptLocaleKey`가 있는데 생성기가 아예 emit하지 않았다(`master/events.json`에는 `prompt_locale_key`가 존재) |
| hidden-seal `weight` | 커밋 1, 생성기 3 |
| `master/events.json` | `evt_treasure_key_cache` 위치 1칸 어긋남, effect 오브젝트 **키 순서** 10종 어긋남, `EMPOWER_BOSS`에 커밋 CSV가 갖고 있는 `resourceId`·`value` **누락** |
| `master/manifest.json` | `sha256` 4건 표류(`equipment` · `monsters` · `events` · `personality_tags`) |

처리한 것:

1. **`tools/msw/builders/resync_master_monsters.cjs` 신규** — `generate_content_datasets.cjs`의 몬스터
   매핑을 정확히 역산해 `MonsterFullData.csv` + `MonsterEncounterPoolData.csv`에서
   `master/monsters.json`을 재구성한다. 커밋 CSV가 정답이므로 방향은 CSV → master다.
   **왕복 증명**: 재구성 후 생성기를 돌리면 두 CSV가 **바이트 동일**하게 돌아온다(= 역산이 충실하다).
   `--check`로 무변경 검증 가능.
2. **`tools/msw/builders/refresh_master_manifest_hashes.cjs` 신규** — manifest `sha256`을 실측
   재계산. 값을 만들지 않고 디스크를 다시 읽을 뿐이다. `--check` 지원.
3. `dataset_generation_support.cjs`가 `atomicReplace`를 export하게 했다. 위 두 도구가 raw
   `writeFileSync` 대신 write-then-rename을 쓰게 하려는 것 — 게이트의 `GENERATOR_DIRECT_WRITE`
   규칙을 화이트리스트로 우회하지 않고 정면으로 만족시키는 경로다.
4. 생성기 수정: `powers` ladder 실측값 반영 / 테마 순서 2종을 `dungeonThemes`(카탈로그 순서)와
   `legacyThemeOrder`(레거시 순서)로 **명시 분리** / `promptLocaleKey` 컬럼 복원 / hidden-seal
   `weight` 1 / 풀 THEME 블록에서 empowered-boss 이벤트가 선두에 오도록(하드코딩 id 목록이 아니라
   `promptLocaleKey` 유무로 판정).
5. `master/events.json`: `evt_treasure_key_cache` 블록을 출하 위치로 이동, effect 키 순서 10종 정렬,
   `EMPOWER_BOSS`에 `resourceId`·`value` 추가. 전부 의미 무변경(JSON 동등) 또는 누락 복원이다.

결과(실측): 생성기가 정상 종료하고, `MASTER_FILE_HASH` **4 → 0**,
`MASTER_CSV_DRIFT` **5 → 2**, `audit_release.cjs` `failures` **213 → 206**.
`MonsterFullData` / `MonsterEncounterPoolData` / `DungeonCatalogData` / `EventData` /
`EventPoolData` / `TrapData` / `TrapPoolData` / `AutoDirectiveData` **8개 테이블이 바이트 동일**.

### (c) 단계 3의 남은 2건 — 결정 완료, 처리됨

> **아래 (c-1)~(c-3)은 결정을 받기 전에 워커가 제시한 후보안 분석이며, 그중 ①의 결론(1안 권장)은
> 오판으로 판정됐다.** 확정된 처리는 (d)에 있다. 후보안 분석을 남겨 두는 이유는 왜 1안이 틀렸는지가
> 다음 사람에게 필요한 정보이기 때문이다 — **`master/dungeons.json`을 실제로 열어보지 않고 "권장"을
> 붙인 것이 오판의 직접 원인이다.** 권장안을 제시할 때는 그 대상 파일을 반드시 먼저 읽는다.

`MASTER_CSV_DRIFT:DungeonMonsterPoolData.csv` / `MASTER_CSV_DRIFT:EventChoiceData.csv` 2건은
**커밋 CSV끼리 서로 모순**이거나 **생성 규칙이 존재하지 않아** 어느 한쪽을 고치는 판단 없이는
0으로 만들 수 없다. 프로젝트 규칙("기획 의도 자체가 바뀌는 수정은 문구를 먼저 제시해 확인받는다")에
따라 여기서 멈췄다.

**① `DungeonMonsterPoolData.csv` — 커밋 110행 vs 생성 244행**

생성기 규칙은 "던전 테마와 같은 테마의 몬스터 전부"다. 커밋 CSV는 던전 1개당 5~6행이고, 등급까지
좁혀져 있으며 **단순 규칙으로 재현되지 않는다.** 실측 반례:

- `DUN_LOW_RUINS`의 BOSS는 `boss_skelegon`(**MID** 등급)이다 — "등급 ≤ 던전 등급" 규칙 위반
- `DUN_LOW_FOREST`의 ELITE는 `mon_stump`, `DUN_TOP_FOREST`의 ELITE는 `mon_dark_stump`(둘 다 LOW/FOREST) — 등급으로 갈린 것이 아니다
- `DUN_MID_FOREST` / `DUN_UP_FOREST`는 `DUN_LOW_FOREST`와 **완전히 동일한 6행**이다
- 차원보스(`boss_dimensional_*`)는 이 표에서 제외되어 있다(`DungeonDimensionalBossPoolData` 소유)

즉 이 표는 **손으로 큐레이션된 콘텐츠**이고, 소유자가 더 이상 `generate_content_datasets.cjs`가
아니다. 선택지는 셋이며 **1번을 권한다.**

| 안 | 내용 | 대가 |
|---|---|---|
| **1 (권장)** | 던전별 몬스터 풀 편성을 **`master/dungeons.json`에 authoring 데이터로 올리고**(현재 role=reference, MVP 세대 1던전만 있음) 생성기가 그것을 읽게 한다. `master/dungeons.json`을 `generator-input`으로 승격 | 작업량 상위. 대신 §6 "이중 소스" 계약이 실제로 성립하고 다음 던전 추가가 데이터 편집으로 끝난다 |
| 2 | 110행 큐레이션 표를 **생성기 코드 안에 상수로** 박는다 | 게이트는 green이 되지만 "운영자가 코드 없이 바꿀 값을 코드에 박지 않는다"는 §6 원칙에 정면 위반. 권하지 않는다 |
| 3 | 커밋 CSV를 생성기 출력(244행)으로 **덮어쓴다** | **게임플레이 변경이다** — 모든 등급 던전이 자기 테마 전 등급 몬스터를 뽑게 된다. 밸런스 승인 없이는 불가 |

**② `EventChoiceData.csv` — 2행 순서 모순**

`evt_treasure_key_cache__pry`가 `evt_lucky_fountain__offer`보다 **앞**에 있어야 하는데,
`EventData.csv`에서는 `evt_treasure_key_cache`가 `evt_lucky_fountain`보다 **뒤**다. 두 CSV가
같은 이벤트 배열 순서를 요구하면서 서로 반대 순서를 요구하므로, **단일 master 배열 순서로는 둘을
동시에 만족시킬 수 없다.** 두 파일이 서로 다른 시점에 생성됐다는 증거다.

의미 차이는 없다(집합·내용 동일, 행 순서만 다름). 권하는 처리는 **`EventChoiceData.csv`의 그 2행을
생성기 출력 순서로 맞추는 것**(= 생성기 재발행)이고, 이건 dataset 바이트 변경이므로 Play에서
dataset 로드와 이벤트 선택 화면 1회 확인이 필요하다. 반대로 `EventData.csv`를 맞추면 `EventPoolData`
등 다른 표가 다시 어긋난다.

### (d) 단계 3 확정 처리 — [P0-3] ✅ 완료 (`driftedCsv = 0`)

**① `DungeonMonsterPoolData.csv` — 4안 채택: 110행을 그대로 authoring 데이터로 승격**

후보안 1~3은 전부 부적합으로 판정됐다. 판정 근거(실측):

| 측정 | 값 |
|---|---|
| 테마 불일치(SNOW→glacier, LAVA→volcano 매핑 기준) | **0 / 110** |
| 등급 불일치(던전 티어 vs 몬스터 grade) | **55 / 110** |
| `monsters.json` 등급 분포 | LOW 35 / MID 10 / HIGH 10 / TOP 6 |
| forest 테마 몬스터 | 8마리, **전원 LOW** |

**테마 축은 110행 전부 규칙적이고 등급 축만 절반이 어긋난다.** 그 패턴이 결정적이다 —
`DUN_MID_FOREST`·`DUN_UP_FOREST`가 `DUN_LOW_FOREST`와 6행 전부 동일, `DUN_MID_SNOW`=`DUN_LOW_SNOW`,
`DUN_UP_RUINS`=`DUN_MID_RUINS`, TOP 티어는 던전당 1~2행만 TOP 몬스터로 교체되고 나머지는 하위 등급
잔류. 즉 **티어별로 하위 티어를 복사해 두고 일부만 교체하다 멈춘 미완성 콘텐츠**다.
"손으로 큐레이션된 표"라는 세션 2의 최초 서술은 부정확하다. forest에 LOW 8마리뿐이고 TOP 등급이 전체
6마리이므로 **어떤 생성 규칙도 존재하지 않는 몬스터를 만들 수 없다** — 규칙을 못 찾은 것이 정상이다.

후보안 각각의 부적합 사유:

- **1안(`master/dungeons.json`으로 이관) 불가** — 그 파일에는 던전이 `dungeon_forest_low_01`
  **1개**뿐이고 ID 규약도 다르다(`DUN_LOW_FOREST` 형식이 아님). 20던전 편성을 옮기려면 먼저 20던전을
  그 namespace로 authoring해야 한다. 참고로 `monsters.json`의 `monster_pools`는 encounter 단위
  (`members`·`count`)라 이것과 다른 개념이므로 그쪽에도 넣을 수 없다.
- **2안(생성기 코드에 상수) 불가** — §6 위반.
- **3안(CSV를 244행으로 덮어쓰기) 불가** — 승인 대상이 아니라 결함이다. 생성기가 테마 × 전 등급을
  순회하므로 244행은 TOP 몬스터를 LOW 던전에 넣는다. 밸런스 승인 문제가 아니다.

처리:

1. `master/dungeon_monster_pools.json` **신규** — 커밋 CSV 110행을 **한 줄도 바꾸지 않고**
   `{ dungeon_id, entries[{ monster_id, role, weight }] }` 형태로 옮겼다(행 순서·몬스터 id·role·weight
   전부 보존, 20풀 110엔트리). 파일 `note`에 콘텐츠 공백의 성격과 **"몬스터 치환이나 등급 재작성으로
   '고치지' 말 것"** 을 명시했다.
2. `schemas/dungeon-monster-pools.schema.json` **신규**, `master/manifest.json`에 파일 항목
   (`role: generator-input`)과 계약 항목을 등록하고 해시 실측 기록. `declaredFiles` 10→11,
   `declaredContracts` 13→14.
3. 생성기의 "테마 × 전 등급" 파생 로직을 삭제하고 authoring 데이터를 **1:1 emit**하도록 교체.
   던전 id 미지/중복/누락, 몬스터 id 부재, role·weight 유효성을 전부 assert한다.

**콘텐츠 공백(forest에 상위 몬스터 없음, TOP 등급 6마리)은 기획 결정이므로 기록만 하고 손대지 않았다.**
채우려면 `master/monsters.json`에 몬스터를 먼저 authoring하고 그 다음 해당 풀을 확장한다.

**② `EventChoiceData.csv` — 재발행 승인, 2행 스왑으로 종료**

`sortOrder` 컬럼이 표시 순서를 데이터로 명시하므로 행 순서는 의미가 없다는 판단에 따라 재발행했다.
`git diff` 실측 **1행 삽입 / 1행 삭제** — `evt_treasure_key_cache__pry`와
`evt_lucky_fountain__offer`의 위치 교환뿐이고 다른 변화는 없다.

**소비자 검증 (지시받은 추가 확인 포인트 포함)**

- 정적: `DungeonContentRepositoryLoaderLogic:BuildEventCatalogChoices`가 선택지를 이벤트별로 모은 뒤
  `table.sort(event.choices, function(a, b) return a.sortOrder < b.sortOrder end)`를 호출한다.
  **CSV 행 순서가 표시 순서에 도달하는 경로가 코드상 없다.**
- 런타임(`refresh` → `play` → server_main 프로브 → `maker_logs`): 실측 출력

  ```text
  PROBE-EVT evt_treasure_key_cache choices=1 [1]pry(sortOrder=1)
  PROBE-EVT evt_lucky_fountain choices=1 [1]offer(sortOrder=1)
  PROBE-EVT evt_abandoned_cart choices=2 [1]recover(sortOrder=1) [2]search(sortOrder=2)
  PROBE-EVT evt_luminous_bloom_forest choices=1 [1]gather(sortOrder=1)
  PROBE-POOL DUN_LOW_FOREST count=6 mon_slime/100 mon_orange_mushroom/100 mon_green_mushroom/100
             mon_horned_mushroom/100 mon_stump/35 boss_mix_golem/15
  ```

  선택지가 **`sortOrder` 오름차순으로 나온다**(`evt_abandoned_cart`가 2개짜리 실증 케이스).
  dataset 로드 성공, runtime Error 0. 던전 풀도 6행·동일 몬스터·동일 weight로 로드된다(4안이
  게임플레이를 바꾸지 않았다는 런타임 증거).
- 이 세션은 `.mlua`/`.ui`를 변경하지 않았으므로(변경분은 CSV·JSON·`.cjs`뿐) 빌드 산출물이 바뀌지
  않는다. 즉 새 build error가 발생할 경로가 없다.

**단계 3 종료 실측**: `masterData` `{ declaredFiles: 11, declaredContracts: 14, driftedCsv: 0 }`,
`MASTER_*` 실패 **0건**, `audit_release.cjs` `failures=204` / `warnings=33`.
10개 생성 테이블 전부 바이트 동일.

### (e) 지시받은 별도 정리 4건

| 항목 | 처리 |
|---|---|
| `monsters.json` 32→61 재작성을 별도 커밋으로 분리 + 근거 기록 | 분리 커밋으로 냈다. 커밋 메시지에 **"왕복 바이트 동일은 변환이 맞다는 증거이고 방향이 맞다는 증거가 아니다. 방향의 근거는 런타임이 CSV를 읽는다는 사실뿐이다"** 를 명시 |
| `audit_baseline.json` `observed.failures` 214 → 실측 | **204**로 재기록. 추적을 위해 `failuresHistory`(planStart 219 / step1 214 / step2 213 / step3 204)와 `masterDriftedCsv` 0, `masterDeclaredFiles` 11, `masterDeclaredContracts` 14를 함께 기록. **`budgets` 9개 값은 손대지 않았다** |
| `_gatecheck.cjs` untracked | 재사용 도구로 확정하고 **`tools/msw/gate_report.cjs`로 개명**. 헤더에 "게이트가 아니다 / 규칙도 판정도 추가하지 않는다 / `audit_release.cjs`가 정본"과 존재 이유(2분+ 실행 시간, PowerShell 리다이렉트가 UTF-16/BOM을 섞어 `JSON.parse`를 깨뜨리는 문제)를 적었다. 이름이 게이트 배선 패턴(`^audit_` / `_regression` / `_fingerprint` / `_status` / `_alignment` / `_completion`)에 걸리지 않는 것도 확인했다 |
| `ManualExplorationUI.ui`가 UIBuilder 경유였는지 | **직접 증명은 불가능하다** — 세션 1의 도구 호출 기록을 이 세션에서 관찰할 수 없다. 대신 얻을 수 있는 최강의 증거를 실측했다: 커밋된 파일을 임시 사본으로 복제해 `UIBuilder.load()` → `write()` 왕복을 돌린 결과 **160엔티티 / 755,358바이트 바이트 동일**이고 `ui_lint` 경고도 13건으로 세션 1 기록과 일치한다. 즉 파일이 **UIBuilder 정규형**이다. 손으로 편집한 파일은 write 시 재직렬화로 reflow되므로 이 결과가 나오지 않는다 |

### 10.8 세션 2가 수정한 파일

| 파일 | 성격 |
|---|---|
| `tools/msw/fixtures/combat_determinism_runtime.log` | Maker Play 재실행 산출물로 재생성 |
| `master/dungeon_monster_pools.json` | 신규 — 던전 편성 110행 authoring 데이터(내용 무변경) |
| `schemas/dungeon-monster-pools.schema.json` | 신규 — 위 파일의 계약 |
| `RootDesk/MyDesk/Data/Catalogs/EventChoiceData.csv` | 2행 순서 교환(생성기 재발행) |
| `tools/msw/gate_report.cjs` | `_gatecheck.cjs` 개명 + 용도 문서화 |
| `tools/msw/audit_baseline.json` | `observed` 재기록(`failures` 204, `failuresHistory`, master 지표). `budgets` 무변경 |
| `tools/msw/builders/resync_master_monsters.cjs` | 신규 — `master/monsters.json` 복구(CSV → master 역산) |
| `tools/msw/builders/refresh_master_manifest_hashes.cjs` | 신규 — manifest `sha256` 실측 재계산 |
| `tools/msw/builders/dataset_generation_support.cjs` | `atomicReplace` export |
| `tools/msw/builders/generate_content_datasets.cjs` | powers ladder / 테마 순서 2종 분리 / `promptLocaleKey` / hidden-seal weight / 풀 THEME 정렬 |
| `master/monsters.json` | 61몬스터 세대로 복구 |
| `master/events.json` | 이벤트 1개 위치, effect 키 순서, `EMPOWER_BOSS` 필드 보강 |
| `master/manifest.json` | `sha256` 4건 실측 갱신 |
| `Docs/League_Structure_Improvement_Plan_20260827.md` | 이 §10.7~10.8 |

세션 1이 §10.5에 적은 임시 파일(`.audit_out.json`, `.arch.json`, `.builder-work/*`)은 제거했다.
`tools/msw/_gatecheck.cjs`는 유지했다.

### 10.9 단계 4~21 — 미착수

**단계 1~3(P0 전부)이 종료됐다.** 다음은 단계 4(P1-4 역할 등록 7건)다. 현재 게이트에 남아 있는
관련 실패는 그대로 관측된다 — `ROLE_UNREGISTERED` 7건, `UI_SESSION_RESET_MISSING` 1건,
`RUID_LITERAL` 3건, `DEPENDENCY_SCC` 5건(리플레이 체인 포함), `TOPIC_UNREGISTERED` 2건,
`HOT_PATH_CATALOG_LOOKUP_BUDGET` 76, `TUNING_CANDIDATE_REGRESSION` 798,
`CLASS_LINE_BUDGET` 39건, `METHOD_LINE_BUDGET` 71건.

### 10.10 세션 2가 남기는 작업 규칙 (반복 실수 방지)

1. **권장안을 제시하기 전에 그 대상 파일을 실제로 읽는다.** 이 세션은 `master/dungeons.json`을 열지
   않고 "그쪽으로 이관"을 권장으로 올렸고, 그 파일에 던전이 1개뿐이라 후보안 자체가 성립하지 않았다.
   멈춰서 확인받은 것은 옳았지만, 확인받을 내용 자체가 틀렸으면 소용이 없다.
2. **Play 중 장시간 스크립트가 도는 컨텍스트를 건드리지 않는다.** 같은 컨텍스트에
   `maker_execute_script`를 다시 호출하면 직전 스크립트가 중단된다(§10.7-(a) 실측).
3. **왕복 바이트 동일은 변환의 정확성만 증명한다.** 방향(어느 쪽이 정본인가)의 근거는 별도로 적는다.
4. `audit_release.cjs` 결과는 PowerShell 리다이렉트로 받지 말고 `node tools/msw/gate_report.cjs [필터]`
   를 쓴다.

---

## 10.11 진행 현황 (2026-08-27 세션 3 기록)

단계 4~7, 9를 완주하고 단계 11을 부분 진행했다. **P0(단계 1~3)과 P1의 P1-2 / P1-3 / P1-4 / P1-5,
그리고 P1-1 단계 1이 끝났다.** 실측만 적는다.

`failures` **204 → 190**. 구조 지표 이동: `scc` 5 → 4, `hotPathCatalogLookup` 76 → 67,
`ROLE_UNREGISTERED` 7 → 0, `UI_SESSION_RESET_MISSING` 1 → 0, `RUID_LITERAL` 3 → 0,
`TOPIC_UNREGISTERED` 2 → 0. `masterData.driftedCsv` 0 유지.

### (a) 단계 4 — [P1-4] 역할 등록 7건 ✅

역할은 접미사가 아니라 실제 책임으로 정했고(각 클래스가 참조하는 `_*Logic` 집합 실측), 판정 근거를
`class_roles.csv` note에 남겼다. **등록으로 새로 드러난 `ROLE_DEPENDENCY` 위반은 없다** — 13건이
등록 전후 문자열 단위로 동일하다. `ChampionsMatchDomainLogic->SharedEndgameStorageLogic`은 등록 전에도
이미 보고되던 선재 부채다(게이트가 미등록 클래스도 접미사로 역할을 추론해 판정하고 있었다). 예산 지표
(`oversizedClasses` 40, `methodLineBudgetMax` 598)도 무변화다.

`UI_SESSION_RESET_MISSING:PartyStatusHudUILogic`은 기존 `Release(reason)`을 `ResetSession(reason)`으로
개명해 해소했다(껍데기를 새로 만들지 않았다). §9.3 확인 결과 이 클래스는 `OnBeginPlay`에서 핸들러를
등록하지 않고, 정리 대상인 per-slot 툴팁 핸들러는 세션 중 `ApplyStatuses`가 지연 연결하는 일시
상태이므로 세션 리셋에서 해제하는 것이 맞다.

### (b) 단계 5 — [P1-5] RUID 데이터 이관 ✅

실측하니 이 값들은 "CSV로 옮겨야 하는 값"이 아니라 **이미 `PresentationAssetData.csv`가 소유한 값을
코드가 두 번째로 복제**한 것이었다. fallback 테이블을 지우고 카탈로그 조회만 남겼다.

진단 수준은 계획서의 "반드시 에러 로그"를 그대로 따르지 않고 **dev 한정 `log_warning`** 으로 했다.
근거는 실측이다 — 배경 행이 있는 던전은 3개뿐이고 나머지 17개는 정당하게 `""`로 떨어져 `.ui`의
authored 배경을 쓴다(지운 fallback도 같은 3개만 덮었으므로 동작 변화 없음). 콘텐츠 공백이지 코드
결함이 아니므로 error로 찍으면 던전 선택 20번 중 17번 울려 읽는 사람이 무시하도록 학습된다.

`STATUS.DEFAULT.ICON` 행을 신설해 상태 아이콘 fallback을 데이터가 소유하게 했다.

### (c) 단계 6 — [P1-1 단계 1] 리플레이 순환 ✅ (`scc` 5 → 4)

**한 단계 위로 올리는 것으로는 끊기지 않았다.** `ExpeditionReplayCuePresenterLogic:PrepareReplay`로
올리자 순환이 2클래스로 줄어들기만 했다(`failures` 193 → 194) — `ExpeditionCombatIntroPresenterLogic`이
이미 `IsReplayGenerationCurrent`로 CuePresenter를 역참조하기 때문이다. 실제 세션 소유자인
`ExpeditionCombatSessionOrchestratorLogic`(PrepareReplay의 유일한 호출자이고 이미 Intro를 호출한다)까지
올려야 엣지 추가 없이 끊긴다. **계획서 §3.1의 "위로 올린다"는 한 단계가 아니라 세션 소유자까지다.**

### (d) 단계 7 — [P1-3] Bridge 템플릿화 🟡 부분

**계획서 §3.3의 전제도 현재 코드와 달랐다.** "109 RPC에 4행 패턴이 손으로 복제"가 아니라, 게이트
파서로 세면 110개 `Request*` 중 **74개가 이미 `Dispatch*` 헬퍼를 경유**하고 있었다. 남은 손복제는
10개이고 전부 tracked 채널(`ReceiveTrackedResult`)이라 기존 헬퍼가 덮지 못하는 경로였다.

`DispatchTrackedMutation` / `DispatchTrackedRead`를 신설해 5개를 전환했다(계획서가 지목한 Audio /
Display / Tutorial ×2 / Notification 그대로). 실패 폴백 `""`/0 vs `"{}"`/1 불일치도 `""`/0으로
통일했다 — 소비자가 `ok=true`일 때만 payloadJson/version을 읽으므로 두 형태는 애초에 구분 불가였다.

전환하지 않은 5개(Exploration ×4 / Session `RequestLoad`)에는 이유를 주석으로 남겼다. boilerplate가
아니라 실제 분기다 — 인증 실패 envelope이 0이 아니라 `expectedVersion`을 echo하고 messageKey를 싣거나,
인증 성공 후 2단계 실패(`LOAD_NOT_READY`)가 더 있거나, `AuthorizeBootstrap`을 쓴다.
**따라서 완료 판정의 "`Authorize*`가 헬퍼에만 존재"는 달성하지 못했다.**

`any` 파라미터 확인은 강제 게이트대로 `Any_Parameter_Migration.md`를 먼저 읽고 **게이트 자체 파서**로
했다 — `countSelfInjectionParam`은 `any` 파라미터를 본문에서 `.`/`:`로 멤버 접근할 때만 센다. 새 헬퍼의
`invoke`는 `invoke()` 호출뿐이라 계상되지 않는다(실측 21 무변화, 기존 `Dispatch*` 5개도 같은 이유).

### (e) 단계 9 — [P1-2] 껍데기 8개 제거 ✅

`ExpeditionReplayCuePresenterLogic`의 위임 한 줄 메서드 8개를 삭제하고 호출부를 실제 소유자로 연결했다.
8개 전부 호출자가 1곳이고 전부 허용표상 소유자를 직접 호출할 수 있었다(UI/PRESENTATION → SUPPORT,
PRESENTATION). 실메서드 18개(349줄)가 남는다. 삭제 대상은 게이트 파서로 "본문 statement 1개 + leaf
위임"인 것만 추렸고 삭제 후 0건을 재확인했다.

### (f) 단계 11 — [P3-2] 🟡 부분 (76 → 67) + **예산 도달 가능성 정정**

루프 불변 9건을 호이스팅했다(두 보스 도메인의 규칙 리터럴 8건 + 카고 루프의 `GetSnapshot` 1건).

**계획서 §5.2의 "루프 요소에 의존하지 않는 조회가 대부분이다"는 실측과 다르다.** 분류기를 돌리면
인자에 루프 헤더 변수가 없는 것이 41건으로 나오지만 이 수치는 과대계상이다 —
`for _, otherId in ipairs(...)` 다음 `local other = run.parties[otherId]`처럼 **루프 변수에서 파생된
값**을 인자로 쓰는 호출이 hoistable로 분류된다. 상위 2파일
(`AutoExplorationDecisionLogic` 6 / `AutoExplorationPathfindingLogic` 4)의
`GetKnownRivalNodeId(run, party, other)` 계열은 전부 `other` 의존이라 호이스팅 불가이고, 그 주변
불변값(`percentScale` / `riskRivalScore` / `ownPower`)은 **이미 호이스팅되어 있다.** 즉 계획서가
"비용 대비 효과가 가장 좋다"고 지목한 2파일은 이미 최적화된 상태이며, 게이트 정규식이 loop-variant를
구분하지 못해 계상하는 것이다.

**결론: 36 도달은 호이스팅만으로 불가능하다.** §5.2 단계 2(필요한 key를 루프 전에 모아 일괄 조회하거나
`Get*Snapshot`을 루프 밖 1회로 받아 인덱싱)까지 해야 하고 그건 호출 규약 변경이다. 예산은 올리지 않았다.

**의도적으로 되돌린 1건**: `DungeonCombatCatalogLogic`의 스폰 좌표 2건도 명백히 불변이라 호이스팅했다가
되돌렸다. 이 파일이 combat `sourcePin` 대상이라 동작이 1비트도 안 바뀌는데 재핀이 필요해졌다
(`FINGERPRINT_MISMATCH`는 없고 `SOURCE_PIN_PROPERTY_STALE` + `RUNTIME_LOG_STALE` ×2). 2건을 위해
결정론 계약을 재핀하고 8분짜리 Play 픽스처를 재생성하는 것은 값이 나쁘고, **재핀은 매번 실제 동작
변경을 세탁할 기회를 만든다.** `sourcePin` 집합 안의 호이스팅은 P3-2를 끝낼 때 한 번에 묶어 재핀한다.

### (g) P4-5 topic 등록 ✅

`AUDIO_SETTINGS` 행을 등록해 `TOPIC_UNREGISTERED` 2건을 해소했다. 게이트는 `topicId` 존재만 검사하고
`publisherRole`은 문서 값이므로, 발행자가 둘인 실측 사실(상태 스냅샷은 `ClientDisplaySettingsLogic`,
`SERVER_LOADED`/`SAVE_FAILED`는 `ClientAudioSettingsPersistenceLogic`)을 note에 그대로 적었다.
소유자 단일화는 이벤트 흐름 변경이라 별건으로 남긴다.

> **커밋 기록 오류 1건**: 이 topic CSV 변경이 P3-2 호이스팅 커밋(`ec4e5f36`)에 함께 들어갔고 커밋
> 메시지에 언급되지 않았다. 히스토리를 다시 쓰지 않고 여기 사실로 남긴다.

### 10.12 세션 3이 남긴 작업 규칙

1. **다중행 표현식 중간을 기준으로 치환하지 않는다.** `ExpeditionDispatchUILogic` 편집에서 `or ""`
   연속 줄이 사라지고 `if`가 중복돼 `SyntaxError(unexpected symbol near '@')`가 났다. 게이트는 통과했고
   증상은 **Play가 뜨지 않는 것**뿐이었으며, 원인은 `maker_logs(kind="build")`에서만 보였다.
2. **`sourcePin` 대상 파일을 건드리면 동작 무변경이어도 재핀이 필요하다.** 최적화 커밋에서 이 파일들은
   따로 묶는다.
3. **계획서의 "대부분/전부" 수량 주장은 착수 전에 게이트 파서로 재측정한다.** 이번 세션에서 §3.3(74/110이
   이미 헬퍼 경유)과 §5.2(상위 2파일은 이미 최적화됨) 두 곳이 실측과 달랐다.

### 10.13 남은 단계 (미착수)

| 단계 | 항목 | 비고 |
|---|---|---|
| 8 | P1-1 단계 2~3 context 세션화 | 이 계획서 최대 항목. 33필드 × 20파일. **검증에 전투 리플레이 완주(스폰→사망→결산)가 필요**하고 그건 실제 런(던전 선택 → 편성 → 수동 탐험 → 몬스터 노드)을 몰아야 하므로 스크립트 프로브로 대체 불가 |
| 10 | P3-1 로그 가드 | 반복 경로만 대상. 광범위·저위험 |
| 11 나머지 | P3-2 일괄 조회/스냅샷 인덱싱 | 위 (f) 결론에 따라 호출 규약 변경 필요 |
| 12 | P3-3·P3-4 엔티티 캐시·타이머 원장 | 단계 8과 대상이 겹치므로 단계 8 이후 |
| 13 | P2-1 `Shared/UIShell` 분리 3커밋 | 경로 이동만 |
| 14~17 | P4-1 벤더드 태깅·튜닝 이관 / P4-2 규칙 조회 진단 / P4-3 예산 4건 / P4-4 픽스처 분해 | |
| 18 나머지 | P2-5 Tutorial 봉합 / P4-7 진단 | P4-7은 `silentValidationBail` Gap −69로 게이트 판정은 이미 통과 상태 |
| 19~21 | `feature/UI&UX` 병합 / P4-6 / P2-2·P2-3·P2-4 | 19가 선행 조건 |

## 10.14 진행 현황 (2026-08-27 세션 4 기록) — 보스 재설계

계획서의 단계 8~21과는 별개로, 소유자가 지시한 **히든 보스/차원 보스 재설계**를 처리했다.
게이트 총량은 착수 전과 동일하다: `failures` 190, `warnings` 33 (`audit_release.cjs` 실측).

### (a) 보스 배정 축 분리 ✅

- **차원 보스 = 등급별 1종, 테마 무관**: 하급 `boss_dimensional_forest`, 중급 `boss_dimensional_snow`,
  상급 `boss_dimensional_lava`, 최상급 `boss_dimensional_ruins`.
  `MonsterFullData.csv`에서 3종의 `sourceGrade`/`sourceGradeOrder`만 옮겼고 스탯·스킬은 손대지 않았다.
- **히든 보스 = 테마별 1종, 등급 무관**: FOREST `boss_mix_golem` / RUINS `boss_papulatus` /
  SNOW `boss_zakum` / LAVA `boss_crimson_balrog` / UNDERWATER `boss_horntail`.
- 게이트 `audit_canonical_dungeon_content.cjs`와 런타임 `DungeonContentRepositoryLoaderLogic`의
  차원 보스 검증을 **테마 일치 → 등급 일치**로 교체했다(소유자 선택 1안). 오프라인 게이트만 고치고
  런타임 검사를 빠뜨려 `DIMENSIONAL_BOSS_POOL_INVALID row=2` 부팅 실패가 났던 것을 함께 잡았다.
- 실측(Play, `server_main`): `catalogReady=true`, 4개 표본 던전이 각각 의도한 조합으로 해석됨
  (`DUN_LOW_RUINS dim=boss_dimensional_forest hid=boss_papulatus`,
  `DUN_MID_LAVA dim=boss_dimensional_snow hid=boss_crimson_balrog`,
  `DUN_UP_SNOW dim=boss_dimensional_lava hid=boss_zakum`,
  `DUN_TOP_FOREST dim=boss_dimensional_ruins hid=boss_mix_golem`), 각 풀 크기 1.

### (b) 존재하지 않는 메서드 호출 제거 ✅

`ManualExplorationEnvironmentDomainLogic`이 `_DungeonExplorationRulesLogic:PickHiddenBossCandidate`를
불렀는데 그 메서드는 코드베이스에 없었다(`[LEA-2011]` → `REQUEST_TIMEOUT`). 풀이 키당 1행이 된
지금은 추첨할 대상이 없으므로 `dimBossPool[1]`을 직접 쓴다. 난수 픽을 다시 도입하지 않았다.

### (c) 히든 보스 던전 등급 디버프 ✅

최상급에서만 권위 스탯대로 나오고, 등급이 내려갈수록 디버프가 하나씩 누적된다(스택 0/1/2/3).
스택 1 HP ×0.70 → 스택 2 공격·마법 ×0.75 → 스택 3 방어·저항·회피 ×0.60.

- 신규 규칙 7행: `HIDDEN_BOSS_DEBUFF_STACKS_GRADE_1..4`, `HIDDEN_BOSS_DEBUFF_STACK_1_HP_BP`,
  `_2_ATTACK_BP`, `_3_GUARD_BP` (`ExplorationNumericRuleData.csv`, `MINIMUM 260`이라 행 추가 가능).
- `ApplyRunBossTier` / `ApplyHiddenBossTier`에 `integer dungeonGradeOrder`를 추가했다(호출부 2곳:
  `PlayerRunStateSupportLogic`, `AutoExplorationCombatLogic`). `any`를 늘리지 않았다.
- 등급을 해석할 수 없으면(`0`) 최상급으로 떨어져 **디버프 없음** = 종전 동작을 유지한다.
- 실측(Play, `server_main`, HP 10000/ATK 1000/DEF 100 더미):
  `g4 stacks=0 hp=17500 atk=1300 def=108 dodge=300` / `g3 hp=12250` /
  `g2 atk=975` / `g1 def=64 dodge=180`.

> ⚠️ 첫 `maker_refresh_workspace` 직후 build 콘솔이 **낡은 3인자 시그니처**로 `LEA-1102`를 냈다.
> 파일에는 4인자가 이미 들어가 있었고 refresh를 한 번 더 돌린 뒤 런타임 4인자 호출이 정상 동작했다.
> 시그니처를 바꾼 직후의 build 로그 1회차는 그대로 믿지 말 것.

### (d) 히든 드롭 노출·확률 + 일반 드롭 합산 ✅

- `MonsterDropData.csv`에 `minGradeOrder` 컬럼을 추가(소유자 지시: 구조는 컬럼 추가)해 히든 4엔트리를
  최상급 4 → 상급 3 → 중급 2 → 하급 1개로 노출한다. `BASE`는 전부 `1`이며 로더가 강제한다.
- 4번째 엔트리는 기존 미사용 SLOT 스킬을 재활용한 **각성 스킬석** 5종이다(게이트가 `SkillCatalogData`와
  교차 검증하므로 스킬을 새로 만들지 않았다).
- `MANUAL_HIDDEN_DROP_CHANCE_BP_GRADE_1..4` = 2500/4500/7000/10000로 히든 엔트리 확률을 감쇠한다.
- **히든 보스 처치가 그 몬스터의 `BASE` 테이블도 굴리도록** `SettlementRewardSupportLogic`에서
  드롭 소스를 2개(HIDDEN + BASE) 기록한다. 종전에는 HIDDEN이 BASE를 *대체*해서 던전 등급에 맞는
  일반 장비·재료가 아예 안 나왔다.
- **죽은 읽기 2건 배선**: `party.equipmentBonusBp` / `party.skillStoneBonusBp`는 두 곳에서 읽히지만
  아무도 쓰지 않아 항상 `nil`이었다. 히든/차원 보스 격파 시 기록만 하던 보너스를 party에 게시한다
  (합산이 아니라 `math.max` — 한 Run에서 두 보스를 다 잡아도 같은 굴림에 대한 보너스이므로).
- 드롭 행 총량 152 → 147 (`BASE` 재료 61 + `BASE` 스킬석 61 + `HIDDEN` 재료 10 +
  `HIDDEN` 각성 스킬석 5 + `HIDDEN` 큐레이션 스킬석 10). `DIMENSIONAL` 컨텍스트 행은 현재 0이다.

### (e) 전투 결정론 재핀 ✅

`MonsterFullData.csv`가 `combat_regression.cjs`의 핀 집합에 있어 `sourcePin`이 이동했다
(`e05e567c…` → `769b1d23…`). 6시나리오 픽스처를 Play로 완주(`SUMMARY ok=true scenarios=6`,
전부 `match=true`)해 **지문 6개가 이전 실측과 바이트 동일**함을 확인한 뒤,
`combat_determinism_runtime.log`를 그 실행의 로그로 다시 기록하고
`combat_expected_fingerprints.json`의 메타데이터만 갱신했다(지문은 재핀하지 않음).
`node tools/msw/combat_regression.cjs` → `ok=true`, `failures: []`.

### (f) 빌더 드리프트 게이트 신설 ✅

`build_dungeon_hidden_boss_data.cjs`가 셋업 CSV와 어긋나 있던 3건(트리거 이벤트 `weight`를 3으로
덮어써 40개 이벤트의 밸런스를 바꿈 / 헤더에서 `promptLocaleKey`를 빠뜨려 65개 이벤트의 컬럼을 조용히
삭제 / 큐레이션된 `SKILL_STONE` 51행 삭제)을 잡았다. 재발 방지로 스크래치 프로브를
`tools/msw/audit_builder_header_drift.cjs`로 승격해 `audit_release.cjs`에 배선했다.

### (g) 기획문서 최신화 ✅

- `Docs/GDD_Appendices/14_Monster_Event_Master_Data.md`: §1.2.1 배정 규칙 신설, §1.3.1 등급 디버프 표
  신설, 드롭 계약을 `minGradeOrder`·확률 감쇠·BASE 합산·현재 147행 구성으로 교체.
- `Docs/GDD_Appendices/10_Dungeon_Exploration_Details.md`: 히든 보스 "추첨" 서술 제거,
  차원 보스 "테마별 5종" → "등급별 4종".
- `Docs/Architecture_Guide.md`, `Docs/StateMachine_Matrix.md`: 두 풀의 소유·후보 1개 규약,
  히든 처치 시 HIDDEN+BASE 동시 굴림.
- `tools/msw/audit_baseline.json`의 `observed`만 재기록(`edgeCountStripped` 1921→1923,
  `augmentedEdges` 1981→1983, `tuningNumberCandidates` 798→802). `budgets`는 손대지 않았다.

### (h) 아직 실측하지 못한 것

- 실제 Run에서 A/B 봉인을 모두 발동시켜 **히든 보스를 격파하고 드롭을 눈으로 확인**하는 경로는
  돌리지 않았다. (a)/(c)는 서버 컨텍스트 직접 호출로 검증했고, (d)의 드롭 합산은 정적 근거뿐이다.
- 최상급 차원 보스(`boss_dimensional_ruins`)의 스탯은 소유자가 "적당한 거 아무거나"라고 해서
  손대지 않았다. 현재 4종 모두 hp 3500~3650으로 등급 간 격차가 없다 — 설계 확정 시 재조정 대상.

## 10.15 진행 현황 (2026-08-27 세션 5 기록) — 단계 8 본체 (P1-1 단계 2 완료)

세션 4가 넘긴 두 가지 중 **(b) 유닛 레코드 역전**을 끝냈다. `failures` **190 → 190**, `warnings` 33 —
계획서 §3.1이 "무변화가 정상"이라고 예고한 대로다. `scc` 4 / `classes` 439 → **440** /
`class_roles.csv` 440행 / `.mlua`·`.codeblock` 440/440.

### (a) 유닛 상태 map 11개 → 유닛당 레코드 1개 ✅

계획서 §3.1 표가 8개로 적은 "유닛 런타임 상태"는 실측하니 **11개**였다. 표에 없던
`unitArriveTick` · `unitSpeedPxPerSec` · `unitAppearanceReady` · `monsterContentIds` ·
`monsterMoveSpeedMultipliers`도 같은 성격(유닛 id 키)이라 함께 넣었다. 타이머 원장
(`unitMotionTimerIds` / `deathHideTimerIds` / `hitPresentationTimerIds` / `projectileTimerIds`)은
단계 12 소관이므로 **그대로 뒀다**. `hitTimingWindUpMsByKey`는 source+tick 키라서 유닛 레코드가 아니다.

- 신규 `RootDesk/MyDesk/Replay/ExpeditionReplayUnitStateLogic.mlua` (PRESENTATION, `class_roles.csv` 등록).
  `context.units`의 **유일한 소유자**이고 `Ensure`/`Find` + nil-safe 접근자만 공개한다.
  11파일 119개 호출 지점이 `context.X ~= nil and context.X[id]` 방어 사슬 없이 읽는다.
- `worldX`/`targetX`/`positionMilli`/`arriveTick`/`maxHp`는 **기본값을 주지 않았다.** 호출자가
  "아직 배치 안 됨"과 실제 좌표를 구분하고, 0을 넣으면 유닛이 아레나 중앙에 서거나 0으로 나눈다.
- view의 `property any` 11개가 `UnitRecords` 1개로, `RefreshReplayContextScalars`의 11줄이 `context.units` 1줄로 줄었다.

**부수적으로 드러난 잠재 버그 2건** (둘 다 이 재구성 없이는 안 보였다):

1. `ResetAll`은 테이블을 새로 대입하지 않고 **키를 제자리에서 지운다.** 종전 `BuildPrepareReplay`는
   `context.deadUnits = {}` 식으로 새 테이블을 대입했지만 view는 이전 테이블을 계속 들고 있었고, 다음
   `RefreshReplayContextScalars`가 그 이전 테이블을 되돌려줬다 — 새 리플레이가 직전 리플레이의 사망
   플래그를 물려받을 수 있는 구조였다.
2. `unitArriveTick` · `unitSpeedPxPerSec`는 context에 지연 생성되고 `BuildPrepareReplay`가 비우지
   않았다. 레코드 필드가 되면서 나머지와 같이 초기화된다.

### (b) 단계 9가 남긴 실제 회귀 3건 ✅ — 런타임 완주가 아니면 안 잡혔다

**단계 9(껍데기 8개 삭제)는 호출부를 3곳 놓쳤다.** 셋 다 컴파일 에러가 아니라 런타임 nil 호출이고,
게이트는 조용했다(build 콘솔에 `LIA-1115` Info로만 남아 있었다).

| 위치 | 증상 |
|---|---|
| `ExpeditionReplayCuePresenterLogic:ApplyDeathCue` → `self:ClearHitPresentationTimer` | **모든 사망 cue에서 `[LEA-2011] AttemptToCall`.** Play 실측으로 확인 |
| 동 `CompleteCombatReplay` → `self:ClearAllHitPresentationTimers` | 결산 시 동일 |
| `ExpeditionPresentationUILogic:ApplyHitReaction` → `_ExpeditionReplayCuePresenterLogic:ApplyHitReaction` | 그 클래스에 그 메서드는 **애초에 없었다**(소유자는 Hit 프리젠터) |

전부 실소유자 호출로 교체했다. 재발 방지로 같은 형태(같은 파일 안 `self:` 호출 대상 부재)를 전수
검사했고 남은 것은 `extends` 부모 메서드 호출뿐이다 — **이 검사를 게이트로 배선하는 것은 아직 안 했다.**

### (c) `audit_avatar_motion_contract.cjs` 갱신 (표현 변경 동반)

이 게이트는 **옛 필드 이름을 핀으로 박고 있었다**(`unitAppearanceReady`, `UnitAppearanceReady = {}` ×2).
계약(코스튬 Apply 전 재생 금지 / release 시 readiness 해제)은 그대로 두고 판정 대상만
`IsAppearanceReady` · `UnitRecords` · `context.units =` · `ClearAppearanceReady`로 옮겼다.
facade와 캐시 context가 한 레코드 맵을 공유하므로 `= {}` 두 번이 `ClearAppearanceReady` 한 번이 된다.

### (d) 전투 리플레이 완주 — 실측했으나 "실제 런"은 아니다

계획서 완료 판정의 "Play에서 전투 리플레이 1회 완주(스폰 → 이동 → 피격/치명타 → 관통 → 사망 → 결산)"를
**실제 프리젠터 체인으로 완주**했다. 단 던전 선택 → 편성 → 수동 탐험 → MONSTER 노드를 사람이 몰아
도달한 것이 **아니라**, Play 중 client 컨텍스트에서 cue를 순서대로 주입했다. 실측 출력:

```text
PROBE-A   units=true shared=true                  (context.units == view.UnitRecords)
PROBE-B   afterPrepare c01Max=140 m01Max=1        (BuildPrepareReplay가 레코드에 초기 maxHp 기록)
PROBE-C   spawn c01 worldX=-360.0 pos=-3000 speed=380.0
          m01 visual=SPRITE m01Content=mon_slime m01Max=90
PROBE-D   move target=39.0 arriveTick=6 motion=WALK
PROBE-E   interp worldX=-293.5
PROBE-F   attack motion=ATTACK count=1
          DE-SHAKE PLAYED key=HIT_CRITICAL intensity=0.35   (치명타 경로)
PROBE-DEATH dead=true motion=DEAD hitTimers=true            (사망 + 히트 타이머 정리)
DE-PRESENTATION REPLAY_VISUAL_COMPLETE winner=PARTY tick=12
PROBE-COMPLETE complete=true status=승리! 리플레이 완료 · tick 12 c01Motion=IDLE m01Dead=true
```

경유한 실제 메서드: `BuildPrepareReplay` → `ApplySpawnCue`(파티/몬스터) → `ApplyMoveGoalCue` →
`UpdateMotionInterpolation` → `BuildApplyAttackCue` → `BuildApplyProjectileCue` → `ApplyPierceCue` →
`ApplyDamageCue`(critical) → `ApplyHitReaction` → `ApplyDeathCue` → `CompleteCombatReplay` →
`SyncReplayContext` 왕복. 이 구간 runtime Error 0.

**남은 사실**: 서버 권위 런에서 MONSTER 노드까지 몰아 같은 경로를 타는 검증은 여전히 안 했다.
위 주입은 프리젠테이션 계층 전체를 실제로 통과하지만 서버 cue 스트림의 순서·필드까지 증명하지는 않는다.

### (e) 게이트 baseline을 fresh worktree로 재라면 안 된다 (함정 기록)

착수 전 값을 확인하려고 `git worktree add ../DE_head_check HEAD`로 HEAD를 별도 트리에 풀어 게이트를
돌렸더니 **failures 195**가 나왔다. 차분해 보니 `MASTER_SCHEMA_HASH:schemas/openapi.yaml` ·
`UI_QA_AUDIT_FAILED` · `LOCALIZATION_AUDIT_FAILED` · `PRIORITY1/2_ADOPTION_AUDIT_FAILED` 5건이
worktree에서만 실패한다(작업 트리 환경 의존). **기준선 비교는 같은 트리에서 커밋을 옮겨 재실행한다.**

### 10.16 세션 5가 수정한 파일

| 파일 | 성격 |
|---|---|
| `RootDesk/MyDesk/Replay/ExpeditionReplayUnitStateLogic.mlua` (+`.codeblock`) | 신규 — `context.units` 레코드 소유자 |
| `tools/msw/class_roles.csv` | 위 클래스 PRESENTATION 등록 (440행) |
| `Replay/ExpeditionReplayUnitViewLogic.mlua` | visualMode/maxHp 조회를 레코드로 |
| `Replay/Presentation/ExpeditionReplay{Cue,CueSupport,Hit,Motion,Pierce,Spawn}*.mlua` | 레코드 전환 + 사망/결산 타이머 호출 실소유자로 |
| `Expedition/Presentation/ExpeditionCombat{Intro,SessionOrchestrator}*.mlua` | 카메라·entry·release 경로 레코드 전환 |
| `Expedition/Presentation/ExpeditionPresentationSupportLogic.mlua` | 상태 테이블 11개 → `UnitRecords` |
| `Expedition/UI/ExpeditionPresentationUILogic.mlua` | 프로퍼티 11개 → `UnitRecords`, `ApplyHitReaction` 라우팅 수정 |
| `tools/msw/audit_avatar_motion_contract.cjs` | readiness 판정 대상을 새 표현으로 |
| `tools/msw/audit_self_call_resolution.cjs` (+`audit_release.cjs` 배선) | 신규 게이트 — §10.18 |
| `Docs/Operations/Private_Release_Verification.md` | `unitTargetX` 서술을 `context.units[...].targetX`로 |

### 10.17 남은 단계

| 단계 | 항목 | 비고 |
|---|---|---|
| 8 잔여 | 서버 권위 런으로 MONSTER 노드 완주 | (d) 참조. 프리젠테이션 계층은 실측 완료 |
| 10 | P3-1 로그 가드 | 미착수 |
| 11 나머지 | P3-2 일괄 조회/스냅샷 인덱싱 | 호출 규약 변경 필요(세션 3 (f) 결론) |
| 12 | P3-3 엔티티 캐시 · P3-4 타이머 원장 | **단계 8이 끝났으므로 이제 착수 가능.** 타이머 4종이 아직 context 직속 |
| 13~18 | P2-1 UIShell 분리 / P4-1 · P4-2 · P4-3 · P4-4 / P2-5 · P4-7 | 미착수 |
| 19~21 | `feature/UI&UX` 병합 → P4-6 → P2-2·P2-3·P2-4 | 미착수 |

### 10.18 신설 게이트 — `audit_self_call_resolution.cjs` ✅ (계획서에 없던 항목)

(b)의 회귀 3건이 **정적으로 잡히지 않았다는 사실 자체**가 이번 세션의 발견이다. mlua는 미해결
`self:` 호출을 `LIA-1115` Info로만 남기고(현재 build 콘솔에 606건), 실제 증상은 그 분기를 타는
순간의 `[LEA-2011]`이다. 그래서 사망 cue가 전부 깨진 채로 커밋이 두 번 지나갔다.

신규 `tools/msw/audit_self_call_resolution.cjs`는 `self:Name(...)`을 그 스크립트와 **프로젝트 측 조상
체인**에서 해결하고, `Component`/`Logic`/`EventType`의 엔진 표면만 허용목록으로 둔다. 조상 체인이
모르는 base로 끝나는 스크립트는 건너뛴다(조치 불가능한 실패를 만들지 않기 위함). 실효성은
**깨진 호출을 되돌려 넣어 실측 확인**했다 — `SELF_CALL_UNRESOLVED:클래스:멤버:파일:줄`.
`audit_release.cjs`의 `regressionScripts`에 배선했으므로 두 번째 미배선 게이트가 되지 않는다.
현재 440스크립트 전수 통과, 게이트 총량 무변화(190/33).

## 10.19 진행 현황 (2026-08-27 세션 5 후반) — 단계 12 완료 + 단계 10 첫 슬라이스

`failures` **190 / warnings 33 무변화**, `classes` 441, `class_roles.csv` 441행,
`.mlua`·`.codeblock` 441/441, `TIMER_CLEANUP` 0 유지.

### (a) 단계 12 / P3-4 — 리플레이 타이머 단일 원장 ✅

계획서가 "각각 호출해야 하고 하나를 잊으면 조용히 남는다"고 쓴 상태는 실측하니 **중복 구현까지
있었다**: `ClearProjectileTimer`가 **3개 클래스**(CuePresenter · CueSupport · Pierce)에,
`ClearAllDeathHideTimers`가 2개, hit 계열이 2개에 각각 복제돼 있었다.

신규 `ExpeditionReplayTimerLedgerLogic`(PRESENTATION, 등록)이 `context.timers`를 소유한다 —
`motion` / `deathHide` / `projectile` / `hit` 슬롯 + `CreateLedger`(스키마 선언 1곳) +
`ClearAll`(세션 정리 1회 순회) + 계열별 `ClearAll*` + `CountLive`(런타임 프로브용).
중복 본문은 전부 위임 한 줄이 됐다.

**계열별 clear를 `ClearAll`과 분리해 남긴 이유**: 리플레이 완료는 모션·투사체를 끊으면서
**사망 은닉 타이머는 살려야** 한다(안 그러면 시체가 사라지지 않는다). 종전에는 이 비대칭이
"각 호출부가 어떤 clear-all을 나열했는가"에 암묵적으로 들어 있었다.

**공개 표면**: view의 타이머 메서드 8개 → `ClearAllReplayTimers()` 1개(정리한 개수 반환).
8개 중 4개(`ClearUnitMotionTimer`/`ClearProjectileTimer`/`ClearDeathHideTimer`/
`ClearHitPresentationTimer`)는 **호출자가 아예 없었다** — §3.2가 지목한 껍데기와 같은 부류다.
`ReleaseCombatPresentation`은 1회 호출하고 `clearedTimers`·`liveTimers`를 로그에 남긴다.

실측(Play, client, 리플레이 1회):

```text
PROBE-L0 timers=true shared=true live=0
PROBE-L1 liveAfterCues=3 m01Dead=true
PROBE-L2 liveAfterComplete=1 deathHideKept=true   ← 완료 후에도 시체 정리 타이머는 생존
PROBE-L3 cleared=1 liveAfterTeardown=0 stillShared=true
```

계획서 §5.4 완료 판정의 "Play 왕복 후 잔존 타이머 0을 로그로 증명"을 이 4줄이 충족한다.

### (b) 단계 12 / P3-3 — 엔티티 캐시 ✅ (실측으로 범위가 좁아졌다)

68개 `GetEntityByPath`를 **호출 시점으로 분류**하니 계획서의 우려 대상 대부분이 이미 안전했다:

| 파일 | 건수 | 판정 |
|---|---:|---|
| `FacilityManagementUILogic` | 14 | 전부 `BindScoutRuntimeUI` 1회 바인딩 → 그대로 |
| `ExpeditionDispatchLifecycleSupportLogic` | 11 | 전부 `SupportInitializeDispatchView` 1회 → 그대로 |
| `ManualExplorationUILogic` | 6 | `CacheMapLayers` + 접근자 캐시 이미 존재 → 그대로 |
| `TutorialFlowLogic` | 6 | retry 정책(계획서 지시대로 손대지 않음) |
| `PartyStatusHudPresenterLogic` | 1 (`GetEntity`) | **실제 반복 경로** — `ApplyHp`가 경로 3개를 해석하고, 그게 리플레이 HP cue마다 돈다 |

그래서 캐시는 `PartyStatusHudPresenterLogic:GetEntity`에만 넣었다. 경로→핸들 캐시이고
**캐시 히트 시 `isvalid` 재확인**(파괴된 카드를 돌려주지 않는다), `ResetSession`에서
`ClearEntityCache`로 비운다(§9.3 구분: 일시 상태이지 구독이 아니다).

실측: `PROBE-C0 cache=0` → `ApplyHp` 1회 후 `cache=3` → 2회 더 호출해도 `cache=3`,
`sameHandle=true valid=true` → `ResetSession` 시 `ENTITY_CACHE_CLEARED entries=3`, 캐시 0.

### (c) 단계 10 / P3-1 — 첫 슬라이스 (반복 경로만) 🟡

가드를 붙인 것: `AutoExplorationSimulationLogic`의 `STEP_TIMING`(스텝마다 결합 6회) ·
`PENDING_ENCOUNTER_RESOLVED` · `ARRIVAL_WINDOW_RESOLVED` · `PARTY_DIRECTIVE`(+legacy fallback) ·
`SHARED_ROUND_STEP` → **서버측이라 `not Environment:IsPublishedPlay()`**
(`ShouldLogHotPath`는 client 전용 로직이다). `ManualExplorationMapGraphPresenterLogic`의
`NODE_INPUT_READY`(렌더마다, 인자 안에 `table.concat`) · `CAMERA_FOLLOW`(마커 이동마다) →
client이므로 핫패스 티어.

**계획서 §5.1 파일 목록 정정**: 표의 수치는 **로그 줄 수이고 반복 빈도가 아니다.**
`ManualExplorationMapGraphPresenterLogic`의 결합 로그 13개 중 반복 경로는 2개뿐이고 나머지는
팝업 승인·씬 시작처럼 이벤트당 1회다. `ManualExplorationNodeDomainLogic`의 20개는 **노드 도착당
1회**라서 핫패스가 아니라 진단이다. 세션 3이 §5.2에서 한 것과 같은 종류의 정정이다.
남은 진단 티어 일괄 부착은 다음 슬라이스로 넘긴다.

실측: 두 클래스가 Play에서 정상 로드되고 가드가 평가된다
(`server IsPublishedPlay=false` → 개발 중 진단 유지, `client ShouldLogHotPath=false` → 렌더 로그 기본 침묵).

### 10.20 남은 단계 (세션 5 종료 시점)

| 단계 | 항목 | 상태 |
|---|---|---|
| 8 잔여 | 서버 권위 런으로 MONSTER 노드 완주 | 미착수 (프리젠테이션 계층은 §10.15(d)로 실측 완료) |
| 10 잔여 | 진단 티어 로그 가드 (노드/이벤트 경로 등) | 위 (c) 정정 반영해 재산정 필요 |
| 11 잔여 | P3-2 일괄 조회/스냅샷 인덱싱 | 호출 규약 변경 필요 |
| 13 | P2-1 `Shared/UIShell` 3커밋 분리 | 미착수 |
| 14~17 | P4-1 · P4-2 · P4-3 · P4-4 | 미착수 |
| 18 | **P2-5 Tutorial 봉합 ✅** / P4-7 진단 | P2-5 완료 — §10.21. P4-7은 게이트 Gap 판정 이미 통과 |
| 19~21 | `feature/UI&UX` 병합 → P4-6 → P2-2·P2-3·P2-4 | 미착수 (19가 선행) |

## 10.21 P2-5 Tutorial 도메인 봉합 ✅ (단계 18 부분)

`TutorialFlowLogic.mlua` + `.codeblock`을 **쌍으로 `git mv`** 해 `Shared/UIShell/` →
`RootDesk/MyDesk/Tutorial/`로 옮겼다(내용 무편집). `class_roles.csv`의 owner 경로도 따라 갱신했다.
`Shared/UIShell/`에 튜토리얼 파일 0개 — §4.5 완료 판정의 배치 항목을 충족한다.

의도적으로 남긴 것 2가지:

- **역할은 여전히 UI**인데 폴더는 Tutorial이다. 역할 변경은 허용표 판정을 바꾸므로 §4.2의 별 커밋이다.
- 이 클래스의 `GetEntityByPath` 6회는 retry 정책이라 계획서 지시대로 캐시하지 않았다.

실측: Maker refresh 후 Play에서 `_TutorialFlowLogic`이 새 경로로 정상 해석(`PROBE-T1 flow=true`),
runtime Error 0, 게이트 190/33 무변화, `.mlua`/`.codeblock` 쌍 유지.

**계획서 §4.5의 나머지(12단계 중 3단계 진행 실측)는 안 했다** — 실제 튜토리얼 런이 필요하고,
그건 §10.15(d)와 같은 성격의 미완 항목이다.
