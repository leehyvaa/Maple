from __future__ import annotations

import copy
import csv
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
BALANCE_ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = BALANCE_ROOT / "runs" / "baseline_inputs"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.msw.balance.runtime_adapter import RuntimeAdapter
from tools.msw.balance.catalog_snapshot import CatalogSnapshot
from tools.msw.mlua_test_harness import create_harness


class CapturingRuntimeAdapter(RuntimeAdapter):
    """Capture the source-owned XP function inputs without a second game mutation."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.xp_source_input = None

    def _terminal_outcome(self, live, settlement, squad_id):
        after_claim = settlement.get("_actualDomainPayloads", {}).get("afterClaim")
        if isinstance(after_claim, dict) and isinstance(after_claim.get("PendingJobs"), str):
            jobs = json.loads(after_claim["PendingJobs"]).get("jobs", {})
            job = jobs.get("AUTO:" + squad_id, {})
            result = job.get("result", {}) if isinstance(job, dict) else {}
            receipt = result.get("settlement", {}) if isinstance(result, dict) else {}
            cargo = receipt.get("cargo", {}) if isinstance(receipt, dict) else {}
            source_run = (live.get("_logicalSession") or {}).get("run") or {}
            player_id = source_run.get("playerPartyId")
            party = (source_run.get("parties") or {}).get(player_id) or {}
            if source_run and cargo and party:
                self.xp_source_input = {
                    "run": copy.deepcopy(source_run),
                    "cargo": copy.deepcopy(cargo),
                    "party": copy.deepcopy(party),
                }
        return RuntimeAdapter._terminal_outcome(live, settlement, squad_id)


def _csv_rows(name: str) -> list[dict[str, str]]:
    path = SNAPSHOT / "RootDesk" / "MyDesk" / "Data" / "Catalogs" / name
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


class XpSourceReconciliationTests(unittest.TestCase):
    def test_level9_boundary_uses_authored_1240_requirement_and_moves_surplus_to_overflow(self) -> None:
        levels = {int(row["level"]): int(row["requiredExp"]) for row in _csv_rows("LevelGrowthData.csv")}
        promotions = {int(row["promotion"]): int(row["requiredExpMultiplierBp"])
                      for row in _csv_rows("PromotionProgressionData.csv") if row["enabled"] == "true"}
        lifecycle_rule = next(row for row in _csv_rows("CharacterLifecycleRuleData.csv")
                              if row["enabled"] == "true")
        scale = int(lifecycle_rule["promotionMultiplierScaleBp"])
        round_unit = int(lifecycle_rule["promotionRequiredExpRoundUnit"])
        self.assertEqual(levels[9], 1240)

        h = create_harness()
        repository = h.lua.table_from({
            "EnsureLoaded": lambda _: True,
            "GetMaxLevel": lambda _: max(levels),
            "GetLevelGrowth": lambda _, level: h.lua.table_from({"requiredExp": levels[int(level)]}),
        })
        lifecycle = h.lua.table_from({
            "GetMaxPromotion": lambda _: max(promotions),
            "ComputeRequiredExp": lambda _, base, promotion: int(
                ((int(base) * promotions[int(promotion)] + scale - 1) // scale + round_unit - 1)
                // round_unit * round_unit),
        })
        h.lua.globals()._CharacterProgressionRepositoryLogic = repository
        h.lua.globals()._CharacterLifecycleCatalogLogic = lifecycle
        h.lua.globals()._SkillMasteryProgressPolicyLogic = h.lua.table_from({
            "GrantRunMasteryExp": lambda *_: None,
        })
        policy = h.load_class("SettlementRewardPolicyLogic", {"RequiredExpForPromotion", "ApplyExperienceToCharacter"})

        def character(exp: int):
            return h.lua.table_from({
                "characterId": "char-boundary", "level": 9, "promotion": 0, "exp": exp, "overflowExp": 0,
                "pendingLevelUps": {"schemaVersion": 1, "count": 0, "offersById": {"schemaVersion": 1}},
            }, recursive=True)

        below = character(1239)
        policy.ApplyExperienceToCharacter(policy, below, 0, "lv9-below")
        self.assertEqual(int(below["level"]), 9)
        self.assertEqual(int(below["exp"]), 1239)

        exact = character(1239)
        result = policy.ApplyExperienceToCharacter(policy, exact, 1, "lv9-exact")
        self.assertEqual(int(result["gainedLevels"]), 1)
        self.assertEqual(int(exact["level"]), 10)
        self.assertEqual(int(exact["exp"]), 0)
        self.assertEqual(int(exact["overflowExp"]), 0)
        self.assertEqual(int(exact["pendingLevelUps"]["count"]), 1)

        surplus = character(1239)
        policy.ApplyExperienceToCharacter(policy, surplus, 101, "lv9-surplus")
        self.assertEqual(int(surplus["level"]), 10)
        self.assertEqual(int(surplus["exp"]), 0)
        self.assertEqual(int(surplus["overflowExp"]), 100)
    def test_actual_monster_hunt_xp_matches_independent_authored_source_call(self) -> None:
        scratch = tempfile.TemporaryDirectory(prefix="activity-xp-source-")
        self.addCleanup(scratch.cleanup)
        current = CatalogSnapshot.capture(ROOT, Path(scratch.name) / "inputs")
        # Guard the independent source invocation against accidentally drifting to a
        # different live SettlementLogic implementation than the frozen snapshot.
        relative = Path("RootDesk/MyDesk/Settlement/SettlementLogic.mlua")
        frozen = current.root / relative
        live = ROOT / relative
        self.assertEqual(hashlib.sha256(frozen.read_bytes()).digest(), hashlib.sha256(live.read_bytes()).digest())

        scenario = {"start_utc_ms": 1789830000000, "runtime": {"max_commands": 192, "fast_json": True}}
        adapter = CapturingRuntimeAdapter(current.root, scenario)
        handle = adapter.create_account(11, {"initial_crystals": 0, "monthly_pass": False})
        result = adapter.execute_expedition(handle, "DUN_LOW_FOREST", "MONSTER_HUNT", 0)
        self.assertEqual(result.get("status"), "OK", result)
        self.assertIsNotNone(adapter.xp_source_input)
        source_exp = result["terminal"]["expPerCharacter"]
        self.assertGreater(source_exp, 0)

        number_rules: dict[str, int] = {}
        json_rules: dict[str, object] = {}
        for row in _csv_rows("SettlementRuleData.csv"):
            if row.get("numberValue") not in (None, ""):
                number_rules[row["ruleId"]] = int(row["numberValue"])
            if row.get("jsonValue") not in (None, ""):
                json_rules[row["ruleId"]] = json.loads(row["jsonValue"])
        grade_rules = {}
        for row in _csv_rows("SettlementProgressionGradeData.csv"):
            aliases = [row.get("grade", "")] + [value for value in row.get("aliasesCsv", "").split(",") if value]
            parsed = {
                "skillStoneExperience": int(row["skillStoneExperience"]),
                "bossExpStandard": int(row["bossExpStandard"]),
                "bossExpEmpowered": int(row["bossExpEmpowered"]),
                "bossExpHidden": int(row["bossExpHidden"]),
                "bossExpDimensional": int(row["bossExpDimensional"]),
            }
            for alias in aliases:
                grade_rules[alias.upper()] = parsed

        # This is a separate Lua runtime. It calls the original authored
        # SettlementLogic.ComputeCargoExperience from source. Python supplies only
        # the frozen catalog ports; it does not reproduce the XP formula.
        h = create_harness()
        h.load_class("DungeonExperienceLogic")
        resource = h.load_class("ResourceEconomyCatalogLogic", {"ResolveSettlementContributionRateBp"})
        resource.GetSettlementNumber = lambda _, key: number_rules[str(key)]
        resource.GetSettlementJson = lambda _, key: h.lua.table_from(copy.deepcopy(json_rules[str(key)]), recursive=True)
        resource.GetSettlementGrade = lambda _, grade: h.lua.table_from(
            copy.deepcopy(grade_rules[str(grade).upper()]), recursive=True)
        resource.ResolveSettlementContributionRateBp = resource.ResolveSettlementContributionRateBp
        h.lua.globals()._ResourceEconomyCatalogLogic = resource
        settlement_logic = h.load_class("SettlementLogic", {"ComputeCargoExperience"})

        captured = adapter.xp_source_input
        independent = settlement_logic.ComputeCargoExperience(
            settlement_logic,
            h.lua.table_from(captured["run"], recursive=True),
            h.lua.table_from(captured["cargo"], recursive=True),
            h.lua.table_from(captured["party"], recursive=True),
        )
        self.assertEqual(int(independent), int(captured["cargo"]["expPerCharacter"]))
        self.assertEqual(int(independent), int(source_exp))

        # The normal non-level-crossing sample must then persist that exact payout
        # once to every actual active-squad member, not divide or multiply it.
        state = adapter.export_state(handle)
        exp_values = [int(row.get("exp", 0)) for row in state["characters"]["characters"]]
        self.assertEqual(exp_values, [int(source_exp)] * 3)


if __name__ == "__main__":
    unittest.main()
