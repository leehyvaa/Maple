"""Actual current-account P0 baseline with an explicit source-poll time model.

This is NOT a claim that map replay speed=4 changes live AUTO_STEP. This bounded
noncombat case preserves the 0.1-second client poll and fails closed on a generated
battle, rather than inventing an ACK deadline. A separate option retains the
zero-poll upper envelope. Neither model is native wall-time observation.
"""
from __future__ import annotations

import hashlib
import argparse
import csv
import json
import math
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(parent for parent in HERE.parents if (parent / "AGENTS.md").is_file())
sys.path.insert(0, str(ROOT / "tools/msw/probes"))
import credit_full_flow_probe as flow
import credit_authored_exploration_flow_probe as authored


def plain(case, value):
    g = case.lua.globals()
    return json.loads(str(g._HttpService.JSONEncode(g._HttpService, value)))


def digest(value):
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


class NonCombatCadence:
    def __init__(self, branch, evidence_dir=None, *, quantize_poll=True):
        self.branch = branch
        self.events = []
        self.commands = []
        self.fields = {}
        self.body_rows = []
        self.t = 0.0
        self.evidence_dir = evidence_dir
        self.session_witnesses = []
        self.stored_witnesses = []
        self.quantize_poll = quantize_poll

    def install(self, case, dispatch, initial):
        ui_path = ROOT / "RootDesk/MyDesk/Exploration/Auto/UI/LiveAutoExplorationUILogic.mlua"
        server_path = ROOT / "RootDesk/MyDesk/Exploration/Application/LiveAutoExplorationApplicationLogic.mlua"
        ui = ui_path.read_text(encoding="utf-8-sig")
        server = server_path.read_text(encoding="utf-8-sig")
        assert "self.NextStepAt = _UtilLogic.ElapsedSeconds + 1.25" in ui
        assert "job.nextStepUtcMs = DateTime.UtcNow.Elapsed + 1000" in server
        assert "now >= self.NextStepAt" in ui
        poll_path = ROOT / "RootDesk/MyDesk/Data/Catalogs/ManualPresentationRuleData.csv"
        with poll_path.open(encoding="utf-8-sig", newline="") as stream:
            poll_seconds = float(next(row["value"] for row in csv.DictReader(stream)
                                      if row["ruleId"] == "POLL_INTERVAL_SECONDS"))
        assert poll_seconds == 0.1, "source poll interval changed; review the timing contract"
        self.poll_ms = int(round(poll_seconds * 1000))
        self.response_wait_ms = math.ceil(1250 / self.poll_ms) * self.poll_ms if self.quantize_poll else 1250
        self.contracts = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
                          for p in (ui_path, server_path, poll_path)}
        self.case, self.g = case, case.lua.globals()
        self.utc0 = int(self.g.DateTime.UtcNow.Elapsed)
        self.elapsed0 = float(self.g._UtilLogic.ElapsedSeconds)
        self.seen = len(self.g.cycleIo)
        self.initial_io = plain(case, self.g.cycleIo)
        self.initial = initial

    def before_command(self, command, battle_id, session, job):
        if command != "AUTO_STEP" or battle_id:
            raise AssertionError("BATTLE_REQUIRES_SOURCE_REPLAY_DRIVER_NOT_A_FIXED_ACK_WAIT")
        # Normal zero-latency source model keeps the real 100 ms polling grid.
        # A response at a poll tick arms +1250 ms; the next eligible tick is
        # +1300 ms. The optional zero-poll bound is a separate, faster model.
        self.t = (len(self.commands) + 1) * self.response_wait_ms / 1000.0
        self.g.DateTime.UtcNow.Elapsed = self.utc0 + int(round(self.t * 1000))
        self.g._UtilLogic.ElapsedSeconds = self.elapsed0 + self.t
        assert int(self.g.DateTime.UtcNow.Elapsed) >= int(job.get("nextStepUtcMs", 0))
        # Private, bounded source-generated documents for exact codec analysis.
        # No regenerated seed, padded account, or public raw identifier dump.
        if self.evidence_dir is not None and len(self.commands) in (0, 47, 95):
            text = json.dumps(session, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
            path = self.evidence_dir / (self.branch + "_session_" + str(len(self.commands)) + ".json")
            witness = {"atSeconds": self.t, "logicalSha256": digest(session),
                       "utf8Bytes": len(text.encode("utf-8")), "privateFile": None}
            if witness["utf8Bytes"] <= 1048576:
                with path.open("x", encoding="utf-8") as stream:
                    stream.write(text)
                witness["privateFile"] = path.name
            self.session_witnesses.append(witness)
        for key, value in {"normalized": session.get("normalized"),
                           **{"run." + k: v for k, v in session.get("run", {}).items()}}.items():
            if isinstance(value, (dict, list)):
                row = self.fields.setdefault(key, {"samples": 0, "hashes": set(), "minLogicalBytes": None,
                                                  "maxLogicalBytes": 0})
                size = len(json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
                row["samples"] += 1
                row["hashes"].add(digest(value))
                row["minLogicalBytes"] = size if row["minLogicalBytes"] is None else min(row["minLogicalBytes"], size)
                row["maxLogicalBytes"] = max(row["maxLogicalBytes"], size)

    def after_command(self, command, battle_id, result, before_pending, after_pending):
        rows = plain(self.case, self.g.cycleIo)[self.seen:]
        self.seen += len(rows)
        for row in rows:
            group_by_method = {"BatchGetAndWait": "Get", "BatchSetAndWait": "Set",
                               "TransactSetAndWait": "Set", "BatchDeleteAndWait": "Delete",
                               "TransactDeleteAndWait": "Delete"}
            group = group_by_method.get(row["method"])
            if group is None:
                raise AssertionError("unclassified source-timed I/O method: " + str(row["method"]))
            credits = len(row.get("keys", [])) if group == "Delete" else sum(
                max(1, math.ceil(int(size) / 4000)) for size in row.get("values", {}).values())
            if row["method"] == "TransactSetAndWait":
                credits *= 2
            key_rows = []
            for key, size in row.get("values", {}).items():
                kind = "PendingJobs" if key == "PendingJobs" else "OtherDomain"
                raw = self.g.cycleRecords[key]
                if key.startswith("exploration-checkpoint:"):
                    kind = "Checkpoint"
                    if group == "Set" and raw is not None:
                        registry = self.g._PersistenceDomainRegistryLogic
                        desc = registry.GetDescriptor(registry, "ActiveRun")
                        codec = self.g._PersistencePayloadCodecLogic
                        decoded = codec.DecodePayload(codec, str(raw), desc)
                        assert decoded.ok, decoded.code
                        value = json.loads(str(decoded.logicalJson))
                        kind = "Main" if isinstance(value.get("run"), dict) else "Replay"
                        outer = json.loads(str(raw))
                        original_wire = str(raw)
                        if outer.get("storageCodec") == "ACTIVE_RUN_PACKED_8191_1":
                            text_codec = self.g._PersistenceTextKeyCodecLogic
                            expanded = text_codec.DecodeActiveRunPacked8191(
                                text_codec, self.case.lua.table_from(outer, recursive=True))
                            assert expanded.ok, expanded.code
                            original_wire = str(expanded.value)
                        self.body_rows.append({"atSeconds": self.t, "kind": kind, "storedBytes": int(size),
                                               "storedSha256": hashlib.sha256(str(raw).encode("utf-8")).hexdigest(),
                                               "storageCodec": outer.get("storageCodec"),
                                               "beforePackingWireBytes": len(original_wire.encode("utf-8")),
                                               "beforePackingWireSha256": hashlib.sha256(original_wire.encode("utf-8")).hexdigest(),
                                               "logicalSha256": digest(value)})
                if (self.evidence_dir is not None and group == "Set" and raw is not None
                        and kind in ("Main", "PendingJobs") and len(self.commands) in (0, 47, 95)):
                    encoded = str(raw).encode("utf-8")
                    assert len(encoded) == int(size), "private stored witness must be exact final transport bytes"
                    if len(encoded) <= 1048576:
                        path = self.evidence_dir / (self.branch + "_stored_" + kind.lower()
                                                  + "_" + str(len(self.commands) + 1) + ".json")
                        with path.open("xb") as stream:
                            stream.write(encoded)
                        self.stored_witnesses.append({"atSeconds": self.t, "kind": kind,
                            "finalUtf8Bytes": len(encoded), "sha256": hashlib.sha256(encoded).hexdigest(),
                            "privateFile": path.name})
                key_rows.append({"kind": kind, "finalUtf8Bytes": int(size),
                                 "credits": max(1, math.ceil(int(size) / 4000))})
            self.events.append({"atSeconds": self.t, "phase": row.get("phase"), "method": row["method"],
                                "group": group, "credits": credits, "values": key_rows,
                                "deleteRequestedKeys": len(row.get("keys", []))})
        self.commands.append({"atSeconds": self.t, "command": command,
                              "ok": bool(result.ok), "ownerChanged": str(before_pending) != str(after_pending)})

    def report(self):
        totals = {g: sum(e["credits"] for e in self.events if e["group"] == g)
                  for g in ("Get", "Set", "Delete", "ListSorted", "List", "ListDataStorage", "DeleteDataStorage")}
        def maximum_window(seconds, group):
            # Half-open (end-width,end] windows: no extra boundary request.
            return max((sum(e["credits"] for e in self.events if e["group"] == group
                            and end - seconds < e["atSeconds"] <= end)
                        for end in {e["atSeconds"] for e in self.events}), default=0)
        return {
            "timeEvidence": "SOURCE_TIMED_HOST_MODEL",
            "submodel": ("NORMAL_LIVE_SOURCE_POLL_ZERO_RPC_RENDER_DB_LATENCY"
                         if self.quantize_poll else "LIVE_ZERO_POLL_RPC_RENDER_DB_LATENCY_UPPER_BOUND_ONLY"),
            "requestedPriority": "X4", "mapReplaySpeedInputExecuted": False,
            "liveX4SpeedBinding": "ABSENT_IN_CURRENT_SOURCE", "x4BudgetPass": None,
            "nativeWallSeconds": None, "sourceLogicalWallSeconds": self.t,
            "clientResultGateSeconds": 1.25,
            "sourcePollIntervalSeconds": self.poll_ms / 1000.0,
            "pollPhaseRelativeToInitialResultSeconds": 0.0,
            "pollQuantizationPreserved": self.quantize_poll,
            "serviceComputationNetworkRenderAndDbLatencyModelSeconds": 0,
            "zeroServiceLatencyIsDemandUpperModelNotNativeThroughputProof": True,
            "sourceWaitPerResponseSeconds": self.response_wait_ms / 1000.0, "activeWindow": [0.0, self.t],
            "commands": len(self.commands), "successfulSteps": sum(c["ok"] for c in self.commands),
            "commandTimesSeconds": [c["atSeconds"] for c in self.commands],
            "commandKinds": [c["command"] for c in self.commands],
            "ownerCommits": sum(c["ownerChanged"] for c in self.commands),
            "battles": 0, "battleAcks": 0,
            "stepsPerMinute": len(self.commands) * 60 / self.t if self.t else None,
            "activeGroupCosts": totals,
            "activeCreditsPerMinute": {g: v * 60 / self.t if self.t else None for g, v in totals.items()},
            "maximumMoving60Seconds": {g: maximum_window(60, g) if self.t >= 60 else None for g in totals},
            "bursts": {str(s): {g: maximum_window(s, g) for g in totals} for s in (1, 5, 10)},
            "events": self.events, "bodyRows": self.body_rows,
            "privateSessionWitnesses": self.session_witnesses,
            "privateFinalStoredWitnesses": self.stored_witnesses,
            "fieldDiagnostics": {key: {k: v for k, v in row.items() if k != "hashes"}
                                  | {"distinctHashes": len(row["hashes"])} for key, row in self.fields.items()},
            "sourceContracts": self.contracts,
            "initialHydrationCostsExcludedFromActiveButPresentInLifecycle": authored._storage_summary(self.initial_io),
            "groupsWithNoActiveIoInThisTrace": [g for g, cost in totals.items() if cost == 0],
            "wholeWorldOtherLoad": "UNKNOWN",
            "notIncluded": ["native frame jitter and network/DB latency", "battle positive path", "other users/functions"],
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--directive", default="BOSS")
    parser.add_argument("--active-run-v5", action="store_true")
    parser.add_argument("--timing-envelope", choices=("source-poll", "zero-poll-upper"), default="source-poll")
    parser.add_argument("--compare-packed-8191", action="store_true",
                        help="same external writer path: current wire vs bounded packed ActiveRun wire")
    args = parser.parse_args()
    target = args.output.resolve()
    allowed = (ROOT / "Docs/Operations/ReviewEvidence/2026-09-20/db-credit-v3-resume5").resolve()
    if not target.is_relative_to(allowed) or target.suffix != ".json":
        raise ValueError("source-timed evidence must be new resume5 JSON")
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists() or any(target.parent.glob("*_session_*.json")):
        raise FileExistsError("use a new evidence directory, never replace witnesses")
    started = time.perf_counter()
    drivers = {}
    def factory(branch):
        driver = NonCombatCadence(branch, target.parent, quantize_poll=args.timing_envelope == "source-poll")
        drivers[branch] = driver
        return driver
    try:
        report = flow.build_actual_lifecycle_report(strategy=args.directive,
                    active_run_v5=args.active_run_v5, source_timing_factory=factory,
                    compare_packed_8191=args.compare_packed_8191)
    except Exception as exc:
        # Preserve completed numeric observations even when the existing source
        # guard rejects the run. Never convert that exception into acceptance.
        failed = {"status": "INVALID_NOT_ACCEPTANCE_EVIDENCE", "failureType": type(exc).__name__,
                  "error": str(exc), "hostExecutionSeconds": time.perf_counter() - started,
                  "diagnosticTiming": {name: driver.report() for name, driver in drivers.items()
                                       if hasattr(driver, "g")},
                  "runnerSha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
        with target.open("x", encoding="utf-8") as stream:
            json.dump(failed, stream, ensure_ascii=True, indent=2)
        raise
    public = {k: v for k, v in report.items() if not k.startswith("_")}
    public["hostExecutionSeconds"] = time.perf_counter() - started
    public["runnerSha256"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    public["actualCwd"] = str(Path.cwd())
    public["root"] = str(ROOT)
    with target.open("x", encoding="utf-8") as stream:
        json.dump(public, stream, ensure_ascii=True, indent=2)
    pair = public["comparisons"][0]
    print(json.dumps({"equality": public["equality"], "hostExecutionSeconds": public["hostExecutionSeconds"],
                      **{name: {key: pair[name]["sourceTiming"][key] for key in
                                  ("sourceLogicalWallSeconds", "commands", "activeCreditsPerMinute", "maximumMoving60Seconds", "bursts")}
                         for name in ("before", "after")}}, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
