"""Population statistics for offline growth analysis."""
from __future__ import annotations
import collections
import math
import statistics
from typing import Any
DAY_MS = 86400000


def finite(value: Any) -> bool:
    return not isinstance(value, bool) and isinstance(value, (int, float)) and math.isfinite(value)


def percentile(values, probability):
    if not values:
        return None
    ordered = sorted(values)
    return ordered[max(0, min(len(ordered) - 1, math.ceil(probability * len(ordered)) - 1))]


def population_quantile(times, probability, *, unknown=0):
    """Retain censored accounts in the denominator; never report completers-only P90."""
    if not 0 < probability <= 1:
        raise ValueError("Probability must be in (0,1]")
    if unknown:
        return {"elapsed_ms": None, "days": None, "status": "UNKNOWN_INCOMPLETE_EVIDENCE"}
    if not times:
        return {"elapsed_ms": None, "days": None, "status": "NO_ACCOUNTS"}
    ordered = sorted(float(v) for v in times if finite(v))
    rank = math.ceil(probability * len(times))
    if rank > len(ordered):
        return {"elapsed_ms": None, "days": None, "status": "BEYOND_OBSERVATION_HORIZON"}
    value = ordered[rank - 1]
    return {"elapsed_ms": value, "days": value / DAY_MS, "status": "OBSERVED"}


def binomial_interval(successes, total):
    """95 percent Wilson interval; sampling uncertainty, not model accuracy."""
    if total <= 0:
        return None
    z = 1.959963984540054
    p = successes / total
    denominator = 1 + z * z / total
    centre = (p + z * z / (2 * total)) / denominator
    half = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / denominator
    return [max(0., centre - half), min(1., centre + half)]


def numeric_paths(value, prefix=""):
    if finite(value):
        yield prefix, value
    elif isinstance(value, dict):
        for key, item in value.items():
            if key not in {"schemaVersion", "dataVersion", "seed", "replica", "run_history"}:
                yield from numeric_paths(item, prefix + ("." if prefix else "") + str(key))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            identity = str(item.get("characterId", item.get("character_id", index))) if isinstance(item, dict) else str(index)
            yield from numeric_paths(item, prefix + "." + identity)


def balance_key(path):
    parts = path.split(".")
    if path in {"resources.gold", "resourceData.gold", "gold"}:
        return "gold"
    if path in {"resources.energy.current", "resourceData.energy.current", "energy.current"}:
        return "energy"
    if len(parts) == 3 and parts[0] in {"resources", "resourceData"} and parts[1] == "wallet" and parts[2] != "schemaVersion":
        return parts[2]
    if len(parts) >= 3 and parts[0] in {"inventory", "inventoryData"} and parts[1] in {"stackables", "materials"}:
        if parts[2] != "schemaVersion":
            # Canonical skill-stone IDs contain dots; do not drop their flows.
            tail = parts[2:-1] if parts[-1] in {"quantity", "amount", "count"} else parts[2:]
            return ".".join(tail)
    return None


def target_status(account, target):
    identity = target["id"]
    if finite(account.get("milestones", {}).get(identity)):
        return "REACHED"
    statuses = account.get("milestone_status", account.get("target_status", {}))
    if isinstance(statuses, dict):
        value = statuses.get(identity)
        if isinstance(value, dict):
            return str(value.get("status", "UNKNOWN"))
        if isinstance(value, str):
            return value
    if str(account.get("status", "")).upper() in {"ERROR", "FAILED", "UNSUPPORTED", "INCOMPLETE", "TRUNCATED"}:
        return "UNKNOWN"
    if str(target.get("kind", "")).upper() in {"SKILL_BUILD", "ENGRAVING_BUILD", "STABLE_FARM"}:
        return "UNKNOWN_UNSUPPORTED"
    return "CENSORED"


def summarize_target(accounts, target, days, horizon):
    identity = target["id"]
    times = [a.get("milestones", {}).get(identity) for a in accounts]
    for value in times:
        if value is not None and (not finite(value) or value < 0 or value > horizon * DAY_MS):
            raise ValueError(f"Invalid elapsed milestone time for {identity}")
    states = [target_status(a, target).upper() for a in accounts]
    unknown = sum(any(w in s for w in ("UNKNOWN", "UNSUPPORTED", "ERROR", "FAILED", "TRUNCATED", "INCOMPLETE")) for s in states)
    reached = sum(v is not None for v in times)
    quantiles = {f"p{p}": population_quantile(times, p / 100, unknown=unknown) for p in (10, 50, 90)}
    curve = []
    for day in days:
        count = sum(v is not None and v <= day * DAY_MS for v in times)
        total = len(accounts)
        curve.append({"day": day, "reached": count, "total": total,
                      "fraction": count / total if total else None,
                      "fraction_kind": "CONFIRMED_LOWER_BOUND" if unknown else "EMPIRICAL_ATTAINMENT",
                      "unknown": unknown,
                      "possible_fraction_bounds": [count / total, min(total, count + unknown) / total] if total else None,
                      "sampling_interval_95": None if unknown else binomial_interval(count, total)})
    model_levels = sorted({a.get("milestone_evidence", {}).get(identity, "EXACT_HOST") for a in accounts})
    modelled = any(level != "EXACT_HOST" for level in model_levels)
    return {"target_id": identity, "label": target.get("label", identity), "definition": target,
            **({"evidence_levels": model_levels, "outcome_basis": "CONDITIONAL_ANALYSIS_MODEL",
                "model_uncertainty_included": False, "accuracy_status": "INSUFFICIENT_VALIDATION"}
               if modelled else {}),
            "population": len(accounts), "reached": reached, "unknown": unknown,
            "censored": max(0, len(accounts) - reached - unknown), "quantiles": quantiles,
            "p10_days": quantiles["p10"]["days"], "p50_days": quantiles["p50"]["days"], "p90_days": quantiles["p90"]["days"],
            "attainment": curve, "horizon_days": horizon,
            "uncertainty_note": "Intervals cover seed sampling only, not assumptions about player time, choices or model accuracy."}


def summarize(result, scenario):
    accounts = result.get("accounts", [])
    defaults = [d for d in (1, 3, 7, 14, 30, 60, 90) if d <= scenario["horizon_days"]]
    days = sorted(set(scenario.get("report_days", defaults) + [scenario["horizon_days"]]))
    grouped = collections.defaultdict(list)
    for account in accounts:
        grouped[account["profile_id"]].append(account)
    profiles = []
    for profile_id, members in grouped.items():
        complete_members = [m for m in members if str(m.get("status", "COMPLETE")).upper() == "COMPLETE"]
        incomplete_count = len(members) - len(complete_members)
        targets = [summarize_target(members, target, days, scenario["horizon_days"])
                   for target in scenario.get("targets", [])]
        by_day = collections.defaultdict(lambda: collections.defaultdict(list))
        economy = collections.defaultdict(lambda: {"inflow": 0, "outflow": 0, "net": 0, "events": 0, "by_reason": {}})
        blockers = collections.defaultdict(lambda: {"count": 0, "accounts": set(), "explicit_duration_ms": 0,
                                                     "has_duration": False, "max_observed_deficit": {}})
        final_values = collections.defaultdict(list)
        for member in members:
            if str(member.get("status", "COMPLETE")).upper() == "COMPLETE":
                for path, value in numeric_paths(member.get("metrics", {})):
                    final_values[path].append(value)
            for row in member.get("daily", []):
                if row.get("observation_status") == "PARTIAL_DAY":
                    continue
                day = int(row["day"])
                for path, value in numeric_paths(row):
                    if path != "day":
                        by_day[day][path].append(value)
            for event in member.get("events", []):
                resource = balance_key(str(event.get("resource_id", "")))
                delta = event.get("delta")
                if event.get("kind") in {"BALANCE_DELTA", "RESOURCE_DELTA", "STATE_DELTA"} and resource and finite(delta):
                    entry = economy[resource]
                    entry["inflow"] += max(0, delta)
                    entry["outflow"] += max(0, -delta)
                    entry["net"] += delta
                    entry["events"] += 1
                    reason = str(event.get("reason", "UNSPECIFIED"))
                    entry["by_reason"][reason] = entry["by_reason"].get(reason, 0) + delta
                if event.get("kind") in {"DELAY", "BLOCKED"}:
                    key = (str(event.get("domain", "")), str(event.get("reason", "UNKNOWN")))
                    entry = blockers[key]
                    entry["count"] += 1
                    entry["accounts"].add(member["seed"])
                    details = event.get("details") or {}
                    if finite(details.get("duration_ms")):
                        entry["explicit_duration_ms"] += details["duration_ms"]
                        entry["has_duration"] = True
                    for name, need in details.get("missing", {}).items():
                        if isinstance(need, dict) and finite(need.get("required")) and finite(need.get("owned")):
                            deficit = max(0, need["required"] - need["owned"])
                            entry["max_observed_deficit"][name] = max(entry["max_observed_deficit"].get(name, 0), deficit)
        series = []
        for day, fields in sorted(by_day.items()):
            for metric, values in sorted(fields.items()):
                series.append({"day": day, "metric": metric, "n": len(values), "mean": statistics.fmean(values),
                               "population": len(members), "missing_accounts": len(members) - len(values),
                               "estimate_kind": "OBSERVED_COMPLETE_DAY_CONDITIONAL_ON_AVAILABLE_ACCOUNTS",
                               "p10": percentile(values, .1), "p50": percentile(values, .5), "p90": percentile(values, .9)})
        blocked = [{"domain": domain, "reason": reason, "count": data["count"],
                    "affected_accounts": len(data["accounts"]),
                    "explicit_duration_ms": data["explicit_duration_ms"] if data["has_duration"] else None,
                    "max_observed_deficit": data["max_observed_deficit"],
                    "interpretation": "OBSERVED_BLOCKING_CONDITION_NOT_CAUSAL_TIME_SAVING"}
                   for (domain, reason), data in sorted(blockers.items())]
        dungeon_observations = collections.defaultdict(list)
        for member in members:
            for row in member.get("metrics", {}).get("run_history", []):
                dungeon_observations[str(row.get("dungeon_id", ""))].append(row.get("cleared"))
        dungeon_stats = []
        for dungeon_id, observations in sorted(dungeon_observations.items()):
            known = [value for value in observations if isinstance(value, bool)]
            wins = sum(known)
            modelled = any((member.get("fidelity") or {}).get("conditional_on_model") for member in members)
            dungeon_stats.append({"dungeon_id": dungeon_id, "completed_settlements": len(observations),
                                  "confirmed_clears": wins, "confirmed_failures": len(known) - wins,
                                  "unknown_outcomes": len(observations) - len(known),
                                  "conditional_clear_rate": wins / len(known) if known else None,
                                  "sampling_interval_95": binomial_interval(wins, len(known)),
                                  "evidence": "MODEL_CONDITIONAL_ACCOUNT_OUTCOMES_NOT_INDEPENDENT_SOURCE_SAMPLES" if modelled else
                                              "ACTUAL_OBSERVED_OUTCOMES_AT_PLAYED_ACCOUNT_STATES_NOT_FIXED_POWER_WIN_RATE"})
        for entry in economy.values():
            entry["basis"] = "NET_CHANGE_PER_ACTION_NOT_GROSS_INTRAACTION_TRANSFERS"
            entry["incomplete_accounts"] = incomplete_count
        profiles.append({"profile_id": profile_id, "account_count": len(members), "targets": targets,
                         "complete_account_count": len(complete_members), "incomplete_account_count": incomplete_count,
                         "daily_series": series, "economy": dict(economy), "blockers": blocked,
                         "dungeon_statistics": dungeon_stats,
                         "metrics": {key: {"n": len(values), "population": len(members), "unknown": len(members) - len(values),
                                            "status": "OBSERVED" if len(values) == len(members) else "PARTIAL_POPULATION",
                                            "mean": statistics.fmean(values),
                                            "p10": percentile(values, .1), "p50": percentile(values, .5),
                                            "p90": percentile(values, .9)}
                                     for key, values in sorted(final_values.items())}})
    return {"profiles": profiles, "report_days": days, "account_count": len(accounts),
            "population_policy": "All seeded accounts remain in denominators; unsupported results are unknown, not slow players."}
