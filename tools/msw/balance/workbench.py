"""Publish frozen catalog data for the local Korean balance workbench."""
from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path

from .catalog_snapshot import CatalogSnapshot

ROOT = Path(__file__).resolve().parents[3]
TABLES = ("MonsterFullData", "SettlementProgressionGradeData", "LevelGrowthData",
          "PromotionProgressionData", "LifecycleJobData", "CharacterLifecycleRuleData",
          "SettlementRuleData")


def publish(snapshot: CatalogSnapshot, output: Path) -> None:
    payload = {"snapshotId": snapshot.snapshot_id, "generatedAt": datetime.now().isoformat(timespec="seconds"),
               "ruleVersion": "dungeon-activity-xp-v1", "tables": {name: snapshot.rows(name) for name in TABLES}}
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
    args = parser.parse_args()
    snapshot = CatalogSnapshot(args.snapshot) if args.snapshot else CatalogSnapshot.capture(
        ROOT, ROOT / "tools/msw/balance/runs" / ("workbench_" + datetime.now().strftime("%Y%m%d_%H%M%S_%f")))
    publish(snapshot, ROOT / "SimulationReports")


if __name__ == "__main__":
    main()
