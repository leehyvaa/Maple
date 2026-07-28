# Verify Checklist — Final Verification Before Completion

Perform this checklist after modifying or creating `.mlua` files, **immediately before** reporting "done" to the user.
Provides the **final PASS/FAIL criteria** to be used alongside the playtest/debug workflow in Section 17.

---

## Core Principle

> **"No errors ≠ Pass."**
> Even if the log shows no errors, it is a FAIL if there is no **positive evidence (positive log evidence)** that the intended logic actually executed.
> That is why you plant `log()` calls during implementation at `OnBeginPlay` entry, branch results, key variable values, and event order.

---

## Step 1 — Runtime Execution (Maker MCP)

Call in order:

1. `stop` — reset state
2. `clear_logs` — remove previous output (isolate current output)
3. `refresh` — sync file changes to the runtime
4. `logs(category="build")` — check build log; if errors exist, fix and restart from step 1
5. `play` — enter play mode
6. Wait a few seconds, then `logs(category="runtime")` — collect runtime output

Retain the raw logs for Step 3.

---

## Step 2 — Code Review Checklist

**Re-read** all modified/created files and confirm **every item** below is OK.

### General
- [ ] **Logic correctness** — Does it match what the user requested?
- [ ] **ExecSpace** — Is `@ExecSpace` correct? (Server/Client/ServerOnly/ClientOnly)
- [ ] **Override ExecSpace match** — When overriding a parent method (`extends`), does the child's `@ExecSpace` **byte-match** the parent? If the parent has no `@ExecSpace` (e.g. `AttackComponent.CalcDamage`/`IsAttackTarget`/`IsHitTarget`), the override must also **omit** `@ExecSpace`. Otherwise → LEA-3014 `SignatureMismatch` at play time. Detail: [`msw-scripting/SKILL.md`](../SKILL.md) §9 "Method override".
- [ ] **Entity existence** — Do referenced entities actually exist? Are `nil` guards in place?
- [ ] **Event wiring** — Are events connected for both existing and future entities/players?
- [ ] **Edge cases** — Concurrent players, mid-spawn/destroy entry, map transition handling?
- [ ] **Performance** — No heavy operations or DataStorage calls inside `OnUpdate`/short timers?
- [ ] **Completeness** — Is every part of the request implemented?

### MSW-Specific Checks
- [ ] Does the `origin` field in `.model` reference an **actually existing model**?
- [ ] When accessing `Values` arrays, is matching done by **`Name` field** rather than index?
- [ ] Does `SpriteRendererComponent` have a valid **`SpriteRUID`**?
- [ ] Does the Body component **match the map's `TileMapMode`**? (MapleTile↔Rigidbody / RectTile↔Kinematicbody / SideViewRectTile↔Sideviewbody)
- [ ] When calling `SpawnService`, is **`parent` a non-nil** map entity?
- [ ] Are **custom scripts NOT declared directly in `.model`**, and instead attached via `entity:AddComponent("name")` immediately after spawn?
- [ ] Is `ConnectEvent` called **only from Entity/Logic/Service** (not Component), with the returned handler stored in a `property any`?
- [ ] Do DataStorage calls follow the **cache → dirty check → debounce flush** pattern? No individual Set/Get inside loops?
- [ ] At typed-enum parameter slots (e.g. `GetSortedAndWait(SortDirection sortDirection, ...)`), is an **enum member** (`SortDirection.Descending`) passed, not an integer literal (`1`)? The runtime tolerates the int form, but `mlua-diagnose` rejects it as a type mismatch.

### File & Path Checks
- [ ] `.mlua` → `RootDesk/MyDesk/`, `.model` → `RootDesk/MyDesk/Models/`, `.map` → `map/`, `.ui` → `ui/`?
- [ ] Are `Global/` and `Environment/` left unmodified?
- [ ] Are `.codeblock` files left unmodified?

---

## Step 1b — Tool limitations to know during runtime checks

- **`mouse_input` simulator does not fire `KeyDownEvent` for mouse buttons.** Only `ScreenTouchEvent` is emitted. PC right-click code paths bound to `KeyDownEvent` + `KeyboardKey.Mouse1` cannot be regression-tested through the simulator — verify those on a real PC build instead. Listening to both `ScreenTouchEvent` and `KeyDownEvent` simultaneously is the standard pattern: the simulator validates the `ScreenTouchEvent` path while the real PC covers the `KeyDownEvent` path; they do not double-fire.

---

## Step 2b — Short-lived visual elements

`keyboard_input → screenshot` runs 1–4 s end-to-end; any element with lifetime ≤ 2 s (damage popups, toasts, hit flashes, brief particles) often expires before capture. An empty screenshot looks identical to a real bug.

- [ ] `log()` at create AND destroy sites — paired logs prove it ran even when the screenshot misses it.
- [ ] Temporarily extend lifetime to ≥ 5 s for the verify round only, then revert before reporting PASS.
- [ ] Verify on the production show/hide path — don't swap to `Enable` / `Visible` toggles to "make capture easier".

---

## Step 3 — Log Evidence Verification

For the logs collected in Step 1:

- [ ] **Zero build errors** (`logs(category="build")`) — re-confirm after play
- [ ] Is there a **`log()` output showing the intended branch executed**? (entry log, value log, event order)
- [ ] Are values the **expected values**, not nil/0/empty string?
- [ ] Were logs printed on the **correct side** (Server/Client)?
- [ ] If a `log()` at a critical checkpoint is **missing** — return to the Implement step, add it, then re-run from Step 1. Cannot PASS without log evidence.

---

---

## Step 3b — Build error count is a number, and "build error 0" is not the bar

Two rules that exist because both were violated in this project (2026-07-26/27):

- [ ] **Record the build error count before and after the change, as numbers.** "No errors" is a
      claim, not a measurement. `0 → 0` and `1657 → 0` are measurements.
- [ ] **A missing READY marker is a FAIL even at build error 0.** Dropping the one-line `@Logic`
      annotation still compiles, and a static architecture gate can even report *improved* metrics —
      but the singleton is never registered, so `_LogicName` is `nil` at runtime. The only signal is
      the absence of that class's READY / `OnBeginPlay` log. So the bar is
      **"build error 0 AND positive log evidence"**, never build error 0 alone.
      If a class has no READY marker to look for, plant the marker *before* editing it.

Related editing rule (Implement step, restated here because Verify is where it gets caught):
**never rewrite a `.mlua` file wholesale — partial edits only.** Full rewrites can silently drop the
annotation line or newline conventions. If it happens, `git checkout HEAD -- <file>` and redo with
partial edits; do not retype from memory.

If the change touched **no** engine-read file (`.mlua` / `.model` / `.ui` / `.map`) — only tooling,
docs, CSV or dataset files — Steps 1 and 3 have nothing to re-interpret and may be skipped. State
that explicitly instead of implying a runtime check happened. Judge by *which files changed*, not by
how small the task felt.

---

## Step 4 — Final Verdict

| Verdict | Condition | Next Action |
|---------|-----------|-------------|
| **PASS** | All checks OK + build error count recorded + concrete log evidence (READY marker) that the feature worked | Report to user. Mark Verify todo as `completed` |
| **FAIL** | Any check failed, evidence insufficient, or a changed class has no positive log | Fix the cause → re-run from Step 1 |

---

## Step 5 — When Unresolvable

Only guide the user here when local implementation, Maker MCP, and `msw-search` have all failed:

> I could not find a solution through local implementation, Maker MCP, or Guide documents.
> You can get help from the MapleStory Worlds official Discord community:
> **https://discord.com/invite/maplestoryworlds**
