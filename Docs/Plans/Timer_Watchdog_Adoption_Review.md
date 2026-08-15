# 안전 타이머(워치독) / 대칭 복원 도입 검토서

작성일: 2026-08-15
발단: MSW 샘플(`C:\ref2\RootDesk`) `PlayerAttackComponent`의 애니메이션 종료 + 안전 타이머 패턴
대상: `Replay/Presentation/*`, `Shared/UIShell/*`

---

## 0. 결론 요약

**원안(리플레이에 애니메이션 워치독 도입)은 실측 결과 기각한다.**
전제였던 "리플레이가 모션 완료를 기다린다"가 **사실이 아니다.**

다만 조사 과정에서 **성격이 다른 실제 결함 2건**을 발견했다. 도입해야 할 것은
ref2의 "안전 타이머"가 아니라 그 밑에 깔린 원칙 — **비동기 자원의 소유권과
반납 경로를 명시한다** — 이며, 그것이 적용될 지점은 리플레이 클럭이 아니라
아래 §3의 두 곳이다.

| 항목 | 판정 |
|---|---|
| 리플레이에 애니메이션 종료 워치독 | **기각** — 대기 구조가 아님 (§1) |
| `ApplyAttackLunge` 미추적 타이머 | **수정 권장 (P1)** — 실제 결함 (§3.1) |
| `ConnectEvent` 누수 의심 10파일 | **조사 필요 (P2)** — 확정 아님 (§3.2) |
| StateType 대칭 복원 | **원칙만 채택** — 코드 이식 불필요 (§4) |

---

## 1. 원안 기각 근거 — 리플레이는 "대기"하지 않는다

`CombatReplayDirectorLogic.mlua`를 전량 읽고 확인했다.

### 실제 구조: 자체 클럭 구동 (self-clocked)

```lua
-- ScheduleTick()
self.TimerId = _TimerService:SetTimerRepeat(
    self.OnReplayTick, self.ReplayStepSeconds / self.Speed, 0)

-- OnReplayTick()
self.CursorTick += 1
while self.CueIndex <= #cues and cues[self.CueIndex].tick <= self.CursorTick do
    self:PublishCue(cues[self.CueIndex])
    self.CueIndex += 1
end
if self.CueIndex > #cues then self:StopReplay() end
```

리플레이는 **서버가 확정한 `tick` 값**을 자기 타이머로 진행시킨다.
애니메이션 종료 이벤트를 기다리는 지점이 **한 곳도 없다.**

- `SpriteAnimPlayerEndEvent` 참조: **0건** (`Replay/` 전체)
- `ConnectEvent`로 모션 완료를 구독하는 코드: **0건**

### 따라서 ref2식 워치독은 불필요하다

ref2의 안전 타이머는 "이벤트가 안 오면 영구 잠김"을 막는 장치다.
본 프로젝트는 애초에 이벤트를 기다리지 않으므로 **잠길 상태 자체가 없다.**
워치독을 넣으면 아무 것도 방어하지 못하면서 타이머만 늘어난다.

### 오히려 이미 더 나은 방어가 있다

`CombatReplayDirectorLogic`은 다음을 이미 갖췄다:

| 방어 | 위치 |
|---|---|
| 진입 시 이전 세션 강제 정리 | `StartReplay()` 첫 줄의 `self:StopReplay()` |
| 타이머 생성 실패 감지 | `if self.TimerId == 0 then log_error("REPLAY_TIMER_FAILED")` |
| 종료 시 두 타이머 모두 해제 | `StopReplay()` — `TimerId`, `IntroTimerId` |
| 클라이언트 종료 시 반납 | `OnEndPlay() → StopReplay()` |
| 큐 예산 초과 시 저하 재생 | `REPLAY_DEGRADED` 경고 후 계속 진행 |

**`StartReplay` 서두의 `StopReplay()` 호출이 ref2의 안전 타이머보다 강한 보장이다.**
워치독은 "3초 뒤 풀림"이지만, 이쪽은 "다음 진입 시 무조건 초기화"다.

---

## 2. 그렇다면 무엇을 볼 것인가

원안의 가치는 "워치독"이 아니라 그것이 강제하는 **회계 규율**에 있다:

> 비동기 자원(타이머·이벤트 연결)을 만든 주체가 **ID를 보관**하고,
> **모든 종료 경로에서 반납**한다.

이 기준으로 프로젝트를 훑으니 결함 2건이 나왔다.

**타이머 사용 현황**: `SetTimer*` / `ClearTimer` 호출 **143건**, 20개 이상 파일.
**이벤트 연결**: `ConnectEvent` **278건**.

이 규모에서는 회계 누락이 개별 버그가 아니라 **구조적 위험**이다.

---

## 3. 발견된 실제 결함

### 3.1 `ApplyAttackLunge`의 미추적 타이머 — P1

`ExpeditionReplayMotionPresenterLogic.mlua:392`

```lua
method void ApplyAttackLunge(table context, string sourceId, string targetId)
    ...
    source.UITransformComponent.anchoredPosition = Vector2(
        baseScreenX + self:Rule("ATTACK_LUNGE_X") * direction, context.battleGroundY)
    self:PositionUnitHUD(context, sourceId)

    _TimerService:SetTimerOnce(function()          -- ← 반환 ID를 버린다
        if isvalid(source) then
            ...
            source.UITransformComponent.anchoredPosition = Vector2(
                baseWorldX - liveCameraX, context.battleGroundY)   -- 원위치 복원
            self:PositionUnitHUD(context, sourceId)
        end
    end, self:Rule("ATTACK_LUNGE_RETURN_SECONDS"))
end
```

**같은 파일의 `PlayWalkMotion`(354행)은 정반대로 올바르다:**

```lua
context.unitMotionTimerIds[unitId] = _TimerService:SetTimerOnce(function() ... end, ...)
```

즉 **같은 파일 안에서 규율이 일관되지 않다.** 걷기 모션은 ID를 보관해
`ClearUnitMotionTimer` / `ClearAllUnitMotionTimers`로 취소 가능하지만,
공격 전진(lunge)은 취소할 방법이 없다.

#### 결과 (정적 분석 기준 추정)

`ApplyAttackLunge`는 유닛을 **앞으로 이동시킨 뒤 타이머로 원위치**시킨다.
복원 타이머가 취소 불가이므로, 복원 전에 전투가 끝나거나 화면이 전환되면:

1. 취소되지 않은 타이머가 나중에 발화한다.
2. `isvalid(source)`는 통과할 수 있다(엔티티가 살아 있으면).
3. **이미 다른 용도로 재배치된 유닛의 `anchoredPosition`을 과거 좌표로 덮어쓴다.**
4. `PositionUnitHUD`까지 호출되어 HUD도 함께 어긋난다.

`ClearAllUnitMotionTimers` 호출처는 4곳(오케스트레이터·큐 프리젠터·큐 서포트·
UI 파사드)이며, **어느 경로로도 lunge 타이머는 회수되지 않는다.**

> ⚠️ 위는 코드 판독에 따른 추정이다. Maker MCP가 이 세션에 없어
> 런타임 재현은 하지 못했다. §5의 검증 절차로 확인해야 확정된다.

#### 권장 수정 (최소 침습)

기존 `unitMotionTimerIds`와 **다른 키 공간**을 쓴다. lunge와 walk는 수명이
독립적이므로 같은 슬롯을 공유하면 서로를 취소해 버린다.

```lua
-- context.unitLungeTimerIds[sourceId] 를 신설
self:ClearUnitLungeTimer(context, sourceId)      -- 재진입 방어
context.unitLungeTimerIds[sourceId] = _TimerService:SetTimerOnce(function()
    context.unitLungeTimerIds[sourceId] = 0
    if isvalid(source) then ... end
end, self:Rule("ATTACK_LUNGE_RETURN_SECONDS"))
```

그리고 `ClearAllUnitMotionTimers`가 두 테이블을 **모두** 비우게 한다.
→ 기존 4개 호출처를 수정할 필요가 없다(정리 함수 내부만 확장).

### 3.2 `DisconnectEvent` 부재 10파일 — P2 (조사 필요, 확정 아님)

`ConnectEvent`는 있으나 `DisconnectEvent`가 **0건**인 파일:

| 파일 | Connect 수 |
|---|---:|
| `Expedition/UI/ExpeditionMaintenanceLifecycleSupportLogic.mlua` | **51** |
| `Exploration/UI/ManualExplorationMiniGameControllerLogic.mlua` | 6 |
| `Shared/UIShell/UIPagination.mlua` | 5 |
| `Shared/UIShell/UICompoundButton.mlua` | 2 |
| `Shared/UIShell/UIDropdown.mlua` | 2 |
| `Shared/UIShell/UIHorizontalSelector.mlua` | 2 |
| `Shared/UIShell/UIPaginationItem.mlua` | 2 |
| `Shared/UIShell/UISlider.mlua` | 1 |
| `Expedition/UI/ExpeditionDispatchUILogic.mlua` | 1 |
| `Expedition/UI/ExpeditionMaintenanceUILogic.mlua` | 1 |

**이것을 즉시 결함으로 단정하지 않는다.** 두 가지를 먼저 규명해야 한다:

1. **정적 UI에 1회 연결하는 구조라면 무해하다.** 엔티티와 수명이 같고
   재연결이 없다면 누수가 성립하지 않는다.
2. **재생성·재바인딩이 있다면 중복 연결이 누적된다.** 핸들러가 N번 호출되어
   "버튼 한 번 눌렀는데 두 번 동작"류 증상이 된다.

`ExpeditionMaintenanceLifecycleSupportLogic`의 51건은 규모상 우선 확인 대상이다.
정비 UI는 탭 전환·슬롯 재구성이 잦아 재바인딩 가능성이 높다.

---

## 4. StateType 대칭 복원 — 원칙만 채택

`FullMoonSlashStateType`은 `OnEnter`에서 취득한 것을 `OnExit`에서 **역순으로
정확히 반납**한다(`PlayerControllerComponent.Enable`, `JUMP`/`FALL` ActionSheet).

본 프로젝트는 `@State`를 쓰지 않으므로(사용 0건) **코드 이식 대상이 아니다.**
그러나 동형 문제가 이미 있고, 이미 사고가 났다:

`CLAUDE.md`에 기록된 2026-08-02 사고 — `Open()` 직접 호출로 `OpenExclusive()`가
건너뛰어져 **직전 모달 루트가 안 꺼진 채 화면을 덮은** 건. 이는 정확히
"취득만 하고 반납이 빠진" 구조다.

**이미 `Navigate` 경로 강제라는 해법이 문서화·시행 중이므로 신규 조치는 불필요하다.**
ref2는 그 규율이 UI 밖(상태 기계)에서도 동일하게 성립함을 보여주는 방증일 뿐이다.
§3.1의 수정도 결국 같은 원칙의 적용이다.

---

## 5. 도입 계획

### 단계

| # | 작업 | 우선도 |
|---|---|---|
| S1 | `ApplyAttackLunge` 타이머 ID 추적 + `ClearAllUnitMotionTimers` 확장 | **P1** |
| S2 | `ExpeditionMaintenanceLifecycleSupportLogic`(51건) 재바인딩 여부 조사 | P2 |
| S3 | S2 결과가 "재바인딩 있음"이면 `Handlers` 테이블 + 해제 경로 도입 | P2 조건부 |
| S4 | 감사 규칙 신설 검토: `SetTimerOnce` 반환값 미보관 탐지 | P3 |

S4는 `tools/msw/` 감사에 정적 규칙을 추가하는 안이다. §3.1 같은 누락을
사람 눈이 아니라 게이트가 잡게 한다. 다만 콜백 즉시 실행형 등 정당한
미보관 사례가 있어 오탐 설계가 선행돼야 하므로 후순위로 둔다.

### 검증 절차 (AGENTS.md 준수)

이 세션에는 Maker MCP와 `Skill` 툴이 없어 **런타임 검증을 수행하지 못했다.**
S1 착수 시 반드시 다음을 거친다:

1. `maker_refresh_workspace` → `maker_logs(kind="build")` — 빌드 에러 델타 실측
   (변경 전 HEAD 기준값을 먼저 기록).
2. `maker_play` → `_UIScreenStateLogic:Navigate(...)`로 전투 화면 진입
   (**`Open()` 직접 호출 금지** — CLAUDE.md R1~R5).
3. `maker_logs(kind="normal")`로 상태를 텍스트 확인. 스크린샷으로 좌표·위치를
   판정하지 않는다(R3).
4. 재현 시나리오: 전투 중 **lunge 복원 전에** 스킵(`Skip()`) 또는 화면 전환을
   실행 → 유닛 위치·HUD가 어긋나는지 관찰.
5. 변경 전후 `node tools/msw/audit_release.cjs`의 **실패 항목 차집합** 비교
   (현재 기준선 `ok:false` / 265건이므로 총개수 비교는 무의미).

---

## 6. 요약

원안은 **전제가 틀려 기각**한다 — 리플레이는 자체 클럭이며 애니메이션을
기다리지 않는다. `StartReplay` 서두의 `StopReplay()`가 이미 워치독보다 강한
보장을 제공한다.

그러나 ref2가 상기시킨 **"비동기 자원의 소유권·반납" 규율**로 코드를 훑자
`ApplyAttackLunge`의 취소 불가 타이머(P1)와 `DisconnectEvent` 부재
10파일(P2 조사)이 드러났다. 전자는 같은 파일의 `PlayWalkMotion`이 이미
올바른 형태를 갖고 있어 **수정 방향이 자명하고 범위가 좁다.**

즉 이 샘플의 가치는 이식할 코드가 아니라 **점검 렌즈**였다.
