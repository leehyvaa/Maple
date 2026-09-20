"""Evidence-only source timing adapter for authored live auto exploration.

This module is intentionally narrow.  It observes the existing
``run_authored_live`` workload and advances only its two host clocks.  It never
creates a job, chooses a command, fabricates an ACK, changes RNG/data, or edits
the authored command/result stream.

Current supported mode is the highest-demand non-combat timing envelope:

* every result re-arms the client AUTO_STEP gate at +1.25 s;
* an accepted AUTO_STEP also has the server +1000 ms gate;
* the 0.1 s UI poll quantization and request/render latency are reported but
  deliberately omitted from the driver wait, so this is an upper bound on
  request/commit rate rather than a claim about native frame timing;
* any pending combat replay fails closed until the actual presentation-terminal
  path is modeled.  AUTO_ACK_REPLAY is never issued early by this helper.

The completed-run 1x/2x/4x map replay is a different source path.  There is no
source binding from that 4x selector to live AUTO_STEP scheduling or to the
combat replay director; the report records that distinction explicitly.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
import re
from pathlib import Path
from typing import Any


def _find_root() -> Path:
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "RootDesk" / "MyDesk").is_dir() and (parent / "tools" / "msw").is_dir():
            return parent
    raise RuntimeError("DungeonExplorers repository root not found")


ROOT = _find_root()

# Git blob IDs captured from HEAD c7e2f381e6ca628ec870b5eebd51b71a0dc0de0e.
# Verification is content-only and does not invoke or mutate Git.
EXPECTED_BLOBS = {
    "RootDesk/MyDesk/Exploration/Auto/UI/LiveAutoExplorationUILogic.mlua": "55d27874125e1f0a69b03581931fdcbda411f178",
    "RootDesk/MyDesk/Exploration/Application/LiveAutoExplorationApplicationLogic.mlua": "124e6a228ea0b3e2ff04af49cc8dfbf633474cf6",
    "RootDesk/MyDesk/Exploration/UI/ManualExplorationUILogic.mlua": "23803aace3d0e3b59942b43914af0c05e55b828b",
    "RootDesk/MyDesk/Exploration/UI/ManualExplorationEventPresentationSupportLogic.mlua": "9daa9fbfe465c9be91a3b8ec30bea9076d1c990f",
    "RootDesk/MyDesk/Replay/CombatReplayDirectorLogic.mlua": "b372c29b4e9d4a70df49586b40f0894954c3f96d",
    "RootDesk/MyDesk/Replay/PlacementCombatPresenterLogic.mlua": "3bce2597db142e6d9ccaef754351d52bc7b190c2",
    "RootDesk/MyDesk/Expedition/Presentation/ExpeditionCombatSessionOrchestratorLogic.mlua": "a7b21f9b4b1bb9f122abb27694a0680d579b3dfc",
    "RootDesk/MyDesk/Expedition/UI/ExpeditionPresentationUILogic.mlua": "4f6321471b833558bc1b0b9599256ae277af0378",
    "RootDesk/MyDesk/Exploration/Presentation/ManualExplorationMapGraphPresenterLogic.mlua": "4be31ab315e7d578491755ad8ae7ad73b428b1e4",
    "RootDesk/MyDesk/Shared/UIShell/Screen/UIScreenCoordinatorLogic.mlua": "f5052417e4cb0dd39f92302ff72e0fdfdbb08af5",
    "RootDesk/MyDesk/Shared/UIShell/Screen/UITransitionLogic.mlua": "a7d006302aca7c5b4ef3720df86049b8ec72e5b8",
    "RootDesk/MyDesk/Data/Catalogs/ExpeditionPresentationRuleData.csv": "a70d0871d3bfcc136851e9d40c181e51c3029855",
    "RootDesk/MyDesk/Data/Catalogs/ManualPresentationRuleData.csv": "e0a44a12e738305e1c15205af587565566c103c6",
    "RootDesk/MyDesk/Data/Catalogs/AutoExplorationScalarRuleData.csv": "fe0a5c5db2365c71464af7ed7497ee4b269362da",
    "RootDesk/MyDesk/Season/Domain/CommerceEntitlementDomainLogic.mlua": "a6e8816f40ac26262edf253bfc1d67eebc4e231d",
    "RootDesk/MyDesk/Data/Catalogs/CommerceRuleData.csv": "ca1bdd3e7a990af0b359ca63363fcb3722a00dac",
    "RootDesk/MyDesk/Data/Catalogs/SquadRuleData.csv": "b0fb8534ffb7bd34d672b73cced871ff770898c4",
    "RootDesk/MyDesk/Data/Catalogs/PlayerResourceRuleData.csv": "3bdf52214e2ec87a81d972a9c044a36f7a410425",
}


def _git_blob_id(raw: bytes) -> str:
    # This Windows checkout uses CRLF working-tree bytes for text files while the
    # repository stores LF. Match ``git hash-object <path>``/index semantics so
    # the contract survives checkout EOL conversion without accepting content
    # changes.
    normalized = raw.replace(b"\r\n", b"\n")
    header = f"blob {len(normalized)}\0".encode("ascii")
    return hashlib.sha1(header + normalized).hexdigest()


def _text(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8-sig")


def _csv_number(relative: str, id_field: str, key: str, value_field: str) -> float:
    with (ROOT / relative).open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            if row[id_field] == key:
                return float(row[value_field])
    raise AssertionError(f"missing catalog row {key} in {relative}")


def verify_source_contract() -> dict[str, Any]:
    actual: dict[str, str] = {}
    mismatches: dict[str, dict[str, str]] = {}
    for relative, expected in EXPECTED_BLOBS.items():
        raw = (ROOT / relative).read_bytes()
        digest = _git_blob_id(raw)
        actual[relative] = digest
        if digest != expected:
            mismatches[relative] = {"expected": expected, "actual": digest}
    if mismatches:
        raise AssertionError("source hash drift: " + json.dumps(mismatches, sort_keys=True))

    live_ui = _text("RootDesk/MyDesk/Exploration/Auto/UI/LiveAutoExplorationUILogic.mlua")
    live_app = _text("RootDesk/MyDesk/Exploration/Application/LiveAutoExplorationApplicationLogic.mlua")
    manual_ui = _text("RootDesk/MyDesk/Exploration/UI/ManualExplorationUILogic.mlua")
    combat = _text("RootDesk/MyDesk/Replay/CombatReplayDirectorLogic.mlua")

    client_match = re.search(r"NextStepAt\s*=\s*_UtilLogic\.ElapsedSeconds\s*\+\s*([0-9.]+)", live_ui)
    server_match = re.search(r"job\.nextStepUtcMs\s*=\s*DateTime\.UtcNow\.Elapsed\s*\+\s*([0-9]+)", live_app)
    if client_match is None or server_match is None:
        raise AssertionError("live scheduler timing expression drift")

    client_gate_seconds = float(client_match.group(1))
    server_gate_ms = int(server_match.group(1))
    poll_seconds = _csv_number(
        "RootDesk/MyDesk/Data/Catalogs/ManualPresentationRuleData.csv",
        "ruleId", "POLL_INTERVAL_SECONDS", "value")
    walk_seconds = _csv_number(
        "RootDesk/MyDesk/Data/Catalogs/ExpeditionPresentationRuleData.csv",
        "ruleId", "WALK_RETURN_SECONDS", "value")
    replay_tick_seconds = _csv_number(
        "RootDesk/MyDesk/Data/Catalogs/ExpeditionPresentationRuleData.csv",
        "ruleId", "REPLAY_TICK_SECONDS", "value")

    speed_rows: list[tuple[int, float]] = []
    with (ROOT / "RootDesk/MyDesk/Data/Catalogs/ExpeditionPresentationRuleData.csv").open(
            encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            if row["enabled"] == "true" and row["groupId"] == "REPLAY_SPEED":
                speed_rows.append((int(row["sortOrder"]), float(row["value"])))
    combat_speeds = [value for _, value in sorted(speed_rows)]

    if client_gate_seconds != 1.25 or server_gate_ms != 1000 or poll_seconds != 0.1:
        raise AssertionError("live timing values changed")
    if walk_seconds != 0.72 or replay_tick_seconds != 0.05:
        raise AssertionError("presentation timing values changed")
    if combat_speeds != [0.5, 1.0, 2.0]:
        raise AssertionError("combat replay speed catalog changed")
    for snippet in (
        "if self.AutoReplaySpeed == 1 then self.AutoReplaySpeed = 2",
        "elseif self.AutoReplaySpeed == 2 then self.AutoReplaySpeed = 4",
        "else self.AutoReplaySpeed = 1 end",
    ):
        if snippet not in manual_ui:
            raise AssertionError("completed map replay speed cycle changed")
    if "self.Speed = normalSpeed" not in combat:
        raise AssertionError("combat replay no longer resets to normal speed")

    return {
        "gitBlobSha1": actual,
        "clientResultGateMs": int(round(client_gate_seconds * 1000)),
        "serverAcceptedStepGateMs": server_gate_ms,
        "pollIntervalMs": int(round(poll_seconds * 1000)),
        "completedMapWalkMs": int(round(walk_seconds * 1000)),
        "completedMapReplayIntervalsMs": {
            "1x": int(round(walk_seconds * 1000)),
            "2x": int(round(walk_seconds * 500)),
            "4x": int(round(walk_seconds * 250)),
        },
        "combatReplayTickMs": int(round(replay_tick_seconds * 1000)),
        "combatReplaySpeeds": combat_speeds,
        "live4xBindingFound": False,
    }


def combat_presentation_floor_ms(replay: dict[str, Any]) -> dict[str, Any]:
    """Return the deterministic authored playback floor for one actual replay.

    This is intentionally *not* an ACK permission. Native asset readiness,
    motion callbacks, queued impacts and death presentation can only make the
    real completion later. The value is useful as the fastest source-supported
    demand envelope and as a concrete lower bound that can be paired with a
    native completion observation later.
    """
    cues = replay.get("cues") or []
    if not isinstance(cues, list) or not cues:
        raise ValueError("combat replay requires nonempty cues")
    step_seconds = float(replay.get("stepSeconds") or 0.05)
    if not math.isfinite(step_seconds) or step_seconds <= 0:
        raise ValueError("combat replay stepSeconds must be positive")
    boss = any(str(cue.get("type") or "").upper() == "SPAWN" and cue.get("boss") is True
               for cue in cues if isinstance(cue, dict))
    ambush = replay.get("ambushByPlayer") is True or replay.get("ambushAgainstPlayer") is True
    intro_seconds = 0.9 if boss else (0.85 if ambush else 0.3)

    timed = [cue for cue in cues if isinstance(cue, dict)
             and str(cue.get("type") or "").upper() != "SPAWN"]
    if not timed:
        raise ValueError("combat replay has no timed cue after SPAWN")
    first_tick = int(timed[0].get("tick") or 1)
    last_tick = max(int(cue.get("tick") or 0) for cue in timed)
    # TimerService calls after startDelaySeconds; ScheduleTick authors startDelay=0.
    # BeginReplayAfterIntro positions CursorTick at firstTick-1, so the first timed
    # cue is due immediately on the next engine timer turn and only the gaps
    # between authored ticks consume repeat intervals.
    director_ticks = max(0, last_tick - first_tick)
    director_seconds = director_ticks * step_seconds  # StartReplay resets Speed to authored normal=1.

    winner = str(replay.get("winner") or "")
    if not winner:
        for cue in reversed(timed):
            if str(cue.get("type") or "").upper() == "END":
                winner = str(cue.get("winner") or "")
                break
    outro_seconds = (0.6 if boss else 0.4) if winner == "PARTY" else 1.1
    spawn_by_id = {str(cue.get("unitId") or ""): cue for cue in cues
                   if isinstance(cue, dict) and str(cue.get("type") or "").upper() == "SPAWN"}
    death_overhang = 0.0
    for cue in timed:
        if str(cue.get("type") or "").upper() != "DEATH":
            continue
        spawn = spawn_by_id.get(str(cue.get("unitId") or ""), {})
        avatar = str(spawn.get("team") or "") == "PARTY" or spawn.get("appearance") is not None
        dead_boss = spawn.get("boss") is True
        death_seconds = 1.35 if avatar else (0.60 if dead_boss else 0.35)
        overlap = max(0, last_tick - int(cue.get("tick") or 0)) * step_seconds
        death_overhang = max(death_overhang, max(0.0, death_seconds - overlap))
    post_transition_seconds = 0.01
    total_ms = int(math.ceil((intro_seconds + director_seconds + death_overhang + outro_seconds
                              + post_transition_seconds) * 1000 - 1e-9))
    return {
        "floorMs": total_ms,
        "introMs": int(round(intro_seconds * 1000)),
        "directorMs": int(round(director_seconds * 1000)),
        "outroMs": int(round(outro_seconds * 1000)),
        "deathOverhangMs": int(round(death_overhang * 1000)),
        "postCombatTimerMs": 10,
        "firstTimedCueTick": first_tick,
        "lastTimedCueTick": last_tick,
        "stepSeconds": step_seconds,
        "boss": boss,
        "ambush": ambush,
        "winner": winner,
        "ackPermission": False,
        "whyNotPermission": "native readiness/motion/impact/death completion can extend this floor",
    }


class SourceTimingDriver:
    """Exact-interface adapter consumed by ``run_authored_live``.

    The adapter owns only DateTime.UtcNow.Elapsed and _UtilLogic.ElapsedSeconds.
    It fails closed if the producer reaches a battle because the real client ACK
    is gated by presentation completion, which is deliberately not guessed here.
    """

    def __init__(self, branch: str = "unknown", battle_terminal_provider: Any | None = None) -> None:
        self.branch = branch
        self.battle_terminal_provider = battle_terminal_provider
        self.contract = verify_source_contract()
        self.case: Any | None = None
        self.dispatch: dict[str, Any] | None = None
        self.installed = False
        self.client_next_elapsed_ms: float | None = None
        self.initial_utc_ms = 0
        self.initial_elapsed_ms = 0.0
        self.waits: list[dict[str, Any]] = []
        self.commands: list[dict[str, Any]] = []
        self.accepted_steps = 0
        self.accepted_acks = 0
        self.noop_steps = 0
        self.battle_fail_closed: dict[str, Any] | None = None
        self.battle_response_clocks: dict[str, dict[str, float]] = {}
        self.observed_battle_terminals: list[dict[str, Any]] = []

    @property
    def _g(self) -> Any:
        if self.case is None:
            raise RuntimeError("source timing driver is not installed")
        return self.case.lua.globals()

    def _clock(self) -> tuple[int, float]:
        g = self._g
        return int(g.DateTime.UtcNow.Elapsed), float(g._UtilLogic.ElapsedSeconds) * 1000.0

    def _advance_ms(self, milliseconds: float, reason: str) -> None:
        if not math.isfinite(milliseconds) or milliseconds < 0:
            raise AssertionError("invalid source timing wait")
        if milliseconds <= 0:
            return
        g = self._g
        before_utc, before_elapsed = self._clock()
        # Source uses integer UTC milliseconds and floating elapsed seconds.
        utc_delta = int(math.ceil(milliseconds - 1e-9))
        g.DateTime.UtcNow.Elapsed = before_utc + utc_delta
        g._UtilLogic.ElapsedSeconds = (before_elapsed + milliseconds) / 1000.0
        after_utc, after_elapsed = self._clock()
        self.waits.append({
            "reason": reason,
            "waitMs": milliseconds,
            "utcBeforeMs": before_utc,
            "utcAfterMs": after_utc,
            "elapsedBeforeMs": before_elapsed,
            "elapsedAfterMs": after_elapsed,
        })

    def _advance_to_observed_terminal(self, observed: dict[str, Any], battle_id: str,
                                      floor: dict[str, Any] | None) -> None:
        if observed.get("observedTerminal") is not True:
            raise AssertionError("battle terminal provider must attest observedTerminal=true")
        provenance = str(observed.get("provenance") or "")
        if not provenance:
            raise AssertionError("battle terminal provider requires nonempty provenance")
        target_utc = observed.get("completedUtcMs")
        target_elapsed = observed.get("completedElapsedMs")
        if type(target_utc) not in (int, float) or type(target_elapsed) not in (int, float):
            raise AssertionError("battle terminal observation requires both completed clocks")
        target_utc, target_elapsed = float(target_utc), float(target_elapsed)
        if not math.isfinite(target_utc) or not math.isfinite(target_elapsed):
            raise AssertionError("battle terminal observation clocks must be finite")
        now_utc, now_elapsed = self._clock()
        if target_utc < now_utc or target_elapsed < now_elapsed:
            raise AssertionError("observed battle terminal moved a host clock backwards")
        response_clock = self.battle_response_clocks.get(battle_id)
        if response_clock is None:
            raise AssertionError("missing exact response clock for pending battle")
        floor_ms = float((floor or {}).get("floorMs") or 0)
        if target_elapsed + 1e-6 < response_clock["elapsedMs"] + floor_ms:
            raise AssertionError("observed battle terminal predates the source presentation floor")
        g = self._g
        g.DateTime.UtcNow.Elapsed = int(math.ceil(target_utc - 1e-9))
        g._UtilLogic.ElapsedSeconds = target_elapsed / 1000.0
        self.waits.append({
            "reason": "OBSERVED_COMBAT_PRESENTATION_TERMINAL",
            "battleId": battle_id,
            "utcBeforeMs": now_utc,
            "utcAfterMs": int(g.DateTime.UtcNow.Elapsed),
            "elapsedBeforeMs": now_elapsed,
            "elapsedAfterMs": float(g._UtilLogic.ElapsedSeconds) * 1000.0,
            "provenance": provenance,
        })
        self.observed_battle_terminals.append({
            "battleId": battle_id,
            "provenance": provenance,
            "observationKind": observed.get("observationKind"),
            "completedUtcMs": int(g.DateTime.UtcNow.Elapsed),
            "completedElapsedMs": float(g._UtilLogic.ElapsedSeconds) * 1000.0,
            "hostCompletionDurationMs": observed.get("hostCompletionDurationMs"),
            "nativeCadencePass": observed.get("nativeCadencePass"),
            "sourcePresentationFloor": floor,
            "fallbackObservations": observed.get("fallbackObservations"),
        })

    def install(self, case: Any, dispatch: dict[str, Any], loaded_initial: dict[str, Any]) -> None:
        if self.installed:
            raise AssertionError("source timing driver installed twice")
        if loaded_initial.get("jobId") != dispatch.get("jobId"):
            raise AssertionError("source timing install job identity mismatch")
        run = loaded_initial.get("run") or {}
        if run.get("runId") != dispatch.get("jobId"):
            raise AssertionError("source timing install run identity mismatch")
        self.case = case
        self.dispatch = dispatch
        self.installed = True
        self.initial_utc_ms, self.initial_elapsed_ms = self._clock()
        # The connected client obtains the initial live state before stepping; its
        # result handler arms the same +1.25 s gate as every later result.
        self.client_next_elapsed_ms = self.initial_elapsed_ms + self.contract["clientResultGateMs"]

    def _pending_battle_id(self, session: dict[str, Any]) -> str:
        rows = ((session.get("run") or {}).get("autoBattleReplays") or [])
        acknowledged = int(session.get("acknowledgedBattles", 0))
        if acknowledged >= len(rows):
            return ""
        if self.dispatch is None:
            raise RuntimeError("missing dispatch")
        return f"{self.dispatch['jobId']}:{acknowledged + 1}"

    def before_command(self, command: str, battle_id: str,
                       session_before: dict[str, Any], job_before: dict[str, Any]) -> None:
        if not self.installed:
            raise AssertionError("source timing before_command before install")
        pending_battle = self._pending_battle_id(session_before)
        if command == "AUTO_ACK_REPLAY":
            if not pending_battle or battle_id != pending_battle:
                raise AssertionError(
                    f"illegal authored ACK identity battle={battle_id!r} pending={pending_battle!r}")
            pending_index = int(session_before.get("acknowledgedBattles", 0))
            rows = ((session_before.get("run") or {}).get("autoBattleReplays") or [])
            replay_row = rows[pending_index] if pending_index < len(rows) else None
            replay = replay_row.get("replay") if isinstance(replay_row, dict) else None
            floor = combat_presentation_floor_ms(replay) if isinstance(replay, dict) else None
            self.battle_fail_closed = {
                "battleId": battle_id,
                "reason": "actual combat presentation terminal timestamp not yet modeled",
                "sourceRequirement": "START_MANUAL_REPLAY -> placement completion -> RESUME_AUTO_REPLAY -> AUTO_ACK_REPLAY",
                "sourcePresentationFloor": floor,
            }
            if self.battle_terminal_provider is None:
                raise RuntimeError(
                    "source timing battle fail-closed: actual presentation terminal is required before AUTO_ACK_REPLAY")
            response_clock = self.battle_response_clocks.get(battle_id)
            if response_clock is None:
                raise AssertionError("pending battle has no exact response clock")
            observed = self.battle_terminal_provider({
                "battleId": battle_id,
                "replay": replay,
                "sourcePresentationFloor": floor,
                "responseClock": dict(response_clock),
                "currentClock": {"utcMs": self._clock()[0], "elapsedMs": self._clock()[1]},
            })
            if not isinstance(observed, dict):
                raise AssertionError("battle terminal provider must return an observation map")
            self._advance_to_observed_terminal(observed, battle_id, floor)
            self.battle_fail_closed = None
            return
        if command != "AUTO_STEP":
            raise AssertionError(f"unexpected authored live command for timing driver: {command}")
        if pending_battle:
            raise AssertionError("AUTO_STEP selected while a replay ACK is pending")

        now_utc, now_elapsed = self._clock()
        target_elapsed = max(now_elapsed, float(self.client_next_elapsed_ms or now_elapsed))
        target_utc = max(now_utc, int(job_before.get("nextStepUtcMs") or 0))
        wait_client = max(0.0, target_elapsed - now_elapsed)
        wait_server = max(0.0, float(target_utc - now_utc))
        self._advance_ms(max(wait_client, wait_server), "AUTO_STEP_SOURCE_GATE")

    def after_command(self, command: str, battle_id: str, result: Any,
                      input_pending: str, output_pending: str) -> None:
        if not self.installed:
            raise AssertionError("source timing after_command before install")
        now_utc, now_elapsed = self._clock()
        self.client_next_elapsed_ms = now_elapsed + self.contract["clientResultGateMs"]

        before = json.loads(str(input_pending))
        after = json.loads(str(output_pending))
        if self.dispatch is None:
            raise RuntimeError("missing dispatch")
        key = f"AUTO:{self.dispatch['squadId']}"
        before_job = (before.get("jobs") or {}).get(key) or {}
        after_job = (after.get("jobs") or {}).get(key) or {}
        before_version = int(before_job.get("version", 0))
        after_version = int(after_job.get("version", 0))
        mutated = after_version > before_version

        payload = json.loads(str(result.payloadJson)) if getattr(result, "payloadJson", "") else {}
        pending_out = ((payload.get("run") or {}).get("pendingBattleId") or "")
        if pending_out and pending_out not in self.battle_response_clocks:
            self.battle_response_clocks[pending_out] = {"utcMs": now_utc, "elapsedMs": now_elapsed}
        row = {
            "command": command,
            "battleId": battle_id,
            "utcMs": now_utc,
            "elapsedMs": now_elapsed,
            "beforeVersion": before_version,
            "afterVersion": after_version,
            "mutated": mutated,
            "pendingBattleId": pending_out,
        }
        self.commands.append(row)
        if command == "AUTO_STEP":
            if mutated:
                self.accepted_steps += 1
            else:
                self.noop_steps += 1
        elif command == "AUTO_ACK_REPLAY" and mutated:
            self.accepted_acks += 1

    def _rolling_bursts(self) -> dict[str, Any]:
        rows = sorted(self.commands, key=lambda row: float(row["elapsedMs"]))
        windows = (1000, 5000, 10000, 60000)

        def peak(window_ms: int, predicate: Any) -> int:
            maximum = 0
            for end_index, end in enumerate(rows):
                if not predicate(end):
                    continue
                end_ms = float(end["elapsedMs"])
                count = 0
                for start_index in range(end_index, -1, -1):
                    candidate = rows[start_index]
                    if end_ms - float(candidate["elapsedMs"]) > window_ms + 1e-6:
                        break
                    if predicate(candidate):
                        count += 1
                maximum = max(maximum, count)
            return maximum

        return {
            "windowConvention": "conservative closed interval: endMs-startMs <= windowMs",
            "byWindowMs": {
                str(window): {
                    "requestAttempts": peak(window, lambda row: True),
                    "mutatingCommands": peak(window, lambda row: row.get("mutated") is True),
                    "acceptedSteps": peak(window, lambda row: row.get("mutated") is True
                                          and row.get("command") == "AUTO_STEP"),
                    "acceptedAcks": peak(window, lambda row: row.get("mutated") is True
                                         and row.get("command") == "AUTO_ACK_REPLAY"),
                }
                for window in windows
            },
        }

    def report(self) -> dict[str, Any]:
        final_utc, final_elapsed = self._clock() if self.installed else (0, 0.0)
        windows = (1000, 5000, 10000, 60000)
        # Initial live load result is t=0 for this envelope. With zero poll/request
        # latency, accepted no-battle steps can occur at 1.25, 2.50, ... seconds.
        no_battle_upper = {
            str(window): int(math.floor(window / self.contract["clientResultGateMs"]))
            for window in windows
        }
        workload_rows = [{
            "command": row.get("command"),
            "battleId": row.get("battleId"),
            "pendingBattleId": row.get("pendingBattleId"),
            "mutated": row.get("mutated") is True,
        } for row in self.commands]
        workload_sha256 = hashlib.sha256(json.dumps(
            workload_rows, ensure_ascii=False, sort_keys=True,
            separators=(",", ":")).encode("utf-8")).hexdigest()
        return {
            "schemaVersion": 1,
            "kind": "SOURCE_LIVE_NONCOMBAT_RATE_UPPER_BOUND",
            "branch": self.branch,
            "sourceContract": self.contract,
            "timingSemantics": {
                "initialBoundary": "initial live state result at t=0",
                "clientResultGateMs": self.contract["clientResultGateMs"],
                "serverAcceptedStepGateMs": self.contract["serverAcceptedStepGateMs"],
                "pollIntervalMsReportedNotAdded": self.contract["pollIntervalMs"],
                "requestLatencyMsAssumed": 0,
                "renderLatencyMsAssumed": 0,
                "noBattleAcceptedStepUpperBoundByWindowMs": no_battle_upper,
                "oneMinuteAcceptedStepUpperBound": no_battle_upper["60000"],
            },
            "speedSeparation": {
                "completedMapReplaySpeeds": [1, 2, 4],
                "completedMapReplayIntervalsMs": self.contract["completedMapReplayIntervalsMs"],
                "combatReplaySpeeds": self.contract["combatReplaySpeeds"],
                "live4xBindingFound": False,
                "statement": "4x is a completed-map replay/view selector; current live AUTO_STEP cadence remains source-fixed.",
            },
            "commands": self.commands,
            "workloadCommandSequenceSha256": workload_sha256,
            "burstWindows": self._rolling_bursts(),
            "waits": self.waits,
            "acceptedSteps": self.accepted_steps,
            "acceptedAcks": self.accepted_acks,
            "noopSteps": self.noop_steps,
            "battleFailClosed": self.battle_fail_closed,
            "observedBattleTerminals": self.observed_battle_terminals,
            "clock": {
                "initialUtcMs": self.initial_utc_ms,
                "finalUtcMs": final_utc,
                "initialElapsedMs": self.initial_elapsed_ms,
                "finalElapsedMs": final_elapsed,
            },
            "limitations": [
                "No native Maker/client frame timing was measured.",
                "The 0.1 s poll quantization is omitted to maximize modeled request rate.",
                "Combat ACK timing is fail-closed unless a terminal provider completes the authored presentation path and supplies provenance.",
                "combat_presentation_floor_ms() is a demand-envelope lower bound, never ACK permission.",
                "This helper does not claim that live auto exploration has a 4x scheduler mode in current source.",
            ],
        }


Driver = SourceTimingDriver


if __name__ == "__main__":
    print(json.dumps({"ok": True, "sourceContract": verify_source_contract()},
                     ensure_ascii=False, sort_keys=True, indent=2))
