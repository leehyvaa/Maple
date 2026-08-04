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

The v2 row vocabulary is ordered as item rows `low_mana_stone`, `mid_mana_stone`, `high_mana_stone`, `low_ore`, `high_ore`, `rare_resource`, followed by auxiliary `KNOWLEDGE` and `SUPPLY`. Finalized rows are unique, positive, strictly ordered, and limited to eight. Command-owned mining candidates survive the command-to-advance merge only when the advance result has no candidate; dual candidates fail with `REWARD_SUMMARY_CANDIDATE_COLLISION`.

Settlement materializes schema-v2 recovered resources only through the existing active-run migration lifecycle. Existing settlement cargo is immutable, while new cargo uses `settlement-v5-itemized-recovered-resources` and applies retained basis points once.
