# LiveAuto repeated-body storage candidate — read-only source review

Scope: narrow, lossless ActiveRun/live-checkpoint main-body reduction. No product/tool implementation was made by this review. No new DB key, Get, cleanup/GC, seed replay, CSV lookup, or current rival generator is part of the proposed representation.

Source anchors reviewed:

- `RootDesk/MyDesk/Exploration/Application/LiveAutoExplorationApplicationLogic.mlua` SHA-256 `A0ED24B1C4F76F0BC499C0D5520608DEB33E4082A9D558696BDA7E6EB3198491`
- `RootDesk/MyDesk/Exploration/Auto/Domain/AutoExplorationSimulationLogic.mlua` SHA-256 `34814781BE999FA677AB2FEEC92CA759617D82E7921174EA1E61FF3DA8BE8C5E`
- `RootDesk/MyDesk/Exploration/Domain/ManualExplorationRunDomainLogic.mlua` SHA-256 `ED9A727AA12936528AD14E723BFECC957C5DBD2B5987307C131AEEF68D942498`
- `RootDesk/MyDesk/Exploration/Domain/ExplorationFrozenLayoutSupportLogic.mlua` SHA-256 `58B6E71F9E4E8DAF1F4C71ADC2CCE970CCDD41C652F6E7640D8B1BD9187D639C`
- `RootDesk/MyDesk/Exploration/Application/ExplorationSettlementApplicationLogic.mlua` SHA-256 `0F77EF72840C36B7496E16EA955F49EAE6ABCFA486F84FA67034007D548357C0`
- `RootDesk/MyDesk/Shared/Storage/AutoSnapshotRetentionLogic.mlua` SHA-256 `EFA5415727C9E31C0A49125E2C68DAAA65E7D671649107E586637D4EDC939036`

## Candidate 1 — exact intra-main rival combatant reuse

Known construction equality:

1. `CreateFrozenSession` obtains `normalized = NormalizeRivalRoster(seed, rivalRoster)` and passes `normalized.parties` directly as `rivalSnapshots` into `CreateRunWithGraph` (`AutoExplorationSimulationLogic.mlua` around 772-814).
2. `SupportBuildRunParties` maps run rival `P02` to `rivalSnapshots[1]`, `P03` to `[2]`, etc.; its input snapshots are `rival.combatants`, then it immediately deep-copies those snapshots before placing them in the run party (`ManualExplorationRunDomainLogic.mlua` 236-246).
3. The same builder copies `sourceKind` into the run party and copies the rival `snapshotId` into the run party (`ManualExplorationRunDomainLogic.mlua` 239, 258-271).
4. Therefore each rival actually admitted into the run starts with value-equal but independently copied `normalized.parties[i].combatants` and `run.parties[run.partyOrder[i+1]].snapshots`.
5. This is not limited to `USER_SNAPSHOT`: generated rivals also carry a persisted `snapshotId` (`generated:<seed>:<index>`), `sourceKind="GENERATED"`, and `combatants`, and traverse the same rival-to-run deep-copy boundary. The compact writer can therefore consider every admitted rival row, but it still decides only from the two already-present stored values and their persisted identity fields; it never regenerates a generated rival from that ID/seed.

Known equality breakers / writer fallback conditions:

- Mutation `rivalBuff` scales each non-player run party snapshot to 125% after construction (`AutoExplorationSimulationLogic.mlua` 342-346). Those rows are not equal and must remain full.
- Compatibility HP repair can replace a missing/empty `party.snapshots` from an explicit fallback (`ExplorationPartyHpDomainLogic.mlua` 224-254). A later PrepareSession must compare the resulting current values again.
- A run may use fewer rival parties than `normalized.parties` contains. Any normalized row without an exact current run-party counterpart remains full.
- Championship/shared-round or future shapes need no special trust: exact equality plus identity checks decide per row. If equality is false, comparison exceeds its bound, mapping is ambiguous, or identity differs, store the original row unchanged.

Proposed stored marker, replacing only an exactly duplicated `combatants` value:

```text
combatants = {
  schemaVersion = 1,
  storageKind = "LIVE_RUN_PARTY_SNAPSHOTS_V1",
  partyId = "P02"
}
```

The rest of each normalized rival row stays byte-logically present: `sourceKind`, `snapshotId`, ownership/team fields, strategy/directive fields and any future unknown fields are preserved. Mixed rows are valid: some `combatants` may be markers and others remain full arrays.

Restore checks before expansion:

- marker has exactly the supported marker fields/version/kind;
- referenced party exists in `run.parties`, is not the player party, and occurs at the expected `run.partyOrder[i+1]` position;
- normalized rival `sourceKind` equals run-party `sourceKind`;
- when the normalized rival has a non-empty `snapshotId`, it equals run-party `snapshotId`;
- referenced `runParty.snapshots` is a table;
- restore with `_AsyncSnapshotLogic:CopyValue(runParty.snapshots)`, never direct table aliasing.

This creates two independent logical trees again before any game consumer sees the session. A malformed marker fails closed as checkpoint invalid. Legacy checkpoints with ordinary `combatants` require no migration or rewrite.

## Storage/read boundaries that must understand the representation

- **Writer / physical main:** `PrepareSession` deep-copies the non-run session and `session.run` into `stored`, then `WritePreparedSession` saves `prepared.value` (`LiveAutoExplorationApplicationLogic.mlua` 123-156). Compact only `stored` after both copies exist; never mutate live `session`.
- **Inline writer:** `SaveSessionForJob` calls the same `PrepareSession`, encodes its value, validates the inline body, and may embed it in PendingJobs (`LiveAutoExplorationApplicationLogic.mlua` 176-235). The same compact representation therefore covers inline and separate-main modes without a second format.
- **Inline validation/externalization:** `PendingJobComponent.PrepareInlineCheckpointsForPersistence` and `ValidateInlineCheckpoint` call `DecodeInlineCheckpoint` before retaining/externalizing an inline body (`PendingJobComponent.mlua` 700-800). The decoder must recognize the marker as valid storage form without I/O.
- **Cold inline reader:** `LoadSession` calls `DecodeInlineCheckpoint` on inline bodies (`LiveAutoExplorationApplicationLogic.mlua` 410-431).
- **Cold physical reader:** `LoadSession` calls `ExplorationCheckpointStorageLogic.Load` for a physical main and therefore also needs the same expansion helper before session validation/cache publication (`LiveAutoExplorationApplicationLogic.mlua` 427-497).
- **Cache/response/advance:** cache `value` must contain the fully expanded logical session. `LoadSession` already returns another deep copy; gameplay should never see storage markers.
- **Takeover:** `Execute` obtains the session only through `LoadSession`; `TakeOver` then places `session.run` into ActiveRun through `BuildRun` (`LiveAutoExplorationApplicationLogic.mlua` 606-608, 706-778). Central expansion means no takeover-specific compact format.
- **Settlement:** live ClaimAuto gets the session through `LoadSession` and passes `session.normalized` to `BuildFrozenSimulationResult` (`ExplorationSettlementApplicationLogic.mlua` 365-379). It therefore requires expansion before this point.
- **Archive:** `AutoSnapshotRetentionLogic.BuildArchiveRecord` uses the frozen dispatch snapshot for detailed input and `simulation.run` for replay state; it does not directly consume a compact live checkpoint (`AutoSnapshotRetentionLogic.mlua` 81-122). If LoadSession expands before settlement, archive code needs no marker branch.
- **Delete/cleanup:** DeleteSession loads the session only to discover existing replay references. No new key/reference is introduced by this candidate, so replay cleanup/GC semantics are unchanged.

## <=100-line implementation shape

```text
1  IsExactValueEqual(a,b,budget,depth): bounded deep comparison; false on budget/depth/type mismatch.
2  CompactRepeatedCombatants(stored):
3    if normalized.parties/run.parties/run.partyOrder malformed -> return stored unchanged.
4    for i,rival in ipairs(normalized.parties):
5      partyId = run.partyOrder[i+1]; party = run.parties[partyId].
6      require partyId != playerPartyId, identity/sourceKind match, optional snapshotId match.
7      if exactEqual(rival.combatants, party.snapshots):
8        rival.combatants = {schemaVersion=1,storageKind=RUN_PARTY_REF,partyId=partyId}.
9      end
10   return stored.
11 ExpandRepeatedCombatants(value):
12   legacy ordinary combatants -> unchanged.
13   for each marker: validate exact marker shape/version and expected run.partyOrder mapping.
14   validate run party/sourceKind/snapshotId/snapshots table.
15   rival.combatants = CopyValue(runParty.snapshots).
16   on any invalid marker return CHECKPOINT_INVALID; never regenerate.
17   return full logical value.
18 PrepareSession: preserve current replay binding/copy behavior; compact `stored` only at the end.
19 DecodeInlineCheckpoint: decode + marker structural/identity expansion before returning decoded value.
20 LoadSession physical branch: apply the same expansion after checkpoint Load and before validation/cache.
21 Cache only expanded values; return existing CopyValue(cached.value).
22 No DB key, Get, List, Delete, GC, seed, CSV, DataService, rival generator, or graph generator call added.
```

The actual code can remain well below 100 lines if the existing bounded replay equality helper is generalized/reused; if not, copy the same depth/item-budget behavior locally rather than broadening equality semantics elsewhere.

## Lower-priority graph/layout overlap

`run.graph` repeats topology derivable in some current snapshots from `run.frozenNodeLayout` plus `graph.edgeOrder`/`startOrder`: `activeNodes`, `adjacency`, `nodeOrder`, and `nodeCount`. The existing host candidate code reconstructs these through `BuildGraphFromLayoutSnapshot`. However that support method returns `layout.graph` verbatim whenever a graph with adjacency is supplied, so source inspection alone does not prove every persisted graph is the canonical derivation of the other frozen fields. Do not remove these fields until the writer builds the proposed reconstruction and exact-compares it to the current graph for the measured production-shaped samples. A versioned inline marker could then be considered with the same full fallback rule.

`frozenEncounterLayout` is not a safe repeated-body candidate from source alone: graph/node rows reference encounter IDs but do not contain the full encounter bodies. `frozenNodeLayout` also carries node properties that are not all present in graph topology. Neither should be regenerated from seed/CSV/catalog on cold read.

## Historic fixed-input measurement (comparison only)

The immutable `frozen_host02` candidate probe was executed once as a cheap historical shape check; it is not current x4 acceptance evidence. Its first-MOVE baseline was 8,883 stored main bytes / 3 credits and 10,991 whole-PendingJobs bytes / 3 Set credits. It found one exact rival combatant duplicate (`fixture-rival` -> `P02`) of only 72 plain JSON bytes. Even the much broader old `normalized-run-snapshot-current-generator` transform projected 9,315 whole-PendingJobs bytes, still 3 credits. Graph rebuild alone projected 10,680 bytes, also 3 credits. The only old candidate that reached the 2-credit whole-owner tier used an external dispatch reference and one extra cold Get, which is outside the preferred zero-extra-I/O design.

Historical evidence: `historic_root02_live_payload_candidate01.json`. These values support waiting for current timed initial/mid/end field weights before adding a new storage marker.

## Measurement gate

No credit saving is claimed by this source review. The candidate is worth implementing only if the strict frozen timed-flow samples show enough exact-equal duplicated combatant bytes to reduce the **actual encoded ActiveRun / whole PendingJobs Set credit boundary**. Report initial/mid/end marker overhead and encoded bytes, not plain-JSON duplicate size alone. If it does not cross a 4,000-byte credit boundary in the x4 workload, keep it as a measured no-op candidate rather than adding format complexity.
