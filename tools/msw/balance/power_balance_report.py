"""Write auditable balance evidence, including incomplete and unsuccessful outcomes."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import shutil
import statistics as st
from datetime import datetime, timezone
from pathlib import Path

from .power_balance_measure import PROTOCOL, bootstrap_ci


def load_rows(work, folder):
    result = {}
    for path in sorted((work / folder).glob("*.json")):
        value = json.loads(path.read_text(encoding="utf-8"))
        if value.get("protocol") != PROTOCOL:
            raise ValueError("Stale measurement protocol: " + str(path))
        result[value["target"]["id"]] = value
    return result


def dump_csv(path, rows):
    if not rows:
        path.write_text("", encoding="utf-8-sig")
        return
    fields = list(dict.fromkeys(key for row in rows for key in row))
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def publication_history(work, measurement_identity):
    """Partial numeric releases are evidence of edits, not of overall completion."""
    history = []
    for path in sorted(work.glob("publication*/receipt.json")):
        receipt = json.loads(path.read_text(encoding="utf-8"))
        if not receipt.get("applied"):
            continue
        if (receipt.get("protocol") != PROTOCOL
                or receipt.get("measurement_identity") != measurement_identity):
            raise ValueError("Publication belongs to a different experiment: " + str(path))
        history.append((path, receipt))
    return history


def group_averages(results, label, expected=None):
    output = []
    population = expected if expected is not None else results
    groups = sorted({(r["target"]["slot"], r["target"]["tier"]) for r in population.values()})
    previous = {}
    for group, tier in groups:
        rows = [r for r in results.values() if (r["target"]["slot"], r["target"]["tier"]) == (group, tier)]
        expected_ids = {key for key, r in population.items()
                        if (r["target"]["slot"], r["target"]["tier"]) == (group, tier)}
        measured_ids = {key for key, r in results.items()
                        if (r["target"]["slot"], r["target"]["tier"]) == (group, tier)}
        values = [r["score"] for r in rows]
        observed = [v for v in values if v is not None]
        complete = bool(rows) and len(observed) == len(rows) and measured_ids == expected_ids
        mean = st.mean(observed) if complete else None
        solo = st.mean(r["standalone"] for r in rows) if complete else None
        high = st.mean(r["high"] for r in rows) if complete else None
        prior = previous.get(group)
        ratio = mean / prior[1] if mean is not None and prior is not None and prior[1] > 0 and prior[0] == tier - 1 else None
        seed_blocks = []
        if complete and all(r.get("score_seed_blocks") for r in rows):
            if len({len(r["score_seed_blocks"]) for r in rows}) != 1:
                raise ValueError("Unpaired aggregate seed counts")
            seed_blocks = [st.mean(r["score_seed_blocks"][i] for r in rows) for i in range(len(rows[0]["score_seed_blocks"]))]
        ci = bootstrap_ci(seed_blocks)
        ratio_status = "NO_ADJACENT_POSITIVE_BASELINE" if ratio is None else "POINT_ESTIMATE_ONLY"
        if ratio is not None and prior[2] is not None and prior[2][0] <= 0:
            ratio_status = "UNSTABLE_DENOMINATOR_CI_INCLUDES_ZERO"
        target = st.mean(r["combat_target"] for r in rows) if complete and all("combat_target" in r for r in rows) else None
        total_target = st.mean(r["total_value_target"] for r in rows) if complete and all("total_value_target" in r for r in rows) else None
        # Exploration credit is an estimate in the same accounting budget, NOT
        # an observed battle contribution. Its total is never labelled combat.
        utility_credit = st.mean(r["total_value_target"] - r["combat_target"] for r in rows) if total_target is not None else None
        output.append({"phase": label, "group": group, "tier": tier, "count": len(rows),
            "expected_count": len(expected_ids), "complete_tier": complete,
            "partial_observed_mean_pp": st.mean(observed) if observed else None,
            "standalone_pp": solo, "selected_high_pp": high, "score_pp": mean,
            "score_ci95_low": ci[0] if ci else None, "score_ci95_high": ci[1] if ci else None,
            "previous_tier_ratio": ratio, "increase_percent": (ratio - 1) * 100 if ratio is not None else None,
            "growth_ratio_status": ratio_status,
            "mean_combat_target_pp": target, "mean_total_budget_target_pp": total_target,
            "estimated_exploration_credit_pp": utility_credit,
            "combat_plus_estimated_utility": mean + utility_credit if mean is not None and utility_credit is not None else None,
            "provisional_items": sum(bool(r.get("provisional", label != "validation")) for r in rows)})
        if mean is not None:
            previous[group] = (tier, mean, ci)
    return output


def fmt(value, digits=3):
    return "미산출" if value is None else f"{value:.{digits}f}"


def refinement_baseline(final):
    """Recover the paired, same-holdout baseline, not the tuning baseline."""
    packages = final.get("baseline_same_package_records")
    score = final.get("baseline_same_package")
    if not packages or not score:
        return None
    selected = final["selected"]
    solo = packages["solo"]["seed_contributions"]
    high = packages[selected]["seed_contributions"]
    if len(solo) != len(high) or len(solo) != final["seed_blocks"]:
        raise ValueError("Unpaired refinement baseline blocks")
    blocks = [.7 * a + .3 * b for a, b in zip(solo, high)]
    synergy_ci = bootstrap_ci([b-a for a,b in zip(solo, high)])
    reproduced = selected == "solo" or (synergy_ci is not None and synergy_ci[0] > 0)
    return {**final, **score, "row": final["target"]["row"], "packages": packages,
            "score_seed_blocks": blocks, "score_ci95": bootstrap_ci(blocks),
            "synergy_gain_ci95": synergy_ci, "synergy_reproduced_conservative": reproduced,
            "provisional": not reproduced,
            "measured_effect_version": "ORIGINAL_SAME_HOLDOUT"}


def refinement_delta(final):
    baseline = refinement_baseline(final)
    if baseline is None:
        return {}
    delta = [after-before for before, after in zip(baseline["score_seed_blocks"], final["score_seed_blocks"])]
    ci = bootstrap_ci(delta, 500)
    return {"baseline_same_holdout_pp": baseline["score"],
            "change_same_holdout_pp": final["score"] - baseline["score"],
            "change_ci95_low": ci[0] if ci else None, "change_ci95_high": ci[1] if ci else None,
            "target_error_before_pp": abs(baseline["score"] - final["combat_target"]),
            "target_error_after_pp": abs(final["score"] - final["combat_target"])}


def current_equipment_records(validation, live_rows):
    """Only attach final evidence to effects actually present in the live CSV.

    Unchanged items use the original row's SAME final seeds, not the candidate's
    score. Unrelated concurrent changes have no matching evidence and stay absent.
    This is a data/evidence match, not native Maker or all-loadout verification.
    """
    from .power_balance_publish import same_cell
    noncombat = {"displayName", "powerScore", "sortOrder", "enabled", "dropEnabled", "legacyAlias", "sourceItemId"}
    lookup = {r["templateId"]: r for r in live_rows}
    matched = {}
    for identifier, final in validation.items():
        if final["target"]["kind"] != "equipment" or identifier not in lookup:
            continue
        live = lookup[identifier]
        same = lambda row: all(same_cell(live.get(k, ""), row.get(k, ""), k)
                               for k in (set(live) | set(row)) - noncombat)
        if same(final["row"]):
            matched[identifier] = {**final, "measured_effect_version": "CANDIDATE_PRESENT"}
        elif same(final["target"]["row"]):
            baseline = refinement_baseline(final)
            if baseline is not None:
                matched[identifier] = baseline
    return matched


def build_report(work, out):
    baseline = load_rows(work, "baseline-results")
    fits = load_rows(work, "fit-results")
    validation = load_rows(work, "validation-results")
    if not baseline:
        raise ValueError("No measured baseline")
    identities = {r["measurement_identity"] for group in (baseline, fits, validation) for r in group.values()}
    if len(identities) != 1:
        raise ValueError("Mixed measurement source identities")
    out.mkdir(parents=True, exist_ok=True)
    rows, outliers, changes = [], [], []
    for identifier, base in baseline.items():
        target = base["target"]
        fit, final = fits.get(identifier), validation.get(identifier)
        if final is not None and (fit is None or final["row"] != fit["row"]):
            raise ValueError("Validation no longer matches selected candidate: " + identifier)
        row = {"id": identifier, "name": target["label"], "kind": target["kind"], "group": target["slot"], "tier": target["tier"],
               "baseline_training_pp": base["score"], "fit_training_pp": fit["score"] if fit else None,
               "validation_standalone_pp": final["standalone"] if final else None,
               "validation_selected_high_pp": final["high"] if final else None,
               "validation_final_pp": final["score"] if final else None,
               "validation_ci95_low": final["score_ci95"][0] if final and final.get("score_ci95") else None,
               "validation_ci95_high": final["score_ci95"][1] if final and final.get("score_ci95") else None,
               "combat_target_pp": fit["combat_target"] if fit else None,
               "synergy_package": fit["selected"] if fit else None,
               "synergy_reproduced": final.get("synergy_reproduced_conservative") if final else None,
               "provisional": final.get("provisional") if final else True,
               "fit_status": fit["fit_status"] if fit else "NOT_RUN",
               "reserved_exploration_fraction": (base.get("utility") or {}).get("reserved_fraction", 0),
               "training_seed_blocks": base["seed_blocks"],
               "validation_seed_blocks": final["seed_blocks"] if final else 0,
               "auxiliary_seed_blocks": final["auxiliary_seed_blocks"] if final else 0}
        if final:
            auxiliary = final["auxiliary_1v1"]
            row["auxiliary_1v1_pp"] = .7 * auxiliary["solo"]["contribution"] + .3 * auxiliary[final["selected"]]["contribution"]
            row["saturated_contexts"] = sum(p["saturated_contexts"] for p in final["packages"].values())
            row.update(refinement_delta(final))
        rows.append(row)
        measured = final or fit
        if measured is not None:
            desired = measured["combat_target"]
            deviation = measured["score"] / desired - 1 if desired > 0 and measured["score"] is not None else None
            reasons = []
            if not final: reasons.append("독립 검증 미실시")
            if deviation is not None and abs(deviation) > .10: reasons.append("초기 검토 범위 ±10% 이탈(사용자 확정 합격선 아님)")
            if measured["score"] is None or measured["score"] <= 0 < desired: reasons.append("양의 전투 기여 미확인")
            if final and not final["synergy_reproduced_conservative"]: reasons.append("선택한 시너지 고점 재현 미확인")
            if reasons: outliers.append({**row, "relative_target_deviation": deviation, "review_reasons": "; ".join(reasons)})
        if fit:
            for key, before in target["row"].items():
                after = fit["row"][key]
                if before != after:
                    try:
                        equal = json.loads(before) == json.loads(after) if key.endswith("Json") else float(before) == float(after)
                    except (ValueError, TypeError):
                        equal = False
                    if not equal:
                        changes.append({"id": identifier, "field": key, "before": before, "candidate_after": after})
    population = baseline
    if (work / "refinement-manifest.json").exists():
        population = load_rows(work.parent, "baseline-results")
        if not population or not set(baseline).issubset(population):
            raise ValueError("Refinement is missing its original target population")
    averages = sum((group_averages(group, label, population) for group, label in ((baseline, "baseline_training"), (fits, "fit_training"), (validation, "validation"))), [])
    dump_csv(out / "items.csv", rows)
    dump_csv(out / "averages.csv", averages)
    dump_csv(out / "outliers.csv", outliers)
    live_catalog = Path(__file__).resolve().parents[3] / "RootDesk/MyDesk/Data/Catalogs/EquipmentCatalogData.csv"
    current = {}
    if live_catalog.exists():
        with live_catalog.open(encoding="utf-8-sig", newline="") as stream:
            current = current_equipment_records(validation, list(csv.DictReader(stream)))
        dump_csv(out / "current_effect_averages.csv", group_averages(current, "current_effect", population))
        dump_csv(out / "current_effect_items.csv", [
            {"id": key, "score_pp": value["score"], "standalone_pp": value["standalone"],
             "selected_high_pp": value["high"], "measured_effect_version": value["measured_effect_version"]}
            for key, value in current.items()])
    (out / "candidate_changes.json").write_text(json.dumps(changes, ensure_ascii=False, indent=2), encoding="utf-8")
    publications = publication_history(work, next(iter(identities)))
    published_ids = sorted({identifier for _, receipt in publications for identifier in receipt.get("target_ids", [])})
    training_blocks = sorted({r["seed_blocks"] for r in baseline.values()})
    status = {"schema": 1, "protocol": PROTOCOL, "measurement_identity": next(iter(identities)),
              "report_generated_at_utc": datetime.now(timezone.utc).isoformat(),
              "expected_targets": 228, "baseline_targets": len(baseline), "fitted_targets": len(fits), "validated_targets": len(validation),
              "actual_new_battles_by_phase": {label: sum(r["new_battles"] for r in group.values()) for group, label in
                  ((baseline, "baseline"), (fits, "fitting"), (validation, "validation"))},
              "numeric_publication_receipt_exists": bool(publications),
              "publication_receipt_count": len(publications), "historically_published_target_ids": published_ids,
              "all_targets_have_publication_receipts": len(published_ids) == 228 and set(published_ids) == set(population),
              "independent_all_targets_complete": len(validation) == 228, "review_outliers": len(outliers),
              "provisional_validation_targets": sum(r.get("provisional", True) for r in validation.values()),
              "current_equipment_effects_matched_to_holdout": len(current),
              "maker_verified": False, "balance_goal_verified": False,
              "limitations": ["고정 상대군에 대한 승·무·패 점수 기여도이며 범용 전투력이 아님",
                  "신뢰구간은 고정 콘텐츠 내 시드 변동만 반영", "탐험 가치는 명시적 시나리오 가정으로 추정",
                  "Maker refresh/build/play/log 검증 미실시", "전체 성장률과 미해결 아웃라이너를 별도 판정해야 함"]}
    (out / "verification.json").write_text(json.dumps(status, ensure_ascii=False, indent=2), encoding="utf-8")
    for name in ("anchors.json", "reference-population.json", "baseline-completion.json", "fit-completion.json", "validate-completion.json"):
        if (work / name).exists(): shutil.copy2(work / name, out / name)
    # Keep raw experiment records with exact seeds/opponent profiles. This is
    # durable evidence, not a temporary log or a second fabricated benchmark.
    for folder in ("baseline-results", "fit-results", "validation-results"):
        for source in sorted((work / folder).glob("*.json")):
            destination = out / "evidence" / folder / source.name
            destination.parent.mkdir(parents=True, exist_ok=True)
            if not destination.exists() or source.read_bytes() != destination.read_bytes():
                shutil.copy2(source, destination)
    for path, receipt in publications:
        destination = out / "publication-receipts" / path.parent.name / "receipt.json"
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, destination)
        if receipt.get("scope") == "ALL_TARGETS":
            shutil.copy2(path, out / "publication-receipt.json")
    chosen = "validation" if validation else "fit_training" if fits else "baseline_training"
    lines = ["# 아이템·스킬 실측 밸런싱 보고서", "", "## 검증 상태", "",
        f"변경 전 측정 {len(baseline)}/228, 수치 후보 탐색 {len(fits)}/228, 독립 검증 {len(validation)}/228.",
        "전체 목표 달성을 검증한 최종 완료 보고서가 아니다. 미검증·미재현·아웃라이너를 아래 원자료에 남겼다.",
        f"실제 정본 반영 기록: {len(publications)}건, 대상 {len(published_ids)}개. 부분 반영은 전체 완료를 뜻하지 않는다.",
        "Maker 런타임 검증: 미실시.", "", "## 점수와 표본", "",
        "주 평가 3대3, 보조 1대1. 실제 승 1 / 무승부 0.5 / 패 0을 사용하며, 대상의 기여도는 대상 제거 대비 평균 점수 증가분(퍼센트포인트)이다.",
        "단독 70% + 훈련에서 선택하고 독립 검증에서 재선택하지 않은 시너지 고점 30%. 기존 powerScore나 캐릭터 전체 전투력 증가율이 아니다.",
        f"이 보고서의 훈련 시드 블록 수: {training_blocks}. 주 검증 24개, 보조 검증 6개. 실제 좌우 전투는 같은 시드 블록으로 묶는다. 각 상대·동료의 전투 정의를 동결했다.",
        "예전 1,386,896회 분석 보고서를 새 밸런싱 결과로 재사용하지 않았다.", "", "## 레벨·등급별 관측", "",
        f"표에 사용한 단계: `{chosen}`. 훈련 결과와 독립 검증을 혼동하지 말 것.", "",
        "일부 대상만 끝난 단계는 전체 평균·증가율을 산출하지 않는다. 부분 관측 평균은 CSV의 별도 열에만 기록한다.", "",
        "| 구분 | 단계 | 완료/전체 | 단독 | 고점 | 70:30 | 전 단계 증가 |", "|---|---:|---:|---:|---:|---:|---:|"]
    for row in averages:
        if row["phase"] == chosen:
            increase = fmt(row['increase_percent'], 1) + "%" if row['increase_percent'] is not None else "미산출"
            lines.append(f"| {row['group']} | {row['tier']} | {row['count']}/{row['expected_count']} | {fmt(row['standalone_pp'])} | {fmt(row['selected_high_pp'])} | {fmt(row['score_pp'])} | {increase} |")
    lines += ["", "탐험 효과가 있는 아이템은 전투 점수와 탐험 가치 예약을 별도로 기록했다. 탐험 예약은 실측 전투 기여도로 가장하지 않는다.",
              "`items.csv`의 same_holdout/change 열은 후보와 원래 수치를 같은 독립 시드에서 비교한 결과다. 훈련 점수와 검증 점수를 서로 빼지 않는다.",
              "`current_effect_averages.csv`는 정본에 실제 존재하는 효과만 독립 측정과 연결한다. 미반영 후보의 점수를 현재 아이템 점수로 표시하지 않으며, 증거가 없는 변경이나 부분 단계는 평균을 비워 둔다.",
              "전체 단계·신뢰구간·추정 총 예산은 `averages.csv`, 모든 대상은 `items.csv`, 검토 대상은 `outliers.csv`에 있다.",
              "", "## 수치·증거 파일", "", "`candidate_changes.json`은 후보 차이다. 실제 반영 이력은 `publication-receipts/`의 개별 영수증에서 확인한다. 전체 대상 영수증만 `publication-receipt.json`에도 복사한다. 이력 존재는 이후 다른 편집까지 포함한 현재 정본의 동일성이나 성장 목표 통과를 보증하지 않는다.",
              "`evidence`에는 상대별 승률, 시드별 처리/대조 결과, 선택한 시너지, 후보 탐색 기록이 있다. 원본과 반영 전 입력은 프로젝트 밖 작업 폴더에 보존했다.",
              "", "방법론: `tools/msw/balance/POWER_BALANCE.md`. 재개 상태: `Docs/plan/Item_Skill_Balance_Execution_20260927.md`."]
    (out / "REPORT_KO.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return status


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(build_report(args.work, args.out), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
