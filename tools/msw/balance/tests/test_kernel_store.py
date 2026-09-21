from __future__ import annotations

import copy
import json
import tempfile
import unittest
from pathlib import Path

from tools.msw.balance.battle_kernel import (
    BattleKernelBank,
    KernelInputError,
    KernelIntegrityError,
    cell_key,
    exact_key,
)
from tools.msw.balance.fidelity_validation import FidelityPolicy, validate_cell
from tools.msw.balance.kernel_store import KernelStore


def request(seed: int, *, context: dict | None = None) -> dict:
    return {
        "snapshots": [{
            "characterId": "CHAR-1",
            "hp": 731,
            "maxHp": 1000,
            "equipment": {"weapon": {"instanceId": "ITEM-9", "level": 4}},
            "skillSlotMetadata": {"slot1": {"skillId": "SKILL-X", "masteryLevel": 8}},
        }],
        "encounter": {
            "kind": "BOSS",
            "monsters": [{"id": "BOSS-1", "hp": 9200, "maxHp": 10000}],
            "persistentBossHp": 9200,
        },
        "seed": seed,
        "context": context or {},
    }


def result(seed: int, winner: str = "PARTY", end_tick: int = 80) -> dict:
    party_won = winner == "PARTY"
    return {
        "schemaVersion": 2,
        "seed": seed,
        "winner": winner,
        "endTick": end_tick,
        "rngDrawIndex": 14,
        "partyAlive": 1 if party_won else 0,
        "monsterAlive": 0 if party_won else 1,
        "monsterDefeated": 1 if party_won else 0,
        "defeatedMonsterIds": ["BOSS-1"] if party_won else [],
        "partyStates": [{"characterId": "CHAR-1", "hp": 503 if party_won else 0, "maxHp": 1000}],
        "partyDamageDealt": 9200 if party_won else 1200,
        "partyDamageTaken": 497 if party_won else 1000,
        "bossUnitCount": 1,
        "bossDamageDealt": 9200 if party_won else 1200,
        "bossHpRemaining": 0 if party_won else 8000,
        "bossMaxHpTotal": 10000,
        "bossContributionBp": 9200 if party_won else 1200,
    }


def poststate(*, draws: int = 0, reseeds: int = 0) -> dict:
    return {
        "schema_version": 1,
        "singleton_state": {"_HeadlessCombatLogic": {"StepMs": 50}},
        "external_rng_draws": draws,
        "external_rng_reseeds": reseeds,
    }


class BattleKernelKeyTests(unittest.TestCase):
    def test_exact_key_keeps_every_meaningful_input_and_seed(self) -> None:
        base = request(11)
        base_key = exact_key(base, source_fingerprint="snapshot-A")
        mutations = []
        for path, value in [
            (("snapshots", 0, "characterId"), "CHAR-2"),
            (("snapshots", 0, "hp"), 730),
            (("snapshots", 0, "equipment", "weapon", "instanceId"), "ITEM-10"),
            (("snapshots", 0, "skillSlotMetadata", "slot1", "masteryLevel"), 9),
            (("encounter", "persistentBossHp"), 9100),
            (("seed",), 12),
        ]:
            changed = copy.deepcopy(base)
            parent = changed
            for token in path[:-1]:
                parent = parent[token]
            parent[path[-1]] = value
            mutations.append(exact_key(changed, source_fingerprint="snapshot-A"))
        self.assertTrue(all(value != base_key for value in mutations))
        self.assertEqual(len(set(mutations)), len(mutations))

    def test_cell_key_excludes_seed_only(self) -> None:
        first, second = request(11), request(99)
        self.assertNotEqual(exact_key(first, source_fingerprint="snapshot-A"),
                            exact_key(second, source_fingerprint="snapshot-A"))
        self.assertEqual(cell_key(first, source_fingerprint="snapshot-A"),
                         cell_key(second, source_fingerprint="snapshot-A"))
        second["snapshots"][0]["hp"] -= 1
        self.assertNotEqual(cell_key(first, source_fingerprint="snapshot-A"),
                            cell_key(second, source_fingerprint="snapshot-A"))

    def test_conflicting_source_fingerprint_is_rejected(self) -> None:
        value = request(11)
        value["source_fingerprint"] = "snapshot-B"
        with self.assertRaises(KernelInputError):
            exact_key(value, source_fingerprint="snapshot-A")


class BattleKernelObservationTests(unittest.TestCase):
    def test_deep_copy_exact_reuse_and_external_rng_fail_closed(self) -> None:
        bank = BattleKernelBank("snapshot-A")
        req = request(11)
        out = result(11)
        state = poststate()
        bank.observe(req, out, side_effects=state)
        out["partyStates"][0]["hp"] = 1
        state["singleton_state"]["_HeadlessCombatLogic"]["StepMs"] = 999
        hit = bank.resolve_exact(request(11))
        self.assertIsNotNone(hit)
        self.assertEqual(hit["result"]["partyStates"][0]["hp"], 503)
        self.assertEqual(hit["poststate"]["singleton_state"]["_HeadlessCombatLogic"]["StepMs"], 50)

        blocked = BattleKernelBank("snapshot-A")
        blocked.observe(request(11), result(11), side_effects=poststate(draws=1))
        self.assertIsNone(blocked.resolve_exact(request(11)))

        malformed = BattleKernelBank("snapshot-A")
        malformed.observe(request(11), result(11), side_effects={
            "schema_version": True,
            "singleton_state": {"x": 1},
            "external_rng_draws": 0,
            "external_rng_reseeds": 0,
        })
        self.assertIsNone(malformed.resolve_exact(request(11)))

    def test_same_seed_different_source_result_is_contamination(self) -> None:
        bank = BattleKernelBank("snapshot-A")
        bank.observe(request(11), result(11), side_effects=poststate())
        with self.assertRaises(KernelIntegrityError):
            bank.observe(request(11), result(11, winner="MONSTER"), side_effects=poststate())

    def test_empirical_draw_returns_one_whole_observation_and_counts_reuse_separately(self) -> None:
        bank = BattleKernelBank("snapshot-A")
        bank.observe(request(11), result(11, end_tick=71), side_effects=poststate())
        bank.observe(request(22), result(22, winner="MONSTER", end_tick=93), side_effects=poststate())
        context = {
            "root_seed": 900,
            "replica": 3,
            "domain": "battle-kernel",
            "logical_event": "run:8/node:4",
            "draw_index": 0,
        }
        draw_request = request(777, context=context)
        first = bank.resolve_empirical(draw_request)
        self.assertEqual(first["evidence_level"], "PREVIEW")
        self.assertIn(first["selected_source_seed"], {11, 22})
        self.assertEqual(first["result"]["seed"], first["selected_source_seed"])
        self.assertNotEqual(first["result"]["seed"], first["requested_seed"])
        observed_pairs = {("PARTY", 71, 11), ("MONSTER", 93, 22)}
        self.assertIn((first["result"]["winner"], first["result"]["endTick"],
                       first["result"]["seed"]), observed_pairs)
        second = bank.resolve_empirical(draw_request)
        self.assertEqual(second["selected_source_seed"], first["selected_source_seed"])
        self.assertEqual(second["independent_source_seed_count"], 2)
        self.assertEqual(second["source_observation_count"], 2)
        self.assertEqual(second["extraction_draw_count"], 2)

    def test_validated_requires_held_out_source_evidence(self) -> None:
        bank = BattleKernelBank("snapshot-A")
        for seed in (1, 2, 3, 4):
            bank.observe(request(seed), result(seed, end_tick=80 + seed), side_effects=poststate())
        key = cell_key(request(1), source_fingerprint="snapshot-A")
        training = [{"seed": seed, "result": result(seed, end_tick=80 + seed)} for seed in (1, 2, 3, 4)]
        held_out = [{"seed": seed, "result": result(seed, end_tick=80 + (seed - 10))}
                    for seed in (11, 12, 13, 14)]
        insufficient = validate_cell(key, training, held_out, policy=FidelityPolicy())
        self.assertEqual(insufficient["status"], "INSUFFICIENT_OR_FAILED")
        self.assertIn("VALIDATION_TOLERANCE_NOT_CONFIGURED", insufficient["reasons"])
        with self.assertRaises(KernelInputError):
            bank.mark_validation(key, insufficient)

        report = validate_cell(
            key, training, held_out,
            policy=FidelityPolicy(max_winner_tv_distance=0.2, max_numeric_ecdf_distance=0.2),
        )
        self.assertEqual(report["status"], "INSUFFICIENT_OR_FAILED", report)
        self.assertIn("JOINT_OUTCOME_CONFIDENCE_EXCEEDS_TOLERANCE", report["reasons"])
        self.assertIn("NUMERIC_CONFIDENCE_EXCEEDS_TOLERANCE", report["reasons"])
        with self.assertRaises(KernelInputError):
            bank.mark_validation(key, report)

    def test_large_synthetic_held_out_stays_preview_without_exhaustive_joint_support(self) -> None:
        bank = BattleKernelBank("snapshot-A")
        training = []
        held_out = []
        for seed in range(1, 501):
            observed = result(seed, end_tick=80)
            bank.observe(request(seed), observed, side_effects=poststate())
            training.append({"seed": seed, "result": observed})
        for seed in range(1001, 1501):
            held_out.append({"seed": seed, "result": result(seed, end_tick=80)})
        key = cell_key(request(1), source_fingerprint="snapshot-A")
        report = validate_cell(
            key,
            training,
            held_out,
            policy=FidelityPolicy(
                min_training_seeds=100,
                min_validation_seeds=100,
                max_winner_tv_distance=0.2,
                max_numeric_ecdf_distance=0.2,
                confidence_alpha=0.01,
            ),
        )
        self.assertEqual(report["status"], "INSUFFICIENT_OR_FAILED", report)
        self.assertIn("UNSEEN_JOINT_SUPPORT_NOT_BOUNDED", report["reasons"])
        self.assertEqual(report["joint_outcome"]["confidence_upper_bound"], 1.0)
        self.assertEqual(report["joint_outcome"]["confidence_status"], "UNSEEN_SUPPORT_NOT_BOUNDED")
        self.assertTrue(all(
            report["numeric"][field]["confidence_upper_bound"] <= 0.2
            for field in report["required_numeric_fields"]
        ))
        with self.assertRaises(KernelInputError):
            bank.mark_validation(key, report)
        model_request = request(9999, context={
            "root_seed": 4, "replica": 0, "domain": "battle", "logical_event": "e", "draw_index": 0})
        resolved = bank.resolve_empirical(model_request)
        self.assertEqual(resolved["evidence_level"], "PREVIEW")
        self.assertIsNone(resolved["validation_id"])


class KernelStoreTests(unittest.TestCase):
    def test_content_addressed_freeze_load_and_tamper_rejection(self) -> None:
        bank = BattleKernelBank("snapshot-A")
        bank.observe(request(11), result(11), side_effects=poststate())
        with tempfile.TemporaryDirectory() as temporary:
            path = KernelStore.freeze(bank, temporary)
            loaded, bank_id = KernelStore.load(path, expected_source_fingerprint="snapshot-A")
            self.assertTrue(path.name.endswith(bank_id + ".json"))
            self.assertEqual(loaded.to_payload(), bank.to_payload())

            envelope = json.loads(path.read_text(encoding="utf-8"))
            envelope["payload"]["exact_entries"][next(iter(envelope["payload"]["exact_entries"]))]["result"]["endTick"] += 1
            path.write_text(json.dumps(envelope), encoding="utf-8")
            with self.assertRaises(KernelInputError):
                KernelStore.load(path)

    def test_payload_cross_links_are_verified(self) -> None:
        bank = BattleKernelBank("snapshot-A")
        bank.observe(request(11), result(11), side_effects=poststate())
        payload = bank.to_payload()
        cell = next(iter(payload["cells"].values()))
        sample_ref = next(iter(cell["samples"].values()))
        sample = payload["exact_entries"][sample_ref]
        sample["result"]["winner"] = "MONSTER"
        with self.assertRaises(KernelIntegrityError):
            BattleKernelBank.from_payload(payload)

    def test_loader_rejects_bool_schema_duplicate_keys_nan_and_size_limit(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for name, raw in (
                ("bool.json", '{"schema_version":true,"bank_id":"x","payload":{}}'),
                ("duplicate.json", '{"schema_version":1,"schema_version":1,"bank_id":"x","payload":{}}'),
                ("nan.json", '{"schema_version":1,"bank_id":"x","payload":{"x":NaN}}'),
            ):
                path = root / name
                path.write_text(raw, encoding="utf-8")
                with self.assertRaises(KernelInputError, msg=name):
                    KernelStore.load(path)

            bank = BattleKernelBank("snapshot-A")
            bank.observe(request(11), result(11), side_effects=poststate())
            path = KernelStore.freeze(bank, root)
            with self.assertRaises(KernelInputError):
                KernelStore.load(path, max_bytes=32)


if __name__ == "__main__":
    unittest.main()
