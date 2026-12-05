"""Auto battles nobody plays back skip per-tick inspection snapshots without changing any outcome.

The startup smoke (AutoExplorationLogic:Simulate) grew past the 10 s server script limit because every
battle of every NPC party built and signed an INSPECTION snapshot for each unit on each tick, then the
cue stream was dropped unread (2026-10-13). Only battles whose replay is captured keep them now.
Installed host Lua through PowerHost; no Maker, accounts or storage.
"""
from pathlib import Path
import hashlib
import json
import random
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from tools.msw.balance.power_host import PowerHost

SNAPSHOTS = [{"characterId": "C001", "power": 120}, {"characterId": "C002", "power": 100},
             {"characterId": "C003", "power": 90}]
PRESENTATION = {"cues", "droppedCues", "degradedCues", "budgetOk"}
# The pre-2026-10-13 signature: every key ordered by tostring through a comparator.
REFERENCE_SIGNATURE = r"""
local function reference(snapshot)
  local keys, parts = {}, {}
  for key,_ in pairs(snapshot) do table.insert(keys,key) end
  table.sort(keys,function(a,b) return tostring(a)<tostring(b) end)
  for _,key in ipairs(keys) do
    local value=snapshot[key]
    table.insert(parts,tostring(key).."="..(type(value)=="table" and reference(value) or tostring(value)))
  end
  return "{"..table.concat(parts,"|").."}"
end
return reference
"""


def make_host():
    host = PowerHost(ROOT, verify_each_snapshot=False, gates={})
    host.lua.globals().DateTime = host.table({"UtcNow": {"Elapsed": 0}})
    host.lua.execute("""
      local guid = 0
      _UtilLogic = {ElapsedSeconds = 0,
        NewGuid = function() guid = guid + 1 return string.format('guid-%08d', guid) end,
        RandomDouble = function() return 0.5 end,
        RandomIntegerRange = function(_, a, b) return a end}
    """)
    assert host.plain(host.call("DungeonCatalogLogic", "ReloadAndValidate")).get("ok")
    return host


def outcome(value, captured):
    # Uncaptured battles may differ only in their presentation cue stream.
    if isinstance(value, dict):
        keep = captured or "cues" not in value
        return {k: outcome(v, captured) for k, v in value.items() if keep or k not in PRESENTATION}
    if isinstance(value, list):
        return [outcome(v, captured) for v in value]
    return value


def digest(result):
    run = result.get("run") or {}
    view = {k: v for k, v in result.items() if k != "run"}
    view["run"] = {k: v for k, v in run.items() if k != "autoBattleReplays"}
    pack = {"outcome": outcome(view, False), "captured": outcome(run.get("autoBattleReplays") or [], True)}
    return hashlib.sha256(json.dumps(pack, sort_keys=True).encode()).hexdigest()


class UnpresentedBattleInspectionRegression(unittest.TestCase):
    def simulate(self, record_all, seed, directive):
        host = make_host()
        published = {"skipped": 0, "recorded": 0}
        result_logic = host.load("HeadlessCombatResultLogic")
        evaluate = result_logic["EvaluateWinner"]

        def counting(this, units, cues, tick, skip=None):
            published["skipped" if skip else "recorded"] += 1
            return evaluate(this, units, cues, tick, skip)
        result_logic["EvaluateWinner"] = counting
        if record_all:
            # Old behaviour: every battle publishes inspection, captured or not.
            combat = host.load("HeadlessCombatLogic")
            original = combat["RunBattle"]

            def run_with_inspection(this, snapshots, encounter, seed_value):
                encounter["skipInspection"] = False
                return original(this, snapshots, encounter, seed_value)
            combat["RunBattle"] = run_with_inspection
        result = host.plain(host.call("AutoExplorationLogic", "Simulate", seed, SNAPSHOTS, directive))
        self.assertTrue(result.get("ok"), result.get("code"))
        self.assertEqual(host.errors, [])
        return digest(result), published

    def test_skipping_inspection_keeps_every_outcome_and_captured_replay(self):
        # Each scenario must contain both captured (player) and uncaptured (NPC) battles. Under the current
        # auto decision policy seed 5 SAFE lets the player settle without one fight, so seed 2 SAFE is used.
        for seed, directive in ((7, "BOSS"), (2, "SAFE")):
            with self.subTest(seed=seed):
                fast, fast_counts = self.simulate(False, seed, directive)
                full, full_counts = self.simulate(True, seed, directive)
                self.assertEqual(fast, full, "skipping inspection changed an outcome or a captured replay")
                self.assertGreater(fast_counts["skipped"], 0, "uncaptured NPC battles must skip inspection")
                self.assertGreater(fast_counts["recorded"], 0, "the player's captured battles keep inspection")
                self.assertEqual(full_counts["skipped"], 0)

    def test_signature_matches_the_reference_ordering(self):
        host = make_host()
        reference = host.lua.execute(REFERENCE_SIGNATURE)
        signature = host.load("CombatInspectionProjectionLogic")["Signature"]
        rng = random.Random(1013)

        def sample(depth):
            kind = rng.randrange(4)
            size = rng.choice([0, 1, 3, 9, 10, 12])
            if kind == 0:  # dense list, including the 10+ case whose tostring order is not numeric
                return [leaf(depth) for _ in range(size)]
            if kind == 1:  # sparse integer keys
                return {rng.randrange(1, 30): leaf(depth) for _ in range(size)}
            if kind == 2:  # mixed keys
                return {(rng.randrange(1, 5) if rng.random() < 0.5 else "k%d" % rng.randrange(20)): leaf(depth)
                        for _ in range(size)}
            return {"k%d" % rng.randrange(40): leaf(depth) for _ in range(size)}

        def leaf(depth):
            roll = rng.random()
            if depth < 3 and roll < 0.25:
                return sample(depth + 1)
            return rng.choice([0, 1, -3, 2.5, 10000, "BUFF", "", True, False])

        for _ in range(400):
            value = host.table(sample(0))
            self.assertEqual(signature(host.load("CombatInspectionProjectionLogic"), value), reference(value))

    def test_wiring(self):
        auto = (ROOT / "RootDesk/MyDesk/Exploration/Auto/Domain/AutoExplorationCombatLogic.mlua").read_text(encoding="utf-8")
        flag = auto.index("encounter.skipInspection = not _AutoExplorationPartyIdentityLogic:ShouldCaptureAutoBattleReplay(run, party)")
        self.assertLess(flag, auto.index("_HeadlessCombatLogic:RunBattle(snapshotResult.snapshots, encounter, battleSeed)"))
        combat = (ROOT / "RootDesk/MyDesk/Combat/HeadlessCombatLogic.mlua").read_text(encoding="utf-8")
        # Every winner evaluation passes the inspection flag; the tick loop now has one shared end check
        # (2026-10-23, reinforcements keep a side alive until its last pending spawn).
        self.assertEqual(combat.count("EvaluateWinner(units, cues, tick, encounter.skipInspection == true)"), 1)
        self.assertEqual(combat.count("EvaluateWinner("), 1)
        self.assertNotIn("EvaluateWinner(units, cues, tick)\n", combat.replace("\r\n", "\n"))


if __name__ == "__main__":
    unittest.main()
