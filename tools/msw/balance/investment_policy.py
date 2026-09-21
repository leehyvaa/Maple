"""Explicit build-target choices over actual items, sockets and finite balances.

This module never awards equipment or rolls an option. It selects an existing
application action; the authored runtime checks eligibility, consumes currency,
rolls the candidate and commits the result.
"""
from __future__ import annotations
from typing import Any


def plan_investment(snapshot, state: dict, profile: dict) -> dict:
    targets = profile.get("engraving_targets", [])
    flags = profile.get("maintenance", {})
    if not targets or not (flags.get("auto_engrave") or flags.get("auto_inherit")):
        return {"actions": [], "delays": []}
    inventory = state.get("inventory", {})
    items = {key: item for key, item in inventory.get("items", {}).items()
             if isinstance(item, dict) and item.get("kind") == "EQUIPMENT"}
    equipment = inventory.get("equippedByCharacter", {})
    stock = inventory.get("stackables", {})
    resources = state.get("resources", {})
    wallet = resources.get("wallet", {})
    ranks = {row["tier"]: int(row["rank"]) for row in snapshot.rows("EngravingRuleData") if row.get("enabled") != "false"}
    options = {(row["slot"], row["optionType"]): row for row in snapshot.rows("EngravingOptionPoolData") if row.get("enabled") != "false"}
    version = int(inventory.get("dataVersion", 0))
    reserve = int(profile.get("purchase_policy", {}).get("reserve_crystals", 0))
    delays = []

    def action(kind, params, reason, item_id=""):
        return {"actions": [{"kind": kind, "params": {**params, "operation_id": f"balance-invest-{version}-{kind.lower()}"},
                             "domain": "engraving", "reason": reason, "resource_id": item_id}], "delays": delays}

    def sockets(item):
        raw = item.get("engravingSockets", [])
        return raw if isinstance(raw, list) else [v for v in raw.values() if isinstance(v, dict)]

    def socket_at(item, index):
        return next((s for s in sockets(item) if s.get("socketIndex") == index), {})

    def owner_of(item_id):
        for character_id, slots in equipment.items():
            if isinstance(slots, dict):
                for slot_name, attached in slots.items():
                    if attached == item_id:
                        return character_id, slot_name
        return None

    def shop_or_delay(product_id, item_id):
        product = next((r for r in snapshot.rows("ShopProductData") if r["productId"] == product_id and r.get("enabled") == "true"), None)
        if product is None or product.get("currencyKey") != "dimension_crystal":
            delays.append({"domain": "engraving", "reason": "ENGRAVING_SHOP_PRODUCT_UNAVAILABLE", "product_id": product_id})
            return None
        price = int(product["price"])
        if int(wallet.get("dimension_crystal", 0)) - price < reserve:
            delays.append({"domain": "engraving", "reason": "FINITE_CRYSTAL_BUDGET_OR_RESERVE",
                           "missing": {"dimension_crystal": {"owned": int(wallet.get("dimension_crystal", 0)), "required": price + reserve}}})
            return None
        return action("PURCHASE_SHOP", {"product_id": product_id, "quantity": 1}, "EXPLICIT_ENGRAVING_TARGET_PURCHASE", item_id)

    pending = inventory.get("pendingEngravingChoice")
    if isinstance(pending, dict) and pending.get("token"):
        pending_owner = owner_of(pending.get("itemInstanceId", ""))
        pending_character = pending_owner[0] if pending_owner else items.get(pending.get("itemInstanceId"), {}).get("boundCharacterId", "")
        target = next((t for t in targets if int(t.get("socket_index", 1)) == pending.get("socketIndex")
                       and t.get("character_id") == pending_character
                       and t.get("slot", "WEAPON").upper() == items.get(pending.get("itemInstanceId"), {}).get("slot", "").upper()), None)
        previous, candidate = pending.get("previousSocket", {}), pending.get("candidateSocket", {})
        apply = False
        if target is not None:
            desired = target["option_type"]
            apply = candidate.get("optionType") == desired and (previous.get("optionType") != desired
                    or ranks.get(candidate.get("tier"), 0) >= ranks.get(previous.get("tier"), 0))
        return action("RESOLVE_CHAOS_ENGRAVING", {"token": pending["token"],
                      "choice": "APPLY_CANDIDATE" if apply else "KEEP_PREVIOUS"},
                      "PROFILE_OPTION_AND_TIER_PREFERENCE", pending.get("itemInstanceId", ""))

    for target in targets:
        character_id, slot = str(target["character_id"]), str(target.get("slot", "WEAPON")).upper()
        index, desired, minimum = int(target.get("socket_index", 1)), target["option_type"], target["min_tier"]
        if minimum not in ranks or (slot, desired) not in options or not 1 <= index <= 3:
            delays.append({"domain": "engraving", "reason": "TARGET_NOT_IN_CURRENT_ENGRAVING_CATALOG", "target": target})
            continue
        equipped_id = equipment.get(character_id, {}).get(slot.lower(), "")
        pool = [item for item in items.values() if item.get("slot", "").upper() == slot
                and not item.get("locked") and item.get("boundCharacterId", "") in {"", character_id}]
        chosen = items.get(equipped_id)
        if chosen is None and pool:
            chosen = sorted(pool, key=lambda i: (-int(i.get("equipmentLevel", 0)), i["itemInstanceId"]))[0]
        if chosen is None:
            delays.append({"domain": "engraving", "reason": "TARGET_EQUIPMENT_NOT_OWNED", "character_id": character_id, "slot": slot})
            continue
        item_id = chosen["itemInstanceId"]
        current = socket_at(chosen, index)
        if current.get("occupied") and current.get("optionType") == desired and ranks.get(current.get("tier"), 0) >= ranks[minimum]:
            if not equipped_id:
                return action("EQUIP_ITEM", {"character_id": character_id, "item_instance_id": item_id}, "EQUIP_COMPLETED_BUILD", item_id)
            continue
        if flags.get("auto_inherit"):
            sources = [item for item in pool if item["itemInstanceId"] != item_id
                       and int(item.get("equipmentLevel", 0)) <= int(chosen.get("equipmentLevel", 0))
                       and socket_at(item, index).get("optionType") == desired
                       and ranks.get(socket_at(item, index).get("tier"), 0) >= ranks[minimum]]
            # Transferring all three sockets must not erase another already-met
            # goal on the destination while satisfying only this one socket.
            related = [t for t in targets if t.get("character_id") == character_id and t.get("slot", "WEAPON").upper() == slot]
            def preserves_completed_goals(source):
                # Product inheritance copies all three source sockets onto the destination and
                # consumes the source. Preserve every unrelated occupied destination socket, even
                # when the profile does not happen to name it as a goal.
                for old_socket in sockets(chosen):
                    old_index = int(old_socket.get("socketIndex", 0) or 0)
                    if old_index < 1 or old_index == index or not old_socket.get("occupied"):
                        continue
                    source_socket = socket_at(source, old_index)
                    if (not source_socket.get("occupied")
                            or source_socket.get("optionType") != old_socket.get("optionType")
                            or ranks.get(source_socket.get("tier"), 0) < ranks.get(old_socket.get("tier"), 0)):
                        return False
                for other in related:
                    other_index = int(other.get("socket_index", 1))
                    old_socket, source_socket = socket_at(chosen, other_index), socket_at(source, other_index)
                    if old_socket.get("occupied") and old_socket.get("optionType") == other["option_type"]:
                        if source_socket.get("optionType") != other["option_type"] or ranks.get(source_socket.get("tier"), 0) < ranks.get(old_socket.get("tier"), 0):
                            return False
                return True
            sources = [source for source in sources if preserves_completed_goals(source)]
            if sources:
                source = sorted(sources, key=lambda i: i["itemInstanceId"])[0]
                fee = int(snapshot.value("SkillSystemRuleData", "ruleId", "ENGRAVING_INHERIT_GOLD_COST", "numberValue"))
                if int(resources.get("gold", 0)) < fee:
                    delays.append({"domain": "inheritance", "reason": "INHERITANCE_GOLD_LOW", "missing": {"gold": {"owned": int(resources.get("gold", 0)), "required": fee}}})
                else:
                    for affected in (source["itemInstanceId"], item_id):
                        owner = owner_of(affected)
                        if owner:
                            return action("UNEQUIP_ITEM", {"character_id": owner[0], "slot": owner[1]}, "PREPARE_AUTHORED_INHERITANCE", affected)
                    return action("INHERIT_ENGRAVING", {"source_id": source["itemInstanceId"], "destination_id": item_id}, "REUSE_EXISTING_ENGRAVING_NOT_NEW_ROLL", item_id)
        if not equipped_id:
            return action("EQUIP_ITEM", {"character_id": character_id, "item_instance_id": item_id}, "BIND_BUILD_TARGET_BEFORE_RANDOM_ROLL", item_id)
        if not flags.get("auto_engrave"):
            continue
        if current.get("occupied") and current.get("optionType") == desired:
            protect = target.get("protect_downgrade", True) is True
            fee = int(snapshot.value("SkillSystemRuleData", "ruleId", "ENGRAVING_PROTECTED_REFINE_GOLD_COST", "numberValue"))
            if protect and int(resources.get("gold", 0)) < fee:
                delays.append({"domain": "engraving", "reason": "PROTECTED_REFINE_GOLD_LOW", "missing": {"gold": {"owned": int(resources.get("gold", 0)), "required": fee}}})
                continue
            if int(stock.get("engraving_refine_stone", 0)) == 0:
                purchase = shop_or_delay("CASH_ENGRAVING_REFINE", item_id)
                if purchase:
                    return purchase
                continue
            return action("REFINE_ENGRAVING", {"item_instance_id": item_id, "socket_index": index, "protect_downgrade": protect}, "TARGET_OPTION_PRESENT_REFINE_TIER", item_id)
        scroll = options[(slot, desired)]["targetedScrollItemId"]
        if int(stock.get(scroll, 0)) > 0:
            return action("TARGETED_ENGRAVING", {"item_instance_id": item_id, "socket_index": index, "scroll_item_id": scroll}, "USE_OWNED_HUNT_ONLY_SCROLL", item_id)
        if int(stock.get("engraving_scroll_chaos", 0)) == 0:
            purchase = shop_or_delay("CASH_ENGRAVING_CHAOS", item_id)
            if purchase:
                return purchase
            continue
        return action("PREPARE_CHAOS_ENGRAVING", {"item_instance_id": item_id, "socket_index": index}, "ROLL_ACTUAL_OPTION_FOR_EXPLICIT_TARGET", item_id)
    return {"actions": [], "delays": delays}
