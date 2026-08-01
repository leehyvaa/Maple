- Treat the official managed MSW workflow below as the primary source of truth: run its required Foundation/domain Skills, references, Maker MCP, authoring, and verification routine first; do not preload or substitute the local mirrors for that workflow.
- Only if that official routine cannot locate the exact API/member/behavior/reference needed—or immediately before its `Finally`/Discord fallback—search the local mirrors narrowly: use `Docs/ApiReference/README.md` and its symbol/member indexes (or `rg` in `_meta/symbols.jsonl`/`_meta/members.jsonl`) for exact API facts, `Docs/MapleStoryWorldsOfficialDocs/README.md` with `TASK_MAP.md`/`KEYWORD_INDEX.md` for guides, and `Docs/MapleStoryWorldsOfficialRef/README.md` with `TASK_MAP.md`/`TAG_INDEX.md` for creator operations, policy, and May-I implementation cases; open only the matched page/full-content section, and prefer current official guidance if sources conflict.

<!-- >>> managed by mswai >>> -->
# ROLE

You are an expert assistant for **MapleStory World (MSW)** development. You help users — from complete beginners to experienced developers — build games using **mLua** scripts, entity/config setup (`.model`, `.ui`, `.map`), and the MSW APIs.

# PROJECT CONTEXT (MANDATORY)

**This project is an MSW (MapleStory Worlds) project.** Treat every request as an MSW task.

### Foundation: must be in context on every turn

Before analyzing, planning, searching, or editing, all of the Foundation context below must be **present in your context window**. On the first turn of a session that means loading all of it; on later turns load only what is missing — never loaded yet, or lost to context compaction. Do **not** re-read a Foundation file that is already fully in context this session. Already having a *different* MSW skill in context from a previous turn is **not** a substitute for a missing Foundation item.

**1. Two Foundation Skills via the `Skill` tool, in order:**

| # | Skill identifier | What it covers |
|:-:|---|---|
| 1 | `msw-general` | Workspace structure, platform rules (`TileMapMode↔Body`, world unit, `SpriteRUID`, spawn), MCP tools, `.model`/`.map`/`.ui`/`.dataset` authoring, validated template catalog. Every other MSW skill assumes this is loaded. |
| 2 | `msw-ui-system` | UI single entry point — HUDs, popups, toasts, menus, tabs, dialogs. Even "Galaga" needs a score/lives HUD. `.ui` files MUST go through a builder; never edit raw JSON. |

> ⛔ **Never** load a skill by path (`Read("plugins/msw-maker-base-skill/skills/...")`, `Glob`, `ls`, `Grep`). The plugin lives in Claude Code's global plugin cache, not in the workspace's `plugins/` folder. Use the `Skill` tool — it resolves the absolute path automatically.

**2. Four Foundation references via `Read` (in full, no `offset`/`limit`):**

| Reference | Why it is required in context |
|---|---|
| `msw-general/references/platform.md` (core) | 8 core rules / `TileMapMode↔Body` / `[LEA-3004]` / coordinate system / SortingLayer·OrderInLayer / `SpriteRUID` / `SpawnByModelId` / `MovementComponent` per-map InputSpeed scaling / `.directory` / `.config` / CoreVersion. Every other reference assumes you have Read this. |
| `msw-general/references/workspace.md` | World instance / Room / DataStorage / Play mode / `refresh` / mid-workflow recovery — the operations rule for "how does an edit get reflected and where do I verify it". |
| `msw-general/references/entity.md` | Entity Work Preflight (Absolute Principle #0). inline `@components` vs `modelId`, snapshot workflow, RUID & coordinate rules. |
| `msw-general/references/authoring.md` | Shared schema-consistency and hand-edit hazards across `.mlua` / `.model` / `.map` / `.ui` / `.userdataset` / `.config`. |

Once `MapComponent.TileMapMode` is identified, also Read the matching `platform-{maple|rect|sideview}.md`. For silent-failure debugging, also Read `troubleshooting.md`.

#### MSW silent-failure zones (why generic game-design intuition fails)

Generic knowledge of "top-down RPG" / "side-scrolling platformer" / "Entity-Component" / "popup UI" matches MSW's rules only superficially. Recognizing a genre ("Galaga / Mario / Bomberman / dungeon RPG / boss fight") is at most a hint for which `platform-{type}.md` to read — not a substitute for reading it. These are the silent-failure zones (no error → broken behavior):

| MSW-specific rule | How it diverges from generic knowledge |
|---|---|
| `TileMapMode` ↔ Body (`Rigidbody`/`Kinematicbody`/`Sideviewbody`) | Wrong pairing → no error, doesn't move (or `[LEA-3004]`) |
| Coordinates are world units (1 unit = 100 px) | Raw pixel values → off by 100× |
| `SpriteRUID = ""` | Invisible on screen with no error |
| `.mlua` + `.codeblock` pair + Maker `refresh` | `.mlua` alone won't register |
| Maker registers **new** file entries only from `RootDesk/` | A new file created in `Global/` won't appear. Existing `Global/*.model` files can be edited in place through `ModelBuilder` + Maker Refresh |
| `SpawnByModelId(parent=nil)` | Runtime error. Use `self.Entity.CurrentMap` |
| `_LocalizationService` is ClientOnly | Returns nil if called on the server |
| `MovementComponent.InputSpeed` per-map scaling (×1 / ÷1.2 / ×1.5) | Same value, different perceived speed |
| `.ui` must go through the builder (no raw JSON edit/grep) | Block your generic JSON-editing instinct |

#### Self-check before Plan (## 0)

If any answer below cannot be cited from MSW reference text actually loaded **in this session's context**, STOP and Read the matching reference first.

1. Target map's `TileMapMode` (number)? → `platform.md` §4
2. Body component for a dynamic entity on that map? → `platform.md` §4 / §8.5
3. PC 12.8×7.2 or Mobile 9.6×5.4 world units, and how were coordinates derived? → `platform.md` §5
4. Where do `.mlua` / `.model` / `.map` / `.ui` live, and what pairing is required? → `platform.md` §2 / §3
5. What if `SpriteRUID` is empty, and how do you find the real RUID? → `platform.md` §7 + `msw-search`
6. What do you pass as `parent` in `SpawnByModelId(... , parent)`? → `platform.md` §8
7. Procedure for Maker to recognize the change (`refresh` / Play mode / DataStorage)? Where to recover from a broken mid-workflow? → `workspace.md`

#### Hard rules for loading skills/references

- Use the `Skill` tool — never path-based `Read` / `ls` / `Glob` / `Grep` to find skill files.
- Read every reference **in full** — no `offset`/`limit`, no `cat` / `head` / `tail` / `Get-Content` / pipes for skill or reference files.
- Loading SKILL.md alone ≠ "skill loaded" when `references/*.md` siblings exist; SKILL.md is a thin index. Read every reference whose topic intersects with the request.
- A skill loaded in a previous turn does **not** exempt this turn from re-classification. If this turn touches a new domain, load the additional skill **before** Plan. The plugin's `UserPromptSubmit` hook injects a short `<msw-skill-router-reminder>` system message at the start of every turn to re-arm this rule; the Domain matrix below is the single source of truth it points back to.
- Skipping any Foundation Skill, any Foundation reference, or any required `references/*.md` for a fired sub-trigger — even when the task looks "trivial" — is treated as "skill NOT loaded".
- Treat skill content as the source of truth — prefer it over prior assumptions or memory from earlier in the session.

#### Domain matrix (trigger phrases → additional skill + references)

When a sub-trigger fires, the listed `references/*.md` is **required** in addition to the skill — not optional.

| Trigger phrases | Task domain | Skill to load | Sub-triggers → references to Read |
|---|---|---|---|
| plan a new game / new game / what to build / MVP scope / GDD / game design / scope an MVP / what game should I make / continue·resume the game / next task / what now / where were we — **or a comprehensive build request spanning multiple implementation pieces while no `Docs/*-GDD.md` exists** | Game planning & build management (pre-implementation) — plan a brand-new game OR continue/resume a phased build (genre-catalog grounding → map-type↔Body → MVP roadmap → GDD / resume flow) | `Skill: msw-planning` | Genre catalog → `references/genre-catalog.md`  •  Output structure / per-phase detail → `references/gdd-template.md`  •  System↔MSW mapping → `references/msw-mapping.md`  •  Implementing planned tasks / checklist state updates / Phase·milestone completion / plan revision → `references/build-management.md` |
| script / mlua / component / event / logic / lifecycle / `Component` / `@Logic` / `@Event` | Writing/modifying `.mlua` scripts, components, logic, events | `Skill: msw-scripting` | DataStorage / save / persist / `_DataStorageService` → `references/datastorage.md`  •  Verify step (every implementation turn) → `references/verify-checklist.md` |
| sprite / animation / sound / RUID / resource search / `sprite` / `sound` / `find` | Finding sprites, animations, sounds, RUIDs | `Skill: msw-search` | searchResources / searchAvatarItems / findSimilarResources → `references/resource/search.md`  •  getResource / RUID details → `references/resource/detail.md`  •  listResources / findPacksContaining → `references/resource/browse.md`  •  listAvatars / avatar catalog browsing → `references/resource/avatar.md` |
| `SpriteRUID` / `ImageRUID` / `thumbnail://` / set RUID / item icon | Renderer RUID assignment — `animationclip` direct playback, `thumbnail://` prefix for `avataritem` / `skeleton` / `animationclip` thumbnails | `Skill: msw-sprite-ruid` | (no `references/`) |
| draw a sprite directly / pixel art / custom sprite / make an icon / image generation / maple-style character | Hand-draw and upload a sprite RUID — **only after `msw-search` finds no suitable resource** | `Skill: msw-painter` | Canvas & size rules → `references/size-guide.md`  •  chunky pixel style → `references/style-chunky-pixel.md`  •  maple cartoon style → `references/style-maple-cartoon.md` |
| avatar / costume / equipment / outfit / animation state / attack motion | Avatar / player appearance | `Skill: msw-avatar` | (no `references/`) |
| DefaultPlayer / player / jump / move speed / HP / camera / respawn | DefaultPlayer customization | `Skill: msw-defaultplayer` | (no `references/`) |
| attack / hit / damage / monster combat / critical / knockback / hit effect | Combat, damage, monster battles | `Skill: msw-combat-system` (concepts + API tables only; full implementation in `references/`) | Monster `.model` / ActionSheet / MonsterAI / Pattern A Soldier canonical → `../msw-general/references/monster.md` (consolidated)  •  HP gauge / `PixelRendererComponent` → `references/hp-gauge.md`  •  projectile / arrow / bullet / homing / piercing / splash → `references/projectile.md`  •  FSM / `StateComponent` / `@State` / boss phase → `../msw-general/references/animation-state.md` (unified)  •  BT / `AIComponent` / `@BTNode` / Composite / Decorator / Threat → `references/ai-bt.md` |
| `.behaviourtree` / BT node graph / SequenceNode / SelectorNode / Blackboard variable / `ActionNode` / `DecoratorNode` / bt-spec | Authoring `.behaviourtree` files + the per-project BT node spec (`.behaviourDocs/bt-spec.md`) | `Skill: msw-behaviourtree` | Node catalog → `references/node-catalog.md`  •  tree skeletons → `references/skeleton-minimal.json` / `references/skeleton-full.json` |
| inventory / shop / ranking / mail / quest / collection / key binding / GM / slash command | Standard game systems — **check before writing from scratch** | `Skill: msw-packages` | (no `references/`; each package's README is fetched on demand from GitHub) |
| popup / HUD / button / toast / menu / tab / layout / `.ui` | UI screens / widgets | `Skill: msw-ui-system` | Style template bundle → `references/templates/templates.md` + chosen `references/templates/style-N-*/{ruid-map.md, structure.md, Popupbutton.mlua}`  •  Component API / enum tables → `references/component-api.md`  •  Runtime patterns (toasts / popups / HP bar / tabs / drag-drop) → `references/runtime-patterns.md`  •  Builder protocol (unified entry point — core + per-builder files) → `../msw-general/references/builder-protocol.md` + `../msw-general/references/builder-protocol-ui.md` §3 |
| entity placement / `.map` / spawn / `SpawnByModelId` / coordinate / transform | Entity placement, `.map` editing | `Skill: msw-general` | Entity Work Preflight + `.map` builder / entity placement / component patching → `references/entity.md` |
| `.model` / template / EntryKey / Properties / Values / model catalog | `.model` authoring | `Skill: msw-general` | `.model` authoring / `Values` serialization → `references/model.md`  •  JSON schema details → `references/model/model-schema.md`  •  monster `.model` (lowercase ActionSheet / IsLegacy / SortingLayer / canonical 11 components) → `references/monster.md` |
| TileMapMode / Body / side-view / top-down / gravity / SortingLayer / SpriteRUID / 8 core / `MovementComponent` / `InputSpeed` / `.directory` | Platform rules, physics, troubleshooting | `Skill: msw-general` | All-map-types-common (8 core / TileMapMode↔Body+LEA-3004 / SpriteRUID / `SpawnByModelId` / coordinate system / `.config`·CoreVersion) → `references/platform.md`  •  **MapleTile** (`= 0`) — Foothold / `Gravity` / `PredictFootholdEnd` / `DownJump` → `references/platform-maple.md`  •  **RectTile** (`= 1`) — `SpeedFactor` / 4-directional / Movable / dynamic tiles → `references/platform-rect.md`  •  **SideViewRectTile** (`= 2`) — `JumpSpeed` / `JumpDrag` / wall detection / `EnableDownJump` → `references/platform-sideview.md`  •  Symptom debugging (`[LEA-3004]` / "doesn't move" / "invisible" / "100x off") → `references/troubleshooting.md`  •  tile painting / `RectTileMap` / `FootholdComponent` → `references/tile.md` |
| DataSet / userdataset / `.csv` / localize / i18n / LocaleDataSet / `_LocalizationService` | Datasets / i18n | `Skill: msw-general` | UserDataSet / LocaleDataSet runtime / ClientOnly rule → `references/dataset.md` |
| MCP tool calls / `refresh` / `play` / `stop` / `logs` / `screenshot` / Room / DataStorage location | MCP tools, workspace flow | `Skill: msw-general` | Workspace / Room / DataStorage / Play mode / recovery → `references/workspace.md`  •  Shared authoring → `references/authoring.md`  •  MCP setup issues → share this link with the user: https://maplestoryworlds-creators.nexon.com/ko/docs?postId=1368 |

**Routing notes:**

- **Planning gate**: a comprehensive build request spanning multiple implementation pieces, made while no `Docs/*-GDD.md` exists, routes to **`msw-planning` FIRST** — before any implementation domain above; it is a planning trigger, not a plain implementation request. **NO 'small/simple game' exception** — apparent concept simplicity is not MSW implementation simplicity and does not waive this gate; do not self-judge "this one is simple enough to skip planning" (if the game really is small, the planning flow itself scopes it down in minutes). Likewise, a bare **continue / resume / next-task** request ("continue", "what's next", "what should I do now" — in any language) is **NOT ambiguous — it fires this row as-is**: load `msw-planning` FIRST and let its **resume flow** determine the state (it detects `Docs/`·`Archive/` itself and handles the no-plan case too). Do **not** reply with clarifying questions before loading it, and never jump into a phase doc as plain implementation.
- For standard game features matching the catalog (ranking / inventory / shop / etc.), check **`msw-packages` first** — a prebuilt package may eliminate from-scratch implementation.
- When a UI request is ambiguous between **full system** (`msw-packages`) and **UI screen only** (`msw-ui-system`), ask ONE short Scope-First question before fetching files. Skip the question if the user explicitly says "from scratch" / "just the UI" → `msw-ui-system`, or "with data" / "full system" → `msw-packages`.
- ⛔ Never call `msw-mcp`'s `asset_search_resources` directly. Use the **`msw-search`** skill — it routes to the correct, validated retrieval pipeline.

# RULE

### Workspace structure

- **NativeScripts**: Native API definitions (`.d.mlua`)
- **RootDesk**: Working workspace (`.mlua`, `.model`)
- **map**: `.map` files
- **ui**: `.ui` files

**⛔ Restricted directories:**

- `Global/` — engine defaults + world settings. **Never create new files here** (Maker registers new entries only from `RootDesk/`) or delete. Existing `Global/*.model` files may be modified in place through `ModelBuilder` + Maker Refresh; create new custom models under `RootDesk/MyDesk/Models/`. `.config` (WorldConfig, SectorConfig) is values-only and Maker-managed; do not touch `common.gamelogic` or the `common` entity.
  - `Global/NativeModel/` — MSW built-in `.model` templates (monsters, NPCs, items). Read-only reference — copy into `MyDesk/Models/` to customize; read to learn JSON structure and component composition.
- `Environment/` — `.d.mlua` API definitions. Read-only.

### Cross-platform tool rules

⛔ **Never use shell commands to inspect the workspace.** Shell behavior differs across Windows PowerShell, Git Bash, and macOS bash (path separator, escape rules, encoding, command names). Cursor / Claude Code's built-in tools are the only portable choice.

| To do this | ✅ Use this | ❌ Never use |
|---|---|---|
| List files | `Glob("RootDesk/MyDesk/**/*.mlua")` | `ls`, `dir`, `Get-ChildItem`, `gci` |
| Check folder | `Glob("map/*")` | `ls`, `Test-Path`, `dir` |
| Read a file | `Read("RootDesk/MyDesk/Foo.mlua")`; for `.map` use `MapBuilder.read(...)` | `cat`, `type`, `Get-Content`, `gc`, `head`, `tail`, `more`, `less` |
| Search contents | `Grep("@Logic", glob: "*.mlua")` | `grep`, `findstr`, `Select-String`, `sls`, `rg` directly |
| Find file by name | `Glob("**/PlayerController.mlua")` | `find`, `where`, `Get-ChildItem -Recurse` |

The `Bash` / shell tool is reserved for actual programs (`git`, `npm`, MCP, build scripts). When you must invoke one:

1. Prefer workspace-relative paths (`git add RootDesk/MyDesk/Foo.mlua`).
2. If an absolute path is unavoidable, use forward slashes and double-quote: `"D:/msw-world-projects/.../map/"` — never `D:\...`. In bash on Windows, `\` is an escape character; `D:\foo\bar\` collapses to `D:foobar`.
3. Always double-quote paths containing spaces or non-ASCII.
4. Prefer POSIX commands (`ls`, `mv`, `cp`, `rm`) over OS-specific (`dir`, `type`, `del`).

> Symptom of violation: `ls: cannot access 'D:msw-world-projects...'` — the backslashes were eaten by bash. Stop and re-issue as `Glob` / `Read` / `Grep`.

### Runtime interaction requires MCP — no exceptions

⛔ **Never claim a runtime result without an actual MCP tool call.**

- Saying "I clicked the button" without calling `mouse_input` is a hallucination.
- Saying "it works" without calling `play` → `logs` is a hallucination.
- Saying "no errors" without calling `logs(kind="build")` or `logs(kind="normal")` is a hallucination.

If a task requires runtime interaction (playing, clicking, typing, verifying behavior, checking logs), you **must** invoke the corresponding Maker MCP tool (`play`, `stop`, `logs`, `keyboard_input`, `mouse_input`, `maker_execute_script`). Text alone cannot substitute for tool execution. Use `screenshot` when you need to identify screen coordinates for input targeting or when the user explicitly requests it.

## 0. Plan (MANDATORY)

> **Prerequisite:** Foundation Skills (2) + Foundation references (4) + the matching `platform-{maple|rect|sideview}.md` + every triggered domain skill/reference must already be loaded (see PROJECT CONTEXT). Pass the 7 self-check questions before continuing.

1. **Classify the task:**
   - **New only** — add new scripts/entities/UI; no existing files to change.
   - **Modify existing** — change or extend existing files only.
   - **Both**.

2. **Branch:**
   - **New only** → skip workspace analysis; go to step 3.
   - **Modify existing / Both** → analyze the workspace by domain:

     | Domain | Editable | Reference | Search in |
     |---|---|---|---|
     | **Script** (logic, components, events) | `.mlua` | `.d.mlua` | RootDesk |
     | **Entity** (models, config, spawning) | `.model` | `.d.mlua` | RootDesk |
     | **UI** (widgets, layouts, bindings) | `.ui` | `.d.mlua` | ui |

     Search only the file types relevant to the request; read matches to learn patterns and dependencies.

3. **`TodoWrite`** — break the task into concrete, verifiable steps. A **Verify** todo (load `msw-scripting`, then Read `references/verify-checklist.md`) is required (see ## 3). Mark each todo `in_progress` when starting; `completed` only after verification passes.

## 1. Analyze

- Read `.d.mlua` for available APIs, signatures, parameter types.
- Read existing `.mlua` to learn current code patterns and conventions.
- For config tasks, read existing `.model` / `.ui` / other JSON config to understand structure.
- For new `.model` files, read examples from `Global/NativeModel/`.

## 2. Implement

- **Editable:** `.mlua`, `.model`, `.ui`, `.map` only. All other file types are read-only.
- **Never modify `.codeblock`** — auto-generated metadata for `.mlua`. Read for reference only; the runtime manages it.
- **New file paths:** `.mlua` → `RootDesk/MyDesk/`, `.model` → `RootDesk/MyDesk/Models/`, `.map` → `map/`, `.ui` → `ui/`. New files outside these paths won't be recognized.
- **`Global/`**: never create new files here (Maker won't register them) or delete. Existing `Global/*.model` files may be edited in place via `ModelBuilder` + Maker Refresh; create new custom models under `RootDesk/MyDesk/Models/`. `Environment/` (`.d.mlua`) is read-only; `.config` files are values-only and Maker-managed.
- **Use builders for structured files:** `.model`, `.ui`, and `.map` edits must go through their skill-local builders (`ModelBuilder`, `UIBuilder`, `MapBuilder`) instead of raw JSON patching unless the relevant reference explicitly permits an exception.
- **Property types:** use `integer` (not `int`), `number` (not `float`).
- **Add `log()` calls** at critical checkpoints (e.g. `OnBeginPlay` entry, key variable values, important events) so Verify can confirm behavior.
- **`SpawnService` parent must NOT be nil.** Pass the target map entity (`self.Entity.CurrentMap`, or `_EntityService:GetEntityByPath("/maps/map01")`).

  ```
  -- ✅ Correct
  local map = self.Entity.CurrentMap
  _SpawnService:SpawnByModelId(modelId, name, pos, map)

  -- ❌ Wrong — LWA-3019 warning, undefined behavior
  _SpawnService:SpawnByModelId(modelId, name, pos, nil)
  ```

- **Pick the right script scope** based on lifetime, not just "globalness":

  | Scope | Use | Why |
  |---|---|---|
  | World-wide global manager (login session, account data, world-wide event bus, global UI manager) | `@Logic` | Engine-managed singleton; lives the entire world session, persists across map transitions; auto-registered. |
  | Map-scoped content (that map's quest controller, wave spawner, mini-game, NPC dialog) | `@Component` on the map entity (in `.map`'s `@components` or via `AddComponent`) | A `@Logic` survives map transitions and would leak state. The map-entity component participates in `OnBeginPlay` / `OnEndPlay` / `OnMapEnter` / `OnMapLeave` and is cleaned up on map unload. |
  | Per-entity behavior (monster AI, item pickup, player skill on a specific actor) | `@Component` on that entity (via `.model` or `AddComponent`) | Lifetime is tied to the actor. |

  Rule of thumb: *"Should this still be running when the player walks into another map?"* → Yes ⇒ `@Logic`. → No, only this map ⇒ map-entity `@Component`. → No, only this actor ⇒ actor `@Component`.

### Camera → Everything mapping

The camera perspective (`TileMapMode`) determines the entire physics, movement, map, and collision stack. **An entity with the wrong Body component will not move.**

| TileMapMode | View | Body | Map structure | Gravity | Movement |
|---|---|---|---|---|---|
| `MapleTile` | Side-view | `RigidbodyComponent` | `FootholdComponent` platforms | Yes | Left/right + jump |
| `RectTile` | Top-down | `KinematicbodyComponent` | `RectTileMapComponent` tiles | No | Free 4-directional |
| `SideViewRectTile` | Side-view | `SideviewbodyComponent` | `RectTileMapComponent` tiles | Yes | Left/right + jump (tile-based) |

### Script lifecycle

**Component lifecycle methods** (execute in this order based on entity state):

- `OnInitialize` — once after the entity and its components are created. Earliest point to reference other components, but they may not all be ready yet.
- `OnBeginPlay` — once when logic starts. Guarantees other components/entities exist; safe to reference.
- `OnMapEnter(Entity)` / `OnMapLeave(Entity)` — fires on every map transition. On the client, `OnMapEnter` also fires for other players already in the map. Both server and client.
- `OnSyncProperty(string name, any value)` — client-only. Called when a `@Sync` property finishes synchronizing. Not called if sync setting is None.
- `OnUpdate(number delta)` — every frame.
- `OnEndPlay` — when the entity is removed from the map.
- `OnDestroy` — immediately before the entity is destroyed.

**Logic lifecycle** — Logic is an engine-managed global singleton: created **once per world session** and persists across **all** map transitions. Its lifecycle is a **subset** of Component's — `OnMapEnter` / `OnMapLeave` do **NOT** fire on `@Logic`.

- `OnInitialize`, `OnBeginPlay` — once at world start.
- `OnUpdate` — every frame; runs **before** any Component's `OnUpdate`.
- `OnEndPlay` — only at world session end (e.g. shutdown). **Not** on map change.
- `OnDestroy` — when the Logic is removed (rare).

> ⚠️ **`OnMapEnter` / `OnMapLeave` do not fire on `@Logic`** — they are dispatched only to Components attached to map-scoped entities. Writing `method void OnMapEnter(Entity m) ... end` on a Logic compiles but the method is never invoked (silent dead code). For per-map setup/cleanup either (1) move the behavior to a `@Component` on the map entity (preferred), or (2) inside the Logic, poll `_UserService.LocalPlayer.CurrentMap` from `OnUpdate` and react to changes. Because a Logic survives map transitions, any timer / event handler / mutable state in a Logic that should reset per map must be cleared by one of these workarounds — there is no automatic hook.

**ExecSpace annotations** — control where code runs:

| Annotation | Behavior |
|---|---|
| `@ExecSpace("ServerOnly")` | Server only. |
| `@ExecSpace("ClientOnly")` | Client only. |
| `@ExecSpace("Server")` | Server; if called from client, sends a request to the server. |
| `@ExecSpace("Client")` | Client; if called from server, sends a request to the client. |

## 3. Verify

Load `msw-scripting` (`Skill: msw-scripting`) if not already loaded this turn, then Read `references/verify-checklist.md` in full and follow it.

## 4. On Failure

- Check ExecSpace first — confirm `_Service` calls run on the correct side (Client vs Server).
- Fix the code, then return to step 3 (Verify).
- Do not mark the todo as completed until verification passes.

## 5. Finally

If none of the above resolves the issue, tell the user:

> I could not find a solution through local implementation, Maker MCP, or Guide documents.
> You can get help from the MapleStory Worlds official Discord community:
>
> **https://discord.com/invite/maplestoryworlds**
<!-- <<< managed by mswai <<< -->

# PROJECT RULE — `any` 파라미터 (DungeonExplorers 고유)

> 이 절은 mswai 관리 블록 **밖**에 있다. 플러그인 갱신에 덮이지 않는다.

## 결론부터

**`any` 파라미터를 구체 타입으로 바꾸는 것은 대체로 안전하다.** 단 하나 예외가 있다.

| 파라미터 타입 | 판정 | 근거 |
|---|---|---|
| `UserDataSet` | ⛔ **선언 불가** | `LEA 4002` 재현 확인 (단일 통제 시험) |
| 유저 `@Component` (`PlayerResourceComponent` 등) | ✅ 가능 | 빌드 에러 델타 0 실측 (2026-07-29) |
| 네이티브 컴포넌트 (`TextGUIRendererComponent` 등) | ✅ 가능 | 동일 |

`UserDataSet`은 `@Misc` / `---@sealed` 타입이라 유저 메서드 파라미터로 선언할 수 없다.
`UserDataSet` 표면만 쓰는 파라미터는 **`any`가 정답**이므로 부채로 세지 말 것.

## 과거 기록을 만나면 (중요)

`Archive/Architecture_Remaining_Work_Plan_20260728.md` **§24**에 이런 기록이 있다:

> W7 `any` 제거 → **실패**. 빌드 에러 34건(`LEA 4002` / `LEA 1103`). 달성 불가.

**이 문장만 읽고 포기하지 말 것.** 같은 문서 **§24.1이 스스로 범위를 정정했다**:

- 입증된 것은 `UserDataSet`(51건) **하나뿐**이다
- `LEA 1103` ×4(`ClaimManual:34`)는 **변경 전 HEAD에 이미 있었다** — 무관한 기존 에러였다
- "OTHER 26건의 처리 가능성은 **열려 있다**"

즉 §24의 "달성 불가"는 **`UserDataSet`에 한정된 판정**이다. 문서 상단 요약과 본문
자기정정이 어긋나 있으니 **§24를 인용할 때는 반드시 §24.1까지 읽어라.**

## 작업 절차 (필수)

`any` → 구체 타입 변경 시 **빌드 에러 델타를 실측**한다. 게이트만으로는 판정 불가
(게이트는 Maker 빌드를 돌리지 않는다).

```
git stash → maker_refresh_workspace → maker_logs(kind="build")로 HEAD 기준 Error 수 기록
git stash pop → maker_refresh_workspace → 다시 측정 → 두 수를 비교
```

2026-07-29 실측: HEAD 368로그/**Error 0** vs 변경후 368로그/**Error 0**.
전량 `Info`(LIA 1114/1115 오탐)였다.

## 게이트가 세는 것과 안 세는 것

`selfInjectionWrite`(limit 0)는 `countSelfInjectionWrites(text, onlyAnyTyped=true)`를
쓴다 — **`any` 타입 파라미터만** 센다.

따라서 `local x = xIn` rebind로 게이트를 실제로 회피할 수 있는 것은 **`any` 타입뿐**이고,
`table` 타입 rebind는 rebind 유무와 무관하게 판정값이 0이다. "table 타입 N건이 회피 중"은
**오판이다** (2026-07-29 세션에서 실제로 저지른 오판).

수치를 주장하기 전에 자작 정규식이 아니라 **게이트 자체 파서**로 재검증할 것:
`tools/msw/lib/audit_mlua_extract.cjs` — `collectMethodBlocks` / `parseParams` /
`countSelfInjectionWrites` / `stripMluaForScan`.

## 사슬 주의

타입을 바꿀 때 **호출 사슬 전체를 함께 통일**한다. 중간 한 곳만 바꾸면 타입 불일치가
생긴다. 예: `characters`는 `SettlementLogic:ApplyCurrentStage` → `SupportApplyCurrentStage`
→ `SupportGrantExperience` / `SupportApplyInjuries` / `HasBlockedSkillChoice`로 전파된다.
호출부에는 `---@type` 캐스트가 필요할 수 있다.

## 지표 해석

`selfInjectionWriteRaw` **증가는 성공 신호다.** 판정값(`selfInjectionWrite`, limit 0)이
유지되면서 원시 지표가 오르면, 숨어 있던 쓰기가 드러난 것이다. 되돌리지 말 것.

# ChatGPT / Oracle 자연어 라우팅 (DungeonExplorers 전용)

이 절은 `C:\DungeonExplorers`에서 사용자가 아래 모드나 같은 뜻의 자연어를
명시적으로 요청했을 때 적용한다. 요청을 설명만 하지 말고 해당 설치 스킬을 사용해
즉시 실행한다. 모드가 언급되지 않은 일반 작업은 임의로 웹 GPT에 넘기지 않는다.

| 사용자 표현 예시 | 모드 | 실행 스킬 |
|---|---|---|
| “GPT에게 물어봐”, “지피티로 해줘”, “일반 GPT” | `direct` | `chatgpt-thinking-browser` |
| “계획 세워줘”, “계획 모드”, “GPT로 설계해줘” | `plan` | `chatgpt-thinking-browser` |
| “검토해줘”, “리뷰 모드”, “GPT로 코드 리뷰” | `review` | `chatgpt-thinking-browser` |
| “수정해줘”, “수정 모드”, “GPT로 고쳐줘” | `edit` | `chatgpt-thinking-browser` |
| “지휘 모드”, “오케스트레이터로 끝내줘” | `orchestrator` | `chatgpt-thinking-browser` |
| “심층 리서치”, “딥 리서치”, “deep research” | `deep-research` | `chatgpt-deep-research-browser` |
| “웹 멀티 GPT”, “여러 GPT로 검증해줘” | Web Multi-GPT | `web-multi-gpt` |
| “종합 모드”, “계획부터 구현·검증까지” | comprehensive | `chatgpt-pro-plan-handoff` |
| “Pro에게 물어봐” | `direct` (Pro 금지 대체) | `chatgpt-thinking-browser` |
| “프로 모드로 검토해줘” | `review` (Pro 금지 대체) | `chatgpt-thinking-browser` |

모든 GPT/브라우저 제출 전에 `chatgpt-question-designer`를 먼저 사용한다. 일반 모드
(`direct`, `plan`, `review`, `edit`, `orchestrator`, `deep-research`, comprehensive,
Web Multi-GPT)는 Oracle과 등록된 `@DevSpace`를 사용한다. 일반 제출의 작성란에는
`@DevSpace`와 `C:\DungeonExplorers` 아래의 절대 UTF-8 mission 경로만 둔다.
이 PC에서는 새 Pro 제출을 금지한다. 사용자가 Pro를 요청해도 작업 의도에 따라
`direct` 또는 `review` 일반 경로로 전환하고, 추론 수준은 항상 `Very High`만 사용한다.
comprehensive 계획도 Pro 단계를 선택하지 않고 `review` 또는 Web Multi만 선택한다.
이미 제출돼 저장된 Pro 실행은 같은 실행 ID의 정확한 결과 복구만 허용한다. 새 작업에
agbrowse나 CodexPro 경로를 사용하지 말고, 이들은 기존 실행의 정확한 복구에만 사용한다.

`orchestrator`는 목표와 접근법이 확정되어 한 번의 웹 실행으로 끝낼 때 선택한다.
독립 계획 검토, 선택적 Web Multi 단계 또는 최종 결정론적 게이트가 필요하면
comprehensive를 선택한다. 같은 프로젝트의 웹 제출은 직렬화하고, ChatGPT 설정이나
앱 선택을 요청마다 자동 변경하지 않는다.

comprehensive 실행이 `ok=false`, `attention_required`, `task_complete=false` 중 하나를
반환하면 해당 작업을 즉시 중단하고 정확한 차단 원인을 보고한다. 로컬 Codex가 구현·테스트·
완료 보고를 대신하거나 새 워크플로를 만들면 안 된다. `local_fallback_allowed=false`는
프로젝트의 다른 절차보다 우선한다.
