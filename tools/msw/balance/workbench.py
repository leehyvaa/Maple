"""Publish frozen catalog data for the local Korean balance workbench."""
from __future__ import annotations

import argparse
import json
import os
from datetime import datetime
from pathlib import Path

from .catalog_snapshot import CatalogSnapshot

ROOT = Path(__file__).resolve().parents[3]
TABLES = ("MonsterFullData", "SettlementProgressionGradeData", "LevelGrowthData",
          "PromotionProgressionData", "LifecycleJobData", "CharacterLifecycleRuleData",
          "SettlementRuleData")


def calibration_from_report(report_path: Path) -> dict:
    """Per-profile play inputs measured by the ev_model projection, replacing hand-entered guesses."""
    report = json.loads(report_path.read_text(encoding="utf-8"))
    profiles = []
    for profile in report.get("profiles", []):
        ev = profile.get("ev_model") or {}
        entry = {"id": profile["profile_id"], "label": profile["profile_id"],
                 "runs": round(ev.get("mean_daily_runs", 0)),
                 "safe": round(100 * ev.get("mean_run_escape_probability", 0))}
        first = ev.get("grade_first_entry") or {}
        for grade, key in (("MID", "midDay"), ("HIGH", "highDay"), ("TOP", "topDay")):
            # Grades never reached stay beyond the observed horizon instead of inventing a day.
            entry[key] = first[grade]["day"] if grade in first else 366
        profiles.append(entry)
    return {"source": report_path.parent.name, "snapshotId": report.get("snapshot_id"), "profiles": profiles}


def publish(snapshot: CatalogSnapshot, output: Path, calibration: dict | None = None) -> None:
    payload = {"snapshotId": snapshot.snapshot_id, "generatedAt": datetime.now().isoformat(timespec="seconds"),
               "ruleVersion": "dungeon-activity-xp-v1", "tables": {name: snapshot.rows(name) for name in TABLES}}
    if calibration:
        payload["calibration"] = calibration
    snapshot.verify()
    if "miningExpMin" not in payload["tables"]["SettlementProgressionGradeData"][0]:
        raise ValueError("Activity experience catalogs are required")
    output.mkdir(parents=True, exist_ok=True)
    (output / "data.js").write_text("window.BALANCE_DATA = " + json.dumps(payload, ensure_ascii=False)
                                   + ";\n", encoding="utf-8")
    (output / "입력자료.json").write_text(json.dumps({"snapshot": str(snapshot.root),
        "snapshot_id": snapshot.snapshot_id}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(output / "index.html")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--snapshot", type=Path)
    parser.add_argument("--calibration", type=Path, help="good_player_report.json produced with ev_model")
    parser.add_argument("--work-root", type=Path,
                        default=(Path("C:/DE") if os.name == "nt"
                                 else Path.home() / ".cache" / "DungeonExplorers") / "simulation-runs",
                        help="External directory for new immutable input snapshots")
    args = parser.parse_args()
    snapshot = CatalogSnapshot(args.snapshot) if args.snapshot else CatalogSnapshot.capture(
        ROOT, args.work_root / ("workbench_" + datetime.now().strftime("%Y%m%d_%H%M%S_%f")))
    publish(snapshot, ROOT / "SimulationReports",
            calibration_from_report(args.calibration) if args.calibration else None)


if __name__ == "__main__":
    main()
