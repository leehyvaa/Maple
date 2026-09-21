"""Glue between the authored exploration host and the reusable battle oracle.

The battle oracle owns capture/restoration of RunBattle side effects.  This module
only validates provider resolutions, applies requested analysis quality, and records
the metadata needed to label a conditional model transition.
"""
from __future__ import annotations

import copy
import importlib
import json
from typing import Any

try:
    from .battle_kernel import validate_authored_battle_result
except ImportError:
    from battle_kernel import validate_authored_battle_result


def validate_resolution(value: Any, *, requested_seed: int) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise TypeError("battle provider resolution must be an object")
    result = value.get("result")
    if not isinstance(result, dict):
        raise ValueError("battle provider resolution.result must be an object")
    outcome_method = value.get("outcome_method")
    if outcome_method not in {"EXACT_SOURCE", "EXACT_CACHE", "EMPIRICAL_KERNEL"}:
        raise ValueError("battle provider outcome_method is unsupported")
    evidence_level = value.get("evidence_level")
    if evidence_level not in {"EXACT_HOST", "PREVIEW", "VALIDATED_APPROXIMATION"}:
        raise ValueError("battle provider evidence_level is unsupported")
    kernel_bank_id = value.get("kernel_bank_id")
    model_version = value.get("model_version")
    if not isinstance(kernel_bank_id, str) or not kernel_bank_id:
        raise ValueError("battle provider kernel_bank_id must be nonempty")
    if not isinstance(model_version, str) or not model_version:
        raise ValueError("battle provider model_version must be nonempty")
    validation_id = value.get("validation_id")
    if evidence_level == "VALIDATED_APPROXIMATION" and (not isinstance(validation_id, str) or not validation_id):
        raise ValueError("validated battle provider resolution requires validation_id")
    selected_source_seed = value.get("selected_source_seed", value.get("source_seed", result.get("seed")))
    if type(requested_seed) is not int:
        raise ValueError("battle provider requested seed must be an integer")
    if type(selected_source_seed) is not int:
        raise ValueError("battle provider selected source seed must be an integer")
    validate_authored_battle_result(result, expected_seed=selected_source_seed)
    poststate = value.get("poststate", value.get("side_effects"))
    if not isinstance(poststate, dict):
        raise ValueError("battle provider reusable poststate is missing")
    return {
        "outcome_method": outcome_method,
        "evidence_level": evidence_level,
        "kernel_bank_id": kernel_bank_id,
        "model_version": model_version,
        "validation_id": validation_id,
        "requested_seed": requested_seed,
        "selected_source_seed": selected_source_seed,
        "poststate": copy.deepcopy(poststate),
    }


class FastProviderProxy:
    """Quality gate and observation proxy used by one installed live host case."""

    def __init__(self, provider: Any, *, quality: str, collect_only: bool,
                 active_bucket: Any, global_stats: dict[str, Any]) -> None:
        if not isinstance(getattr(provider, "source_fingerprint", None), str):
            raise TypeError("battle provider must expose source_fingerprint")
        if not callable(getattr(provider, "resolve", None)) or not callable(getattr(provider, "observe", None)):
            raise TypeError("battle provider must implement resolve and observe")
        self.provider = provider
        self.source_fingerprint = provider.source_fingerprint
        self.quality = quality
        self.collect_only = bool(collect_only)
        self._active_bucket = active_bucket
        self._global_stats = global_stats
        self._candidate: dict[str, Any] | None = None
        self._quality_rejected = False
        self._restore_fallback = False

    def _bucket(self) -> dict[str, Any]:
        bucket = self._active_bucket()
        if bucket is None:
            raise RuntimeError("battle provider called outside an active account execution")
        return bucket

    def resolve(self, request: dict[str, Any]) -> dict[str, Any] | None:
        bucket = self._bucket()
        self._global_stats["requests"] += 1
        bucket["requests"] = int(bucket.get("requests", 0)) + 1
        self._candidate = None
        self._quality_rejected = False
        self._restore_fallback = False
        if self.collect_only:
            self._global_stats["provider_misses"] += 1
            bucket["provider_misses"] = int(bucket.get("provider_misses", 0)) + 1
            return None
        try:
            raw = self.provider.resolve(copy.deepcopy(request))
            if raw is None:
                self._global_stats["provider_misses"] += 1
                bucket["provider_misses"] = int(bucket.get("provider_misses", 0)) + 1
                return None
            checked = validate_resolution(raw, requested_seed=int(request["seed"]))
            if (self.quality == "VALIDATED" and checked["outcome_method"] == "EMPIRICAL_KERNEL"
                    and checked["evidence_level"] != "VALIDATED_APPROXIMATION"):
                self._quality_rejected = True
                self._global_stats["provider_misses"] += 1
                bucket["provider_misses"] = int(bucket.get("provider_misses", 0)) + 1
                return None
            self._candidate = checked
            return raw
        except Exception:
            bucket["pending_model_error"] = "ERROR_MODEL_BOUNDARY"
            raise

    def observe(self, request: dict[str, Any], result: dict[str, Any], **kwargs: Any) -> None:
        bucket = self._bucket()
        self._restore_fallback = self._candidate is not None
        try:
            if not self.collect_only:
                self.provider.observe(copy.deepcopy(request), copy.deepcopy(result), **copy.deepcopy(kwargs))
        except Exception:
            bucket["pending_model_error"] = "ERROR_MODEL_BOUNDARY"
            raise
        finally:
            # observe is reached for an ordinary miss and for restore failure fallback.
            self._candidate = None
            self._quality_rejected = False

    def take_model_candidate(self) -> dict[str, Any] | None:
        candidate = self._candidate
        self._candidate = None
        self._quality_rejected = False
        return copy.deepcopy(candidate)

    def take_restore_fallback(self) -> bool:
        value = self._restore_fallback
        self._restore_fallback = False
        return value

    @property
    def model_candidate_present(self) -> bool:
        return self._candidate is not None

    @property
    def quality_rejected(self) -> bool:
        return self._quality_rejected


def _continuation_module() -> Any:
    if __package__:
        return importlib.import_module(f"{__package__}.runtime_continuation_probe")
    return importlib.import_module("runtime_continuation_probe")


def _lua_plain(case: Any, value: Any) -> Any:
    g = case.lua.globals()
    return json.loads(str(g._HttpService.JSONEncode(g._HttpService, value)))


def _install_lightweight_driver(adapter: Any, continuation: dict[str, Any]) -> None:
    if continuation.get("_lightweight_driver_installed") is True:
        return
    case = continuation["case"]
    g = case.lua.globals()
    case.lua.execute(r'''
        function balanceLightRememberJob(job)
            balanceLightExpectedVersion=job.version
            local reference=job.liveCheckpoint
            balanceLightExpectedCheckpointKind=reference.kind
            balanceLightExpectedCheckpointBody=reference.body
            balanceLightExpectedCheckpointPrefix=reference.prefix
            balanceLightExpectedCheckpointCount=reference.count
            balanceLightExpectedCheckpointBytes=reference.bytes
        end

        function balanceLightCheckpointMatches(reference)
            if type(reference)~='table' then return false end
            if reference.kind~=balanceLightExpectedCheckpointKind then return false end
            if balanceLightExpectedCheckpointKind=='LIVE_INLINE_V1' then
                return reference.body==balanceLightExpectedCheckpointBody
            end
            return reference.prefix==balanceLightExpectedCheckpointPrefix
                and reference.count==balanceLightExpectedCheckpointCount
                and reference.bytes==balanceLightExpectedCheckpointBytes
        end

        function balanceLightRebase()
            local data=pending:CreateWorkingCopy()
            local job=data.jobs['AUTO:'..authoredSquadId]
            if job==nil or job.jobId~=authoredJobId or job.liveAuto~=true or job.state~='RUNNING' then
                return {ok=false,code='LIGHT_JOB_INVALID'}
            end
            -- PendingJobs.dataVersion may advance for an unrelated lifecycle action while this
            -- expedition is paused. Rebase from that current aggregate, but never merge across
            -- a change to the AUTO job that this lightweight window actually owns.
            if balanceLightExpectedVersion~=nil and job.version~=balanceLightExpectedVersion then
                return {ok=false,code='LIGHT_JOB_VERSION_CHANGED'}
            end
            if balanceLightExpectedVersion~=nil and not balanceLightCheckpointMatches(job.liveCheckpoint) then
                return {ok=false,code='LIGHT_JOB_CHECKPOINT_CHANGED'}
            end
            local loaded=_LiveAutoExplorationApplicationLogic:LoadSession(owner,job)
            if not loaded.ok then return {ok=false,code=loaded.code} end
            local session=loaded.value
            local recovered=_LiveAutoExplorationApplicationLogic:MaterializeDeferredCargo(session,job)
            if not recovered.ok then return {ok=false,code=recovered.code} end
            if recovered.mutated then return {ok=false,code='LIGHT_DEFERRED_CARGO_REQUIRES_SOURCE_EXECUTE'} end
            balanceLightData=data
            balanceLightJob=job
            balanceLightSession=session
            balanceLightCommittedReplayReferences=_LiveAutoExplorationApplicationLogic:ReplayReferences(session)
            balanceLightCreatedReplayReferences={}
            balanceLightPendingMain=false
            balanceLightRememberJob(job)
            return {ok=true,code='OK'}
        end

        function balanceLightPublish()
            if balanceLightPendingMain~=true then return {ok=true,code='OK',mainSaves=0} end
            local job=balanceLightJob
            local session=balanceLightSession
            local data=balanceLightData
            local work=_PersistenceUnitOfWorkLogic:Begin(owner, {
                {target=pending,domainKey=_PersistenceDomainRegistryLogic.PendingJobsKey}})
            if not work.ok then return {ok=false,code=work.code} end
            local oldReference=job.liveCheckpoint
            local saved=_LiveAutoExplorationApplicationLogic:SaveSessionForJob(owner,session,data,job)
            if not saved.ok then
                _PersistenceUnitOfWorkLogic:Rollback(work)
                return {ok=false,code=saved.code}
            end
            job.liveCheckpoint=saved.reference
            if saved.ownerJson~=nil then pending:RestorePayload(saved.ownerJson) else pending:ReplaceData(data) end
            local committed=_PersistenceUnitOfWorkLogic:Commit(work,{reason='BALANCE_LIGHT_BATCH',forceSave=false})
            if not committed.ok then return {ok=false,code=committed.code or 'SAVE_FAILED'} end
            pending._T.liveAutoSessions[job.jobId]={prefix=job.liveCheckpoint.prefix,
                inlineBody=job.liveCheckpoint.kind=='LIVE_INLINE_V1' and job.liveCheckpoint.body or nil,
                value=session}
            if oldReference.kind==nil and oldReference.prefix~=job.liveCheckpoint.prefix then
                _ExplorationCheckpointStorageLogic:Delete(owner,oldReference)
            end
            local current=_LiveAutoExplorationApplicationLogic:ReplayReferences(session)
            local previous={}
            local seen={}
            for _,reference in ipairs(balanceLightCommittedReplayReferences or {}) do
                if reference.prefix~=nil and not seen[reference.prefix] then
                    seen[reference.prefix]=true;table.insert(previous,reference)
                end
            end
            for _,reference in ipairs(balanceLightCreatedReplayReferences or {}) do
                if reference.prefix~=nil and not seen[reference.prefix] then
                    seen[reference.prefix]=true;table.insert(previous,reference)
                end
            end
            _LiveAutoExplorationApplicationLogic:DeleteSupersededReplays(owner,previous,current)
            balanceLightCommittedReplayReferences=current
            balanceLightCreatedReplayReferences={}
            balanceLightPendingMain=false
            balanceLightRememberJob(job)
            return {ok=true,code='OK',mainSaves=1}
        end

        function balanceLightBatch(maxCommands,deadlineUtcMs,hasDeadline,commandBase,ackBase)
            local commands=0
            local acknowledgements=0
            local replayArchiveSaves=0
            local omittedMainWrites=0
            local transitions={}
            while commands<maxCommands do
                local job=balanceLightJob
                local session=balanceLightSession
                if job.state=='CLAIMABLE' then break end
                if job.state~='RUNNING' then return {ok=false,code='LIGHT_JOB_STATE_'..tostring(job.state)} end
                if hasDeadline and DateTime.UtcNow.Elapsed+2000>deadlineUtcMs then break end

                -- The source would have written the previous command's main checkpoint before
                -- this command. Consume its GUID now, before any next-command gameplay work.
                if balanceLightPendingMain==true then
                    _UtilLogic:NewGuid()
                    balanceLightPendingMain=false
                    omittedMainWrites=omittedMainWrites+1
                end

                DateTime.UtcNow.Elapsed=DateTime.UtcNow.Elapsed+2000
                _UtilLogic.ElapsedSeconds=(_UtilLogic.ElapsedSeconds or 0)+2
                local beforeVersion=job.version
                local oldReplayCount=#(session.run.autoBattleReplays or {})
                local battle=_LiveAutoExplorationApplicationLogic:PendingBattle(session)
                local command,battleId,action
                if battle~=nil then
                    command='AUTO_ACK_REPLAY'
                    battleId=battle.battleId
                    acknowledgements=acknowledgements+1
                    action='authored-ack-'..tostring(ackBase+acknowledgements)
                    session.acknowledgedBattles=(session.acknowledgedBattles or 0)+1
                    session.lastAcknowledgedBattleId=battle.battleId
                else
                    command='AUTO_STEP'
                    battleId=''
                    action='authored-step-'..tostring(commandBase+commands+1)
                    if session.finished or DateTime.UtcNow.Elapsed<(job.nextStepUtcMs or 0) then
                        return {ok=false,code='LIGHT_UNEXPECTED_NOOP_STEP'}
                    end
                    local advanced=_LiveAutoExplorationApplicationLogic:Advance(session,job)
                    if not advanced.ok then return {ok=false,code=advanced.code} end
                    job.nextStepUtcMs=DateTime.UtcNow.Elapsed+1000
                end

                job.version=job.version+1
                job.lastLiveAction=action
                local nextBattle=_LiveAutoExplorationApplicationLogic:PendingBattle(session)
                job.pendingBattleId=nextBattle~=nil and nextBattle.battleId or ''
                if session.finished and nextBattle==nil then job.state='CLAIMABLE' end
                balanceLightData.dataVersion=(balanceLightData.dataVersion or 0)+1

                local newReplayCount=#(session.run.autoBattleReplays or {})
                if newReplayCount>oldReplayCount then
                    local prepared=_LiveAutoExplorationApplicationLogic:PrepareSession(owner,session)
                    if not prepared.ok then return {ok=false,code=prepared.code} end
                    session.battleReplayCheckpoint=prepared.value.battleReplayCheckpoint
                    session.savedBattleReplayCount=prepared.value.savedBattleReplayCount
                    session.battleReplaySegments=prepared.value.battleReplaySegments
                    if prepared.unpublishedReplay~=nil then
                        table.insert(balanceLightCreatedReplayReferences,prepared.unpublishedReplay)
                        replayArchiveSaves=replayArchiveSaves+1
                    end
                end
                balanceLightPendingMain=true
                commands=commands+1
                table.insert(transitions,{command=command,battleId=battleId,versionBefore=beforeVersion,
                    versionAfter=job.version,stateAfter=job.state,inputWasPriorOutput=false})
            end

            local published=balanceLightPublish()
            if not published.ok then return published end
            return {ok=true,code='OK',completed=balanceLightJob.state=='CLAIMABLE',commands=commands,
                acknowledgements=acknowledgements,replayArchiveSaves=replayArchiveSaves,
                mainSaves=published.mainSaves or 0,omittedMainWrites=omittedMainWrites,
                currentUtcMs=DateTime.UtcNow.Elapsed,nextCommandUtcMs=DateTime.UtcNow.Elapsed+2000,
                transitions=transitions}
        end
    ''')
    continuation["_lightweight_driver_installed"] = True
    continuation["lightEvidence"] = {
        "schema_version": 1,
        "source_rule_methods": [
            "LiveAutoExplorationApplicationLogic.Advance",
            "LiveAutoExplorationApplicationLogic.PendingBattle",
            "LiveAutoExplorationApplicationLogic.PrepareSession",
            "LiveAutoExplorationApplicationLogic.SaveSessionForJob",
            "PersistenceUnitOfWorkLogic.Commit",
            "LiveAutoExplorationApplicationLogic.Response",
        ],
        "commands": 0,
        "acknowledgements": 0,
        "replay_archive_saves": 0,
        "main_checkpoint_saves": 0,
        "omitted_intermediate_main_checkpoint_writes": 0,
        "guid_sequence_preservation": "DUMMY_MAIN_GUID_AT_NEXT_COMMAND_THEN_SOURCE_FINAL_SAVE",
        "intermediate_durability": "ANALYSIS_HOST_BATCHED",
    }


def advance_lightweight(adapter: Any, continuation: dict[str, Any], *, max_commands: int,
                        online_until_utc_ms: int | None) -> dict[str, Any]:
    """Advance authored live-auto rules in memory and publish one checkpoint per host window."""
    if max_commands < 1:
        raise ValueError("max_commands must be positive")
    module = _continuation_module()
    _install_lightweight_driver(adapter, continuation)
    case = continuation["case"]
    g = case.lua.globals()
    rebased = g.balanceLightRebase()
    if rebased is None or rebased.ok is not True:
        code = "LIGHT_REBASE_FAILED" if rebased is None else str(rebased.code)
        raise RuntimeError("LIGHT_HOST_" + code)
    remaining = max_commands - int(continuation["commands"])
    if remaining < 1:
        raise AssertionError("lightweight live continuation exceeded bounded command cap")
    batch = g.balanceLightBatch(
        remaining,
        0 if online_until_utc_ms is None else int(online_until_utc_ms),
        online_until_utc_ms is not None,
        int(continuation["commands"]),
        int(continuation["acknowledgements"]),
    )
    if batch is None or batch.ok is not True:
        code = "LIGHT_BATCH_FAILED" if batch is None else str(batch.code)
        raise RuntimeError("LIGHT_HOST_" + code)
    transitions = _lua_plain(case, batch.transitions)
    continuation["transitions"].extend(transitions)
    local_commands = int(batch.commands)
    local_acks = int(batch.acknowledgements)
    continuation["commands"] += local_commands
    continuation["acknowledgements"] += local_acks
    evidence = continuation["lightEvidence"]
    evidence["commands"] += local_commands
    evidence["acknowledgements"] += local_acks
    evidence["replay_archive_saves"] += int(batch.replayArchiveSaves)
    evidence["main_checkpoint_saves"] += int(batch.mainSaves)
    evidence["omitted_intermediate_main_checkpoint_writes"] += int(batch.omittedMainWrites)
    bucket = getattr(adapter, "_active_fast_bucket", None)
    if isinstance(bucket, dict):
        bucket["active_light_evidence"] = copy.deepcopy(evidence)

    if batch.completed is True:
        live = module._finalize(adapter, continuation)
        live["scope"] = "analysis lightweight in-memory authored Advance -> final source checkpoint -> CLAIMABLE"
        live["lightHostEvidence"] = copy.deepcopy(evidence)
        return {"completed": True, "live": live}

    adapter._authored._capture_connected_engine_context(case, continuation["engineContext"])
    snapshot = module.capture_account(adapter, continuation)
    return {
        "completed": False,
        "pauseReason": "ONLINE_WINDOW_END",
        "commandCount": continuation["commands"],
        "ackCount": continuation["acknowledgements"],
        "currentUtcMs": int(batch.currentUtcMs),
        "nextCommandUtcMs": int(batch.nextCommandUtcMs),
        "snapshot": snapshot,
        "lightHostEvidence": copy.deepcopy(evidence),
    }


def run_lightweight_live(adapter: Any, dispatch: dict[str, Any], *, max_commands: int = 192,
                         legacy_writer: bool = False, inline_writer: bool = False,
                         include_cold_reconnect: bool = False) -> dict[str, Any]:
    """Drop-in analysis-only replacement for run_authored_live in BULK_FAST mode."""
    if legacy_writer or inline_writer or include_cold_reconnect:
        raise ValueError("lightweight live host supports only current external/no-cold-reconnect execution")
    module = _continuation_module()
    continuation = module.start(adapter, dispatch)
    advanced = advance_lightweight(
        adapter, continuation, max_commands=max_commands, online_until_utc_ms=None)
    if advanced.get("completed") is not True:
        raise RuntimeError("LIGHT_HOST_UNEXPECTED_INCOMPLETE")
    return advanced["live"]
