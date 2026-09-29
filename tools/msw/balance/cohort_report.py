"""Stream committed account shards into bounded-cache SQLite and detailed CSVs.

Target times retain every planned account. Daily quantiles use exact SQL order
statistics rather than an in-memory all-account event/character collection.
"""
from __future__ import annotations

import gzip
import html
import json
import math
import os
import sqlite3
import tempfile
from collections import defaultdict
from pathlib import Path
from typing import Any

from .catalog_snapshot import canonical, read_json, write_json
from .cohort_runner import atomic_json, iter_account_events, verify_commit
from .metrics import numeric_paths, summarize_target, balance_key, finite
from .report import (write_csv, expedition_trace_event, account_profile_summary,
                     account_playtime_milestones, account_wait_intervals, xp_reconciliation)


def build_cohort_report(output: Path) -> dict[str, Any]:
    output = Path(output).resolve()
    manifest = read_json(output / "cohort_manifest.json")
    scenario = manifest["scenario"]
    temp = tempfile.NamedTemporaryFile(dir=output, prefix="summary-", suffix=".sqlite.partial", delete=False)
    temporary = Path(temp.name); temp.close()
    database = sqlite3.connect(temporary)
    database.execute("PRAGMA cache_size=-8192")
    database.execute("PRAGMA temp_store=FILE")
    database.executescript("""
        CREATE TABLE observations(profile TEXT, job TEXT, kind TEXT, day INTEGER, metric TEXT, value REAL);
        CREATE TABLE flows(profile TEXT, resource TEXT, reason TEXT, delta REAL);
        CREATE TABLE blockers(profile TEXT, job TEXT, domain TEXT, reason TEXT, duration REAL);
        CREATE TABLE runs(profile TEXT, dungeon TEXT, cleared INTEGER);
        CREATE TABLE expedition_trace(profile TEXT, job TEXT, payload TEXT);
        CREATE TABLE expedition_xp_trace(profile TEXT, job TEXT, payload TEXT);
    """)
    members = defaultdict(list)
    accounts_index = []
    levels = defaultdict(set)
    banks = set()
    evidence_accounts = []
    profile_summary_rows = []
    playtime_rows = []
    wait_rows = []
    xp_reconciliation_rows = []
    battle_trace_rows = []
    try:
        for job in manifest["jobs"]:
            descriptor = manifest["committed"].get(job["job_id"])
            if not descriptor or not descriptor.get("directory"):
                members[job["profile_id"]].append({"profile_id": job["profile_id"], "status": "INCOMPLETE",
                    "milestones": {target["id"]: None for target in scenario.get("targets", [])},
                    "milestone_status": {target["id"]: "UNKNOWN" for target in scenario.get("targets", [])}})
                accounts_index.append({**job, "status": "NOT_RUN" if not descriptor else descriptor["status"]})
                continue
            verify_commit(output, descriptor)
            account = read_json(output / descriptor["directory"] / "account.json")
            members[job["profile_id"]].append({key: account[key] for key in
                ("profile_id", "seed", "status", "milestones", "milestone_status", "milestone_evidence", "fidelity")
                if key in account})
            levels[job["profile_id"]].add((account.get("fidelity") or {}).get("evidence_level", "EXACT_HOST"))
            lineage = account.get("fidelity") or {}
            banks.update(lineage.get("kernel_bank_ids", []))
            evidence_accounts.append({"fidelity": lineage})
            accounts_index.append({**job, "status": account["status"], "directory": descriptor["directory"],
                                   "semantic_sha256": descriptor["semantic_sha256"],
                                   "completed_runs": descriptor.get("completed_runs", 0)})
            identity = {"profile_id": job["profile_id"], "seed": account.get("seed"),
                        "replica": account.get("replica", job.get("replica")), "job_id": job["job_id"]}
            account_expeditions = []
            diagnostic_events = []
            entry_ordinals = {"EXPEDITION": 0, "LEAGUE_MATCH": 0}
            settlement_ordinals = {"EXPEDITION": 0, "LEAGUE_MATCH": 0}
            event_sequence = 0
            with database:
                for day in account.get("daily", []):
                    if day.get("observation_status") == "PARTIAL_DAY":
                        continue
                    database.executemany("INSERT INTO observations VALUES(?,?,?,?,?,?)",
                        ((job["profile_id"], job["job_id"], "daily", day["day"], key, value)
                         for key, value in numeric_paths(day) if key != "day"))
                if account["status"] == "COMPLETE":
                    database.executemany("INSERT INTO observations VALUES(?,?,?,?,?,?)",
                        ((job["profile_id"], job["job_id"], "metrics", -1, key, value)
                         for key, value in numeric_paths(account.get("metrics", {}))))
                for event in iter_account_events(output, descriptor):
                    if event.get("kind") in {"EXPEDITION", "LEAGUE_MATCH", "WAIT", "DELAY", "BLOCKED"}:
                        diagnostic_events.append(event)
                    resource = balance_key(str(event.get("resource_id", "")))
                    if event.get("kind") == "STATE_DELTA" and resource and finite(event.get("delta")):
                        database.execute("INSERT INTO flows VALUES(?,?,?,?)", (job["profile_id"], resource,
                                         str(event.get("reason", "UNSPECIFIED")), event["delta"]))
                    if event.get("kind") in {"DELAY", "BLOCKED"}:
                        details = event.get("details") or {}
                        duration = details.get("duration_ms")
                        database.execute("INSERT INTO blockers VALUES(?,?,?,?,?)", (job["profile_id"], job["job_id"],
                            str(event.get("domain", "")), str(event.get("reason", "UNKNOWN")),
                            duration if finite(duration) else None))
                    if event.get("kind") in {"EXPEDITION", "LEAGUE_MATCH"}:
                        kind = event.get("kind")
                        details = event.get("details") if isinstance(event.get("details"), dict) else {}
                        if details.get("resumed") is not True:
                            entry_ordinals[kind] += 1
                        if event.get("delta") == 1:
                            settlement_ordinals[kind] += 1
                        trace, xp_rows = expedition_trace_event(identity, event, event_sequence=event_sequence,
                            entry_ordinal=entry_ordinals[kind], settlement_ordinal=settlement_ordinals[kind])
                        account_expeditions.append(trace)
                        database.execute("INSERT INTO expedition_trace VALUES(?,?,?)",
                                         (job["profile_id"], job["job_id"], canonical(trace)))
                        database.executemany("INSERT INTO expedition_xp_trace VALUES(?,?,?)",
                            ((job["profile_id"], job["job_id"], canonical(row)) for row in xp_rows))
                        terminal = details.get("terminal") if isinstance(details.get("terminal"), dict) else {}
                        for battle in terminal.get("battleTrace", []) if isinstance(terminal.get("battleTrace"), list) else []:
                            if isinstance(battle, dict):
                                battle_trace_rows.append({**identity, "activity_kind": kind,
                                    "activity_event_sequence": event_sequence,
                                    "activity_started_at_ms": details.get("started_at_ms"),
                                    "activity_settled_at_ms": event.get("time_ms") if event.get("delta") == 1 else None,
                                    **battle})
                    event_sequence += 1
                for row in account.get("metrics", {}).get("run_history", []):
                    cleared = row.get("cleared")
                    database.execute("INSERT INTO runs VALUES(?,?,?)", (job["profile_id"], row.get("dungeon_id", ""),
                                     int(cleared) if type(cleared) is bool else None))
            profile_summary_rows.append(account_profile_summary(account, account_expeditions))
            diagnostic_account = {**account, "events": diagnostic_events}
            playtime_rows.extend(account_playtime_milestones(diagnostic_account))
            wait_rows.extend(account_wait_intervals(diagnostic_account))
            xp_reconciliation_rows.append(xp_reconciliation(diagnostic_account))
        database.executescript("""
            CREATE INDEX observation_order ON observations(profile,kind,day,metric,value);
            CREATE INDEX flow_order ON flows(profile,resource,reason);
            CREATE INDEX blocker_order ON blockers(profile,domain,reason,job);
        """)
        defaults = [day for day in (1, 3, 7, 14, 30, 60, 90) if day <= scenario["horizon_days"]]
        report_days = sorted(set(scenario.get("report_days", defaults) + [scenario["horizon_days"]]))
        profiles = {profile["id"]: {"profile_id": profile["id"], "account_count": len(members[profile["id"]]),
            "complete_account_count": sum(row["status"] == "COMPLETE" for row in members[profile["id"]]),
            "incomplete_account_count": sum(row["status"] != "COMPLETE" for row in members[profile["id"]]),
            "targets": [summarize_target(members[profile["id"]], target, report_days, scenario["horizon_days"])
                        for target in scenario.get("targets", [])],
            "daily_series": [], "metrics": {}, "economy": {}, "blockers": [], "dungeon_statistics": [],
            "evidence_levels": sorted(levels[profile["id"]])} for profile in scenario["profiles"]}
        query = """
            WITH ordered AS (
                SELECT profile,kind,day,metric,value,
                       row_number() OVER(PARTITION BY profile,kind,day,metric ORDER BY value) AS rn,
                       count(*) OVER(PARTITION BY profile,kind,day,metric) AS n
                FROM observations
            )
            SELECT profile,kind,day,metric,count(*),avg(value),
                   min(CASE WHEN rn=(n+9)/10 THEN value END),
                   min(CASE WHEN rn=(n+1)/2 THEN value END),
                   min(CASE WHEN rn=(9*n+9)/10 THEN value END)
            FROM ordered GROUP BY profile,kind,day,metric ORDER BY profile,kind,day,metric
        """
        for profile, kind, day, metric, count, mean, p10, p50, p90 in database.execute(query):
            target = profiles[profile]
            stats = {"n": count, "population": target["account_count"], "mean": mean, "p10": p10, "p50": p50, "p90": p90}
            if kind == "daily":
                target["daily_series"].append({"day": day, "metric": metric, **stats,
                    "missing_accounts": target["account_count"] - count,
                    "estimate_kind": "OBSERVED_COMPLETE_DAY_CONDITIONAL_ON_AVAILABLE_ACCOUNTS"})
            else:
                missing = target["account_count"] - count
                target["metrics"][metric] = {**stats, "unknown": missing,
                    "status": "OBSERVED" if not missing else "PARTIAL_POPULATION"}
        for profile, resource, reason, count, inflow, outflow, net in database.execute("""
                SELECT profile,resource,reason,count(*),sum(max(delta,0)),sum(max(-delta,0)),sum(delta)
                FROM flows GROUP BY profile,resource,reason ORDER BY profile,resource,reason"""):
            entry = profiles[profile]["economy"].setdefault(resource, {"inflow": 0, "outflow": 0, "net": 0,
                "events": 0, "by_reason": {}, "basis": "NET_CHANGE_PER_ACTION_NOT_GROSS_INTRAACTION_TRANSFERS",
                "incomplete_accounts": profiles[profile]["incomplete_account_count"]})
            entry["inflow"] += inflow; entry["outflow"] += outflow; entry["net"] += net; entry["events"] += count
            entry["by_reason"][reason] = net
        for profile, domain, reason, count, accounts, duration in database.execute("""
                SELECT profile,domain,reason,count(*),count(DISTINCT job),sum(duration)
                FROM blockers GROUP BY profile,domain,reason ORDER BY profile,domain,reason"""):
            profiles[profile]["blockers"].append({"domain": domain, "reason": reason, "count": count,
                "affected_accounts": accounts, "explicit_duration_ms": duration,
                "interpretation": "OBSERVED_CONDITION_NOT_ADDITIVE_CAUSAL_DAYS",
                "detailed_deficits": "PRESERVED_IN_ACCOUNT_EVENT_SHARDS"})
        for profile, dungeon, total, known, wins in database.execute("""
                SELECT profile,dungeon,count(*),count(cleared),sum(cleared)
                FROM runs GROUP BY profile,dungeon ORDER BY profile,dungeon"""):
            profiles[profile]["dungeon_statistics"].append({"dungeon_id": dungeon, "completed_settlements": total,
                "confirmed_clears": wins or 0, "confirmed_failures": known - (wins or 0),
                "unknown_outcomes": total - known, "conditional_clear_rate": wins / known if known else None,
                "evidence": "ACCOUNT_OUTCOMES_CONDITIONAL_ON_RECORDED_FIDELITY"})
        summary = {"schema_version": 1, "status": manifest["status"], "profiles": list(profiles.values()),
                   "account_count": len(manifest["jobs"]), "report_days": report_days,
                   "population_policy": "ALL_PLANNED_ACCOUNTS_INCLUDING_ERRORS_AND_NOT_YET_RUN",
                   "quantile_method": "EXACT_ORDER_STATISTICS_DISK_BACKED_NOT_COMPLETERS_ONLY",
                   "model_uncertainty_included": False}
        trace_rows = [json.loads(row[0]) for row in database.execute(
            "SELECT payload FROM expedition_trace ORDER BY profile,job,rowid")]
        xp_trace_rows = [json.loads(row[0]) for row in database.execute(
            "SELECT payload FROM expedition_xp_trace ORDER BY profile,job,rowid")]
        database.commit(); database.close()
        os.replace(temporary, output / "summary.sqlite")
        atomic_json(output / "summary.json", summary)
        from .fidelity import manifest as fidelity_manifest, seal_manifest
        contract = manifest.get("contract") or {}
        fidelity = fidelity_manifest(scenario, contract.get("snapshot_id", "SYNTHETIC_OR_MISSING_SOURCE"),
                                     contract.get("tool_source_hashes", {}), evidence_accounts)
        fidelity["cohort_status"] = manifest["status"]
        fidelity["planned_accounts"] = len(manifest["jobs"])
        fidelity["native_mid_account_resume"] = False
        fidelity["recorded_frozen_bank_files"] = contract.get("frozen_bank_files", {})
        fidelity = seal_manifest(fidelity)
        atomic_json(output / "fidelity_manifest.json", fidelity)
        write_csv(output / "model_coverage.csv", [{"profile_id": profile["id"],
                    "evidence_levels": sorted(levels[profile["id"]]),
                    "population": len(members[profile["id"]]),
                    "incomplete_accounts": profiles[profile["id"]]["incomplete_account_count"],
                    "model_accuracy_status": fidelity["accuracy_status"],
                    "kernel_bank_ids": sorted(banks)} for profile in scenario["profiles"]])
        write_csv(output / "accounts.csv", accounts_index)
        write_csv(output / "expedition_level_energy_trace.csv", trace_rows)
        write_csv(output / "energy_timeline.csv", trace_rows)
        write_csv(output / "expedition_xp_trace.csv", xp_trace_rows)
        write_csv(output / "profile_summary.csv", profile_summary_rows)
        write_csv(output / "playtime_milestones.csv", playtime_rows)
        write_csv(output / "wait_intervals.csv", wait_rows)
        with (output / "battle_trace.jsonl").open("w", encoding="utf-8") as stream:
            for row in battle_trace_rows:
                stream.write(canonical(row) + "\n")
        atomic_json(output / "xp_reconciliation.json", {"schema_version": 1, "accounts": xp_reconciliation_rows})
        atomic_json(output / "diagnostic_manifest.json", {
            "schema_version": 1,
            "snapshot_id": contract.get("snapshot_id"),
            "scenario_hash": contract.get("scenario_hash"),
            "scenario_id": scenario.get("id"),
            "execution_mode": (scenario.get("runtime") or {}).get("mode", "EXACT"),
            "tool_source_hashes": contract.get("tool_source_hashes", {}),
            "frozen_bank_files": contract.get("frozen_bank_files", {}),
            "time_model": scenario.get("timing", {}),
            "profile_count": len(scenario.get("profiles", [])),
            "planned_accounts": len(manifest.get("jobs", [])),
            "completed_accounts": sum(row.get("status") == "COMPLETE" for row in accounts_index),
            "comparison_kind": "SINGLE_COHORT_OBSERVATION",
        })
        write_csv(output / "targets.csv", [{"profile_id": p["profile_id"], **row}
                  for p in summary["profiles"] for row in p["targets"]])
        write_csv(output / "daily_series.csv", [{"profile_id": p["profile_id"], **row}
                  for p in summary["profiles"] for row in p["daily_series"]])
        write_csv(output / "bottlenecks.csv", [{"profile_id": p["profile_id"], **row}
                  for p in summary["profiles"] for row in p["blockers"]])
        links = ''.join('<tr><td>' + html.escape(row["job_id"]) + '</td><td>' + html.escape(row["status"]) + '</td><td>'
                        + ('<a href="' + html.escape(row["directory"]) + '/account.json">대원·성장·장비·일일 상태</a> | '
                           '<a href="' + html.escape(row["directory"]) + '/events.jsonl.gz">전체 원장</a>'
                           if row.get("directory") else '실행 결과 없음') + '</td></tr>' for row in accounts_index)
        document = ('<!doctype html><meta charset="utf-8"><title>대량 밸런스 분석</title>'
                    '<style>body{font-family:system-ui;max-width:1100px;margin:40px auto;line-height:1.7}'
                    'td,th{padding:10px;border-bottom:1px solid}table{border-collapse:collapse;width:100%}</style>'
                    '<h1>대량 밸런스 분석</h1><p>' + html.escape(manifest["status"]) + '</p>'
                    '<p>전체 예정 계정을 분모에 포함합니다. 근사 정확도는 별도 검증이 필요하며, '
                    '중단된 계정 내부는 최초 입력부터 다시 실행합니다. 완료 계정은 재지급·중복 출력하지 않습니다.</p>'
                    '<p><a href="summary.json">전체 요약</a> | <a href="targets.csv">목표 분포</a> | '
                    '<a href="daily_series.csv">일일 성장 통계</a> | <a href="cohort_manifest.json">실행·재개 근거</a></p>'
                    '<table><thead><tr><th>계정</th><th>상태</th><th>상세 근거</th></tr></thead><tbody>' + links + '</tbody></table>')
        (output / "dashboard.html").write_text(document, encoding="utf-8")
        return summary
    finally:
        database.close()
