"""Connect an authored finished auto run to the real auto-settlement application.

The probe never fabricates a SETTLEMENT job, cargo, retainedBp, winner, RNG state,
or reward result.  It consumes the exact persisted CLAIMABLE PendingJobs/Resources/
checkpoint state produced by ``credit_authored_exploration_flow_probe`` and requires
the remaining account aggregates to come from one exact pre-dispatch account corpus.

All product settlement methods are real.  JSON, entity lookup, clock and storage are
the existing host ports.  If a matching durable account corpus is unavailable or its
character ids do not match the authored job, the probe returns UNSUPPORTED without
calling ClaimAuto or changing the authored input.  No native DataStorage is executed.
"""
from __future__ import annotations

import hashlib
import importlib
import json
import math
import re
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[3]
for relative in ("tools/msw", "tools/msw/probes", "tools/msw/tests/exploration",
                 "tools/msw/tests/lifecycle", "tools/msw/tests/storage"):
    sys.path.insert(0, str(ROOT / relative))

import credit_authored_exploration_flow_probe as authored
import credit_full_flow_probe as full_flow
import credit_connected_account_probe as connected_account
from credit_tagged_storage_ports import TaggedUserStoragePort


ACCOUNT_DOMAINS = (
    "PlayerCore", "Characters", "Squads", "ActiveRun", "Resources", "Inventory",
    "PendingJobs", "RunHistory", "QuestProgress", "AchievementProgress", "GeneralMail",
    "GameplayFactOutbox", "League",
)
SETTLEMENT_DOMAINS = (
    "PendingJobs", "Resources", "Inventory", "Characters", "RunHistory",
    "GameplayFactOutbox", "PlayerCore",
)
DRAIN_DOMAINS = ("QuestProgress", "AchievementProgress")
DOMAIN_COMPONENTS = {
    "PlayerCore": "script.PlayerCoreDataComponent",
    "Characters": "script.CharacterDataComponent",
    "Squads": "script.SquadDataComponent",
    "ActiveRun": "script.PlayerRunStateComponent",
    "Resources": "script.PlayerResourceComponent",
    "Inventory": "script.PlayerInventoryComponent",
    "PendingJobs": "script.PendingJobComponent",
    "RunHistory": "script.RunHistoryComponent",
    "QuestProgress": "script.PlayerQuestProgressComponent",
    "AchievementProgress": "script.PlayerAchievementProgressComponent",
    "GeneralMail": "script.PlayerGeneralMailComponent",
    "GameplayFactOutbox": "script.PlayerGameplayFactOutboxComponent",
    "League": "script.PlayerLeagueComponent",
}


def sha(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True)


def _payload_snapshot(payloads: dict[str, str], codec: full_flow.CodecMeter) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for key in ACCOUNT_DOMAINS:
        raw = payloads.get(key)
        if raw is None:
            continue
        row = codec.row(key, raw)
        stored = codec.encode(key, raw)
        decoded = codec.decode(key, stored)
        row["codecLogicalEqual"] = canonical(json.loads(decoded)) == canonical(json.loads(raw))
        result[key] = row
    return result


def _front_input_hashes(live: dict[str, Any]) -> dict[str, Any]:
    return {
        "jobIdSha256": sha(str(live.get("jobId", ""))),
        "squadIdSha256": sha(str(live.get("squadId", ""))),
        "PendingJobs": sha(str(live.get("_pending", ""))),
        "Resources": sha(str(live.get("_resources", ""))),
        "session": sha(str(live.get("_session", ""))),
        "checkpointRecords": sha(canonical(live.get("_checkpointRecords", {}))),
    }


def _response_meta(dto: dict[str, Any]) -> dict[str, Any]:
    raw = str(dto.get("payloadJson", ""))
    return {
        "ok": bool(dto.get("ok")),
        "code": str(dto.get("code", "")),
        "version": int(dto.get("version", 0) or 0),
        "payloadBytes": len(raw.encode("utf-8")),
        "payloadSha256": sha(raw),
    }


def _run_and_capture_authored_live(dispatch: dict[str, Any], max_commands: int | None) -> tuple[dict[str, Any], Any]:
    """Retain the exact Lua case used by worker1's authored live helper."""
    holder: dict[str, Any] = {}
    original = authored.cycle_probe.prepare_cycle

    def capture(*args: Any, **kwargs: Any):
        case = original(*args, **kwargs)
        holder["case"] = case
        return case

    authored.cycle_probe.prepare_cycle = capture
    try:
        live = authored.run_authored_live(dispatch, max_commands=max_commands)
    finally:
        authored.cycle_probe.prepare_cycle = original
    case = holder.get("case")
    if case is None:
        raise AssertionError("authored flow did not expose its actual execution case")
    if live["final"]["state"] != "CLAIMABLE" or not live["final"]["finished"]:
        raise AssertionError("authored input is not true finished/CLAIMABLE")
    return live, case


def _capture_authored_finished(max_commands: int | None = 192,
                               corpus: dict[str, Any] | None = None) -> tuple[dict[str, Any], dict[str, Any], Any, dict[str, Any]]:
    """Run the existing authored path from one exact pre-dispatch account corpus."""
    if corpus is None:
        corpus = connected_account.generate_account(profile="host-connected-settlement")
    pre_dispatch = {"logical": dict(corpus["_logical"]), "stored": dict(corpus["_stored"])}
    codec = full_flow.CodecMeter()
    dispatch = authored._measure_connected_dispatch(
        codec, pre_dispatch["logical"].get("GameplayFactOutbox", "{}"), "FAST",
        pre_dispatch_account=pre_dispatch)
    if dispatch.get("preDispatchAccountApplied") is not True:
        raise AssertionError("worker1 dispatch did not apply the exact pre-dispatch account")
    live, case = _run_and_capture_authored_live(dispatch, max_commands)
    return dispatch, live, case, corpus


def _consume_supplied_front(
        supplied_front: tuple[dict[str, Any], dict[str, Any], Any],
        account_corpus: dict[str, Any] | None) -> tuple[dict[str, Any], dict[str, Any], Any, dict[str, Any]]:
    """Validate and consume an already-authored finished front without regenerating it."""
    if not isinstance(supplied_front, tuple) or len(supplied_front) != 3:
        raise ValueError("supplied_front must be the exact (dispatch, live, case) tuple")
    dispatch, live, case = supplied_front
    if not isinstance(dispatch, dict) or not isinstance(live, dict) \
            or case is None or not hasattr(case, "lua") or not hasattr(case, "h"):
        raise ValueError("supplied_front contains an invalid dispatch/live/case")
    if live.get("_case") is not None and live.get("_case") is not case:
        raise ValueError("supplied_front case differs from the authored live producer case")
    final = live.get("final")
    if not isinstance(final, dict) or final.get("state") != "CLAIMABLE" or final.get("finished") is not True:
        raise ValueError("supplied_front live input must already be finished/CLAIMABLE")
    if live.get("jobId") != dispatch.get("jobId") or live.get("squadId") != dispatch.get("squadId"):
        raise ValueError("supplied_front dispatch/live identity mismatch")
    job = live.get("_job")
    if not isinstance(job, dict) or job.get("state") != "CLAIMABLE" \
            or job.get("jobId") != live.get("jobId"):
        raise ValueError("supplied_front private job is not the exact CLAIMABLE job")
    staged = dispatch.get("_preDispatchAccount")
    if not isinstance(staged, dict) or not isinstance(staged.get("logical"), dict) \
            or not isinstance(staged.get("stored"), dict):
        raise ValueError("supplied_front dispatch is missing its exact pre-dispatch account")
    derived_corpus = {
        "scope": "supplied authored pre-dispatch account",
        "_logical": dict(staged["logical"]),
        "_stored": dict(staged["stored"]),
    }
    _validate_supplied_corpus(derived_corpus)
    if account_corpus is not None:
        if account_corpus["_logical"] != derived_corpus["_logical"] \
                or account_corpus["_stored"] != derived_corpus["_stored"]:
            raise ValueError("account_corpus differs from supplied_front pre-dispatch account")
        corpus = account_corpus
    else:
        corpus = derived_corpus
    return dispatch, live, case, corpus


def _discover_account_corpus() -> dict[str, Any] | None:
    """Use the prime-owned exact account producer when it is present; never synthesize a fallback."""
    try:
        module = importlib.import_module("credit_connected_account_probe")
    except ModuleNotFoundError:
        return None
    for name in ("generate_account", "build_corpus", "produce_corpus", "run_probe"):
        function = getattr(module, name, None)
        if function is None:
            continue
        value = function()
        if isinstance(value, dict):
            # Accept either the corpus itself or a clearly named private adapter payload.
            for key in ("_corpus", "corpus", "accountCorpus", "exactAccount"):
                nested = value.get(key)
                if isinstance(nested, dict):
                    return nested
            return value
    return None


def _normalize_account_payloads(corpus: dict[str, Any] | None) -> tuple[dict[str, str], dict[str, Any]]:
    if corpus is None:
        return {}, {"code": "EXACT_ACCOUNT_CORPUS_UNAVAILABLE"}
    if isinstance(corpus.get("_logical"), dict):
        candidates = corpus["_logical"]
    else:
        candidates = corpus.get("payloads") if isinstance(corpus.get("payloads"), dict) else corpus
    if not isinstance(candidates, dict):
        return {}, {"code": "EXACT_ACCOUNT_PAYLOADS_INVALID", "missing": list(ACCOUNT_DOMAINS)}
    payloads: dict[str, str] = {}
    invalid: list[str] = []
    for key in ACCOUNT_DOMAINS:
        value = candidates.get(key)
        if not isinstance(value, str) or not value:
            continue
        try:
            json.loads(value)
        except json.JSONDecodeError:
            invalid.append(key)
            continue
        payloads[key] = value
    missing = [key for key in ACCOUNT_DOMAINS if key not in payloads]
    extras = sorted(str(key) for key in candidates if key not in ACCOUNT_DOMAINS)
    profile = str(corpus.get("profileCode", corpus.get("ownerProfileCode", "")))
    if not profile and "PlayerCore" in payloads:
        try:
            profile = str(json.loads(payloads["PlayerCore"]).get("ownerProfileCode", ""))
        except (TypeError, json.JSONDecodeError):
            profile = ""
    meta = {
        "code": "OK" if not missing and not extras and not invalid else "EXACT_ACCOUNT_DOMAIN_SET_MISMATCH",
        "missing": missing,
        "extra": extras,
        "invalidJson": invalid,
        "profileCode": profile,
        "source": str(corpus.get("scope", corpus.get("source", "connected-account-corpus"))),
    }
    return payloads, meta


def _validate_supplied_corpus(corpus: dict[str, Any]) -> None:
    if not isinstance(corpus, dict) or not isinstance(corpus.get("_logical"), dict) \
            or not isinstance(corpus.get("_stored"), dict):
        raise ValueError("account_corpus requires exact _logical/_stored maps")
    logical_keys = set(corpus["_logical"])
    stored_keys = set(corpus["_stored"])
    expected = set(ACCOUNT_DOMAINS)
    if logical_keys != expected or stored_keys != expected:
        raise ValueError("account_corpus must contain the exact current 13 registered domains")
    payloads, meta = _normalize_account_payloads(corpus)
    if meta["code"] != "OK" or set(payloads) != expected:
        raise ValueError("account_corpus contains invalid current-domain logical payloads")


def _shared_store_input(dispatch: dict[str, Any], corpus: dict[str, Any]) -> tuple[dict[str, dict[str, str]], str]:
    """Extract exact GLOBAL namespaces from the connected bootstrap/dispatch store map."""
    if "_connectedStores" in dispatch:
        source = dispatch["_connectedStores"]
        source_name = "dispatch"
    elif isinstance(corpus.get("_stores"), dict):
        source = corpus["_stores"]
        source_name = "corpus"
    else:
        return {}, "empty"
    if not isinstance(source, dict):
        raise ValueError("connected shared stores must be a namespace map")
    result: dict[str, dict[str, str]] = {}
    for namespace, bucket in source.items():
        if not isinstance(namespace, str):
            raise ValueError("connected storage namespace must be a string")
        if not namespace.startswith("GLOBAL:"):
            continue
        storage_name = namespace.removeprefix("GLOBAL:")
        if not storage_name or not isinstance(bucket, dict):
            raise ValueError("connected GLOBAL storage bucket is invalid: " + namespace)
        copied: dict[str, str] = {}
        for key, raw in bucket.items():
            if not isinstance(key, str) or not key or not isinstance(raw, str):
                raise ValueError("connected GLOBAL storage record is not an exact string pair")
            copied[key] = raw
        result[storage_name] = copied
    return result, source_name


def _completion_account_payloads(case: Any, live: dict[str, Any],
                                 pre_dispatch: dict[str, str]) -> tuple[dict[str, str], dict[str, Any]]:
    """Read all 13 exact logical values from the same finished live runtime."""
    exposed = live.get("_settlementDomains")
    if not isinstance(exposed, dict) or set(exposed) != set(SETTLEMENT_DOMAINS):
        raise AssertionError("worker1 did not expose the exact seven finished settlement domains")
    g = case.lua.globals()
    payloads: dict[str, str] = {}
    for domain in ACCOUNT_DOMAINS:
        component_name = DOMAIN_COMPONENTS[domain]
        component = g.owner.GetComponent(g.owner, component_name)
        if component is None or component.PayloadJson is None:
            raise AssertionError("finished live account component missing: " + domain)
        raw = str(component.PayloadJson)
        try:
            json.loads(raw)
        except json.JSONDecodeError as exc:
            raise AssertionError("finished live account payload is invalid JSON: " + domain) from exc
        payloads[domain] = raw
    for domain in SETTLEMENT_DOMAINS:
        if str(exposed[domain]) != payloads[domain]:
            raise AssertionError("worker1 finished domain diverged from same live component: " + domain)
    if payloads["PendingJobs"] != live["_pending"] or payloads["Resources"] != live["_resources"]:
        raise AssertionError("worker1 finished PendingJobs/Resources handoff diverged")
    changed = [domain for domain in ACCOUNT_DOMAINS if payloads[domain] != pre_dispatch[domain]]
    return payloads, {
        "domainCount": len(payloads),
        "changedFromPreDispatch": changed,
        "worker1FinishedSevenMatched": True,
    }


def _character_ids(raw: str) -> set[str]:
    data = json.loads(raw)
    return {str(row.get("characterId", "")) for row in data.get("characters", [])
            if isinstance(row, dict) and row.get("characterId")}


def _extend(case: Any, name: str, methods: set[str] | None = None) -> Any:
    """Load current product methods while preserving already loaded compatible methods."""
    h, g = case.h, case.lua.globals()
    previous = h.classes.pop(name, None)
    loaded = h.load_class(name, methods)
    if previous is not None:
        for key, value in previous.items():
            if loaded[key] is None:
                loaded[key] = value
    h.classes[name] = loaded
    g["_" + name] = loaded
    return loaded


def _install_settlement_products(case: Any) -> None:
    """Load only current authored methods required by ClaimAuto/ACK and settlement stages."""
    selections: dict[str, set[str] | None] = {
        "ExplorationSettlementApplicationLogic": {
            "ClaimAuto", "ClaimAutoSettleClaimableJob", "SupportSimulateAutoSettleJob",
            "SupportFinalizeAutoSettleJob", "ClaimAutoFinalizeResponse", "ApplyAutoCharacterMeta",
            "RecordClaimEvidence", "RevertAutoJobToClaimable", "AutoEnvelope",
        },
        "SettlementLogic": {"BuildProgressionDropItems", "BuildRewardCargo", "BuildRecoveredWallet",
                            "ComputeCargoExperience", "EnsureSettlement", "ResumeAll", "ApplyCurrentStage"},
        "FacilityJobApplicationLogic": {"AcknowledgeAutoExploration", "GetAutoExploration",
                                         "FinalizeUnitOfWork", "Result"},
        "AutoSnapshotRetentionLogic": {"EnsurePolicy", "EnsureBuckets", "ProjectReplayNodeLayout",
            "BuildArchiveRecord", "BuildScrubbedReplayParties", "BuildScrubbedReplayDecisionTrace",
            "Archive", "SaveArchive", "LoadArchive", "DeleteArchive", "ValidateReplayManifest", "RetainAcknowledgedDetail",
            "TrimSummaryHistory", "Cleanup"},
        "SharedEndgameStorageLogic": {"SaveUserJson", "LoadUserJson", "DeleteUserJson",
            "EnsurePolicy", "EnsureMakerCaches", "IsDurableRelease", "AppendIndexedSnapshotKeys",
            "BuildSnapshotQueryPort", "QuerySnapshots"},
        "SharedEndgameStorageSupportLogic": {"SupportQuerySnapshots", "SupportQueryMakerSnapshots",
                                               "SupportQueryDurableSnapshots"},
        "UtcSchedulePolicyLogic": None,
        "SharedStoragePolicyCatalogLogic": None,
        "SharedStorageLogic": None,
        "LiveOpsOverrideSupportLogic": {"Load"},
        "LiveOpsCatalogLogic": None,
        "OperationalFlagLogic": None,
        "ObjectiveCatalogLogic": None,
        "GameplayFactOutboxLogic": {"Stage", "Drain", "PrepareDrain"},
        "ObjectiveProgressLogic": None,
        "PlayerResourceSupportLogic": {"SupportAddWalletOnce", "SupportAddGoldOnce"},
        "CharacterMetaDomainSupportLogic": None,
        "CharacterMetaDomainPolicyLogic": None,
        "CharacterRelationshipCatalogLogic": None,
        "CharacterMetaDomainLogic": None,
        "ExpeditionProgressionDomainLogic": None,
        "DungeonResultReportLogic": None,
        "ManaStoneSettlementPolicyLogic": None,
        "MutationDifficultyPolicyLogic": None,
        "CharacterPersistencePolicyLogic": None,
    }
    for name, methods in selections.items():
        if name != "ObjectiveProgressLogic":
            _extend(case, name, methods)
            continue
        source = (ROOT / "RootDesk/MyDesk/Objectives/Application/ObjectiveProgressLogic.mlua").read_text(
            encoding="utf-8")
        current_methods = set(re.findall(r'^\tmethod\s+\w+\s+(\w+)\(', source, re.M))
        _extend(case, name, current_methods - {"ApplyConditionValue"})
        match = re.search(
            r'^\tmethod integer ApplyConditionValue\(table row, table fact, table condition\)\s*\n(.*?)^\tend\s*$',
            source, re.M | re.S)
        if match is None or match.group(1).count("count += 1") != 1:
            raise AssertionError("current ObjectiveProgress.ApplyConditionValue source boundary changed")
        # The host parser consumes the inline `end end` as part of the compound RHS.
        # Lower only the current authored scalar increment; every branch/result remains source-derived.
        body = match.group(1).replace("count += 1", "count = count + 1")
        case.lua.globals()._ObjectiveProgressLogic.ApplyConditionValue = case.lua.eval(
            "function(self,row,fact,condition)\n" + body + "\nend")


def _install_exact_account(case: Any, live: dict[str, Any], dispatch: dict[str, Any],
                           account_payloads: dict[str, str], profile_code: str,
                           shared_stores: dict[str, dict[str, str]]) -> None:
    lua, g = case.lua, case.lua.globals()
    _install_settlement_products(case)
    g._ExplorationSettlementApplicationLogic.CombineAutoFactsEnabled = bool(dispatch.get('_combineAutoFacts', True))
    g.owner.GetComponent(g.owner, 'script.PendingJobComponent').CompactSettledCheckpointsEnabled = bool(dispatch.get('_compactSettledCheckpoints', True))
    lua.execute(r'''
        -- Observe product-internal duplicate/mutated flags before their stable RPC
        -- envelopes intentionally omit them. These wrappers call the current methods
        -- unchanged and do not alter any result, payload or persistence decision.
        settlementLastFinalize=nil
        local settlementActualFinalize=_ExplorationSettlementApplicationLogic.ClaimAutoFinalizeResponse
        _ExplorationSettlementApplicationLogic.ClaimAutoFinalizeResponse=function(self,entity,unit,domains,data,result,refreshed,jobId)
            settlementLastFinalize={ok=result~=nil and result.ok==true,
                code=result~=nil and tostring(result.code or '') or '',
                duplicate=result~=nil and result.duplicate==true,
                mutated=result~=nil and result.mutated==true}
            return settlementActualFinalize(self,entity,unit,domains,data,result,refreshed,jobId)
        end
        settlementLastFacilityResult=nil
        local settlementActualFacilityResult=_FacilityJobApplicationLogic.Result
        _FacilityJobApplicationLogic.Result=function(self,domainResult,payloadJson,version)
            settlementLastFacilityResult={ok=domainResult~=nil and domainResult.ok==true,
                code=domainResult~=nil and tostring(domainResult.code or '') or '',
                duplicate=domainResult~=nil and domainResult.duplicate==true,
                mutated=domainResult~=nil and domainResult.mutated==true}
            return settlementActualFacilityResult(self,domainResult,payloadJson,version)
        end
        settlementArchiveCaptures={}
        local settlementActualArchive=_AutoSnapshotRetentionLogic.Archive
        _AutoSnapshotRetentionLogic.Archive=function(self,entity,data,job,simulation,completedAtUtcMs)
            local result=settlementActualArchive(self,entity,data,job,simulation,completedAtUtcMs)
            if result~=nil and result.ok==true and type(result.record)=='table'
                and type(result.storageKey)=='string' and result.storageKey~='' then
                table.insert(settlementArchiveCaptures,{phase=cyclePhase or '',
                    storageKey=result.storageKey,recordJson=_HttpService:JSONEncode(result.record)})
            end
            return result
        end
    ''')
    g.settlementProfileCode = profile_code or str(g.owner.PlayerComponent.ProfileCode)
    g.settlementDispatchKey = str(json.loads(live["_pending"])["jobs"][f"AUTO:{live['squadId']}"]["dispatchStorageKey"])
    g.settlementDispatchRaw = dispatch["_dispatchArchive"]
    g.settlementInitialGlobalRecords = lua.table_from(shared_stores, recursive=True)
    current = _current_payloads(g)
    if current != account_payloads:
        changed = [key for key in ACCOUNT_DOMAINS if current.get(key) != account_payloads.get(key)]
        raise AssertionError("same live account changed before ClaimAuto: " + repr(changed))
    if str(g.owner.PlayerComponent.ProfileCode) != g.settlementProfileCode:
        raise AssertionError("finished live owner profile does not match exact account corpus")
    lua.execute(r'''
        -- Run the current SharedEndgameStorageLogic methods against the same low-level
        -- host DataStorage port as the authored checkpoint/UoW path.  Only the native
        -- single-key primitives are added because the inherited cycle port already
        -- owns the persisted record table and Batch/Transact methods.
        function cycleStorage:SetAndWait(key,raw)
            assert(#key<=100 and #raw<=300000)
            local values={};values[key]=#raw
            table.insert(cycleIo,{phase=cyclePhase,method='SetAndWait',values=values,keys={key}})
            cycleRecords[key]=raw
            return 0
        end
        function cycleStorage:GetAndWait(key)
            local raw=cycleRecords[key]
            local values={};values[key]=raw~=nil and #raw or 0
            table.insert(cycleIo,{phase=cyclePhase,method='GetAndWait',values=values,keys={key}})
            if raw==nil then return 1000002,'' end
            return 0,raw
        end
        function cycleStorage:DeleteAndWait(key)
            local existed=cycleRecords[key]~=nil
            table.insert(cycleIo,{phase=cyclePhase,method='DeleteAndWait',values={},keys={key}})
            cycleRecords[key]=nil
            return existed and 0 or 1000002
        end
        settlementGlobalRecords={}
        for storageName,bucket in pairs(settlementInitialGlobalRecords) do
            local copied={}
            for key,raw in pairs(bucket) do copied[key]=raw end
            settlementGlobalRecords[storageName]=copied
        end
        settlementGlobalIo={}
        settlementGlobalStorage={}
        function settlementGlobalStorage:GetAndWait(key)
            local storageName=self.StorageName or ''
            local bucket=settlementGlobalRecords[storageName] or {}
            local raw=bucket[key]
            table.insert(settlementGlobalIo,{method='GetAndWait',storageName=storageName,key=key,
                bytes=raw~=nil and #raw or 0,missing=raw==nil})
            if raw==nil then return 1000002,'' end
            return 0,raw
        end
        function settlementGlobalStorage:SetAndWait(key,raw)
            local storageName=self.StorageName or ''
            local bucket=settlementGlobalRecords[storageName]
            if bucket==nil then bucket={};settlementGlobalRecords[storageName]=bucket end
            table.insert(settlementGlobalIo,{method='SetAndWait',storageName=storageName,key=key,
                bytes=#raw,missing=bucket[key]==nil})
            bucket[key]=raw
            return 0
        end
        function settlementGlobalStorage:UpdateAndWait(key,expected,raw)
            local storageName=self.StorageName or ''
            local bucket=settlementGlobalRecords[storageName]
            if bucket==nil then bucket={};settlementGlobalRecords[storageName]=bucket end
            if bucket[key]~=expected then
                table.insert(settlementGlobalIo,{method='UpdateAndWait',storageName=storageName,key=key,
                    bytes=#raw,missing=bucket[key]==nil,code=2000000})
                return 2000000,bucket[key]
            end
            table.insert(settlementGlobalIo,{method='UpdateAndWait',storageName=storageName,key=key,
                bytes=#raw,missing=false,code=0})
            bucket[key]=raw
            return 0,raw
        end
        local priorGetGlobal=_DataStorageService.GetGlobalDataStorage
        _DataStorageService.GetGlobalDataStorage=function(_,storageName)
            local port=setmetatable({StorageName=storageName},{__index=settlementGlobalStorage})
            return port
        end
        local job=pending:CreateWorkingCopy().jobs['AUTO:'..authoredSquadId]
        if job.liveCheckpoint.kind~='LIVE_JOURNAL_V1' then cycleRecords[settlementDispatchKey]=settlementDispatchRaw end
        local accountLayout=_PersistenceAccountLayoutLogic:Expand(cycleRecords,_PersistenceDomainRegistryLogic:GetStorageKeys())
        assert(accountLayout.ok,accountLayout.code)
        coordinator._T={accountLayout=accountLayout.state};coordinator:Initialize()
        manager.LoadComplete=true;manager.LoadSucceeded=true;manager.RequestReady=true;manager.UnsafeSession=false
        manager.Entity=owner; coordinator.Entity=owner
        -- Replace the harness-wide permissive flag stub with the current storage-backed
        -- implementation. Missing global documents resolve through current catalog
        -- defaults only after successful native-shaped reads.
        _LiveOpsCatalogLogic.IsReady=false
        _LiveOpsCatalogLogic.Events=nil;_LiveOpsCatalogLogic.Flags=nil;_LiveOpsCatalogLogic.Messages=nil
        _LiveOpsCatalogLogic.RefreshInProgress=false;_LiveOpsCatalogLogic.RefreshRequested=false
        _OperationalFlagLogic.Values={};_OperationalFlagLogic.LastVerifiedAt=0
        _OperationalFlagLogic.RefreshInProgress=false;_OperationalFlagLogic.RefreshGeneration=0
        assert(_LiveOpsCatalogLogic:EnsureLoaded(),
            'current LiveOps catalog did not load code='..tostring(_LiveOpsCatalogLogic.LastErrorCode))
        _OperationalFlagLogic:RefreshCatalog()
        assert(_OperationalFlagLogic.LastVerifiedAt==DateTime.UtcNow.Elapsed,
            'current operational flags were not verified from storage last='..tostring(_OperationalFlagLogic.LastVerifiedAt)
                ..' now='..tostring(DateTime.UtcNow.Elapsed)..' liveOps='..tostring(_LiveOpsCatalogLogic.LastErrorCode)
                ..' policy='..tostring(_SharedStoragePolicyCatalogLogic.LastErrorCode)
                ..' globalReads='..tostring(#settlementGlobalIo))
        assert(_OperationalFlagLogic:IsFeatureEnabled('OBJECTIVES_ENABLED'),
            'current OBJECTIVES_ENABLED storage/default policy disabled settlement fact drain')
    ''')
    # Archive bodies now use the authored tagged Batch API. Reuse the bounded
    # native port: it preserves underlying writes/ACKs and labels their one trace.
    if not hasattr(case, 'tagged_storage_port'):
        case.tagged_storage_port = TaggedUserStoragePort()
    case.tagged_storage_port.install(case.h, g.owner)


def _current_payloads(g: Any) -> dict[str, str]:
    result: dict[str, str] = {}
    for domain in ACCOUNT_DOMAINS:
        component = g.owner.GetComponent(g.owner, DOMAIN_COMPONENTS[domain])
        if component is None or component.PayloadJson is None:
            raise AssertionError("account component missing while measuring settlement: " + domain)
        result[domain] = str(component.PayloadJson)
    return result


def _current_shared_stores(g: Any) -> dict[str, dict[str, str]]:
    result: dict[str, dict[str, str]] = {}
    for storage_name, bucket in g.settlementGlobalRecords.items():
        if not isinstance(storage_name, str) or bucket is None or not hasattr(bucket, "items"):
            raise AssertionError("connected shared-store observation contains an invalid bucket")
        copied: dict[str, str] = {}
        for key, value in bucket.items():
            if not isinstance(key, str) or not isinstance(value, str):
                raise AssertionError("connected shared-store observation changed raw record shape")
            copied[key] = value
        result["GLOBAL:" + storage_name] = copied
    return result


def _logical_equal(left: str, right: str) -> bool:
    return canonical(json.loads(left)) == canonical(json.loads(right))


def _prepare_initial_durable(case: Any, payloads: dict[str, str], initial_stored: dict[str, str],
                             codec: full_flow.CodecMeter) -> dict[str, Any]:
    """Preserve existing durable account bytes; fill only absent domains from the initial corpus."""
    g = case.lua.globals()
    existing, filled = [], []
    expanded = codec.expand_physical(dict(g.cycleRecords.items()))
    for domain in ACCOUNT_DOMAINS:
        current = expanded.get(domain)
        if current is not None:
            stored = str(current)
            decoded = codec.decode(domain, stored)
            if not _logical_equal(decoded, payloads[domain]):
                raise AssertionError("existing durable account value diverges from finished live logical: " + domain)
            existing.append(domain)
            continue
        stored = initial_stored.get(domain)
        if not isinstance(stored, str) or not stored:
            raise AssertionError("pre-dispatch stored domain missing for durable fill: " + domain)
        decoded = codec.decode(domain, stored)
        if not _logical_equal(decoded, payloads[domain]):
            raise AssertionError(
                "finished live domain changed without a durable record; explicit persistence is required: " + domain)
        g.cycleRecords[domain] = stored
        filled.append(domain)
    return {
        "existingPreserved": existing,
        "missingFilledFromInitialStored": filled,
        "existingCount": len(existing),
        "filledCount": len(filled),
        "all13LogicalVerified": len(existing) + len(filled) == len(ACCOUNT_DOMAINS),
        "existingRawPreserved": True,
        "filledRawEqualsInitialStored": True,
    }


def _claim(case: Any, job_id: str, squad_id: str, action: str) -> Any:
    g = case.lua.globals()
    return g._ExplorationSettlementApplicationLogic.ClaimAuto(
        g._ExplorationSettlementApplicationLogic, g.owner, squad_id, job_id, action)


def _ack(case: Any, job_id: str, squad_id: str, action: str) -> Any:
    g = case.lua.globals()
    return g._FacilityJobApplicationLogic.AcknowledgeAutoExploration(
        g._FacilityJobApplicationLogic, g.owner, squad_id, job_id, action)


def _json_result(case: Any, value: Any) -> dict[str, Any]:
    g = case.lua.globals()
    return json.loads(str(g._HttpService.JSONEncode(g._HttpService, value)))


def _storage_event_count(g: Any) -> int:
    return len(list(g.cycleIo.values()))


def _storage_events(g: Any) -> list[dict[str, Any]]:
    return json.loads(str(g._HttpService.JSONEncode(g._HttpService, g.cycleIo)))


def _event_summary(events: list[dict[str, Any]]) -> dict[str, Any]:
    read_methods = {"GetAndWait", "BatchGetAndWait"}
    write_methods = {"SetAndWait", "BatchSetAndWait", "TransactSetAndWait",
                     "DeleteAndWait", "BatchDeleteAndWait"}
    reads = sum(1 for row in events if row.get("method") in read_methods)
    writes = sum(1 for row in events if row.get("method") in write_methods)
    write_bytes = sum(sum(int(value) for value in (row.get("values") or {}).values())
                      for row in events if row.get("method") in write_methods)
    return {"calls": len(events), "reads": reads, "writes": writes, "writeArgumentBytes": write_bytes}


def _public_storage_key(key: str) -> str:
    return key if key in ACCOUNT_DOMAINS else "detached:" + sha(key)


def _public_events(events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    public_rows: list[dict[str, Any]] = []
    for row in events:
        projected: dict[str, Any] = {
            "phase": row.get("phase", ""),
            "method": row.get("method", ""),
        }
        values = row.get("values") or {}
        if values:
            projected["values"] = {_public_storage_key(str(key)): int(value)
                                   for key, value in values.items()}
        keys = row.get("keys") or []
        if keys:
            projected["keys"] = [_public_storage_key(str(key)) for key in keys]
        if "bytes" in row:
            projected["bytes"] = int(row.get("bytes", 0) or 0)
        if "missing" in row:
            projected["missing"] = bool(row.get("missing"))
        if "key" in row:
            projected["keySha256"] = sha(str(row.get("key", "")))
        if "storageName" in row:
            projected["storageNameSha256"] = sha(str(row.get("storageName", "")))
        public_rows.append(projected)
    return public_rows


def _record_snapshot(g: Any) -> dict[str, dict[str, Any]]:
    rows: dict[str, dict[str, Any]] = {}
    for key, value in g.cycleRecords.items():
        raw = str(value)
        rows[_public_storage_key(str(key))] = {"bytes": len(raw.encode("utf-8")), "sha256": sha(raw)}
    return rows


def _restore_account_from_durable(case: Any, codec: full_flow.CodecMeter) -> dict[str, str]:
    """Cold-decode the exact 13 durable account values back into the same host owner."""
    g = case.lua.globals()
    restored: dict[str, str] = {}
    expanded = codec.expand_physical(dict(g.cycleRecords.items()))
    for domain in ACCOUNT_DOMAINS:
        stored = expanded.get(domain)
        if stored is None:
            raise AssertionError("cold retry durable domain missing: " + domain)
        logical = codec.decode(domain, str(stored))
        component = g.owner.GetComponent(g.owner, DOMAIN_COMPONENTS[domain])
        if component is None or component.RestorePayload is None:
            raise AssertionError("cold retry component cannot restore: " + domain)
        component.RestorePayload(component, logical)
        restored[domain] = logical
    case.lua.execute(r'''
        pending._T={}
        local accountLayout=_PersistenceAccountLayoutLogic:Expand(cycleRecords,_PersistenceDomainRegistryLogic:GetStorageKeys())
        assert(accountLayout.ok,accountLayout.code)
        coordinator._T={accountLayout=accountLayout.state};coordinator:Initialize()
        manager.LoadComplete=true;manager.LoadSucceeded=true;manager.RequestReady=true;manager.UnsafeSession=false
    ''')
    return restored


def exercise_acknowledged_retention_cleanup(settled: dict[str, Any]) -> dict[str, Any]:
    """Age one real acknowledged archive and trigger cleanup through the normal Get action.

    ClaimAuto and AcknowledgeAutoExploration must already have run on ``settled``.  This
    helper advances only the host server clock to the archive's authored purge deadline;
    it does not inject a job, archive, history row, reward, or storage identifier.
    """
    if settled.get("status") != "OK" or settled.get("ack", {}).get("jobRemoved") is not True:
        raise ValueError("retention cleanup requires one successful actual ClaimAuto + ACK result")
    case = settled.get("_case")
    if case is None:
        raise ValueError("retention cleanup requires the exact connected settlement case")
    g = case.lua.globals()
    live = settled.get("_live") or {}
    job_id, squad_id = str(live.get("jobId", "")), str(live.get("squadId", ""))
    archive = settled.get("_retainedArchive")
    storage_key = str(settled.get("_retainedArchiveKey", ""))
    if not job_id or not squad_id or not isinstance(archive, dict) or not storage_key:
        raise AssertionError("settlement did not expose its actual acknowledged retention inputs")
    if storage_key != "auto-snapshot:" + job_id:
        raise AssertionError("retained archive key does not bind to actual settlement job identity")
    purge_at = archive.get("purgeAtUtcMs")
    if type(purge_at) is not int or purge_at <= int(g.DateTime.UtcNow.Elapsed):
        raise AssertionError("actual retained archive lacks a future integer purge deadline")

    pending_before = json.loads(str(g.pending.PayloadJson))
    if f"AUTO:{squad_id}" in pending_before.get("jobs", {}):
        raise AssertionError("ACK did not remove the active auto job before retention aging")
    retained = pending_before.get("autoSnapshotArchive", {}).get(job_id)
    if not isinstance(retained, dict) or retained.get("kind") != "AUTO_DETAIL_REF_V1" \
            or retained.get("purgeAtUtcMs") != purge_at:
        raise AssertionError("ACK did not retain the exact tagged known archive reference")
    archive_raw = g.cycleRecords[storage_key]
    if archive_raw is None:
        raise AssertionError("ACK removed retained archive before its authored deadline")
    archive_manifest_raw = str(archive_raw)
    archive_manifest = json.loads(archive_manifest_raw)
    detail_reference = archive_manifest.get("detailCheckpoint") if isinstance(archive_manifest, dict) else None
    chunk_keys: list[str] = []
    chunk_bodies: dict[str, str] = {}
    if detail_reference is not None:
        if not isinstance(detail_reference, dict):
            raise AssertionError("retained archive detail checkpoint reference is malformed")
        prefix = str(detail_reference.get("prefix", ""))
        count = detail_reference.get("count")
        if not prefix or type(count) is not int or count < 1 or count > 8:
            raise AssertionError("retained archive detail checkpoint reference is incomplete")
        for index in range(1, count + 1):
            key = f"{prefix}:{index}"
            raw = g.cycleRecords[key]
            if raw is None:
                raise AssertionError("retained archive checkpoint chunk missing before expiry")
            chunk_keys.append(key)
            chunk_bodies[key] = str(raw)
    history_before = canonical(pending_before.get("autoResultHistory", {}))

    # One millisecond before the authored deadline, the normal public Get path must keep
    # the retained reference, manifest and every checkpoint chunk byte-for-byte intact.
    pre_expiry_io_before = _storage_event_count(g)
    g.cyclePhase = "CONNECTED_ACKED_RETENTION_PRE_EXPIRY"
    g.DateTime.UtcNow.Elapsed = purge_at - 1
    pre_expiry_result = g._FacilityJobApplicationLogic.GetAutoExploration(
        g._FacilityJobApplicationLogic, g.owner, squad_id)
    if not pre_expiry_result.ok:
        raise AssertionError("normal pre-expiry GetAutoExploration failed: " + str(pre_expiry_result.code))
    pre_expiry_events = _storage_events(g)[pre_expiry_io_before:]
    pending_pre_expiry = json.loads(str(g.pending.PayloadJson))
    retained_pre_expiry = pending_pre_expiry.get("autoSnapshotArchive", {}).get(job_id)
    if canonical(retained_pre_expiry) != canonical(retained):
        raise AssertionError("normal pre-expiry Get changed the retained archive reference")
    manifest_unchanged = g.cycleRecords[storage_key] is not None \
        and str(g.cycleRecords[storage_key]) == archive_manifest_raw
    chunks_unchanged = all(g.cycleRecords[key] is not None
                           and str(g.cycleRecords[key]) == raw for key, raw in chunk_bodies.items())
    if not manifest_unchanged or not chunks_unchanged:
        raise AssertionError("normal pre-expiry Get changed retained archive durable bytes")
    if canonical(pending_pre_expiry.get("autoResultHistory", {})) != history_before:
        raise AssertionError("normal pre-expiry Get changed compact summary history")
    protected_keys = {storage_key, *chunk_keys}
    if any(row.get("method") in {"DeleteAndWait", "BatchDeleteAndWait"}
           and protected_keys.intersection(str(key) for key in (row.get("keys") or []))
           for row in pre_expiry_events):
        raise AssertionError("normal pre-expiry Get attempted to delete retained archive data")

    # Cleanup becomes eligible at the exact authored deadline (`deadline <= nowUtcMs`).
    io_before = _storage_event_count(g)
    g.cyclePhase = "CONNECTED_ACKED_RETENTION_CLEANUP"
    g.DateTime.UtcNow.Elapsed = purge_at
    result = g._FacilityJobApplicationLogic.GetAutoExploration(
        g._FacilityJobApplicationLogic, g.owner, squad_id)
    if not result.ok:
        raise AssertionError("normal GetAutoExploration retention cleanup failed: " + str(result.code))
    events = _storage_events(g)[io_before:]
    pending_after = json.loads(str(g.pending.PayloadJson))
    retained_after = pending_after.get("autoSnapshotArchive", {}).get(job_id)
    if retained_after is not None:
        raise AssertionError("expired acknowledged retention reference remained after successful cleanup")
    if g.cycleRecords[storage_key] is not None:
        raise AssertionError("expired acknowledged archive remained after successful known-key delete")
    if any(g.cycleRecords[key] is not None for key in chunk_keys):
        raise AssertionError("expired acknowledged archive checkpoint chunks remained after cleanup")
    history_after = canonical(pending_after.get("autoResultHistory", {}))
    if history_after != history_before:
        raise AssertionError("compact acknowledged detail cleanup changed summary history")
    matching_reads = [row for row in events if row.get("method") == "GetAndWait"
                      and storage_key in (row.get("keys") or [])]
    matching_deletes = [row for row in events if row.get("method") == "DeleteAndWait"
                        and storage_key in (row.get("keys") or [])]
    if len(matching_reads) != 1 or len(matching_deletes) != 1:
        raise AssertionError("normal cleanup did not perform exactly one known archive read/delete")
    chunk_deletes = [row for row in events if row.get("method") == "BatchDeleteAndWait"
                     and set(row.get("keys") or []) == set(chunk_keys)] if chunk_keys else []
    if chunk_keys and len(chunk_deletes) != 1:
        raise AssertionError("normal cleanup did not delete the exact retained archive checkpoint chunks")
    return {
        "normalAction": "FacilityJobApplicationLogic.GetAutoExploration",
        "retainedReferenceCapturedByAck": True,
        "deadlinePreserved": retained.get("purgeAtUtcMs") == purge_at,
        "preExpiryNormalGetExecuted": True,
        "preExpiryAtUtcMs": purge_at - 1,
        "cleanupAtUtcMs": purge_at,
        "archiveBodyUnchangedUntilExpiry": manifest_unchanged,
        "archiveChunksUnchangedUntilExpiry": chunks_unchanged,
        "archiveChunkCount": len(chunk_keys),
        "preExpiryDeleteAttempts": 0,
        "expiredReferenceRemoved": True,
        "expiredArchiveDeleted": True,
        "expiredArchiveChunksDeleted": all(g.cycleRecords[key] is None for key in chunk_keys),
        "summaryHistoryUnchanged": True,
        "readCountForKnownKey": len(matching_reads),
        "deleteCountForKnownKey": len(matching_deletes),
        "chunkDeleteCallCount": len(chunk_deletes),
        "preExpiryStorage": {**_event_summary(pre_expiry_events), "events": _public_events(pre_expiry_events)},
        "storage": {**_event_summary(events), "events": _public_events(events)},
        "_afterPayloads": _current_payloads(g),
        "_afterRecords": {str(key): str(value) for key, value in g.cycleRecords.items()},
        "_afterSharedStores": _current_shared_stores(g),
        "_archiveStorageKey": storage_key,
    }


def _all_account_logical_equal(left: dict[str, str], right: dict[str, str]) -> bool:
    return all(_logical_equal(left[key], right[key]) for key in ACCOUNT_DOMAINS)


def _account_logical_mismatches(left: dict[str, str], right: dict[str, str]) -> list[str]:
    return [key for key in ACCOUNT_DOMAINS if not _logical_equal(left[key], right[key])]


def _json_diff_paths(left: Any, right: Any, path: str = "$", limit: int = 24) -> list[str]:
    differences: list[str] = []

    def walk(a: Any, b: Any, current: str) -> None:
        if len(differences) >= limit:
            return
        if type(a) is not type(b):
            differences.append(current + ":type")
            return
        if isinstance(a, dict):
            for key in sorted(set(a) | set(b), key=str):
                child = current + "." + str(key)
                if key not in a or key not in b:
                    differences.append(child + ":missing")
                else:
                    walk(a[key], b[key], child)
                if len(differences) >= limit:
                    return
            return
        if isinstance(a, list):
            if len(a) != len(b):
                differences.append(current + ":length")
                return
            for index, (av, bv) in enumerate(zip(a, b)):
                walk(av, bv, current + f"[{index}]")
                if len(differences) >= limit:
                    return
            return
        if a != b:
            differences.append(current)

    walk(left, right, path)
    return differences


def measure_connected_settlement(
        account_corpus: dict[str, Any] | None = None, *, max_commands: int | None = 192,
        supplied_front: tuple[dict[str, Any], dict[str, Any], Any] | None = None,
        include_diagnostics: bool = True) -> dict[str, Any]:
    if type(include_diagnostics) is not bool:
        raise ValueError("include_diagnostics must be a boolean")
    if account_corpus is not None:
        _validate_supplied_corpus(account_corpus)
    if supplied_front is None:
        dispatch, live, case, produced_corpus = _capture_authored_finished(
            max_commands=max_commands, corpus=account_corpus)
        front_source = "generated"
    else:
        dispatch, live, case, produced_corpus = _consume_supplied_front(supplied_front, account_corpus)
        front_source = "supplied"
    input_hashes = _front_input_hashes(live)
    pre_dispatch_payloads, account_meta = _normalize_account_payloads(
        account_corpus if account_corpus is not None else produced_corpus)
    initial_stored = dict((account_corpus if account_corpus is not None else produced_corpus)["_stored"])
    unsupported = {
        "status": "UNSUPPORTED",
        "code": account_meta.get("code", "EXACT_ACCOUNT_CORPUS_UNAVAILABLE"),
        "frontUntouched": True,
        "input": input_hashes,
        "missing": account_meta.get("missing", list(ACCOUNT_DOMAINS)),
        "operationalPassClaimed": False,
        "nativeDataStorageExecuted": False,
    }
    if account_meta.get("code") != "OK":
        return unsupported
    if dispatch.get("preDispatchAccountApplied") is not True:
        unsupported["code"] = "PRE_DISPATCH_ACCOUNT_NOT_APPLIED"
        unsupported["missing"] = []
        return unsupported

    account_payloads, completion_meta = _completion_account_payloads(
        case, live, pre_dispatch_payloads)
    account_meta = dict(account_meta)
    account_meta["completion"] = completion_meta
    job = live["_job"]
    expected_ids = [str(value) for value in job.get("snapshot", {}).get("memberIds", [])]
    actual_ids = _character_ids(account_payloads["Characters"])
    missing_ids = [value for value in expected_ids if value not in actual_ids]
    if missing_ids:
        unsupported["code"] = "EXACT_CHARACTER_INPUT_MISMATCH"
        unsupported["missingCharacterIds"] = missing_ids
        return unsupported

    g = case.lua.globals()
    profile_code = account_meta.get("profileCode", "")
    shared_store_input, shared_store_source = _shared_store_input(dispatch, produced_corpus)
    _install_exact_account(case, live, dispatch, account_payloads, profile_code, shared_store_input)
    operational_events = json.loads(str(g._HttpService.JSONEncode(g._HttpService, g.settlementGlobalIo)))
    operational_reads = [row for row in operational_events if row.get("method") == "GetAndWait"]
    operational_writes = [row for row in operational_events
                          if row.get("method") in {"SetAndWait", "UpdateAndWait"}]
    if not operational_reads:
        raise AssertionError("current operational flag/catalog path performed no shared-storage reads")
    codec = full_flow.CodecMeter()
    before = _current_payloads(g)
    if before != account_payloads:
        raise AssertionError("settlement adapter changed same-live 13-domain input")
    if before["PendingJobs"] != live["_pending"] or before["Resources"] != live["_resources"]:
        raise AssertionError("adapter changed exact authored PendingJobs/Resources before ClaimAuto")
    durable_input = _prepare_initial_durable(case, before, initial_stored, codec)
    before_rows = _payload_snapshot(before, codec)
    before_records = _record_snapshot(g)
    preclaim_records = {str(key): str(value) for key, value in g.cycleRecords.items()}
    io_before = _storage_event_count(g)

    g.cyclePhase = "CONNECTED_SETTLEMENT_CLAIM"
    settlement_action = "connected-settlement"
    success = _claim(case, live["jobId"], live["squadId"], settlement_action)
    success_dto = _json_result(case, success)
    success_internal = _json_result(case, g.settlementLastFinalize)
    if not success.ok:
        failed_events = _storage_events(g)[io_before:]
        return {
            "status": "UNSUPPORTED",
            "code": "PRODUCT_CLAIM_AUTO_FAILED_" + str(success.code),
            "frontUntouched": False,
            "input": input_hashes,
            "before": before_rows,
            "response": _response_meta(success_dto),
            "storage": {"events": failed_events, **_event_summary(failed_events)},
            "operationalPassClaimed": False,
            "nativeDataStorageExecuted": False,
        }
    after_success = _current_payloads(g)
    success_rows = _payload_snapshot(after_success, codec)
    io_after_success = _storage_event_count(g)
    all_events_after_success = _storage_events(g)
    claim_events = all_events_after_success[io_before:io_after_success]
    success_job = json.loads(after_success["PendingJobs"])["jobs"][f"AUTO:{live['squadId']}"]
    if success_job.get("state") != "SETTLEMENT" or success_job.get("result", {}).get("status") != "COMPLETE":
        raise AssertionError("actual ClaimAuto did not create a complete settlement job")
    archive_captures_after_success = json.loads(str(g._HttpService.JSONEncode(
        g._HttpService, g.settlementArchiveCaptures)))
    success_archive_rows = [row for row in archive_captures_after_success
                            if row.get("phase") == "CONNECTED_SETTLEMENT_CLAIM"]
    if len(success_archive_rows) != 1:
        raise AssertionError("actual success ClaimAuto did not produce exactly one retained archive")
    retained_archive_key = str(success_archive_rows[0].get("storageKey", ""))
    retained_archive = json.loads(str(success_archive_rows[0].get("recordJson", "")))
    if retained_archive_key == "" or not isinstance(retained_archive, dict):
        raise AssertionError("actual success ClaimAuto retained archive capture is invalid")

    if include_diagnostics:
        duplicate_before = dict(after_success)
        duplicate_io_before = io_after_success
        g.cyclePhase = "CONNECTED_SETTLEMENT_DUPLICATE"
        duplicate = _claim(case, live["jobId"], live["squadId"], "connected-settlement-duplicate")
        duplicate_dto = _json_result(case, duplicate)
        duplicate_internal = _json_result(case, g.settlementLastFinalize)
        duplicate_after = _current_payloads(g)
        duplicate_io_after = _storage_event_count(g)
        if not duplicate.ok or duplicate_internal.get("duplicate") is not True \
                or duplicate_internal.get("mutated") is not False:
            raise AssertionError("duplicate ClaimAuto did not take the actual duplicate path")
        duplicate_events = _storage_events(g)[duplicate_io_before:duplicate_io_after]
        duplicate_storage = _event_summary(duplicate_events)
        duplicate_claim_report = {
            "executed": True,
            "duplicate": duplicate_internal["duplicate"],
            "mutated": duplicate_internal["mutated"],
            "rpcEnvelopeFieldCount": len(duplicate_dto),
            "rpcEnvelopeOmitsInternalDuplicate": "duplicate" not in duplicate_dto,
            "payloadsUnchanged": duplicate_before == duplicate_after,
            "storageCallsAdded": duplicate_io_after - duplicate_io_before,
            "storageReadsAdded": duplicate_storage["reads"],
            "storageWritesAdded": duplicate_storage["writes"],
            "events": _public_events(duplicate_events),
        }
    else:
        duplicate_events = []
        duplicate_claim_report = {"executed": False}

    retry_after: dict[str, str] | None = None
    if include_diagnostics:
        # Freeze the exact same finished live case before ClaimAuto. Rewind every durable
        # record and every account domain to those bytes for the injected failure branch;
        # do not regenerate another run/RNG/session/job.
        g.settlementRewindRecords = case.lua.table_from(preclaim_records)
        case.lua.execute(r'''
            for key,_ in pairs(cycleRecords) do cycleRecords[key]=nil end
            for key,raw in pairs(settlementRewindRecords) do cycleRecords[key]=raw end
        ''')
        failure_before = _restore_account_from_durable(case, codec)
        if not _all_account_logical_equal(failure_before, before) \
                or not _all_account_logical_equal(_current_payloads(g), before):
            raise AssertionError("same-case rewind did not restore exact finished 13-domain input")
        case.lua.execute(r'''
            settlementOriginalTransact=cycleStorage.TransactSetAndWait
            settlementFailOwnerOnce=true
            cycleStorage.TransactSetAndWait=function(self,values)
                if settlementFailOwnerOnce then
                    settlementFailOwnerOnce=false
                    local event={phase='CONNECTED_SETTLEMENT_FAILURE',method='TransactSetAndWait',values={}}
                    for key,raw in pairs(values) do event.values[key]=#raw end
                    table.insert(cycleIo,event)
                    return 1000005,{}
                end
                return settlementOriginalTransact(self,values)
            end
            cyclePhase='CONNECTED_SETTLEMENT_FAILURE'
        ''')
        failure_io_before = _storage_event_count(g)
        failed = _claim(case, live["jobId"], live["squadId"], settlement_action)
        failure_io_after = _storage_event_count(g)
        failure_events = _storage_events(g)[failure_io_before:failure_io_after]
        failure_storage = _event_summary(failure_events)
        failure_after = _current_payloads(g)
        if failed.ok:
            raise AssertionError("injected owner failure unexpectedly succeeded")
        if not _all_account_logical_equal(failure_after, failure_before):
            raise AssertionError("failed ClaimAuto did not restore every account participant")
        durable_after_failure = _record_snapshot(g)
        restored = _restore_account_from_durable(case, codec)
        if not _all_account_logical_equal(restored, failure_before) \
                or not _all_account_logical_equal(_current_payloads(g), failure_before):
            raise AssertionError("cold retry did not restore exact 13-domain durable input")
        case.lua.execute(r'''
            cycleStorage.TransactSetAndWait=settlementOriginalTransact
            cyclePhase='CONNECTED_SETTLEMENT_COLD_RETRY'
        ''')
        retry_io_before = _storage_event_count(g)
        retry = _claim(case, live["jobId"], live["squadId"], settlement_action)
        retry_io_after = _storage_event_count(g)
        retry_events = _storage_events(g)[retry_io_before:retry_io_after]
        retry_storage = _event_summary(retry_events)
        retry_after = _current_payloads(g)
        if not retry.ok:
            raise AssertionError(f"ClaimAuto retry failed after exact reload: {retry.code}")
        retry_mismatches = _account_logical_mismatches(retry_after, after_success)
        retry_diff_paths = {
            domain: _json_diff_paths(json.loads(after_success[domain]), json.loads(retry_after[domain]))
            for domain in retry_mismatches
        }
        if retry_mismatches:
            raise AssertionError("failure/retry changed final account domains: "
                                 + canonical({"domains": retry_mismatches, "paths": retry_diff_paths}))
        retry_job = json.loads(retry_after["PendingJobs"])["jobs"][f"AUTO:{live['squadId']}"]
        retry_result_equal = canonical(retry_job.get("result")) == canonical(success_job.get("result"))
        if not retry_result_equal:
            raise AssertionError("failure/retry changed final settlement result")
        failure_retry_report = {
            "executed": True,
            "firstCode": str(failed.code),
            "firstPayloadsRestored": failure_after == failure_before,
            "coldReloadAll13Exact": restored == failure_before,
            "retryOk": bool(retry.ok),
            "retryResourcesEqualSuccess": canonical(json.loads(retry_after["Resources"])) == canonical(json.loads(after_success["Resources"])),
            "retryInventoryEqualSuccess": canonical(json.loads(retry_after["Inventory"])) == canonical(json.loads(after_success["Inventory"])),
            "retryResultEqualSuccess": retry_result_equal,
            "retryAll13LogicalEqualSuccess": not retry_mismatches,
            "logicalDifferenceDomains": retry_mismatches,
            "currentEpochOrPrivateArchiveLogicalDifferences": [],
            "completionDomainCount": completion_meta["domainCount"],
            "durableAfterFailure": durable_after_failure,
            "sameClientActionIdForSuccessFailureRetry": True,
            "coldReadCostScope": "excluded: direct host cycleRecords decode/RestorePayload; no native GetAndWait is issued for this cold-retry reload",
            "coldReadNativeGetCalls": 0,
            "failureStorage": {**failure_storage, "events": _public_events(failure_events)},
            "coldRetryStorage": {**retry_storage, "events": _public_events(retry_events)},
        }
    else:
        failure_retry_report = {"executed": False}

    # ACK the current successful settlement state. Duplicate diagnostics are deliberately
    # outside the normal lifecycle so the diagnostics-off path performs only real success work.
    ack_io_before = _storage_event_count(g)
    g.cyclePhase = "CONNECTED_SETTLEMENT_ACK"
    ack = _ack(case, live["jobId"], live["squadId"], "connected-settlement-ack")
    ack_internal = _json_result(case, g.settlementLastFacilityResult)
    if not ack.ok or ack_internal.get("mutated") is not True:
        raise AssertionError(f"actual settlement ACK failed: {ack.code}")
    after_ack = _current_payloads(g)
    ack_io_after = _storage_event_count(g)
    ack_events = _storage_events(g)[ack_io_before:ack_io_after]
    ack_storage = _event_summary(ack_events)
    if include_diagnostics:
        g.cyclePhase = "CONNECTED_SETTLEMENT_ACK_DUPLICATE"
        duplicate_ack = _ack(case, live["jobId"], live["squadId"], "connected-settlement-ack")
        duplicate_ack_internal = _json_result(case, g.settlementLastFacilityResult)
        after_duplicate_ack = _current_payloads(g)
        duplicate_ack_io_after = _storage_event_count(g)
        if not duplicate_ack.ok or duplicate_ack_internal.get("duplicate") is not True \
                or duplicate_ack_internal.get("mutated") is not False:
            raise AssertionError("duplicate ACK was not idempotent")
        duplicate_ack_events = _storage_events(g)[ack_io_after:duplicate_ack_io_after]
        duplicate_ack_storage = _event_summary(duplicate_ack_events)
        duplicate_ack_report = {
            "executed": True,
            "ok": bool(duplicate_ack.ok and duplicate_ack_internal["duplicate"]),
            "mutated": duplicate_ack_internal["mutated"],
            "payloadsUnchanged": after_duplicate_ack == after_ack,
            "storageCallsAdded": duplicate_ack_io_after - ack_io_after,
            "storageWritesAdded": duplicate_ack_storage["writes"],
            "events": _public_events(duplicate_ack_events),
        }
    else:
        duplicate_ack_events = []
        duplicate_ack_report = {"executed": False}

    normal_storage_report = None
    if not include_diagnostics:
        normal_events = _storage_events(g)[io_before:ack_io_after]
        expected_normal_events = claim_events + ack_events
        if normal_events != expected_normal_events:
            raise AssertionError("diagnostics-off storage trace contains non-normal lifecycle I/O")
        normal_phases = {str(row.get("phase", "")) for row in normal_events}
        expected_normal_phases = {"CONNECTED_SETTLEMENT_CLAIM", "CONNECTED_SETTLEMENT_ACK"}
        if normal_phases != expected_normal_phases:
            raise AssertionError("diagnostics-off storage phases diverged: " + repr(sorted(normal_phases)))
        normal_storage_report = {
            "calls": len(normal_events),
            "claimCalls": len(claim_events),
            "ackCalls": len(ack_events),
            "phases": sorted(normal_phases),
            "events": _public_events(normal_events),
        }
    shared_stores_after = _current_shared_stores(g)

    records_after = _record_snapshot(g)
    claim_storage = _event_summary(claim_events)
    drain_events = [row for row in claim_events
                    if any(key in DRAIN_DOMAINS for key in (row.get("values") or {}))]
    final_account_bytes = {key: success_rows[key]["storedBytes"] for key in ACCOUNT_DOMAINS}
    account_meta_public = {key: value for key, value in account_meta.items() if key != "profileCode"}
    account_meta_public["profileCodeSha256"] = sha(str(account_meta.get("profileCode", "")))
    settlement_id = success_job["result"]["settlement"].get("settlementId", "")
    inventory_ops = json.loads(after_success["Inventory"]).get("appliedOps", {})
    resource_ops = json.loads(after_success["Resources"]).get("appliedOps", {})
    character_meta = json.loads(after_success["Characters"]).get("characterMeta", {})
    outbox = json.loads(after_success["GameplayFactOutbox"])
    return {
        "status": "OK",
        "scope": ("exact authored finished/CLAIMABLE -> actual ClaimAuto settlement stages/UoW -> duplicate claim -> same-live frozen failure/cold-retry -> actual ACK"
                  if include_diagnostics else
                  "exact authored finished/CLAIMABLE -> actual ClaimAuto settlement stages/UoW -> actual ACK"),
        "frontSource": front_source,
        "diagnosticsIncluded": include_diagnostics,
        "input": input_hashes,
        "accountSource": account_meta_public,
        "before": before_rows,
        "afterClaim": success_rows,
        "response": _response_meta(success_dto),
        "receipts": {
            "settlementIdSha256": sha(str(settlement_id)),
            "settlementIdShapeValid": str(settlement_id).startswith("settlement:auto:"),
            "inventoryAppliedOpCount": len(inventory_ops),
            "inventoryAppliedOpsSha256": sha(canonical(inventory_ops)),
            "resourceAppliedOpCount": len(resource_ops),
            "resourceAppliedOpsSha256": sha(canonical(resource_ops)),
            "characterMetaSha256": sha(canonical(character_meta)),
            "historyEntryPresent": settlement_id
                in json.loads(after_success["RunHistory"]).get("entries", {}),
            "outboxSha256": sha(canonical(outbox)),
        },
        "duplicateClaim": duplicate_claim_report,
        "ack": {
            "ok": bool(ack.ok),
            "internalMutated": ack_internal["mutated"],
            "jobRemoved": f"AUTO:{live['squadId']}" not in json.loads(after_ack["PendingJobs"])["jobs"],
            "storageCallsAdded": ack_io_after - ack_io_before,
            "storageWritesAdded": ack_storage["writes"],
            "events": _public_events(ack_events),
            "duplicate": duplicate_ack_report,
            **({
                "duplicateOk": bool(duplicate_ack.ok and duplicate_ack_internal["duplicate"]),
                "duplicateMutated": duplicate_ack_internal["mutated"],
                "duplicatePayloadsUnchanged": after_duplicate_ack == after_ack,
                "duplicateStorageCallsAdded": duplicate_ack_io_after - ack_io_after,
                "duplicateStorageWritesAdded": duplicate_ack_storage["writes"],
                "duplicateEvents": _public_events(duplicate_ack_events),
            } if include_diagnostics else {}),
        },
        "normalStorage": normal_storage_report,
        "failureRetry": failure_retry_report,
        "storage": {
            "claimCalls": io_after_success - io_before,
            "claimReads": claim_storage["reads"],
            "claimWrites": claim_storage["writes"],
            "claimWriteArgumentBytes": claim_storage["writeArgumentBytes"],
            "events": _public_events(claim_events),
            "finalAccountStoredBytesByKey": final_account_bytes,
            "finalAccountStoredBytesUniqueSum": sum(final_account_bytes.values()),
            "uniqueFinalKeyAggregation": len(final_account_bytes) == len(set(final_account_bytes)) == len(ACCOUNT_DOMAINS),
            "hostSingleKeyPortExecuted": any(row.get("method") in {"SetAndWait", "GetAndWait", "DeleteAndWait"}
                                              for row in claim_events + duplicate_events + ack_events),
            "durableInput": durable_input,
        },
        "archive": {
            "dispatchInputSha256": sha(dispatch["_dispatchArchive"]),
            "recordsBefore": before_records,
            "recordsAfter": records_after,
            "rawBodiesExposed": False,
        },
        "factDrainExecuted": len(drain_events) > 0,
        "factDrainEvents": _public_events(drain_events),
        "operationalFlags": {
            "currentLogicExecuted": True,
            "sharedStoreInputSource": shared_store_source,
            "sharedStorageReads": len(operational_reads),
            "sharedStorageWrites": len(operational_writes),
            "allReadsNativeShaped": all(row.get("method") == "GetAndWait" for row in operational_reads),
            "allWritesNativeShaped": all(row.get("method") in {"SetAndWait", "UpdateAndWait"}
                                          for row in operational_writes),
            "reads": _public_events(operational_reads),
            "writes": _public_events(operational_writes),
        },
        "sharedEndgameStorage": {
            "currentLoadExecuted": any(row.get("method") == "GetAndWait" for row in claim_events + duplicate_events),
            "currentSaveExecuted": any(row.get("method") == "SetAndWait" for row in claim_events),
            "currentDeleteExecuted": any(row.get("method") == "DeleteAndWait" for row in claim_events + ack_events),
            "deleteExpectedDuringAck": False,
        },
        "operationalPassClaimed": False,
        "nativeDataStorageExecuted": False,
        "fullAccountCycleClaimed": False,
        "_actualDomainPayloads": {
            "before": before,
            "afterClaim": after_success,
            "retryAfter": retry_after,
            "afterAck": after_ack,
        },
        "_dispatch": dispatch,
        "_live": live,
        "_case": case,
        "_afterAckRecords": {str(key): str(value) for key, value in g.cycleRecords.items()},
        "_initialCorpus": produced_corpus,
        "_retainedArchive": retained_archive,
        "_retainedArchiveKey": retained_archive_key,
        "_sharedStores": shared_stores_after,
        "_successResponse": success_dto,
    }


def run_probe(*, max_commands: int = 192, include_diagnostics: bool = True) -> dict[str, Any]:
    return measure_connected_settlement(
        max_commands=max_commands, include_diagnostics=include_diagnostics)


def public(report: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in report.items() if not key.startswith("_")}


def main() -> None:
    print(json.dumps(public(run_probe()), ensure_ascii=True, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
