"""Fit actual equipment effects to explicit combat + utility budgets.

Preview by default. --apply publishes an atomic, conflict-checked mathematical
balance change, NOT a purported independently simulated skill publication.
Snapshots, receipts and originals are stored outside the game workspace.
"""
from __future__ import annotations

import argparse
import copy
import csv
import hashlib
import io
import json
import math
import os
import tempfile
from pathlib import Path

from .equipment_value_budget import EquipmentValueModel, EFFECT_FIELDS, runtime_constants
from .power_balance_publish import csv_decode, csv_encode, same_cell
from .power_calibration_host import CalibrationHost

CATALOG = "RootDesk/MyDesk/Data/Catalogs/EquipmentCatalogData.csv"
COMPAT = "RootDesk/MyDesk/Data/Catalogs/EquipmentData.csv"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+"\n", encoding="utf-8")


def replace_bytes(path, raw):
    fd, temporary = tempfile.mkstemp(prefix="balance-", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(raw); stream.flush(); os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary): os.unlink(temporary)


def internal_combat_score(model, row):
    # Research-only scale; never copied into a player-facing powerScore field.
    one_stat = 100 / model.p["reference_stat"]
    return max(0, math.floor(model.combat(row) * 10 / one_stat + .5))


def equipment_level_scores(rows):
    scores = {slot: {} for slot in ("WEAPON", "ARMOR", "ACCESSORY")}
    for row in rows:
        kind = row["sourceKind"]
        slot = next((s for s in scores if kind == "EQUIPMENT_" + s + "_LEVEL"), None)
        if row["enabled"] != "true" or slot is None:
            continue
        level, score = int(row["sourceKey"]), int(row["powerScore"])
        if level in scores[slot] or not 1 <= level <= 10 or score < 0:
            raise ValueError("Invalid equipment display level")
        scores[slot][level] = score
    if any(set(values) != set(range(1, 11)) for values in scores.values()):
        raise ValueError("Equipment display levels 1-10 must be explicitly configured")
    return scores


def displayed_level_score(row, scores):
    level = int(row["level"])
    slot = row["slot"]
    if slot not in scores or level not in scores[slot]:
        raise ValueError("Unknown equipment display slot/level: " + slot + "/" + str(level))
    return scores[slot][level]


def build_candidates(model, rows, level_scores, effect_ids=None):
    if effect_ids is not None:
        effect_ids = set(effect_ids)
        unknown = effect_ids - {row["templateId"] for row in rows}
        if unknown:
            raise ValueError("Unknown effect scope: " + repr(sorted(unknown)))
    result, records = [], []
    for before in rows:
        if effect_ids is None or before["templateId"] in effect_ids:
            after, decisions = model.fit(before)
        else:
            after, decisions = copy.deepcopy(before), ["EFFECT_PRESERVED_OUTSIDE_REQUESTED_SCOPE"]
        after["powerScore"] = str(displayed_level_score(after, level_scores))
        for key in set(before) - set(EFFECT_FIELDS) - {"powerScore"}:
            if before[key] != after[key]: raise AssertionError("Identity changed: " + before["templateId"] + "/" + key)
        if model.evaluate(after)["budget_error"] > 1e-7:
            raise ValueError("Unresolved tier budget: " + before["templateId"])
        changes = {key: {"before": before[key], "after": after[key]} for key in before
                   if not same_cell(before[key], after[key], key)}
        records.append({"before_row": before, "after_row": after, "before": model.evaluate(before),
                        "after": model.evaluate(after), "internal_combat_score": internal_combat_score(model, after),
                        "display_level_score": int(after["powerScore"]), "changes": changes, "decisions": decisions})
        result.append(after)
    return result, records


def validate_candidates(root, model, rows, level_scores):
    host = CalibrationHost(root, row_overrides={"EquipmentCatalogData": rows})
    if not host.call("EquipmentCatalogLogic", "EnsureLoaded") or not host.call("EquipmentCatalogLogic", "ValidateCatalog"):
        raise ValueError("Authored equipment catalog validation failed")
    for row in rows:
        item = host.plain(host.call("EquipmentCatalogLogic", "BuildInventoryItem", "MATH_VALIDATION", row["templateId"], False))
        if item is None or item["powerScore"] != int(row["powerScore"]):
            raise ValueError("Runtime projection mismatch: " + row["templateId"])
        if int(row["powerScore"]) != displayed_level_score(row, level_scores):
            raise ValueError("Display includes an individual balance value")
    # Actual acquisition family, source IDs and ranges stay fixed. Offense is
    # monotone inside each ten-level launch family, not across unlike weapon types.
    for prefix in ("wp_sword_", "wp_staff_"):
        family = sorted((r for r in rows if r["templateId"].startswith(prefix)), key=lambda r: int(r["level"]))
        if len(family) != 10 or any(float(b["attack"]) <= float(a["attack"]) for a,b in zip(family, family[1:])):
            raise ValueError("Non-growing launch weapon family: " + prefix)
    host.verify()


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[3])
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--effect-ids", nargs="+", help="Only retune these actual effects; level-based display scores still cover all rows")
    args = parser.parse_args()
    root, work = args.root.resolve(), args.work.resolve()
    if work.is_relative_to(root) or root.is_relative_to(work): raise SystemExit("Use an external work folder")
    paths = [root/CATALOG, root/COMPAT]
    raw = {path: path.read_bytes() for path in paths}
    receipt_path = work/"publication-receipt.json"
    if args.apply and receipt_path.exists():
        receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
        if all(sha(raw[path]) == receipt["files"][path.relative_to(root).as_posix()]["after_sha256"] for path in paths):
            print("Already applied; original receipt preserved."); return
        raise SystemExit("Existing publication differs; preserve it and use a new work folder")
    headers, before = csv_decode(raw[paths[0]])
    _, reference = csv_decode(args.reference.read_bytes())
    host = CalibrationHost(root)
    model = EquipmentValueModel(runtime_constants(host))
    model.calibrate(reference)
    level_scores = equipment_level_scores(host.rows("SkillPowerScoreData"))
    host.verify()
    after, records = build_candidates(model, before, level_scores, args.effect_ids)
    validate_candidates(root, model, after, level_scores)
    compat_headers, compatibility = csv_decode(raw[paths[1]])
    scores = {r["legacyAlias"]: r["powerScore"] for r in after}
    for row in compatibility:
        if row["equipmentId"] not in scores: raise ValueError("Unknown compatibility alias")
        row["power"] = scores[row["equipmentId"]]
    output = {paths[0]: csv_encode(headers, after, raw[paths[0]]),
              paths[1]: csv_encode(compat_headers, compatibility, raw[paths[1]])}
    experiment = {"method": model.p["version"], "primary_evidence": "MATHEMATICAL_DESIGN_ACCOUNTING",
                  "simulation_goal_verified": False, "maker_verified": False,
                  "policy": model.p, "runtime_constants": model.k,
                  "reference_sha256": sha(args.reference.read_bytes()), "anchor_evidence": model.anchor_evidence,
                  "top_budgets": model.anchors, "utility_price": model.utility_price,
                  "effect_scope": sorted(args.effect_ids) if args.effect_ids else "ALL_EQUIPMENT",
                  "display_policy": {"source": "SkillPowerScoreData:EQUIPMENT_<SLOT>_LEVEL", "scores": level_scores,
                                     "individual_values_exposed": False},
                  "records": records}
    write_json(work/"mathematical-balance.json", experiment)
    (work/"candidate-equipment.csv").write_bytes(output[paths[0]])
    if args.apply:
        for path in paths:
            if path.read_bytes() != raw[path]: raise ValueError("Concurrent edit before publication: " + str(path))
            destination = work/"publication-before"/path.relative_to(root)
            destination.parent.mkdir(parents=True, exist_ok=True); destination.write_bytes(raw[path])
        written = []
        try:
            for path in paths:
                if path.read_bytes() != raw[path]: raise ValueError("Concurrent edit: " + str(path))
                replace_bytes(path, output[path]); written.append(path)
        except Exception:
            for path in written:
                if path.read_bytes() == output[path]: replace_bytes(path, raw[path])
            raise
        write_json(receipt_path, {"applied": True, "method": model.p["version"],
                   "simulation_goal_verified": False, "maker_verified": False,
                   "math_evidence_sha256": sha((work/"mathematical-balance.json").read_bytes()),
                   "files": {path.relative_to(root).as_posix(): {"before_sha256": sha(raw[path]), "after_sha256": sha(output[path])} for path in paths},
                   "changed_effect_rows": sum(any(k != "powerScore" for k in r["changes"]) for r in records),
                   "changed_score_rows": sum("powerScore" in r["changes"] for r in records)})
    print(json.dumps({"applied": args.apply, "method": model.p["version"], "rows": len(after),
          "top_budgets": model.anchors, "max_budget_error": max(r["after"]["budget_error"] for r in records),
          "changed_effect_rows": sum(any(k != "powerScore" for k in r["changes"]) for r in records),
          "changed_score_rows": sum("powerScore" in r["changes"] for r in records),
          "utility_reserved_rows": sum(r["after"]["utility_reserved"] > 0 for r in records),
          "special_adjustments": [{"id": r["after"]["id"], "decisions": r["decisions"], "changes": r["changes"]}
                                  for r in records if r["decisions"] and r["decisions"] != ["EFFECT_PRESERVED_OUTSIDE_REQUESTED_SCOPE"]]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
