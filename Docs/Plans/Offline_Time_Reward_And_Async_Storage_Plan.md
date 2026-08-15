# 오프라인 시간 보상 · SetAsync/GetAsync 도입 계획서

작성일: 2026-08-15
대상 범위: **스카우트(SCOUT)** / **회복(HEAL_LIGHT, HEAL_HEAVY)** 두 잡만. 원정 진행은 범위 밖(사용자 확정).
참조 패키지: `C:\ref2\RootDesk` (가챠+웨이브 디펜스 샘플) 의 `TimeRewardLogic`

> 이 문서는 **계획서이며, 코드는 아직 변경하지 않았다.**
> 실행 착수 전 `AGENTS.md`의 Foundation(스킬 2 + 레퍼런스 4) 로딩과 `## 0. Plan` 절차를 밟아야 한다.

---

## 1. 결론 요약 (먼저 읽을 것)

**샘플의 `TimeRewardLogic`을 이식할 필요가 없다. 우리는 이미 오프라인 진행이 동작하는 구조다.**

조사 결과 스카우트/회복은 **경과시간 누적형이 아니라 절대시각 만료형**으로 이미 구현되어 있다:

- `FacilityJobDomainLogic:StartJob` — `completeAtUtcMs = nowUtcMs + rule.durationMs` 로 **완료 시각을 확정 저장**
- `FacilityJobDomainLogic:RefreshJob` — `nowUtcMs >= job.completeAtUtcMs` 이면 `RUNNING → READY`
- `ClaimJob` 은 진입 즉시 `RefreshJob` 을 호출

즉 접속을 끊어도 `completeAtUtcMs` 는 스토리지에 남아 있고, 재접속 후 아무 때나 `RefreshJob`/`ClaimJob`이 돌면 완료로 전이된다. **오프라인 동안의 시간은 이미 인정되고 있다.**

샘플 방식(마지막 접속 시각 저장 → 차분 → 재화 지급)은 "10초당 토큰 1개" 같은 **누적 재화형**에 맞는 설계이고, 우리의 **단건 잡 만료형**과는 모델이 다르다. 이식하면 두 개의 시간 권威가 공존하게 되어 오히려 위험하다.

따라서 이 계획서의 실제 과제는 "오프라인 보상 신규 구축"이 아니라 **아래 3개의 구멍 메우기**다.

---

## 2. 심층 분석 — 확인된 사실

### 2.1 시간 소스는 이미 통일되어 있다

- 서버 권위 시각은 `DateTime.UtcNow.Elapsed` (ms). `os.time()` 사용처는 **0건**.
- 샘플은 `os.time()`(초)를 쓴다. **채택하지 말 것** — 단위(초 vs ms)와 소스가 갈라진다.
- `nowUtcMs` 를 파라미터로 주입받는 계약이 도메인 전반에 이미 정착(`Alliance`, `Champions`, `Facility`, `Exploration`).
  → 테스트 가능성이 확보된 좋은 설계다. 신규 코드도 이 규약을 따른다.

### 2.2 스카우트 — 오프라인 진행 O, 그러나 **알림이 없다**

| 항목 | 상태 |
|---|---|
| 오프라인 중 시간 경과 인정 | ✅ `completeAtUtcMs` 절대시각 |
| 완료 판정 | ✅ `RefreshJob` |
| 수령 | ✅ `ClaimJob` → `ClaimJob_HandleScout` → `BuildScoutCharacter` |
| 결과의 결정론성 | ✅ `seed = LegacyFacilityJobSeedV1(nowUtcMs, nextSequence)` — **시작 시점에 고정**. 언제 수령해도 같은 캐릭터가 나온다. 매우 좋음 |
| **재접속 시 "완료됨" 통지** | ❌ **없음** |

**구멍 1**: `RefreshJob`은 **호출되어야만** 동작한다. 호출처는 `ClaimJob` 내부 단 한 곳(`FacilityJobDomainLogic.mlua:331`)뿐이다.
로그인 시 전체 잡을 훑는 경로가 없다. 따라서 플레이어가 **시설 UI를 직접 열기 전까지는** 스카우트가 끝난 사실을 알 수 없다.

`FacilityManagementUILogic:350`의 `ScoutClockTimerId` 타이머는 **UI가 열려 있을 때만**(`self.ScreenRoot.Enable and self.OpenMode == "SCOUT"`) 카운트다운을 갱신한다. 로비/홈에서는 아무 표시도 없다.

### 2.3 회복 — **여기가 진짜 결함이다**

`healCompleteAtUtcMs` 필드는 캐릭터 스키마에 존재하고 `CharacterDataComponent:55`에서 정수 검증까지 한다. 그런데:

- 부상 부여: `SettlementRewardSupportLogic:150` / `:227` → `{ severity = "LIGHT", healCompleteAtUtcMs = 0 }`
- 부상 부여: `ExplorationCombatDefeatDomainLogic:284` / `:397` → 마찬가지
- **`healCompleteAtUtcMs` 에 0이 아닌 값을 쓰는 코드가 전 프로젝트에 없다.** (grep 결과 대입은 전부 `= 0`)
- 회복 해제: `FacilityJobDomainLogic:350` (`ClaimJob`의 HEAL 분기) 와 `SkillEquipmentApplicationLogic:265` 에서 `{ severity = "NONE", healCompleteAtUtcMs = 0 }` 로 초기화

**구멍 2**: 즉 **부상은 시간이 흘러도 저절로 낫지 않는다.** 오직 시설에서 HEAL 잡을 걸고 자원을 써서 수령해야만 낫는다.
`healCompleteAtUtcMs` 는 **선언만 되고 한 번도 사용되지 않는 죽은 필드**다.

이건 사용자가 말한 "오프라인 시간에 쓰일 건 스카우트랑 회복" 요구와 직접 충돌한다. 회복을 오프라인 시간에 태우려면 **필드를 실제로 채우는 설계 결정이 선행**되어야 한다. (§4.2에서 선택지 제시)

### 2.4 저장 계층은 이미 매우 성숙하다

`PlayerSaveCoordinatorComponent` 기준:

- `SaveAtomicAndWait` → `TransactSetAndWait` (원자성 필요 시)
- `SaveDirtyAndWait` → `BatchSetAndWait` (더티 키만 배치)
- 부가 장치: 바이트 예산(`BuildByteReport`, 초과 시 저장 거부), 세대 스냅샷(`SnapshotGenerations`/`AcknowledgeSaved`), 오토세이브 1콜 예산(`ReportAutosaveWriteBudget`)
- 로그인 부트스트랩: `PersistenceBootstrapWriteBatchLogic` — `BatchGetAndWait`, 레거시 키 폴백까지 처리

`SetAsync`/`GetAsync` 사용처는 **0건**.

---

## 3. `SetAsync` / `GetAsync` 판정 — **도입하지 않음 (Rejected)**

샘플이 쓰는 비동기 콜백 API를 우리 저장 경로에 도입하는 것은 **명확히 손해**다.

| 근거 | 설명 |
|---|---|
| 원자성 상실 | `TransactSetAndWait`는 여러 키를 한 트랜잭션으로 묶는다. `SetAsync`는 키 단위 개별 호출이라 **부분 저장**이 발생한다. 캐릭터/자원/잡 상태가 찢어지면 복구 불가능한 상태가 만들어진다. |
| 순서 보장 상실 | 콜백 완료 순서가 호출 순서와 다를 수 있다. 세대 추적(`SnapshotGenerations`) 전제가 깨진다. |
| 쓰기 예산 계측 붕괴 | `ReportAutosaveWriteBudget`은 동기 호출 수를 세어 예산을 강제한다. 비동기는 호출 시점과 완료 시점이 달라 계측이 무의미해진다. |
| 실패 처리 후퇴 | 현재는 반환 `code`로 즉시 판정하고 `log_error` + `false` 반환. 콜백 방식은 호출부가 이미 진행된 뒤 실패를 알게 되어 롤백 지점이 사라진다. |
| 샘플 자체가 반례 | `TimeRewardLogic:LoadLastLoginTime`은 `GetAsync` 콜백 안에서 곧바로 `SaveCurrentTime`을 호출한다. 지급 성공 여부와 무관하게 시각이 갱신되어 **보상 유실 가능**. 비동기 오용의 전형이다. |

**결론**: 기록만 남기고 채택하지 않는다.

**단, 좁은 예외 후보 1건**: 순수 텔레메트리/로그성 쓰기(플레이 통계 등)처럼 **유실돼도 게임 상태에 영향이 없는 값**에 한해서는 `SetAsync`가 적합할 수 있다. 현재 그런 경로가 없으므로 이번 범위에서는 다루지 않는다.

---

## 4. 도입 방향

### 4.1 [P1] 로그인 시 잡 일괄 새로고침 (스카우트·회복 공통)

**문제**: `RefreshJob`이 `ClaimJob`에서만 호출된다.

**방향**: 서버에서 로그인 직후(스토리지 로드 완료 후) 시설 상태의 전체 잡을 1회 순회하여 `RUNNING` 중 만료된 것을 `READY`로 전이시키는 `RefreshAllJobs(state, nowUtcMs)` 를 `FacilityJobDomainLogic`에 신설.

- `ExplorationState`의 `PendingJobComponent:547`에 이미 유사한 전체 순회 전이 패턴(`if key ~= "schemaVersion" and job.state == "RUNNING" and nowUtcMs >= job.completeAtUtcMs`)이 있다. **이 패턴을 그대로 따른다.**
- 상태가 바뀐 경우에만 더티 마킹 → `SaveDirtySerialized` 에 편승. 별도 저장 호출을 추가하지 않는다(쓰기 예산 보호).
- 로그: `DE-FACILITY JOBS_REFRESHED_ON_LOGIN running=N ready=M`

**부작용 없음** — 상태 전이 규칙 자체는 기존 `RefreshJob`과 동일하고, 시드는 시작 시점에 고정되어 있으므로 결과가 달라지지 않는다.

### 4.2 [P1] 회복의 시간 기반화 — **설계 결정 필요**

`healCompleteAtUtcMs`가 죽은 필드인 문제를 푸는 방식은 두 갈래다. **사용자 확인 필요.**

**선택지 A — 자연 회복 도입 (필드를 살린다)**
부상 부여 시점에 `healCompleteAtUtcMs = nowUtcMs + <중증도별 자연회복 ms>` 를 기록. 시간이 지나면 시설 잡 없이도 자동으로 `NONE`이 된다. 시설 HEAL 잡은 **단축 수단**으로 재정의.
- 오프라인 시간이 회복에 실제로 쓰인다 (사용자 요구에 정확히 부합)
- 부여 지점 4곳(`SettlementRewardSupportLogic` ×2, `ExplorationCombatDefeatDomainLogic` ×2) 수정
- 판정 지점 신설 필요: 캐릭터 조회 시 만료 검사
- 자연회복 시간은 **반드시 데이터셋으로**. 샘플처럼 코드 하드코딩 금지

**선택지 B — 현행 유지 + 필드 제거**
회복은 자원을 쓰는 시설 잡으로만. `healCompleteAtUtcMs`는 미사용 필드이므로 스키마에서 제거하여 혼선 제거.
- 경제 밸런스 영향 없음
- 단, "회복을 오프라인 시간에 쓰겠다"는 요구는 **HEAL 잡의 `completeAtUtcMs`로 이미 충족**된다는 해석 (잡을 걸어두고 나가면 오프라인 동안 진행됨)

> **권고: B를 기본으로 하되, "부상 페널티가 너무 가혹한가"가 밸런스 이슈로 확인되면 A로 전환.**
> 이유: A는 자원 소모형 회복의 가치를 떨어뜨려 경제 설계에 파급이 크다. 죽은 필드 제거(B)가 리스크가 낮다.

### 4.3 [P2] 재접속 완료 통지 (UX)

`RefreshAllJobs` 결과로 새로 `READY`가 된 잡이 있으면 홈 진입 시 배지/토스트로 알린다.

- 토스트는 기존 `ToastPresenterLogic` / `MaplestoryToast` 재사용. 신규 토스트 만들지 말 것.
- 문구는 **`LocaleData.localedataset` 경유 필수** (`PresentationCopyCatalogLogic:Text(...)`). 샘플처럼 `_LocalizationService:GetText` 직접 호출도 우리 프로젝트에는 `PresentationCopyCatalogLogic` 래퍼가 있으므로 그쪽을 쓴다.
- UI 진입은 반드시 `_UIScreenStateLogic:Navigate(...)` 경로 (AGENTS.md 규정).

### 4.4 [P3] 폴링 확대 금지

`tools/msw/polling_allowlist.csv`에 폴링 허용은 `AutoExplorationUILogic:Poll`, `ManualExplorationUILogic:Poll` **2건뿐**이다.
시설/스카우트 카운트다운을 위해 새 폴링을 추가하지 말 것. `FacilityManagementUILogic`의 기존 `ScoutClockTimerId`는 UI 오픈 중에만 도는 국소 타이머이므로 그대로 둔다.

---

## 5. 작업 순서 (착수 시)

1. Foundation 로딩 (`msw-general`, `msw-ui-system` + 레퍼런스 4종) — 규약상 필수
2. §4.2 선택지 A/B **사용자 확정**
3. `TodoWrite`로 분해
4. `RefreshAllJobs` 구현 + 로그인 훅 연결 (§4.1)
5. §4.2 확정안 반영
6. 통지 UX (§4.3)
7. **Verify**: `msw-scripting` 로드 → `references/verify-checklist.md` 준수.
   런타임 검증은 `maker_refresh_workspace` → `maker_logs(kind="build")` → `maker_play` → `maker_logs(kind="normal")` → `maker_stop`.
   UI 확인은 `Navigate` 경로 + `CHK layer=/screen=` 로그로 소유권 증명 (R1·R2). 스크린샷으로 내용 판정 금지 (R3).

---

## 6. 채택하지 않는 것 (샘플 대비 명시)

| 샘플 요소 | 판정 | 사유 |
|---|---|---|
| `os.time()` | ⛔ | `DateTime.UtcNow.Elapsed`(ms)로 이미 통일. 단위·소스 분열 방지 |
| `SetAsync`/`GetAsync` | ⛔ | §3. 원자성·순서·예산계측·실패처리 전부 후퇴 |
| `LastLoginTime` 키 저장 | ⛔ | 잡별 `completeAtUtcMs`가 이미 권위. 두 번째 시간 권위 도입은 위험 |
| 보상 상한 하드코딩 (`>= 10 → 10`) | ⛔ | 밸런스 값은 데이터셋 |
| 계산 함수 내 상태 확정 (`CalculateTimeReward`가 `offlineRewardComplete = true`) | ⛔ | 계산과 커밋 분리 원칙 위반 |
| `@Sync` 프로퍼티로 보상 전달 | ⛔ | 우리는 `@Sync` 0건. 기존 요청/응답 경로 유지 |
| 절대시각 만료 모델 자체 | ✅ 이미 보유 | 샘플보다 우리 쪽이 우수 |
