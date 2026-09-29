"""Archive a published skill round without mixing incompatible grade samples.

The current grade comparison is paired on the round's final seed blocks. Earlier
surveys and equipment valuations are copied as explicitly separate evidence;
their averages are never spliced into a fabricated current growth curve.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import shutil
import statistics as st
from pathlib import Path

from .power_balance_measure import bootstrap_ci
from .power_balance_report import dump_csv
from .power_unique_stage_compare import save


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def archive(source, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists() and destination.read_bytes() != source.read_bytes():
        raise ValueError("Refusing to overwrite different archived evidence: " + str(destination))
    if not destination.exists():
        shutil.copy2(source, destination)


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--pve", type=Path)
    parser.add_argument("--prior-work", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[3]
    manifest = read(args.work / "round-manifest.json")
    expected = {s["id"] for s in manifest["plan"]["targets"]}
    records = [read(args.work / "validation-results" / (key + ".json")) for key in sorted(expected)]
    if any(r["round_identity"] != manifest["identity"] or r["stage"] != "INDEPENDENT_HOST_VALIDATION" for r in records):
        raise ValueError("Mixed/incomplete final records")
    receipts = list(args.work.glob("publication-partial-*/receipt.json"))
    published = {key for path in receipts for key in read(path).get("target_ids", []) if read(path).get("applied")}
    if not expected <= published:
        raise ValueError("This report requires an actual publication for every selected item")
    with (root / "RootDesk/MyDesk/Data/Catalogs/MonsterSkillData.csv").open(encoding="utf-8-sig", newline="") as stream:
        live = {r["skillId"]: r for r in csv.DictReader(stream)}
    with (args.work / "input/RootDesk/MyDesk/Data/Catalogs/MonsterSkillData.csv").open(encoding="utf-8-sig", newline="") as stream:
        source = list(csv.DictReader(stream))
    summaries = []
    for record in records:
        key = record["target"]["id"]
        if record["target"]["kind"] != "slot" or json.loads(live[key]["parametersJson"]) != json.loads(record["row"]["parametersJson"]):
            raise ValueError("Current effects differ from the measured publication: " + key)
        summaries.append({"id": key, "name": live[key]["displayName"], "grade": live[key]["grade"],
            "before_pp": record["baseline_independent"]["score"], "solo_pp": record["standalone"],
            "high_pp": record["high"], "selected": record["selected"], "score_pp": record["score"],
            "score_ci_low": record["score_ci95"][0], "score_ci_high": record["score_ci95"][1],
            "delta_ci_low": record["difference_ci95"][0], "delta_ci_high": record["difference_ci95"][1],
            "high_provisional": record["provisional"], "target_pp": record["combat_target"],
            "independent_new_battles": record["new_battles"]})
        archive(args.work / "validation-results" / (key + ".json"), args.out / "results" / (key + ".json"))
        archive(args.work / "fit-results" / (key + ".json"), args.out / "development" / (key + ".json"))
    grades = []
    for grade in sorted({row["grade"] for row in summaries}):
        group = [r for r in records if r["target"]["row"]["grade"] == grade]
        full_ids = {r["skillId"] for r in source if r["grade"] == grade and r["acquisitionEnabled"] == "true"}
        complete = {r["target"]["id"] for r in group} == full_ids
        before = [st.mean(column) for column in zip(*(r["baseline_independent"]["score_seed_blocks"] for r in group))]
        after = [st.mean(column) for column in zip(*(r["score_seed_blocks"] for r in group))]
        mean = st.mean(after)
        deviations = [r["score"]/mean-1 for r in group] if mean > 0 else []
        grades.append({"grade": grade, "count": len(group), "expected": len(full_ids), "complete_population": complete,
            "before_mean_pp": st.mean(before), "after_mean_pp": mean, "after_ci95": bootstrap_ci(after, 500),
            "change_ci95": bootstrap_ci([b-a for a,b in zip(before, after)], 500),
            "minimum_deviation_percent": 100*min(deviations) if deviations else None,
            "maximum_deviation_percent": 100*max(deviations) if deviations else None,
            "within_twenty_percent_of_internal_mean": bool(deviations) and all(abs(v) <= .2 for v in deviations),
            "unreproduced_highs": sum(r["provisional"] for r in group),
            "public_score_calibrated": False, "adjacent_grade_growth_verified": False})
    archive(args.work / "round-manifest.json", args.out / "round-manifest.json")
    archive(args.work / "reference-population.json", args.out / "reference-population.json")
    for path in receipts:
        archive(path, args.out / "publication-receipts" / (path.parent.name + ".json"))
    dump_csv(args.out / "skills.csv", summaries)
    pve = None
    if args.pve:
        pve = read(args.pve / "verification.json")
        if pve["completed_cells"] != pve["expected_cells"] or pve["errors"]:
            raise ValueError("Incomplete shared monster comparison")
        for path in args.pve.rglob("*.json"):
            archive(path, args.out / "shared-monsters" / path.relative_to(args.pve))
        archive(args.pve / "comparison.csv", args.out / "shared-monsters/comparison.csv")
    prior = None
    if args.prior_work:
        prior = {"scope": "HISTORICAL_SURVEY_NOT_CURRENT_UNIQUE_POPULATION", "source": str(args.prior_work)}
        for directory, names in (("display", ("equipment-calibration.json", "level-means.csv", "items.csv", "publication-receipt.json")),
                ("skill-survey", ("verification.json", "grade-means.csv", "skills.csv", "stat-reference.json", "survey-manifest.json"))):
            for name in names:
                archive(args.prior_work / directory / name, args.out / "prior-round07" / directory / name)
        prior["survey"] = read(args.prior_work / "skill-survey/verification.json")
        stat = read(args.prior_work / "skill-survey/stat-reference.json")
        prior["local_stat_pp"] = stat["measured_pp_per_stat"]
        prior["local_stat_ci95"] = stat["pp_per_stat_ci95"]
        cal = read(args.prior_work / "display/equipment-calibration.json")
        prior["equipment_max_deviation_percent"] = 100*max(abs(v["deviation_fraction"]) for v in cal["items"])
    trials = [read(p) for p in (args.work / "trials").glob("*/*.json")]
    verification = {"round_identity": manifest["identity"], "published_ids": sorted(expected),
        "grade_summaries": grades, "actual_effect_rows": len(expected),
        "development_new_battles": sum(r["new_battles"] for r in trials),
        "independent_new_battles": sum(r["new_battles"] for r in records),
        "final_seed_blocks": len(manifest["seeds"]["validation"]), "high_provisional_count": sum(r["provisional"] for r in records),
        "live_effects_match": True, "shared_monsters": pve, "prior_evidence": prior,
        "maker_verified": False, "all_grade_growth_verified": False, "public_skill_scores_changed": False}
    save(args.out / "verification.json", verification)
    print(json.dumps({k: v for k, v in verification.items() if k not in ("prior_evidence", "published_ids")}, ensure_ascii=False, indent=2))
    if prior:
        print(json.dumps({k: v for k, v in prior.items() if k != "survey"}, ensure_ascii=False))


if __name__ == "__main__":
    main()
