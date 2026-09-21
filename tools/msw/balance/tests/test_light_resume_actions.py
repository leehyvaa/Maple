from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path

from tools.msw.balance.fast_runtime_adapter import FastRuntimeAdapter
from tools.msw.balance.runtime_adapter import RuntimeAdapter


SNAPSHOT = Path(__file__).resolve().parents[1] / "runs/baseline_inputs"


def _sha_json(value: object) -> str:
    raw = json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _sha_domain(raw: str) -> str:
    return _sha_json(json.loads(raw))


def _base_scenario() -> dict:
    return {
        "start_utc_ms": 1789830000000,
        "runtime": {"max_commands": 192, "fast_json": True},
    }


def _fast_scenario() -> dict:
    scenario = _base_scenario()
    scenario["runtime"].update(
        mode="BULK_FAST",
        quality="PREVIEW",
        max_reference_battles=192,
    )
    return scenario


def _only_scout(state: dict) -> tuple[str, dict]:
    jobs = (((state.get("pending") or {}).get("lifecycle") or {}).get("jobs") or {})
    matches = [
        (str(key), row)
        for key, row in jobs.items()
        if key != "schemaVersion" and isinstance(row, dict) and row.get("kind") == "SCOUT"
    ]
    if len(matches) != 1:
        raise AssertionError("expected one authored SCOUT lifecycle job")
    return matches[0]


def _start_natural_scout(adapter: RuntimeAdapter, handle: object) -> tuple[str, int]:
    opening = adapter.export_state(handle)
    tickets = int(((opening.get("resources") or {}).get("wallet") or {}).get("scout_ticket", 0))
    if tickets < 1:
        raise AssertionError("natural default bootstrap must provide the authored SCOUT input")
    started = adapter.call_action(
        handle,
        "START_SCOUT",
        {"character_id": "1", "operation_id": "light-resume-natural-scout"},
        0,
    )
    if started.get("ok") is not True:
        raise AssertionError("authored START_SCOUT failed")
    state = adapter.export_state(handle)
    key, job = _only_scout(state)
    if job.get("state") != "RUNNING":
        raise AssertionError("authored SCOUT did not enter RUNNING")
    duration_ms = int(job["completeAtUtcMs"]) - int(job["startedAtUtcMs"])
    if duration_ms <= 2000:
        raise AssertionError("authored SCOUT duration does not cross the pause boundary")
    return key, duration_ms


def _run_natural_ready_interleave(adapter: RuntimeAdapter, handle: object) -> dict:
    scout_key, duration_ms = _start_natural_scout(adapter, handle)
    paused = adapter.execute_expedition(
        handle, "DUN_LOW_FOREST", "FAST", 0, online_until_ms=2000
    )
    if paused.get("status") != "PAUSED_ONLINE_WINDOW":
        raise AssertionError("authored expedition did not pause at the online boundary")
    paused_state = adapter.export_state(handle)
    paused_job = paused_state["pending"]["lifecycle"]["jobs"][scout_key]
    if paused_job.get("state") != "RUNNING":
        raise AssertionError("SCOUT changed before its authored deadline")

    ready = adapter.call_action(handle, "GET_LIFECYCLE", {}, duration_ms)
    if ready.get("ok") is not True:
        raise AssertionError("authored GET_LIFECYCLE failed")
    ready_state = adapter.export_state(handle)
    ready_lifecycle = ready_state["pending"]["lifecycle"]
    ready_job = ready_lifecycle["jobs"][scout_key]
    if ready_job.get("state") != "READY":
        raise AssertionError("authored GET_LIFECYCLE did not commit READY")
    ready_lifecycle_sha256 = _sha_json(ready_lifecycle)

    resumed = adapter.execute_expedition(
        handle,
        "DUN_LOW_FOREST",
        "FAST",
        duration_ms,
        online_until_ms=duration_ms + 600000,
    )
    if resumed.get("status") != "OK" or resumed.get("completed") is not True:
        raise AssertionError("expedition resume did not complete through the authored source path")
    final_state = adapter.export_state(handle)
    final_lifecycle = final_state["pending"]["lifecycle"]
    final_job = final_lifecycle["jobs"][scout_key]
    if final_job.get("state") != "READY":
        raise AssertionError("resume lost the independently committed lifecycle READY state")
    if _sha_json(final_lifecycle) != ready_lifecycle_sha256:
        raise AssertionError("resume changed the independently committed lifecycle subtree")
    return {
        "result": resumed,
        "logical": dict(adapter._handle_state(handle).logical),
        "guid_counter": int(adapter._handle_state(handle).engine_context["guidCounter"]),
        "ready_lifecycle_sha256": ready_lifecycle_sha256,
    }


class LightweightResumeActionTests(unittest.TestCase):
    def test_natural_scout_ready_survives_rebase_and_matches_exact_source(self) -> None:
        """Natural default input; this positive is eligible as gameplay regression evidence."""
        exact = RuntimeAdapter(SNAPSHOT, _base_scenario())
        exact_handle = exact.create_account(71, {"segment": "F2P"})
        exact_run = _run_natural_ready_interleave(exact, exact_handle)

        light = FastRuntimeAdapter(SNAPSHOT, _fast_scenario())
        light_handle = light.create_account(71, {"segment": "F2P"})
        light_run = _run_natural_ready_interleave(light, light_handle)

        exact_domains = exact_run["logical"]
        light_domains = light_run["logical"]
        self.assertEqual(len(exact_domains), 13)
        self.assertEqual(set(light_domains), set(exact_domains))
        for domain in sorted(exact_domains):
            self.assertEqual(
                _sha_domain(light_domains[domain]),
                _sha_domain(exact_domains[domain]),
                domain,
            )

        exact_result = exact_run["result"]
        light_result = light_run["result"]
        self.assertEqual(
            int(light_result["timing"]["commandCount"]),
            int(exact_result["timing"]["commandCount"]),
        )
        self.assertEqual(
            int(light_result["timing"]["ackCount"]),
            int(exact_result["timing"]["ackCount"]),
        )
        self.assertEqual(light_run["guid_counter"], exact_run["guid_counter"])
        self.assertEqual(_sha_json(light_result["terminal"]), _sha_json(exact_result["terminal"]))
        self.assertEqual(light_result["battleAcceleration"]["model_battles"], 0)
        self.assertGreater(light_result["battleAcceleration"]["reference_battles"], 0)
        self.assertFalse(light_result["sourceAssertions"]["perStepLiveRequestWrapperExecuted"])
        self.assertTrue(light_result["sourceAssertions"]["originalAdvanceRulesExecuted"])

    def test_cache_clear_checkpoint_change_is_rejected_before_stale_publish(self) -> None:
        """Synthetic validation only; never aggregate this case as natural gameplay evidence."""
        evidence = {
            "classification": "SYNTHETIC_VALIDATION_INPUT_ONLY",
            "naturalGameplayAggregateEligible": False,
        }
        self.assertEqual(evidence["classification"], "SYNTHETIC_VALIDATION_INPUT_ONLY")
        self.assertFalse(evidence["naturalGameplayAggregateEligible"])

        adapter = FastRuntimeAdapter(SNAPSHOT, _fast_scenario())
        handle = adapter.create_account(73, {"segment": "F2P"})
        _scout_key, _duration_ms = _start_natural_scout(adapter, handle)
        paused = adapter.execute_expedition(
            handle, "DUN_LOW_FOREST", "FAST", 0, online_until_ms=2000
        )
        self.assertEqual(paused.get("status"), "PAUSED_ONLINE_WINDOW")

        state = adapter._handle_state(handle)
        continuation = state.active_expedition["continuation"]
        case = continuation["case"]
        with adapter._modules.scope():
            case.lua.execute(r'''
                function balanceSyntheticCheckpointMismatch()
                    pending._T.liveAutoSessions={}
                    local data=pending:CreateWorkingCopy()
                    local job=data.jobs['AUTO:'..authoredSquadId]
                    if job==nil or type(job.liveCheckpoint)~='table' then
                        return {ok=false,code='SYNTHETIC_SETUP_FAILED'}
                    end
                    local reference=job.liveCheckpoint
                    if reference.kind=='LIVE_INLINE_V1' then
                        job.liveCheckpoint={kind='LIVE_INLINE_V1',body=reference.body..' '}
                    else
                        job.liveCheckpoint={prefix=reference.prefix,count=reference.count,bytes=reference.bytes+1}
                    end
                    data.dataVersion=(data.dataVersion or 0)+1
                    pending:ReplaceData(data)
                    return {ok=true,code='SYNTHETIC_VALIDATION_INPUT_ONLY'}
                end
            ''')
            injected = case.lua.globals().balanceSyntheticCheckpointMismatch()
        self.assertTrue(injected.ok)
        self.assertEqual(str(injected.code), "SYNTHETIC_VALIDATION_INPUT_ONLY")

        resumed = adapter.execute_expedition(
            handle, "DUN_LOW_FOREST", "FAST", 2000, online_until_ms=600000
        )
        self.assertEqual(resumed.get("status"), "ERROR_HOST_BOUNDARY")
        self.assertEqual(resumed.get("code"), "LIGHT_HOST_LIGHT_JOB_CHECKPOINT_CHANGED")
        self.assertTrue(adapter._handle_state(handle).host_state_unknown)


if __name__ == "__main__":
    unittest.main()
