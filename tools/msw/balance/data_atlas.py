"""Export source-addressable catalog cells for offline design review."""
from __future__ import annotations

import collections
import itertools
import json
import math
import re
from typing import Any

from .catalog_snapshot import CatalogSnapshot, InputError, canonical

KEYS = ("ruleId", "metricId", "productId", "skillId", "templateId", "dungeonId", "tierId",
        "monsterId", "itemId", "promotion", "level", "masteryLevel", "tier", "slot",
        "entryId", "dropContext", "ruleKey", "optionType", "sortOrder")
DOMAINS = ("PlayerResource", "Settlement", "LevelGrowth", "Promotion", "Lifecycle", "Skill",
           "Equipment", "Engraving", "Monster", "Dungeon", "Exploration", "Combat", "Growth",
           "CharacterGenerationRule", "League", "Commerce", "ShopProduct", "ResourceLedger",
           "Snapshot", "BalanceTarget", "Objective")


def numeric(value: Any) -> int | float | None:
    if isinstance(value, bool) or value is None or str(value).strip() == "":
        return None
    try:
        number = float(value)
    except (ValueError, TypeError):
        return None
    if not math.isfinite(number):
        return None
    return int(number) if number.is_integer() else number


def numeric_leaves(value: Any, prefix: str = ""):
    if isinstance(value, bool):
        return
    if isinstance(value, (int, float)) and math.isfinite(value):
        yield prefix, value
    elif isinstance(value, dict):
        for key, child in value.items():
            key = str(key).replace("~", "~0").replace("/", "~1")
            yield from numeric_leaves(child, prefix + "/" + key)
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from numeric_leaves(child, prefix + "/" + str(index))


def selectors(rows: list[dict], headers: list[str]) -> list[dict]:
    candidates = [key for key in KEYS if key in headers]
    candidates += [key for key in headers if key.endswith("Id") and key not in candidates]
    for width in range(1, min(4, len(candidates)) + 1):
        for keys in itertools.combinations(candidates, width):
            identities = [tuple(row[key] for key in keys) for row in rows]
            if all(any(v for v in item) for item in identities) and len(set(identities)) == len(rows):
                return [{key: row[key] for key in keys} for row in rows]
    return [{key: row[key] for key in headers} for row in rows]


def code_references(snapshot: CatalogSnapshot, symbols: set[str]) -> dict:
    found = collections.defaultdict(list)
    literal = re.compile(r'''["']([^"'\r\n]+)["']''')
    method_re = re.compile(r"\b(?:method\s+\w+|handler)\s+(\w+)\(")
    for relative, info in snapshot.manifest["files"].items():
        if not relative.startswith("RootDesk/") or not relative.endswith(".mlua"):
            continue
        method = "<properties>"
        lines = (snapshot.root / relative).read_text(encoding="utf-8-sig").splitlines()
        for line_no, line in enumerate(lines, 1):
            match = method_re.search(line)
            if match:
                method = match.group(1)
            if line.lstrip().startswith("--"):
                continue
            for symbol in set(literal.findall(line)) & symbols:
                found[symbol].append({"path": relative, "line": line_no, "method": method,
                                      "sha256": info["sha256"], "evidence": "STATIC_LITERAL_REFERENCE"})
    return dict(found)


def guardrails(table: str, row: dict, column: str, pointer: str, value: int | float) -> dict:
    lower = column.lower()
    rule_id = row.get("ruleId", row.get("ruleKey", ""))
    reasons = []
    protected = {"sortorder", "gradeorder", "tierorder", "memberindex", "slotindex", "enabled",
                 "makertestminimum", "sourceitemid", "version", "schemaversion"}
    if lower in protected or lower.endswith("id") or column == "ruleKey":
        reasons.append("IDENTITY_OR_ORDER_NOT_BALANCE")
    if "LOCKED" in row.get("ruleKind", "") or "SCHEMA" in rule_id or rule_id.endswith("_VERSION"):
        reasons.append("SCHEMA_OR_COMPATIBILITY_LOCKED")
    if row.get("enabled") == "false" or row.get("dropEnabled") == "false":
        reasons.append("DISABLED_OR_LEGACY_ROUTE_REQUIRES_REVIEW")
    if table == "BalanceTargetData":
        reasons.append("DESIGN_TARGET_NOT_SIMULATED_INPUT")
    if table == "DungeonCatalogData" and column == "durationMs":
        reasons.append("LEGACY_DURATION_NOT_PLAYER_WALL_TIME")
    if "LEGACY" in row.get("category", "") or "retired" in row.get("maintainerNote", "").lower():
        reasons.append("RETIRED_COMPATIBILITY_VALUE")
    minimum, maximum, unit = None, None, "UNSPECIFIED_IN_SOURCE"
    semantic = (column + pointer + " " + rule_id).lower()
    if "chancebp" in semantic or "probabilitybp" in semantic:
        minimum, maximum, unit = 0, 10000, "BASIS_POINTS"
    elif "percent" in semantic or column == "generalSkillChance":
        minimum, maximum, unit = 0, 100, "PERCENT"
    elif lower.endswith("ms") or rule_id.endswith("_MS"):
        minimum, unit = 0, "MILLISECONDS"
    elif lower.endswith("sec"):
        minimum, unit = 0, "SECONDS"
    elif "weight" in semantic:
        minimum, unit = 0, "RELATIVE_WEIGHT"
    elif any(t in semantic for t in ("cost", "quantity", "amount", "requiredexp")):
        minimum, unit = 0, "COUNT"
    if row.get("unit"):
        unit = row["unit"]
    if column == "numberValue":
        minimum = numeric(row["minValue"]) if row.get("minValue") else minimum
        maximum = numeric(row["maxValue"]) if row.get("maxValue") else maximum
    return {"eligible_for_numeric_overlay": not reasons, "review_reasons": reasons,
            "min": minimum, "max": maximum, "unit": unit,
            "integer": isinstance(value, int), "runtime_validation_required": True}


def build_atlas(snapshot: CatalogSnapshot) -> dict:
    wanted = [name for name in snapshot.tables() if name.startswith(DOMAINS)
              and not any(part in name for part in ("Visual", "Presentation", "Animation", "Emblem", "NamePool", "Locale"))]
    tables, symbols = [], set(wanted)
    for table in wanted:
        headers, rows = snapshot.headers(table), snapshot.rows(table)
        row_selectors = selectors(rows, headers)
        entries = []
        for index, row in enumerate(rows):
            symbols.update(value for key, value in row.items() if key in KEYS and value)
            entries.append({"selector": row_selectors[index], "values": row, "source": snapshot.source(table, index),
                            "enabled": row.get("enabled", "NOT_SPECIFIED"), "row_index": index})
        domain = next((prefix for prefix in DOMAINS if table.startswith(prefix)), "other")
        tables.append({"table": table, "domain": domain, "columns": headers, "row_count": len(rows), "rows": entries})
    refs = code_references(snapshot, symbols)
    knobs = []
    for info in tables:
        table = info["table"]
        info["static_consumers"] = refs.get(table, [])
        for entry in info["rows"]:
            row = entry["values"]
            for column, raw in row.items():
                number = numeric(raw)
                values = [("", number)] if number is not None else []
                if number is None and raw.lstrip().startswith(("{", "[")):
                    try:
                        values = list(numeric_leaves(json.loads(raw)))
                    except (ValueError, TypeError):
                        values = []
                for pointer, value in values:
                    consumers = [ref for symbol in entry["selector"].values() for ref in refs.get(symbol, [])]
                    knobs.append({"id": table + "|" + canonical(entry["selector"]) + "|" + column + pointer,
                                  "table": table, "domain": info["domain"], "selector": entry["selector"],
                                  "column": column, "json_pointer": pointer, "value": value,
                                  "source": {**entry["source"], "column": column},
                                  "note": row.get("description", row.get("operatorNote", row.get("maintainerNote", ""))),
                                  "static_consumers": consumers[:30], "static_consumer_count": len(consumers),
                                  "guardrails": guardrails(table, row, column, pointer, value)})
    return {"schema_version": 1, "snapshot_id": snapshot.snapshot_id,
            "evidence": "SOURCE_CSV_AND_STATIC_REFERENCES_NOT_OBSERVED_EFFECTS",
            "tables": tables, "knobs": knobs, "flows": resource_flows(snapshot),
            "checks": arithmetic_checks(snapshot),
            "warnings": ["Static references do not prove that every catalog row is active at runtime.",
                         "A missing resource edge is not proof of an impossible acquisition path.",
                         "Do not edit identifiers, compatibility fields or game activation flags to satisfy targets."]}


def resource_flows(snapshot: CatalogSnapshot) -> list[dict]:
    flows = []
    available = set(snapshot.tables())
    if "MonsterDropData" in available:
        for index, row in enumerate(snapshot.rows("MonsterDropData")):
            flows.append({"resource_id": row.get("itemTemplateId"), "direction": "SOURCE",
                          "origin": "MONSTER_DROP_CONDITIONAL", "conditions": row,
                          "source": snapshot.source("MonsterDropData", index),
                          "evidence": "CATALOG_EDGE_REQUIRES_CONTEXT_AND_REALIZED_SETTLEMENT"})
    if "LifecycleJobData" in available:
        for index, row in enumerate(snapshot.rows("LifecycleJobData")):
            if not row.get("ruleId", "").startswith("PROMOTE_"):
                continue
            source = snapshot.source("LifecycleJobData", index)
            flows.append({"resource_id": "gold", "direction": "SINK", "origin": row["ruleId"],
                          "quantity": numeric(row.get("goldCost")), "source": source})
            for field in range(1, 6):
                resource = row.get(f"cost{field}Id", "")
                if resource:
                    flows.append({"resource_id": resource, "direction": "SINK", "origin": row["ruleId"],
                                  "quantity": numeric(row[f"cost{field}Amount"]), "source": source})
    if "ShopProductData" in available:
        for index, row in enumerate(snapshot.rows("ShopProductData")):
            if row.get("enabled") != "true":
                continue
            registered = row.get("currencyKey") != "world_coin" or bool(row.get("worldProductId")) or row.get("category") == "CHARGE"
            entries = [(row.get("currencyKey"), "SINK", row.get("price")),
                       (row.get("grantItemId"), "SOURCE", row.get("quantity"))]
            for resource, direction, quantity in entries:
                if resource:
                    flows.append({"resource_id": resource, "direction": direction, "origin": row["productId"],
                                  "quantity": numeric(quantity), "registered_by_catalog": registered,
                                  "source": snapshot.source("ShopProductData", index),
                                  "evidence": "CATALOG_EXCHANGE_NOT_PAYMENT_VERIFICATION"})
    return flows


def arithmetic_checks(snapshot: CatalogSnapshot) -> list[dict]:
    checks = []
    try:
        maximum = float(snapshot.value("PlayerResourceRuleData", "ruleId", "ENERGY_MAX", "numberValue"))
        interval = float(snapshot.value("PlayerResourceRuleData", "ruleId", "ENERGY_RECHARGE_INTERVAL_MS", "numberValue"))
        cost = float(snapshot.value("PlayerResourceRuleData", "ruleId", "ENERGY_COST_PER_EXPEDITION", "numberValue"))
        if interval <= 0 or cost <= 0 or maximum <= 0:
            raise InputError("Non-positive energy parameters")
        daily = 86400000 / interval
        checks.append({"id": "ENERGY_SUPPLY_ARITHMETIC", "status": "DERIVED_NOT_PLAY_COUNT",
                       "natural_energy_per_24h_without_cap_loss": daily, "run_equivalents_per_24h": daily / cost,
                       "zero_to_cap_hours": maximum * interval / 3600000})
        for row in snapshot.rows("BalanceTargetData"):
            if row.get("metricId") == "DAILY_NORMAL_REWARD_RUNS":
                lo, hi = float(row["minValue"]), float(row["maxValue"])
                checks.append({"id": "DAILY_TARGET_VS_SUPPLY", "status": "ALIGNED_ARITHMETIC" if lo <= daily / cost <= hi else "DIFFERENT_DESIGN_TARGET",
                               "target_min": lo, "target_max": hi, "supply_run_equivalents": daily / cost,
                               "note": "A design target is not a simulated play count."})
    except (InputError, ValueError, ZeroDivisionError) as exc:
        checks.append({"id": "ENERGY_SUPPLY_ARITHMETIC", "status": "INVALID_INPUT", "detail": str(exc)})
    try:
        xp = {int(r["level"]): int(r["requiredExp"]) for r in snapshot.rows("LevelGrowthData")}
        xp_rows, floor = [], 1
        for row in sorted(snapshot.rows("PromotionProgressionData"), key=lambda r: int(r["promotion"])):
            if row.get("enabled") == "false":
                continue
            # Each promotion tier earns the continuous levels from the previous cap up to its own cap.
            cap = int(row["levelCap"])
            costs = [xp[level] for level in range(floor, cap)]
            xp_rows.append({"promotion": int(row["promotion"]), "level_from": floor, "level_cap": cap,
                            "level_step_costs": costs, "total_xp": sum(costs)})
            floor = cap
        jobs = [r for r in snapshot.rows("LifecycleJobData") if r["ruleId"].startswith("PROMOTE_")]
        checks.append({"id": "CHARACTER_GROWTH_ARITHMETIC", "status": "DERIVED_NOT_COMPLETION_TIME",
                       "xp_by_promotion": xp_rows, "total_xp_to_max_level": sum(r["total_xp"] for r in xp_rows),
                       "promotion_gold_per_character": sum(int(r["goldCost"]) for r in jobs),
                       "base_serial_preparation_hours_per_character": sum(int(r["durationMs"]) for r in jobs) / 3600000,
                       "note": "Preparation excludes farming, concurrency and collection delays."})
    except (InputError, KeyError, ValueError) as exc:
        checks.append({"id": "CHARACTER_GROWTH_ARITHMETIC", "status": "INVALID_INPUT", "detail": str(exc)})
    if "ShopProductData" in snapshot.tables():
        for row in snapshot.rows("ShopProductData"):
            if row.get("enabled") == "true" and row.get("currencyKey") == "world_coin" and not row.get("worldProductId") and row.get("category") != "CHARGE":
                checks.append({"id": "UNREGISTERED_PAID_PRODUCT", "status": "BLOCKED_FOR_LIVE_ASSUMPTION", "product_id": row["productId"]})
    return checks
