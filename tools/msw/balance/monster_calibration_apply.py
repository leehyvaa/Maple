"""Write monster_calibration results into the product catalogs (byte-preserving CSV rewrite).

Historical calibration workflow. Current 3/4-node attrition uses
monster_attrition_balance / monster_attrition_publish; the former 60% elite
stat-debuff target is retired and this writer refuses that stage on current data.

Usage: python -B -m tools.msw.balance.monster_calibration_apply --work <cal dir> [--stages ...] [--dry-run]

- ladder:  DungeonCatalogData.recommendedPower
- normal:  MonsterFullData hp/attack of every species that is NORMAL in the dungeon (and TOP-only
           elite species follow their dungeon's normal factor)
- elite:   CombatRuntimeRuleData.DUNGEON_ELITE_DEBUFF_BP_JSON (factor < 1 only; no elite buff)
- boss:    MonsterFullData hp/attack of the dungeon's BOSS species
- hidden / dimensional: CombatRuntimeRuleData.HIDDEN/DIMENSIONAL_BOSS_DUNGEON_SCALE_BP_JSON per dungeon
           (the species is shared across dungeons, so the factor is per dungeon, applied after the
           shared tier rules). Existing values are multiplied, so re-fitting composes.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import math  # noqa: F401
from pathlib import Path

CATALOGS = Path("RootDesk/MyDesk/Data/Catalogs")


class CsvTable:
    def __init__(self, name: str):
        self.path = CATALOGS / f"{name}.csv"
        raw = self.path.read_bytes()
        self.bom = raw.startswith(b"\xef\xbb\xbf")
        text = raw.decode("utf-8-sig")
        self.newline = "\r\n" if "\r\n" in text else "\n"
        self.rows = list(csv.reader(io.StringIO(text, newline="")))
        self.header = self.rows[0]
        self.original = text

    def col(self, name: str) -> int:
        return self.header.index(name)

    def find(self, key_column: str, key: str) -> list[str]:
        index = self.col(key_column)
        matches = [row for row in self.rows[1:] if row and row[index] == key]
        if len(matches) != 1:
            raise KeyError(f"{self.path.name}: {key_column}={key} matched {len(matches)} rows")
        return matches[0]

    def text(self) -> str:
        out = io.StringIO()
        csv.writer(out, lineterminator=self.newline).writerows(self.rows)
        return out.getvalue()

    def save(self, dry_run: bool) -> bool:
        text = self.text()
        if text == self.original:
            return False
        if not dry_run:
            self.path.write_bytes((b"\xef\xbb\xbf" if self.bom else b"") + text.encode("utf-8"))
        return True


def _stage(work: Path, name: str) -> dict:
    return json.loads((work / f"cal_{name}.json").read_text(encoding="utf-8"))["dungeons"]


def scale_monster(monsters: CsvTable, monster_id: str, factor: float, report: list) -> None:
    row = monsters.find("monsterId", monster_id)
    for column in ("hp", "attack"):
        index = monsters.col(column)
        before = int(row[index])
        row[index] = str(max(1, int(round(before * factor))))
        report.append(f"{monster_id}.{column} {before} -> {row[index]} (x{factor:.4f})")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--work", required=True)
    parser.add_argument("--stages", default="ladder,normal,elite,boss,hidden,dimensional")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    work = Path(args.work)
    stages = args.stages.split(",")
    report: list[str] = []
    dungeons = CsvTable("DungeonCatalogData")
    monsters = CsvTable("MonsterFullData")
    rules = CsvTable("CombatRuntimeRuleData")
    if "elite" in stages and any(row and row[0] == "DUNGEON_ELITE_ENTRY_DAMAGE_DONE_BP" for row in rules.rows[1:]):
        parser.error("Current elites use next-grade NORMAL stats and damage multipliers. Use monster_attrition_balance / monster_attrition_publish; historical elite stat calibration is retired.")
    pool = list(csv.DictReader(open(CATALOGS / "DungeonMonsterPoolData.csv", encoding="utf-8-sig")))

    if "ladder" in stages:
        ladder = json.loads((work / "ladder.json").read_text(encoding="utf-8"))
        for dungeon_id, value in ladder["recommended"].items():
            row = dungeons.find("dungeonId", dungeon_id)
            index = dungeons.col("recommendedPower")
            report.append(f"{dungeon_id}.recommendedPower {row[index]} -> {value}")
            row[index] = str(int(value))

    if "normal" in stages:
        normal = _stage(work, "normal")
        seen: dict[str, float] = {}
        for entry in pool:
            if entry["monsterRole"] == "NORMAL" and entry["dungeonId"] in normal:
                seen[entry["monsterId"]] = normal[entry["dungeonId"]]["factor"]
        normal_species = {e["monsterId"] for e in pool if e["monsterRole"] == "NORMAL"}
        for entry in pool:  # TOP-only elite species: no NORMAL row anywhere
            if (entry["monsterRole"] == "ELITE" and entry["monsterId"] not in normal_species
                    and entry["dungeonId"] in normal):
                seen[entry["monsterId"]] = normal[entry["dungeonId"]]["factor"]
        for monster_id, factor in sorted(seen.items()):
            scale_monster(monsters, monster_id, factor, report)

    if "elite" in stages:
        elite = _stage(work, "elite")
        current_debuff = json.loads(rules.find("ruleId", "DUNGEON_ELITE_DEBUFF_BP_JSON")[rules.col("stringValue")] or "{}")
        debuff = dict(current_debuff)
        for d, v in sorted(elite.items()):
            bp = min(10000, int(round(current_debuff.get(d, 10000) * v["factor"])))
            if bp < 10000: debuff[d] = bp
            else: debuff.pop(d, None)
        row = rules.find("ruleId", "DUNGEON_ELITE_DEBUFF_BP_JSON")
        row[rules.col("stringValue")] = json.dumps(debuff, separators=(",", ":"))
        report.append(f"DUNGEON_ELITE_DEBUFF_BP_JSON = {row[rules.col('stringValue')]}")
        report += [f"ELITE_NO_DEBUFF {d} would need x{v['factor']:.3f} (win {v['validated']['win']:.3f} at that factor)"
                   for d, v in sorted(elite.items()) if v["factor"] >= 0.995]

    if "boss" in stages:
        boss = _stage(work, "boss")
        for entry in pool:
            if entry["monsterRole"] == "BOSS" and entry["dungeonId"] in boss:
                scale_monster(monsters, entry["monsterId"], boss[entry["dungeonId"]]["factor"], report)

    for stage, rule_id in (("hidden", "HIDDEN_BOSS_DUNGEON_SCALE_BP_JSON"),
                           ("dimensional", "DIMENSIONAL_BOSS_DUNGEON_SCALE_BP_JSON")):
        if stage not in stages:
            continue
        results = _stage(work, stage)
        row = rules.find("ruleId", rule_id)
        current = json.loads(row[rules.col("stringValue")] or "{}")
        scale = dict(current)
        scale.update({d: max(1, min(50000, int(round(current.get(d, 10000) * v["factor"]))))
                      for d, v in results.items()})
        scale = dict(sorted(scale.items()))
        row[rules.col("stringValue")] = json.dumps(scale, separators=(",", ":"))
        report.append(f"{rule_id} = {row[rules.col('stringValue')]}")

    changed = [t.path.name for t in (dungeons, monsters, rules) if t.save(args.dry_run)]
    print("\n".join(report))
    print(("DRY-RUN would change: " if args.dry_run else "changed: ") + ", ".join(changed))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


