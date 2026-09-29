"""Bounded, role-preserving numeric candidates (no universal extra skill damage)."""
from __future__ import annotations

import copy
import json


def compact(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def candidate_row(target, value):
    row = copy.deepcopy(target["row"])
    kind = target["kind"]
    if kind == "equipment":
        if target["slot"] == "WEAPON":
            row["attack"] = str(max(1, round(float(row["attack"]) * value)))
        elif target["slot"] == "ARMOR":
            for field in ("physicalReduction", "magicReduction"):
                row[field] = str(round(min(.70, float(row[field] or 0) * value), 4))
            resist = json.loads(row.get("elementResistJson") or "{}")
            row["elementResistJson"] = compact({k: round(min(.70, v * value), 4) for k, v in resist.items()})
            options = json.loads(row.get("optionsJson") or "[]")
            for option in options:
                if option["op"] in ("STATUS_DURATION_REDUCTION_RATE", "HEALING_DONE_RATE"):
                    option["value"] = round(min(.5, option["value"] * value), 4)
            row["optionsJson"] = compact(options)
        else:
            # Existing accessory effects, including stat-mediated exploration
            # effects, remain intact. Only residual combat headroom can add HP.
            options = json.loads(row.get("optionsJson") or "[]")
            hp = max(0, min(10000, round(value)))
            if hp:
                options.append({"op": "MAX_HP_FLAT", "value": hp})
            row["optionsJson"] = compact(options)
        return row
    p = json.loads(row["parametersJson"])
    if kind == "unique":
        for key, original in list(p.items()):
            if key.endswith("Bp") and key not in ("thresholdBp", "falloffBp", "markCapBp", "storeCapBp"):
                p[key] = max(0, min(10000, round(original * value)))
    elif p.get("passive"):
        passive = p["passive"]
        fields = {
            "STORE": {"storeRateBp": 10000, "storeCapBp": 10000}, "CURSE": {"curseBp": 5000},
            "FIRST_GUARD": {"valueBp": 5000, "shieldBp": 3000},
            "HEAVY_SHIELD": {"shieldBp": 3000}, "LOW_HEAL": {"healBp": 5000},
            "LOW_HEAL_SHIELD": {"healBp": 5000, "shieldBp": 3000}, "SUPPORT_SHIELD": {"shieldBp": 3000},
        }.get(passive, {"valueBp": 5000})
        defaults = {"storeRateBp": 2000, "storeCapBp": 6000, "curseBp": 1500}
        for key, cap in fields.items():
            p[key] = max(0, min(cap, round(p.get(key, defaults.get(key, 0)) * value)))
    elif p.get("coefficientBp", 0) > 0:
        p["coefficientBp"] = max(1, min(50000, round(p["coefficientBp"] * value)))
        if p.get("dotBp"):
            p["dotBp"] = max(0, min(10000, round(p["dotBp"] * value)))
    else:
        # Self buffs and enemy debuffs keep their original target/condition and
        # cooldown. Duration supplies headroom only inside the authored caps.
        for key in ("valueBp", "statusBp", "healReductionBp"):
            if p.get(key): p[key] = max(0, min(5000, round(p[key] * value ** .5)))
        for key, cap in (("durationSec", 10), ("statusSec", 6)):
            if p.get(key): p[key] = round(max(.1, min(cap, p[key] * value ** .5)), 2)
    row["parametersJson"] = compact(p)
    return row


def bounds(target):
    if target["slot"] == "ACCESSORY": return 0.0, 10000.0
    return .01, 20.0
