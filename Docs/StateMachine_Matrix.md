# State Machine Matrix

## Manual Immediate Reward Summary

| Current state | Trigger | Guard | Side effect | Next state |
|---|---|---|---|---|
| Manual command pending | Server domain resolves combat victory or final mining | Source is `MONSTER`, `RIVAL`, or `MINING` | Build positive before/after delta candidate only | Commit pending |
| Commit pending | UnitOfWork commit succeeds | Result mutated, run identity valid, exact `clientActionId` retained | Promote immutable v2 itemized summary and return it once | Client handoff pending |
| Commit pending | Save fails, request duplicates, or no mutation occurs | Any commit condition is false | Discard candidate; expose no summary | Manual flow fallback |
| Client handoff pending | Owned response arrives | `sourceActionId` equals the exact owned request ID and contract validates | Replace stale handoff with one summary | Replay or popup transition |
| Client handoff pending | Response is stale, malformed, or source mismatches replay | Validation fails | Clear handoff and log diagnostic | Manual flow fallback |
| Manual combat replay | Exit button or automatic post-combat timer fires | Transition has not already been claimed | Atomically claim transition and consume handoff once | Reward summary or manual map |
| Final mining presentation | Command presentation completes | Valid mining summary is staged | Consume handoff and open modal directly | Reward summary |
| Reward summary | Confirm button is pressed | Confirm is not already in progress | Disable button, close modal, preserve exploration session | Manual map or settlement |
| Any manual session state | Session reset, new run, end play, or invalid popup payload | Always | Clear pending summary and modal state | Safe fallback |
| Any screen | Unknown navigation action | No registered handler | Log warning without resetting the current owner | Current state |

The v2 row vocabulary is ordered as item rows `low_mana_stone`, `mid_mana_stone`, `high_mana_stone`, `low_ore`, `high_ore`, `rare_resource`, followed by auxiliary `SUPPLY`. Finalized rows are unique, positive, strictly ordered, and limited to eight. Command-owned mining candidates survive the command-to-advance merge only when the advance result has no candidate; dual candidates fail with `REWARD_SUMMARY_CANDIDATE_COLLISION`.

Settlement materializes schema-v2 recovered resources only through the existing active-run migration lifecycle. Existing settlement cargo is immutable, while new cargo uses `settlement-v5-itemized-recovered-resources` and applies retained basis points once.

## Hidden Boss Seal

| Current state | Trigger | Guard | Side effect | Next state |
|---|---|---|---|---|
| `SEALED (0/2)` | 던전 전용 A 또는 B 이벤트가 이벤트 노드에서 선정됨 | 해당 trigger ID가 아직 전역 미발동 | Run의 `triggerIds`/`triggerEvents`에 종류별 1회 기록, 모든 소대에 던전별 알림 key 게시 | `SEALED (1/2)` |
| `SEALED (1/2)` | 남은 종류의 이벤트가 선정됨 | A와 B가 모두 참, 히든 보스 미처치 | 일반 몬스터 노드 하나를 결정론적으로 추첨·`HIDDEN_BOSS`로 전환하고 던전별 히든 풀 활성화 | `AWAKENED` |
| `AWAKENED` | 소대가 전환된 노드 진입 | 다른 소대가 교전 중이지 않음 | `HIDDEN_BOSS` 전투와 전용 drop context 시작 | `ENGAGED` |
| `ENGAGED` | 전투 패배 | Run 미종료 | 같은 전환 노드에서 재도전 가능 | `FAILED` |
| `ENGAGED` | 전투 승리 | battle key 미처리 | 히든 드롭 원본 기록, 전역 처치·노드 소진 | `DEFEATED` |

A/B 진행도는 소대별 상태가 아니라 하나의 던전 Run에 공유되므로 플레이어와 다른 탐험대의 발동이 합산됩니다. 이벤트 노드 자체는 재사용 가능하지만 발동된 A/B 이벤트는 이후 확률표에서 제거됩니다.
