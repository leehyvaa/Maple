"""Mathematical equipment budget, with separately priced expedition utility.

This is design accounting, NOT a renamed win-rate measurement. Fixed assumptions
live in equipment_value_policy.json; runtime stat constants come from catalogs.
The high utility estimate is reserved before combat fitting. Unknown options fail
closed, and an excess reservation is reported rather than silently clamped away.
"""
from __future__ import annotations

import copy
import json
import math
import statistics
from pathlib import Path


COMBAT_OPS = frozenset({
    "MAX_HP_FLAT", "STATUS_DURATION_REDUCTION_RATE", "ACTIVE_ATTACK_SKILL_DAMAGE_RATE",
    "AMBUSH_DAMAGE_RATE", "MAGIC_DAMAGE_RATE", "HEALING_DONE_RATE", "ACTIVE_COOLDOWN_RATE",
    "SHIELD_EFFECT_RATE", "PRECISION_HIT_PP", "ELEMENT_RESIST_PP", "STATUS_DURATION_FLAT_SEC",
    "STATUS_DURATION_RATE", "STATUS_MAGNITUDE_PP", "TAGGED_DAMAGE_RATE", "TAGGED_SKILL_DAMAGE_RATE",
})
UTILITY_OPS = frozenset({
    "INJURY_RESIST_PP", "ENVIRONMENT_DAMAGE_RATE", "EXPLORATION_CHECK_RATE",
    "EXTRA_RESOURCE_RATE_PP", "GOOD_EVENT_WEIGHT_RATE", "MINING_YIELD_RATE",
    "MOVE_SUPPLY_FLAT", "PARTY_MOBILITY_FLAT", "POST_COMBAT_SUPPLY_FLAT",
    "RARE_REWARD_WEIGHT_RATE", "RETREAT_MOBILITY_FLAT", "RETREAT_SUPPLY_COST_FLAT",
    "REVEAL_ADJACENT_LINK_RISK", "START_MAX_SUPPLY_FLAT", "THEME_MOBILITY_PENALTY_PP",
    "TRACE_INTERPRETATION_LEVEL_FLAT",
})
STATS = ("str", "agi", "int", "vit", "sense", "luck")
EFFECT_FIELDS = ("attack", "physicalReduction", "magicReduction", "elementResistJson", "optionsJson")


def compact(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def options(row):
    result = json.loads(row.get("optionsJson") or "[]")
    for option in result:
        op = option.get("op")
        if op not in COMBAT_OPS | UTILITY_OPS | {"STAT_FLAT"}:
            raise ValueError("Unpriced equipment effect: " + str(op))
        value = option.get("value", option.get("value_pp", 0))
        if not isinstance(value, (int, float)) or not math.isfinite(value):
            raise ValueError("Nonfinite option value: " + str(op))
        if op == "STAT_FLAT" and (option.get("stat") not in STATS or value < 0 or int(value) != value):
            raise ValueError("Invalid equipment stat")
    return result


def load_policy():
    return json.loads(Path(__file__).with_name("equipment_value_policy.json").read_text(encoding="utf-8"))


def runtime_constants(host):
    combat = lambda k: host.call("CombatRuntimeCatalogLogic", "GetInteger", k)
    exploration = lambda k: host.call("ExplorationRuleCatalogLogic", "GetInteger", k)
    values = {"hp_base": host.call("CombatDefinitionRepositoryLogic", "GetCombatInteger", "HP_BASE"),
              "hp_per_vit": combat("SNAPSHOT_HP_VIT_MULTIPLIER"),
              "offense_per_stat": combat("SNAPSHOT_OFFENSE_STAT_MULTIPLIER"),
              "dodge_per_agi": combat("PARTY_AGI_DODGE_PER_POINT_BP") / 10000,
              "dodge_cap": combat("PARTY_DODGE_CAP_BP") / 10000,
              "status_per_sense": combat("SENSE_STATUS_MULTIPLIER") / 10000,
              "critical_extra": combat("DEFAULT_CRITICAL_DAMAGE_BP") / 10000 - 1,
              "tick_seconds": combat("STEP_MS") / 1000,
              "starting_supply": exploration("START_MAX_SUPPLY_BASE"),
              "luck_bundle": exploration("EXTRA_BUNDLE_PER_LUCK_BP") / 10000,
              "luck_weight": exploration("LUCK_BONUS_PER_POINT_BP") / 10000,
              "luck_injury": exploration("MANUAL_COMBAT_INJURY_LUCK_POINT_RESIST_BP") / 10000,
              "mining_per_str": exploration("MINING_EFFICIENCY_PER_STAT_BP") / 10000,
              "check_per_stat": exploration("CHECK_SUCCESS_PER_STAT_BP") / 10000,
              "sense_check": exploration("MINIGAME_SENSE_PER_STAT_BP") / 10000,
              "mobility_base": exploration("MOBILITY_BASE"),
              "mobility_offset": exploration("MOBILITY_AGI_OFFSET"),
              "mobility_step": exploration("MOBILITY_AGI_STEP"),
              "mobility_gain": exploration("MOBILITY_STEP_GAIN"),
              "mobility_cap": exploration("MOBILITY_BASE_MAX")}
    bands = host.rows("ExplorationStatBandData")
    values["bands"] = {group: sorted((int(r["minStat"]), int(r["numericValue"]))
                          for r in bands if r["bandGroup"] == group and r["enabled"] == "true")
                       for group in ("VIT_SUPPLY_BP", "PORT_SENSE_RADIUS", "TRACE_CONCEALMENT")}
    if values["offense_per_stat"] <= 0 or values["starting_supply"] <= 0:
        raise ValueError("Invalid runtime constants")
    return values


class EquipmentValueModel:
    def __init__(self, constants, policy=None):
        self.k = copy.deepcopy(constants)
        self.p = copy.deepcopy(policy or load_policy())
        self.utility_price = None
        self.anchors = None

    def band(self, name, stat):
        return max((entry for entry in self.k["bands"][name] if entry[0] <= stat), default=(0, 0))[1]

    def stat_utility(self, stat, value, scenario):
        """A declared reference population prices threshold stats, not a fake live run.

        One member receives the item. Average-based party stats change by v/3;
        highest-stat checks assume the wearer is the specialist (conservative).
        """
        k, p, s = self.k, self.p, scenario
        refs = range(p["utility_stat_reference_min"], p["utility_stat_reference_max"] + 1)
        check = value * k["check_per_stat"] * s["check_share"] * s["check_value"]
        if stat == "str":
            return value * k["mining_per_str"] * s["mining_share"] + check
        if stat == "int":
            return check
        if stat == "sense":
            radius = statistics.mean(self.band("PORT_SENSE_RADIUS", b + value) - self.band("PORT_SENSE_RADIUS", b) for b in refs)
            trace = statistics.mean(self.band("TRACE_CONCEALMENT", b + value) - self.band("TRACE_CONCEALMENT", b) for b in refs)
            return (check + value / 3 * k["sense_check"] * s["check_share"] * s["check_value"]
                    + radius * s["information_radius_value"] + trace * s["trace_step_value"])
        if stat == "vit":
            # Include all three total-stat residues. Testing only equal-member
            # parties would incorrectly assign zero utility to +1/+2 VIT.
            delta = statistics.mean((self.band("VIT_SUPPLY_BP", b) - self.band("VIT_SUPPLY_BP", b + math.floor((residue + value) / 3))) / 10000
                                    for b in refs for residue in range(3))
            return check + delta * p["reference_move_supply"] * s["moves"] / k["starting_supply"]
        if stat == "agi":
            mobility = lambda x: min(k["mobility_cap"], k["mobility_base"] + math.floor((x-k["mobility_offset"]) / k["mobility_step"]) * k["mobility_gain"])
            gain = statistics.mean(mobility(b + math.floor((residue + value) / 3)) - mobility(b)
                                   for b in refs for residue in range(3))
            return check + gain * s["mobility_point_value"]
        if stat == "luck":
            # Resource bundles and rarity apply to resource opportunities; event
            # selection applies only to the distinct event stream, never twice.
            return value * ((k["luck_bundle"] + k["luck_weight"]) * s["resource_share"]
                            + k["luck_weight"] * s["event_share"]
                            + k["luck_injury"] * s["injury_risk"] * s["injury_cost"])
        raise ValueError("Unpriced stat: " + stat)

    def utility_component(self, option, scenario):
        op, s, k = option["op"], scenario, self.k
        v = float(option.get("value", option.get("value_pp", 0)))
        # In the new policy a restricted effect gets twice the active utility
        # for the SAME reserved budget. Do not also multiply by occurrence rate.
        # Old, frozen experiment policies keep their original accounting.
        multiplier = float(self.p.get("theme_utility_multiplier", 1.))
        if not math.isfinite(multiplier) or multiplier < 1:
            raise ValueError("Invalid theme utility multiplier")
        theme = (1 / multiplier if "theme_utility_multiplier" in self.p
                 else self.p["theme_share"]) if option.get("theme") else 1.
        if op == "STAT_FLAT": return self.stat_utility(option["stat"], v, s)
        if op in COMBAT_OPS: return 0.
        if op == "START_MAX_SUPPLY_FLAT": return min(v, option["party_cap"]) / k["starting_supply"]
        if op == "MOVE_SUPPLY_FLAT": return -v * s["moves"] * theme / k["starting_supply"]
        if op == "POST_COMBAT_SUPPLY_FLAT": return -v * s["battles"] * theme / k["starting_supply"]
        if op == "RETREAT_SUPPLY_COST_FLAT": return -v * s["retreats"] / k["starting_supply"]
        if op == "MINING_YIELD_RATE": return v * s["mining_share"]
        if op in ("EXTRA_RESOURCE_RATE_PP", "RARE_REWARD_WEIGHT_RATE"):
            return v * s["resource_share"] / (100 if op.endswith("PP") else 1)
        if op == "GOOD_EVENT_WEIGHT_RATE": return v * s["event_share"]
        if op == "EXPLORATION_CHECK_RATE": return v / 100 * s["check_share"] * s["check_value"]
        if op == "ENVIRONMENT_DAMAGE_RATE": return -v * theme * s["environment_loss_share"]
        if op == "INJURY_RESIST_PP": return v / 100 * s["injury_risk"] * s["injury_cost"]
        if op == "PARTY_MOBILITY_FLAT": return v * s["mobility_point_value"]
        if op == "RETREAT_MOBILITY_FLAT": return v * s["retreat_mobility_point_value"]
        if op == "THEME_MOBILITY_PENALTY_PP":
            return -v / 100 * 14 * theme * s["mobility_point_value"]
        if op == "REVEAL_ADJACENT_LINK_RISK": return s["route_information_value"] if v else 0.
        if op == "TRACE_INTERPRETATION_LEVEL_FLAT": return v * s["trace_information_value"]
        raise ValueError("Unpriced utility: " + op)

    def utility(self, row):
        parts = []
        for i, option in enumerate(options(row)):
            low = max(0., self.utility_component(option, self.p["utility_low"]))
            high = max(0., self.utility_component(option, self.p["utility_high"]))
            if high or low:
                restricted = bool(option.get("theme")) and option["op"] in UTILITY_OPS
                active = {**option}
                active.pop("theme", None)
                parts.append({"option_index": i, "op": option["op"], "stat": option.get("stat"),
                              "yield_low": min(low, high), "yield_high": max(low, high),
                              "theme": option.get("theme", ""),
                              "theme_restricted": restricted,
                              "active_yield_high": max(0., self.utility_component(active, self.p["utility_high"]))
                                  if restricted else max(low, high)})
        return {"parts": parts, "yield_low": sum(x["yield_low"] for x in parts),
                "yield_high": sum(x["yield_high"] for x in parts),
                "active_yield_high": sum(x["active_yield_high"] for x in parts), "estimated": True}

    def combat(self, row):
        """100 * (expected offense x effective HP x action-control - 1).

        Offense accounts for actual interval-proportional basic hit coefficients;
        no attack/interval shortcut. Element/control exposure and reach premiums
        are model assumptions, not simulation results or native combat formulas.
        """
        k, p = self.k, self.p["combat"]
        stats = {s: 0. for s in STATS}
        scalar, resistance = {}, json.loads(row.get("elementResistJson") or "{}")
        for option in options(row):
            op = option["op"]
            v = float(option.get("value", 0))
            if op == "STAT_FLAT": stats[option["stat"]] += v
            elif op == "ELEMENT_RESIST_PP":
                element = option["element"]
                resistance[element] = resistance.get(element, 0) + v / 100
            elif op in COMBAT_OPS:
                scalar[op] = scalar.get(op, 0.) + v
        get = lambda op: scalar.get(op, 0.)
        ref = self.p["reference_stat"]
        offense, hp = ref * k["offense_per_stat"], k["hp_base"] + ref * k["hp_per_vit"]
        weapon = row["slot"] == "WEAPON"
        physical_share = (1. if row["damageType"] == "physical" else 0.) if weapon else p["physical_share"]
        magic_share = 1 - physical_share
        bonus_attack = float(row.get("attack") or 0) if weapon else 0.
        physical = 1 + (bonus_attack + stats["str"] * k["offense_per_stat"]) / offense
        magical = 1 + (bonus_attack + stats["int"] * k["offense_per_stat"]) / offense
        damage = math.exp(physical_share * math.log(physical) + magic_share * math.log(magical))
        damage *= 1 + magic_share * get("MAGIC_DAMAGE_RATE")
        damage *= 1 + p["active_damage_share"] * get("ACTIVE_ATTACK_SKILL_DAMAGE_RATE")
        damage *= 1 + p["ambush_share"] * get("AMBUSH_DAMAGE_RATE")
        damage *= 1 + p["matching_tag_share"] * get("TAGGED_DAMAGE_RATE")
        damage *= 1 + p["matching_tag_share"] * p["active_damage_share"] * get("TAGGED_SKILL_DAMAGE_RATE")
        damage *= 1 + p["active_damage_share"] * (1 / max(.1, 1 + get("ACTIVE_COOLDOWN_RATE")) - 1)
        damage *= 1 + p["precision_share"] * min(p["opponent_dodge"], get("PRECISION_HIT_PP") / 100) / (1-p["opponent_dodge"])
        if weapon:
            dt, tick = float(row["attackIntervalSec"]), k["tick_seconds"]
            neutral_efficiency = 1 / (math.ceil(1 / tick) + 1)
            damage *= (dt / (math.ceil(dt / tick - 1e-9) + 1)) / neutral_efficiency
            damage *= 1 + float(row["criticalRate"]) * k["critical_extra"]
            damage *= 1 + int(row.get("rangeBonusCells") or 0) * p["range_value_per_extra_cell"]
        physical_reduction = min(.8, float(row.get("physicalReduction") or 0))
        magical_reduction = min(.8, float(row.get("magicReduction") or 0))
        incoming = .5 * (1-physical_reduction) + .5 * (1-magical_reduction)
        incoming *= 1 - p["elemental_share"] / 4 * sum(min(.9, max(0., v)) for v in resistance.values())
        dodge0 = min(k["dodge_cap"], ref * k["dodge_per_agi"])
        dodge1 = min(k["dodge_cap"], (ref + stats["agi"]) * k["dodge_per_agi"])
        health = (hp + k["hp_per_vit"] * stats["vit"] + get("MAX_HP_FLAT")) / hp
        health *= (1-dodge0) / (1-dodge1) / max(.02, incoming)
        health *= 1 + p["healing_exposure"] * get("HEALING_DONE_RATE")
        health *= 1 + p["shield_exposure"] * get("SHIELD_EFFECT_RATE")
        baseline_status = ref * k["status_per_sense"]
        status = min(.8, baseline_status + stats["sense"] * k["status_per_sense"] + get("STATUS_DURATION_REDUCTION_RATE"))
        control = p["status_exposure"] * math.log((1-baseline_status)/(1-status))
        control += p["control_uptime"] * (get("STATUS_DURATION_RATE") * .15 + get("STATUS_MAGNITUDE_PP") / 100)
        control += get("STATUS_DURATION_FLAT_SEC") / p["control_cycle_seconds"] * p["control_uptime"]
        # Price the item's ADDED capacity, not the whole character or the log of
        # its capacity. Thus +20% budget means +20% item contribution, not +20%
        # whole-character damage/survival. Log terms above only combine factors.
        return max(0., 100 * math.expm1(math.log(damage) + math.log(health) + control))

    def calibrate(self, reference_rows):
        by_id = {r["templateId"]: r for r in reference_rows}
        mana = by_id[self.p["anchor_accessory_id"]]
        pouch = by_id[self.p["supply_anchor_id"]]
        utility_anchor = self.utility(pouch)["yield_high"]
        mana_fraction = self.utility(mana)["yield_high"] / utility_anchor
        if not 0 <= mana_fraction < 1: raise ValueError("Utility anchor cannot identify a positive budget")
        accessory_one = self.combat(mana) / (1-mana_fraction)
        self.utility_price = accessory_one / utility_anchor
        self.anchors = {"ACCESSORY": accessory_one * self.p["growth_per_level"] ** 9}
        self.anchor_evidence = []
        for slot in ("WEAPON", "ARMOR"):
            rows = [r for r in reference_rows if r["enabled"] == "true" and r["slot"] == slot and int(r["level"]) == 10]
            if not rows: raise ValueError("Missing top-level anchor: " + slot)
            values = [self.combat(r) + self.utility(r)["yield_high"] * self.utility_price for r in rows]
            self.anchors[slot] = statistics.median(values)
            self.anchor_evidence += [{"id": r["templateId"], "combat": self.combat(r), "total": v} for r, v in zip(rows, values)]
        self.anchor_evidence += [{"id": mana["templateId"], "combat": self.combat(mana), "total": accessory_one},
                                 {"id": pouch["templateId"], "combat": 0., "total": accessory_one}]

    def evaluate(self, row):
        if self.anchors is None: raise ValueError("Calibrate against immutable pre-balancing inputs first")
        total = self.anchors[row["slot"]] / self.p["growth_per_level"] ** (10-int(row["level"]))
        utility = self.utility(row)
        lo, hi = utility["yield_low"] * self.utility_price, utility["yield_high"] * self.utility_price
        combat = self.combat(row)
        return {"id": row["templateId"], "slot": row["slot"], "level": int(row["level"]),
                "total_budget": total, "utility_low": lo, "utility_reserved": hi,
                "utility_active_value": utility["active_yield_high"] * self.utility_price,
                "theme_specialization_allowance": (utility["active_yield_high"] - utility["yield_high"]) * self.utility_price,
                "combat_budget": max(0., total-hi), "combat_value": combat,
                "total_value": combat+hi, "budget_error": combat+hi-total,
                "utility_overflow": max(0., hi-total), "utility_parts": utility["parts"]}

    @staticmethod
    def scale_combat(row, factor):
        result = copy.deepcopy(row)
        for key in ("physicalReduction", "magicReduction"):
            if result.get(key): result[key] = f"{math.floor(min(.7, float(result[key])*factor)*10000+1e-8)/10000:g}"
        if result.get("elementResistJson"):
            result["elementResistJson"] = compact({k: math.floor(min(.7, v*factor)*10000+1e-8)/10000
                                                   for k, v in json.loads(result["elementResistJson"]).items()})
        new_options = options(result)
        for option in new_options:
            if option["op"] in COMBAT_OPS:
                v = option["value"]
                if option["op"] == "MAX_HP_FLAT": option["value"] = math.floor(v*factor)
                elif option["op"] in ("ELEMENT_RESIST_PP", "PRECISION_HIT_PP", "STATUS_MAGNITUDE_PP"):
                    option["value"] = math.floor(min(70., v*factor)*100)/100
                elif option["op"] == "STATUS_DURATION_FLAT_SEC": option["value"] = math.floor(min(6., v*factor)*100)/100
                else: option["value"] = math.copysign(math.floor(min(.7, abs(v*factor))*10000)/10000, v)
        result["optionsJson"] = compact(new_options)
        return result

    def fit(self, row):
        original = copy.deepcopy(row)
        decisions = []
        if row["slot"] == "WEAPON":
            lo, hi = 1, max(1000, int(float(row["attack"]))*3)
            while lo < hi:
                mid = (lo+hi+1)//2
                trial = {**row, "attack": str(mid)}
                if self.evaluate(trial)["budget_error"] <= 1e-9: lo = mid
                else: hi = mid-1
            result = {**row, "attack": str(lo)}
        elif row["slot"] == "ARMOR":
            lo, hi = 0., 20.
            for _ in range(60):
                mid = (lo+hi)/2
                if self.evaluate(self.scale_combat(row, mid))["budget_error"] <= 1e-9: lo = mid
                else: hi = mid
            result = self.scale_combat(row, lo)
        else:
            # First remove the old pure combat top-up. Do not double append HP.
            result = copy.deepcopy(row)
            result["optionsJson"] = compact([o for o in options(row) if o["op"] != "MAX_HP_FLAT"])
            if self.evaluate(result)["budget_error"] > 1e-9:
                # Reduce existing pure combat rates before touching mixed stats.
                base = copy.deepcopy(result)
                lo, hi = 0., 1.
                for _ in range(50):
                    mid = (lo+hi)/2
                    if self.evaluate(self.scale_combat(base, mid))["budget_error"] <= 1e-9: lo = mid
                    else: hi = mid
                result = self.scale_combat(base, lo)
                decisions.append("REDUCED_PURE_COMBAT_OPTIONS_BEFORE_MIXED_STATS")
            if self.evaluate(result)["budget_error"] > 1e-9:
                # Integer mixed stats may themselves exceed the budget. Reduce
                # one point at a time, recosting BOTH effects, never fake a credit.
                current = options(result)
                while self.evaluate({**result, "optionsJson": compact(current)})["budget_error"] > 1e-9:
                    choices = []
                    for index, option in enumerate(current):
                        if option["op"] == "STAT_FLAT" and option["value"] > 1:
                            trial = copy.deepcopy(current); trial[index]["value"] -= 1
                            value = self.evaluate({**result, "optionsJson": compact(trial)})["total_value"]
                            choices.append((value, index, trial))
                    if not choices: break
                    _, _, current = min(choices)
                    decisions.append("REDUCED_MIXED_STAT_AND_RECALCULATED_UTILITY")
                result["optionsJson"] = compact(current)
            if self.evaluate(result)["budget_error"] > 1e-9:
                # Supply modifiers are floored by production consumers. -0.5 is
                # NOT a half-unit saving: keep this operation integer-valued.
                # Preserve at least one unit of the item's defining utility.
                current = options(result)
                for index, option in enumerate(current):
                    if option["op"] not in ("MOVE_SUPPLY_FLAT", "POST_COMBAT_SUPPLY_FLAT", "RETREAT_SUPPLY_COST_FLAT"):
                        continue
                    value = option.get("value", 0)
                    if int(value) != value:
                        raise ValueError("Fractional supply utility is not priced: " + row["templateId"])
                    while value < -1 and self.evaluate({**result, "optionsJson": compact(current)})["budget_error"] > 1e-9:
                        value += 1
                        current[index]["value"] = value
                        decisions.append("REDUCED_INTEGER_SUPPLY_UTILITY_AND_RECALCULATED_BUDGET")
                result["optionsJson"] = compact(current)
            if self.evaluate(result)["budget_error"] > 1e-9:
                # A one-point VIT floor is not permission to exceed the budget.
                # On supply-specialist accessories it also improves supply via
                # the party-stat bands. Replace that mixed point with residual
                # pure HP below, rather than invent a fractional stat or saving.
                current = options(result)
                supply_specialist = any(o["op"] == "MOVE_SUPPLY_FLAT" and o.get("theme") for o in current)
                if supply_specialist and any(o["op"] == "STAT_FLAT" and o.get("stat") == "vit" for o in current):
                    result["optionsJson"] = compact([o for o in current if not (o["op"] == "STAT_FLAT" and o.get("stat") == "vit")])
                    decisions.append("REPLACED_SUPPLY_SPECIALIST_VIT_WITH_RESIDUAL_PURE_HP")
            if self.evaluate(result)["budget_error"] > 1e-9:
                # A utility-heavy item's original utility is not an entitlement
                # to exceed its grade. Keep its operation/type and minimum stat
                # identity, then trim continuous utility magnitudes explicitly.
                adjustable = {"MINING_YIELD_RATE", "RARE_REWARD_WEIGHT_RATE", "GOOD_EVENT_WEIGHT_RATE",
                              "EXTRA_RESOURCE_RATE_PP", "EXPLORATION_CHECK_RATE", "ENVIRONMENT_DAMAGE_RATE",
                              "INJURY_RESIST_PP", "THEME_MOBILITY_PENALTY_PP"}
                def scale_utility(factor):
                    ops = options(result)
                    for option in ops:
                        if option["op"] in adjustable:
                            key = "value_pp" if "value_pp" in option else "value"
                            unit = 100 if option["op"].endswith("PP") or key == "value_pp" else 10000
                            value = float(option[key])
                            option[key] = math.copysign(math.floor(abs(value)*factor*unit+1e-9)/unit, value)
                    return {**result, "optionsJson": compact(ops)}
                if self.evaluate(scale_utility(0.))["budget_error"] <= 1e-9:
                    lo, hi = 0., 1.
                    for _ in range(50):
                        mid = (lo+hi)/2
                        if self.evaluate(scale_utility(mid))["budget_error"] <= 1e-9: lo = mid
                        else: hi = mid
                    result = scale_utility(lo)
                    decisions.append("REDUCED_CONTINUOUS_UTILITY_TO_FIT_TOTAL_TIER_BUDGET")
            if self.evaluate(result)["budget_error"] <= 1e-9:
                base_options = options(result)
                lo, hi = 0, 10000
                while lo < hi:
                    mid = (lo+hi+1)//2
                    trial = {**result, "optionsJson": compact(base_options + [{"op": "MAX_HP_FLAT", "value": mid}])}
                    if self.evaluate(trial)["budget_error"] <= 1e-9: lo = mid
                    else: hi = mid-1
                result["optionsJson"] = compact(base_options + ([{"op": "MAX_HP_FLAT", "value": lo}] if lo else []))
        # Pure utility over-budget items are flagged, not hidden by clamping or
        # negative combat effects; this solver never silently deletes their role.
        after = self.evaluate(result)
        if after["budget_error"] > 1e-7:
            return original, [*decisions, "UNRESOLVED_FIXED_OR_UTILITY_BUDGET_EXCESS"]
        return result, decisions
