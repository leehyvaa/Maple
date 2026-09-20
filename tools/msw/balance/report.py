"""Offline JSON/CSV/HTML reports with explicit evidence and input provenance."""
from __future__ import annotations

import csv
import hashlib
import html
import json
import os
from pathlib import Path
from typing import Any

from . import __version__
from .catalog_snapshot import canonical, write_json
from .metrics import summarize, finite
from .resource_ledger import account_ledger
from .scenario_schema import scenario_hash

PRIVATE_KEYS = {"ownerProfileCode", "publicOwnerId", "profileCode", "userId", "UserId", "payloadJson", "PayloadJson",
                "appliedOps", "appliedOpOrder", "financialOps", "financialOpOrder", "paidCrystalLedger",
                "processedRuns", "processedRunOrder", "receipt", "receipts", "engine_context", "appearance"}


def sanitized(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: sanitized(child) for key, child in value.items()
                if key not in PRIVATE_KEYS and not str(key).startswith("_")
                and not str(key).lower().endswith(("receipts", "receiptorder", "receiptjson"))}
    if isinstance(value, list):
        return [sanitized(child) for child in value]
    return value


def tool_hashes() -> dict[str, str]:
    root = Path(__file__).resolve().parent
    hashes = {}
    for folder, directories, filenames in os.walk(root):
        directories[:] = sorted(name for name in directories if name not in {"runs", "tests", "__pycache__"})
        for name in sorted(filenames):
            if name.endswith(".py"):
                path = Path(folder) / name
                hashes[path.relative_to(root).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return dict(sorted(hashes.items()))


def build_report(result: dict, scenario: dict, snapshot: Any) -> dict:
    from .reproducibility import replay_manifest
    from .fidelity import manifest as fidelity_manifest
    summary = summarize(result, scenario)
    partial = any(t["unknown"] for profile in summary["profiles"] for t in profile["targets"])
    partial = partial or any(str(c.get("status", "")).upper() in {"PARTIAL", "UNKNOWN", "UNSUPPORTED", "FAILED", "ERROR", "NOT_APPLIED"}
                             for c in result.get("coverage", []))
    partial = partial or any(str(a.get("status", "")).upper() in {"PARTIAL", "UNKNOWN", "UNSUPPORTED", "FAILED", "ERROR", "INCOMPLETE", "TRUNCATED"}
                             for a in result.get("accounts", []))
    all_accounts = sanitized(result.get("accounts", []))
    for account in all_accounts:
        account["resource_ledger"] = account_ledger(account)
        if account["resource_ledger"]["status"] == "FAIL_OBSERVATION_CONSERVATION":
            partial = True
            account["status"] = "INCOMPLETE"
            account["financial_observation_status"] = "UNRECONCILED_DO_NOT_ESTIMATE_END_STATE"
            account["milestone_status"] = {key: value if value == "REACHED" else "UNKNOWN"
                                             for key, value in account.get("milestone_status", {}).items()}
        partial = partial or any(str(c.get("status", "")).upper() in {"PARTIAL", "UNKNOWN", "UNSUPPORTED", "FAILED", "ERROR", "NOT_APPLIED"}
                                 for c in account.get("coverage", []))
        account["events"] = [event for event in account.get("events", []) if not _private_event(event)]
        for event in account["events"]:
            if event.get("kind") in {"ACTION", "LOGIN"}:
                details = event.get("details") or {}
                outcome = details.get("result", details)
                if outcome.get("supported") is False or outcome.get("status") == "UNSUPPORTED":
                    partial = True
    summary = summarize({**result, "accounts": all_accounts}, scenario)
    partial = partial or any(t["unknown"] for profile in summary["profiles"] for t in profile["targets"])
    no_results = not all_accounts
    status = "NO_ACCOUNT_RESULTS" if no_results else "PARTIAL_UNKNOWN_REMAINS" if partial else "COMPLETE_WITH_DECLARED_ASSUMPTIONS"
    fidelity = fidelity_manifest(scenario, snapshot.snapshot_id, tool_hashes(), all_accounts)
    return {"schema_version": 1, "tool_version": __version__, "status": status,
            "fidelity_manifest": fidelity,
            "performance": result.get("performance", {}),
            "snapshot_id": snapshot.snapshot_id, "scenario_hash": scenario_hash(scenario), "scenario": scenario,
            "input_provenance": {key: getattr(snapshot, "manifest", {}).get(key)
                                 for key in ("kind", "parent_snapshot_id", "changes")},
            "execution": {"tool_source_hashes": tool_hashes(), "native_msw_execution": False,
                          "host_elapsed_is_user_time": False, "live_database_writes": 0},
            "coverage": result.get("coverage", []), "warnings": result.get("warnings", []),
            "summary": summary, "accounts": all_accounts,
            "reproducibility": replay_manifest(all_accounts),
            "interpretation": {"time": "Milliseconds are elapsed since account start unless explicitly labelled epoch timestamps.",
                               "completion": "Complete means this declared horizon was simulated, not that every progression/diamond goal was reached or release-validated.",
                               "economy": "Net source state changes are reconciled to independent opening/closing balances; gross intra-action flows are not inferred.",
                               "growth": "Promotion, within-promotion level, ability and potential stay separate; a level reset is not a power-loss estimate.",
                               "censored": "Goal not reached by the observation horizon; retained in population quantiles.",
                               "unknown": "Goal cannot be estimated because a necessary input or execution path is unsupported.",
                               "blockers": "Observed conditions, not additive causal days. Parallel constraints may overlap."}}


def _private_event(event: dict) -> bool:
    if event.get("kind") != "STATE_DELTA":
        return False
    path = str(event.get("resource_id", "")).lower()
    return any(token in path for token in ("appliedop", "financialop", "receipt", "energyspendamount", "energyrefund",
                                           "processedrun", "publicowner", "profilecode", "dataversion", "schemaversion"))


def csv_value(value: Any) -> Any:
    if isinstance(value, (dict, list)):
        value = canonical(value)
    if value is None:
        return ""
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def write_csv(path: Path, rows: list[dict], fields: list[str] | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if fields is None:
        fields = list(dict.fromkeys(key for row in rows for key in row))
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: csv_value(row.get(key)) for key in fields})


def write_atlas(atlas: dict, output: Path) -> None:
    output.mkdir(parents=True, exist_ok=True)
    write_json(output / "atlas.json", atlas)
    write_json(output / "checks.json", atlas["checks"])
    write_csv(output / "knobs.csv", atlas["knobs"])
    write_csv(output / "resource_flows.csv", atlas["flows"])
    write_csv(output / "catalog_rows.csv", [{"table": t["table"], "domain": t["domain"], **row}
                                            for t in atlas["tables"] for row in t["rows"]])


def write_report(report: dict, output: Path) -> None:
    output.mkdir(parents=True, exist_ok=True)
    write_json(output / "report.json", report)
    write_json(output / "summary.json", report["summary"])
    write_json(output / "reproducibility.json", report.get("reproducibility", {}))
    fidelity = report.get("fidelity_manifest", {})
    write_json(output / "fidelity_manifest.json", fidelity)
    write_json(output / "performance.json", report.get("performance", {}))
    write_json(output / "accuracy_report.json", {
        "status": fidelity.get("accuracy_status", "INSUFFICIENT_VALIDATION"),
        "execution_mode": fidelity.get("execution_mode", "EXACT"),
        "independent_validation_performed": False,
        "accounting_match_is_not_model_accuracy": True,
        "note": "See separately executed fixed held-out validation; this report cannot certify its own outcomes."})
    write_csv(output / "model_coverage.csv", [{
        "profile_id": account["profile_id"], "seed": account["seed"],
        "execution_mode": (account.get("fidelity") or {}).get("execution_mode", "EXACT"),
        "evidence_level": (account.get("fidelity") or {}).get("evidence_level", "EXACT_HOST"),
        "conditional_on_model": (account.get("fidelity") or {}).get("conditional_on_model", False),
        "kernel_bank_ids": (account.get("fidelity") or {}).get("kernel_bank_ids", []),
        "independent_source_samples": "SEE_KERNEL_MANIFEST",
        "model_accuracy_status": fidelity.get("accuracy_status", "INSUFFICIENT_VALIDATION")
    } for account in report["accounts"]])
    write_json(output / "coverage.json", {"coverage": report["coverage"], "warnings": report["warnings"],
               "accounts": [{"profile_id": a["profile_id"], "seed": a["seed"], "status": a["status"],
                             "execution_control": a.get("execution_control"), "coverage": a.get("coverage"),
                             "resource_reconciliation": a.get("resource_ledger", {}).get("status")}
                            for a in report["accounts"]]})
    profiles = report["summary"]["profiles"]
    write_csv(output / "targets.csv", [{"profile_id": p["profile_id"], **t} for p in profiles for t in p["targets"]])
    write_csv(output / "daily_series.csv", [{"profile_id": p["profile_id"], **row} for p in profiles for row in p["daily_series"]])
    write_csv(output / "bottlenecks.csv", [{"profile_id": p["profile_id"], **row} for p in profiles for row in p["blockers"]])
    write_csv(output / "dungeon_statistics.csv", [{"profile_id": p["profile_id"], **row}
                                                  for p in profiles for row in p.get("dungeon_statistics", [])])
    events, daily, final, characters, resources = [], [], [], [], []
    skill_slots, equipment, engravings, stats, resource_flows, reconciliation, outcomes = [], [], [], [], [], [], []
    for account in report["accounts"]:
        identity = {"profile_id": account["profile_id"], "seed": account["seed"]}
        resource_flows.extend({**identity, **r} for r in account.get("resource_ledger", {}).get("flows", []))
        reconciliation.extend({**identity, **r} for r in account.get("resource_ledger", {}).get("reconciliation", []))
        outcomes.extend({**identity, "time_ms": e["time_ms"], "mode": e["kind"], "dungeon_id": e["resource_id"],
                         **(e.get("details") or {})} for e in account.get("events", [])
                        if e.get("kind") in {"EXPEDITION", "LEAGUE_MATCH"})
        events.extend({**identity, **row} for row in account.get("events", []))
        daily.extend({**identity, **row} for row in account.get("daily", []))
        for row in account.get("daily", []):
            for phase in ("start_snapshot", "end_snapshot"):
                snapshot_row = row.get(phase) or {}
                roster = snapshot_row.get("characters") or []
                if isinstance(roster, dict):
                    roster = [dict(character_id=key, **item) for key, item in roster.items() if isinstance(item, dict)]
                for character in roster:
                    if isinstance(character, dict):
                        characters.append({**identity, "day": row["day"], "phase": phase, **character})
                        char_key = {**identity, "day": row["day"], "phase": phase,
                                    "character_id": character.get("character_id"), "time_ms": snapshot_row.get("time_ms")}
                        metadata = character.get("skill_slot_metadata") or {}
                        for slot, skill_id in (character.get("skill_slots") or {}).items():
                            if slot != "schemaVersion":
                                skill_slots.append({**char_key, "slot": slot, **metadata.get(slot, {}), "skill_id": skill_id})
                        stats.extend({**char_key, "stat": key, "value": value}
                                     for key, value in (character.get("stats") or {}).items() if finite(value))
                        for slot, item in (character.get("equipped_items") or {}).items():
                            item_key = {**char_key, "equipment_slot": slot, "item_instance_id": item.get("item_instance_id"),
                                        "template_id": item.get("template_id"), "equipment_level": item.get("equipment_level")}
                            equipment.append(item_key)
                            engravings.extend({**item_key, **socket} for socket in item.get("engraving_sockets", []))
                if finite((snapshot_row.get("energy") or {}).get("current")):
                    resources.append({**identity, "day": row["day"], "phase": phase, "store": "energy",
                                      "resource_id": "energy", "amount": snapshot_row["energy"]["current"]})
                if finite(snapshot_row.get("gold")):
                    resources.append({**identity, "day": row["day"], "phase": phase, "store": "gold", "resource_id": "gold", "amount": snapshot_row["gold"]})
                for store in ("wallet", "stackables"):
                    for resource_id, amount in (snapshot_row.get(store) or {}).items():
                        if resource_id != "schemaVersion" and finite(amount):
                            resources.append({**identity, "day": row["day"], "phase": phase, "store": store, "resource_id": resource_id, "amount": amount})
        final.append({**identity, "state": account.get("final_state"), "metrics": account.get("metrics"),
                      "milestones": account.get("milestones"), "status": account.get("status")})
    write_csv(output / "events.csv", events)
    write_csv(output / "daily.csv", daily)
    write_csv(output / "characters.csv", characters)
    write_csv(output / "skill_slots.csv", skill_slots)
    write_csv(output / "character_stats.csv", stats)
    write_csv(output / "equipped_items.csv", equipment)
    write_csv(output / "engraving_sockets.csv", engravings)
    write_csv(output / "resource_flows.csv", resource_flows)
    write_csv(output / "resource_reconciliation.csv", reconciliation)
    write_csv(output / "run_outcomes.csv", outcomes)
    write_csv(output / "daily_resources.csv", resources)
    write_csv(output / "economy.csv", [{"profile_id": p["profile_id"], "population": p["account_count"], "resource_id": key, **row}
                                       for p in profiles for key, row in p["economy"].items()])
    write_json(output / "metric_catalog.json", metric_catalog(report))
    write_json(output / "final_accounts.json", final)
    with (output / "events.jsonl").open("w", encoding="utf-8") as stream:
        for event in events:
            stream.write(canonical(event) + "\n")
    (output / "dashboard.html").write_text(render_dashboard(report), encoding="utf-8")


def metric_catalog(report: dict) -> dict:
    paths = sorted({row["metric"] for p in report["summary"]["profiles"] for row in p["daily_series"]})
    metrics = []
    for path in paths:
        leaf = path.split(".")[-1]
        if leaf.endswith("_ms"):
            unit = "MILLISECONDS"
        elif leaf in {"gold", "meso"}:
            unit = "MESO"
        elif ".energy." in path or leaf == "energy_cap_loss":
            unit = "ENERGY_OPPORTUNITY_EQUIVALENT" if leaf == "energy_cap_loss" else "ENERGY"
        elif leaf == "level":
            unit = "LEVEL_WITHIN_PROMOTION"
        elif "promotion" in leaf:
            unit = "PROMOTION_STAGE"
        else:
            unit = "SOURCE_NUMERIC_VALUE"
        metrics.append({"path": path, "unit": unit, "source": "Recorded per-account daily state in daily.csv",
                        "aggregation": "Per day across all accounts exposing this value; n is recorded",
                        "user_time_assumption": "assumed" in path or "simulated_run_time" in path})
    return {"schema_version": 1, "snapshot_id": report["snapshot_id"], "metrics": metrics,
            "time_origin": "Scenario account start; day is zero-based in raw daily data, one-based in dashboard",
            "no_power_inference": "Character level, promotion and ability are distinct; none is substituted for clear probability."}


def render_dashboard(report: dict) -> str:
    """Self-contained dashboard; all chart coordinates come from recorded report data."""
    data = canonical({"summary": report["summary"], "coverage": report["coverage"],
                      "warnings": report["warnings"], "scenario": report["scenario"]}).replace("<", "\\u003c")
    title = html.escape(str(report["scenario"].get("id", "DungeonExplorers")))
    status = html.escape(report["status"])
    snapshot = html.escape(report["snapshot_id"])
    template = '''<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>성장·경제 분석 | __TITLE__</title><style>
:root{font-family:system-ui,"Malgun Gothic",sans-serif;color:#253449;background:#f3f6fa}body{margin:0}main{max-width:1200px;margin:auto;padding:32px}h1{margin:8px 0;font-size:30px}h2{margin-top:0;font-size:19px}.eyebrow{letter-spacing:.13em;font-size:12px}.meta{font-size:12px;overflow-wrap:anywhere;color:#56687d}.banner{padding:16px;border-left:5px solid #d99323;background:#fff6df;margin:22px 0;line-height:1.7}.panel{background:white;border:1px solid #dce5f0;padding:22px;margin:18px 0;border-radius:10px;overflow:auto}table{border-collapse:collapse;width:100%;font-size:13px}th,td{padding:10px;border-bottom:1px solid #e3eaf3;text-align:left;vertical-align:top}th{background:#eef3f9}select{padding:8px;max-width:100%;margin:5px 12px 10px 0}svg{width:100%;min-width:560px;height:310px}.legend{display:flex;flex-wrap:wrap;gap:20px;font-size:13px}p{line-height:1.7}.note{font-size:12px;color:#62738a}.links a{margin-right:18px}code{overflow-wrap:anywhere}summary{cursor:pointer}pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:12px}.grid{display:grid;grid-template-columns:1fr 1fr;gap:18px}@media(max-width:800px){main{padding:16px}.grid{display:block}}</style>
<main><div class="eyebrow">DUNGEON EXPLORERS · BALANCE LAB</div><h1>성장·경제·플레이타임</h1>
<p>__TITLE__</p><div class="meta">입력 버전 __SNAPSHOT__</div>
<div class="banner"><strong>__STATUS__</strong><br>실제 MSW 플레이 측정이 아닌 고정 소스의 호스트 실행입니다. 접속 패턴·한 판 시간은 아래 시나리오의 입력 조건입니다. 미검증 경로는 느린 성장으로 환산하지 않습니다.</div>
<p class="links"><a href="report.json">전체 JSON</a><a href="events.csv">행동·재화 원장</a><a href="daily.csv">계정별 일일 상태</a><a href="data/knobs.csv">수치·출처 목록</a><a href="data/atlas.json">전체 데이터 지도</a></p>
<section class="panel"><h2>목표 달성 기간</h2><p class="note">P10·P50·P90의 분모에는 미달성 계정도 포함합니다. UNKNOWN은 계산 경로가 불완전하다는 뜻이며, 빈 값은 0일이 아닙니다.</p><div id="targets"></div></section>
<section class="panel"><h2>시간에 따른 성장</h2><label>지표 <select id="metric"></select></label><div id="growth"></div><div id="growthLegend" class="legend"></div><p class="note">실선은 계정 표본의 중앙값입니다. 날짜는 계정 시작 기준이며, 표시되는 값은 실제 보고된 일일 상태만 사용합니다.</p></section>
<section class="panel"><h2>목표 달성률</h2><select id="targetSelect"></select><div id="attainment"></div><div id="attainmentLegend" class="legend"></div></section>
<div class="grid"><section class="panel"><h2>재화 흐름</h2><div id="economy"></div><p class="note">표본 계정 전체 합계입니다. 동일 행동 내부에서 상쇄된 흐름은 순변동으로 기록될 수 있습니다. 회복 기회 손실은 실제 재화 차감과 별개입니다.</p></section><section class="panel"><h2>확인된 성장 병목</h2><div id="blockers"></div><p class="note">병목 출현 횟수는 원인별 소요일이 아닙니다. 중첩된 시간 제약을 합산하지 않습니다.</p></section></div>
<section class="panel"><h2>검증 범위와 가정</h2><div id="coverage"></div><details><summary>원본 시나리오</summary><pre id="scenario"></pre></details></section></main>
<script id="data" type="application/json">__DATA__</script><script>
const d=JSON.parse(document.getElementById('data').textContent), ps=d.summary.profiles;
const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const n=v=>v===null||v===undefined?'—':typeof v==='number'?Number(v.toFixed(3)).toLocaleString():esc(v);
const table=(headers,rows)=>'<table><thead><tr>'+headers.map(h=>'<th>'+esc(h)+'</th>').join('')+'</tr></thead><tbody>'+rows.map(r=>'<tr>'+r.map(v=>'<td>'+v+'</td>').join('')+'</tr>').join('')+'</tbody></table>';
document.getElementById('targets').innerHTML=table(['프로필','목표','도달 / 전체','P10 일','P50 일','P90 일','미달성','UNKNOWN'],ps.flatMap(p=>p.targets.map(t=>[esc(p.profile_id),esc(t.label),t.reached+' / '+t.population,n(t.p10_days),n(t.p50_days),n(t.p90_days),t.censored,t.unknown])));
document.getElementById('economy').innerHTML=table(['프로필 / 재화','유입','유출','순변동'],ps.flatMap(p=>Object.entries(p.economy).map(([k,v])=>[esc(p.profile_id+' / '+k),n(v.inflow),n(v.outflow),n(v.net)])));
document.getElementById('blockers').innerHTML=table(['프로필','사유','횟수','영향 계정'],ps.flatMap(p=>p.blockers.map(v=>[esc(p.profile_id),esc(v.reason),v.count,v.affected_accounts])));
document.getElementById('coverage').innerHTML=table(['영역','상태','근거','범위'],d.coverage.map(v=>[esc(v.domain),esc(v.status),esc(v.source),esc(v.detail)]))+'<pre>'+esc(d.warnings.join('\n'))+'</pre>';
document.getElementById('scenario').textContent=JSON.stringify(d.scenario,null,2);
const colors=['#126d9e','#b44b32','#68811f','#785aa6','#bf790d','#288574'];
function chart(target,legend,series){const points=series.flatMap(s=>s.points).filter(p=>Number.isFinite(p[0])&&Number.isFinite(p[1]));if(!points.length){document.getElementById(target).innerHTML='<p>검증된 시계열이 없습니다.</p>';document.getElementById(legend).innerHTML='';return;}const W=1050,H=290,L=70,R=25,T=15,B=45,xmax=Math.max(1,...points.map(p=>p[0])),lo=Math.min(0,...points.map(p=>p[1])),hi=Math.max(1,...points.map(p=>p[1])),x=v=>L+v/xmax*(W-L-R),y=v=>H-B-(v-lo)/(hi-lo)*(H-T-B);let svg='<svg viewBox="0 0 '+W+' '+H+'" role="img" aria-label="측정 결과 시계열">';for(let i=0;i<5;i++){let v=lo+(hi-lo)*i/4;svg+='<path d="M'+L+' '+y(v)+'H'+(W-R)+'" stroke="#e3eaf3"/><text x="'+(L-8)+'" y="'+(y(v)+4)+'" text-anchor="end" font-size="11">'+n(v)+'</text>';}for(let i=0;i<6;i++){let v=xmax*i/5;svg+='<text x="'+x(v)+'" y="'+(H-17)+'" text-anchor="middle" font-size="11">'+n(v)+'</text>';}series.forEach((s,i)=>{const p=s.points.filter(p=>Number.isFinite(p[0])&&Number.isFinite(p[1]));svg+='<polyline fill="none" stroke="'+colors[i%colors.length]+'" stroke-width="2.5" points="'+p.map(p=>x(p[0])+','+y(p[1])).join(' ')+'"/>';p.forEach(p=>svg+='<circle cx="'+x(p[0])+'" cy="'+y(p[1])+'" r="3" fill="'+colors[i%colors.length]+'"><title>'+esc(s.name)+': '+n(p[0])+'일 / '+n(p[1])+'</title></circle>');});svg+='<text x="'+(W-20)+'" y="'+(H-1)+'" text-anchor="end" font-size="11">계정 경과일</text></svg>';document.getElementById(target).innerHTML=svg;document.getElementById(legend).innerHTML=series.map((s,i)=>'<span style="color:'+colors[i%colors.length]+'">━ '+esc(s.name)+'</span>').join('');}
const metrics=[...new Set(ps.flatMap(p=>p.daily_series.map(r=>r.metric)))].sort(), ms=document.getElementById('metric');metrics.forEach(m=>ms.add(new Option(m,m)));function growth(){chart('growth','growthLegend',ps.map(p=>({name:p.profile_id,points:p.daily_series.filter(r=>r.metric===ms.value).map(r=>[r.day+1,r.p50])})));}ms.onchange=growth;growth();
const targets=[...new Set(ps.flatMap(p=>p.targets.map(t=>t.target_id)))],ts=document.getElementById('targetSelect');targets.forEach(t=>ts.add(new Option(t,t)));function attainment(){chart('attainment','attainmentLegend',ps.map(p=>{const t=p.targets.find(t=>t.target_id===ts.value);return {name:p.profile_id+(t?.unknown?' (확인된 하한)':''),points:(t?.attainment||[]).map(r=>[r.day,r.fraction*100])};}));}ts.onchange=attainment;attainment();
</script></html>'''
    from .dashboard_detail import append_detail_views
    document = template.replace("__TITLE__", title).replace("__STATUS__", status).replace("__SNAPSHOT__", snapshot).replace("__DATA__", data)
    fidelity = report.get("fidelity_manifest", {})
    if fidelity.get("execution_mode", "EXACT") != "EXACT":
        notice = ('<div class="banner"><strong>분석 모드: ' + html.escape(str(fidelity.get("execution_mode")))
                  + '</strong><br>증거 수준: ' + html.escape(", ".join(fidelity.get("evidence_levels", [])))
                  + '<br>근사 결과에 조건부로 원본 정산·성장을 적용한 분석입니다. '
                    '표본 재사용 횟수는 독립 원본 표본 수가 아니며, 표시된 분위수는 모형 정확도 인증이 아닙니다. '
                    '계산하지 않은 전투 프레임을 원본 리플레이로 제공하지 않습니다. '
                    '<a href="fidelity_manifest.json">실행·모형 근거</a> / '
                    '<a href="accuracy_report.json">정확도 검증 상태</a></div>')
        document = document.replace('<section class="panel">', notice + '<section class="panel">', 1)
    return append_detail_views(document, report)
