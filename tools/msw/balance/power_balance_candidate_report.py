"""Report a frozen candidate round without treating training or unused rows as live."""
from __future__ import annotations

import argparse
import csv
import json
import shutil
from pathlib import Path

from .power_balance_report import dump_csv, fmt
from .power_balance_publish import same_cell

EQUIPMENT_FIELDS = ("attack", "rangeBonusCells", "physicalReduction", "magicReduction",
                    "elementResistJson", "optionsJson")


def effect_values(target, row):
    if target["kind"] == "equipment":
        return {key: json.loads(row[key] or "{}") if key.endswith("Json") else row[key]
                for key in EQUIPMENT_FIELDS}
    return json.loads(row["parametersJson"])


def matches_effect(target, expected, actual):
    if actual is None:
        return False
    fields = EQUIPMENT_FIELDS if target["kind"] == "equipment" else ("parametersJson",)
    return all(key in actual and same_cell(actual[key], expected[key], key) for key in fields)


def build_report(work, out, root):
    manifest = json.loads((work / "round-manifest.json").read_text(encoding="utf-8"))
    expected = [t["id"] for t in manifest["plan"]["targets"]]
    if len(set(expected)) != len(expected):
        raise ValueError("Duplicate targets")
    live = {}
    for catalog, key in (("EquipmentCatalogData", "templateId"),
                         ("UniqueSkillEvolutionData", "stageSkillId"), ("MonsterSkillData", "skillId")):
        with (root / f"RootDesk/MyDesk/Data/Catalogs/{catalog}.csv").open(encoding="utf-8-sig", newline="") as stream:
            live.update({r[key]: r for r in csv.DictReader(stream)})
    rows, records, changes = [], [], []
    for identifier in expected:
        fit_path = work / "fit-results" / (identifier + ".json")
        final_path = work / "validation-results" / (identifier + ".json")
        if not fit_path.exists():
            rows.append({"id": identifier, "status": "DEVELOPMENT_INCOMPLETE"})
            continue
        fit = json.loads(fit_path.read_text(encoding="utf-8"))
        if fit.get("round_identity") != manifest["identity"]:
            raise ValueError("Stale candidate: " + identifier)
        final = json.loads(final_path.read_text(encoding="utf-8")) if final_path.exists() else None
        if final and (final.get("round_identity") != manifest["identity"] or final["row"] != fit["row"]):
            raise ValueError("Stale validation: " + identifier)
        previous = final.get("previous_stage_independent") if final else None
        ratio = final["score"] / previous["score"] if previous and previous["score"] > 0 else None
        ratio_status = "NONPOSITIVE_OR_MISSING_BASELINE" if ratio is None else "POINT_ESTIMATE_ONLY"
        if ratio is not None and previous.get("score_ci95") and previous["score_ci95"][0] <= 0:
            ratio_status = "UNSTABLE_DENOMINATOR_CI_INCLUDES_ZERO"
        matches = matches_effect(fit["target"], fit["row"], live.get(identifier))
        baseline_matches = matches_effect(fit["target"], fit["target"]["row"], live.get(identifier))
        current = final if matches else final.get("baseline_independent") if final and baseline_matches else None
        record = {"id": identifier, "name": fit["target"]["label"], "selected_candidate": fit["name"],
            "kind": fit["target"]["kind"], "group": fit["target"]["slot"], "tier": fit["target"]["tier"],
            "status": "INDEPENDENT_HOST_VALIDATION" if final else "VALIDATION_PENDING",
            "target_pp": fit["combat_target"], "development_pp": fit["score"],
            "total_budget_target_pp": fit["total_value_target"],
            "estimated_exploration_credit_pp": fit["total_value_target"] - fit["combat_target"],
            "reserved_exploration_fraction": (fit.get("utility") or {}).get("reserved_fraction", 0),
            "selected_package": fit["selected"], "candidate_effect_present_in_catalog": matches,
            "current_evidence_version": "CANDIDATE" if matches else "BASELINE" if baseline_matches else "UNMATCHED",
            "current_standalone_pp": current["standalone"] if current else None,
            "current_high_pp": current["high"] if current else None,
            "current_score_pp": current["score"] if current else None,
            "current_ci95_low": current["score_ci95"][0] if current else None,
            "current_ci95_high": current["score_ci95"][1] if current else None,
            "baseline_final_pp": final["baseline_independent"]["score"] if final else None,
            "final_standalone_pp": final["standalone"] if final else None,
            "final_high_pp": final["high"] if final else None,
            "final_score_pp": final["score"] if final else None,
            "final_ci95_low": final["score_ci95"][0] if final else None,
            "final_ci95_high": final["score_ci95"][1] if final else None,
            "change_pp": final["difference_pp"] if final else None,
            "change_ci95_low": final["difference_ci95"][0] if final else None,
            "change_ci95_high": final["difference_ci95"][1] if final else None,
            "previous_stage_pp": previous["score"] if previous else None,
            "previous_stage_ratio": ratio, "increase_percent": (ratio-1)*100 if ratio is not None else None,
            "growth_ratio_status": ratio_status,
            "synergy_reproduced": final["synergy_reproduced_conservative"] if final else None,
            "provisional": final["provisional"] if final else True,
            "final_seed_blocks": final["seed_blocks"] if final else 0}
        if final:
            aux = final["auxiliary_1v1"]
            record["auxiliary_1v1_pp"] = .7*aux["solo"]["contribution"]+.3*aux[fit["selected"]]["contribution"]
            record["saturated_contexts"] = sum(p["saturated_contexts"] for p in final["packages"].values())
            records.append(final)
        old = effect_values(fit["target"], fit["target"]["row"])
        new = effect_values(fit["target"], fit["row"])
        for field in sorted(set(old) | set(new)):
            if old.get(field) != new.get(field):
                changes.append({"id": identifier, "parameter": field,
                                "before": json.dumps(old.get(field), ensure_ascii=False),
                                "candidate_after": json.dumps(new.get(field), ensure_ascii=False), "present_in_catalog": matches,
                                "independently_measured": final is not None})
        rows.append(record)
    out.mkdir(parents=True, exist_ok=True)
    dump_csv(out / "items.csv", rows)
    dump_csv(out / "candidate_changes.csv", changes)
    status = {"round_identity": manifest["identity"], "expected_targets": len(expected),
              "validated_targets": len(records), "validation_seed_blocks": len(manifest["seeds"]["validation"]),
              "actual_new_validation_battles": sum(r["new_battles"] for r in records),
              "maker_verified": False, "balance_goal_verified": False,
              "catalog_match_is_data_only": True, "training_is_not_final_evidence": True}
    (out / "verification.json").write_text(json.dumps(status, ensure_ascii=False, indent=2), encoding="utf-8")
    shutil.copy2(work / "round-manifest.json", out / "round-manifest.json")
    for folder in ("fit-results", "validation-results"):
        for identifier in expected:
            source = work / folder / (identifier + ".json")
            if source.exists():
                destination = out / "evidence" / folder / source.name
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, destination)
    for source in work.glob("publication-partial-*/receipt.json"):
        destination = out / "publication-receipts" / source.parent.name / "receipt.json"
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)
    lines = ["# 수치 후보 라운드 독립 검증", "", f"독립 검증 {len(records)}/{len(expected)}. Maker 미검증, 전체 성장 목표 완료 아님.",
        "", "단독70% + 개발에서 고정한 고점30%. 표는 같은 독립 시드의 원래 효과와 후보 비교다.",
        "음수/0인 이전 단계에서는 성장률을 만들지 않는다. 시너지 미재현과 미반영 후보를 별도 열로 보존한다.",
        "", "| 대상 | 변경 전 | 후보 | 이전 단계 | 단계 증가 | 고점 재현 | 후보 수치 현재 존재 |",
        "|---|---:|---:|---:|---:|---|---|"]
    for row in rows:
        if row["status"] == "INDEPENDENT_HOST_VALIDATION":
            growth = "미산출" if row["increase_percent"] is None else f"{row['increase_percent']:.3f}%"
            if row["growth_ratio_status"] == "UNSTABLE_DENOMINATOR_CI_INCLUDES_ZERO":
                growth += " (분모 불확실)"
            lines.append(f"| {row['name']} | {fmt(row['baseline_final_pp'])} | {fmt(row['final_score_pp'])} | {fmt(row['previous_stage_pp'])} | {growth} | {row['synergy_reproduced']} | {row['candidate_effect_present_in_catalog']} |")
    lines += ["", "`items.csv`에 신뢰구간·단독/고점·보조1대1·포화 문맥이 있다. 구간은 고정 콘텐츠의 시드 변동이며 전체 게임 이용자의 구간이 아니다.",
              "현재 정본의 효과가 후보/원래 행과 일치할 때만 current_* 점수를 제공한다. 탐험 예약 가치는 별도 추정 열이며 전투 실측 점수에 합치지 않는다.",
              "`candidate_changes.csv`는 후보 변화이며 실제 반영 증거는 별도 영수증이다. 현재 수치 일치는 Maker 실행이나 모든 동시 변경까지 포함한 검증을 뜻하지 않는다.",
              "실제 새 전투 합계는 이 라운드의 독립 검증 구간만 집계했다. 개발/이전 단계 탐색·기능 검사를 합친 전체 횟수라고 해석하지 않는다."]
    (out / "REPORT_KO.md").write_text("\n".join(lines)+"\n", encoding="utf-8")
    return status


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[3])
    args = parser.parse_args()
    print(json.dumps(build_report(args.work, args.out, args.root), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
