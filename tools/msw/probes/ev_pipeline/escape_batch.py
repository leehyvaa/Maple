"""One authored auto expedition per fresh account; outcome distribution for a snapshot.

Usage: python -B escape_batch.py <snapshot> <DUNGEON_ID> <STRATEGY_ID> <runs> <out.json> [aggressive]
"""
import collections, json, sys, statistics
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from tools.msw.balance import runtime_adapter as ra

SNAP, DUNGEON, POLICY, N, OUT = Path(sys.argv[1]), sys.argv[2], sys.argv[3], int(sys.argv[4]), Path(sys.argv[5])
scenario = {"schema_version": 1, "start_utc_ms": 1789830000000, "runtime": {"max_commands": 2048, "fast_json": True}}
adapter = ra.RuntimeAdapter(SNAP, scenario)
# The product UI sends a schema-v1 strategy plan; a bare directive like BOSS falls back to the legacy scorer.
PLAN = json.dumps({"schemaVersion": 1, "strategyId": POLICY, "aggressiveFarming": len(sys.argv) > 6 and sys.argv[6] == "aggressive"})
_orig_prepare = adapter._authored._prepare_account_components
def _install_plan(case, staged):
    result = _orig_prepare(case, staged)
    case.lua.globals().escapeBatchPlanJson = PLAN
    case.lua.execute(r"""
        if _FacilityJobApplicationLogic ~= nil and _FacilityJobApplicationLogic.StartAutoExploration ~= nil then
            local escapeBatchStart = _FacilityJobApplicationLogic.StartAutoExploration
            _FacilityJobApplicationLogic.StartAutoExploration = function(self, owner, squadId, dungeonId, directive, clientActionId, planJson)
                return escapeBatchStart(self, owner, squadId, dungeonId, directive, clientActionId, escapeBatchPlanJson)
            end
        end
    """)
    return result
adapter._authored._prepare_account_components = _install_plan
import csv
_levels = sorted((int(r["level"]), int(r["requiredExp"])) for r in csv.DictReader(open(SNAP / "RootDesk/MyDesk/Data/Catalogs/LevelGrowthData.csv", encoding="utf-8-sig")))
CUM, _acc = {}, 0
for _lvl, _req in _levels:
    CUM[_lvl] = _acc
    _acc += _req
rows = []
for i in range(N):
    handle = adapter.create_account(101 + i, {"id": "free", "policy": POLICY})
    res = adapter.execute_expedition(handle, DUNGEON, POLICY, 1789830000000 + 60_000)
    t = res.get("terminal") or {}
    xp = t.get("xpCargoSources") or {}
    st = res.get("state") or {}
    chars = ((st.get("characters") or {}).get("characters")) or []
    party_xp = sum(CUM.get(int(c.get("level", 1)), 0) + int(c.get("exp", 0) or 0) for c in chars if isinstance(c, dict))
    gold = (st.get("resources") or {}).get("gold")
    kinds = {}
    for b in (t.get("battleTrace") or []):
        if isinstance(b, dict) and b.get("isPlayerParty") is True:
            k = str(b.get("encounterKind", "")) + ":" + str(b.get("winner", ""))
            kinds[k] = kinds.get(k, 0) + 1
    # Ore mining activities are keyed "mining:<node>:<stage>" in the activity-XP ledger (DungeonExperienceLogic).
    applied = ((xp.get("dungeonExperience") or {}).get("appliedKeys")) or {}
    mining_stages = sorted(int(str(k).rsplit(":", 1)[1]) for k in applied if str(k).startswith("mining:"))
    rows.append({"mining_stages": mining_stages,
                 "pre_resources": {k: v for k, v in (xp.get("preRetentionRecoveredResources") or {}).items()
                                   if k != "schemaVersion" and v},
                 "battles": kinds, "ok": res.get("ok"), "code": res.get("code"), "outcome": t.get("outcomeCode"),
                 "exit": t.get("exitCode"), "turns": t.get("turns"), "kills": t.get("playerMonsterKills"), "rivals": t.get("rivalEncounterCount"),
                 "retainedBp": xp.get("retainedBp"), "party_xp": party_xp, "gold": gold, "xp": {k: v for k, v in xp.items() if isinstance(v, (int, float))}})
    print(i, rows[-1], flush=True)
    if not res.get("ok"): print("ERR", {k: str(v)[:600] for k, v in res.items() if k not in ("state", "nativeJson")}, flush=True)
ok = [r for r in rows if r["ok"]]
summary = {"n": len(rows), "ok": len(ok),
           "exits": collections.Counter(f"{r['outcome']}/{r['exit']}" for r in ok),
           "escape_rate": sum(r["outcome"] == "SUCCESS" for r in ok) / max(1, len(ok)),
           "mean_kills": statistics.mean([r["kills"] or 0 for r in ok]) if ok else 0,
           "mean_mining": statistics.mean([len(r["mining_stages"]) for r in ok]) if ok else 0,
           "mean_party_xp": statistics.mean([r["party_xp"] for r in ok]) if ok else 0,
           "mean_gold": statistics.mean([r["gold"] or 0 for r in ok]) if ok else 0}
print(json.dumps(summary, default=str))
OUT.write_text(json.dumps({"summary": summary, "rows": rows}, default=str, indent=1), encoding="utf-8")
