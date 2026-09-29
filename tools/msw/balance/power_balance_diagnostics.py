"""Trace real unique execution without replacing combat effects or random draws.

The trace is diagnostic only, not another seed partition for fitting or acceptance.
All output belongs in an external work directory. Ordinary duel results are checked
against a separate uninstrumented host for every traced fight.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from .power_balance_design import BalanceDesign
from .power_balance_measure import CapacityMeter, stripped_build
from .power_calibration_host import CalibrationHost


TRACE_HOOKS = r'''
powerBalanceTrace = {}
local function increment(unit, event)
    local state = unit.evolution
    if state == nil then return end
    local key = unit.id .. ":" .. state.rule.stageSkillId
    local entry = powerBalanceTrace[key]
    if entry == nil then
        entry = {unitId=unit.id, skillId=state.rule.stageSkillId,
                 family=state.rule.family, stage=state.rule.stage, counts={}}
        powerBalanceTrace[key] = entry
    end
    entry.counts[event] = (entry.counts[event] or 0) + 1
end
local logic = _UniqueSkillEvolutionCombatLogic
local basic = logic.OnBasicHit
logic.OnBasicHit = function(self, ctx, target, effect)
    increment(ctx.source, "basicProc")
    return basic(self, ctx, target, effect)
end
local cast = logic.Cast
logic.Cast = function(self, ctx, target)
    increment(ctx.source, "cast")
    local area = ctx.source.evolution.area
    if area ~= nil and area.expire > ctx.tick then
        increment(ctx.source, "replacedUnexpiredArea")
    end
    return cast(self, ctx, target)
end
local tickArea = logic.TickArea
logic.TickArea = function(self, ctx)
    local area = ctx.source.evolution.area
    if area ~= nil and ctx.tick >= area.expire then
        increment(ctx.source, "naturalAreaExpiryVisited")
    end
    return tickArea(self, ctx)
end
local cold = logic.Cold
logic.Cold = function(self, ctx, target)
    increment(ctx.source, "cold")
    local owned = ctx.source.evolution.owned[target.id]
    local previous = owned ~= nil and owned.frozenUntil or 0
    local result = cold(self, ctx, target)
    owned = ctx.source.evolution.owned[target.id]
    if owned ~= nil and (owned.frozenUntil or 0) > (previous or 0) then
        increment(ctx.source, "freezeApplied")
    end
    return result
end
local damage = logic.Damage
logic.Damage = function(self, ctx, target, ...)
    increment(ctx.source, "derivedDamageAttempt")
    local actual = damage(self, ctx, target, ...)
    if actual > 0 then increment(ctx.source, "derivedDamageHit") end
    return actual
end
local heal = logic.Heal
logic.Heal = function(self, ctx, amount)
    increment(ctx.source, "healAttempt")
    return heal(self, ctx, amount)
end
'''


def diagnose(source: Path, work: Path, identifiers=None, population=False):
    reference = CalibrationHost(source)
    traced = CalibrationHost(source)
    traced.lua.execute(TRACE_HOOKS)
    design = BalanceDesign(reference)
    meter = CapacityMeter(source, work / "diagnostic-cache") if population else None
    targets = [t for t in design.targets if t["kind"] == "unique"]
    if identifiers:
        missing = set(identifiers) - {t["id"] for t in targets}
        if missing:
            raise ValueError("Unknown unique IDs: " + repr(sorted(missing)))
        targets = [t for t in targets if t["id"] in identifiers]
    records = []
    for target in targets:
        for style in ("physical", "magic"):
            treatment, control = design.pair(target, style, 20, "solo")
            rule = treatment["_powerCalibration"]["uniqueRules"].get(target["id"])
            if rule is None or rule["stage"] != target["tier"]:
                raise AssertionError("Wrong equipped unique stage: " + target["id"])
            if rule["parameters"] != json.loads(target["row"]["parametersJson"]):
                raise AssertionError("Unique parameters changed before combat: " + target["id"])
            companions = [reference.freeze(stripped_build(s, 20), omit_unique=True)
                          for s in ("physical", "magic")]
            seed = 192760927
            opponents = meter.refs[f"{style}-20"] if meter else [control]
            if meter:
                companions = meter.companions[f"{style}-20"]
            for index, opponent in enumerate(opponents):
                traced.lua.globals().powerBalanceTrace = traced.table({})
                expected = reference.duel(treatment, opponent, seed, 3, companions)
                actual = traced.duel(treatment, opponent, seed, 3, companions)
                if actual != expected:
                    raise AssertionError("Instrumentation changed a duel: " + target["id"])
                record = {"id": target["id"], "style": style, "seed": seed,
                          "opponent_index": index, "population_opponents": population,
                          "stage": rule["stage"], "parameters": rule["parameters"],
                          "trace": traced.plain(traced.lua.globals().powerBalanceTrace),
                          "units": actual["units"], "ticks": actual["endTick"],
                          "result_identical_without_instrumentation": True}
                records.append(record)
                print(json.dumps({"id": target["id"], "style": style, "opponent": index,
                                  "ticks": record["ticks"], "trace": record["trace"]},
                                  ensure_ascii=False), flush=True)
    reference.verify()
    traced.verify()
    if meter:
        meter.host.verify()
        meter.close()
    report = {"schema": 1, "diagnostic_only": True, "maker_verified": False,
              "real_battles": len(records) * 2, "records": records}
    work.mkdir(parents=True, exist_ok=True)
    (work / "unique-runtime-diagnostics.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--ids", nargs="+")
    parser.add_argument("--population", action="store_true", help="Trace all eight frozen opponents at budget 20")
    args = parser.parse_args()
    project = Path(__file__).resolve().parents[3]
    if args.work.resolve().is_relative_to(project):
        raise SystemExit("Diagnostic work must be outside the project")
    diagnose(args.source, args.work, args.ids, args.population)


if __name__ == "__main__":
    main()
