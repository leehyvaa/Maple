# Design Pattern Audit

## Dependency rule

DungeonExplorers uses a one-way dependency flow:

`UI / Client Presenter -> RPC Gateway -> Application Service -> Domain Component / Domain Logic -> Repository / Persistence`

Lower layers must not reference a concrete UI controller or RPC component. Cross-screen navigation and replay presentation use a local event contract instead of sibling UI calls.

## Applied patterns

| Area | Pattern | Implementation |
|---|---|---|
| Player RPC boundary | Facade / Gateway / Anti-Corruption Layer | `GameRequestBridgeComponent` owns caller authentication and the single client result contract. It delegates use cases instead of implementing domain rules. |
| Auto exploration and lifecycle | Application Service | `M2JobApplicationLogic` coordinates domain components, dirty domains, transaction timing, and response envelopes. |
| Growth and skill choice | Application Service | `M2GrowthApplicationLogic` coordinates character aggregate mutations and persistence registration. |
| Alliance and season | Application Service | `M2EndgameApplicationLogic` hides global shared-storage operations from the RPC gateway. |
| Master content | Repository | `M2MasterDataRepositoryLogic` is the read boundary for UserDataSet-backed content and policy values. |
| Player persistence | Unit of Work | `PlayerSaveCoordinatorComponent` tracks domain generations and commits dirty domains. |
| Persistence mapping | Registry / Data Mapper | `M2PersistenceDomainRegistryLogic` is the only persistence helper that knows all concrete saved domain components. |
| UI ownership | State + Coordinator | `M2UIScreenStateLogic` owns exclusive screen state; `M2UIScreenCoordinatorLogic` routes parent-level navigation. |
| UI messaging | Observer / Mediator | `M2UIPresentationEvent` is sent through the LocalPlayer event bus and consumed with declarative `@EventSender("LocalPlayer")` handlers. |
| Combat playback | Command Replay / Director | `M1VisualReplayDirectorLogic` consumes immutable replay cues and publishes presentation commands. |
| Combat formulas | Strategy-like policy boundary | `CombatFormulaLogic` and master-data rules are consumed by headless simulation rather than embedded in UI animation code. |

## Audit metrics

- Before this audit: 74 scripts, 93 direct user-script dependency edges, 0 dependency cycles.
- After extraction: 76 scripts, 96 direct dependency edges, 0 dependency cycles.
- `GameRequestBridgeComponent` reduced from 716 to 638 lines.
- Direct `GameRequestBridgeComponent -> M2SharedEndgameStorageLogic` dependency was removed.
- Job and growth domain component orchestration moved behind two application services under `RootDesk/MyDesk/Application`.
- Manual `ConnectEvent` / `DisconnectEvent` presentation subscriptions were replaced by official declarative event handlers.

The edge count increased because two explicit application boundaries replaced hidden component lookups. This is intentional: dependency direction is now visible and testable while cycles remain zero.

## Intentional large boundaries

`GameRequestBridgeComponent` still exposes many RPC methods. MSW RPC entry points must live on the player-owned Component so the server can validate `senderUserId` against that Player Entity. Its size is acceptable only while each method remains a thin sequence of:

1. caller validation;
2. one Application Service call;
3. one response-envelope call.

New domain rules, persistence calls, or multi-component transactions must not be added directly to the bridge.

`M1MVPUILogic` remains the largest presentation class because it owns many UUID-bound view elements and animation timers. New combat simulation, persistence, navigation, or domain policy must not be added to it. Future visual expansion should extract a dedicated combat-view object only when the bound UI entities can be migrated together and regression-tested in Maker.

## Rules for new code

1. Put new use-case coordinators under `RootDesk/MyDesk/Application/`.
2. UI controllers may call the RPC Gateway and UI state/coordinator, but not domain components or storage.
3. Application services may call domain components and repositories, but not concrete UI logic.
4. Domain logic must not call Application services, RPC components, or UI logic.
5. Only persistence infrastructure may call `_DataStorageService`.
6. Use events for upward presentation intents; parent coordinators may know child screens, child screens must not know siblings.
7. Re-run the dependency-cycle audit after adding a cross-script reference.
8. Do not physically move existing `.mlua` files solely for cosmetics because Maker owns their paired `.codeblock` registration. Place new files in typed folders and migrate old files only as part of a Maker-verified feature change.

## Size and split policy

- 400 lines: responsibility review.
- 800 lines: extract before adding another feature.
- 1,200 lines: record an explicit split decision.
- 2,000 lines: split by default unless one MSW-owned UI/entity lifecycle would be duplicated.

Line count is a signal, not the boundary itself. Split only along independent state and ownership; never create two Logic classes that mutate the same UUID-bound UI tree or own the same timer set.
