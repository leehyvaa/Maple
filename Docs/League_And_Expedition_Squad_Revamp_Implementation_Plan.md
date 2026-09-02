# League & Expedition Squad Revamp — Implementation Plan

> Scope: HOME league entry repair, strict league/regular squad separation, regular squad count 3→1, UI/data/docs reconciliation.
> Canonical regular squad ID stays `squad-01` for persistence compatibility. League dispatch uses the separate stable ID `squad-league`.

## Goals and invariants

1. HOME `리그 진행하기` always binds to the authored LeagueStartButton and enters the league-owned flow.
2. League roster selection never writes into `data.squads[]` and never changes `activeSquadId`.
3. League owns a separately persisted 3-member formation under `specialFormations.LEAGUE`; dispatch identity is `squad-league`.
4. Manual and auto exploration accept either a regular squad or the league dispatch formation through one server-side resolver, preserving existing eligibility, snapshot, energy, run-lock, pending-job, replay, and settlement rules.
5. An unfinished league match resumes only from league entry. Ordinary Expedition Dispatch never treats `squad-league` as its regular squad card/continue target.
6. League members remain unavailable to ordinary expedition through existing `runLockId` (manual) and PendingJobs membership (auto) eligibility checks.
7. Account regular expedition cardinality becomes exactly one persisted preset. Legacy 3-slot saves migrate to one while repairing `activeSquadId` if it pointed at a removed slot.
8. UI exposes exactly one regular expedition card and one formation action. Authored squad 2/3 UUID entities and localization bindings remain for scene compatibility, but their handlers/previews are removed and they are disabled before presentation; the visible squad 1 row is centered.
9. Existing RAID/Champions 4-member special formations keep their cardinality. League has its own 3-member cardinality rule.

## Implementation checklist

| State | Work item | Verification |
|---|---|---|
| ✅ | Baseline release audit captured before changes | Existing failures recorded for post-change delta comparison |
| ✅ | Repair Headquarters league UUID bindings | Four canonical league UUID bindings added; binding count 77→81 |
| ✅ | Expand squad cardinality catalog and add `LEAGUE` special formation | Manifest exact count 6; regular/league 3-member and RAID/Champions 4-member relationships validated by catalog contract |
| ✅ | Change LeagueApplication to persist `specialFormations.LEAGUE` and return `squad-league` | `SetSquad` no longer appears in LeagueApplication |
| ✅ | Resolve regular/league dispatch squads in shared server boundary | Manual and auto preflight/start paths call `ResolveDispatchSquad()` |
| ✅ | Migrate regular squads 3→1 safely | Missing/trimmed active ID is repaired to retained first regular squad |
| ✅ | Reduce Expedition Dispatch presentation/tutorial/avatar loops to one visible card | Compatibility UUID rows remain authored/bound; 2/3 handlers/previews removed, rows hidden, row 1 centered; localization audit PASS |
| ✅ | Reconcile maintenance regular-preset compatibility surface with one-slot policy | Legacy panels 2/3 hidden; `squad-02`/`squad-03` references removed from Expedition scripts |
| ✅ | Update GDD, appendix, architecture, state matrix, data-edit guide | Contracts updated to regular `squad-01` + league `squad-league` |
| ✅ | Run targeted/static regression gates and compare release audit delta | localization PASS; self-call PASS; diff-check PASS; temporary new SquadData line-budget regression removed |
| ⚠️ | Maker refresh/build/play/log/stop runtime proof | Not executable in this DevSpace session because no Maker MCP tool is exposed; no runtime evidence fabricated |

## Migration contract

- `REGULAR_SQUAD_COUNT` changes from `3` to `1`.
- Existing `data.squads` keeps the first canonical regular record; later records are discarded during `MigrateToCurrent()`.
- If `activeSquadId` references a discarded/missing regular record, migration rewrites it to the retained first squad ID.
- Existing regular ID `squad-01` is preserved; no persisted foreign-key rename is performed.
- `specialFormations` schema version remains 2 and gains an additive `LEAGUE` record, so existing RAID/Champions data is preserved.
- `LEAGUE_MEMBER_REQUIRED=3` is independent from `SPECIAL_MEMBER_REQUIRED=4` used by RAID/Champions.
- Bootstrap validation order is decode → `MigrateDomainPayloads()` → strict `HydrateLogical()/ValidatePayload()`. Legacy 3-slot saves and missing `LEAGUE` records are repaired before strict validation; `ValidatePayload()` therefore remains a current-schema invariant rather than accepting legacy shapes.
- `MigrateToCurrent()` performs a strict post-migration `ValidatePayload()` guard before reporting success, and any defaulted regular-squad `version` marks the payload changed so the repair is persisted.

## Runtime acceptance scenarios

1. HOME → `리그 진행하기` → new LeagueEntry; select 3; start manual; ordinary Expedition shows only regular `squad-01` and does not offer league continue.
2. HOME → `리그 진행하기` while manual league pending → same league run resumes without another ticket.
3. HOME → `리그 진행하기` while auto league pending → same league auto flow resumes without another ticket.
4. HOME → `리그 진행하기` with league settlement pending → LeagueSettlementFlow starts, then returns to LeagueEntry.
5. While league manual/auto is active, its members are unavailable in ordinary expedition selection; unrelated eligible members remain usable subject to the existing global ActiveRun/auto-slot policies.
6. Legacy account with active regular slot 2 or 3 loads successfully and is migrated to one regular slot with `activeSquadId=squad-01` (or the retained first canonical ID).
7. Fresh account bootstraps one regular squad only.
