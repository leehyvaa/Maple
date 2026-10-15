"""Exercise the connected auto-exploration path with the authored scheduler.

This probe deliberately starts from the existing connected dispatch producer, then
continues the exact persisted job/session through LiveAuto Execute.  Unlike the
older credit cycle probe it does not replace SimulateFrozenSnapshotStep or write a
terminal job state by hand.  Native JSON, clock, entity lookup and DataStorage are
in-memory host ports; catalog rows used by the auto policy come from the current
CSV files in this checkout.

The result is host evidence only.  It is never an operational/native PASS claim.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
import sys
import uuid
from itertools import count
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[3]
for relative in (
    "tools/msw",
    "tools/msw/probes",
    "tools/msw/tests/exploration",
    "tools/msw/tests/lifecycle",
    "tools/msw/tests/storage",
):
    sys.path.insert(0, str(ROOT / relative))

import credit_exploration_cycle_probe as cycle_probe
import credit_full_flow_probe as full_flow
from credit_capacity_scenario import PRODUCER_MANIFEST_KIND, producer_hashes


CATALOG_DIR = ROOT / "RootDesk/MyDesk/Data/Catalogs"

RESTORED_FIXTURE_STUBS = {
    "SystemTextCatalogLogic": "RootDesk/MyDesk/Shared/Catalog/SystemTextCatalogLogic.mlua",
    "CharacterLifecycleCatalogLogic": "RootDesk/MyDesk/Character/Catalog/CharacterLifecycleCatalogLogic.mlua",
    "DungeonContentRepositoryLogic": "RootDesk/MyDesk/Exploration/Catalog/DungeonContentRepositoryLogic.mlua",
    "DungeonExplorationRulesLogic": "RootDesk/MyDesk/Exploration/Policy/DungeonExplorationRulesLogic.mlua",
    "ManualExplorationPartyDomainLogic": "RootDesk/MyDesk/Exploration/Domain/ManualExplorationPartyDomainLogic.mlua",
    "AutoExplorationDecisionLogic": "RootDesk/MyDesk/Exploration/Auto/Policy/AutoExplorationDecisionLogic.mlua",
    "RivalEncounterPolicyLogic": "RootDesk/MyDesk/Exploration/Policy/RivalEncounterPolicyLogic.mlua",
    "AutoExplorationPolicyCatalogLogic": "RootDesk/MyDesk/Exploration/Auto/Catalog/AutoExplorationPolicyCatalogLogic.mlua",
    "ManualExplorationRunDomainLogic.BuildNpcSnapshots": "RootDesk/MyDesk/Exploration/Domain/ManualExplorationRunDomainLogic.mlua",
    "ManualExplorationLogic": "RootDesk/MyDesk/Exploration/ManualExplorationLogic.mlua",
    "AutoExplorationLogic": "RootDesk/MyDesk/Exploration/Auto/AutoExplorationLogic.mlua",
    "ExplorationRuleCatalogLogic": "RootDesk/MyDesk/Exploration/Catalog/ExplorationRuleCatalogLogic.mlua",
    "AutoExplorationSimulationLogic": "RootDesk/MyDesk/Exploration/Auto/Domain/AutoExplorationSimulationLogic.mlua",
    "DungeonCatalogLogic": "RootDesk/MyDesk/Exploration/Catalog/DungeonCatalogLogic.mlua",
    "ResourceEconomyCatalogLogic": "RootDesk/MyDesk/Settlement/Catalog/ResourceEconomyCatalogLogic.mlua",
    "SharedStoragePolicyCatalogLogic": "RootDesk/MyDesk/Shared/Storage/SharedStoragePolicyCatalogLogic.mlua",
    "CalendarRuleCatalogLogic": "RootDesk/MyDesk/Season/Catalog/CalendarRuleCatalogLogic.mlua",
    "ExplorationTestOverrideLogic": "RootDesk/MyDesk/Exploration/Testing/ExplorationTestOverrideLogic.mlua",
    "CommerceEntitlementLogic": "RootDesk/MyDesk/Season/CommerceEntitlementLogic.mlua",
    "PendingJobSupportLogic.SupportBuildAutoExplorationRivals": "RootDesk/MyDesk/Exploration/State/PendingJobSupportLogic.mlua",
    "PendingJobComponent.ProjectAutoJobForClient": "RootDesk/MyDesk/Exploration/State/PendingJobComponent.mlua",
    "AsyncSnapshotLogic.Publish": "RootDesk/MyDesk/Shared/Storage/AsyncSnapshotLogic.mlua",
    "SnapshotMatchCatalogLogic": "RootDesk/MyDesk/Exploration/Catalog/SnapshotMatchCatalogLogic.mlua",
    "ExplorationCheckpointCodecLogic": "RootDesk/MyDesk/Shared/Persistence/ExplorationCheckpointCodecLogic.mlua",
    "ExplorationCheckpointStorageLogic": "RootDesk/MyDesk/Shared/Storage/ExplorationCheckpointStorageLogic.mlua",
}


def canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True)


def sha_text(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def value_credits(raw: str) -> int:
    return max(1, math.ceil(len(raw.encode("utf-8")) / 4000))


def _rows(name: str) -> list[dict[str, str]]:
    with (CATALOG_DIR / f"{name}.csv").open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def _dataset(lua: Any, name: str):
    rows = _rows(name)
    return lua.table_from({
        "GetRowCount": lambda _: len(rows),
        "GetCell": lambda _, index, key: rows[index - 1].get(key, ""),
    })


def _install_localization_host_port(case: Any) -> None:
    """Port the native LocalizationService over the checked-in locale CSV corpus."""
    by_locale: dict[str, dict[str, str]] = {"ko": {}, "en": {}}
    for path in sorted(CATALOG_DIR.glob("Locale*Data.csv")):
        with path.open(encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream):
                key = row.get("Key", "")
                if not key:
                    continue
                for locale in by_locale:
                    value = row.get(locale, "")
                    if value:
                        by_locale[locale][key] = value
    lua = case.lua
    locale_tables = {locale: lua.table_from(values) for locale, values in by_locale.items()}
    lua.globals().authoredLocaleTables = lua.table_from(locale_tables)
    lua.execute(r'''
        _LocalizationService={CurrentLocaleId='ko'}
        function _LocalizationService:GetTranslatorForLocale(localeId)
            local rows=authoredLocaleTables[localeId] or authoredLocaleTables.ko
            return {GetText=function(_,key)return rows[key] or '' end}
        end
        function _LocalizationService:GetText(key)
            return self:GetTranslatorForLocale(self.CurrentLocaleId):GetText(key)
        end
    ''')


def _reload(case: Any, name: str, methods: set[str] | None = None):
    case.h.classes.pop(name, None)
    return case.h.load_class(name, methods)


def _install_source_derived_survival_method(case: Any) -> None:
    """Lower the current authored multiline compound RHS without copying its logic."""
    source = (ROOT / "RootDesk/MyDesk/Exploration/Auto/Policy/AutoExplorationDecisionLogic.mlua").read_text(
        encoding="utf-8")
    match = re.search(
        r'^\tmethod\s+integer\s+GetSurvivalAdjustment\((.*?)\)\s*\n(.*?)^\tend\s*$',
        source, re.M | re.S)
    if match is None:
        raise AssertionError("authored GetSurvivalAdjustment method boundary changed")
    params, body = match.groups()
    names = [part.strip().split()[-1] for part in params.split(",") if part.strip()]
    lines = body.splitlines()
    lowered: list[str] = []
    index = 0
    compound = re.compile(
        r'^(\s*)([A-Za-z_]\w*(?:\.[A-Za-z_]\w*|\[(?:[^\[\]\n]|\[[^\[\]\n]*\])*\])*)\s*([+*/-])=\s*(.*)$')
    while index < len(lines):
        line = lines[index]
        found = compound.match(line)
        if found is None:
            lowered.append(line)
            index += 1
            continue
        indent, lhs, operator, rhs = found.groups()
        continuations: list[str] = []
        while index + 1 < len(lines):
            candidate = lines[index + 1].strip()
            if not (candidate.startswith("or ") or candidate.startswith("and ")):
                break
            continuations.append(candidate)
            index += 1
        expression = " ".join([rhs.strip(), *continuations])
        lowered.append(f"{indent}{lhs} = {lhs} {operator} ({expression})")
        index += 1
    case.lua.globals()._AutoExplorationDecisionLogic.GetSurvivalAdjustment = case.lua.eval(
        "function(self, " + ", ".join(names) + ")\n" + "\n".join(lowered) + "\nend")


def _install_source_method(case: Any, relative_path: str, class_name: str, method_name: str) -> None:
    """Compile one current authored method with multiline compound RHS lowering only."""
    source = (ROOT / relative_path).read_text(encoding="utf-8")
    match = re.search(
        rf'^\tmethod\s+\w+\s+{re.escape(method_name)}\((.*?)\)\s*\n(.*?)^\tend\s*$',
        source, re.M | re.S)
    if match is None:
        raise AssertionError(f"authored {class_name}.{method_name} boundary changed")
    params, body = match.groups()
    names = [part.strip().split()[-1] for part in params.split(",") if part.strip()]
    compound = re.compile(
        r'^(\s*)([A-Za-z_]\w*(?:\.[A-Za-z_]\w*|\[(?:[^\[\]\n]|\[[^\[\]\n]*\])*\])*)\s*([+*/-])=\s*(.*)$')
    lowered: list[str] = []
    lines = body.splitlines()
    index = 0
    while index < len(lines):
        line = lines[index]
        found = compound.match(line)
        if found is None:
            lowered.append(line)
            index += 1
            continue
        indent, lhs, operator, rhs = found.groups()
        expression = rhs.strip()
        balance = expression.count("(") - expression.count(")")
        while index + 1 < len(lines):
            candidate = lines[index + 1].strip()
            if balance <= 0 and not (candidate.startswith("or ") or candidate.startswith("and ")):
                break
            index += 1
            expression += " " + candidate
            balance += candidate.count("(") - candidate.count(")")
        lowered.append(f"{indent}{lhs} = {lhs} {operator} ({expression})")
        index += 1
    target = case.lua.globals()["_" + class_name]
    target[method_name] = case.lua.eval(
        "function(self" + (", " + ", ".join(names) if names else "") + ")\n"
        + "\n".join(lowered) + "\nend")


def _prepare_account_components(case: Any, staged_account: dict[str, dict[str, str]]) -> dict[str, Any]:
    """Hydrate all registered account domains on the dispatch/runtime owner."""
    import credit_connected_account_probe as account_probe

    account_probe.account_case(existing_case=case)
    # Re-enable the exact snapshot path needed by authored dispatch.  The shared
    # loader cannot compile one multiline compound call in BuildCombatSkillSlotContext.
    support_methods = {
        "FindCombatantCharacter", "BuildCombatantSnapshotCore", "ApplyCombatantPowerAndAppearance",
        "FinalizeCombatantCombatStats", "BuildCombatantSnapshot",
        "BuildStarterRoster", "ResolveStarterHighPotentialIndex",
    }
    _reload(case, "CharacterDataSupportLogic", support_methods)
    _install_source_method(case,
        "RootDesk/MyDesk/Character/Domain/CharacterDataSupportLogic.mlua",
        "CharacterDataSupportLogic", "BuildCombatSkillSlotContext")

    g = case.lua.globals()
    # account_case created actual persistence Components in this same Lua runtime.
    # Bind them to the fixture's engine owner while retaining only non-domain host
    # services (manager/coordinator) through the prior component resolver.
    g.authoredAccountLogical = case.lua.table_from(staged_account["logical"], recursive=True)
    case.lua.execute(r'''
        local fixtureOwner=owner
        local priorGetComponent=fixtureOwner.GetComponent
        for _,component in pairs(accountComponents) do component.Entity=fixtureOwner end
        fixtureOwner.GetComponent=function(self,name)
            local actual=accountComponents[name]
            if actual~=nil then return actual end
            return priorGetComponent(self,name)
        end
        local registry=_PersistenceDomainRegistryLogic
        assert(registry:HydrateLogical(fixtureOwner,authoredAccountLogical), 'full account hydrate failed')
        local dungeonLoad=_DungeonCatalogLogic:ReloadAndValidate()
        assert(dungeonLoad.ok, dungeonLoad.code or 'current dungeon catalog failed to load')
        assert(_ExplorationRuleCatalogLogic:EnsureLoaded(), 'current exploration rules failed to load')
        assert(_SquadRuleCatalogLogic:EnsureLoaded(), 'current squad rules failed to load')
        assert(_ResourceEconomyCatalogLogic:EnsureLoaded(), 'current resource economy failed to load')
        pending=assert(accountComponents['script.PendingJobComponent'])
        resources=assert(accountComponents['script.PlayerResourceComponent'])
        characters=assert(accountComponents['script.CharacterDataComponent'])
        squads=assert(accountComponents['script.SquadDataComponent'])
        inventory=assert(accountComponents['script.PlayerInventoryComponent'])
        core=assert(accountComponents['script.PlayerCoreDataComponent'])
        local coreData=assert(core:GetData())
        local squadData=assert(squads:GetData())
        authoredDispatchSquadId=assert(squadData.activeSquadId)
        authoredDispatchProfile=assert(coreData.ownerProfileCode)
        fixtureOwner.PlayerComponent.ProfileCode=authoredDispatchProfile
        local active=assert(squads:ResolveDispatchSquad(authoredDispatchSquadId))
        authoredDispatchMemberIds={}
        authoredDispatchSnapshots={}
        for _,characterId in ipairs(active.memberIds or {}) do
            table.insert(authoredDispatchMemberIds,characterId)
            local eligible=characters:GetEligibility(characterId,pending)
            assert(eligible.ok,eligible.code)
            local snapshot=characters:BuildCombatantSnapshot(characterId,inventory)
            assert(snapshot~=nil,'actual combat snapshot failed')
            table.insert(authoredDispatchSnapshots,snapshot)
        end
        local resourceData=assert(resources:GetData())
        authoredDispatchEnergyCurrent=resourceData.energy~=nil and resourceData.energy.current or -1
        authoredDispatchEnergyRequired=_ResourceEconomyCatalogLogic:GetNumber('ENERGY_COST_PER_EXPEDITION')
        authoredDispatchAutoSlot=_CommerceEntitlementLogic:GetAutoSlotStatus(pending:GetData(),resourceData,DateTime.UtcNow.Elapsed)
        authoredDispatchAutoSlotRule=_MonetizationCatalogLogic:GetRuleInteger('AUTO_SLOT_BASE_COUNT')
        durable={PendingJobs=pending.PayloadJson,Resources=resources.PayloadJson}
    ''')
    pre_dispatch_payloads: dict[str, str] = {}
    for descriptor in case.descriptors:
        domain = descriptor["key"]
        component = g.owner.GetComponent(g.owner, descriptor["componentType"])
        if component is None or component.PayloadJson is None:
            raise AssertionError("pre-dispatch account component missing: " + domain)
        raw = str(component.PayloadJson)
        pre_dispatch_payloads[domain] = raw
        if raw != staged_account["logical"][domain]:
            raise AssertionError("pre-dispatch account payload changed during hydrate: " + domain)
    return {
        "squadId": str(g.authoredDispatchSquadId),
        "profile": str(g.authoredDispatchProfile),
        "memberIds": json.loads(str(g._HttpService.JSONEncode(g._HttpService, g.authoredDispatchMemberIds))),
        "energyCurrent": int(g.authoredDispatchEnergyCurrent),
        "energyRequired": int(g.authoredDispatchEnergyRequired),
        "autoSlot": json.loads(str(g._HttpService.JSONEncode(g._HttpService, g.authoredDispatchAutoSlot))),
        "autoSlotRule": int(g.authoredDispatchAutoSlotRule),
        "preDispatchDomainCount": len(pre_dispatch_payloads),
        "preDispatchAllDomainsExact": True,
        "preDispatchDomainSha256": {domain: sha_text(raw)
                                     for domain, raw in sorted(pre_dispatch_payloads.items())},
    }


def _install_actual_dispatch_save_pipeline(case: Any) -> None:
    """Replace the start fixture's raw-copy manager with current manager/coordinator bodies."""
    _reload(case, "LiveOpsJournalStorageLogic")
    _reload(case, "OperatorOperationReceiptLogic")
    _reload(case, "PlayerSaveCoordinatorComponent")
    _reload(case, "PlayerDBManagerComponent", {
        "SaveDomainsAtomicAndWait", "MarkDomainDirty", "MarkDomainsDirty", "BlockUnsafeSaves",
    })
    case.lua.execute(r'''
        local priorGetComponent=owner.GetComponent
        authoredSaveCoordinator=setmetatable({_T={}},{__index=_PlayerSaveCoordinatorComponent})
        authoredSaveCoordinator.Entity=owner
        authoredSaveCoordinator.OperationInProgress=false
        authoredSaveCoordinator.WriteInProgress=false
        authoredSaveCoordinator.Closing=false
        authoredSaveCoordinator:Initialize()
        authoredDbManager=setmetatable({_T={}},{__index=_PlayerDBManagerComponent})
        authoredDbManager.Entity=owner
        authoredDbManager.LoadComplete=true
        authoredDbManager.LoadSucceeded=true
        authoredDbManager.RequestReady=true
        authoredDbManager.UnsafeSession=false
        authoredDbManager.IsLoading=false
        authoredDbManager.AutosaveTimerId=0
        authoredDbManager.HandleTerminalLoadFailure=function(_,reason) authoredDispatchBlockedReason=reason end
        owner.GetComponent=function(self,name)
            if name=='script.PlayerDBManagerComponent' then return authoredDbManager end
            if name=='script.PlayerSaveCoordinatorComponent' then return authoredSaveCoordinator end
            return priorGetComponent(self,name)
        end
    ''')


def _generate_bridge_account_corpus(profile: str = "host-connected-account") -> dict[str, dict[str, str]]:
    """Consume the shared authored account producer; keep only raw cross-runtime payloads."""
    import credit_connected_account_probe as account_probe
    produced = account_probe.generate_account(profile=profile)
    return _validate_pre_dispatch_account({"logical": produced["_logical"], "stored": produced["_stored"]})


def _validate_pre_dispatch_account(value: dict[str, Any] | None) -> dict[str, dict[str, str]] | None:
    """Validate a future full-component account bridge without partially applying it."""
    if value is None:
        return None
    if not isinstance(value, dict) or set(value) != {"logical", "stored"}:
        raise ValueError("pre_dispatch_account requires exactly logical/stored maps")
    logical, stored = value["logical"], value["stored"]
    if not isinstance(logical, dict) or not isinstance(stored, dict) or not logical:
        raise ValueError("pre_dispatch_account logical/stored must be nonempty maps")
    if set(logical) != set(stored):
        if any(not isinstance(key, str) or not isinstance(raw, str) for key, raw in stored.items()):
            raise ValueError("pre_dispatch_account stored entries must be exact strings")
        codec = full_flow.CodecMeter()
        layout = codec.lua.globals()._PersistenceAccountLayoutLogic
        physical_keys = {str(layout.Anchor(layout, key)) for key in logical}
        if set(stored) != physical_keys:
            raise ValueError("pre_dispatch_account physical domain roots differ")
        try:
            expanded = codec.expand_physical(stored)
        except AssertionError as exc:
            raise ValueError("pre_dispatch_account physical layout rejected") from exc
        if set(logical) != set(expanded):
            raise ValueError("pre_dispatch_account expanded logical/stored domain sets differ")
        stored = expanded
    normalized = {"logical": {}, "stored": {}}
    for domain in sorted(logical):
        if not isinstance(domain, str) or not domain:
            raise ValueError("pre_dispatch_account domain names must be nonempty strings")
        logical_raw, stored_raw = logical[domain], stored[domain]
        if not isinstance(logical_raw, str) or not isinstance(stored_raw, str):
            raise ValueError("pre_dispatch_account payloads must be exact strings")
        try:
            json.loads(logical_raw)
        except json.JSONDecodeError as exc:
            raise ValueError("pre_dispatch_account logical payload is not JSON: " + domain) from exc
        normalized["logical"][domain] = logical_raw
        normalized["stored"][domain] = stored_raw
    return normalized


def _install_connected_engine_context(case: Any, context: dict[str, Any] | None) -> None:
    """Carry native clock/GUID state between host phases without changing game data.

    This optional port is for a continuous multi-login/multi-expedition trace.
    Existing single-case fixtures keep their original engine inputs. New GUIDs
    are issued only when actual code asks; already-created job/run/RNG/receipt
    identities are never rewritten. The caller owns the monotonic host counter.
    """
    if context is None:
        return
    if not isinstance(context, dict) or set(context) != {'utcMs', 'elapsedSeconds', 'guidNamespace', 'guidCounter'}:
        raise ValueError('engine_context requires exact clock/GUID fields')
    for field in ('utcMs', 'guidCounter'):
        value = context[field]
        if type(value) is not int or value < 0 or value >= 2**53:
            raise ValueError('invalid engine_context ' + field)
    elapsed = context['elapsedSeconds']
    if type(elapsed) not in (int, float) or not math.isfinite(elapsed) or elapsed < 0:
        raise ValueError('invalid engine_context elapsedSeconds')
    namespace = uuid.UUID(str(context['guidNamespace']))
    g = case.lua.globals()
    g.DateTime.UtcNow.Elapsed = context['utcMs']
    g._UtilLogic.ElapsedSeconds = elapsed

    def next_guid(*_args: Any) -> str:
        if context['guidCounter'] >= 2**53 - 1:
            raise ValueError('host GUID counter exhausted')
        context['guidCounter'] += 1
        return str(uuid.uuid5(namespace, str(context['guidCounter'])))

    g._UtilLogic.NewGuid = next_guid


def _capture_connected_engine_context(case: Any, context: dict[str, Any] | None) -> None:
    if context is None:
        return
    g = case.lua.globals()
    now, elapsed = int(g.DateTime.UtcNow.Elapsed), float(g._UtilLogic.ElapsedSeconds)
    if now < context['utcMs'] or elapsed < context['elapsedSeconds']:
        raise AssertionError('connected native clock moved backwards between phases')
    context['utcMs'], context['elapsedSeconds'] = now, elapsed


def _default_ephemeral_writer_input() -> bool:
    """Configuration input for compatibility comparisons, not an admission stub."""
    rows = [row for row in _rows('OperationalFlagData')
            if row['flagId'] == 'EPHEMERAL_EXPLORATION_WRITER']
    if len(rows) != 1 or rows[0]['valueType'] != 'boolean' \
            or rows[0]['defaultValue'] not in ('true', 'false'):
        raise AssertionError('current ephemeral writer flag contract changed')
    return rows[0]['enabled'] == 'true' and rows[0]['defaultValue'] == 'true'


def _measure_connected_dispatch(codec: Any, carried_outbox: str, directive: str,
                                pre_dispatch_account: dict[str, Any] | None = None,
                                *, engine_context: dict[str, Any] | None = None,
                                request_action_id: str = 'retry-same-action',
                                pre_dispatch_records: dict[str, str] | None = None,
                                initial_stores: dict[str, Any] | None = None,
                                ephemeral_writer: bool | None = None,
                                ephemeral_return: bool = False) -> dict:
    """Run dispatch; optionally stage exact account corpus at the pre-dispatch hook.

    ``ephemeral_return=True`` returns the retained VM for an EPHEMERAL_RUN_V1 header
    instead of reading the removed legacy ``liveCheckpoint`` (default unchanged).
    """
    staged_account = _validate_pre_dispatch_account(pre_dispatch_account)
    if not isinstance(request_action_id, str) or re.fullmatch(r'[A-Za-z0-9_-]{1,96}', request_action_id) is None:
        raise ValueError('request_action_id must be a bounded host request identifier')
    if engine_context is not None and staged_account is None:
        raise ValueError('continuous engine inputs require an exact full-account corpus')
    if initial_stores is not None and staged_account is None:
        raise ValueError('connected shared stores require an exact full-account corpus')
    if pre_dispatch_records is not None:
        if staged_account is None or not isinstance(pre_dispatch_records, dict):
            raise ValueError('stored records require an exact full-account corpus')
        if len(pre_dispatch_records) > 4096:
            raise ValueError('connected record corpus exceeds the bounded host limit')
        total_bytes = 0
        for key, raw in pre_dispatch_records.items():
            if not isinstance(key, str) or not 1 <= len(key.encode('utf-8')) <= 100 \
                    or not isinstance(raw, str) or len(raw.encode('utf-8')) > 300000:
                raise ValueError('invalid exact native stored record')
            total_bytes += len(raw.encode('utf-8'))
        if total_bytes > 64 * 1024 * 1024:
            raise ValueError('connected record corpus exceeds 64 MiB')
        expanded_records = full_flow.CodecMeter().expand_physical(pre_dispatch_records)
        for domain, raw in staged_account['stored'].items():
            if expanded_records.get(domain) != raw:
                raise ValueError('durable corpus differs from pre-dispatch stored domain: ' + domain)
    cls = full_flow.dispatch_fixture.AutoStartSchemaRetryRegression
    original_setup = cls.setUp

    def configured_setup(case: Any) -> None:
        # The narrow historical dispatch fixture predates this helper extraction.
        # Install the current delegated methods without replacing its other ports.
        for method_name in ('SupportNormalizeAppliedOperations', 'SupportNormalizePersistedSquadIds'):
            _install_source_method(case,
                'RootDesk/MyDesk/Exploration/State/PendingJobSupportLogic.mlua',
                'PendingJobSupportLogic', method_name)
        encounter_rows: dict[str, dict[str, Any]] = {}
        for row in _rows("DungeonEncounterData"):
            encounter_rows[row["encounterId"]] = {
                "encounterId": row["encounterId"],
                "handlerKind": row["handlerKind"],
                "supplyDelta": int(row["supplyDelta"]),
                "traceDelta": int(row["traceDelta"]),
                "mobTier": row["mobTier"],
                "requiresChoice": row["requiresChoice"].lower() == "true",
            }
        case.lua.globals().authoredEncounterRows = case.lua.table_from(encounter_rows, recursive=True)
        # The narrow dispatch fixture creates a five-node catalog inside makeStartInput.
        # Complete its encounter DTO at layout-generation time, before the frozen
        # snapshot is authored and persisted, using the current checked-in CSV.
        case.lua.execute(r'''
            local authoredBuildLayout=_AutoExplorationSimulationLogic.BuildDungeonLayoutSnapshotForSession
            _AutoExplorationSimulationLogic.BuildDungeonLayoutSnapshotForSession=function(self,seed,dungeon,id)
                local layout=authoredBuildLayout(self,seed,dungeon,id)
                for encounterId,encounter in pairs(layout.encounters or {}) do
                    local authored=authoredEncounterRows[encounterId]
                    if authored~=nil then
                        if encounter.supplyDelta==nil then encounter.supplyDelta=authored.supplyDelta end
                        if encounter.traceDelta==nil then encounter.traceDelta=authored.traceDelta end
                        if encounter.mobTier==nil then encounter.mobTier=authored.mobTier end
                        if encounter.requiresChoice==nil then encounter.requiresChoice=authored.requiresChoice end
                    end
                end
                return layout
            end
        ''')
        original_setup(case)
        if ephemeral_writer is not None:
            if not isinstance(ephemeral_writer, bool):
                raise ValueError('ephemeral writer host input must be boolean')
            # The inherited host configuration port enables every flag. Supply
            # this one actual CSV input for legacy/inline comparisons. Callers
            # that inject a Stage3 writer arm leave None to preserve their port.
            flag_port = case.lua.globals()._OperationalFlagLogic
            inherited_flag = flag_port.IsFeatureEnabled
            flag_port.IsFeatureEnabled = lambda self, key: (
                ephemeral_writer if key == 'EPHEMERAL_EXPLORATION_WRITER'
                else inherited_flag(self, key))
        _install_connected_engine_context(case, engine_context)
        case.lua.globals().authoredDispatchRequestActionId = request_action_id
        # This is the exact future full-component bridge point.  Preserve both
        # representations byte-for-byte, but do not hydrate a subset of domains:
        # partial application would mix the authored corpus with fixture roster ports.
        if staged_account is not None:
            case.pre_dispatch_account = staged_account
            case.lua.globals().authoredPreDispatchAccountLogical = case.lua.table_from(
                staged_account["logical"], recursive=True)
            case.lua.globals().authoredPreDispatchAccountStored = case.lua.table_from(
                staged_account["stored"], recursive=True)
            bridge = _prepare_account_components(case, staged_account)
            case.pre_dispatch_bridge = bridge
            _install_actual_dispatch_save_pipeline(case)
            layout = case.lua.globals()._PersistenceAccountLayoutLogic
            loaded_layout = layout.Expand(layout, case.lua.table_from(
                pre_dispatch_records if pre_dispatch_records is not None else staged_account['stored']),
                case.lua.table_from(list(staged_account['stored'])))
            assert loaded_layout.ok, loaded_layout.code
            case.lua.globals().authoredSaveCoordinator._T.accountLayout = loaded_layout.state
            if bridge["energyCurrent"] < bridge["energyRequired"]:
                raise AssertionError(
                    "authored initial account has insufficient expedition energy: "
                    f"current={bridge['energyCurrent']} required={bridge['energyRequired']}")
        case.lua.globals().authoredDispatchDirective = directive
        if staged_account is None:
            case.lua.execute(r'''
                _AutoExplorationPolicyCatalogLogic.IsAcceptedSimulationDirective=function(_,value)
                    return value==authoredDispatchDirective
                end
                _AutoExplorationPolicyCatalogLogic.GetDirective=function(_,value)return {id=value} end
                function startRequest()
                    return _FacilityJobApplicationLogic:StartAutoExploration(owner,'S1','DUN_LOW_FOREST',
                        authoredDispatchDirective,'retry-same-action','')
                end
            ''')
        else:
            case.lua.execute(r'''
                function startRequest()
                    -- Production PlayerRunStateComponent:Hydrate attaches the equipment-reservation run view on load.
                    -- Engine entities always carry an Id; the fixture owner table does not.
                    if owner.Id==nil then owner.Id='fixture-owner:'..tostring(owner.PlayerComponent and owner.PlayerComponent.ProfileCode or '') end
                    local runState=owner:GetComponent('script.PlayerRunStateComponent')
                    if runState~=nil and runState.EnsureEphemeralRuntimeState~=nil then runState:EnsureEphemeralRuntimeState() end
                    return _FacilityJobApplicationLogic:StartAutoExploration(owner,authoredDispatchSquadId,
                        'DUN_LOW_FOREST',authoredDispatchDirective,authoredDispatchRequestActionId,'')
                end
            ''')

    cls.setUp = configured_setup
    try:
        if staged_account is None:
            return full_flow.measure_connected_dispatch(codec, carried_outbox)

        cls.setUpClass()
        case = cls()
        case.setUp()
        h, lua, g = case.h, case.lua, case.lua.globals()
        h.classes.pop("ExplorationCheckpointStorageLogic", None)
        h.load_class("ExplorationCheckpointStorageLogic")
        h.classes.pop("ExplorationCheckpointCodecLogic", None)
        h.load_class("ExplorationCheckpointCodecLogic")
        full_flow.connect_actual_codec(h)
        full_flow.configure_active_run_v5(case, getattr(codec, "active_run_v5", False))
        full_flow.configure_active_run_packed_8191(case, getattr(codec, "active_run_packed_8191", False))
        full_flow.configure_storage_formats(case, getattr(codec, "account_packed_8191", True),
                                            getattr(codec, "record_shapes", True))
        g.connectedActiveRunDescriptor = lua.table_from(codec.rows["ActiveRun"], recursive=True)
        actual_outbox = staged_account["logical"]["GameplayFactOutbox"]
        g.connectedLoginOutbox = actual_outbox
        # An account transition is not an empty store. Preserve all exact prior
        # domain bytes and retained archive/receipt keys; only real writes/deletes
        # below may change them. Older callers supply the complete 13-domain corpus.
        initial_records = dict(pre_dispatch_records if pre_dispatch_records is not None
                               else staged_account['stored'])
        g.connectedInitialStorageRecords = lua.table_from(initial_records)
        lua.execute(r'''
            _PersistenceDomainRegistryLogic.ActiveRunKey='ActiveRun'
            local previousDescriptor=_PersistenceDomainRegistryLogic.GetDescriptor
            _PersistenceDomainRegistryLogic.GetDescriptor=function(self,key)
                if key=='ActiveRun' then return connectedActiveRunDescriptor end
                return previousDescriptor(self,key)
            end
            connectedStorageRecords={}
            for key,raw in pairs(connectedInitialStorageRecords) do connectedStorageRecords[key]=raw end
            connectedStorageIo={}
            local function record(method,values,keys)
                local row={method=method,values={},keys=keys or {}}
                if values then for key,value in pairs(values) do row.values[key]=#value end end
                table.insert(connectedStorageIo,row)
            end
            local storage={}
            function storage:BatchSetAndWait(values)
                record('BatchSetAndWait',values)
                local keys={}
                for key,value in pairs(values) do
                    assert(#key<=100 and #value<=300000)
                    connectedStorageRecords[key]=value;table.insert(keys,key)
                end
                return 0,keys
            end
            function storage:TransactSetAndWait(values)
                record('TransactSetAndWait',values)
                local keys={}
                for key,value in pairs(values) do
                    assert(#key<=100 and #value<=300000)
                    connectedStorageRecords[key]=value;table.insert(keys,key)
                end
                assert(#keys<=20)
                return 0,keys
            end
            DataStorageKeyInfo=function(key,version,tag)return {Key=key,Version=version,Tag=tag}end
            function storage:TransactSetByInfoAndWait(tagged)
                local values={}
                for info,raw in pairs(tagged) do values[info.Key]=raw end
                local code,keys=self:TransactSetAndWait(values)
                connectedStorageIo[#connectedStorageIo].method='TransactSetByInfoAndWait'
                local infos={}
                for _,key in ipairs(keys) do table.insert(infos,{Key=key}) end
                return code,infos
            end
            function storage:BatchGetAndWait(keys)
                local values,rows={},{}
                for _,key in ipairs(keys) do
                    values[key]=connectedStorageRecords[key] or ''
                    if connectedStorageRecords[key]~=nil then
                        table.insert(rows,{KeyInfo={Key=key},Value=connectedStorageRecords[key]})
                    end
                end
                record('BatchGetAndWait',values,keys)
                return 0,{IsLastPage=true,GetCurrentPageDatas=function()return rows end}
            end
            function storage:BatchDeleteAndWait(keys)
                record('BatchDeleteAndWait',nil,keys)
                for _,key in ipairs(keys) do connectedStorageRecords[key]=nil end
                return 0,keys
            end
            _DataStorageService={GetUserDataStorage=function(_,profile)
                assert(profile==owner.PlayerComponent.ProfileCode);return storage end}
            connectedCarryOutbox=assert(owner:GetComponent('script.PlayerGameplayFactOutboxComponent'))
            assert(connectedCarryOutbox.PayloadJson==connectedLoginOutbox)
            local priorLayout=_AutoExplorationLogic.BuildDungeonLayoutSnapshotForSession
            _AutoExplorationLogic.BuildDungeonLayoutSnapshotForSession=function(self,seed,definition,id)
                local layout=priorLayout(self,seed,definition,id)
                if layout.invalid == true then return layout end
                local graph=layout.graph
                graph.presentationEdges={}
                for index,edge in ipairs(graph.edgeOrder) do
                    edge.edgeId=edge.edgeId or ('fixture-edge-'..index)
                    table.insert(graph.presentationEdges,{edgeId=edge.edgeId,
                        fromNodeId=edge.fromNodeId,toNodeId=edge.toNodeId,
                        presentationOrder=index,presentationKey=edge.edgeId})
                end
                for index,node in ipairs(graph.presentationNodes or {}) do
                    node.presentationOrder=index;node.presentationKey=node.nodeId
                end
                return layout
            end
        ''')
        dispatch_ports = None
        if initial_stores is not None:
            import credit_connected_dispatch_ports as dispatch_port_module
            dispatch_ports = dispatch_port_module.install_dispatch_ports(case, initial_stores)
        started = g.startRequest()
        if not started.ok:
            raise AssertionError("connected full-account dispatch failed: "
                                 + canonical({"code": str(started.code),
                                              "bridge": dict(case.pre_dispatch_bridge)}))
        squad_id = str(g.authoredDispatchSquadId)
        active_key = "AUTO:" + squad_id
        pending_data = json.loads(str(g.pending.PayloadJson))
        if active_key not in pending_data.get("jobs", {}):
            raise AssertionError("full-account dispatch did not publish actual active squad key")
        active = pending_data["jobs"][active_key]
        job_id = active["jobId"]
        pending_raw = str(g.pending.PayloadJson)
        resources_raw = str(g.resources.PayloadJson)
        if str(g.connectedCarryOutbox.PayloadJson) != actual_outbox:
            raise AssertionError("full-account dispatch changed GameplayFactOutbox")
        if ephemeral_return and active.get("storageModel") == "EPHEMERAL_RUN_V1":
            # Current product: thin PendingJobs header + Player-Entity RAM runtime.
            # Return the same live VM so the caller drives Execute -> in-line ClaimAuto.
            if "liveCheckpoint" in active:
                raise AssertionError("ephemeral thin header must not carry a liveCheckpoint")
            runtime = g._PendingJobSupportLogic.SupportGetEphemeralAutoRuntime(
                g._PendingJobSupportLogic, g.pending, job_id)
            if runtime is None:
                raise AssertionError("ephemeral RAM runtime missing after real dispatch")
            records = {str(key): str(value) for key, value in g.connectedStorageRecords.items()}
            storage_io = json.loads(str(g._HttpService.JSONEncode(g._HttpService, g.connectedStorageIo)))
            native_host_storage = _storage_summary(storage_io)
            _capture_connected_engine_context(case, engine_context)
            report = {
                "scope": "authored full-account dispatch -> EPHEMERAL_RUN_V1 RAM runtime (same VM retained)",
                "jobId": job_id,
                "squadId": squad_id,
                "storageModel": "EPHEMERAL_RUN_V1",
                "preDispatchAccountStaged": True,
                "preDispatchAccountApplied": True,
                "preDispatchAccountBridge": dict(case.pre_dispatch_bridge),
                "cost": _group_cost(native_host_storage["totals"]),
                "_pending": pending_raw,
                "_resources": resources_raw,
                "_loginOutbox": actual_outbox,
                "_checkpointRecords": records,
                "_preDispatchAccount": staged_account,
                "_engineContext": engine_context,
                "_case": case,
            }
            if dispatch_ports is not None:
                port_summary = dispatch_port_module.summarize_dispatch_ports(dispatch_ports)
                report["_connectedStores"] = dispatch_port_module.export_dispatch_stores(dispatch_ports)
                report["_dispatchPortContext"] = dispatch_ports
                report["cost"] = full_flow.add_cost(report["cost"], {
                    group: int(port_summary["groups"][group]["credits"]) for group in ("Get", "Set", "Delete")})
                report["independentAdditionalCosts"] = {
                    "ListSorted": int(port_summary["groups"]["ListSorted"]["credits"])}
            return report
        reference = active["liveCheckpoint"]
        records = {str(key): str(value) for key, value in g.connectedStorageRecords.items()}
        journal = reference.get("kind") == "LIVE_JOURNAL_V1"
        parts = reference["parts"] if journal else [reference]
        checkpoint_keys = [f"{part['prefix']}:{index}" for part in parts
                           for index in range(1, int(part["count"]) + 1)]
        if any(key not in records for key in checkpoint_keys):
            raise AssertionError("full-account dispatch checkpoint chunks are incomplete")
        stored_checkpoint = "".join(records[key] for key in checkpoint_keys)
        if len(stored_checkpoint.encode("utf-8")) != sum(int(part["bytes"]) for part in parts):
            raise AssertionError("full-account checkpoint reference byte count changed")
        checkpoint_logical = "{}" if journal else codec.decode("ActiveRun", stored_checkpoint)
        checkpoint_session = json.loads(checkpoint_logical)
        if journal or checkpoint_session.get('fixedRunOmissions') is not None:
            # Preserve the raw chunk witness above, then use the production reader to restore frozen inputs.
            loaded = g._LiveAutoExplorationApplicationLogic.LoadSession(
                g._LiveAutoExplorationApplicationLogic, g.owner, case.lua.table_from(active, recursive=True))
            if not loaded.ok:
                raise AssertionError('dispatch fixed checkpoint failed: ' + str(loaded.code))
            checkpoint_logical = str(g._HttpService.JSONEncode(g._HttpService, loaded.value))
            checkpoint_session = json.loads(checkpoint_logical)
        if checkpoint_session.get("jobId") != job_id or checkpoint_session.get("run", {}).get("runId") != job_id:
            raise AssertionError("full-account checkpoint identity does not match published job")
        dispatch_records = {str(key): str(value) for key, value in g.dispatchRecords.items()}
        if journal:
            if dispatch_records:
                raise AssertionError("journal dispatch unexpectedly wrote an independent archive")
            dispatch_key = active["dispatchStorageKey"]
            loaded = g._ExplorationJournalStorageLogic.LoadDispatch(g._ExplorationJournalStorageLogic,
                g.owner, case.lua.table_from(reference, recursive=True), job_id)
            assert loaded.ok, loaded.code
            frozen_raw = str(g._HttpService.JSONEncode(g._HttpService, loaded.value))
        else:
            if len(dispatch_records) != 1:
                raise AssertionError("full-account dispatch did not produce exactly one dispatch archive")
            dispatch_key, frozen_raw = next(iter(dispatch_records.items()))
        resource_key = 'PlayerCore' if g.authoredSaveCoordinator._T.accountLayout.bundles.PlayerCore else 'Resources'
        for key in ("PendingJobs", resource_key):
            if key not in records:
                raise AssertionError("actual owner transaction omitted domain: " + key)
        owner_aggregate = [{
            "domain": key,
            "physicalKey": resource_key if key == 'Resources' else key,
            "storedBytes": len(records[resource_key if key == 'Resources' else key].encode("utf-8")),
            "storedCredits": value_credits(records[resource_key if key == 'Resources' else key]),
            "logicalSha256": sha_text(pending_raw if key == "PendingJobs" else resources_raw),
            "storedSha256": sha_text(records[resource_key if key == 'Resources' else key]),
        } for key in ("PendingJobs", "Resources")]
        storage_io = json.loads(str(g._HttpService.JSONEncode(g._HttpService, g.connectedStorageIo)))
        native_host_storage = _storage_summary(storage_io)
        owner_transactions = [row for row in storage_io
                              if row["method"] == "TransactSetByInfoAndWait"
                              and {"PendingJobs", resource_key}.issubset(row.get("values", {}))]
        if len(owner_transactions) != 1:
            raise AssertionError("expected exactly one actual owner TransactSetByInfoAndWait")
        checkpoint = {
            "storedBytes": len(stored_checkpoint.encode("utf-8")),
            "storedCredits": sum(value_credits(records[key]) for key in checkpoint_keys),
            "chunkCount": len(checkpoint_keys),
            "chunkBytes": [len(records[key].encode("utf-8")) for key in checkpoint_keys],
            "reference": reference,
            "logicalSha256": sha_text(checkpoint_logical),
        }
        archive = {
            "key": dispatch_key,
            "embeddedInJournal": journal,
            "logicalBytes": len(frozen_raw.encode("utf-8")),
            "storedBytes": 0 if journal else len(frozen_raw.encode("utf-8")),
            "storedCredits": 0 if journal else value_credits(frozen_raw),
            "storedSha256": sha_text(frozen_raw),
        }
        _capture_connected_engine_context(case, engine_context)
        report = {
            "scope": "authored full-account dispatch/UoW with current checkpoint codec/storage logic on host ports",
            "jobId": job_id,
            "squadId": squad_id,
            "preDispatchAccountStaged": True,
            "preDispatchAccountApplied": True,
            "preDispatchAccountBridge": dict(case.pre_dispatch_bridge),
            "handoff": {
                "PendingJobsSha256": sha_text(pending_raw),
                "ResourcesSha256": sha_text(resources_raw),
                "checkpointLogicalSha256": sha_text(checkpoint_logical),
                "checkpointReference": reference,
                "loginOutboxSha256": sha_text(actual_outbox),
            },
            "storage": {
                "dispatchArchive": archive,
                "initialCheckpoint": checkpoint,
                "aggregate": {"method": "TransactSetAndWait", "payloads": owner_aggregate},
                "nativeHostPort": native_host_storage,
                "reconstructedSharedStorage": {
                    "reason": "SharedEndgameStorage.SaveUserJson remains an explicit shared-storage host port",
                    "Set": archive["storedCredits"],
                },
            },
            "cost": full_flow.add_cost(_group_cost(native_host_storage["totals"]),
                                       {"Set": archive["storedCredits"]}),
            "costEvidence": {
                "nativeHostPort": _group_cost(native_host_storage["totals"]),
                "reconstructedSharedStorage": {"Get": 0, "Set": archive["storedCredits"], "Delete": 0},
                "rule": "Checkpoint and owner aggregate costs come from actual Batch/Transact host-port calls. Shared dispatch archive cost is reconstructed separately and added once.",
            },
            "_pending": pending_raw,
            "_resources": resources_raw,
            "_loginOutbox": actual_outbox,
            "_checkpointLogical": checkpoint_logical,
            "_checkpointRecords": records,
            "_dispatchArchive": frozen_raw,
            "_preDispatchAccount": staged_account,
            "_engineContext": engine_context,
            "_activeRunV5Writes": bool(getattr(codec, "active_run_v5", False)),
            "_activeRunPacked8191Writes": bool(getattr(codec, "active_run_packed_8191", False)),
            "_accountPacked8191Writes": bool(getattr(codec, "account_packed_8191", True)),
            "_recordShapeWrites": bool(getattr(codec, "record_shapes", True)),
        }
        if dispatch_ports is not None:
            port_summary = dispatch_port_module.summarize_dispatch_ports(dispatch_ports)
            expected_archive = None if journal else frozen_raw
            if port_summary['actualArchiveSetCalls'] != (0 if journal else 1) \
                    or dispatch_port_module.user_record(dispatch_ports, dispatch_key) != expected_archive:
                raise AssertionError('actual connected dispatch archive was not stored exactly once')
            stores = dispatch_port_module.export_dispatch_stores(dispatch_ports)
            if stores.get('USER:' + str(g.owner.PlayerComponent.ProfileCode)) != records:
                raise AssertionError('connected dispatch backing store diverged from actual account records')
            port_cost = {group: int(port_summary['groups'][group]['credits'])
                         for group in ('Get', 'Set', 'Delete')}
            # The native-shaped Set above replaces the historical reconstructed
            # archive number. Public snapshot and power-index work are included
            # exactly once, with ListSorted kept in its independent budget group.
            report['storage']['reconstructedSharedStorage'] = {
                'executed': False, 'Set': 0,
                'reason': 'replaced by actual shared-endgame methods over connected native-shaped ports'}
            report['storage']['connectedSharedStorage'] = port_summary
            report['cost'] = full_flow.add_cost(_group_cost(native_host_storage['totals']), port_cost)
            report['independentAdditionalCosts'] = {
                'ListSorted': int(port_summary['groups']['ListSorted']['credits'])}
            report['costEvidence'] = {
                'nativeHostPort': _group_cost(native_host_storage['totals']),
                'actualConnectedSharedStorage': port_cost,
                'independentAdditionalCosts': report['independentAdditionalCosts'],
                'rule': 'Actual checkpoint/owner and shared storage ports are disjoint. '
                        'No reconstructed archive cost is added. ListSorted has an independent budget.'}
            report['_connectedStores'] = stores
            report['_dispatchPortContext'] = dispatch_ports
        return report
    finally:
        cls.setUp = original_setup


def _install_current_auto_policy(case: Any) -> None:
    """Load the authored auto policy over current CSV-backed DataService rows."""
    lua = case.lua
    lua.globals()._DataService = lua.table_from({
        "GetTable": lambda _, name: _dataset(lua, str(name)),
    })
    for name in ("MasterDataValueLogic", "ValidationResultLogic", "AutoExplorationPolicyScalarSchemaSupportLogic",
                 "AutoExplorationPolicyCatalogLogic"):
        _reload(case, name)
    policy = lua.globals()._AutoExplorationPolicyCatalogLogic
    if not policy.EnsureLoaded(policy):
        raise AssertionError(f"current auto policy CSV refused: {policy.LastErrorCode}")


def _restore_authored_scheduler(case: Any) -> None:
    """Replace the legacy cycle scheduler port with current authored gameplay methods."""
    _install_current_auto_policy(case)
    # These classes own the scheduler/decision/command path.  Some surrounding
    # catalog/native services remain the inherited five-node fixture ports and are
    # reported explicitly in the probe output.
    classes = (
        "MasterDataValueLogic",
        "AsyncSnapshotLogic",
        "SnapshotMatchCatalogLogic",
        "DeterministicRandomLogic",
        "FixedPointMathLogic",
        "AppearanceCodeLogic",
        "CharacterGenerationCatalogLogic",
        "CharacterAvatarPartCatalogSupportLogic",
        "CharacterAppearanceGenerationSupportLogic",
        "AvatarEquipmentAppearanceLogic",
        "PresentationAssetCatalogLogic",
        "SystemTextCatalogLogic",
        "LanguageOptionCatalogLogic",
        "PresentationCopyCatalogLogic",
        "DataSetManifestCatalogLogic",
        "GameDataRepositoryLogic",
        "ExplorationRuleCatalogParseLogic",
        "ExplorationRuleCatalogLoaderSupportLogic",
        "ExplorationRuleCatalogLoaderLogic",
        "ExplorationRuleCatalogLogic",
        "SharedStoragePolicyCatalogLogic",
        "CalendarRuleCatalogLogic",
        "DungeonCatalogLogic",
        "DungeonCatalogParseLogic",
        "DungeonCatalogLoaderLogic",
        "DungeonContentRepositoryLogic",
        "DungeonContentRepositoryParseLogic",
        "DungeonContentRepositoryLoaderLogic",
        "CombatDefinitionRepositoryLogic",
        "CombatRuntimeCatalogLogic",
        "CombatSpatialCatalogLogic",
        "DungeonCombatCatalogLogic",
        "HeadlessCombatLoadoutCatalogLogic",
        "CombatSkillCatalogLogic",
        "MonsterSkillCatalogLogic",
        "MonsterSkillV2CombatLogic",
        "SkillMasteryScalingLogic",
        "CombatFormulaLogic",
        "CombatElementKeyLogic",
        "CombatColliderLogic",
        "PlacementCombatGridLogic",
        "PlacementCombatManaLogic",
        "CombatManaStateLogic",
        "HeadlessCombatTargetSelectionLogic",
        "HeadlessCombatDamageResolutionLogic",
        "HeadlessCombatEngagementLogic",
        "HeadlessCombatUnitTargetLogic",
        "HeadlessCombatActionLogic",
        "HeadlessCombatEffectLogic",
        "HeadlessCombatHitPipelineLogic",
        "HeadlessCombatVitalEffectLogic",
        "MonsterSkillV2PassiveLogic",
        "HeadlessCombatResultLogic",
        "HeadlessCombatLogic",
        "UniqueSkillEvolutionCombatLogic",
        "UniqueSkillEvolutionRuntimeDomainLogic",
        "UniqueSkillEvolutionCatalogLogic",
        "SkillSourceCatalogLogic",
        "SkillCatalogLogic",
        "SkillCatalogCodecLogic",
        "SkillCatalogIntegrityPolicyLogic",
        "SkillCatalogSupportLogic",
        "SkillEconomyCatalogLogic",
        "SkillGrowthRuleCatalogLogic",
        "SkillDefinitionCatalogLogic",
        "SkillSelectionPolicyLogic",
        "CharacterLifecycleCatalogLogic",
        "PersonalityTagLogic",
        "GrowthItemCatalogLogic",
        "ResourceLedgerCatalogLogic",
        "DimensionalInvasionDomainLogic",
        "DimensionalInvasionCatalogSupportLogic",
        "ManualExplorationSimulationDomainLogic",
        "ManualExplorationLogic",
        "ManualExplorationRunDomainLogic",
        "ManualExplorationPartyDomainLogic",
        "ManualExplorationActivityDomainLogic",
        "ManualExplorationActivitySupportLogic",
        "ManualExplorationEnvironmentDomainLogic",
        "ManualExplorationCommandDomainLogic",
        "ManualExplorationNodeDomainLogic",
        "ManualExplorationNodeStatusSupportLogic",
        "ManualExplorationNodeFunctionLedgerSupportLogic",
        "ManualExplorationEncounterDomainLogic",
        "ManualExplorationRivalPlunderPolicyLogic",
        "DungeonEventLogic",
        "ManualExplorationBossDomainLogic",
        "ManualExplorationDimensionalBossDomainLogic",
        "ManualExplorationHiddenBossDomainLogic",
        "HiddenBossAltarDomainLogic",
        "LeagueApplicationSupportLogic",
        "ManualProgressionCargoSupportLogic",
        "ManualRewardSummaryDomainLogic",
        "ResourceEconomyCatalogSupportLogic",
        "ResourceEconomyCatalogLogic",
        "SettlementRewardPolicyLogic",
        "SettlementRewardSupportLogic",
        "ManaStoneGradeUpDropPolicyLogic",
        "CombatDropPresentationLogic",
        "ExplorationCombatDefeatDomainLogic",
        "ExplorationDefeatedMonsterRewardDomainLogic",
        "ExplorationJournalDomainLogic",
        "ExplorationPartyHpDomainLogic",
        "ManualExplorationRunEnvironmentSchemaSupportLogic",
        "BossContributionDomainLogic",
        "ExplorationResourceDeltaDomainLogic",
        "ExplorationRunVersionLogic",
        "ExplorationRunQueryLogic",
        "DungeonExplorationRulesSupportLogic",
        "DungeonExplorationRulesLogic",
        "PersonalityPolicyLogic",
        "PersonalityCatalogLogic",
        "TreasureChestDomainLogic",
        "AutoExplorationPathfindingLogic",
        "AutoExplorationPathIndexDomainLogic",
        "MutationCatalogLogic",
        "AutoExplorationLogic",
        "AutoExplorationRouteTableSupportLogic",
        "AutoExplorationPriorityQueueShadowLogic",
        "AutoExplorationDecisionLogic",
        "AutoTreasureHunterStrategyLogic",
        "AutoExplorationEncounterLogic",
        "AutoExplorationCombatLogic",
        "RivalEncounterPolicyLogic",
        "AutoExplorationTraceLogic",
        "AutoExplorationPartyIdentityLogic",
        "AutoExplorationSimulationLogic",
        "PendingJobSupportLogic",
        "ExplorationTestOverrideLogic",
    )
    selected_methods = {
        "ManualExplorationActivitySupportLogic": {"ValidateRivalPlunderTransfer"},
        # The shared harness cannot compile SupportComputeFarmingStagedReward's
        # current multiline expression boundary.  Load the reachable activity
        # methods here and compile that one method directly from current source below.
        "ManualExplorationActivityDomainLogic": {
            "EnsureActivityToken", "ResolveObstacleGate", "GetObstacleRewardPenaltyBp",
            "CreateFarmingActivity", "SupportCollectFarmingSenseStats",
            "SupportResolveFarmingTrapContext", "SelectFarmingMiniGameKind",
            "ParseMiniGameArgument", "ApplyMiniGameSiteRewards", "SupportApplyFarmingResourceStage",
            "ResolveMiniGameActivity", "BuildTrapDamageScaledOperations",
            "SupportResolveMiniGameTrapFailure", "BuildMiniGameRewardResult",
            "ResolveEventActivity", "ApplyRivalPlunderPlan", "BroadcastWorldNotification",
        },
    }
    for name in classes:
        _reload(case, name, selected_methods.get(name))
    _install_source_method(case,
        "RootDesk/MyDesk/Exploration/Domain/ManualExplorationActivityDomainLogic.mlua",
        "ManualExplorationActivityDomainLogic", "SupportComputeFarmingStagedReward")
    _install_source_derived_survival_method(case)
    _install_localization_host_port(case)
    # Logic:IsServer is supplied by the MSW runtime base class, not authored in
    # PresentationAssetCatalogLogic; the Lua harness has no engine Logic base.
    case.lua.globals()._PresentationAssetCatalogLogic.IsServer = lambda _: True
    case.lua.globals()._GrowthItemCatalogLogic.IsServer = lambda _: True
    case.lua.globals()._MonsterSkillCatalogLogic.IsServer = lambda _: True


def _storage_summary(events: list[dict]) -> dict:
    totals = {"Get": 0, "Set": 0, "Delete": 0, "nativeCalls": len(events)}
    by_phase: dict[str, dict[str, int]] = {}
    checkpoint_sets = checkpoint_deletes = 0
    replay_sets = replay_deletes = 0
    for event in events:
        method = event["method"]
        group = "Delete" if "Delete" in method else "Get" if "Get" in method else "Set"
        if group == "Delete":
            credits = len(event.get("keys", []))
        else:
            credits = sum(max(1, math.ceil(int(size) / 4000)) for size in event.get("values", {}).values())
            if method in ("TransactSetAndWait", "TransactSetByInfoAndWait"):
                credits *= 2
        totals[group] += credits
        phase = by_phase.setdefault(event.get("phase", ""), {"Get": 0, "Set": 0, "Delete": 0, "calls": 0})
        phase[group] += credits
        phase["calls"] += 1
        keys = event.get("keys", []) if group == "Delete" else event.get("values", {}).keys()
        for key in keys:
            if str(key).startswith("exploration-checkpoint:"):
                if group == "Delete":
                    checkpoint_deletes += 1
                elif group == "Set":
                    checkpoint_sets += 1
            if "replay" in str(key).lower():
                if group == "Delete":
                    replay_deletes += 1
                elif group == "Set":
                    replay_sets += 1
    return {
        "totals": totals,
        "byPhase": by_phase,
        "checkpointKeysSet": checkpoint_sets,
        "checkpointKeysDeleted": checkpoint_deletes,
        "replayKeysSet": replay_sets,
        "replayKeysDeleted": replay_deletes,
    }


PHYSICAL_SESSION_KEYS = {
    "battleReplayCheckpoint", "battleReplaySegments", "savedBattleReplayCount",
    "fixedRunCheckpoint", "fixedRunOmissions", "_fixedRunSnapshot",
    "runRecordManifest", "_runRecordSnapshot", "_journalReference",
}


def _logical_session(value: Any, *, _root: bool = True, _path: tuple[str, ...] = ()) -> Any:
    """Remove only root storage metadata; nested same-name fields remain logical data."""
    if isinstance(value, dict):
        normalized = {key: _logical_session(item, _root=False, _path=(*_path, str(key))) for key, item in value.items()
                      if not (_root and key in PHYSICAL_SESSION_KEYS)}
        # CaptureReplay readers treat an absent rows field as an empty sequence;
        # the checkpoint codec is allowed to omit this empty default.
        if {"partyId", "supply", "mobility", "sequence"}.issubset(normalized):
            rows = normalized.get("rows", [])
            normalized["rows"] = [] if rows == {} else rows
        if normalized.get("traceKind") == "AUTO_DECISION":
            for key in ("topCandidates", "selectedComponents"):
                collection = normalized.get(key, [])
                normalized[key] = [] if collection == {} else collection
        if "defeatKind" in normalized and "battleKey" in normalized:
            injury_rows = normalized.get("serverInjuryRows", [])
            normalized["serverInjuryRows"] = [] if injury_rows == {} else injury_rows
        if "winner" in normalized and "endTick" in normalized and "monsterDefeated" in normalized:
            defeated = normalized.get("defeatedMonsterIds", [])
            normalized["defeatedMonsterIds"] = [] if defeated == {} else defeated
        # MasterDataValueLogic.CopyJsonSafe intentionally removes empty optional
        # branches, and monster-drop readers use `party.monsterDropSources or {}`.
        # Normalize only the actual run.parties.<partyId> schema path; a same-name
        # field anywhere else remains ordinary logical data and must compare exactly.
        if len(_path) == 3 and _path[:2] == ("run", "parties"):
            sources = normalized.get("monsterDropSources", [])
            normalized["monsterDropSources"] = [] if sources == {} else sources
            # GetMobilityBonus/ExpireMobility read the optional sequence with
            # `or {}`. CopyJsonSafe drops an expired empty sequence on storage.
            effects = normalized.get("mobilityEffects", [])
            normalized["mobilityEffects"] = [] if effects == {} else effects
        # Event results carry an optional operation-name sequence, not the account
        # receipt map with the same name. CopyJsonSafe omits the empty sequence;
        # DungeonEventLogic.ApplyCanonicalOperation recreates it before appending.
        if (len(_path) == 4 and _path[:3] == ("run", "eventHistory", "rows")
                and "eventId" in normalized and "schemaVersion" in normalized):
            operations = normalized.get("appliedOps", [])
            normalized["appliedOps"] = [] if operations == {} else operations
        return normalized
    if isinstance(value, list):
        return [_logical_session(item, _root=False, _path=(*_path, str(index)))
                for index, item in enumerate(value)]
    return value


def _determinism_projection(value: Any, path: str = "$") -> dict[str, Any]:
    """Collect authored RNG/seed state without copying unrelated session payload."""
    result: dict[str, Any] = {}
    if isinstance(value, dict):
        for key, item in value.items():
            child = f"{path}.{key}"
            lowered = key.lower()
            if "rng" in lowered or lowered == "seed" or lowered.endswith("seed"):
                result[child] = item
            elif isinstance(item, (dict, list)):
                result.update(_determinism_projection(item, child))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            if isinstance(item, (dict, list)):
                result.update(_determinism_projection(item, f"{path}[{index}]"))
    return result


def _first_difference(left: Any, right: Any, path: str = "$") -> str:
    if type(left) is not type(right):
        return f"{path}: type {type(left).__name__}!={type(right).__name__}"
    if isinstance(left, dict):
        if set(left) != set(right):
            missing = sorted(set(left) ^ set(right))
            detail = {key: {'leftPresent': key in left, 'rightPresent': key in right,
                            'left': left.get(key), 'right': right.get(key)} for key in missing}
            return f"{path}: keys {missing}; values {canonical(detail)[:2000]}"
        for key in sorted(left):
            difference = _first_difference(left[key], right[key], f"{path}.{key}")
            if difference:
                return difference
        return ""
    if isinstance(left, list):
        if len(left) != len(right):
            return f"{path}: length {len(left)}!={len(right)}"
        for index, (left_item, right_item) in enumerate(zip(left, right)):
            difference = _first_difference(left_item, right_item, f"{path}[{index}]")
            if difference:
                return difference
        return ""
    return "" if left == right else f"{path}: {left!r}!={right!r}"


def _group_cost(row: dict[str, Any]) -> dict[str, int]:
    return {group: int(row.get(group, 0)) for group in ("Get", "Set", "Delete")}


def _settlement_boundary(job: dict[str, Any], resources_raw: str,
                         logical_session: dict[str, Any]) -> dict[str, Any]:
    logical_job = {key: value for key, value in job.items() if key != "liveCheckpoint"}
    logical_job_raw = canonical(logical_job)
    result_raw = canonical(job.get("result"))
    logical_session_raw = canonical(logical_session)
    return {
        "readyState": job.get("state"),
        "logicalJobSha256": sha_text(logical_job_raw),
        "logicalJobBytes": len(logical_job_raw.encode("utf-8")),
        "resultSha256": sha_text(result_raw),
        "resultBytes": len(result_raw.encode("utf-8")),
        "resourcesSha256": sha_text(resources_raw),
        "resourcesBytes": len(resources_raw.encode("utf-8")),
        "logicalSessionSha256": sha_text(logical_session_raw),
        "logicalSessionBytes": len(logical_session_raw.encode("utf-8")),
    }


def _live_command_budget(max_steps: int, initial: dict, current: dict) -> int:
    """Bound scheduler requests plus exactly the produced, initially unacked replays."""
    if max_steps < 1:
        raise ValueError("AUTO_MAX_STEPS must be positive")
    initial_steps = int(initial.get("steps", 0))
    initial_ack = int(initial.get("acknowledgedBattles", 0))
    replay_count = len(current.get("run", {}).get("autoBattleReplays", []))
    current_ack = int(current.get("acknowledgedBattles", 0))
    if initial_steps < 0 or initial_ack < 0 or not initial_ack <= current_ack <= replay_count:
        raise AssertionError("invalid live command budget checkpoint")
    # An old checkpoint already at the cap needs one terminal Advance request.
    return max(1, max_steps - initial_steps) + replay_count - initial_ack


def _assert_live_ack_progress(before: dict, after: dict) -> None:
    """ACK cannot replenish its own budget or consume a replay more than once."""
    if int(after.get("acknowledgedBattles", 0)) != int(before.get("acknowledgedBattles", 0)) + 1:
        raise AssertionError("authored replay ACK did not advance exactly once")
    if len(after.get("run", {}).get("autoBattleReplays", [])) != len(before.get("run", {}).get("autoBattleReplays", [])):
        raise AssertionError("authored replay ACK changed the generated replay count")


def run_authored_live(dispatch: dict, *, max_commands: int | None = 192,
                      legacy_writer: bool = False, inline_writer: bool = False,
                      include_cold_reconnect: bool = True, source_timing=None,
                      buffered: bool = False, fixed: bool = False) -> dict:
    """Run actual Execute->Advance->SimulateFrozenSnapshotStep until CLAIMABLE."""
    if max_commands is not None and max_commands < 1:
        raise ValueError("max_commands must be positive")
    if legacy_writer and inline_writer:
        raise ValueError("legacy and inline writers are mutually exclusive")
    initial_session = json.loads(dispatch["_checkpointLogical"])
    # The disposable port bootstrap precedes restoring exact durable dispatch records below.
    # Its temporary legacy body cannot follow an as-yet uninstalled physical journal reference.
    initial_session.pop("_journalReference", None)
    # No synthetic combat replay is supplied: any replay must be produced by the
    # authored scheduler/combat path itself.
    case = cycle_probe.prepare_cycle([], initial_session=initial_session,
                                     baseline=legacy_writer, inline=inline_writer,
                                     buffered=buffered, fixed=fixed)
    full_flow.configure_active_run_v5(case, bool(dispatch.get("_activeRunV5Writes", False)))
    full_flow.configure_active_run_packed_8191(case, bool(dispatch.get("_activeRunPacked8191Writes", False)))
    full_flow.configure_storage_formats(case, bool(dispatch.get("_accountPacked8191Writes", True)),
                                        bool(dispatch.get("_recordShapeWrites", True)))
    engine_context = dispatch.get('_engineContext')
    _install_connected_engine_context(case, engine_context)
    _restore_authored_scheduler(case)
    account_bridge = dispatch.get("_preDispatchAccount")
    live_account = None
    if account_bridge is not None:
        live_account = _prepare_account_components(case, account_bridge)
        if live_account["squadId"] != dispatch["squadId"]:
            raise AssertionError("live account active squad changed after dispatch handoff")
    # Account hydration reloads the codec class. Apply the comparison selectors
    # afterwards so the baseline cannot silently inherit the current writer default.
    full_flow.configure_active_run_v5(case, bool(dispatch.get("_activeRunV5Writes", False)))
    full_flow.configure_active_run_packed_8191(case, bool(dispatch.get("_activeRunPacked8191Writes", False)))
    full_flow.configure_storage_formats(case, bool(dispatch.get("_accountPacked8191Writes", True)),
                                        bool(dispatch.get("_recordShapeWrites", True)))
    lua, g = case.lua, case.lua.globals()
    # Storage settings moved out of the application during the storage split.
    # Select the actual owner so a Lua-table assignment cannot create an unused
    # application field and silently leave the candidate writer unchanged.
    checkpoint_storage = g._LiveExplorationCheckpointStorageLogic
    if checkpoint_storage is None:
        checkpoint_storage = g._LiveAutoExplorationApplicationLogic
    checkpoint_storage.InlineSessionWritesEnabled = inline_writer
    if "_inlineSessionBodyLimitBytes" in dispatch:
        checkpoint_storage.InlineSessionBodyLimitBytes = int(dispatch["_inlineSessionBodyLimitBytes"])
    g.authoredPendingInput = dispatch["_pending"]
    g.owner.GetComponent(g.owner, 'script.PlayerSaveCoordinatorComponent').BufferExplorationEnabled = buffered
    checkpoint_storage.FixedSessionWritesEnabled = fixed
    checkpoint_storage.RunRecordWritesEnabled = bool(dispatch.get('_runRecordWrites', True))
    if '_replaySegmentThresholdBytes' in dispatch:
        checkpoint_storage.ReplaySegmentThresholdBytes = int(dispatch['_replaySegmentThresholdBytes'])
    g.authoredResourcesInput = dispatch["_resources"]
    g.authoredJobId = dispatch["jobId"]
    g.authoredSquadId = dispatch["squadId"]
    g.authoredCheckpointRecords = lua.table_from(dispatch["_checkpointRecords"], recursive=True)
    lua.execute(r'''
        cycleRecords={}
        for key,value in pairs(authoredCheckpointRecords) do cycleRecords[key]=value end
        cycleRecords.PendingJobs=authoredPendingInput
        if cycleRecords.PlayerCore==nil then cycleRecords.Resources=authoredResourcesInput end
        local accountLayout=_PersistenceAccountLayoutLogic:Expand(cycleRecords,_PersistenceDomainRegistryLogic:GetStorageKeys())
        assert(accountLayout.ok,accountLayout.code)
        coordinator._T.accountLayout=accountLayout.state
        pending:RestorePayload(authoredPendingInput);pending._T={}
        if resources~=nil and resources.RestorePayload~=nil then resources:RestorePayload(authoredResourcesInput) end
        cycleIo={};cycleArchiveValues={};cyclePhase='AUTHORED_LOAD'

        function authoredJob()
            return pending:CreateWorkingCopy().jobs['AUTO:'..authoredSquadId]
        end
        function authoredSession()
            local current=authoredJob();assert(current~=nil and current.jobId==authoredJobId)
            local loaded=_LiveAutoExplorationApplicationLogic:LoadSession(owner,current)
            assert(loaded.ok,loaded.code);return loaded.value
        end
        -- Observe the current source command result before an outer transaction
        -- rolls the run back. Never replace its validation or returned outcome.
        local sourceAutoCommand=_ManualExplorationCommandDomainLogic.ApplyCommandForAutoSimulation
        _ManualExplorationCommandDomainLogic.ApplyCommandForAutoSimulation=function(self,run,partyId,command,...)
            local result=sourceAutoCommand(self,run,partyId,command,...)
            if not result.ok then
                local actingParty=run.parties[partyId] or {}
                authoredLastCommandFailure={code=result.code,command=command,partyId=partyId,
                    runStopReason=run.stopReason,partyState=actingParty.state,
                    pendingActivity=(actingParty.pendingActivity or {}).kind,
                    nodeId=actingParty.nodeId}
            end
            return result
        end
        function authoredCall(command,battleId,action)
            local current=authoredJob();assert(current~=nil and current.jobId==authoredJobId)
            local beforePending=pending.PayloadJson
            -- Legacy correctness probes keep their historical clock. A timing
            -- driver must explicitly own both clocks before issuing commands;
            -- its source-derived waits must never receive this extra two seconds.
            if authoredSourceTimed ~= true then
                DateTime.UtcNow.Elapsed=DateTime.UtcNow.Elapsed+2000
                _UtilLogic.ElapsedSeconds=(_UtilLogic.ElapsedSeconds or 0)+2
            end
            local result=_LiveAutoExplorationApplicationLogic:Execute(owner,authoredJobId,command,
                _HttpService:JSONEncode({squadId=authoredSquadId,battleId=battleId or ''}),
                current.version,action)
            return result,beforePending,pending.PayloadJson
        end
        function authoredColdReconnect()
            cyclePhase='AUTHORED_COLD_RECONNECT'
            local expected=cycleRecords.PendingJobs
            local code,pages=cycleStorage:BatchGetAndWait({'PendingJobs'})
            assert(code==0)
            local rows=pages:GetCurrentPageDatas()
            assert(#rows==1 and rows[1].Value==expected)
            pending:RestorePayload(rows[1].Value);pending._T={}
            local current=authoredJob()
            assert(current~=nil and current.jobId==authoredJobId)
            local result,beforePending,afterPending=authoredCall('AUTO_LOAD','','authored-cold-reconnect')
            return result,beforePending,afterPending
        end
    ''')

    # Verify exact producer -> next-input continuity before the first authored step.
    if str(g.pending.PayloadJson) != dispatch["_pending"]:
        raise AssertionError("dispatch PendingJobs was not the exact live input")
    loaded_initial = json.loads(str(g._HttpService.JSONEncode(g._HttpService, g.authoredSession())))
    if loaded_initial["jobId"] != dispatch["jobId"] or loaded_initial["run"]["runId"] != dispatch["jobId"]:
        raise AssertionError("live input regenerated dispatch identity")
    if source_timing is not None:
        source_timing.install(case, dispatch, loaded_initial)
        g.authoredSourceTimed = True

    transitions: list[dict] = []
    public_replies: list[dict] = []
    acknowledgements = 0
    product_max_steps = int(g._AutoExplorationPolicyCatalogLogic.GetInteger(
        g._AutoExplorationPolicyCatalogLogic, "AUTO_MAX_STEPS")) if max_commands is None else None
    command_budget = max_commands
    for index in count():
        job_before = json.loads(str(g.pending.PayloadJson))["jobs"][f"AUTO:{dispatch['squadId']}"]
        if job_before["state"] == "CLAIMABLE":
            break
        if job_before["state"] != "RUNNING":
            raise AssertionError(f"unexpected live job state before completion: {job_before['state']}")
        session_before = json.loads(str(g._HttpService.JSONEncode(g._HttpService, g.authoredSession())))
        command_budget = (_live_command_budget(product_max_steps, loaded_initial, session_before)
                          if max_commands is None else max_commands)
        if index >= command_budget:
            break
        pending_index = int(session_before.get("acknowledgedBattles", 0))
        replay_rows = session_before.get("run", {}).get("autoBattleReplays", [])
        if pending_index < len(replay_rows):
            command = "AUTO_ACK_REPLAY"
            battle_id = f"{dispatch['jobId']}:{pending_index + 1}"
            acknowledgements += 1
            action = f"authored-ack-{acknowledgements}"
            lua.globals().cyclePhase = "AUTHORED_ACK"
        else:
            command = "AUTO_STEP"
            battle_id = ""
            action = f"authored-step-{index + 1}"
            lua.globals().cyclePhase = "AUTHORED_STEP"
        if source_timing is not None:
            source_timing.before_command(command, battle_id, session_before, job_before)
        result, input_pending, output_pending = g.authoredCall(command, battle_id, action)
        if source_timing is not None:
            source_timing.after_command(command, battle_id, result, input_pending, output_pending)
        if not result.ok:
            diagnostic = json.loads(str(g._HttpService.JSONEncode(g._HttpService, g.authoredSession())))
            parties = diagnostic.get("run", {}).get("parties", {})
            party_rows = {key: {
                "state": value.get("state"), "nodeId": value.get("nodeId"),
                "supply": value.get("supply"), "hpPercent": value.get("hpPercent"),
                "pendingActivity": (value.get("pendingActivity") or {}).get("kind")
                    if isinstance(value.get("pendingActivity"), dict) else None,
            } for key, value in parties.items() if isinstance(value, dict)}
            raise AssertionError(
                f"authored live command failed index={index + 1} command={command} code={result.code} "
                + canonical({"steps": diagnostic.get("steps"), "runState": diagnostic.get("run", {}).get("state"),
                             "stopReason": diagnostic.get("run", {}).get("stopReason"), "parties": party_rows,
                             "sourceCommandFailure": json.loads(str(g._HttpService.JSONEncode(
                                 g._HttpService, g.authoredLastCommandFailure)))
                                 if g.authoredLastCommandFailure is not None else None})
            )
        public_replies.append(json.loads(str(result.payloadJson)))
        if max_commands is None and command == "AUTO_ACK_REPLAY":
            session_after = json.loads(str(g._HttpService.JSONEncode(g._HttpService, g.authoredSession())))
            _assert_live_ack_progress(session_before, session_after)
        if str(input_pending) != canonical(json.loads(str(input_pending))):
            # Native JSON ordering is part of this harness's produced bytes.  This
            # branch is diagnostic only; byte equality below remains authoritative.
            pass
        after_job = json.loads(str(output_pending))["jobs"][f"AUTO:{dispatch['squadId']}"]
        transitions.append({
            "command": command,
            "inputPendingSha256": sha_text(str(input_pending)),
            "outputPendingSha256": sha_text(str(output_pending)),
            "inputWasPriorOutput": len(transitions) == 0
                and str(input_pending) == dispatch["_pending"]
                or len(transitions) > 0
                and sha_text(str(input_pending)) == transitions[-1]["outputPendingSha256"],
            "versionBefore": job_before["version"],
            "versionAfter": after_job["version"],
            "stateAfter": after_job["state"],
            "battleId": battle_id,
        })
    if job_before["state"] != "CLAIMABLE":
        session = json.loads(str(g._HttpService.JSONEncode(g._HttpService, g.authoredSession())))
        raise AssertionError("authored live path exceeded bounded command cap: " + canonical({
            "maxCommands": command_budget,
            "productMaxSteps": product_max_steps,
            "steps": session.get("steps"),
            "finished": session.get("finished", False),
            "acknowledgedBattles": session.get("acknowledgedBattles", 0),
            "runState": session.get("run", {}).get("state"),
            "elapsedTicks": session.get("run", {}).get("elapsedTicks"),
            "lastDecisions": [{key: row.get(key) for key in (
                "partyId", "command", "argument", "stop", "reason", "targetNodeId")}
                for row in session.get("run", {}).get("decisionTrace", [])[-8:]],
            "parties": {key: {field: row.get(field) for field in (
                "state", "nodeId", "supply", "actionGauge", "pendingActivity", "deferredNodeFunction")}
                for key, row in session.get("run", {}).get("parties", {}).items()
                if isinstance(row, dict)},
        }))

    final_pending = str(g.pending.PayloadJson)
    final_job = json.loads(final_pending)["jobs"][f"AUTO:{dispatch['squadId']}"]
    final_session_raw = str(g._HttpService.JSONEncode(g._HttpService, g.authoredSession()))
    final_session = json.loads(final_session_raw)
    if final_job["jobId"] != dispatch["jobId"] or final_session["jobId"] != dispatch["jobId"]:
        raise AssertionError("authored completion changed job/session identity")
    if final_job["state"] != "CLAIMABLE" or final_session.get("finished") is not True:
        raise AssertionError("authored live path did not reach finished/CLAIMABLE")
    pending_index = int(final_session.get("acknowledgedBattles", 0))
    if pending_index != len(final_session.get("run", {}).get("autoBattleReplays", [])):
        raise AssertionError("authored completion left an unacknowledged replay")

    # Keep the historical explicit subset-cold scenario by default. A caller
    # that performs actual full bootstrap after settlement can opt out rather
    # than adding an artificial mid-run read/cache reset to normal cycle costs.
    if include_cold_reconnect:
        reconnect_result, reconnect_input, reconnect_output = g.authoredColdReconnect()
    else:
        reconnect_input = reconnect_output = final_pending
        reconnect_result = g._LiveAutoExplorationApplicationLogic.Response(
            g._LiveAutoExplorationApplicationLogic, g.owner, g.authoredJob(), g.authoredSession())
    if not reconnect_result.ok:
        raise AssertionError(f"authored cold reconnect failed: {reconnect_result.code}")
    if str(reconnect_input) != final_pending or str(reconnect_output) != final_pending:
        raise AssertionError("AUTO_LOAD mutated persisted PendingJobs during cold reconnect")
    reconnect_reply = json.loads(str(reconnect_result.payloadJson))
    reloaded_session_raw = str(g._HttpService.JSONEncode(g._HttpService, g.authoredSession()))
    reloaded_session = json.loads(reloaded_session_raw)
    reloaded_job = json.loads(str(g.pending.PayloadJson))["jobs"][f"AUTO:{dispatch['squadId']}"]
    if reloaded_job["jobId"] != dispatch["jobId"] or reloaded_job["version"] != final_job["version"]:
        raise AssertionError("cold reconnect changed job identity/version")
    before_reconnect_logical = _logical_session(final_session)
    after_reconnect_logical = _logical_session(reloaded_session)
    if canonical(after_reconnect_logical) != canonical(before_reconnect_logical):
        raise AssertionError("cold reconnect changed logical session: "
                             + _first_difference(before_reconnect_logical, after_reconnect_logical))
    events = json.loads(str(g._HttpService.JSONEncode(g._HttpService, g.cycleIo)))
    logical_session = _logical_session(reloaded_session)
    determinism = _determinism_projection(logical_session)
    resources_raw = full_flow.CodecMeter().expand_physical(dict(g.cycleRecords.items()))['Resources']
    settlement_boundary = _settlement_boundary(reloaded_job, resources_raw, logical_session)
    domain_copies = None
    actual_domain_payloads = None
    if account_bridge is not None:
        settlement_domain_names = {
            "PlayerCore": "script.PlayerCoreDataComponent",
            "Characters": "script.CharacterDataComponent",
            "Resources": "script.PlayerResourceComponent",
            "Inventory": "script.PlayerInventoryComponent",
            "PendingJobs": "script.PendingJobComponent",
            "RunHistory": "script.RunHistoryComponent",
            "GameplayFactOutbox": "script.PlayerGameplayFactOutboxComponent",
        }
        actual_domain_payloads = {}
        for descriptor in case.descriptors:
            domain = descriptor["key"]
            component_name = descriptor["componentType"]
            component = g.owner.GetComponent(g.owner, component_name)
            if component is None or component.PayloadJson is None:
                raise AssertionError("full-account domain missing at completion: " + domain)
            actual_domain_payloads[domain] = str(component.PayloadJson)
        if set(actual_domain_payloads) != set(account_bridge["logical"]):
            raise AssertionError("full-account completion domain set diverged")
        domain_copies = {}
        for domain in settlement_domain_names:
            domain_copies[domain] = actual_domain_payloads[domain]
        if domain_copies["PendingJobs"] != str(g.pending.PayloadJson):
            raise AssertionError("full-account completion PendingJobs copy diverged")
        if domain_copies["Resources"] != resources_raw:
            raise AssertionError("full-account completion Resources copy diverged")
        changed_domains = sorted(domain for domain in actual_domain_payloads
                                 if actual_domain_payloads[domain] != account_bridge["logical"][domain])
        if any(domain not in {"PendingJobs", "Resources"} for domain in changed_domains):
            raise AssertionError("auto exploration mutated unrelated account domains: " + canonical(changed_domains))
    writer_mode = "legacy-cumulative" if legacy_writer else "current-inline" if inline_writer else "current-external"
    if live_account is not None:
        port_rows = [
            "mlua_test_harness JSON encode/decode",
            "deterministic DateTime.UtcNow/_UtilLogic clock",
            "in-memory DataStorage BatchGet/BatchSet/TransactSet/BatchDelete",
            "actual authored 13-domain components hydrated from the shared connected-account producer",
            "actual current DungeonCatalogData layout frozen by the authored dispatch path",
            "current CSV delivery through host DataService",
            "LocalizationService backed by current checked-in Locale*Data CSV rows",
            "SharedEndgameStorage query/publish remains the explicit native-service host port",
            ("cold reconnect is an in-memory persisted PendingJobs read/cache discard/AUTO_LOAD, not native login bootstrap"
             if include_cold_reconnect else "subset cold reconnect not executed; caller owns full bootstrap boundary"),
        ]
    else:
        port_rows = [
            "mlua_test_harness JSON encode/decode",
            "deterministic DateTime.UtcNow/_UtilLogic clock",
            "in-memory DataStorage BatchGet/BatchSet/TransactSet/BatchDelete",
            "fixture owner/entity component lookup",
            "existing authored five-node frozen catalog input",
            "current CSV delivery through host DataService",
            "current DungeonEncounterData fills only semantic fields absent from the older five-node fixture during layout generation, before its frozen snapshot is persisted",
            "GetSurvivalAdjustment executes from the current authored source through a probe-local multiline compound-assignment lowering compatibility path",
            "non-PendingJobs aggregate domain collection inherited from credit_exploration_cycle_probe",
            "cold reconnect is an in-memory persisted PendingJobs read/cache discard/AUTO_LOAD, not full account bootstrap",
        ]
    _capture_connected_engine_context(case, engine_context)
    return {
        "scope": ("exact connected dispatch -> actual LiveAuto Execute/Advance/SimulateFrozenSnapshotStep -> actual replay ACK -> finished/CLAIMABLE"
                  + (" -> persisted PendingJobs cold reconnect" if include_cold_reconnect else " (without subset cold reconnect)")),
        "_engineContext": engine_context,
        "writerMode": writer_mode,
        "jobId": dispatch["jobId"],
        "squadId": dispatch["squadId"],
        "handoff": {
            "dispatchPendingSha256": sha_text(dispatch["_pending"]),
            "initialSessionSha256": sha_text(dispatch["_checkpointLogical"]),
            "firstCommandConsumedExactDispatchPending": bool(transitions and transitions[0]["inputWasPriorOutput"]),
            "allCommandInputsMatchPriorOutputs": all(row["inputWasPriorOutput"] for row in transitions),
        },
        "commands": {
            "count": len(transitions),
            "commandBudget": command_budget,
            "budgetSource": "AUTO_MAX_STEPS+produced-replay-ACKs" if max_commands is None else "explicit",
            "ackCount": acknowledgements,
            "steps": final_session.get("steps", 0),
            "battleReplayCount": len(final_session.get("run", {}).get("autoBattleReplays", [])),
            "transitions": transitions,
            "publicRepliesSha256": sha_text(canonical(public_replies)),
        },
        "coldReconnect": {
            "executed": True,
            "persistedPendingRead": True,
            "cacheDiscarded": True,
            "pendingUnchanged": str(reconnect_output) == final_pending,
            "jobIdSame": reloaded_job["jobId"] == dispatch["jobId"],
            "versionSame": reloaded_job["version"] == final_job["version"],
            "logicalSessionSame": canonical(_logical_session(reloaded_session)) == canonical(_logical_session(final_session)),
            "publicReplySha256": sha_text(canonical(reconnect_reply)),
            "nextAction": {
                "state": reloaded_job["state"],
                "autoFinished": bool(reconnect_reply.get("run", {}).get("autoFinished",
                    reconnect_reply.get("autoFinished", False))),
                "pendingBattleId": reconnect_reply.get("run", {}).get("pendingBattleId", ""),
            },
        } if include_cold_reconnect else {"executed": False},
        "final": {
            "state": final_job["state"],
            "version": final_job["version"],
            "finished": final_session.get("finished") is True,
            "runState": final_session.get("run", {}).get("state"),
            "PendingJobsSha256": sha_text(final_pending),
            "sessionSha256": sha_text(canonical(reloaded_session)),
            "logicalSessionSha256": sha_text(canonical(logical_session)),
            "determinismSha256": sha_text(canonical(determinism)),
            "determinismFieldCount": len(determinism),
            "resultSha256": settlement_boundary["resultSha256"],
        },
        "settlementBoundary": settlement_boundary,
        "storage": _storage_summary(events),
        "_storageEvents": events,
        "sourceTiming": source_timing.report() if source_timing is not None else None,
        "ports": port_rows,
        "accountBridge": ({
            "fullComponentsHydratedBeforeLive": True,
            "activeSquadId": live_account["squadId"],
            "profile": live_account["profile"],
            "memberIds": live_account["memberIds"],
            "completionDomainCount": len(actual_domain_payloads or {}),
            "settlementDomainCount": len(domain_copies or {}),
            "changedDomains": changed_domains,
        } if live_account is not None else {
            "fullComponentsHydratedBeforeLive": False,
            "completionDomainCount": 0,
            "settlementDomainCount": 0,
            "changedDomains": [],
        }),
        "operationalPassClaimed": False,
        "nativeLoadExecuted": False,
        "_pending": str(g.pending.PayloadJson),
        "_resources": resources_raw,
        "_session": reloaded_session_raw,
        "_job": reloaded_job,
        "_result": reloaded_job.get("result"),
        "_characters": None if domain_copies is None else domain_copies["Characters"],
        "_settlementDomains": domain_copies,
        "_actualDomainPayloads": actual_domain_payloads,
        "_case": case,
        "_logicalSession": logical_session,
        "_determinism": determinism,
        "_publicReplies": public_replies,
        "_reconnectReply": reconnect_reply,
        "_checkpointRecords": {str(k): str(v) for k, v in g.cycleRecords.items()
                               if str(k).startswith("exploration-checkpoint:")},
    }


def run_authored_takeover(dispatch: dict, *, max_commands: int = 192) -> dict:
    """Run current CSV-backed auto play until a real battle, then hand it to manual play.

    The takeover request is issued while the authored battle replay is pending. The
    actual replay ACK then crosses LiveAutoExplorationApplicationLogic.TakeOver, so
    PendingJobs, ActiveRun and Characters are committed by the product UoW. No job,
    replay, reward, RNG or manual run state is synthesized by this probe.
    """
    if max_commands < 1:
        raise ValueError("max_commands must be positive")
    account_bridge = dispatch.get("_preDispatchAccount")
    if account_bridge is None:
        raise ValueError("actual takeover requires the exact full-account dispatch corpus")

    initial_session = json.loads(dispatch["_checkpointLogical"])
    case = cycle_probe.prepare_cycle([], initial_session=initial_session, baseline=False, inline=False)
    full_flow.configure_active_run_v5(case, bool(dispatch.get("_activeRunV5Writes", False)))
    full_flow.configure_active_run_packed_8191(case, bool(dispatch.get("_activeRunPacked8191Writes", False)))
    full_flow.configure_storage_formats(case, bool(dispatch.get("_accountPacked8191Writes", True)),
                                        bool(dispatch.get("_recordShapeWrites", True)))
    engine_context = dispatch.get("_engineContext")
    _install_connected_engine_context(case, engine_context)
    _restore_authored_scheduler(case)
    live_account = _prepare_account_components(case, account_bridge)
    if live_account["squadId"] != dispatch["squadId"]:
        raise AssertionError("takeover account active squad changed after dispatch handoff")
    full_flow.configure_active_run_v5(case, bool(dispatch.get("_activeRunV5Writes", False)))
    full_flow.configure_active_run_packed_8191(case, bool(dispatch.get("_activeRunPacked8191Writes", False)))
    full_flow.configure_storage_formats(case, bool(dispatch.get("_accountPacked8191Writes", True)),
                                        bool(dispatch.get("_recordShapeWrites", True)))

    lua, g = case.lua, case.lua.globals()
    g.authoredPendingInput = dispatch["_pending"]
    g.authoredResourcesInput = dispatch["_resources"]
    g.authoredJobId = dispatch["jobId"]
    g.authoredSquadId = dispatch["squadId"]
    g.authoredCheckpointRecords = lua.table_from(dispatch["_checkpointRecords"], recursive=True)
    lua.execute(r'''
        cycleRecords={}
        for key,value in pairs(authoredCheckpointRecords) do cycleRecords[key]=value end
        cycleRecords.PendingJobs=authoredPendingInput
        cycleRecords.Resources=authoredResourcesInput
        pending:RestorePayload(authoredPendingInput);pending._T={}
        if resources~=nil and resources.RestorePayload~=nil then resources:RestorePayload(authoredResourcesInput) end
        cycleIo={};cycleArchiveValues={};cyclePhase='AUTHORED_TAKEOVER_LOAD'

        function takeoverJob()
            return pending:CreateWorkingCopy().jobs['AUTO:'..authoredSquadId]
        end
        function takeoverSession()
            local current=takeoverJob();assert(current~=nil and current.jobId==authoredJobId)
            local loaded=_LiveAutoExplorationApplicationLogic:LoadSession(owner,current)
            assert(loaded.ok,loaded.code);return loaded.value
        end
        function takeoverCall(command,battleId,action)
            local current=takeoverJob();assert(current~=nil and current.jobId==authoredJobId)
            DateTime.UtcNow.Elapsed=DateTime.UtcNow.Elapsed+2000
            _UtilLogic.ElapsedSeconds=(_UtilLogic.ElapsedSeconds or 0)+2
            return _LiveAutoExplorationApplicationLogic:Execute(owner,authoredJobId,command,
                _HttpService:JSONEncode({squadId=authoredSquadId,battleId=battleId or ''}),
                current.version,action)
        end
    ''')
    if str(g.pending.PayloadJson) != dispatch["_pending"]:
        raise AssertionError("takeover did not consume exact dispatch PendingJobs")

    transitions: list[dict[str, Any]] = []
    pending_battle_id = ""
    takeover_request = None
    handoff_result = None
    for index in range(max_commands):
        job = json.loads(str(g.pending.PayloadJson))["jobs"].get(f"AUTO:{dispatch['squadId']}")
        if not isinstance(job, dict) or job.get("jobId") != dispatch["jobId"]:
            raise AssertionError("takeover auto job disappeared before handoff")
        session = json.loads(str(g._HttpService.JSONEncode(g._HttpService, g.takeoverSession())))
        acknowledged = int(session.get("acknowledgedBattles", 0))
        replay_rows = session.get("run", {}).get("autoBattleReplays", [])
        if acknowledged < len(replay_rows):
            pending_battle_id = str(job.get("pendingBattleId", ""))
            if pending_battle_id == "":
                raise AssertionError("authored pending battle did not expose its persisted battle id")
            g.cyclePhase = "AUTHORED_TAKEOVER_REQUEST"
            takeover_request = g.takeoverCall("AUTO_TAKEOVER", "", "authored-takeover-request")
            if not takeover_request.ok:
                raise AssertionError("actual takeover request failed: " + str(takeover_request.code))
            requested_job = json.loads(str(g.pending.PayloadJson))["jobs"][f"AUTO:{dispatch['squadId']}"]
            if requested_job.get("takeoverRequested") is not True:
                raise AssertionError("actual takeover request was not persisted while replay awaited ACK")
            run_state = g.owner.GetComponent(g.owner, "script.PlayerRunStateComponent")
            before_handoff = json.loads(str(run_state.PayloadJson))
            if before_handoff.get("state") not in {"NONE", "CLAIMED"}:
                raise AssertionError("takeover request transferred the run before replay ACK")

            g.cyclePhase = "AUTHORED_TAKEOVER_ACK_HANDOFF"
            handoff_result = g.takeoverCall(
                "AUTO_ACK_REPLAY", pending_battle_id, "authored-takeover-ack")
            if not handoff_result.ok:
                raise AssertionError("takeover replay ACK/handoff failed: " + str(handoff_result.code))
            transitions.append({"command": "AUTO_TAKEOVER", "battlePending": True})
            transitions.append({"command": "AUTO_ACK_REPLAY", "battleIdSha256": sha_text(pending_battle_id)})
            break

        if session.get("finished") is True or job.get("state") == "CLAIMABLE":
            raise AssertionError("current CSV auto run finished before producing a battle for takeover")
        g.cyclePhase = "AUTHORED_TAKEOVER_STEP"
        step = g.takeoverCall("AUTO_STEP", "", f"authored-takeover-step-{index + 1}")
        if not step.ok:
            raise AssertionError("authored takeover pre-battle step failed: " + str(step.code))
        transitions.append({"command": "AUTO_STEP", "battlePending": False})
    else:
        raise AssertionError("authored takeover did not reach a generated battle within command cap")

    if takeover_request is None or handoff_result is None:
        raise AssertionError("authored takeover did not execute request and ACK handoff")
    pending_data = json.loads(str(g.pending.PayloadJson))
    if f"AUTO:{dispatch['squadId']}" in pending_data.get("jobs", {}):
        raise AssertionError("actual takeover left the auto job active")
    run_state = g.owner.GetComponent(g.owner, "script.PlayerRunStateComponent")
    active_raw = str(run_state.PayloadJson)
    active = json.loads(active_raw)
    run = active.get("run") or {}
    manual = run.get("manual") or {}
    if run.get("runId") != dispatch["jobId"] or run.get("transferredFromAuto") is not True:
        raise AssertionError("actual takeover did not preserve the server-generated auto run identity")
    if manual.get("autoMode") is not False or manual.get("liveAuto") is not False:
        raise AssertionError("actual takeover did not enter manual mode")
    if run.get("autoBattleReplays") is not None:
        raise AssertionError("actual takeover retained the auto replay list in manual run state")

    characters_raw = str(g.owner.GetComponent(g.owner, "script.CharacterDataComponent").PayloadJson)
    characters = json.loads(characters_raw)
    member_ids = list(dispatch.get("memberIds") or live_account["memberIds"])
    character_rows = characters.get("characters", [])
    if not isinstance(character_rows, list):
        raise AssertionError("takeover Characters.characters is not the authored row sequence")
    by_character_id = {str(row.get("characterId", "")): row for row in character_rows
                       if isinstance(row, dict) and row.get("characterId")}
    locks = {member_id: (by_character_id.get(member_id) or {}).get("runLockId", "")
             for member_id in member_ids}
    if not member_ids or any(value != dispatch["jobId"] for value in locks.values()):
        raise AssertionError("actual takeover character locks do not bind the transferred run")

    actual_domains: dict[str, str] = {}
    for descriptor in case.descriptors:
        domain = descriptor["key"]
        component = g.owner.GetComponent(g.owner, descriptor["componentType"])
        if component is None or component.PayloadJson is None:
            raise AssertionError("takeover full-account domain missing: " + domain)
        actual_domains[domain] = str(component.PayloadJson)
    if len(actual_domains) != 13 or set(actual_domains) != set(account_bridge["logical"]):
        raise AssertionError("takeover full-account domain set diverged")
    changed_domains = sorted(domain for domain, raw in actual_domains.items()
                             if raw != account_bridge["logical"][domain])
    allowed = {"PendingJobs", "ActiveRun", "Characters", "Resources"}
    if any(domain not in allowed for domain in changed_domains):
        raise AssertionError("takeover mutated unrelated account domains: " + canonical(changed_domains))

    events = json.loads(str(g._HttpService.JSONEncode(g._HttpService, g.cycleIo)))
    storage = _storage_summary(events)
    handoff_events = [row for row in events if row.get("phase") == "AUTHORED_TAKEOVER_ACK_HANDOFF"]
    if not handoff_events:
        raise AssertionError("takeover handoff produced no persisted storage work")
    _capture_connected_engine_context(case, engine_context)
    return {
        "scope": "exact connected dispatch -> current CSV authored AUTO_STEP -> generated battle -> AUTO_TAKEOVER -> actual replay ACK -> product TakeOver UoW",
        "jobId": dispatch["jobId"], "squadId": dispatch["squadId"],
        "generatedBattleObserved": True,
        "pendingBattleIdSha256": sha_text(pending_battle_id),
        "commandsBeforeHandoff": len(transitions),
        "transitions": transitions,
        "takeoverRequestedWhileBattlePending": True,
        "sameRunIdentity": run.get("runId") == dispatch["jobId"],
        "transferredFromAuto": run.get("transferredFromAuto") is True,
        "manualAutoMode": manual.get("autoMode"),
        "manualLiveAuto": manual.get("liveAuto"),
        "autoJobRemoved": True,
        "allMemberLocksBoundToSameRun": all(value == dispatch["jobId"] for value in locks.values()),
        "memberCount": len(member_ids),
        "changedDomains": changed_domains,
        "domainCount": len(actual_domains),
        "storage": storage,
        "knownReferenceDeletesObserved": storage["checkpointKeysDeleted"] > 0 or storage["replayKeysDeleted"] > 0,
        "operationalPassClaimed": False,
        "nativeLoadExecuted": False,
        "_case": case,
        "_actualDomainPayloads": actual_domains,
        "_activeRun": active_raw,
        "_records": {str(k): str(v) for k, v in g.cycleRecords.items()},
        "_engineContext": engine_context,
    }


def run_full_account_bridge(*, strategy: str = "BOSS", max_commands: int = 192,
                            profile: str = "host-connected-account") -> dict:
    """Run one actual 13-domain account through current external and inline writers."""
    corpus = _generate_bridge_account_corpus(profile)
    codec = full_flow.CodecMeter()
    dispatch = _measure_connected_dispatch(codec, "{}", strategy, corpus,
        ephemeral_writer=_default_ephemeral_writer_input())
    external = run_authored_live(dispatch, max_commands=max_commands)
    inline = run_authored_live(dispatch, max_commands=max_commands, inline_writer=True)
    equality = {
        "jobId": external["jobId"] == inline["jobId"] == dispatch["jobId"],
        "squadId": external["squadId"] == inline["squadId"] == dispatch["squadId"],
        "commandCount": external["commands"]["count"] == inline["commands"]["count"],
        "ackCount": external["commands"]["ackCount"] == inline["commands"]["ackCount"],
        "battleReplayCount": external["commands"]["battleReplayCount"] == inline["commands"]["battleReplayCount"],
        "publicDtos": external["commands"]["publicRepliesSha256"] == inline["commands"]["publicRepliesSha256"],
        "logicalSession": external["final"]["logicalSessionSha256"] == inline["final"]["logicalSessionSha256"],
        "rngAndSeedState": external["final"]["determinismSha256"] == inline["final"]["determinismSha256"],
        "coldReconnectDto": external["coldReconnect"]["publicReplySha256"] == inline["coldReconnect"]["publicReplySha256"],
        "nextAction": external["coldReconnect"]["nextAction"] == inline["coldReconnect"]["nextAction"],
        "settlementBoundary": external["settlementBoundary"] == inline["settlementBoundary"],
        "result": external["_result"] == inline["_result"],
    }
    if not all(equality.values()):
        raise AssertionError("full-account external/inline behavior diverged: "
                             + canonical({key: value for key, value in equality.items() if not value}))
    for domain in inline["_actualDomainPayloads"]:
        if domain == "PendingJobs":
            continue
        if inline["_actualDomainPayloads"][domain] != external["_actualDomainPayloads"][domain]:
            raise AssertionError("full-account external/inline domain diverged: " + domain)
    if inline["storage"]["totals"]["Set"] > external["storage"]["totals"]["Set"]:
        raise AssertionError("current inline writer increased Set credits on full account")
    if inline["storage"]["totals"]["Delete"] > external["storage"]["totals"]["Delete"]:
        raise AssertionError("current inline writer increased Delete credits on full account")
    restored = [{"fixtureStub": name, "currentSource": path}
                for name, path in sorted(RESTORED_FIXTURE_STUBS.items())]
    return {
        "scope": "actual authored 13-domain account -> actual squad/character dispatch -> current authored live scheduler -> CLAIMABLE -> cold reconnect; current external vs inline writer comparison",
        "strategy": strategy,
        "dispatch": {key: value for key, value in dispatch.items() if not key.startswith("_")},
        "external": {key: value for key, value in external.items() if not key.startswith("_")},
        "inline": {key: value for key, value in inline.items() if not key.startswith("_")},
        "equalBehavior": equality,
        "costAccounting": {
            "commonDispatch": _group_cost(dispatch["cost"]),
            "externalLiveThroughColdReconnect": _group_cost(external["storage"]["totals"]),
            "inlineLiveThroughColdReconnect": _group_cost(inline["storage"]["totals"]),
            "rule": "External and inline live costs are alternatives over the same authored account and dispatch and must not be summed together.",
        },
        "handoff": {
            "jobId": inline["jobId"],
            "squadId": inline["squadId"],
            "state": inline["final"]["state"],
            "domainCount": len(inline["_actualDomainPayloads"]),
            "settlementDomainCount": len(inline["_settlementDomains"]),
            "logicalSessionSha256": inline["final"]["logicalSessionSha256"],
            "resultSha256": inline["final"]["resultSha256"],
            "actualDomainSha256": {domain: sha_text(raw)
                                    for domain, raw in sorted(inline["_actualDomainPayloads"].items())},
            "settlementDomains": sorted(inline["_settlementDomains"]),
            "optionalObjectiveDomains": ["QuestProgress", "AchievementProgress"],
            "privateInterface": ["_actualDomainPayloads", "_settlementDomains", "_job",
                                 "_session", "_result", "_case"],
        },
        "restoredFixtureStubs": restored,
        "remainingExplicitPorts": [
            "SharedEndgameStorage query/publish/save native shared-storage service",
            "DataStorage checkpoint and owner aggregate I/O are in-memory host ports",
            "LocalizationService is backed by current checked-in Locale*Data CSV rows",
            "DateTime/_UtilLogic clock is deterministic host time",
        ],
        "operationalPassClaimed": False,
        "nativeLoadExecuted": False,
        "_dispatch": dispatch,
        "_external": external,
        "_inline": inline,
        "_actualDomainPayloads": inline["_actualDomainPayloads"],
        "_settlementDomains": inline["_settlementDomains"],
        "_job": inline["_job"],
        "_session": inline["_session"],
        "_result": inline["_result"],
        "_case": inline["_case"],
    }


def run_probe(*, max_commands: int = 192) -> dict:
    hashes = producer_hashes()
    codec = full_flow.CodecMeter()
    dispatch = _measure_connected_dispatch(codec, "{}", "FAST",
        ephemeral_writer=_default_ephemeral_writer_input())
    legacy = run_authored_live(dispatch, max_commands=max_commands, legacy_writer=True)
    inline = run_authored_live(dispatch, max_commands=max_commands, inline_writer=True)
    equality_fields = {
        "jobId": legacy["jobId"] == inline["jobId"] == dispatch["jobId"],
        "squadId": legacy["squadId"] == inline["squadId"] == dispatch["squadId"],
        "commandCount": legacy["commands"]["count"] == inline["commands"]["count"],
        "ackCount": legacy["commands"]["ackCount"] == inline["commands"]["ackCount"],
        "battleReplayCount": legacy["commands"]["battleReplayCount"] == inline["commands"]["battleReplayCount"],
        "publicDtos": legacy["commands"]["publicRepliesSha256"] == inline["commands"]["publicRepliesSha256"],
        "logicalSession": legacy["final"]["logicalSessionSha256"] == inline["final"]["logicalSessionSha256"],
        "rngAndSeedState": legacy["final"]["determinismSha256"] == inline["final"]["determinismSha256"],
        "coldReconnectDto": legacy["coldReconnect"]["publicReplySha256"] == inline["coldReconnect"]["publicReplySha256"],
        "nextAction": legacy["coldReconnect"]["nextAction"] == inline["coldReconnect"]["nextAction"],
        "settlementBoundary": legacy["settlementBoundary"] == inline["settlementBoundary"],
    }
    if not all(equality_fields.values()):
        raise AssertionError("legacy/inline authored behavior diverged: "
                             + canonical({key: value for key, value in equality_fields.items() if not value}))
    if inline["storage"]["totals"]["Set"] > legacy["storage"]["totals"]["Set"]:
        raise AssertionError("current inline writer increased Set credits on the authored flow")
    if inline["storage"]["totals"]["Delete"] > legacy["storage"]["totals"]["Delete"]:
        raise AssertionError("current inline writer increased Delete credits on the authored flow")
    after_hashes = producer_hashes()
    changed = sorted(name for name in hashes.keys() | after_hashes.keys()
                     if hashes.get(name) != after_hashes.get(name))
    report = {
        "scope": __doc__,
        "dispatch": {key: value for key, value in dispatch.items() if not key.startswith("_")},
        # Keep the historical public key on the current candidate so the original
        # regression assertions remain valid while the paired comparison is added.
        "live": {key: value for key, value in inline.items() if not key.startswith("_")},
        "comparison": {
            "sameStartingSnapshot": {
                "PendingJobsSha256": sha_text(dispatch["_pending"]),
                "ResourcesSha256": sha_text(dispatch["_resources"]),
                "checkpointLogicalSha256": sha_text(dispatch["_checkpointLogical"]),
                "exactSamePrivateInputsReused": True,
            },
            "legacy": {key: value for key, value in legacy.items() if not key.startswith("_")},
            "inline": {key: value for key, value in inline.items() if not key.startswith("_")},
            "equalBehavior": equality_fields,
            "costAccounting": {
                "commonDispatch": _group_cost(dispatch["cost"]),
                "legacyLiveThroughColdReconnect": _group_cost(legacy["storage"]["totals"]),
                "inlineLiveThroughColdReconnect": _group_cost(inline["storage"]["totals"]),
                "rule": "Common dispatch is one shared starting cost. Legacy and inline live costs are alternatives over the same authored actions and must not be summed together.",
            },
            "settlementAdapterCoverage": {
                "claimableJobAndResultPreserved": True,
                "resourcesPreserved": True,
                "sessionPreserved": True,
                "matchingCharactersBlobAvailable": False,
                "note": "The inherited live-cycle fixture owns only its explicit synthetic Characters lock payload; no matching durable character roster is claimed or exported as settlement evidence.",
            },
        },
        "producerManifestKind": PRODUCER_MANIFEST_KIND,
        "producerManifestScope": "All RootDesk mLua/CSV and tools/msw Python sources; conservative transitive-input superset, including added/deleted files.",
        "sourceHashes": hashes,
        "changedInputsDuringRun": changed,
        "fullFlowComplete": False,
        "excludedCosts": [
            "full account bootstrap/default creation and native session ownership/recovery",
            "shared rival storage/public snapshot publication outside the inherited dispatch ports",
            "real CLAIMABLE settlement reward generation, RunHistory, character-career writes and outbox/settlement ACK",
            "terminal checkpoint cleanup after settlement, failed candidate/orphan discovery, native retry/page/network/render latency",
        ],
        "operationalPassClaimed": False,
        "nativeLoadExecuted": False,
        "_dispatch": dispatch,
        "_legacy": legacy,
        "_inline": inline,
    }
    if changed:
        raise AssertionError("producer inputs changed during authored comparison: " + canonical(changed))
    return report


def _public_report(report: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in report.items() if not key.startswith("_")}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-commands", type=int, default=192)
    args = parser.parse_args()
    print(json.dumps(_public_report(run_probe(max_commands=args.max_commands)),
                     ensure_ascii=True, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
