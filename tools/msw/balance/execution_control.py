"""Fail-closed, per-account host boundaries and bounded diagnostic output.

This is analysis execution control, not a gameplay transaction or rollback. A
source-entered exception never establishes that game state was preserved.
"""
from __future__ import annotations

import copy
from dataclasses import dataclass, field
from typing import Any, Callable


@dataclass
class AccountExecutionControl:
    fail_on_unsupported: bool = True
    halted: bool = False
    status: str = "RUNNING"
    reason: str = ""
    stopped_at_ms: int | None = None
    host_state_unknown: bool = False
    last_verified_at_ms: int = 0
    evidence: dict[str, Any] = field(default_factory=dict)
    max_work_units: int | None = None
    work_units: int = 0

    def stop(self, status: str, reason: str, now_ms: int, *, host_unknown: bool = False,
             evidence: dict[str, Any] | None = None) -> None:
        if self.halted:
            return
        self.halted = True
        self.status = status
        self.reason = reason
        self.stopped_at_ms = int(now_ms)
        self.host_state_unknown = host_unknown
        self.evidence = copy.deepcopy(evidence or {})

    def describe(self) -> dict[str, Any]:
        return {"status": self.status, "reason": self.reason,
                "stopped_at_ms": self.stopped_at_ms,
                "host_state_unknown": self.host_state_unknown,
                "last_verified_at_ms": self.last_verified_at_ms,
                "evidence": copy.deepcopy(self.evidence),
                **({"simulation_work_budget": self.max_work_units, "work_units": self.work_units,
                    "work_unit": "ADAPTER_ACTION_OR_EXPEDITION_ENTRY_NOT_BATTLE_TICK"}
                   if self.max_work_units is not None else {})}


class BoundedEvents(list):
    """Keep at most the requested event count, reserving a visible stop record."""

    def __init__(self, control: AccountExecutionControl, limit: int) -> None:
        super().__init__()
        if type(limit) is not int or limit < 2:
            raise ValueError("An event limit must be an integer >= 2")
        self.control = control
        self.limit = limit
        self.exhausted = False

    def append(self, event: dict[str, Any]) -> None:
        if self.exhausted:
            return
        if len(self) < self.limit - 1:
            super().append(event)
            return
        self.exhausted = True
        now = int(event.get("time_ms", 0))
        self.control.stop("TRUNCATED", "MAX_EVENTS_PER_ACCOUNT", now,
                          evidence={"configured_limit": self.limit})
        super().append({"time_ms": now, "kind": "EXECUTION_STOP", "domain": "analysis",
                        "resource_id": "", "delta": 0, "reason": "MAX_EVENTS_PER_ACCOUNT",
                        "source": "scenario.max_events_per_account",
                        "details": {"configured_limit": self.limit,
                                    "not_a_gameplay_limit": True}})

    def extend(self, events) -> None:
        for event in events:
            self.append(event)
            if self.exhausted:
                break


class GuardedAdapter:
    """Stop source calls and retain labelled last-verified evidence after errors.

    The cached state is not called the state after a failed action. It is the
    last successfully exported observation, useful to inspect progress before
    the failure. Population end-state statistics must exclude this account.
    """

    def __init__(self, adapter: Any, control: AccountExecutionControl) -> None:
        self.raw = adapter
        self.control = control
        self._last_verified: dict[str, Any] | None = None
        self._last_call_ms = 0

    def __getattr__(self, name: str) -> Any:
        return getattr(self.raw, name)

    def _stopped_result(self) -> dict[str, Any]:
        return {"ok": False, "supported": False,
                "status": "ERROR_HOST_BOUNDARY" if self.control.host_state_unknown else "UNSUPPORTED",
                "code": "ACCOUNT_EXECUTION_STOPPED", "authoritative": False,
                "statePreserved": False if self.control.host_state_unknown else True}

    def _invoke(self, callback: Callable, now_ms: int, kind: str) -> dict[str, Any]:
        if self.control.halted:
            return self._stopped_result()
        if self.control.max_work_units is not None:
            if self.control.work_units >= self.control.max_work_units:
                self.control.stop("BUDGET_EXHAUSTED", "SIMULATION_WORK_BUDGET", now_ms,
                                  evidence={"work_units": self.control.work_units, "action": kind})
                return {"ok": False, "supported": True, "status": "BUDGET_EXHAUSTED",
                        "code": "SIMULATION_WORK_BUDGET", "authoritative": False, "statePreserved": True}
            self.control.work_units += 1
        self._last_call_ms = int(now_ms)
        try:
            result = callback()
        except Exception as exc:
            # No raw traceback or source body is copied into a public account.
            result = {"ok": False, "supported": False, "status": "ERROR_HOST_BOUNDARY",
                      "code": "UNHANDLED_" + type(exc).__name__.upper(),
                      "authoritative": False, "statePreserved": False}
        if not isinstance(result, dict):
            result = {"ok": bool(result)}
        status = str(result.get("status", "")).upper()
        try:
            from .fidelity import MODEL_STOP_STATUSES
        except ImportError:
            from fidelity import MODEL_STOP_STATUSES
        if status in MODEL_STOP_STATUSES:
            self.control.stop(status, str(result.get("code", status)), now_ms,
                              host_unknown=result.get("hostStateUnknown") is True,
                              evidence={"action": kind, "model_failure": True})
        if (status == "ERROR_HOST_BOUNDARY" or result.get("code") == "ACCOUNT_HOST_STATE_UNKNOWN"
                or result.get("hostStateUnknown") is True):
            result = {**result, "ok": False, "authoritative": False, "statePreserved": False}
            self.control.stop("ERROR_HOST_BOUNDARY", str(result.get("code", status)), now_ms,
                              host_unknown=True, evidence={"action": kind})
        elif (result.get("supported") is False or status == "UNSUPPORTED") and self.control.fail_on_unsupported:
            self.control.stop("UNSUPPORTED", str(result.get("code", status)), now_ms,
                              evidence={"action": kind})
        return result

    def create_account(self, seed: int, profile: dict[str, Any]) -> Any:
        return self.raw.create_account(seed, profile)

    def call_action(self, handle: Any, kind: str, params: dict[str, Any], now_ms: int) -> dict[str, Any]:
        callback = getattr(self.raw, "call_action", None)
        return self._invoke(
            (lambda: callback(handle, kind, params, now_ms)) if callable(callback) else
            (lambda: {"ok": False, "supported": False, "status": "UNSUPPORTED",
                      "code": "CALL_ACTION_UNAVAILABLE"}), now_ms, kind)

    def execute_expedition(self, handle: Any, dungeon_id: str, policy: str, now_ms: int, **kwargs) -> dict[str, Any]:
        return self._invoke(lambda: self.raw.execute_expedition(handle, dungeon_id, policy, now_ms, **kwargs),
                            now_ms, "EXPEDITION")

    @property
    def execute_league_match(self):
        method = getattr(self.raw, "execute_league_match", None)
        if not callable(method):
            return None
        def execute(handle, policy, now_ms, **kwargs):
            return self._invoke(lambda: method(handle, policy, now_ms, **kwargs), now_ms, "LEAGUE_MATCH")
        return execute

    def export_state(self, handle: Any) -> dict[str, Any]:
        if self.control.host_state_unknown:
            observed = copy.deepcopy(self._last_verified or {})
        else:
            try:
                observed = copy.deepcopy(self.raw.export_state(handle))
            except Exception as exc:
                self.control.stop("ERROR_HOST_BOUNDARY", "EXPORT_" + type(exc).__name__.upper(),
                                  self._last_call_ms, host_unknown=True)
                observed = copy.deepcopy(self._last_verified or {})
            if observed.get("host_state_unknown") is True or observed.get("hostStateUnknown") is True:
                self.control.stop("ERROR_HOST_BOUNDARY", "ACCOUNT_HOST_STATE_UNKNOWN", self._last_call_ms,
                                  host_unknown=True)
                observed = copy.deepcopy(self._last_verified or {})
            elif not self.control.host_state_unknown:
                self._last_verified = copy.deepcopy(observed)
                self.control.last_verified_at_ms = int((observed.get("clock") or {}).get("elapsed_ms", self._last_call_ms))
        if self.control.halted:
            observed["analysis_execution"] = self.control.describe()
            observed["observation_status"] = ("LAST_VERIFIED_BEFORE_HOST_ERROR" if self.control.host_state_unknown
                                              else "PARTIAL_OBSERVATION")
        return observed
