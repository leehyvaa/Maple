"""Join disjoint target panels only when frozen inputs and seed blocks agree.

This reports the effects currently authored, not every fitted candidate. It does
not turn exploratory utility credit, partial tiers or separate random partitions
into measured growth. No simulations or publication are performed here.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from .power_balance_candidate_report import matches_effect
from .power_balance_report import dump_csv, fmt, group_averages
from .power_balance_measure import bootstrap_ci


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def check_compatible(manifests, source_files):
    if not manifests or len(manifests) != len(source_files):
        raise ValueError("Missing panel provenance")
    first = manifests[0]
    for manifest, files in zip(manifests, source_files):
        if manifest["seeds"] != first["seeds"]:
            raise ValueError("Panel seed partitions differ")
        if manifest["policies"] != first["policies"]:
            raise ValueError("Panel measurement policies differ")
        if files != source_files[0]:
            raise ValueError("Panel frozen source files differ")
    return first["seeds"]["validation"]


def verify_blocks(measurement, seeds):
    selected = measurement["selected"]
    for name in dict.fromkeys(("solo", selected)):
        pairs = measurement["packages"][name]["pairs"]
        expected = {f"{style}-{budget}" for style in ("physical", "magic") for budget in (10, 20, 30)}
        if {p["context"] for p in pairs} != expected or len(pairs) != len(expected):
            raise ValueError("Incomplete or duplicate armor contexts")
        for pair in pairs:
            if pair["treatment"]["seeds"] != seeds or pair["control"]["seeds"] != seeds:
                raise ValueError("Result seed blocks differ from panel manifest")
    if len(measurement["score_seed_blocks"]) != len(seeds):
        raise ValueError("Result block count differs from manifest")


def measured_record(final, measurement, row, version):
    return {"target": final["target"], "row": row,
            "combat_target": final["combat_target"],
            "total_value_target": final["total_value_target"], "utility": final["utility"],
            "seed_blocks": final["seed_blocks"], "measured_effect_version": version,
            **measurement}


def resolve_live(final, row):
    target = final["target"]
    if matches_effect(target, final["row"], row):
        return measured_record(final, {k: final[k] for k in (
            "score", "standalone", "high", "selected", "packages", "score_seed_blocks",
            "score_ci95", "provisional", "synergy_reproduced_conservative")}, final["row"], "CANDIDATE")
    if matches_effect(target, target["row"], row):
        return measured_record(final, final["baseline_independent"], target["row"], "BASELINE")
    return None


def build_report(works, root, out):
    manifests = [read_json(work / "round-manifest.json") for work in works]
    sources = [read_json(work / "input/snapshot-manifest.json")["files"] for work in works]
    seeds = check_compatible(manifests, sources)
    relative = "RootDesk/MyDesk/Data/Catalogs/EquipmentCatalogData.csv"
    with (works[0] / "input" / relative).open(encoding="utf-8-sig", newline="") as stream:
        expected = {r["templateId"]: {"target": {"id": r["templateId"], "slot": "ARMOR",
                    "tier": int(r["level"]), "row": r}} for r in csv.DictReader(stream)
                    if r["slot"] == "ARMOR" and r["enabled"] == "true"}
    with (root / relative).open(encoding="utf-8-sig", newline="") as stream:
        live = {r["templateId"]: r for r in csv.DictReader(stream)}
    declared, baseline, current, details, records = set(), {}, {}, [], []
    for work, manifest in zip(works, manifests):
        for spec in manifest["plan"]["targets"]:
            identifier = spec["id"]
            if identifier not in expected:
                continue
            if identifier in declared:
                raise ValueError("Duplicate armor across panels: " + identifier)
            declared.add(identifier)
            path = work / "validation-results" / (identifier + ".json")
            if not path.exists():
                details.append({"id": identifier, "state": "VALIDATION_PENDING"})
                continue
            final = read_json(path)
            fit = read_json(work / "fit-results" / (identifier + ".json"))
            if (final["round_identity"] != manifest["identity"] or fit["round_identity"] != manifest["identity"]
                    or final["row"] != fit["row"] or final["stage"] != "INDEPENDENT_HOST_VALIDATION"):
                raise ValueError("Stale panel result: " + identifier)
            verify_blocks(final, seeds)
            verify_blocks(final["baseline_independent"], seeds)
            if final["target"]["row"] != expected[identifier]["target"]["row"]:
                raise ValueError("Panel baseline is not the frozen equipment row")
            base = measured_record(final, final["baseline_independent"], final["target"]["row"], "BASELINE")
            actual = resolve_live(final, live.get(identifier))
            baseline[identifier] = base
            if actual is not None:
                current[identifier] = actual
            delta = [a-b for a,b in zip(actual["score_seed_blocks"], base["score_seed_blocks"])] if actual else []
            interval = bootstrap_ci(delta, 500)
            details.append({"id": identifier, "name": final["target"]["label"], "tier": final["target"]["tier"],
                "state": actual["measured_effect_version"] if actual else "LIVE_EFFECT_UNMEASURED",
                "baseline_pp": base["score"], "current_pp": actual["score"] if actual else None,
                "current_solo_pp": actual["standalone"] if actual else None,
                "current_high_pp": actual["high"] if actual else None,
                "current_selected": actual["selected"] if actual else None,
                "current_provisional": actual["provisional"] if actual else True,
                "target_pp": final["combat_target"], "total_budget_target_pp": final["total_value_target"],
                "estimated_exploration_credit_pp": final["total_value_target"]-final["combat_target"],
                "change_pp": actual["score"]-base["score"] if actual else None,
                "change_ci95_low": interval[0] if interval else None,
                "change_ci95_high": interval[1] if interval else None})
            records.append(final)
    if declared != set(expected):
        raise ValueError("Panel scope does not cover exactly the complete armor catalog")
    before_averages = group_averages(baseline, "paired_baseline", expected)
    current_averages = group_averages(current, "current_effect", expected)
    status = {"scope": "ALL_ARMOR_SAME_SOURCE_AND_SEEDS", "expected_targets": len(expected),
              "validated_targets": len(records), "current_effects_matched": len(current),
              "complete": len(current) == len(expected), "validation_seed_blocks": len(seeds),
              "round_identities": [m["identity"] for m in manifests],
              "actual_new_validation_battles_in_panels": sum(r["new_battles"] for r in records),
              "maker_verified": False, "balance_goal_verified": False}
    out.mkdir(parents=True, exist_ok=True)
    dump_csv(out / "items.csv", details)
    dump_csv(out / "before_averages.csv", before_averages)
    dump_csv(out / "current_averages.csv", current_averages)
    (out / "verification.json").write_text(json.dumps(status, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = ["# 방어구 전체 동일 표본 비교", "",
             f"현재 효과 연결 {len(current)}/{len(expected)}, 독립 시드 {len(seeds)}개. 전체 성장 목표 달성은 별도 판정이다.", "",
             "모든 표본은 같은 동결 코드·CSV·상대군과 같은 개발/최종 시드다. 미반영 후보는 원래 효과로 표시하고, 다른 수치로 바뀐 행은 미검증으로 제외한다.", "",
             "| 레벨 | 현재/전체 | 변경 전 | 현재 단독 | 현재 고점 | 현재 70:30 | 전 레벨 증가 |",
             "|---|---:|---:|---:|---:|---:|---:|"]
    prior = {r["tier"]: r for r in before_averages}
    for row in current_averages:
        growth = fmt(row["increase_percent"], 2) + "%" if row["increase_percent"] is not None else "미산출"
        lines.append(f"| {row['tier']} | {row['count']}/{row['expected_count']} | {fmt(prior[row['tier']]['score_pp'])} | {fmt(row['standalone_pp'])} | {fmt(row['selected_high_pp'])} | {fmt(row['score_pp'])} | {growth} |")
    lines += ["", "점수는 고정 상대군에서 해당 장비를 넣은 승·무·패 점수 차이(pp)다. 캐릭터 전체 전투력 증가율이 아니다.",
              "탐험 가치는 별도 추정 예산 열로 보존한다. 시드 블록 구간은 고정 콘텐츠의 난수 변동만 반영하며 전체 이용자·모든 콘텐츠 조합에 대한 구간이 아니다.",
              "표본을 재사용해 집계했으며 보고서 생성 자체로 새 전투가 추가된 것은 아니다."]
    (out / "REPORT_KO.md").write_text("\n".join(lines)+"\n", encoding="utf-8")
    return status


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--works", nargs="+", type=Path, required=True)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[3])
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(build_report(args.works, args.root, args.out), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
