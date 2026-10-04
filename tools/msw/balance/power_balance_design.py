"""Authored item targets, legal paired packages, and explicit exploration budgets."""
from __future__ import annotations

import copy
import json
import statistics as st

from .power_balance_measure import CONTEXTS, stripped_build, effective_parameters, has_status
from .power_sampling import Designer
from .power_simulator import GRADES

# Named, deterministic alternatives; no selected package is re-picked on final
# validation seeds. These are reproducible tested highs, not a global optimum.
PACKAGES = {
    "tempo": ("flurry", ("mon_orange_mushroom", "mon_forest_mix_golem")),
    "control": ("frost", ("mon_white_fang", "mon_forest_curse_eye")),
    "sustain": ("vitality", ("invader_g4_scout", "mon_ruins_blin")),
    "spell": ("resonance", ("mon_orange_mushroom", "mon_fire_pyrope")),
}


class BalanceDesign:
    def __init__(self, host, package_definitions=None):
        self.host = host
        self.packages = package_definitions if package_definitions is not None else PACKAGES
        self.designer = Designer(host, {"design_seed": 20260927})
        self.rows = {name: host.rows(name) for name in ("EquipmentCatalogData", "MonsterSkillData", "UniqueSkillEvolutionData")}
        self.targets = []
        for row in self.rows["EquipmentCatalogData"]:
            if row["enabled"] == "true":
                self.targets.append({"id": row["templateId"], "kind": "equipment", "slot": row["slot"],
                                     "tier": int(row["level"]), "label": row["displayName"], "row": row})
        for row in self.rows["MonsterSkillData"]:
            if row["acquisitionEnabled"] == "true":
                self.targets.append({"id": row["skillId"], "kind": "slot", "slot": "SLOT", "tier": GRADES.index(row["grade"]) + 1,
                                     "label": row["displayName"], "grade": row["grade"], "row": row})
        for row in self.rows["UniqueSkillEvolutionData"]:
            if row["enabled"] == "true":
                self.targets.append({"id": row["stageSkillId"], "kind": "unique", "slot": "UNIQUE", "tier": int(row["stage"]),
                                     "family": row["familyId"], "label": row["displayName"], "row": row})

    def candidates(self, target):
        row = target["row"]
        if target["kind"] == "unique":
            return ("sustain", "spell") if target["family"] in ("vitality", "bulwark", "resonance", "gravity") else ("tempo", "control")
        if target["kind"] == "equipment":
            if target["slot"] == "ARMOR": return ("tempo", "sustain")
            if target["slot"] == "ACCESSORY": return ("sustain", "spell")
            return ("spell", "sustain") if row["damageType"] == "magic" else ("tempo", "control")
        p = effective_parameters(row)
        if p.get("passive") in ("CHASE", "CURSE") or any(has_status(p, status) for status in ("SLOW", "STUN", "MANA_SEAL")):
            return ("control", "tempo")
        if p.get("passive") in ("SUPPORT_SHIELD", "LOW_HEAL", "LOW_HEAL_SHIELD", "STORE") or p.get("support"):
            return ("sustain", "spell")
        return ("tempo", "spell")

    def contexts(self, target):
        # Weapons are judged in their intended damage family, without pretending
        # that a staff is a strength weapon. Other slots cover both families.
        return [c for c in CONTEXTS if target["slot"] != "WEAPON" or c[0] == target["row"]["damageType"]]

    def pair(self, target, style, budget, package="solo", host=None):
        host = host or self.host
        b = stripped_build(style, budget)
        kind = target["kind"]
        target_slot = None
        if kind == "slot":
            b = self.designer.place(b, target["id"])
            if b is None: raise ValueError("Target cannot be legally equipped: " + target["id"])
            target_slot = next(k for k, v in b["character"]["skillSlots"].items() if v == target["id"])
        if package != "solo":
            family, supports = self.packages[package]
            if kind != "unique":
                unique = f"unique_v2_{family}_s3"
                b["character"].update(uniqueSkillId=unique, uniqueSkillLevel=5, equippedUniqueSkillId=unique)
            for suffix in supports:
                skill = "skill_monster_" + suffix
                if skill == target["id"]: continue
                placed = self.designer.place(b, skill)
                if placed is not None: b = placed
        treatment, control = copy.deepcopy(b), copy.deepcopy(b)
        if kind == "equipment":
            slot = target["slot"].lower()
            treatment["equipment"][slot] = target["id"]
            control["equipment"].pop(slot, None)
        elif kind == "slot":
            control["character"]["skillSlots"][target_slot] = ""
        else:
            treatment["character"].update(uniqueSkillId=target["id"], uniqueSkillLevel=5, equippedUniqueSkillId=target["id"])
        # Unique counterfactuals explicitly remove the entire cumulative rule.
        # Neither package adds an additional own unique to a unique treatment.
        omit_treatment = kind != "unique" and package == "solo"
        omit_control = kind == "unique" or package == "solo"
        return host.freeze(treatment, omit_unique=omit_treatment), self.host.freeze(control, omit_unique=omit_control)

    def override(self, target, row):
        name, key = {"equipment": ("EquipmentCatalogData", "templateId"), "slot": ("MonsterSkillData", "skillId"),
                     "unique": ("UniqueSkillEvolutionData", "stageSkillId")}[target["kind"]]
        return {name: [row if r[key] == target["id"] else r for r in self.rows[name]]}


def exploration_budget(host, row):
    """Scenario accounting, not a claimed observed loot simulation.

    The shipped +3 supply pouch defines one level-one exploration budget.
    Five equally weighted themes, six moves, one retreat, and 20% resource / 20%
    checked-event opportunities are explicit assumptions. Low/high assumptions
    are reported; a conservative upper value determines added combat headroom.
    """
    supply = host.call("ExplorationRuleCatalogLogic", "GetInteger", "START_MAX_SUPPLY_BASE")
    if supply <= 0: raise ValueError("Starting supply unavailable")
    utility_unit = 3 / supply
    parts = []
    for option in json.loads(row.get("optionsJson") or "[]"):
        op, v = option["op"], float(option.get("value", option.get("value_pp", 0)))
        low = high = 0.0
        if op == "START_MAX_SUPPLY_FLAT": low = high = min(v, option["party_cap"]) / supply
        elif op == "MOVE_SUPPLY_FLAT": low, high = -v * 3 / supply / 5, -v * 9 / supply / 5
        elif op == "POST_COMBAT_SUPPLY_FLAT": low, high = -v * 3 / supply / 5, -v * 8 / supply / 5
        elif op == "RETREAT_SUPPLY_COST_FLAT": low, high = -v / supply * .5, -v / supply
        elif op == "EXTRA_RESOURCE_RATE_PP": low, high = v / 100 * .2, v / 100 * .5
        elif op == "RARE_REWARD_WEIGHT_RATE": low, high = v * .1, v * .3
        elif op == "GOOD_EVENT_WEIGHT_RATE": low, high = v * .1, v * .3
        elif op == "MINING_YIELD_RATE": low, high = v * .1, v * .3
        elif op == "EXPLORATION_CHECK_RATE": low, high = v / 100 * .1, v / 100 * .3
        elif op == "ENVIRONMENT_DAMAGE_RATE": low, high = -v * .02, -v * .10
        elif op == "PARTY_MOBILITY_FLAT": low, high = v * .003, v * .015
        elif op == "RETREAT_MOBILITY_FLAT": low, high = v * .002, v * .008
        elif op == "THEME_MOBILITY_PENALTY_PP": low, high = -v / 100 * .02, -v / 100 * .1
        elif op == "TRACE_INTERPRETATION_LEVEL_FLAT": low, high = v * .002, v * .015
        elif op == "REVEAL_ADJACENT_LINK_RISK": low, high = .005, .03
        # LUCK has real reward effects in addition to combat. Keep these stats
        # unchanged on accessories and account for the shipped per-point rates.
        elif op == "STAT_FLAT" and option.get("stat") == "luck":
            per_luck = host.call("ExplorationRuleCatalogLogic", "GetInteger", "EXTRA_BUNDLE_PER_LUCK_BP") / 10000
            low, high = v * per_luck * .2, v * per_luck * .5
        if high:
            parts.append({"op": op, "expected_yield_gain_low": max(0, low), "expected_yield_gain_high": max(0, high)})
    low, high = sum(p["expected_yield_gain_low"] for p in parts), sum(p["expected_yield_gain_high"] for p in parts)
    budget_yield = utility_unit * 1.2 ** (int(row["level"]) - 1)
    return {"method": "ration-pouch-equivalent-scenario-estimate", "starting_supply": supply,
            "parts": parts, "yield_gain_interval": [low, high], "tier_exploration_budget": budget_yield,
            "share_interval": [min(1, low / budget_yield), min(1, high / budget_yield)],
            "reserved_fraction": min(1, high / budget_yield), "uncertain": low != high}
