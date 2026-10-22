"""Long-lived connected-account credit trace over current authored gameplay paths.

The probe starts from ``build_actual_lifecycle_report``'s external private branch,
then keeps the exact account/profile, durable records, shared stores, deterministic
GUID namespace and monotonic host clock across later expeditions.  No account,
job, reward, injury, history row or retention record is synthesized here.
"""
from __future__ import annotations

import argparse
import copy
import csv
import hashlib
import json
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools/msw/probes"))

import credit_authored_exploration_flow_probe as authored
import credit_connected_bootstrap_probe as bootstrap_probe
import credit_connected_settlement_probe as settlement_probe
import credit_full_flow_probe as full_flow
from credit_capacity_scenario import PRODUCER_MANIFEST_KIND, producer_hashes


ACCOUNT_DOMAINS = tuple(settlement_probe.ACCOUNT_DOMAINS)
GROUPS = ("Get", "Set", "Delete", "ListSorted")
ONE_HOUR_SECONDS = 3600
EVIDENCE_ROOT = (ROOT / "Docs/Operations/ReviewEvidence/2026-09-20/db-credit-v3-resume5").resolve()


def _sha(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _history_limit_from_current_csv() -> int:
    path = ROOT / "RootDesk/MyDesk/Data/Catalogs/CharacterLifecycleRuleData.csv"
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = [row for row in csv.DictReader(handle)
                if str(row.get("enabled", "")).strip().lower() == "true"]
    if len(rows) != 1:
        raise AssertionError("current lifecycle catalog must expose exactly one enabled rule")
    value = int(rows[0]["historyMaxEntries"])
    if value < 1:
        raise AssertionError("current historyMaxEntries must be positive")
    return value


def _resource_number_from_current_csv(rule_id: str) -> int:
    path = ROOT / "RootDesk/MyDesk/Data/Catalogs/PlayerResourceRuleData.csv"
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        matches = [row for row in csv.DictReader(handle)
                   if row.get("ruleId") == rule_id
                   and str(row.get("enabled", "")).strip().lower() == "true"]
    if len(matches) != 1:
        raise AssertionError("current resource catalog must expose one enabled " + rule_id)
    value = int(matches[0]["numberValue"])
    if value < 1:
        raise AssertionError("current resource rule must be positive: " + rule_id)
    return value


def _healing_kind_from_current_csv(severity: str) -> str | None:
    """Resolve the authored clinic kind from the checked-in lifecycle catalog."""
    path = ROOT / "RootDesk/MyDesk/Data/Catalogs/LifecycleJobData.csv"
    expected = "HEAL_" + severity
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        matches = [str(row.get("jobKind", "")) for row in csv.DictReader(handle)
                   if str(row.get("jobKind", "")) == expected]
    if len(matches) > 1:
        raise AssertionError("current lifecycle catalog contains duplicate healing kind: " + expected)
    return matches[0] if matches else None


def _history_projection(raw: str) -> dict[str, Any]:
    data = json.loads(raw)
    entries = data.get("entries") or {}
    rows = [(key, value) for key, value in entries.items()
            if key != "schemaVersion" and isinstance(value, dict)]
    rows.sort(key=lambda item: (int(item[1].get("sequence", 0)), item[0]))
    return {
        "count": len(rows),
        "maxEntries": int(data.get("maxEntries", 0)),
        "nextSequence": int(data.get("nextSequence", 0)),
        "oldestId": rows[0][0] if rows else "",
        "newestId": rows[-1][0] if rows else "",
        "ids": [row[0] for row in rows],
    }


def _pending_projection(raw: str) -> dict[str, Any]:
    data = json.loads(raw)
    refs = data.get("autoSnapshotArchive") or {}
    ids = sorted(str(key) for key in refs if key != "schemaVersion")
    return {"retainedCount": len(ids), "ids": ids}


def _energy(raw: str) -> dict[str, int]:
    energy = json.loads(raw).get("energy") or {}
    return {
        "current": int(energy.get("current", 0)),
        "max": int(energy.get("max", 0)),
        "nextRechargeAtUtcMs": int(energy.get("nextRechargeAtUtcMs", 0)),
        "rechargeIntervalMs": int(energy.get("rechargeIntervalMs", 0)),
    }


def _source_account_shape(logical: dict[str, str]) -> dict[str, int]:
    """Project non-identifying account-size/progression counts from actual persisted domains."""
    core = json.loads(logical["PlayerCore"])
    characters = json.loads(logical["Characters"])
    inventory = json.loads(logical["Inventory"])
    history = json.loads(logical["RunHistory"])
    pending = json.loads(logical["PendingJobs"])

    character_rows = characters.get("characters") or []
    if not isinstance(character_rows, list):
        raise AssertionError("current Characters payload is not the validated source array")
    item_rows = inventory.get("items") or {}
    if not isinstance(item_rows, dict):
        raise AssertionError("current Inventory.items payload is not the validated source map")
    history_rows = history.get("entries") or {}
    if not isinstance(history_rows, dict):
        raise AssertionError("current RunHistory.entries payload is not the validated source map")
    retained_rows = pending.get("autoSnapshotArchive") or {}
    if not isinstance(retained_rows, dict):
        raise AssertionError("current PendingJobs.autoSnapshotArchive is not the validated source map")

    equipment_entries = sum(
        1 for key, item in item_rows.items()
        if key != "schemaVersion" and isinstance(item, dict) and item.get("kind") == "EQUIPMENT")
    general_skill_slots = 0
    unique_skill_possessions = 0
    character_level_sum = 0
    for character in character_rows:
        if not isinstance(character, dict):
            raise AssertionError("current Characters array contains a non-table row")
        character_level_sum += int(character.get("level", 0) or 0)
        if str(character.get("uniqueSkillId", "")):
            unique_skill_possessions += 1
        slots = character.get("skillSlots") or {}
        if not isinstance(slots, dict):
            raise AssertionError("current character skillSlots is not a source map")
        general_skill_slots += sum(1 for index in range(1, 6)
                                   if str(slots.get(f"slot{index}", "")))

    progression = core.get("expeditionProgression") or {}
    if not isinstance(progression, dict):
        raise AssertionError("current PlayerCore expeditionProgression is not a source map")
    # This is the exact persisted-data fallback used by ExpeditionProgressionDomainLogic.Project.
    account_level = max(1, int(progression.get("level", 1) or 1))
    history_count = sum(1 for key, value in history_rows.items()
                        if key != "schemaVersion" and isinstance(value, dict))
    retained_reference_count = sum(1 for key, value in retained_rows.items()
                                   if key != "schemaVersion" and isinstance(value, dict))
    return {
        "characterCount": len(character_rows),
        "accountLevel": account_level,
        "characterLevelSum": character_level_sum,
        "equipmentEntryCount": equipment_entries,
        "generalSkillSlotPossessionCount": general_skill_slots,
        "uniqueSkillPossessionCount": unique_skill_possessions,
        "skillPossessionCount": general_skill_slots + unique_skill_possessions,
        "historyEntryCount": history_count,
        "retainedDetailReferenceCount": retained_reference_count,
    }


def _stored_bytes_by_domain(records: dict[str, str]) -> dict[str, int]:
    # Encoded domain members after actual bundle expansion, not physical-key
    # billing sizes. Credit costs remain derived solely from observed I/O.
    members = _stored_domains(records)
    return {domain: len(members[domain].encode("utf-8")) for domain in ACCOUNT_DOMAINS}


def _advance_clock(case: Any, context: dict[str, Any], *, seconds: int = 0,
                   target_utc_ms: int | None = None) -> int:
    g = case.lua.globals()
    current = int(g.DateTime.UtcNow.Elapsed)
    target = current + max(0, int(seconds)) * 1000
    if target_utc_ms is not None:
        requested = int(target_utc_ms)
        if requested < current:
            raise AssertionError("requested mature account target clock precedes current server clock")
        target = max(target, requested)
    delta_ms = target - current
    g.DateTime.UtcNow.Elapsed = target
    g._UtilLogic.ElapsedSeconds = float(g._UtilLogic.ElapsedSeconds) + delta_ms / 1000.0
    authored._capture_connected_engine_context(case, context)
    return delta_ms


def _install_healing_application(case: Any) -> None:
    """Restore only current source methods required by a normal non-instant clinic action."""
    settlement_probe._extend(case, "FacilityTrainingPolicyLogic", {"NormalizeCharacter", "ResolveClinicJobRule"})
    settlement_probe._extend(case, "FacilityJobDomainLogic", None)
    settlement_probe._extend(case, "ClinicSlotPolicyLogic", None)
    settlement_probe._extend(case, "FacilityLogic", {"GetJobRuleForState", "StartJob", "ClaimJob"})
    settlement_probe._extend(case, "ResourceLedgerDomainLogic", None)
    settlement_probe._extend(case, "ResourceLedgerSupportLogic", None)
    settlement_probe._extend(case, "PendingJobSupportLogic", {
        "SupportBuildCharacterMap", "SupportCommitCharacterMap",
        "SupportStartLifecycleJob", "SupportClaimLifecycleJob",
    })
    settlement_probe._extend(case, "CharacterMetaDomainLogic", None)
    settlement_probe._extend(case, "FacilityJobApplicationLogic", {
        "Result", "SnapshotResult", "FinalizeUnitOfWork", "StartLifecycleJob",
        "ClaimLifecycleJob", "ClaimLifecycleJobMode",
    })
    settlement_probe._extend(case, "GameplayFactOutboxLogic", {"Stage", "Drain", "PrepareDrain", "StageLifecycle"})
    settlement_probe._extend(case, "PlayerDBManagerComponent", {
        "BuildClientSnapshotJson", "BuildExpeditionHeader"})
    settlement_probe._extend(case, "PlayerClientSnapshotProjectorLogic", None)
    settlement_probe._extend(case, "PlayerRunStateClientProjectionSupportLogic", None)
    settlement_probe._extend(case, "FacilityScoutPolicyLogic", None)
    settlement_probe._extend(case, "FacilityPromotionCatalogLogic", None)
    settlement_probe._extend(case, "FacilityStateDomainLogic", None)
    settlement_probe._extend(case, "ExpeditionProfileDomainLogic", None)
    settlement_probe._extend(case, "LeagueEmblemCatalogLogic", None)
    # The connected dispatch fixture's live manager was created with a deliberately
    # narrow method table. Attach the newly loaded *current source method itself* to
    # that existing host component so SnapshotResult crosses the real projection path.
    case.lua.execute(r'''
        local matureManager=assert(owner:GetComponent('script.PlayerDBManagerComponent'))
        matureManager.BuildClientSnapshotJson=_PlayerDBManagerComponent.BuildClientSnapshotJson
        matureManager.BuildExpeditionHeader=_PlayerDBManagerComponent.BuildExpeditionHeader
    ''')


def _all_storage_events(case: Any) -> list[dict[str, Any]]:
    g = case.lua.globals()
    if g.cycleIo is not None:
        return settlement_probe._storage_events(g)
    if g.bootIo is not None:
        return bootstrap_probe.plain(case, g.bootIo)
    raise AssertionError("mature account case has no supported storage observation stream")


def _normal_heal_if_needed(case: Any, context: dict[str, Any], action_index: int) -> dict[str, Any]:
    """Naturally treat every eligible source injury before reusing the same squad."""
    g = case.lua.globals()
    _install_healing_application(case)
    characters = json.loads(str(g.owner.GetComponent(g.owner, "script.CharacterDataComponent").PayloadJson))
    source_characters = characters.get("characters", [])
    if isinstance(source_characters, list):
        character_rows = source_characters
        source_shape = "list"
    elif isinstance(source_characters, dict):
        character_rows = [value for key, value in source_characters.items()
                          if key != "schemaVersion" and isinstance(value, dict)]
        source_shape = "dict"
    else:
        raise AssertionError("current CharacterData.characters has unsupported source shape")
    eligible = []
    for row in character_rows:
        if not isinstance(row, dict) or row.get("retired") is True or row.get("runLockId"):
            continue
        severity = str((row.get("injury") or {}).get("severity", "NONE"))
        kind = _healing_kind_from_current_csv(severity)
        if kind is not None:
            eligible.append((str(row.get("characterId", "")), severity, kind))
    if not eligible:
        return {"executed": False, "reason": "NO_SOURCE_INJURY", "characterSourceShape": source_shape,
                "clinicLoaderInstalled": True, "_events": []}

    patients = [_heal_source_patient(case, context, action_index, patient_index, source_shape, patient)
                for patient_index, patient in enumerate(eligible, start=1)]
    events = [event for patient in patients for event in patient['_events']]
    # Preserve the single-patient summary fields while exposing every real action.
    # No injury is overwritten directly; each patient uses the normal start/claim UoWs.
    return {**patients[0], 'healedCount': len(patients),
            'patients': [{key: value for key, value in row.items() if not key.startswith('_')}
                         for row in patients],
            'storage': full_flow.summarize_storage_events(events), '_events': events}


def _heal_source_patient(case: Any, context: dict[str, Any], action_index: int,
                         patient_index: int, source_shape: str,
                         patient_input: tuple[str, str, str]) -> dict[str, Any]:
    """Execute one current source clinic job to its natural completion, with unique IDs."""
    g = case.lua.globals()
    character_id, severity, healing_kind = patient_input
    start_action = f"mature-heal-start-{action_index}-{patient_index}"
    claim_action = f"mature-heal-claim-{action_index}-{patient_index}"
    io_before = len(_all_storage_events(case))
    g.cyclePhase = "MATURE_HEAL_START"
    started = g._FacilityJobApplicationLogic.StartLifecycleJob(
        g._FacilityJobApplicationLogic, g.owner, healing_kind, character_id, start_action)
    if not started.ok:
        raise AssertionError("normal clinic source start rejected: " + str(started.code))
    pending = json.loads(str(g.owner.GetComponent(g.owner, "script.PendingJobComponent").PayloadJson))
    jobs = (pending.get("lifecycle") or {}).get("jobs") or {}
    started_jobs = [row for key, row in jobs.items()
                    if key != "schemaVersion" and isinstance(row, dict)
                    and row.get("characterId") == character_id
                    and row.get("kind") == healing_kind
                    and row.get("state") in {"RUNNING", "READY"}]
    if len(started_jobs) != 1:
        raise AssertionError("normal clinic start did not expose exactly one authored job")
    job = started_jobs[0]
    complete_at = int(job.get("completeAtUtcMs", 0))
    _advance_clock(case, context, target_utc_ms=complete_at + 1)
    g.cyclePhase = "MATURE_HEAL_CLAIM"
    claimed = g._FacilityJobApplicationLogic.ClaimLifecycleJob(
        g._FacilityJobApplicationLogic, g.owner, str(job["jobId"]), claim_action)
    if not claimed.ok:
        raise AssertionError("normal clinic claim failed: " + str(claimed.code))
    authored._capture_connected_engine_context(case, context)
    after_characters = json.loads(str(g.owner.GetComponent(g.owner, "script.CharacterDataComponent").PayloadJson))
    after_source = after_characters.get("characters", [])
    after_rows = (after_source if isinstance(after_source, list)
                  else [value for key, value in after_source.items()
                        if key != "schemaVersion" and isinstance(value, dict)])
    patient = next((row for row in after_rows
                    if isinstance(row, dict) and str(row.get("characterId", "")) == character_id), None)
    if patient is None:
        raise AssertionError("healed source character disappeared")
    events = _all_storage_events(case)[io_before:]
    return {
        "executed": True,
        "severity": severity,
        "sourceJobKind": healing_kind,
        "characterSourceShape": source_shape,
        "clinicLoaderInstalled": True,
        "characterIdSha256": _sha(character_id),
        "naturalCompletion": True,
        "injuryAfter": str((patient.get("injury") or {}).get("severity", "NONE")),
        "storage": full_flow.summarize_storage_events(events),
        "_events": events,
    }


def _normal_growth_if_needed(case: Any, context: dict[str, Any], action_index: int) -> dict[str, Any]:
    """Consume real source offers through growth applications before normal redispatch.

    Keep each character's chosen growth policy. Skill choice uses authored candidate
    order and prefers an empty legal slot, then a legal replacement; reject only when
    the actual rejection domain permits it. No offer, reward or skill is synthesized.
    """
    for name in ("GrowthApplicationLogic", "GrowthLogic", "GrowthChoiceLogic",
                 "GrowthPolicyRulesLogic", "FacilityRandomPolicyLogic", "SkillSelectionPolicyLogic",
                 "SkillLoadoutPolicyLogic", "SkillEquipmentContextSupportLogic"):
        settlement_probe._extend(case, name, None)
    settlement_probe._extend(case, "ExpeditionMaintenanceGrowthPolicyLogic", {"FindNextOffer"})
    settlement_probe._extend(case, "FacilityTrainingDomainLogic", {"NormalizeCharacter"})
    g = case.lua.globals()
    component = g.owner.GetComponent(g.owner, "script.CharacterDataComponent")
    app = g._GrowthApplicationLogic
    io_before = len(_all_storage_events(case))
    actions: list[dict[str, Any]] = []
    seen: set[tuple[str, str, str]] = set()
    case.lua.execute(r'''
        matureChooseSkill = function(character, offer)
            local candidates, used = {}, {}
            local result = offer.result or {}
            for _,id in ipairs(result.generalSkillCandidates or {}) do
                if id ~= '' and not used[id] then table.insert(candidates,id) used[id]=true end
            end
            for _,id in ipairs({result.generalSkillId or '',result.generalSkillId2 or '',result.inheritedSkillId or ''}) do
                if id ~= '' and not used[id] then table.insert(candidates,id) used[id]=true end
            end
            local slots = {}
            local unlocked = _SkillGrowthRuleCatalogLogic:GetUnlockedSlotCount(character.promotion or 0)
            for _,empty in ipairs({true,false}) do
                for index=1,unlocked do
                    local slot='slot'..tostring(index)
                    if ((character.skillSlots[slot] or '')=='') == empty then table.insert(slots,slot) end
                end
            end
            for _,id in ipairs(candidates) do
                for _,slot in ipairs(slots) do
                    local copy = _MasterDataValueLogic:CopyValue(character)
                    _GrowthApplicationLogic:AttachEquipmentContext(owner,copy)
                    local preview = _GrowthChoiceLogic:ResolveSkillChoice(copy,offer.offerId,id,slot,false)
                    if preview.ok then return {kind='SELECT',skillId=id,slot=slot} end
                end
            end
            for _,id in ipairs(candidates) do
                local copy = _MasterDataValueLogic:CopyValue(character)
                local preview = _GrowthChoiceLogic:RejectSkillChoice(copy,offer.offerId,id)
                if preview.ok then return {kind='REJECT',skillId=id} end
            end
            error('mature growth has no legal authored skill choice')
        end
    ''')
    while True:
        data = component.GetData(component)
        selected = None
        for index in range(1, len(data.characters) + 1):
            character = data.characters[index]
            if character.pendingLevelUps is None or int(character.pendingLevelUps.count or 0) <= 0:
                continue
            next_offer = g._ExpeditionMaintenanceGrowthPolicyLogic.FindNextOffer(
                g._ExpeditionMaintenanceGrowthPolicyLogic, character)
            if next_offer.offer is None:
                raise AssertionError("pending growth count has no current offer")
            selected = (character, next_offer.offer)
            break
        if selected is None:
            break
        character, offer = selected
        character_id, offer_id, stage = str(character.characterId), str(offer.offerId), str(offer.state)
        identity = (character_id, offer_id, stage)
        if identity in seen:
            raise AssertionError("normal growth action did not advance the authored offer")
        seen.add(identity)
        action_id = f"mature-growth-{action_index}-{len(actions) + 1}"
        g.cyclePhase = "MATURE_GROWTH"
        if stage == "PENDING":
            result = app.ResolveLevelUp(app, g.owner, character_id, offer_id, str(character.growthPolicy.kind))
            operation = "ResolveLevelUp"
        elif stage == "SKILL_CHOICE":
            choice = g.matureChooseSkill(character, offer)
            if choice.kind == "SELECT":
                result = app.ResolveSkillChoice(app, g.owner, character_id, offer_id,
                                               str(choice.skillId), str(choice.slot), False, action_id)
                operation = "ResolveSkillChoice"
            else:
                result = app.RejectSkillChoice(app, g.owner, character_id, offer_id, str(choice.skillId), action_id)
                operation = "RejectSkillChoice"
        else:
            raise AssertionError("unsupported pending growth stage: " + stage)
        if result.ok is not True:
            raise AssertionError("normal growth action failed: " + operation + ":" + str(result.code))
        actions.append({"operation": operation, "characterIdSha256": _sha(character_id),
                        "offerIdSha256": _sha(offer_id)})
    if actions:
        coordinator = g.owner.GetComponent(g.owner, "script.PlayerSaveCoordinatorComponent")
        if not coordinator.SaveDirtyAndWait(coordinator, "MATURE_GROWTH_COMPLETED"):
            raise AssertionError("normal growth flush failed")
    authored._capture_connected_engine_context(case, context)
    events = _all_storage_events(case)[io_before:]
    return {"executed": bool(actions), "actions": actions,
            "storage": full_flow.summarize_storage_events(events), "_events": events}


def _state_from_case(case: Any, context: dict[str, Any], stores_seed: dict[str, Any]) -> dict[str, Any]:
    g = case.lua.globals()
    logical = full_flow._all_actual_domains(case)
    profile = str(g.owner.PlayerComponent.ProfileCode)
    if g.cycleRecords is not None:
        records = {str(key): str(value) for key, value in g.cycleRecords.items()}
        stores = copy.deepcopy(stores_seed)
        if g.settlementGlobalRecords is not None:
            stores.update(settlement_probe._current_shared_stores(g))
        stores["USER:" + profile] = dict(records)
    elif g.bootStores is not None:
        stores = bootstrap_probe.plain(case, g.bootStores)
        records = dict(stores.get("USER:" + profile, {}))
    else:
        raise AssertionError("mature account case has no supported durable storage backing")
    codec = full_flow.CodecMeter()
    members = _stored_domains(records, codec)
    decoded = {domain: codec.decode(domain, members[domain]) for domain in ACCOUNT_DOMAINS}
    full_flow._assert_all_domain_values(logical, decoded, "mature same-account durable state")
    authored._capture_connected_engine_context(case, context)
    return {"case": case, "logical": logical, "records": records, "stores": stores,
            "profile": profile, "engineContext": context}


def _stored_domains(records: dict[str, str], codec: Any = None) -> dict[str, str]:
    codec = codec or full_flow.CodecMeter()
    members = codec.expand_physical(records)
    if any(domain not in members for domain in ACCOUNT_DOMAINS):
        raise AssertionError("mature account durable record set lost a registered domain")
    return {domain: members[domain] for domain in ACCOUNT_DOMAINS}


def _cycle_cost(dispatch: dict[str, Any], live: dict[str, Any], settled: dict[str, Any],
                heal: dict[str, Any], growth: dict[str, Any]) -> dict[str, int]:
    maintenance = full_flow.summarize_storage_events(
        list(heal.get("_events", [])) + list(growth.get("_events", [])))["totals"]
    settlement_native = full_flow.summarize_storage_events(
        list((settled.get("normalStorage") or {}).get("events", [])))["totals"]
    operational = {
        "Get": sum(max(1, (int(row.get("bytes", 0)) + 3999) // 4000)
                   for row in settled.get("operationalFlags", {}).get("reads", [])),
        "Set": sum(max(1, (int(row.get("bytes", 0)) + 3999) // 4000)
                   for row in settled.get("operationalFlags", {}).get("writes", [])),
        "Delete": 0,
    }
    return full_flow._connected_cost(
        dispatch.get("cost") or {}, dispatch.get("independentAdditionalCosts") or {},
        live.get("storage", {}).get("totals") or {}, maintenance, settlement_native, operational)


def _history_retention_witness(case: Any, before_raw: str, after_raw: str) -> dict[str, Any]:
    """Independently derive the smallest oldest-prefix eviction fitting both limits.

    The byte limit is the RunHistory warning line (warnBytes) when it is a valid
    value below maxBytes, matching RunHistoryComponent.BuildBoundedPayload.
    The actual codec owns encoded byte measurement; the Python oracle owns which
    complete records may be removed. No product payload or storage is mutated.
    """
    before, after = json.loads(before_raw), json.loads(after_raw)
    expected = copy.deepcopy(before)
    g = case.lua.globals()
    registry = g._PersistenceDomainRegistryLogic
    descriptor = registry.GetDescriptor(registry, "RunHistory")
    hard_max = int(descriptor.maxBytes)
    warn = descriptor.warnBytes
    # Product budget: the warning line when valid, otherwise the hard maximum.
    byte_limit = int(warn) if warn is not None and 1 <= int(warn) < hard_max else hard_max
    count_limit = int(before["maxEntries"])
    if byte_limit <= 0 or count_limit <= 0:
        raise AssertionError("invalid authored history retention limits")
    ordered = sorted((key for key, value in before["entries"].items()
                      if key != "schemaVersion" and isinstance(value, dict)),
                     key=lambda key: (int(before["entries"][key].get("sequence", 0)), key))
    if not ordered:
        raise AssertionError("settlement history witness requires a newest record")

    def encoded_size(data: dict[str, Any]) -> int:
        raw = g._HttpService.JSONEncode(g._HttpService, case.lua.table_from(data, recursive=True))
        codec = g._PersistencePayloadCodecLogic
        encoded = codec.EncodePayload(codec, str(raw), descriptor)
        if not encoded.ok:
            raise AssertionError("history witness codec refused: " + str(encoded.code))
        return int(encoded.storedBytes)

    removed = 0
    size = encoded_size(expected)
    before_bytes = size
    while len(ordered) - removed > 1 and (
            len(ordered) - removed > count_limit or size > byte_limit):
        key = ordered[removed]
        row = expected["entries"].pop(key)
        if row.get("replayAvailable") is True and row.get("runId"):
            expected.setdefault("pendingReplayDeletes", {"schemaVersion": 1})[row["runId"]] = True
        removed += 1
        size = encoded_size(expected)
    if after != expected:
        raise AssertionError("history retention changed records or evicted a non-minimal oldest prefix")
    if size > byte_limit or len(ordered) - removed > count_limit:
        raise AssertionError("settled history does not fit both authored limits")
    return {"beforeCount": len(ordered), "afterCount": len(ordered) - removed,
            "evictedCount": removed, "countLimit": count_limit,
            "beforeStoredBytes": before_bytes, "storedBytes": size, "maxStoredBytes": byte_limit,
            "hardMaxBytes": hard_max,
            "exactNewestSuffix": after == expected, "minimalOldestPrefix": after == expected,
            "newestRecordUnchanged": after["entries"][ordered[-1]] == before["entries"][ordered[-1]]}


def _measure_continuation_settlement(corpus: dict[str, Any], dispatch: dict[str, Any],
                                     live: dict[str, Any], run_number: int,
                                     max_commands: int | None) -> dict[str, Any]:
    """Run the existing connected settlement with request IDs unique to this real run.

    The shared settlement probe historically uses one fixed host request id because it
    measures one lifecycle.  A mature account repeats that lifecycle, and the product
    correctly treats a reused ACK id as an idempotent duplicate.  Only this host fixture
    supplies fresh bounded client request ids; product methods and persisted state remain
    unchanged.
    """
    if run_number < 2:
        raise ValueError("continuation settlement requires a later run number")
    original_claim, original_ack = settlement_probe._claim, settlement_probe._ack
    claim_action = f"mature-settlement-claim-{run_number}"
    ack_action = f"mature-settlement-ack-{run_number}"
    history_witnesses: list[dict[str, Any]] = []

    def continuation_claim(case: Any, job_id: str, squad_id: str, action: str) -> Any:
        g = case.lua.globals()
        history = g.owner.GetComponent(g.owner, "script.RunHistoryComponent")
        original_bound = history.BuildBoundedPayload

        def observe_bound(component: Any, data: Any) -> str:
            before_raw = str(g._HttpService.JSONEncode(g._HttpService, data))
            after_raw = str(original_bound(component, data))
            history_witnesses.append(_history_retention_witness(case, before_raw, after_raw))
            return after_raw

        history.BuildBoundedPayload = observe_bound
        try:
            return original_claim(case, job_id, squad_id, claim_action)
        finally:
            history.BuildBoundedPayload = original_bound

    def continuation_ack(case: Any, job_id: str, squad_id: str, action: str) -> Any:
        return original_ack(case, job_id, squad_id, ack_action)

    settlement_probe._claim, settlement_probe._ack = continuation_claim, continuation_ack
    try:
        result = settlement_probe.measure_connected_settlement(
            corpus, max_commands=max_commands, supplied_front=(dispatch, live, live["_case"]),
            include_diagnostics=False)
    finally:
        settlement_probe._claim, settlement_probe._ack = original_claim, original_ack
    result["_continuationActionIds"] = {"claim": claim_action, "ack": ack_action}
    if not history_witnesses:
        raise AssertionError("normal settlement did not execute actual history retention")
    result["_historyRetentionWitnesses"] = history_witnesses
    return result


def _final_leave_and_cold(state: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """Prove final durable 13-domain bytes, real leave, and a fresh full bootstrap."""
    case, context = state["case"], state["engineContext"]
    g = case.lua.globals()
    leave_start = len(settlement_probe._storage_events(g))
    g.cyclePhase = "MATURE_FINAL_USER_LEAVE"
    leave = full_flow._actual_leave(case)
    leave_events = settlement_probe._storage_events(g)[leave_start:]
    logical = full_flow._all_actual_domains(case)
    records = {str(key): str(value) for key, value in g.cycleRecords.items()}
    codec = full_flow.CodecMeter()
    members = _stored_domains(records, codec)
    decoded = {domain: codec.decode(domain, members[domain]) for domain in ACCOUNT_DOMAINS}
    full_flow._assert_all_domain_values(logical, decoded, "mature final leave durable decode")
    authored._capture_connected_engine_context(case, context)

    stores = copy.deepcopy(state["stores"])
    if g.settlementGlobalRecords is not None:
        stores.update(settlement_probe._current_shared_stores(g))
    stores["USER:" + state["profile"]] = dict(records)
    cold_case = bootstrap_probe.bootstrap_case(stores, profile=state["profile"], engine_context=context)
    cold = bootstrap_probe.load_once(cold_case)
    if not cold["requestReady"] or len(cold["_logical"]) != len(ACCOUNT_DOMAINS):
        raise AssertionError("mature final fresh cold bootstrap rejected")
    full_flow._assert_all_domain_values(logical, cold["_preHookLogical"], "mature cold pre-hook")
    authored._capture_connected_engine_context(cold_case, context)
    post_hook_changed = sorted(domain for domain in ACCOUNT_DOMAINS
                               if full_flow.sha_json_value(logical[domain])
                               != full_flow.sha_json_value(cold["_logical"][domain]))
    final_state = {"case": cold_case, "logical": dict(cold["_logical"]),
                   "records": dict(cold["_stored"]), "stores": copy.deepcopy(cold["_stores"]),
                   "profile": state["profile"], "engineContext": context}
    report = {
        "actualUserLeaveHandlerExecuted": bool(leave["actualUserLeaveHandlerExecuted"]),
        "synchronousFlushSucceeded": bool(leave["synchronousFlushSucceeded"]),
        "dirtyAfterLeave": bool(leave["dirtyAfterLeave"]),
        "durableAll13DecodeEqualBeforeCold": True,
        "freshColdRequestReady": bool(cold["requestReady"]),
        "freshColdPreHookAll13Equal": True,
        "freshColdPostHookChangedDomains": post_hook_changed,
        "leaveStorage": full_flow.summarize_storage_events(leave_events),
        "coldStorage": cold["storage"],
    }
    return final_state, report


def _one_later_run(state: dict[str, Any], *, run_number: int, strategy: str,
                   max_commands: int | None, retention_target_ms: int | None = None,
                   retention_storage_key: str | None = None,
                   retention_job_id: str | None = None) -> tuple[dict[str, Any], dict[str, Any]]:
    case, context = state["case"], state["engineContext"]
    entry_cost = _resource_number_from_current_csv("ENERGY_COST_PER_EXPEDITION")
    before_wait_utc_ms = int(context["utcMs"])
    _advance_clock(case, context, seconds=ONE_HOUR_SECONDS, target_utc_ms=retention_target_ms)
    heal = _normal_heal_if_needed(case, context, run_number)
    growth = _normal_growth_if_needed(case, context, run_number)
    state = _state_from_case(case, context, state["stores"])
    retention_before = None
    if retention_target_ms is not None:
        if not retention_storage_key or not retention_job_id:
            raise ValueError("retention target requires the exact prior archive key and job identity")
        before_pending = _pending_projection(state["logical"]["PendingJobs"])
        retention_before = {
            "archivePresent": retention_storage_key in state["records"],
            "referencePresent": retention_job_id in before_pending["ids"],
        }
        if not retention_before["archivePresent"] or not retention_before["referencePresent"]:
            raise AssertionError("mature retention target was already missing before normal dispatch")

    energy_before_dispatch = _energy(state["logical"]["Resources"])
    corpus = {
        "scope": "same mature connected account",
        "profileCode": state["profile"],
        "_logical": dict(state["logical"]),
        "_stored": _stored_domains(state["records"]),
        "_stores": copy.deepcopy(state["stores"]),
    }
    dispatch = authored._measure_connected_dispatch(
        full_flow.CodecMeter(), state["logical"]["GameplayFactOutbox"], strategy,
        pre_dispatch_account={"logical": corpus["_logical"], "stored": corpus["_stored"]},
        engine_context=context, request_action_id=f"mature-dispatch-{run_number}",
        pre_dispatch_records=state["records"], initial_stores=state["stores"])
    dispatch_required = int(dispatch["preDispatchAccountBridge"]["energyRequired"])
    if dispatch_required != entry_cost:
        raise AssertionError("dispatch energy requirement diverged from current resource CSV")
    energy_after_dispatch = _energy(dispatch["_resources"])
    cleanup_witness = {"executed": False}
    if retention_before is not None:
        dispatch_pending = _pending_projection(dispatch["_pending"])
        archive_after_dispatch = retention_storage_key in dispatch["_checkpointRecords"]
        reference_after_dispatch = retention_job_id in dispatch_pending["ids"]
        if archive_after_dispatch or reference_after_dispatch:
            raise AssertionError("expired retained detail survived normal StartAutoExploration cleanup")
        cleanup_witness = {
            "executed": True,
            "normalAction": "FacilityJobApplicationLogic.StartAutoExploration",
            "sourceCleanupBoundary": "PendingJobSupportLogic.SupportStartAutoExploration -> AutoSnapshotRetentionLogic.Cleanup",
            "archivePresentBefore": True,
            "referencePresentBefore": True,
            "archiveAbsentAfterDispatch": True,
            "referenceAbsentAfterDispatch": True,
        }
    live = authored.run_authored_live(dispatch, max_commands=max_commands,
                                     inline_writer=False, include_cold_reconnect=False)
    settled = _measure_continuation_settlement(corpus, dispatch, live, run_number, max_commands)
    if settled.get("status") != "OK" or settled.get("ack", {}).get("jobRemoved") is not True:
        raise AssertionError("mature actual ClaimAuto/ACK failed: " + str(settled.get("code", "")))
    authored._capture_connected_engine_context(settled["_case"], context)

    stores = copy.deepcopy(dispatch["_connectedStores"])
    stores.update(settled["_sharedStores"])
    records = dict(settled["_afterAckRecords"])
    stores["USER:" + state["profile"]] = records
    logical = dict(settled["_actualDomainPayloads"]["afterAck"])
    next_state = {"case": settled["_case"], "logical": logical, "records": records,
                  "stores": stores, "profile": state["profile"], "engineContext": context}
    history = _history_projection(logical["RunHistory"])
    pending = _pending_projection(logical["PendingJobs"])
    waited_ms = int(context["utcMs"]) - before_wait_utc_ms
    row = {
        "runNumber": run_number,
        "waitedMs": waited_ms,
        "waitScenario": "one-hour between normal expeditions; extended only when current catalog entry cost requires it",
        "currentCatalogEntryEnergyCost": entry_cost,
        "energy": {"beforeDispatch": energy_before_dispatch,
                   "afterDispatch": energy_after_dispatch,
                   "afterAck": _energy(logical["Resources"])},
        "energyRefresh": {
            "executedInsideActualDispatch": True,
            "sourcePath": "PlayerResourceComponent.ConsumeEnergy -> PlayerResourceSupportLogic.SupportConsumeEnergy -> SupportRefreshEnergy",
            "persistenceBoundary": "FacilityJobApplicationLogic.StartAutoExploration",
        },
        "healing": heal,
        "growth": growth,
        "history": {"count": history["count"], "maxEntries": history["maxEntries"],
                    "retentionWitnesses": settled["_historyRetentionWitnesses"],
                    "nextSequence": history["nextSequence"],
                    "oldestSha256": _sha(history["oldestId"]) if history["oldestId"] else "",
                    "newestSha256": _sha(history["newestId"]) if history["newestId"] else ""},
        "retention": {"retainedCount": pending["retainedCount"]},
        "retentionCleanup": cleanup_witness,
        "battleCount": int(live["commands"]["battleReplayCount"]),
        "battleAckCount": int(live["commands"]["ackCount"]),
        "commandCount": int(live["commands"]["count"]),
        "claimStatus": settled["status"],
        "ackJobRemoved": bool(settled["ack"]["jobRemoved"]),
        "requestActionIdsUniquePerRun": True,
        "costs": _cycle_cost(dispatch, live, settled, heal, growth),
        "_historyIds": history["ids"],
        "_retentionIds": pending["ids"],
        "_settled": settled,
        "_dispatch": dispatch,
    }
    return next_state, row


def build_report(*, target_runs: int | None = None, strategy: str = "FAST",
                 max_commands: int | None = None) -> dict[str, Any]:
    """Continue one actual connected account through a second run and history cap+1."""
    history_limit = _history_limit_from_current_csv()
    if target_runs is None:
        target_runs = history_limit + 1
    if target_runs < 2 or target_runs > history_limit + 1:
        raise ValueError("target_runs must be between 2 and current historyMaxEntries+1")
    before_hashes = producer_hashes()
    base = full_flow.build_actual_lifecycle_report(strategy=strategy, max_commands=max_commands)
    branch = base["_branches"]["external"]
    initial_context = copy.deepcopy(branch["engineContext"])
    continuation_context = copy.deepcopy(branch["engineContext"])
    state = {"case": branch["case"], "logical": dict(branch["logical"]),
             "records": dict(branch["records"]), "stores": copy.deepcopy(branch["stores"]),
             "profile": str(json.loads(branch["logical"]["PlayerCore"]).get("ownerProfileCode", "")),
             "engineContext": continuation_context}
    initial_profile = state["profile"]
    if not state["profile"]:
        raise AssertionError("base lifecycle branch lost owner profile")
    before_shape = _source_account_shape(state["logical"])
    base_history = _history_projection(state["logical"]["RunHistory"])
    if base_history["maxEntries"] != history_limit or base_history["count"] != 1:
        raise AssertionError("base lifecycle did not provide one current-cap history entry")
    first_history_id = base_history["oldestId"]
    base_pending = _pending_projection(state["logical"]["PendingJobs"])
    base_archive = branch["settlement"].get("_retainedArchive") or {}
    base_archive_key = str(branch["settlement"].get("_retainedArchiveKey", ""))
    # The storage key is authored by the product as auto-snapshot:<jobId>; keep the
    # raw suffix private and expose only boolean/hash witnesses in the public report.
    base_job_id = base_archive_key.removeprefix("auto-snapshot:")
    purge_at = int(base_archive.get("purgeAtUtcMs", 0))
    if not base_archive_key or not base_job_id or purge_at <= int(state["engineContext"]["utcMs"]):
        raise AssertionError("base ACK did not expose a future real retained archive")

    rows: list[dict[str, Any]] = []
    for run_number in range(2, target_runs + 1):
        retention_target = purge_at + 1 if run_number == target_runs and target_runs == history_limit + 1 else None
        state, row = _one_later_run(state, run_number=run_number, strategy=strategy,
                                    max_commands=max_commands, retention_target_ms=retention_target,
                                    retention_storage_key=base_archive_key if retention_target is not None else None,
                                    retention_job_id=base_job_id if retention_target is not None else None)
        rows.append(row)

    final_history = _history_projection(state["logical"]["RunHistory"])
    final_pending = _pending_projection(state["logical"]["PendingJobs"])
    full_mature = target_runs == history_limit + 1
    oldest_evicted = first_history_id not in final_history["ids"] if full_mature else False
    archive_present = base_archive_key in state["records"]
    base_ref_present = base_job_id in final_pending["ids"]
    final_cleanup = rows[-1]["retentionCleanup"] if rows else {"executed": False}
    after_shape = _source_account_shape(state["logical"])
    final_stored_bytes = _stored_bytes_by_domain(state["records"])
    if set(final_stored_bytes) != set(ACCOUNT_DOMAINS) or len(final_stored_bytes) != 13:
        raise AssertionError("final stored-byte shape does not cover the exact 13 registered domains")
    before_resources = json.loads(branch["logical"]["Resources"])
    after_resources = json.loads(state["logical"]["Resources"])
    observed_activity = {
        "actualRunCount": target_runs,
        "battleReplayCount": int(branch["live"]["commands"]["battleReplayCount"])
            + sum(int(row["battleCount"]) for row in rows),
        "battleReplayAckCount": int(branch["live"]["commands"]["ackCount"])
            + sum(int(row["battleAckCount"]) for row in rows),
        "settlementAckCount": 1 + sum(1 for row in rows if row["ackJobRemoved"]),
        "rewardChange": {
            "goldDelta": int(after_resources.get("gold", 0) or 0)
                - int(before_resources.get("gold", 0) or 0),
            "equipmentEntryDelta": after_shape["equipmentEntryCount"] - before_shape["equipmentEntryCount"],
        },
        "growthChange": {
            "accountLevelDelta": after_shape["accountLevel"] - before_shape["accountLevel"],
            "characterLevelSumDelta": after_shape["characterLevelSum"] - before_shape["characterLevelSum"],
            "skillPossessionDelta": after_shape["skillPossessionCount"] - before_shape["skillPossessionCount"],
        },
    }
    state, final_boundary = _final_leave_and_cold(state)
    if state["profile"] != initial_profile:
        raise AssertionError("mature same-account profile changed across final cold bootstrap")
    if state["engineContext"].get("guidNamespace") != initial_context.get("guidNamespace"):
        raise AssertionError("mature connected GUID namespace changed across continuation")
    after_hashes = producer_hashes()
    changed = sorted(key for key in before_hashes.keys() | after_hashes.keys()
                     if before_hashes.get(key) != after_hashes.get(key))
    if changed:
        raise AssertionError("producer inputs changed during mature-account continuation; "
                             "accepted report was not produced: " + json.dumps(changed))
    totals = {group: sum(int(row["costs"].get(group, 0)) for row in rows) for group in GROUPS}
    report = {
        "schemaVersion": 1,
        "scope": "ACTUAL_CONNECTED_HISTORY_CAP_CONTINUATION_V1",
        "maturityCoverage": "HISTORY_CAP_CONTINUATION",
        "notCoveredAdvancedInventoryRoster": True,
        "coverageNote": "The cap+1 run proves same-account history eviction/retention continuity only; it does not assert a large roster, advanced inventory, broad skill collection, or high-wealth account.",
        "hostOnly": True,
        "nativeDataStorageExecuted": False,
        "operationalPassClaimed": False,
        "fullFlowComplete": False,
        "sameAccountContinuity": True,
        "sameProfileSha256": _sha(initial_profile),
        "sameGuidNamespace": state["engineContext"].get("guidNamespace") == initial_context.get("guidNamespace"),
        "guidCounterMonotonic": int(state["engineContext"].get("guidCounter", 0))
            >= int(initial_context.get("guidCounter", 0)),
        "historyPolicy": {"currentCsvMaxEntries": history_limit, "targetRuns": target_runs,
                          "baseCount": base_history["count"], "finalCount": final_history["count"],
                          "finalNextSequence": final_history["nextSequence"],
                          "oldestBaseEntryEvictedAtCapPlusOne": oldest_evicted,
                          "finalRetentionWitness": rows[-1]["history"]["retentionWitnesses"][-1]},
        "retention": {"baseAckReferencePresent": base_job_id in base_pending["ids"],
                      "baseArchiveDeletedAfterOriginalDeadline": full_mature and not archive_present,
                      "baseReferenceRemovedAfterOriginalDeadline": full_mature and not base_ref_present,
                      "cleanupTriggeredByNormalDispatch": bool(full_mature and final_cleanup.get("executed")),
                      "normalDispatchDeleteWitness": _strip_private(final_cleanup)},
        "continuation": [{key: value for key, value in row.items() if not key.startswith("_")} for row in rows],
        "sourceAccountShape": {
            "boundary": "beforeContinuation -> afterContinuationBeforeFinalLeaveColdBootstrap",
            "before": before_shape,
            "after": after_shape,
            "finalStoredBytesByDomain": final_stored_bytes,
            "storedByteScope": "encoded domain members after physical bundle expansion; not native billing bytes",
        },
        "observedActivity": observed_activity,
        "finalLeaveAndCold": final_boundary,
        "secondRunPositive": bool(rows and rows[0]["claimStatus"] == "OK" and rows[0]["ackJobRemoved"]),
        "historyCapPlusOneComplete": full_mature and 1 <= final_history["count"] <= history_limit
            and oldest_evicted and all(row["history"]["retentionWitnesses"] for row in rows),
        "observedContinuationCosts": totals,
        "creditModel": {"perKey": "max(1,ceil(UTF8Bytes/4000))", "transactMultiplier": 2,
                        "independentGroups": True, "nativeBillingClaimed": False},
        "sourceHashes": before_hashes,
        "producerManifestKind": PRODUCER_MANIFEST_KIND,
        "changedInputsDuringRun": [],
        "_state": state,
        "_base": base,
        "_rows": rows,
        "_rawIdentityWitnesses": {
            "profile": initial_profile,
            "firstHistoryId": first_history_id,
            "baseJobId": base_job_id,
            "historyIds": [identity for row in rows for identity in row.get("_historyIds", [])],
            "retentionIds": [identity for row in rows for identity in row.get("_retentionIds", [])],
        },
    }
    public_report = public(report)
    serialized_public = json.dumps(public_report, ensure_ascii=True, sort_keys=True)
    raw_witnesses = report["_rawIdentityWitnesses"]
    raw_values = [raw_witnesses["profile"], raw_witnesses["firstHistoryId"], raw_witnesses["baseJobId"],
                  *raw_witnesses["historyIds"], *raw_witnesses["retentionIds"]]
    leaked = sorted({value for value in raw_values if isinstance(value, str) and value
                     and value in serialized_public})
    if leaked:
        raise AssertionError("public mature report exposed raw account/run identity count=" + str(len(leaked)))
    return report


def _strip_private(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: _strip_private(item) for key, item in value.items()
                if not str(key).startswith("_")}
    if isinstance(value, list):
        return [_strip_private(item) for item in value]
    return value


def public(report: dict[str, Any]) -> dict[str, Any]:
    return _strip_private(report)


def _write_new_evidence(path: Path, text: str) -> Path:
    encoded = (text + "\n").encode("utf-8")
    if len(encoded) > 4 * 1024 * 1024:
        raise ValueError("mature evidence exceeds the 4 MiB bounded CLI output limit")
    resolved = path.resolve()
    if resolved == EVIDENCE_ROOT or EVIDENCE_ROOT not in resolved.parents:
        raise ValueError("mature --output must be a new file under the resume5 evidence directory")
    if resolved.suffix.lower() != ".json":
        raise ValueError("mature evidence output must use a .json filename")
    resolved.parent.mkdir(parents=True, exist_ok=True)
    with resolved.open("x", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
        handle.write("\n")
    return resolved


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target-runs", type=int)
    parser.add_argument("--directive", choices=("SAFE", "FAST", "TREASURE", "BOSS"), default="FAST")
    parser.add_argument("--max-commands", type=int, default=None,
                        help="explicit diagnostic cap; default uses current AUTO_MAX_STEPS plus replay ACKs")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = public(build_report(target_runs=args.target_runs, strategy=args.directive,
                                 max_commands=args.max_commands))
    text = json.dumps(report, ensure_ascii=True, indent=2, sort_keys=True)
    if len((text + "\n").encode("utf-8")) > 4 * 1024 * 1024:
        raise ValueError("mature CLI report exceeds the 4 MiB output limit")
    if args.output:
        _write_new_evidence(args.output, text)
    else:
        print(text)


if __name__ == "__main__":
    main()
