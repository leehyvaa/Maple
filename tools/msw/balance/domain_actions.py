"""Offline adapters to existing application transactions; no live services.

Only INITIAL_PROFILE and an explicitly configured ENERGY_EXCHANGE are scenario
inputs. They are identified as such, never presented as production game features.
All equipment, skill, lifecycle and shop mutations use authored application code.
"""
from __future__ import annotations

import json
from typing import Any

APPLICATIONS = {
    "EQUIP_ITEM": ("SkillEquipmentApplicationLogic", "EquipItem"),
    "SWAP_EQUIPMENT": ("SkillEquipmentApplicationLogic", "SwapEquipment"),
    "UNEQUIP_ITEM": ("SkillEquipmentApplicationLogic", "UnequipItem"),
    "USE_SKILL_STONE": ("SkillEquipmentApplicationLogic", "UseSkillStone"),
    "EXCHANGE_SKILL_FRAGMENTS": ("SkillEquipmentApplicationLogic", "ExchangeSkillFragments"),
    "USE_MASTERY_STONES": ("SkillEquipmentApplicationLogic", "UseMasteryStones"),
    "PREPARE_CHAOS_ENGRAVING": ("SkillEquipmentApplicationLogic", "PrepareChaosEngraving"),
    "RESOLVE_CHAOS_ENGRAVING": ("SkillEquipmentApplicationLogic", "ResolveChaosEngraving"),
    "TARGETED_ENGRAVING": ("SkillEquipmentApplicationLogic", "ApplyTargetedEngraving"),
    "REFINE_ENGRAVING": ("SkillEquipmentApplicationLogic", "ApplyEngravingRefine"),
    "INHERIT_ENGRAVING": ("EngravingInheritanceLogic", "Transfer"),
    "DISMANTLE_EQUIPMENT": ("SkillEquipmentApplicationLogic", "DismantleEquipment"),
    "START_PROMOTION": ("FacilityJobApplicationLogic", "StartLifecycleJob"),
    "START_SCOUT": ("FacilityJobApplicationLogic", "StartLifecycleJob"),
    "START_HEAL": ("FacilityJobApplicationLogic", "StartLifecycleJob"),
    "GET_LIFECYCLE": ("FacilityJobApplicationLogic", "GetLifecycle"),
    "CLAIM_LIFECYCLE_JOB": ("FacilityJobApplicationLogic", "ClaimLifecycleJob"),
    "INSTANT_HEAL": ("FacilityJobApplicationLogic", "InstantCompleteClinicJob"),
    "CANCEL_LIFECYCLE_JOB": ("FacilityJobApplicationLogic", "CancelLifecycleJob"),
    "PURCHASE_SHOP": ("CommerceApplicationLogic", "PurchaseShopProduct"),
    "GET_LEAGUE": ("LeagueApplicationLogic", "GetSnapshot"),
    "BEGIN_LEAGUE_MATCH": ("LeagueApplicationLogic", "BeginMatch"),
    "RECHARGE_LEAGUE_TICKET": ("LeagueApplicationLogic", "RechargeTicket"),
    "ACK_LEAGUE_SETTLEMENT": ("LeagueApplicationLogic", "AcknowledgeSettlement"),
    "CLAIM_ALL_OBJECTIVES": ("ObjectiveProgressLogic", "ClaimAll"),
    "CLAIM_OBJECTIVE_CHOICE": ("ObjectiveProgressLogic", "ClaimChoice"),
}


def _component(owner, name):
    result = owner.GetComponent(owner, "script." + name)
    if result is None:
        raise RuntimeError(f"Action component not loaded: {name}")
    return result


def _load(case, name):
    target = case.lua.globals()["_" + name]
    if target is None:
        target = case.h.load_class(name)
        case.lua.globals()["_" + name] = target
    return target


def _plain(case, value):
    g = case.lua.globals()
    return json.loads(str(g._HttpService.JSONEncode(g._HttpService, value)))


def _lua(case, value):
    g = case.lua.globals()
    return g._HttpService.JSONDecode(g._HttpService, json.dumps(value, ensure_ascii=False, allow_nan=False))


def _version(owner):
    inventory = _component(owner, "PlayerInventoryComponent")
    return int(inventory.GetData(inventory)["dataVersion"])


def _arguments(kind, p, owner, version, operation_id, case):
    char = str(p.get("character_id", ""))
    item = str(p.get("item_instance_id", ""))
    slot = int(p.get("socket_index", 1))
    if kind in {"EQUIP_ITEM", "SWAP_EQUIPMENT"}:
        return [owner, char, item, version, operation_id]
    if kind == "UNEQUIP_ITEM":
        return [owner, char, str(p["slot"]), version, operation_id]
    if kind == "USE_SKILL_STONE":
        return [owner, char, str(p["skill_id"]), str(p.get("replace_slot", "")), version, operation_id]
    if kind == "EXCHANGE_SKILL_FRAGMENTS":
        return [owner, char, str(p["grade"]), str(p["skill_id"]), version, operation_id]
    if kind == "USE_MASTERY_STONES":
        return [owner, char, _lua(case, p["spends"]), version, operation_id]
    if kind == "PREPARE_CHAOS_ENGRAVING":
        return [owner, item, slot, version, operation_id]
    if kind == "RESOLVE_CHAOS_ENGRAVING":
        return [owner, str(p["token"]), str(p["choice"]), version, operation_id]
    if kind == "TARGETED_ENGRAVING":
        return [owner, item, slot, str(p["scroll_item_id"]), version, operation_id]
    if kind == "REFINE_ENGRAVING":
        return [owner, item, slot, p.get("protect_downgrade", False) is True, version, operation_id]
    if kind == "INHERIT_ENGRAVING":
        return [owner, str(p["source_id"]), str(p["destination_id"]), version, operation_id]
    if kind == "DISMANTLE_EQUIPMENT":
        return [owner, item, version, operation_id]
    if kind in {"START_PROMOTION", "START_SCOUT", "START_HEAL"}:
        job_kind = {"START_PROMOTION": "PROMOTE", "START_SCOUT": "SCOUT", "START_HEAL": "HEAL_HEAVY"}[kind]
        if kind == "START_HEAL" and p.get("severity") == "LIGHT":
            job_kind = "HEAL_LIGHT"
        return [owner, job_kind, char, operation_id]
    if kind == "GET_LIFECYCLE":
        return [owner, p.get("scout_only", False) is True]
    if kind in {"CLAIM_LIFECYCLE_JOB", "INSTANT_HEAL", "CANCEL_LIFECYCLE_JOB"}:
        return [owner, str(p["job_id"]), operation_id]
    if kind == "PURCHASE_SHOP":
        return [owner, str(p["product_id"]), int(p.get("quantity", 1)), operation_id]
    if kind == "GET_LEAGUE":
        return [owner]
    if kind == "BEGIN_LEAGUE_MATCH":
        return [owner, json.dumps(p["character_ids"], ensure_ascii=False), operation_id, True]
    if kind == "RECHARGE_LEAGUE_TICKET":
        return [owner, operation_id]
    if kind == "ACK_LEAGUE_SETTLEMENT":
        return [owner, str(p["settlement_id"]), operation_id]
    if kind == "CLAIM_ALL_OBJECTIVES":
        return [owner, str(p["objective_kind"]), operation_id]
    if kind == "CLAIM_OBJECTIVE_CHOICE":
        return [owner, str(p["objective_id"]), str(p["choice_id"]), operation_id]
    raise ValueError("Unsupported action arguments")


def _resource_transaction(case, owner, callback, reason, *, include_core=False):
    g = case.lua.globals()
    resources = _component(owner, "PlayerResourceComponent")
    core = _component(owner, "PlayerCoreDataComponent")
    entries = [{"target": resources, "domainKey": "Resources"}]
    if include_core:
        entries.append({"target": core, "domainKey": "PlayerCore"})
    participants = case.lua.table_from([case.lua.table_from(row) for row in entries])
    uow = _load(case, "PersistenceUnitOfWorkLogic")
    work = uow.Begin(uow, owner, participants)
    if work["ok"] is not True:
        return {"ok": False, "code": str(work["code"])}
    try:
        data = resources.CreateWorkingCopy(resources)
        core_data = core.CreateWorkingCopy(core)
        response = callback(data, core_data)
        plain = response if isinstance(response, dict) else _plain(case, response)
        if not plain.get("ok"):
            uow.Rollback(uow, work)
            return plain
        if plain.get("mutated", plain.get("changed", False)):
            resources.ReplaceData(resources, data)
            if include_core:
                core.ReplaceData(core, core_data)
            committed = uow.Commit(uow, work, case.lua.table_from({"reason": reason, "forceSave": False}))
            if committed["ok"] is not True:
                return {"ok": False, "code": str(committed["code"] or "SAVE_FAILED")}
        return plain
    except Exception:
        uow.Rollback(uow, work)
        raise


def _login(adapter, case, owner, now, *, grant_monthly=True):
    g = case.lua.globals()
    support = _load(case, "PlayerResourceSupportLogic")
    commerce = _load(case, "CommerceEntitlementDomainLogic")
    def apply(data, core):
        refresh = support.SupportRefreshEnergy(support, data, now)
        if refresh["ok"] is not True:
            return refresh
        if not grant_monthly:
            return {"ok": True, "code": "OK", "mutated": refresh["changed"] is True,
                    "monthly_crystals": 0}
        daily = commerce.GrantMonthlyDailyState(commerce, data, now)
        if daily["ok"] is not True:
            return daily
        return {"ok": True, "code": "OK", "mutated": refresh["changed"] is True or daily["mutated"] is True,
                "monthly_crystals": int(daily["quantity"] or 0)}
    return _resource_transaction(case, owner, apply, "BALANCE_HOST_LOGIN")


def _energy_exchange(adapter, case, owner, now, operation_id):
    config = adapter.scenario.get("energy_exchange", {})
    if config.get("enabled") is not True or config.get("mode") != "SCENARIO_RULE":
        return {"ok": False, "supported": False, "code": "ENERGY_EXCHANGE_REQUIRES_EXPLICIT_SCENARIO_RULE"}
    cost, gain = config.get("crystal_cost"), config.get("energy_gain")
    if type(cost) is not int or type(gain) is not int or cost < 1 or gain < 1:
        raise ValueError("Energy exchange requires positive integer cost/gain")
    support = _load(case, "PlayerResourceSupportLogic")
    def apply(data, core):
        refreshed = support.SupportRefreshEnergy(support, data, now)
        if refreshed["ok"] is not True:
            return refreshed
        paid = support.SupportSpendWalletOnce(support, data, operation_id,
                                              case.lua.table_from({"dimension_crystal": cost}))
        if paid["ok"] is not True:
            return paid
        if paid["mutated"] is not True:
            return {"ok": True, "code": "DUPLICATE", "mutated": False}
        data["energy"]["current"] += gain
        if data["energy"]["current"] >= data["energy"]["max"]:
            data["energy"]["nextRechargeAtUtcMs"] = 0
        return {"ok": True, "code": "OK_SCENARIO_RULE", "mutated": True,
                "evidence": "USER_DEFINED_SCENARIO_NOT_IMPLEMENTED_PRODUCT_EXCHANGE",
                "crystals_spent": cost, "energy_granted": gain}
    return _resource_transaction(case, owner, apply, "BALANCE_SCENARIO_ENERGY_EXCHANGE")


def apply_action(adapter, handle, kind: str, params: dict, now_ms: int) -> dict:
    """Adapter owns import scope, virtual clock and publication of the mutated state."""
    kind = kind.upper()
    if kind not in APPLICATIONS and kind not in {"LOGIN", "REFRESH_ENERGY", "ENERGY_EXCHANGE", "INITIAL_PROFILE"}:
        return {"ok": False, "supported": False, "status": "UNSUPPORTED", "code": "ACTION_NOT_CONNECTED", "kind": kind}
    with adapter._modules.scope():
        context = adapter.action_context(handle, now_ms)
        case, owner = context["case"], context["owner"]
        state = adapter._handle_state(handle)
        before_logical = dict(state.logical)
        state.action_index = getattr(state, "action_index", 0) + 1
        operation_id = str(params.get("operation_id", f"balance-action-{state.action_index}-{kind}"))
        now = int(case.lua.globals().DateTime.UtcNow.Elapsed)
        if kind in {"LOGIN", "REFRESH_ENERGY"}:
            result = _login(adapter, case, owner, now, grant_monthly=kind == "LOGIN")
        elif kind == "ENERGY_EXCHANGE":
            result = _energy_exchange(adapter, case, owner, now, operation_id)
        elif kind == "INITIAL_PROFILE":
            result = _initial_profile(adapter, case, owner, state, now, operation_id)
        else:
            name, method = APPLICATIONS[kind]
            if name == "LeagueApplicationLogic":
                _install_league(adapter, case)
            else:
                _install_action_dependencies(adapter, case, name)
            target = _complete_class(adapter, case, name)
            if target is None or target[method] is None:
                return {"ok": False, "supported": False, "status": "UNSUPPORTED", "code": "APPLICATION_METHOD_UNAVAILABLE", "kind": kind}
            args = _arguments(kind, params, owner, _version(owner), operation_id, case)
            if kind in {"GET_LEAGUE", "BEGIN_LEAGUE_MATCH"}:
                result = _league_store_transaction(case, owner, lambda: target[method](target, *args))
            else:
                result = _plain(case, target[method](target, *args))
        adapter.sync_action_state(handle, case)
        durable_mutated = any(state.logical.get(key) != value for key, value in before_logical.items())
        if kind == "CLAIM_ALL_OBJECTIVES" and result.get("payloadJson"):
            # Retain only observed counters, not the full client projection.
            counts = json.loads(result["payloadJson"])
            for field in ("claimed", "failed"):
                if type(counts.get(field)) is int:
                    result[field] = counts[field]
        public = {key: result[key] for key in ("ok", "code", "mutated", "changed", "duplicate", "version", "supported", "evidence",
                                               "crystals_spent", "energy_granted", "monthly_crystals", "pendingChoice",
                                               "dungeonId", "squadId", "roundIndex", "phase", "progressMode", "resume", "league", "claimed", "failed") if key in result}
        public.setdefault("supported", True)
        public["mutated"] = durable_mutated
        public["kind"] = kind
        public["source"] = "SCENARIO_INITIAL_OR_EXCHANGE" if kind in {"INITIAL_PROFILE", "ENERGY_EXCHANGE"} else "AUTHORED_APPLICATION_HOST"
        public["status"] = "OK" if public.get("ok") else "REJECTED" if public["supported"] else "UNSUPPORTED"
        return public


def _initial_profile(adapter, case, owner, state, now, operation_id):
    if getattr(state, "initial_profile_applied", False):
        return {"ok": True, "code": "DUPLICATE", "mutated": False}
    profile = state.profile
    crystals = profile.get("initial_crystals", 0)
    if type(crystals) is not int or crystals < 0:
        raise ValueError("initial_crystals must be non-negative integer")
    commerce = _load(case, "CommerceEntitlementDomainLogic")
    catalog = _load(case, "MonetizationCatalogLogic")
    def apply(data, core):
        # Explicit scenario endowment, not a fake payment callback or Maker balance.
        balance_before = int(data["wallet"]["dimension_crystal"] or 0)
        if crystals:
            support = _load(case, "PlayerResourceSupportLogic")
            granted = support.SupportAddWalletOnce(support, data, operation_id,
                                                   case.lua.table_from({"dimension_crystal": crystals}))
            if granted["ok"] is not True:
                return granted
        if profile.get("monthly_pass") is True:
            product = catalog.FindShopProduct(catalog, "CASH_MONTHLY_PASS")
            if product is None:
                return {"ok": False, "code": "MONTHLY_PRODUCT_UNAVAILABLE"}
            if product["currencyKey"] != "world_coin" and commerce["ApplyMonthlyExtensionState"] is not None:
                # Current catalog prices the pass in paid crystals; ownership is extended
                # (with today's benefit) exactly like a crystal purchase, without charging.
                result = commerce.ApplyMonthlyExtensionState(commerce, data, product, now)
            else:
                result = commerce.ApplyMonthlyPurchaseState(commerce, data, core, product, operation_id, now)
            if result["ok"] is not True:
                return result
        balance_after = int(data["wallet"]["dimension_crystal"] or 0)
        return {"ok": True, "code": "OK_SCENARIO_INITIAL_PROFILE", "mutated": bool(crystals or profile.get("monthly_pass")),
                "scenario_initial_crystals": crystals, "balance_before": balance_before,
                "initial_monthly_daily_crystals": balance_after - balance_before - crystals,
                "balance_after": balance_after,
                "evidence": "FINITE_INITIAL_ENDOWMENT_AND_ASSUMED_MONTHLY_OWNERSHIP_NOT_PAYMENT_TEST"}
    result = _resource_transaction(case, owner, apply, "BALANCE_SCENARIO_INITIAL", include_core=True)
    if result.get("ok"):
        state.initial_profile_applied = True
        state.initial_profile_details = {key: result.get(key) for key in
            ("scenario_initial_crystals", "initial_monthly_daily_crystals", "balance_before", "balance_after", "evidence")}
    return result


def _install_action_dependencies(adapter, case, application):
    """Load current source dependencies without replacing game algorithms or state."""
    required = {
        "SkillEquipmentApplicationLogic": ("SkillCatalogLogic", "EngravingCatalogLogic", "PlayerInventorySupportLogic",
                                             "SkillSelectionPolicyLogic", "SkillStonePolicyLogic", "SkillMasteryProgressPolicyLogic"),
        "EngravingInheritanceLogic": ("PlayerInventorySupportLogic", "SkillGrowthRuleCatalogLogic", "SkillEquipmentApplicationLogic"),
        "FacilityJobApplicationLogic": ("CharacterLifecycleLogic", "CharacterLifecycleCatalogLogic", "FacilityTrainingDomainLogic",
                                          "FacilityJobDomainLogic", "FacilityJobPolicyLogic"),
        "CommerceApplicationLogic": ("CommerceEntitlementDomainLogic", "CommerceShopPurchaseSupportLogic", "ResourceLedgerDomainLogic", "StarterPackageLogic",
                                     "CommerceShopPresentationLogic"),
        "ObjectiveProgressLogic": ("ObjectiveCatalogLogic", "ResourceLedgerDomainLogic", "ResourceLedgerSupportLogic",
                                    "ObjectiveProgressConditionSupportLogic", "ObjectiveProgressActivitySupportLogic"),
    }
    for name in required.get(application, ()):
        # Names absent in a snapshot are not invented. The application will identify
        # its precise missing dependency if this catalog/version uses another name.
        if any(p.endswith("/" + name + ".mlua") for p in adapter.snapshot.manifest["files"]):
            _complete_class(adapter, case, name)
    if application in {"FacilityJobApplicationLogic", "SkillEquipmentApplicationLogic", "EngravingInheritanceLogic"}:
        _load_selected(adapter, case, "ExpeditionProfileDomainLogic", {"ResolveDisplay"})
        # The client snapshot's scout rules include clinic heal rules for every facility level.
        clinic_rule = _authored_methods(adapter, "FacilityTrainingPolicyLogic", {"ResolveClinicJobRule"})
        if clinic_rule:
            _load_selected(adapter, case, "FacilityTrainingPolicyLogic", clinic_rule)
        _load_selected(adapter, case, "LeagueEmblemCatalogLogic", {
            "FailLoad", "ParseRows", "EnsureLoaded", "IsKnownEmblemId", "GetFallbackEmblemId"})
    if application == "CommerceApplicationLogic" and any(
            p.endswith("/StarterPackageDomainLogic.mlua") for p in adapter.snapshot.manifest["files"]):
        # Shop snapshots list starter weapon choices; ClaimState's one-line `+=` loop does not transpile in the host.
        _load_selected(adapter, case, "StarterPackageDomainLogic", {"WeaponChoices", "ApplyPurchase"})
    if application == "FacilityJobApplicationLogic":
        _load_selected(adapter, case, "FacilityTrainingPolicyLogic", {"NormalizeCharacter", "GetPotentialGain"}
                       | _authored_methods(adapter, "FacilityTrainingPolicyLogic", {"ResolveClinicJobRule"}))
        _load_selected(adapter, case, "ClinicSlotPolicyLogic", {"GetOpenSlotCount", "BuildSlots", "FirstFree"})
        for name in ("PendingJobComponent", "CharacterMetaDomainLogic", "GameplayFactOutboxLogic"):
            _complete_class(adapter, case, name)
    if application == "ObjectiveProgressLogic":
        for name in ("ObjectiveCatalogLogic", "ObjectiveProgressLogic", "ResourceLedgerDomainLogic", "ResourceLedgerSupportLogic"):
            _complete_class(adapter, case, name)
    if application == "SkillEquipmentApplicationLogic":
        _load_selected(adapter, case, "SkillLoadoutPolicyLogic", {
            "NormalizeWeaponDamageType", "BuildCharacterContext", "GetContextStat", "MeetsRequirements",
            "LookupEquippedSkill", "HasSkill", "SlotIndex", "CountEquippedKind", "CountEquippedGrade",
            "CharacterPromotion", "EvaluateSlotKindRule", "CanPlaceSkill", "FindFirstEligibleEmptySlot",
            "ValidateLoadout"})
    if application in {"SkillEquipmentApplicationLogic", "EngravingInheritanceLogic", "FacilityJobApplicationLogic"}:
        # The exploration bridge constructs a narrow DB-manager prototype. These
        # applications project their reply *after* committing the unit of work;
        # install the original projection entry points before invoking them. Never
        # substitute an empty success reply or retry a post-commit host failure.
        _load_selected(adapter, case, "PlayerDBManagerComponent", {
            "BuildClientSnapshotJson", "BuildExpeditionHeader"})
        _load_selected(adapter, case, "PlayerCoreDataComponent", {
            "GetExpeditionProfile", "GetExpeditionProgression"})
        _complete_class(adapter, case, "PlayerClientSnapshotProjectorLogic")
        # The projector's resource view includes the paid/free crystal split.
        _complete_class(adapter, case, "DimensionCrystalSplitLogic")
        _complete_class(adapter, case, "PlayerRunStateClientProjectionSupportLogic")
        # Scout rules report the open clinic bed count (ClinicSlotPolicyLogic:GetOpenSlotCount).
        for name in ("FacilityPromotionCatalogLogic", "FacilityStateDomainLogic", "FacilityJobDomainLogic",
                     "FacilityScoutPolicyLogic", "ClinicSlotPolicyLogic", "AvatarEquipmentAppearanceLogic", "HeadlessCombatUnitTargetLogic",
                     "CharacterDataSupportLogic", "PlayerInventorySupportLogic"):
            _complete_class(adapter, case, name)


def _complete_class(adapter, case, name):
    """Fill only absent authored methods on an already-constructed host prototype."""
    import re
    paths = [p for p in adapter.snapshot.manifest["files"] if p.endswith("/" + name + ".mlua")]
    if len(paths) != 1:
        raise RuntimeError("SOURCE_CLASS_AMBIGUOUS:" + name)
    target = _load(case, name)
    text = (adapter.snapshot.root / paths[0]).read_text(encoding="utf-8-sig")
    for method in re.findall(r"^\s*method\s+\w+\s+(\w+)\(", text, re.M):
        if target[method] is None:
            adapter._authored._install_source_method(case, paths[0], name, method)
    return target


def _authored_methods(adapter, name, methods):
    """Keep only methods the snapshot's source declares; older snapshots predate some boundaries."""
    import re
    paths = [p for p in adapter.snapshot.manifest["files"] if p.endswith("/" + name + ".mlua")]
    if len(paths) != 1:
        return set()
    text = (adapter.snapshot.root / paths[0]).read_text(encoding="utf-8-sig")
    declared = set(re.findall(r"^\s*method\s+\w+\s+(\w+)\(", text, re.M))
    return {method for method in methods if method in declared}


def _load_selected(adapter, case, name, methods):
    """Load only authored methods reached by this integration boundary."""
    paths = [p for p in adapter.snapshot.manifest["files"] if p.endswith("/" + name + ".mlua")]
    if len(paths) != 1:
        raise RuntimeError("SOURCE_CLASS_AMBIGUOUS:" + name)
    target = case.lua.globals()["_" + name]
    if target is None:
        target = case.h.load_class(name, set(methods))
        case.lua.globals()["_" + name] = target
        return target
    for method in methods:
        if target[method] is None:
            adapter._authored._install_source_method(case, paths[0], name, method)
    return target


def _install_league(adapter, case):
    names = ("LeagueCatalogLogic", "LeagueEmblemCatalogLogic", "LeagueScheduleDomainLogic", "LeagueTeamDomainLogic",
             "LeagueMatchDomainLogic", "LeagueSeasonDomainLogic", "LeaguePromotionDomainLogic", "LeagueTicketPolicyLogic",
             "LeagueDungeonSelectionPolicyLogic", "LeagueProjectionSupportLogic", "LeagueSettlementProjectionSupportLogic",
             "ExpeditionProfileDomainLogic", "LeagueApplicationLogic")
    for name in names:
        _load(case, name)
    # A narrow test harness may have loaded a subset of a real class. Add missing
    # members from this exact snapshot into its existing prototype, preserving state.
    import re
    for name in names:
        paths = [p for p in adapter.snapshot.manifest["files"] if p.endswith("/" + name + ".mlua")]
        if len(paths) != 1:
            raise RuntimeError("LEAGUE_SOURCE_CLASS_AMBIGUOUS:" + name)
        text = (adapter.snapshot.root / paths[0]).read_text(encoding="utf-8-sig")
        target = case.lua.globals()["_" + name]
        for method in re.findall(r"^\s*method\s+\w+\s+(\w+)\(", text, re.M):
            if target[method] is None:
                adapter._authored._install_source_method(case, paths[0], name, method)


def _league_store_transaction(case, owner, callback):
    """Persist Store/dirty-only league actions in the host account checkpoint."""
    league, squads = _component(owner, "PlayerLeagueComponent"), _component(owner, "SquadDataComponent")
    uow = _load(case, "PersistenceUnitOfWorkLogic")
    participants = case.lua.table_from([
        case.lua.table_from({"target": league, "domainKey": "League"}),
        case.lua.table_from({"target": squads, "domainKey": "Squads"})])
    work = uow.Begin(uow, owner, participants)
    if work["ok"] is not True:
        return {"ok": False, "code": str(work["code"])}
    try:
        response = _plain(case, callback())
        # Authored rejected entry may intentionally create a new season. Persist
        # the exact result, not a fabricated ticket refund or replayed mutation.
        commit = uow.Commit(uow, work, case.lua.table_from({"reason": "BALANCE_HOST_LEAGUE_CHECKPOINT", "forceSave": False}))
        if commit["ok"] is not True:
            return {"ok": False, "code": str(commit["code"] or "SAVE_FAILED")}
        return response
    except Exception:
        uow.Rollback(uow, work)
        raise
