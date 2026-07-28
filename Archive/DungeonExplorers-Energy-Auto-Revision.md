# DungeonExplorers — Energy & Instant Auto Exploration (plan change)

> 보관: 2026-07-26. 이 문서는 2026-07-21 기획 변경 결정 기록이며 결정은 모두 구현·검증 완료됐다.
> 현재 상태의 정본은 `Archive/As-built.md`와 `Docs/GameDesignDocument.md` · `Docs/GDD_Appendices/`다.
> 이 문서는 "왜 그렇게 바뀌었는지"의 근거로만 참조한다.

> Last updated: 2026-07-21 / Stage: mid-development revision (brownfield)

## 1. One-line concept
> 원정은 **에너지**를 소비해 나가고, 자동 탐험은 대기 없이 **즉시 시뮬레이션 → 리플레이 감상 → 결과 확인**으로 끝난다.

## 2. Key decisions
| Item | Decision | Notes |
|---|---|---|
| Currency | `energy` (Resources domain) | Replaces legacy `rewardCharge` (1 charge = 1 run) |
| Max | 100 | Default assumption (10 expeditions at full) |
| Regen | +1 / 6 real minutes | `ENERGY_RECHARGE_INTERVAL_MS=360000` |
| Cost | 10 per manual **or** auto start | STANDARD only; PRACTICE skips |
| Auto flow | Immediate simulate | No 60s DISPATCHED wait |
| After auto result | Confirm → `OPEN_DUNGEON_EXPEDITION` | Expedition select / squad board |

## 3. Core loop
Dispatch → spend 10 energy → (manual map **or** auto immediate sim) → watch presentation → settlement confirm → back to expedition select → regen energy over real time.

## 4. System ↔ MSW
| System | Implementation |
|---|---|
| Energy rules | `PlayerResourceRuleData.csv` + `ResourceEconomyCatalogLogic` |
| Energy state | `PlayerResourceComponent.energy` (+ Migrate from `rewardCharge`) |
| Manual spend | `PlayerRunStateComponent.StartRun` → `ConsumeEnergy` |
| Auto spend + claim | `PendingJobComponent.StartAutoExploration` (CLAIMABLE) + `FacilityJobApplicationLogic.StartAutoExplorationMode` → `ClaimAuto` |
| Client auto UX | `AutoExplorationUILogic` StartAuto → `OPEN_AUTO_REPLAY` → settlement → ack → expedition select |

## 5. Roadmap checklist

**구현 완료** — 근거: `Archive/As-built.md` §2026-07-21, `PlayerResourceRuleData.csv`, Maker Play `ENERGY_SPEND` / `StartAuto` / 즉시 리플레이 경로.

## 6. Deferred
| Item | Status |
|---|---|
| Dedicated Energy HUD widget | Deferred — snapshot exposes `energy`; home Gold line can show later |
| Monetized energy refill shop SKU | Deferred — policy row `ENERGY` exists as stub |
| PRACTICE mode UI button | Deferred — server still supports PRACTICE (no energy) |

## 9. Plan changes
| When | Type | What changed | Reason | Impact |
|---|---|---|---|---|
| 2026-07-21 | Modify | Reward charge → Energy (10 cost, 6min/1, max 100) | Player-facing stamina | Manual + auto entry |
| 2026-07-21 | Remove | Auto 60s real-time wait before claim | Instant feedback | DISPATCHED wait UX obsolete |
| 2026-07-21 | Modify | Auto start chains ClaimAuto | Same | StartAuto client expects SETTLEMENT+replay |
