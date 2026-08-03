# State Machine Matrix

## Manual Immediate Reward Summary

| Current state | Trigger | Guard | Side effect | Next state |
|---|---|---|---|---|
| Manual command pending | Server domain resolves combat victory or final mining | Source is `MONSTER`, `RIVAL`, or `MINING` | Build positive before/after delta candidate only | Commit pending |
| Commit pending | UnitOfWork commit succeeds | Result mutated, run identity valid, exact `clientActionId` retained | Promote immutable v1 summary and return it once | Client handoff pending |
| Commit pending | Save fails, request duplicates, or no mutation occurs | Any commit condition is false | Discard candidate; expose no summary | Manual flow fallback |
| Client handoff pending | Owned response arrives | `sourceActionId` equals the exact owned request ID and contract validates | Replace stale handoff with one summary | Replay or popup transition |
| Client handoff pending | Response is stale, malformed, or source mismatches replay | Validation fails | Clear handoff and log diagnostic | Manual flow fallback |
| Manual combat replay | Exit button or automatic post-combat timer fires | Transition has not already been claimed | Atomically claim transition and consume handoff once | Reward summary or manual map |
| Final mining presentation | Command presentation completes | Valid mining summary is staged | Consume handoff and open modal directly | Reward summary |
| Reward summary | Confirm button is pressed | Confirm is not already in progress | Disable button, close modal, preserve exploration session | Manual map or settlement |
| Any manual session state | Session reset, new run, end play, or invalid popup payload | Always | Clear pending summary and modal state | Safe fallback |
| Any screen | Unknown navigation action | No registered handler | Log warning without resetting the current owner | Current state |

The v1 row vocabulary is ordered as `RESOURCE_SCORE`, `KNOWLEDGE`, `SUPPLY`, `RARE_RESOURCE`. Rows are positive integers, duplicate kinds are merged, zero rows are omitted, and the contract contains at most four rows.
