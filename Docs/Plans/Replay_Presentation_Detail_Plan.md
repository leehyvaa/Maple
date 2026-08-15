# 리플레이 연출 디테일 2건 — 점검 결과 및 도입 계획서

작성일: 2026-08-16
대상: ① 공격 중 피격 모션 보호 ② 타격 타이밍(`AttackPick`) 데이터화
참조 패키지: `C:\ref2\RootDesk` (덱빌딩 + 유닛 오토배틀 샘플) — `CustomState`, `AnimationController`, `UnitComponent`

> 코드는 아직 변경하지 않았다. 착수 전 `AGENTS.md` Foundation(스킬 2 + 레퍼런스 4) 로딩과 `## 0. Plan` 절차 필수.

---

## 0. 점검 결론 요약

| 항목 | 점검 결과 | 조치 |
|---|---|---|
| ① 공격 중 피격 모션 보호 | ✅ **이미 구현되어 있음. 샘플보다 우수.** | **작업 없음(No-Op)** |
| ② 타격 타이밍 데이터화 | ⚠️ 부분 존재 — 큐에 `windupTicks`가 있으나 **연출 타격 순간과 분리돼 있지 않음** | 조건부 도입 (§3) |

**①은 도입 대상이 아니다.** 지난 턴에 "점검이 필요한 후보"로 제시했고, 점검 결과 이미 있었다. 아래 §2에 근거를 남긴다.

---

## 1. 점검 방법

`Grep`으로 `unitMotionStates[` 전체 사용처 11건을 특정한 뒤, 상태를 쓰는 4개 지점을 전문 정독:

- `ExpeditionReplayCueSupportLogic:105` — `ATTACK` 진입
- `ExpeditionReplayCuePresenterLogic:461~502` — `ApplyHitReaction` (피격)
- `ExpeditionReplayCuePresenterLogic:511` — `DEAD` 진입
- `ExpeditionReplayMotionPresenterLogic:232, 347, 366` — 보간/WALK/IDLE

---

## 2. ① 공격 중 피격 모션 보호 — **이미 구현됨 (작업 없음)**

### 2.1 우리 구현

`ExpeditionReplayCuePresenterLogic:ApplyHitReaction` (461행~), 주석부터 의도가 명시돼 있다:

```lua
-- Plays a local reaction while preserving attack and death state.
local previousState = context.unitMotionStates[targetId]
if previousState == "ATTACK" or previousState == "DEAD" then
    ...log(... "animation=preserved")
    return
end
```

샘플의 `CustomState:ChangeState`와 **동일한 판단**이다:

```lua
if self.currentState == "ATTACK" and stateName == "ONHIT" then
    return
end
```

### 2.2 우리 쪽이 더 나은 점 4가지

샘플에 없는 방어가 우리에겐 있다.

| # | 우리 구현 | 샘플 |
|---|---|---|
| 1 | `DEAD`도 함께 보호 (`previousState == "DEAD"`) | `DEAD` 보호 없음 — 죽는 모션 중 피격되면 씹힘 |
| 2 | **복원 시 원래 상태로 되돌림** — `previousState == "WALK"`면 `PlayWalkMotion`, 아니면 `PlayIdleMotion` | 무조건 `IDLE` 복귀 |
| 3 | **리플레이 세대 검증** — `IsReplayGenerationCurrent(context, replayGeneration)`로 이전 리플레이의 지연 타이머가 새 리플레이를 오염시키는 것을 차단 | 개념 자체가 없음 |
| 4 | **상태 변경 감지** — 복원 직전 `unitMotionStates[targetId] == previousState`를 재확인해, 대기 중 다른 큐가 상태를 바꿨으면 복원을 포기 | 없음 |

3·4번은 리플레이 재생/배속/교체가 있는 우리 구조에서 필수적인 방어이며, 실시간 단발 전투인 샘플에는 필요조차 없던 것이다.

### 2.3 추가로 확인된 인접 보호

`ExpeditionReplayMotionPresenterLogic:UpdateMotionInterpolation` (232행)도 같은 원칙을 지킨다:

```lua
if targetX ~= nil and isvalid(entity) and state ~= "ATTACK" and state ~= "DEAD" then
```

공격/사망 중에는 **위치 보간 자체를 중단**한다. 공격 모션 도중 유닛이 미끄러지는 현상을 막는다. 샘플에는 없는 처리다.

### 2.4 결론

**변경하지 않는다.** 샘플에서 배울 것이 없는 영역으로 확정한다.
이 절은 "이미 되어 있음"을 기록으로 남겨, 다음에 같은 샘플을 볼 때 재조사하지 않도록 하는 것이 목적이다.

---

## 3. ② 타격 타이밍 데이터화 — 조건부 도입

### 3.1 현재 상태 (점검 결과)

`ExpeditionReplayCueSupportLogic:95~101`에 이미 타이밍 개념이 있다:

```lua
local windupTicks = cue.windupTicks or ...
local recoveryTicks = cue.recoveryTicks or 1
local stepMs = cue.stepMs or (self:Rule("REPLAY_TICK_SECONDS") * 1000)
local windupSeconds = windupTicks * stepMs / 1000
local recoverySeconds = recoveryTicks * stepMs / 1000
local attackReturnSeconds = windupSeconds + recoverySeconds
```

**즉 `windup`(준비) / `recovery`(후딜) 는 이미 서버 큐가 실어 보낸다.** 샘플보다 앞서 있다.

그런데 `attackReturnSeconds`는 **오직 IDLE 복귀 시각**으로만 쓰인다:

```lua
context.unitMotionTimerIds[unitId] = _TimerService:SetTimerOnce(function()
    ... PlayIdleMotion(context, unitId)
end, attackReturnSeconds)
```

### 3.2 무엇이 빠져 있나

**"모션의 어느 순간에 맞은 느낌을 주는가"가 없다.**

- 피격 반응(`ApplyHitReaction`)은 **데미지 큐가 도착하는 즉시** 재생된다.
- 공격 모션의 타격 프레임과 정렬돼 있지 않다.
- 무기/유닛별로 다르게 줄 수단이 없다. 대검은 늦게, 단검은 빠르게 — 현재는 전부 동일.

샘플의 `AttackPick`은 정확히 이 값이다. `UnitRenderData` CSV에 유닛별로 들어 있고, `AnimationController.hitTiming`으로 로드되어 `hitTimer >= hitTiming`일 때 데미지를 전달한다.

### 3.3 도입 시 절대 원칙 — **연출 전용, 판정 불가침**

> ⛔ 샘플처럼 **데미지 판정 자체를 타이밍에 태우면 안 된다.**

샘플은 클라이언트가 `self.targetUnit:OnDamage(self.power)`로 직접 데미지를 준다. 우리는 서버 헤드리스 시뮬(`HeadlessCombatDamageResolutionLogic`)이 결과를 확정하고 클라는 재생만 한다. 이 경계는 우리 아키텍처의 핵심 자산이다.

따라서 도입 범위는 **"데미지 숫자/피격 모션이 화면에 뜨는 시각을 몇 밀리초 늦출 것인가"** 뿐이다. HP 값, 사망 여부, 데미지 크기는 전부 서버 값 그대로다.

### 3.4 설계안

**A. 데이터 소스**
- 신규 컬럼을 `UnitRenderData` 유사 위치가 아니라, **기존 연출 카탈로그**에 추가한다.
  후보: `_ExpeditionPresentationRuleCatalogLogic:GetUnit(unitId)` 가 반환하는 정의(이미 `entitySlot` 등을 담고 있음).
- 값 이름: `hitFrameOffsetMs` (샘플의 `AttackPick`보다 의도가 분명한 이름).
- 기본값 0 → **미설정 시 현재 동작과 완전히 동일**(무변경 보장).

**B. 적용 지점**
- `ExpeditionReplayCuePresenterLogic:ApplyHitReaction` 호출을 `hitFrameOffsetMs`만큼 지연.
- 지연은 `_TimerService:SetTimerOnce`. **반드시 기존 방어 3종을 그대로 태운다**:
  1. `IsReplayGenerationCurrent(context, replayGeneration)`
  2. `context.deadUnits[targetId] ~= true`
  3. 타이머 ID를 per-unit 슬롯에 보관해 교체/teardown 시 취소 가능하게

**C. 상한 클램프**
- `hitFrameOffsetMs`는 `windupSeconds * 1000`을 **초과할 수 없다**. 초과하면 공격 모션이 이미 끝난 뒤 피격이 떠서 어색해진다.
- 클램프 위반 시 `log_warning("DE-PRESENTATION HIT_OFFSET_CLAMPED unit=... requested=... clamped=...")`.

**D. 배속 대응**
- 리플레이는 `context.replaySpeed`로 배속이 바뀐다. 오프셋도 **반드시 나눠야** 한다:
  `effectiveOffset = hitFrameOffsetMs / 1000 / math.max(context.replaySpeed or 1, 0.01)`
- 이걸 빠뜨리면 2배속에서 타이밍이 어긋난다. (기존 `UpdateMotionInterpolation`이 `replaySpeed`를 쓰는 방식과 동일하게 처리)

### 3.5 리스크

| 리스크 | 대응 |
|---|---|
| 타이머 증가 → 핫패스 부하 | 오프셋 0이면 **타이머를 만들지 않고 즉시 호출**(현행 경로 유지). 설정된 유닛만 비용 발생 |
| 리플레이 교체 시 지연 피격이 새 리플레이에 표시 | 세대 검증 필수(§3.4-B) |
| 배속에서 어긋남 | §3.4-D |
| 데미지 숫자와 HP바 갱신이 따로 놀 수 있음 | HP바/데미지 텍스트도 **같은 지연 슬롯**에 태울지 결정 필요 → §4 미해결 질문 |

### 3.6 판정: **지금은 보류 권고**

도입 자체는 타당하나 **현재 우선순위가 낮다.**

- 무기별 타격감 차별화가 **기획 요구로 올라온 적이 없다.** 선행 투자 성격.
- `windup`/`recovery`는 이미 있어 "공격이 즉발로 보이는" 문제는 없다.
- 앞선 계획서(`Offline_Time_Reward_And_Async_Storage_Plan.md`)의 `RefreshAllJobs`가 **실제 결함**이므로 그쪽이 먼저다.

착수 트리거: **"무기/직업별로 타격감이 똑같아서 밋밋하다"는 판단이 실제로 나왔을 때.**

---

## 4. 미해결 질문 (착수 시 확정 필요)

1. `hitFrameOffsetMs`를 **유닛 단위**로 줄 것인가, **무기/공격유형 단위**로 줄 것인가?
   - 유닛 단위: 카탈로그 1곳 수정으로 끝남. 단 같은 유닛이 무기를 바꿔도 동일.
   - 무기 단위: `EquipmentCatalogData` 연계 필요. 표현력은 높으나 범위가 커짐.
2. 지연 대상에 **데미지 텍스트 / HP바 감소**도 포함할 것인가, **피격 모션만** 지연할 것인가?
   - 모션만 지연하면 숫자가 먼저 뜨는 역전이 생길 수 있음.
   - 전부 지연하면 서버 확정값의 화면 반영이 늦어짐(체감 반응성 저하).
3. 몬스터에도 적용할 것인가? (`SetMonsterVisualState(..., "hit")` 경로)

---

## 5. 작업 순서 (착수 시)

1. Foundation 로딩 (`msw-general`, `msw-ui-system` + 레퍼런스 4종)
2. §4 질문 3건 확정
3. `TodoWrite` 분해
4. 카탈로그에 `hitFrameOffsetMs` 추가 (기본 0) — 데이터만, 코드 무변경 상태로 1차 검증
5. `ApplyHitReaction` 지연 경로 구현 (오프셋 0이면 기존 경로 그대로)
6. 배속·세대·사망 방어 확인
7. **Verify**: `msw-scripting` 로드 → `references/verify-checklist.md` 준수.
   `maker_refresh_workspace` → `maker_logs(build)` → `maker_play` → `maker_logs(normal)` → `maker_stop`.
   UI 진입은 `Navigate` 경로 + `CHK layer=/screen=` 로그 (R1·R2). 스크린샷으로 타이밍 판정 금지 (R3) — 타이밍은 `ShouldLogHotPath()` 로그로 확인.

---

## 6. 샘플에서 채택하지 않는 것

| 샘플 요소 | 판정 | 사유 |
|---|---|---|
| 클라이언트 데미지 전달 (`targetUnit:OnDamage`) | ⛔ | 서버 권위 붕괴 |
| `OnUpdate` 델타 누적 전투 | ⛔ | 재현 불가 → 리플레이 성립 안 함 |
| `isSendHit` 플래그 | ⛔ 불필요 | 우리는 서버 큐가 1회성이라 중복 전달이 원천적으로 없음 |
| `CustomState`의 ATTACK→ONHIT 차단 | ✅ 이미 보유 | §2 |
| `AttackPick` 데이터 분리 개념 | ⚠️ 보류 | §3.6 |
| 사운드 GUID 코드 하드코딩 | ⛔ | 우리는 카탈로그 경유 |
