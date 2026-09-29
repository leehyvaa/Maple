"""Derive public slot/level scores from balanced, utility-inclusive item values.

Real effects remain authoritative. This publisher never clips an outlier into
the tolerance band, changes a grade, or calls a mathematical value a win rate.
The model/anchors are frozen in an earlier publication receipt. Public scores
are the rounded arithmetic means, not an arbitrary level multiplier.
"""
from __future__ import annotations

import argparse
import copy
import csv
import io
import json
import math
import statistics as st
from pathlib import Path

from .equipment_value_budget import EFFECT_FIELDS, EquipmentValueModel
from .equipment_value_rebalance import CATALOG, COMPAT, replace_bytes, sha, write_json
from .power_balance_publish import csv_decode, csv_encode, same_cell
from .power_calibration_host import CalibrationHost

SCORES = "RootDesk/MyDesk/Data/Catalogs/SkillPowerScoreData.csv"
MANIFEST = "RootDesk/MyDesk/Data/Catalogs/DataSetManifestData.csv"
SLOTS = ("WEAPON", "ARMOR", "ACCESSORY")


def derive_equipment_scores(model, rows, stat_point_score=10, tolerance=.20):
    """One primary point at reference-stat 20 = 5 model units = 10 points.

    Apply the SAME conversion to every slot; never rescale weak accessories to
    pretend they contribute as much as a weapon. Theme utility uses its agreed
    universal-equivalent price (active value / 2), not a second frequency discount.
    """
    if stat_point_score <= 0 or not 0 < tolerance < 1:
        raise ValueError("Invalid public calibration scale/tolerance")
    scale = stat_point_score * model.p["reference_stat"] / 100
    groups = {(slot, level): [] for slot in SLOTS for level in range(1, 11)}
    values = []
    seen = set()
    for row in rows:
        if row["enabled"] != "true":
            continue
        identifier = row["templateId"]
        if identifier in seen:
            raise ValueError("Duplicate equipment: " + identifier)
        seen.add(identifier)
        value = model.evaluate(row)
        if not math.isfinite(value["total_value"]) or value["total_value"] <= 0:
            raise ValueError("Nonpositive total value: " + identifier)
        value = {**value, "name": row["displayName"],
                 "internal_total_points": value["total_value"] * scale,
                 "internal_combat_points": value["combat_value"] * scale,
                 "internal_utility_points": value["utility_reserved"] * scale}
        key = row["slot"], int(row["level"])
        groups[key].append(value)
        values.append(value)
    levels, scores = [], {slot: {} for slot in SLOTS}
    for slot in SLOTS:
        previous = None
        for level in range(1, 11):
            members = groups[slot, level]
            if not members:
                raise ValueError(f"No measured mathematical population: {slot}/{level}")
            mean = st.mean(v["internal_total_points"] for v in members)
            public = math.floor(mean + .5)
            if public <= 0:
                raise ValueError("Rounding cannot produce a positive public value")
            scores[slot][level] = public
            levels.append({"slot": slot, "level": level, "count": len(members),
                           "mean_total_points": mean, "public_points": public,
                           "rounding_error": public - mean,
                           "mean_growth": None if previous is None else mean / previous,
                           "target_growth": model.p["growth_per_level"]})
            previous = mean
            for value in members:
                value["public_points"] = public
                value["deviation_fraction"] = value["internal_total_points"] / public - 1
                value["within_20_percent"] = abs(value["deviation_fraction"]) <= tolerance + 1e-12
    return {"scores": scores, "levels": levels, "items": values, "scale": scale,
            "tolerance": tolerance,
            "outliers": [v["id"] for v in values if not v["within_20_percent"]]}


def score_rows(headers, before, derived):
    result = [copy.deepcopy(r) for r in before if not r["sourceKind"].startswith("EQUIPMENT_")]
    for slot in SLOTS:
        for level, score in derived["scores"][slot].items():
            row = dict.fromkeys(headers, "")
            row.update(sourceKind=f"EQUIPMENT_{slot}_LEVEL", sourceKey=str(level),
                       powerScore=str(score), enabled="true",
                       maintainerNote="Rounded utility-inclusive slot-level mean; no individual score shown")
            result.append(row)
    return result


def write_csv(path, rows):
    if not rows:
        return
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader(); writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[3])
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    root, work = args.root.resolve(), args.work.resolve()
    if work.is_relative_to(root) or root.is_relative_to(work):
        raise SystemExit("Use a new external work directory")
    work.mkdir(parents=True, exist_ok=True)
    if (work / "publication-receipt.json").exists():
        raise SystemExit("Publication already exists; preserve its evidence")
    evidence_raw = args.evidence.read_bytes()
    evidence = json.loads(evidence_raw)
    model = EquipmentValueModel(evidence["runtime_constants"], evidence["policy"])
    model.anchors = evidence["top_budgets"]
    model.utility_price = evidence["utility_price"]
    paths = (CATALOG, COMPAT, SCORES, MANIFEST)
    raw = {p: (root / p).read_bytes() for p in paths}
    parsed = {p: csv_decode(v) for p, v in raw.items()}
    headers, before = parsed[CATALOG]
    pinned = {r["after"]["id"]: r["after_row"] for r in evidence["records"]}
    if set(pinned) != {r["templateId"] for r in before}:
        raise ValueError("Catalog population differs from the frozen valuation")
    for row in before:
        for field in EFFECT_FIELDS:
            if not same_cell(row[field], pinned[row["templateId"]][field], field):
                raise ValueError("Effects changed since valuation: " + row["templateId"] + "/" + field)
    stat_point = next(int(r["powerScore"]) for r in parsed[SCORES][1]
                      if r["sourceKind"] == "STAT_POINT" and r["sourceKey"] == "ANY")
    derived = derive_equipment_scores(model, before, stat_point)
    if derived["outliers"]:
        write_json(work / "rejected-outliers.json", derived)
        raise ValueError("Retune actual effects before publishing: " + repr(derived["outliers"]))
    new_scores = score_rows(parsed[SCORES][0], parsed[SCORES][1], derived)
    after = copy.deepcopy(before)
    for row in after:
        row["powerScore"] = str(derived["scores"][row["slot"]][int(row["level"])])
    aliases = {r["legacyAlias"]: r["powerScore"] for r in after}
    compatibility = copy.deepcopy(parsed[COMPAT][1])
    for row in compatibility:
        row["power"] = aliases[row["equipmentId"]]
    manifest = copy.deepcopy(parsed[MANIFEST][1])
    for row in manifest:
        if row["dataSetName"] == "SkillPowerScoreData":
            row["minRows"] = str(len(new_scores))
    host = CalibrationHost(root, row_overrides={"EquipmentCatalogData": after,
                           "SkillPowerScoreData": new_scores, "EquipmentData": compatibility})
    if not host.call("SkillGrowthRuleCatalogLogic", "EnsureLoaded"):
        raise ValueError("Public score catalog failed")
    for row in after:
        item = host.call("EquipmentCatalogLogic", "BuildInventoryItem", "calibration", row["templateId"], True)
        if item is None or item.powerScore != int(row["powerScore"]):
            raise ValueError("Runtime score mismatch: " + row["templateId"])
    host.verify()
    outputs = {CATALOG: csv_encode(headers, after, raw[CATALOG]),
               COMPAT: csv_encode(parsed[COMPAT][0], compatibility, raw[COMPAT]),
               SCORES: csv_encode(parsed[SCORES][0], new_scores, raw[SCORES]),
               MANIFEST: csv_encode(parsed[MANIFEST][0], manifest, raw[MANIFEST])}
    report = {"method": "rounded-utility-total-mean-v1", "source_evidence_sha256": sha(evidence_raw),
              "source_evidence": str(args.evidence), "math_not_win_rate": True,
              "growth_priority": [1.2, 1.5], "actual_equipment_effects_changed": 0,
              "injury_in_public_score": False, "individual_score_shown": False, **derived}
    write_json(work / "equipment-calibration.json", report)
    write_csv(work / "level-means.csv", derived["levels"])
    write_csv(work / "items.csv", [{k: v[k] for k in ("id", "name", "slot", "level", "internal_total_points",
              "internal_combat_points", "internal_utility_points", "public_points", "deviation_fraction", "within_20_percent")}
              for v in derived["items"]])
    if args.apply:
        for p in paths:
            if (root / p).read_bytes() != raw[p]:
                raise ValueError("Concurrent edit: " + p)
            backup = work / "before" / p
            backup.parent.mkdir(parents=True, exist_ok=True); backup.write_bytes(raw[p])
        written = []
        try:
            for p in paths:
                if (root / p).read_bytes() != raw[p]:
                    raise ValueError("Concurrent edit: " + p)
                replace_bytes(root / p, outputs[p]); written.append(p)
        except Exception:
            for p in written:
                if (root / p).read_bytes() == outputs[p]:
                    replace_bytes(root / p, raw[p])
            raise
        write_json(work / "publication-receipt.json", {"applied": True, "actual_effects_changed": 0,
              "public_score_rows": len(new_scores), "equipment_rows": len(after),
              "calibration_sha256": sha((work / "equipment-calibration.json").read_bytes()),
              "files": {p: {"before_sha256": sha(raw[p]), "after_sha256": sha(outputs[p])} for p in paths}})
    print(json.dumps({"applied": args.apply, "items": len(after), "outliers": derived["outliers"],
                      "max_deviation_percent": 100 * max(abs(v["deviation_fraction"]) for v in derived["items"]),
                      "scores": derived["scores"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
