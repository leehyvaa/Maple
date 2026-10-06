"""Rescale outlier slot-skill effect numbers toward their grade display target. Run with --help.

Input: a skill_power_probe report. For every acquirable skill whose 70:30 value is outside
target x [0.8, 1.2], damage/heal/shield/buff magnitudes are multiplied by target/value
(clamped to [0.4, 2.5] per pass). Cooldowns, durations, ranges, targets, hits, stacks,
caps and trigger thresholds are structure and stay untouched. Description percentages that
match a changed value are rewritten. Sources: rule file (representatives), boss_skills.json
(tier skills) and monster_skills.json (ordinary roster/boss additions).
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
TARGETS = {"COMMON": 50, "RARE": 70, "EPIC": 100, "LEGENDARY": 140, "ULTIMATE": 200}
SCALE_KEYS = {"coefficientBp", "bp", "damageBp", "dotBp", "healBp", "healHpBp", "missingHpBp", "rateBp",
              "fallbackBp", "explodeBp", "hitBp", "attackBp", "reductionBp", "dodgeBp", "echoBp",
              "shieldBp", "valueBp", "hpBp", "curseBp", "storeBp"}
# hpBp is a threshold for EXECUTE and an obstacle size for OBSTACLE; durations/caps never scale.
SKIP_OPS_FOR = {"hpBp": {"EXECUTE", "OBSTACLE"}}
LIMITS = {"dodgeBp": 3000, "reductionBp": 6000}
RULES = ROOT / "tools/msw/builders/lib/monster_skill_v2_rules.cjs"
PLAN = ROOT / "master/monster_skill_balance_v2.json"
BOSS = ROOT / "master/boss_skills.json"
MASTER = ROOT / "master/monster_skills.json"


def pct(bp):
    return f"{abs(bp) / 100:.2f}".rstrip("0").rstrip(".")


def scale_node(node, factor, changes, op=None):
    if isinstance(node, list):
        for item in node:
            scale_node(item, factor, changes, op)
        return
    if not isinstance(node, dict):
        return
    op = node.get("op", op)
    for key, value in list(node.items()):
        if isinstance(value, (dict, list)):
            scale_node(value, factor, changes, op if key != "actions" else None)
        elif key in SCALE_KEYS and isinstance(value, (int, float)) and not isinstance(value, bool) and value != 0:
            if op in SKIP_OPS_FOR.get(key, ()):
                continue
            limit = LIMITS.get(key, 9000 if op == "STAT" else 1_000_000)
            new = int(round(value * factor))
            new = max(-limit, min(limit, new)) if value < 0 else min(limit, new)
            if new == 0:
                new = 1 if value > 0 else -1
            if new != value:
                node[key] = new
                changes.append((value, new))


def rewrite_text(text, changes):
    for old, new in sorted(set(changes), key=lambda c: -abs(c[0])):
        a, b = pct(old) + "%", pct(new) + "%"
        if a != b:
            text = re.sub(r"(?<![\d.])" + re.escape(a), b, text)
    return text


def plan_factors(report, low=0.4, high=2.5):
    factors = {}
    for row in report["rows"]:
        target = TARGETS[row["grade"]]
        value = row["C"]
        if value > 0 and 0.8 * target <= value <= 1.2 * target:
            continue
        factor = target / value if value > 0 else high
        factors[row["skillId"]] = max(low, min(high, factor))
    return factors


def apply(factors):
    log = {}
    # 1) Representative rules: one addBp line per monster with JSON ops/extra.
    lines = RULES.read_text(encoding="utf-8").split("\n")
    pattern = re.compile(r"^addBp\('([^']+)',(-?\d+),(\[.*\]),(\{.*\})\);$")
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    entries = {e["monsterId"]: e for e in plan["entries"]}
    for i, line in enumerate(lines):
        m = pattern.match(line)
        if not m or "skill_monster_" + m.group(1) not in factors:
            continue
        mid = m.group(1)
        node = {"coefficientBp": int(m.group(2)), "ops": json.loads(m.group(3)), "extra": json.loads(m.group(4))}
        changes = []
        scale_node(node, factors["skill_monster_" + mid], changes)
        lines[i] = (f"addBp('{mid}',{node['coefficientBp']},{json.dumps(node['ops'], ensure_ascii=False, separators=(',', ':'))},"
                    f"{json.dumps(node['extra'], ensure_ascii=False, separators=(',', ':'))});")
        if mid in entries:
            entries[mid]["proposal"] = rewrite_text(entries[mid]["proposal"], changes)
        log["skill_monster_" + mid] = changes
    RULES.write_text("\n".join(lines), encoding="utf-8")
    PLAN.write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # 2) Tier boss skills and 3) ordinary additions kept verbatim in the master file.
    for path in (BOSS, MASTER):
        rows = json.loads(path.read_text(encoding="utf-8"))
        for row in rows:
            sid = row["skillId"]
            if sid not in factors or sid in log and path == MASTER:
                continue
            changes = []
            params = row["parameters"]
            v2 = params.get("v2")
            scale_node(v2 if v2 is not None else params, factors[sid], changes)
            if v2 is not None:
                for key in ("coefficientBp", "healBp", "shieldBp", "valueBp"):
                    if key in params and key in v2:
                        params[key] = v2[key]
            if changes:
                row["description"] = rewrite_text(row.get("description", ""), changes)
                log[sid] = changes
        path.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return log


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--report", type=Path, required=True)
    p.add_argument("--log", type=Path, required=True)
    args = p.parse_args(argv)
    report = json.loads(args.report.read_text(encoding="utf-8"))
    factors = plan_factors(report)
    log = apply(factors)
    args.log.write_text(json.dumps({"factors": factors, "changes": log}, ensure_ascii=False, indent=1), encoding="utf-8")
    missing = sorted(set(factors) - set(log))
    print(f"outliers {len(factors)} rescaled {len(log)} untouched {missing}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
