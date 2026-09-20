from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
import unittest

from tools.msw.mlua_test_harness import create_harness
from tools.msw.balance.battle_oracle import (
    BattleProvider,
    SINGLETON_STATE_SCHEMA_V1,
    capture_poststate,
    monitor_external_rng,
    restore_poststate,
)
from tools.msw.balance.battle_kernel import (
    BattleKernelBank,
    KernelIntegrityError,
    validate_authored_battle_result,
)
from tools.msw.balance.fast_expedition import validate_resolution


def make_case(*, external_rng: bool = False):
    harness = create_harness()
    lua = harness.lua
    g = lua.globals()
    for object_name, fields in SINGLETON_STATE_SCHEMA_V1.items():
        values = {}
        for index, field in enumerate(fields):
            if field in {"IsReady", "CueBudgetErrorLogged", "CueDegradeLogged"}:
                values[field] = False
            elif field == "SimRuleVersion":
                values[field] = "before"
            elif field.endswith("Scratch") or field in {
                "Distances", "Neighbors", "Integers", "Strings", "RoleAliases",
                "RangedWeaponAliases", "Rules", "WeaponRules", "CombatSkills",
                "CombatEncounters", "CombatRules", "CombatEffectNodes", "CombatEffectChildren",
            }:
                values[field] = lua.table_from({"marker": index}, recursive=True)
            else:
                values[field] = index
        g[object_name] = lua.table_from(values)
    g._PlacementCombatGridLogic.EnsureGeometry = lambda _self: None
    for object_name in (
        "_CombatRuntimeCatalogLogic",
        "_CombatSpatialCatalogLogic",
        "_CombatDefinitionRepositoryLogic",
    ):
        g[object_name].EnsureLoaded = lambda _self: True
    if external_rng:
        run = lua.eval("""function(self,snapshots,encounter,seed)
            local ignored=math.random(1,100)
            _HeadlessCombatLogic.StepMs=77
            _HeadlessCombatLogic.SimRuleVersion='after-rng'
            return {schemaVersion=2,simRuleVersion='after-rng',seed=seed,stepMs=77,
                    aiDecisionIntervalMs=100,aiDecisionIntervalTicks=2,aiDecisionCount=3,
                    stepSeconds=0.077,cueLimit=100,maxTicks=100,winner='PARTY',endTick=17,
                    rngDrawIndex=1,partyAlive=1,monsterAlive=0,monsterDefeated=1,
                    defeatedMonsterIds={'M1'},bossUnitCount=0,bossDamageDealt=0,
                    bossHpRemaining=0,bossMaxHpTotal=0,
                    partyStates={{characterId='C1',hp=9,maxHp=10,hpBp=9000,
                        damageDealt=10,damageTaken=1,prevented=0,healing=0,protectionDone=0}},
                    partyDamageDealt=10,partyDamageTaken=1,partyPrevented=0,partyHealing=0,
                    partyProtectionDone=0,cues={{type='DAMAGE'}},droppedCues=3,degradedCues=0,
                    damageCueCount=1,damageEventCount=1,firstWindupTick=0,budgetOk=false,
                    effectCoverage=1}
        end""")
    else:
        run = lua.eval("""function(self,snapshots,encounter,seed)
            _HeadlessCombatLogic.StepMs=77
            _HeadlessCombatLogic.SimRuleVersion='after'
            _HeadlessCombatResultLogic.DroppedCueCount=3
            _HeadlessCombatActionLogic.CombatConstsScratch={basisPoints=10000,stepMs=77}
            return {schemaVersion=2,simRuleVersion='after',seed=seed,stepMs=77,
                    aiDecisionIntervalMs=100,aiDecisionIntervalTicks=2,aiDecisionCount=3,
                    stepSeconds=0.077,cueLimit=100,maxTicks=100,winner='PARTY',endTick=17,
                    rngDrawIndex=1,partyAlive=1,monsterAlive=0,monsterDefeated=1,
                    defeatedMonsterIds={'M1'},bossUnitCount=0,bossDamageDealt=0,
                    bossHpRemaining=0,bossMaxHpTotal=0,
                    partyStates={{characterId='C1',hp=9,maxHp=10,hpBp=9000,
                        damageDealt=10,damageTaken=1,prevented=0,healing=0,protectionDone=0}},
                    partyDamageDealt=10,partyDamageTaken=1,partyPrevented=0,partyHealing=0,
                    partyProtectionDone=0,cues={{type='DAMAGE'}},droppedCues=3,degradedCues=0,
                    damageCueCount=1,damageEventCount=1,firstWindupTick=0,budgetOk=false,
                    effectCoverage=1}
        end""")
    g._HeadlessCombatLogic.RunBattle = run
    return SimpleNamespace(lua=lua, h=harness), run


def request_context() -> dict:
    return {
        "root_seed": 41,
        "replica": 2,
        "domain": "battle_kernel",
        "logical_event": "expedition:0:battle",
        "draw_index": 0,
    }


def plain(case, value):
    g = case.lua.globals()
    return json.loads(str(g._HttpService.JSONEncode(g._HttpService, value)))


def authored_result(seed: int = 11, *, budget_ok: bool = False) -> dict:
    return {
        "schemaVersion": 2,
        "simRuleVersion": "placement-test-v1",
        "seed": seed,
        "stepMs": 50,
        "aiDecisionIntervalMs": 100,
        "aiDecisionIntervalTicks": 2,
        "aiDecisionCount": 3,
        "stepSeconds": 0.05,
        "cueLimit": 100,
        "maxTicks": 100,
        "winner": "PARTY",
        "endTick": 17,
        "rngDrawIndex": 1,
        "partyAlive": 1,
        "monsterAlive": 0,
        "monsterDefeated": 1,
        "defeatedMonsterIds": ["M1"],
        "bossUnitCount": 0,
        "bossDamageDealt": 0,
        "bossHpRemaining": 0,
        "bossMaxHpTotal": 0,
        "partyStates": [{
            "characterId": "C1",
            "hp": 9,
            "maxHp": 10,
            "hpBp": 9000,
            "damageDealt": 10,
            "damageTaken": 1,
            "prevented": 0,
            "healing": 0,
            "protectionDone": 0,
        }],
        "partyDamageDealt": 10,
        "partyDamageTaken": 1,
        "partyPrevented": 0,
        "partyHealing": 0,
        "partyProtectionDone": 0,
        "cues": [{"type": "DAMAGE"}],
        "droppedCues": 3,
        "degradedCues": 0,
        "damageCueCount": 1,
        "damageEventCount": 1,
        "firstWindupTick": 0,
        "budgetOk": budget_ok,
        "effectCoverage": 1,
    }


class BattleResultSchemaTests(unittest.TestCase):
    def test_actual_contract_accepts_budget_false_and_nonboss_missing_contribution(self) -> None:
        value = authored_result()
        validated = validate_authored_battle_result(value, expected_seed=11)
        self.assertIs(validated["budgetOk"], False)
        self.assertNotIn("bossContributionBp", validated)

    def test_missing_transition_fields_are_rejected(self) -> None:
        for field in ("partyStates", "budgetOk", "defeatedMonsterIds"):
            value = authored_result()
            value.pop(field)
            with self.assertRaises(KernelIntegrityError, msg=field):
                validate_authored_battle_result(value, expected_seed=11)

    def test_authored_empty_defeated_ids_object_is_only_valid_for_zero_defeats(self) -> None:
        empty = authored_result()
        empty["monsterDefeated"] = 0
        empty["defeatedMonsterIds"] = {}
        validate_authored_battle_result(empty, expected_seed=11)
        mismatch = authored_result()
        mismatch["defeatedMonsterIds"] = {}
        with self.assertRaises(KernelIntegrityError):
            validate_authored_battle_result(mismatch, expected_seed=11)
        object_payload = authored_result()
        object_payload["monsterDefeated"] = 0
        object_payload["defeatedMonsterIds"] = {"unexpected": "M1"}
        with self.assertRaises(KernelIntegrityError):
            validate_authored_battle_result(object_payload, expected_seed=11)

    def test_party_hp_and_identity_are_strict(self) -> None:
        mutations = (
            ("negative hp", -1, 10),
            ("hp above max", 11, 10),
            ("fractional hp", 9.5, 10),
            ("zero max hp", 0, 0),
        )
        for name, hp, max_hp in mutations:
            value = authored_result()
            value["partyStates"][0]["hp"] = hp
            value["partyStates"][0]["maxHp"] = max_hp
            with self.assertRaises(KernelIntegrityError, msg=name):
                validate_authored_battle_result(value, expected_seed=11)
        duplicate = authored_result()
        duplicate["partyStates"].append(dict(duplicate["partyStates"][0]))
        duplicate["partyAlive"] = 2
        for key in ("partyDamageDealt", "partyDamageTaken", "partyPrevented", "partyHealing",
                    "partyProtectionDone"):
            duplicate[key] *= 2
        with self.assertRaises(KernelIntegrityError):
            validate_authored_battle_result(duplicate, expected_seed=11)

    def test_seed_budget_type_and_boss_contribution_contract(self) -> None:
        wrong_seed = authored_result()
        with self.assertRaises(KernelIntegrityError):
            validate_authored_battle_result(wrong_seed, expected_seed=12)
        wrong_budget = authored_result()
        wrong_budget["budgetOk"] = 0
        with self.assertRaises(KernelIntegrityError):
            validate_authored_battle_result(wrong_budget, expected_seed=11)
        boss = authored_result()
        boss["bossUnitCount"] = 1
        boss["bossDamageDealt"] = 7
        boss["bossHpRemaining"] = 3
        boss["bossMaxHpTotal"] = 10
        with self.assertRaises(KernelIntegrityError):
            validate_authored_battle_result(boss, expected_seed=11)
        boss["bossContributionBp"] = 7000
        validate_authored_battle_result(boss, expected_seed=11)

    def test_live_resolution_validation_rejects_partial_result(self) -> None:
        case, _ = make_case()
        poststate = capture_poststate(case)
        resolution = {
            "result": {"schemaVersion": 2, "seed": 11},
            "outcome_method": "EXACT_CACHE",
            "evidence_level": "EXACT_HOST",
            "kernel_bank_id": "bank",
            "model_version": "model",
            "selected_source_seed": 11,
            "poststate": poststate,
        }
        with self.assertRaises(KernelIntegrityError):
            validate_resolution(resolution, requested_seed=11)


class BattlePoststateTests(unittest.TestCase):
    def test_capture_restore_is_complete_and_detached(self) -> None:
        case, _ = make_case()
        g = case.lua.globals()
        g._HeadlessCombatLogic.StepMs = 55
        g._HeadlessCombatActionLogic.CombatConstsScratch = case.lua.table_from({"basisPoints": 10000})
        captured = capture_poststate(case)
        g._HeadlessCombatLogic.StepMs = 999
        g._HeadlessCombatActionLogic.CombatConstsScratch.basisPoints = 1
        restore_poststate(case, captured)
        self.assertEqual(int(g._HeadlessCombatLogic.StepMs), 55)
        self.assertEqual(int(g._HeadlessCombatActionLogic.CombatConstsScratch.basisPoints), 10000)
        g._CombatSpatialCatalogLogic.Rules.marker = 999
        with self.assertRaises(RuntimeError):
            restore_poststate(case, captured)

    def test_v1_singleton_schema_rejects_boolean_version(self) -> None:
        case, _ = make_case()
        state = {
            "schema_version": True,
            "objects": {},
        }
        from tools.msw.balance.battle_oracle import apply_singleton_state
        with self.assertRaises(RuntimeError):
            apply_singleton_state(case, state)

    def test_restore_rejects_external_rng_side_effect_evidence(self) -> None:
        case, _ = make_case()
        captured = capture_poststate(case, external_rng_draws=1)
        with self.assertRaises(RuntimeError):
            restore_poststate(case, captured)

    def test_rng_monitor_counts_without_changing_native_draw(self) -> None:
        case, _ = make_case()
        oracle = create_harness().lua
        case.lua.eval("math.randomseed")(73, 0)
        oracle.eval("math.randomseed")(73, 0)
        with monitor_external_rng(case) as monitor:
            actual = case.lua.eval("math.random")(1, 10000)
        expected = oracle.eval("math.random")(1, 10000)
        self.assertEqual(actual, expected)
        self.assertEqual(monitor.draws, 1)
        self.assertEqual(monitor.reseeds, 0)


class BattleProviderInstallTests(unittest.TestCase):
    def test_natural_source_then_exact_cache_replays_result_and_poststate(self) -> None:
        case, original = make_case()
        collector = BattleProvider(
            source_fingerprint="snapshot-A", allow_empirical_kernel=False,
            capture_purpose="PRECOMPUTE_NATURAL", collection_only=True)
        install = collector.install(case, request_context())
        logic = case.lua.globals()._HeadlessCombatLogic
        snapshots = case.lua.table_from([{"characterId": "C1", "hp": 10, "maxHp": 10}], recursive=True)
        encounter = case.lua.table_from({"kind": "NORMAL", "monsters": [{"id": "M1", "hp": 10}]}, recursive=True)

        first = plain(case, logic.RunBattle(logic, snapshots, encounter, 11))
        self.assertEqual(first["winner"], "PARTY")
        self.assertEqual(install.records[-1]["outcome_method"], "EXACT_SOURCE")
        self.assertEqual(collector.statistics()["exact_entries"], 0)
        self.assertEqual(collector.statistics()["observed_builder"]["exact_entries"], 1)
        install.restore()

        frozen = BattleKernelBank.from_payload(collector.observed_builder.to_payload())
        provider = BattleProvider(
            source_fingerprint="snapshot-A", bank=frozen, bank_id="test-bank",
            allow_empirical_kernel=False)
        replay_install = provider.install(case, request_context())

        logic.StepMs = 999
        logic.SimRuleVersion = "corrupted-before-cache"
        second = plain(case, logic.RunBattle(logic, snapshots, encounter, 11))
        self.assertEqual(second, first)
        self.assertEqual(replay_install.records[-1]["outcome_method"], "EXACT_CACHE")
        self.assertEqual(int(logic.StepMs), 77)
        self.assertEqual(str(logic.SimRuleVersion), "after")
        self.assertEqual(provider.statistics()["exact_entries"], 1)
        replay_install.restore()
        source_after_restore = plain(case, logic.RunBattle(logic, snapshots, encounter, 11))
        self.assertEqual(source_after_restore["winner"], "PARTY")

    def test_partial_frozen_hit_falls_back_to_authored_source(self) -> None:
        case, _ = make_case()
        snapshots_py = [{"characterId": "C1", "hp": 10, "maxHp": 10}]
        encounter_py = {"kind": "NORMAL", "monsters": [{"id": "M1", "hp": 10}]}
        context = dict(request_context())
        context["source_fingerprint"] = "snapshot-A"
        request = {
            "snapshots": snapshots_py,
            "encounter": encounter_py,
            "seed": 11,
            "context": context,
        }
        malformed_bank = BattleKernelBank("snapshot-A")
        malformed_bank.observe(
            request,
            {"schemaVersion": 2, "seed": 11, "winner": "PARTY"},
            side_effects=capture_poststate(case),
        )
        provider = BattleProvider(
            source_fingerprint="snapshot-A",
            bank=malformed_bank,
            bank_id="malformed-bank",
            allow_empirical_kernel=False,
        )
        install = provider.install(case, request_context())
        logic = case.lua.globals()._HeadlessCombatLogic
        snapshots = case.lua.table_from(snapshots_py, recursive=True)
        encounter = case.lua.table_from(encounter_py, recursive=True)
        actual = plain(case, logic.RunBattle(logic, snapshots, encounter, 11))
        self.assertEqual(actual["winner"], "PARTY")
        self.assertIn("partyStates", actual)
        self.assertEqual(install.records[-1]["outcome_method"], "EXACT_SOURCE")
        self.assertEqual(install.records[-1]["capture_status"], "REUSABLE_SOURCE_CAPTURE")
        install.restore()

    def test_external_rng_observation_is_never_reused(self) -> None:
        case, _ = make_case(external_rng=True)
        collector = BattleProvider(
            source_fingerprint="snapshot-A", allow_empirical_kernel=False,
            capture_purpose="PRECOMPUTE_NATURAL", collection_only=True)
        collect_install = collector.install(case, request_context())
        logic = case.lua.globals()._HeadlessCombatLogic
        snapshots = case.lua.table_from([{"characterId": "C1", "hp": 10}], recursive=True)
        encounter = case.lua.table_from({"kind": "NORMAL", "monsters": [{"id": "M1"}]}, recursive=True)
        logic.RunBattle(logic, snapshots, encounter, 11)
        collect_install.restore()
        frozen = BattleKernelBank.from_payload(collector.observed_builder.to_payload())
        provider = BattleProvider(source_fingerprint="snapshot-A", bank=frozen, bank_id="test-bank",
                                  allow_empirical_kernel=False)
        install = provider.install(case, request_context())
        logic.RunBattle(logic, snapshots, encounter, 11)
        self.assertEqual([row["outcome_method"] for row in install.records], ["EXACT_SOURCE"])
        install.restore()

    def test_runtime_observations_never_warm_the_resolution_bank(self) -> None:
        case, _ = make_case()
        provider = BattleProvider(source_fingerprint="snapshot-A", allow_empirical_kernel=False)
        install = provider.install(case, request_context())
        logic = case.lua.globals()._HeadlessCombatLogic
        snapshots = case.lua.table_from([{"characterId": "C1", "hp": 10}], recursive=True)
        encounter = case.lua.table_from({"kind": "NORMAL", "monsters": [{"id": "M1"}]}, recursive=True)
        logic.RunBattle(logic, snapshots, encounter, 11)
        logic.RunBattle(logic, snapshots, encounter, 11)
        self.assertEqual([row["outcome_method"] for row in install.records], ["EXACT_SOURCE", "EXACT_SOURCE"])
        self.assertEqual(provider.statistics()["exact_entries"], 0)
        self.assertEqual(provider.statistics()["observed_builder"]["exact_entries"], 1)
        with self.assertRaises(RuntimeError):
            provider.freeze_observations(Path("unused"))
        install.restore()

    def test_observation_cap_drops_capture_without_blocking_source_battle(self) -> None:
        case, _ = make_case()
        provider = BattleProvider(
            source_fingerprint="snapshot-A",
            allow_empirical_kernel=False,
            max_observed_entries=1,
            max_observed_bytes=1024 * 1024,
        )
        install = provider.install(case, request_context())
        logic = case.lua.globals()._HeadlessCombatLogic
        snapshots = case.lua.table_from([{"characterId": "C1", "hp": 10}], recursive=True)
        encounter = case.lua.table_from({"kind": "NORMAL", "monsters": [{"id": "M1"}]}, recursive=True)
        first = plain(case, logic.RunBattle(logic, snapshots, encounter, 11))
        second = plain(case, logic.RunBattle(logic, snapshots, encounter, 12))
        self.assertEqual(first["winner"], "PARTY")
        self.assertEqual(second["winner"], "PARTY")
        stats = provider.statistics()
        self.assertEqual(stats["observed_builder"]["exact_entries"], 1)
        self.assertEqual(stats["capture_dropped_count"], 1)
        self.assertEqual(stats["capture_error_count"], 0)
        install.restore()


if __name__ == "__main__":
    unittest.main()
