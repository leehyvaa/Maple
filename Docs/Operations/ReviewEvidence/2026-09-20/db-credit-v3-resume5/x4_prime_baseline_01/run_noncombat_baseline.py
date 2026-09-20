"""Actual current-account P0 baseline; explicit zero-latency live cadence upper model.

This is NOT a claim that map replay speed=4 changes live AUTO_STEP. This bounded
noncombat case fails closed on a generated battle, rather than inventing an ACK
deadline. The complete battle-capable source driver is validated separately.
"""
from __future__ import annotations

import hashlib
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
    def __init__(self, branch):
        self.branch = branch
        self.events = []
        self.commands = []
        self.fields = {}
        self.body_rows = []
        self.t = 0.0

    def install(self, case, dispatch, initial):
        ui_path = ROOT / "RootDesk/MyDesk/Exploration/Auto/UI/LiveAutoExplorationUILogic.mlua"
        server_path = ROOT / "RootDesk/MyDesk/Exploration/Application/LiveAutoExplorationApplicationLogic.mlua"
        ui = ui_path.read_text(encoding="utf-8-sig")
        server = server_path.read_text(encoding="utf-8-sig")
        assert "self.NextStepAt = _UtilLogic.ElapsedSeconds + 1.25" in ui
        assert "job.nextStepUtcMs = DateTime.UtcNow.Elapsed + 1000" in server
        assert "now >= self.NextStepAt" in ui
        self.contracts = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
                          for p in (ui_path, server_path)}
        self.case, self.g = case, case.lua.globals()
        self.utc0 = int(self.g.DateTime.UtcNow.Elapsed)
        self.elapsed0 = float(self.g._UtilLogic.ElapsedSeconds)
        self.seen = len(self.g.cycleIo)
        self.initial_io = plain(case, self.g.cycleIo)
        self.initial = initial

    def before_command(self, command, battle_id, session, job):
        if command != "AUTO_STEP" or battle_id:
            raise AssertionError("BATTLE_REQUIRES_SOURCE_REPLAY_DRIVER_NOT_A_FIXED_ACK_WAIT")
        # Source response-relative timer; zero engine poll, RPC, rendering and DB
        # latency is an explicitly conservative free-running demand model.
        self.t += 1.25
        self.g.DateTime.UtcNow.Elapsed = self.utc0 + int(round(self.t * 1000))
        self.g._UtilLogic.ElapsedSeconds = self.elapsed0 + self.t
        assert int(self.g.DateTime.UtcNow.Elapsed) >= int(job.get("nextStepUtcMs", 0))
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
            group = "Delete" if "Delete" in row["method"] else "Get" if "Get" in row["method"] else "Set"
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
                        self.body_rows.append({"atSeconds": self.t, "kind": kind, "storedBytes": int(size),
                                               "storedSha256": hashlib.sha256(str(raw).encode("utf-8")).hexdigest(),
                                               "logicalSha256": digest(value)})
                key_rows.append({"kind": kind, "finalUtf8Bytes": int(size),
                                 "credits": max(1, math.ceil(int(size) / 4000))})
            self.events.append({"atSeconds": self.t, "phase": row.get("phase"), "method": row["method"],
                                "group": group, "credits": credits, "values": key_rows,
                                "deleteRequestedKeys": len(row.get("keys", []))})
        self.commands.append({"atSeconds": self.t, "command": command,
                              "ok": bool(result.ok), "ownerChanged": str(before_pending) != str(after_pending)})

    def report(self):
        totals = {g: sum(e["credits"] for e in self.events if e["group"] == g)
                  for g in ("Get", "Set", "Delete")}
        def maximum_window(seconds, group):
            # Half-open (end-width,end] windows: no extra boundary request.
            return max((sum(e["credits"] for e in self.events if e["group"] == group
                            and end - seconds < e["atSeconds"] <= end)
                        for end in {e["atSeconds"] for e in self.events}), default=0)
        return {
            "timeEvidence": "SOURCE_TIMED_HOST_MODEL",
            "submodel": "NORMAL_LIVE_ZERO_POLL_RPC_RENDER_DB_LATENCY_NONCOMBAT_UPPER_BOUND",
            "requestedPriority": "X4", "mapReplaySpeedInputExecuted": False,
            "liveX4SpeedBinding": "ABSENT_IN_CURRENT_SOURCE", "x4BudgetPass": None,
            "nativeWallSeconds": None, "sourceLogicalWallSeconds": self.t,
            "sourceWaitPerResponseSeconds": 1.25, "activeWindow": [0.0, self.t],
            "commands": len(self.commands), "successfulSteps": sum(c["ok"] for c in self.commands),
            "ownerCommits": sum(c["ownerChanged"] for c in self.commands),
            "battles": 0, "battleAcks": 0,
            "stepsPerMinute": len(self.commands) * 60 / self.t if self.t else None,
            "activeGroupCosts": totals,
            "activeCreditsPerMinute": {g: v * 60 / self.t if self.t else None for g, v in totals.items()},
            "maximumMoving60Seconds": {g: maximum_window(60, g) if self.t >= 60 else None for g in totals},
            "bursts": {str(s): {g: maximum_window(s, g) for g in totals} for s in (1, 5, 10)},
            "events": self.events, "bodyRows": self.body_rows,
            "fieldDiagnostics": {key: {k: v for k, v in row.items() if k != "hashes"}
                                  | {"distinctHashes": len(row["hashes"])} for key, row in self.fields.items()},
            "sourceContracts": self.contracts,
            "initialHydrationCostsExcludedFromActiveButPresentInLifecycle": authored._storage_summary(self.initial_io),
            "notIncluded": ["native engine poll quantization and network/DB latency", "battle positive path", "other users/functions"],
        }


def main():
    target = HERE / "noncombat_baseline_lifecycle.json"
    if target.exists():
        raise FileExistsError(target)
    started = time.perf_counter()
    report = flow.build_actual_lifecycle_report(strategy="BOSS", source_timing_factory=NonCombatCadence)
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
