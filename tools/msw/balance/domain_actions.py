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
    "CLAIM_LIFECYCLE_JOB": ("FacilityJobApplicationLogic", "ClaimLifecycleJob"),
    "INSTANT_HEAL": ("FacilityJobApplicationLogic", "InstantCompleteClinicJob"),
    "CANCEL_LIFECYCLE_JOB": ("FacilityJobApplicationLogic", "CancelLifecycleJob"),
    "PURCHASE_SHOP": ("CommerceApplicationLogic", "PurchaseShopProduct"),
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
        return [owner, job_kind, char, operation_id]
    if kind in {"CLAIM_LIFECYCLE_JOB", "INSTANT_HEAL", "CANCEL_LIFECYCLE_JOB"}:
        return [owner, str(p["job_id"]), operation_id]
    if kind == "PURCHASE_SHOP":
        return [owner, str(p["product_id"]), int(p.get("quantity", 1)), operation_id]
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
                "evidence": "USER_DEFINED_WHAT_IF_NOT_IMPLEMENTED_PRODUCT_EXCHANGE",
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
            target = _load(case, name)
            if target is None or target[method] is None:
                return {"ok": False, "supported": False, "status": "UNSUPPORTED", "code": "APPLICATION_METHOD_UNAVAILABLE", "kind": kind}
            args = _arguments(kind, params, owner, _version(owner), operation_id, case)
            result = _plain(case, target[method](target, *args))
        adapter.sync_action_state(handle, case)
        public = {key: result[key] for key in ("ok", "code", "mutated", "changed", "duplicate", "version", "supported", "evidence",
                                               "crystals_spent", "energy_granted", "monthly_crystals", "pendingChoice") if key in result}
        public.setdefault("supported", True)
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
            result = commerce.ApplyMonthlyPurchaseState(commerce, data, core, product, operation_id, now)
            if result["ok"] is not True:
                return result
        return {"ok": True, "code": "OK_SCENARIO_INITIAL_PROFILE", "mutated": bool(crystals or profile.get("monthly_pass")),
                "evidence": "FINITE_INITIAL_ENDOWMENT_AND_ASSUMED_MONTHLY_OWNERSHIP_NOT_PAYMENT_TEST"}
    result = _resource_transaction(case, owner, apply, "BALANCE_SCENARIO_INITIAL", include_core=True)
    if result.get("ok"):
        state.initial_profile_applied = True
    return result
