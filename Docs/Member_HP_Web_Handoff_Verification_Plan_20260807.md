# 멤버 HP·부상·은퇴 웹 인계분 검증 및 성능 최적화 계획서

- 작성일: 2026-08-07
- 대상 변경: 미커밋 작업트리 36건 (수정 33 + 신규 `ExplorationPartyHpDomainLogic.mlua`/`.codeblock` + 삭제 `Auto/Support.directory`)
- 유래: 종합모드 워크플로 `977c8cab-b06d-48b2-b290-1c44a7629875` (5단계 `final-repair`에서 영수증 복구 실패 → `attention_required`)
- 성격: **계획 전용 문서. 본 조사 중 프로젝트 코드/데이터는 한 줄도 수정하지 않았다.**
- 검증 기준선: `git show HEAD:<path>` 대조 + 실제 카탈로그 값 기반 동형 구조 실측

---

## 0. 요약 (Executive Summary)

웹 워크플로가 멤버 HP를 plan/commit 구조로 재작성한 뒤 **런타임 검증 없이 좌초**했다.
DevSpace에는 MapleStory Worlds Maker가 없으므로 **빌드·플레이 검증은 애초에 웹이 할 수 없는 일**이며,
웹 스스로 미완료로 남겼다. 따라서 이 작업의 성격은 "웹 대체 구현"이 아니라
**이미 워크트리에 존재하는 코드의 검증과 완성**이다.

동시에, 웹 변경 중 `ApplyCommand`에 도입된 트랜잭션 복사 패턴이 성능 부채를 만들었다.
다만 **이 복사는 실제 원자성 버그를 고친 것이므로 롤백해서는 안 된다.**

### 작업 우선순위 (이 순서를 지킬 것)

| 순위 | 작업 | 이유 |
|:-:|---|---|
| **W1** | 빌드·런타임 검증 (Maker MCP) | 동작 여부가 미확인. 성능보다 우선 |
| **W2** | 정적 게이트 델타 측정 | 기존 실패와 신규 회귀를 분리 |
| **W3** | `ReplaceTableContents` 중복 복사 제거 | 원자성 유지하며 비용 절반 |
| W4 | 잔여 미완료 항목 처리 | 웹이 명시한 미완료 목록 |

> ⚠️ **W1 통과 전에 W3(최적화)에 착수하지 말 것.** 동작하지 않는 코드를 최적화하는 것은 무의미하고,
> 두 변경이 섞이면 실패 원인 귀속이 불가능해진다.

### 심각도 분류

| # | 항목 | 심각도 | 판정 근거 |
|:-:|---|:-:|---|
| F1 | 빌드/런타임 **완전 미검증** | **P0** | 웹 `playtest_status`: "미실시". `.codeblock` Maker Refresh 필요 |
| F2 | `audit_release.cjs` 최종 재실행 미완료 | **P1** | 웹이 method/class 압축 후 재실행 못 함 |
| F3 | `ApplyCommand` 깊은 복사 **2회** | **P2 성능** | 실측: 96스텝당 +40.8ms (Node 기준) |
| F4 | `combat_defeat_regression.cjs` 강화 미완료 | **P2** | 웹이 미완료로 명시 |
| F5 | `Auto/Support.directory` 삭제 | **P1 확인 필요** | 의도적 삭제인지 미확인 |
| F6 | 웹 보고 누락 **13건** | **P1 확인 필요** | 웹은 20건 보고, 실제 수정은 33건 (실측) |

---

## 1. F1 — 빌드·런타임 미검증 (P0, 최우선)

### 확인된 사실

웹이 `playtest_status`에 직접 남긴 내용:

> "DevSpace 환경에서는 MapleStory Worlds Maker 실행 및 런타임 플레이 테스트를 수행할 수 없어
> 미실시했습니다."

또한 `verification` 목록에:

> "`ExplorationPartyHpDomainLogic.mlua`의 `.codeblock` pair는 Maker Refresh가 필요한 상태"

즉 **신규 `@Logic`이 아직 Maker에 등록되지 않았을 가능성이 있다.** 등록되지 않으면
`_ExplorationPartyHpDomainLogic` 참조가 전부 nil이 되며, 이는 조용히 실패하지 않고
런타임 에러로 드러난다.

### 지시 사항

`AGENTS.md`의 "인계 이후 로컬 별드·런타임 검증" 절 순서를 그대로 따른다.

```
maker_refresh_workspace → maker_logs(kind="build") → maker_play
  → maker_logs(kind="normal") → maker_stop
```

**증거 규칙:** 실제 MCP 호출 결과만 증거다. "빌드했다"는 서술은 증거가 아니다.
스크린샷은 로그 내용의 증거가 될 수 없다(축소되어 판독 불가).

### 빌드 로그 판정 기준 (중요)

`maker_logs(kind="build")`의 Error를 **절대 수치로 판정하지 말고 델타로 판정한다.**
이 프로젝트는 `LIA 1114/1115` 계열 Info 오탐이 다수 존재하며, 과거 실측에서
368로그 전량이 Info였던 사례가 있다.

```
git stash → maker_refresh_workspace → maker_logs(kind="build")로 HEAD 기준 Error 수 기록
git stash pop → maker_refresh_workspace → 재측정 → 두 수를 비교
```

- 신규 Error가 0이어야 통과다.
- 기존 Info/Warning 오탐은 "무시"가 아니라 **보고**한다.
- `git stash`는 신규 파일(`??`)을 포함하려면 `-u`가 필요하다. 신규 `.mlua`/`.codeblock`이
  있으므로 `git stash -u`를 쓰고, 복원 후 파일 36건이 그대로인지 확인한다.

### 런타임 검증 시나리오

멤버 HP·부상·은퇴가 실제로 지나가는 경로를 밟는다. 변경 파일 목록이
`Exploration/Auto`와 `Exploration/Domain`에 집중되어 있으므로 최소 다음을 덮는다.

| 시나리오 | 확인 대상 |
|---|---|
| 자동 탐험 1회 완주 | `AutoExplorationCombatLogic` / `AutoExplorationEncounterLogic` HP 실패 전파 |
| 수동 탐험 WAIT / REST | HP 실패 전파 경로 |
| 전투 패배 → 결산 | v1/v2 defeat 사전 계획 + idempotency ledger |
| 라이벌 전투 | 복사본 transaction 전환분, RunBattle 재시도 비중복 |
| 부상 요약 UI | 신규 키 `ui.manual.164` / `ui.manual.165` 표시 |

### UI 화면 진입 규칙 (필수)

부상 요약 확인 시 **뷰 로직의 `Open()`을 직접 호출하지 말 것.**
`AGENTS.md`의 Navigate 규정을 그대로 따른다.

```lua
_UIScreenStateLogic:Navigate("OPEN_MANAGEMENT", "")
log("CHK layer=" .. tostring(_UIScreenStateLogic.CurrentLayer)
 .. " screen=" .. tostring(_UIScreenStateLogic.CurrentScreen))
```

기대 소유권이 안 나오면 **그 뒤 모든 관찰은 무효**다. 진입 실패로 보고하고 계속 진행하지 않는다.

---

## 2. F2 — 정적 게이트 델타 측정 (P1)

### 확인된 사실 (오판 방지용)

**`node tools/msw/audit_release.cjs`는 작업 트리가 clean인 HEAD에서 이미 exit=1로 실패한다.**
과거 실측에서 확인된 실패 축: `COMBAT_REGRESSION_FAILED`, `UI_QA_AUDIT_FAILED`,
`LOCALIZATION_AUDIT_FAILED`.

웹도 같은 상황을 보고했다:

> "`audit_localization.cjs`: 신규 `ui.manual.164/165` 키 누락은 없었으나 **기존** UI binding/path
> 문제들로 전체 FAIL"

### 지시 사항

**게이트 실패를 이번 변경의 회귀로 오판하지 말 것.** 반드시 baseline과 대조한다.

1. `git stash -u` → `node tools/msw/audit_release.cjs` → 실패 항목 목록 기록
2. `git stash pop` → 동일 실행 → 실패 항목 목록 기록
3. **두 목록의 차집합**만이 이번 변경이 만든 회귀다

신규 실패가 있으면 고친다. 기존 실패를 조용히 상속하지도, 자기 회귀로 과대 보고하지도 않는다.

### 웹이 남긴 통과 기록 (재확인 대상)

| 항목 | 웹 보고 | 재확인 필요 |
|---|---|---|
| `combat_defeat_regression.cjs` | PASS | ✅ 재실행 |
| hot-path catalog lookup | 36 (기준 36) | ✅ 재측정 |
| tuning number candidates | 143 (기준 143) | ✅ 재측정 |
| method/class budget | 압축 후 미재실행 | ✅ **필수 재실행** |

마지막 항목은 웹이 "압축을 적용했지만 시간 제한 때문에 최종 재실행하지 못함"이라 명시했다.
**압축이 실제로 기준을 충족했는지 아무도 확인하지 않았다.**

---

## 3. F3 — `ApplyCommand` 깊은 복사 2회 (P2 성능)

### 조사 결과 (실측)

이 항목은 **롤백 대상이 아니다.** 오판을 막기 위해 근거를 전부 남긴다.

#### 무엇이 바뀌었나

```lua
-- HEAD (git show HEAD:...ManualExplorationCommandDomainLogic.mlua:198)
local run = runIn                                    -- 복사 없음

-- 웹 변경 후 (:207)
local run = _AsyncSnapshotLogic:CopyValue(runIn)     -- 재귀 깊은 복사
```

`_AsyncSnapshotLogic:CopyValue` → `_MasterDataValueLogic:CopyValue`는 재귀 깊은 복사가 맞다
(`Shared/Common/MasterDataValueLogic.mlua:4`).

#### 복사는 1회가 아니라 2회다

`ReplaceTableContents`는 **HEAD에 존재하지 않는 웹 신규 메서드**이며, 커밋 시 다시 복사한다
(`:352`):

```lua
method void ReplaceTableContents(table target, table source)
    local keys = {}
    for key, _ in pairs(target) do table.insert(keys, key) end
    for _, key in ipairs(keys) do target[key] = nil end
    for key, value in pairs(source) do target[key] = _AsyncSnapshotLogic:CopyValue(value) end
end
```

따라서 `ApplyCommand` 1회당 깊은 복사 **2회**다.

#### 실측 규모

실제 카탈로그 값으로 동형 구조를 만들어 측정했다.

| 파라미터 | 값 | 출처 |
|---|:-:|---|
| 그래프 노드 | 59 | `DUNGEON_GRAPH_NODE_COUNT_UPPER` |
| 파티 | 8 | `MANUAL_PARTY_COUNT_MAX` |
| 결정 트레이스 | 256행 | `MANUAL_DECISION_TRACE_MAX_ROWS` |
| 시뮬레이션 스텝 | 96 | `AUTO_MAX_STEPS` |

| 측정 | 결과 |
|---|---|
| run 테이블 노드 수 | **3,826개** |
| HEAD 96스텝 | 0.011 ms |
| 웹 변경 후 96스텝 | **40.8 ms** |

**해석 주의:** Node 기준 측정이므로 **상대 비용만** 유효하다. mlua 절대 시간은 다르며 더 느릴 것이다.
배율은 수천 배지만 **절대값은 시뮬레이션 1회당 약 41ms**이고, 이는 서버에서 1회 도는 작업이다.
"체감 100배 저하"는 근거가 없다. 실제 체감 문제가 보고된 바 없으므로 **P2다.**

### 왜 롤백하면 안 되나

웹이 남긴 주석이 의도를 밝힌다 (`:208`):

> `-- Validates and applies one command on a copy so any failure leaves the source aggregate untouched.`

실패 경로가 실제로 원본을 반환한다 (`:236`):

```lua
if not themeResult.ok then return self:Failure(themeResult.code, runIn) end
```

**HEAD에서는 `run == runIn`이므로 실패해도 중간까지 변경된 상태가 그대로 남았다.**
이는 진짜 원자성 버그였고 웹이 고친 것이다. 롤백하면 성능은 회복되지만 **버그가 되살아난다.**

### 지시 사항 (W1 통과 후에만)

롤백이 아니라 **중복 제거**를 적용한다. `run`은 이 함수만 소유한 사설 복사본이므로,
커밋 시 참조를 그대로 옮겨도 외부 별칭이 생기지 않는다.

```lua
-- ReplaceTableContents 마지막 줄
for key, value in pairs(source) do target[key] = value end   -- CopyValue 제거
```

- 비용이 **절반**이 된다.
- 원자성은 **그대로 유지**된다 (진입 시 복사가 방어선이다).

**단, 착수 전 다음을 직접 확인할 것:**

1. `source`(= `run`)가 이 함수 밖에서 별칭으로 보관되는 경로가 없는지 — `ApplyCommand` 안에서
   `run`을 다른 컬렉션에 `table.insert`하거나 필드에 대입하는 곳이 없는지 확인한다.
2. 반환값 `run = runIn`을 받은 호출자가 `runIn`을 변형하며 원본 `source`를 재사용하지 않는지 확인한다.

이 확인 없이 적용하면 얕은 별칭 공유 버그가 생긴다. **확인 못 했으면 적용하지 말고 보고할 것.**

### 하지 말 것

- ❌ `local run = runIn`으로 롤백 (원자성 버그 부활)
- ❌ 추측 기반 추가 최적화 (프로파일링 없이 `CopyJsonSafe` 대체 등)
- ❌ `AUTO_MAX_STEPS` 등 카탈로그 값 하향으로 회피 (게임 규칙 변경)

---

## 4. F4 — 잔여 미완료 항목 (P2)

웹이 `verification`에 명시한 미완료:

1. `combat_defeat_regression.cjs`를 실제 소스 계약 중심으로 강화
2. 최종 `audit_release.cjs`, `combat_regression.cjs`, `git diff --check`, `git status` 재검증

2번은 F2에서 다룬다. 1번은 **W1·W2가 끝난 뒤** 별도로 판단한다.
회귀 스크립트 강화는 기능 변경이 아니므로 급하지 않으며, 서둘러 손대면 F2의 델타 측정을 오염시킨다.

---

## 5. F5 — `Auto/Support.directory` 삭제 (P1 확인 필요)

> 아래 F6과 함께 읽을 것. 두 항목 모두 "웹이 보고하지 않은 변경"이다.

`git status`에 `D RootDesk/MyDesk/Exploration/Auto/Support.directory`가 있다.
`.directory` 파일은 Maker 워크스페이스 구조에 관여하므로 **의도적 삭제인지 확인이 필요하다.**

- 웹의 `changed_files` 20개 목록에 이 파일은 **없다.** 즉 웹이 보고하지 않은 변경이다.
- `platform.md`의 `.directory` 규정을 확인하고, 삭제가 부작용이라면 복원한다.
- 판단이 서지 않으면 **복원하지 말고 보고할 것** (임의 복원이 더 큰 손상을 만들 수 있다).

---

## 5.1 F6 — 웹 보고 누락 13건 (P1 확인 필요)

### 확인된 사실 (실측 — git status 기준)

웹의 `changed_files`는 **20건**이지만, 실제 수정된 파일은 **33건**이다
(신궜 2 · 삭제 1 제외). 웹이 자기 변경을 전부 보고하지 않았다.

이는 웹이 34분 타임아웃으로 요약을 서둘러 마무리한 결과로 보이지만, **결과적으로
"설명된 범위"와 "실제 범위"가 어긋난다.** 웹의 요약만 읽고 범위를 판단하면 검증에
구뱍이 생긴다.

### 지시 사항

**웹 보고서가 아니라 `git status`를 진상으로 삼는다.**

1. `git status --porcelain`으로 실제 변경 36건 전수를 목록화한다.
2. 웹 미보고 13건에 대해 `git diff <path>`로 **무엇이 바띀는지 직접 확인**한다.
3. 변경 이유가 설명되지 않는 파일이 있으면 **지우지 말고 보고**한다.
   임의 되돌림은 유뢰 있는 수정을 날릴 수 있다.
4. §1 런타임 시나리오는 웹 보고 20건이 아니라 **실제 33건이 닷는 경로** 기준으로 다시 잡는다.

## 6. 완료 기준 (Definition of Done)

전부 **실제 도구 호출 결과**로 증명한다. 서술은 증거가 아니다.

- [ ] `maker_logs(kind="build")` 신규 Error **0건** (baseline 델타로 판정)
- [ ] `maker_play` 후 `maker_logs(kind="normal")`에 귀속 가능한 런타임 에러 **없음**
- [ ] 5개 런타임 시나리오 전부 통과 (§1)
- [ ] `audit_release.cjs` 신규 실패 항목 **0건** (baseline 델타로 판정)
- [ ] method/class budget 재실행 통과 확인 (웹 미확인분)
- [ ] F5 판정 완료 (복원 또는 의도 확인)
- [ ] F6 웹 미보고 13건 `git diff` 확인 완료
- [ ] (선택) F3 중복 복사 제거 + 별칭 안전성 2항목 확인

## 7. 실패 시 절차

- 오류가 나오면 로컬에서 고치고 **`maker_refresh_workspace`부터 전진을 다시 돌린다.**
- 웹 워크플로로 되돌리지 않는다. `local_fallback_allowed=false`는 "웹 워크플로 재개 금지"를
  뜻하며, 이 문서의 작업은 워크트리에 이미 존재하는 코드의 검증이므로 로컬 소유가 맞다.
- 오류가 남은 상태로 완료를 보고하지 않는다.

## 8. 참고: 좌초 경위 (재발 방지용, 작업 대상 아님)

이 워크플로가 좌초한 원인은 코드 결함이 아니라 전송 계층 결함이다.
5단계 본 세션(34분)이 시간 압박에 계약 대신 자기 요약 JSON을 반환했고,
6번째 복구 세션이 그 JSON을 `output_text`에 넣을 때 인용부호와
`C:\DungeonExplorers`의 `\D`를 이스케이프하지 않아 파싱 불가가 되었다.

**해당 결함은 플러그인 측에서 이미 수정되었다** (복구기 완화 + 미션 계약에 BUDGET/ESCAPING 규칙
추가 + 좌초 출력 보존). 이 문서의 작업자가 다룰 항목은 아니다.
