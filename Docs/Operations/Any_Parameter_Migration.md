# `any` 파라미터 — 상세 규정 (DungeonExplorers 전용)

> **이 문서는 `AGENTS.md`의 "PROJECT RULE — `any` 파라미터" 절에서 분리된 전문(全文)이다.**
> `AGENTS.md`에는 **판정표와 강제 게이트만** 남아 있다. `any` 파라미터를 읽든 쓰든 바꾸든,
> 건드리기 **전에 이 문서를 반드시 Read** 한다.
>
> 분리 사유: `AGENTS.md`가 Claude Code의 메모리 파일 40,000자 제한을 초과했다(44,519자).
> 이 절은 `any` 리팩터링 작업 중에만 필요한 절차·근거이므로 라우팅 대상으로 선정했다.
>
> ⚠️ **이 영역은 에이전트 실수가 반복적으로 발생한 구간이다.** 아래 §2와 §4는
> 실제로 저지른 오판의 재발 방지 조항이다. 추측으로 건너뛰지 마라.

---

## 1. 결론부터

**`any` 파라미터를 구체 타입으로 바꾸는 것은 대체로 안전하다.** 단 하나 예외가 있다.

| 파라미터 타입 | 판정 | 근거 |
|---|---|---|
| `UserDataSet` | ⛔ **선언 불가** | `LEA 4002` 재현 확인 (단일 통제 시험) |
| 유저 `@Component` (`PlayerResourceComponent` 등) | ✅ 가능 | 빌드 에러 델타 0 실측 (2026-07-29) |
| 네이티브 컴포넌트 (`TextGUIRendererComponent` 등) | ✅ 가능 | 동일 |

`UserDataSet`은 `@Misc` / `---@sealed` 타입이라 유저 메서드 파라미터로 선언할 수 없다.
`UserDataSet` 표면만 쓰는 파라미터는 **`any`가 정답**이므로 부채로 세지 말 것.

## 2. 과거 기록을 만나면 (중요)

`Archive/Architecture_Remaining_Work_Plan_20260728.md` **§24**에 이런 기록이 있다:

> W7 `any` 제거 → **실패**. 빌드 에러 34건(`LEA 4002` / `LEA 1103`). 달성 불가.

**이 문장만 읽고 포기하지 말 것.** 같은 문서 **§24.1이 스스로 범위를 정정했다**:

- 입증된 것은 `UserDataSet`(51건) **하나뿐**이다
- `LEA 1103` ×4(`ClaimManual:34`)는 **변경 전 HEAD에 이미 있었다** — 무관한 기존 에러였다
- "OTHER 26건의 처리 가능성은 **열려 있다**"

즉 §24의 "달성 불가"는 **`UserDataSet`에 한정된 판정**이다. 문서 상단 요약과 본문
자기정정이 어긋나 있으니 **§24를 인용할 때는 반드시 §24.1까지 읽어라.**

## 3. 작업 절차 (필수)

`any` → 구체 타입 변경 시 **빌드 에러 델타를 실측**한다. 게이트만으로는 판정 불가
(게이트는 Maker 빌드를 돌리지 않는다).

```
git stash → maker_refresh_workspace → maker_logs(kind="build")로 HEAD 기준 Error 수 기록
git stash pop → maker_refresh_workspace → 다시 측정 → 두 수를 비교
```

2026-07-29 실측: HEAD 368로그/**Error 0** vs 변경후 368로그/**Error 0**.
전량 `Info`(LIA 1114/1115 오탐)였다.

## 4. 게이트가 세는 것과 안 세는 것

`selfInjectionWrite`(limit 0)는 `countSelfInjectionWrites(text, onlyAnyTyped=true)`를
쓴다 — **`any` 타입 파라미터만** 센다.

따라서 `local x = xIn` rebind로 게이트를 실제로 회피할 수 있는 것은 **`any` 타입뿐**이고,
`table` 타입 rebind는 rebind 유무와 무관하게 판정값이 0이다. "table 타입 N건이 회피 중"은
**오판이다** (2026-07-29 세션에서 실제로 저지른 오판).

수치를 주장하기 전에 자작 정규식이 아니라 **게이트 자체 파서**로 재검증할 것:
`tools/msw/lib/audit_mlua_extract.cjs` — `collectMethodBlocks` / `parseParams` /
`countSelfInjectionWrites` / `stripMluaForScan`.

## 5. 사슬 주의

타입을 바꿀 때 **호출 사슬 전체를 함께 통일**한다. 중간 한 곳만 바꾸면 타입 불일치가
생긴다. 예: `characters`는 `SettlementLogic:ApplyCurrentStage` → `SupportApplyCurrentStage`
→ `SupportGrantExperience` / `SupportApplyInjuries` / `HasBlockedSkillChoice`로 전파된다.
호출부에는 `---@type` 캐스트가 필요할 수 있다.

## 6. 지표 해석

`selfInjectionWriteRaw` **증가는 성공 신호다.** 판정값(`selfInjectionWrite`, limit 0)이
유지되면서 원시 지표가 오르면, 숨어 있던 쓰기가 드러난 것이다. 되돌리지 말 것.
