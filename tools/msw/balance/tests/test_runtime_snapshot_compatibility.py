from __future__ import annotations

import copy
import json
import unittest
from pathlib import Path

from tools.msw.balance.runtime_adapter import ACCOUNT_DOMAINS, RuntimeAdapter


BALANCE_ROOT = Path(__file__).resolve().parents[1]
OLD_SNAPSHOT = BALANCE_ROOT / "runs" / "baseline_inputs"
CURRENT_SNAPSHOT = BALANCE_ROOT / "runs" / "current_snapshot_20260922_01"
START_UTC_MS = 1789830000000
LOGIN_MS = 32_400_000
CURRENT_ONLY_CLASSES = (
    "MonsterSkillCatalogLogic",
    "LiveOpsJournalStorageLogic",
    "OperatorOperationReceiptLogic",
    "MonsterSkillCombatLogic",
    "LiveOpsAnalyticsLogic",
)


class RuntimeSnapshotCompatibilityRegressionTests(unittest.TestCase):
    def _adapter(self, snapshot: Path) -> RuntimeAdapter:
        return RuntimeAdapter(snapshot, {
            "start_utc_ms": START_UTC_MS,
            "runtime": {"max_commands": 192},
        })

    def _assert_ready_committed_corpus(self, adapter: RuntimeAdapter, handle: object) -> None:
        state = adapter._handle_state(handle)
        expected = set(ACCOUNT_DOMAINS)
        self.assertEqual(set(state.logical), expected)
        self.assertEqual(set(state.stored), expected)
        self.assertTrue(expected.issubset(state.records))
        bucket = state.stores["USER:" + state.profile_code]
        for domain in ACCOUNT_DOMAINS:
            json.loads(state.logical[domain])
            self.assertEqual(state.records[domain], state.stored[domain], domain)
            self.assertEqual(bucket[domain], state.stored[domain], domain)

    def test_old_baseline_bootstrap_still_produces_ready_committed_account(self) -> None:
        adapter = self._adapter(OLD_SNAPSHOT)
        handle = adapter.create_account(11, {"segment": "F2P"})
        self._assert_ready_committed_corpus(adapter, handle)

    def test_current_snapshot_bootstrap_produces_ready_committed_account(self) -> None:
        adapter = self._adapter(CURRENT_SNAPSHOT)
        handle = adapter.create_account(11, {"segment": "F2P"})
        self._assert_ready_committed_corpus(adapter, handle)

    def test_current_seed11_low_forest_monster_hunt_actual_expedition_succeeds(self) -> None:
        adapter = self._adapter(CURRENT_SNAPSHOT)
        handle = adapter.create_account(11, {
            "id": "free",
            "initial_crystals": 0,
            "monthly_pass": False,
        })
        login = adapter.call_action(handle, "LOGIN", {}, LOGIN_MS)
        self.assertTrue(login["supported"], login)
        self.assertTrue(login["ok"], login)

        result = adapter.execute_expedition(
            handle, "DUN_LOW_FOREST", "MONSTER_HUNT", LOGIN_MS)
        self.assertEqual(result["status"], "OK", result)
        self.assertTrue(result["supported"], result)
        self.assertTrue(result["ok"], result)
        self.assertTrue(result["completed"], result)
        self.assertTrue(result["authoritative"], result)
        self.assertEqual(result["dungeonId"], "DUN_LOW_FOREST")
        self.assertEqual(result["policy"], "MONSTER_HUNT")
        self.assertEqual(result["expeditionIndex"], 1)
        self.assertTrue(result["sourceAssertions"]["preDispatchAllDomainsExact"])
        self.assertTrue(all(result["sourceAssertions"]["frozenInputDomainsExact"].values()))
        self.assertTrue(result["sourceAssertions"]["actualAuthoredSchedulerExecuted"])
        self.assertTrue(result["sourceAssertions"]["actualSettlementExecuted"])
        self.assertFalse(result["sourceAssertions"]["syntheticOutcomeGenerated"])
        self._assert_ready_committed_corpus(adapter, handle)

    def test_old_snapshot_does_not_stub_classes_absent_from_its_manifest(self) -> None:
        adapter = self._adapter(OLD_SNAPSHOT)
        handle = adapter.create_account(11, {"segment": "F2P"})
        state = adapter._handle_state(handle)
        snapshot_names = {
            Path(relative).name for relative in adapter.snapshot.manifest.get("files", {})
        }
        globals_ = state.last_case.lua.globals()
        for name in CURRENT_ONLY_CLASSES:
            self.assertNotIn(name + ".mlua", snapshot_names, name)
            self.assertIsNone(globals_["_" + name], name)

    def test_authored_compatibility_context_restores_all_hook_identities(self) -> None:
        adapter = self._adapter(CURRENT_SNAPSHOT)
        dispatch_cls = adapter._authored.full_flow.dispatch_fixture.AutoStartSchemaRetryRegression
        live_cls = adapter._authored.cycle_probe.live_fixture.LiveAutoCheckpointRegression
        dispatch_ports = adapter._dispatch_ports

        def hooks() -> tuple[object, object, object, object]:
            return (
                dispatch_cls.setUp,
                live_cls.setUp,
                adapter._authored.cycle_probe.prepare_cycle,
                dispatch_ports.install_dispatch_ports,
            )

        originals = hooks()
        with adapter._authored_case_compatibility_patch():
            patched = hooks()
            for original, current in zip(originals, patched):
                self.assertIsNot(current, original)
        for original, current in zip(originals, hooks()):
            self.assertIs(current, original)

        with self.assertRaisesRegex(RuntimeError, "forced compatibility scope failure"):
            with adapter._authored_case_compatibility_patch():
                patched = hooks()
                for original, current in zip(originals, patched):
                    self.assertIsNot(current, original)
                raise RuntimeError("forced compatibility scope failure")
        for original, current in zip(originals, hooks()):
            self.assertIs(current, original)

    def test_tagged_storage_compatibility_preserves_actual_dispatch_committed_corpus(self) -> None:
        adapter = self._adapter(CURRENT_SNAPSHOT)
        handle = adapter.create_account(11, {"segment": "F2P"})
        state = adapter._handle_state(handle)

        with (adapter._modules.scope(), adapter._native_random_scope(state),
              adapter._authored_case_compatibility_patch()):
            codec = adapter._authored.full_flow.CodecMeter()
            with adapter._dispatch_dungeon_override("DUN_LOW_FOREST"):
                dispatch = adapter._authored._measure_connected_dispatch(
                    codec,
                    state.logical["GameplayFactOutbox"],
                    "MONSTER_HUNT",
                    pre_dispatch_account={
                        "logical": dict(state.logical),
                        "stored": dict(state.stored),
                    },
                    engine_context=state.engine_context,
                    request_action_id="compat-storage-regression",
                    pre_dispatch_records=dict(state.records),
                    initial_stores=copy.deepcopy(state.stores),
                )

            self.assertTrue(dispatch["preDispatchAccountBridge"]["preDispatchAllDomainsExact"])
            port_context = dispatch["_dispatchPortContext"]
            case = port_context["case"]
            committed = dict(dispatch["_checkpointRecords"])
            before = adapter._dispatch_ports.export_dispatch_stores(port_context)
            before_bucket = before["USER:" + state.profile_code]
            self.assertEqual(before_bucket, committed)

            case.lua.execute(r'''
                local storage=assert(_DataStorageService:GetUserDataStorage(owner.PlayerComponent.ProfileCode))
                assert(DataStorageKeyInfo~=nil, 'DataStorageKeyInfo missing')
                assert(storage.TransactSetByInfoAndWait~=nil, 'TransactSetByInfoAndWait missing')
                local info=DataStorageKeyInfo('balance-compat-regression','v1','compat-tag')
                local tagged={}
                tagged[info]='{"compat":true}'
                local code,saved=storage:TransactSetByInfoAndWait(tagged)
                balanceCompatResult={
                    code=code,
                    count=#(saved or {}),
                    key=saved and saved[1] and saved[1].Key or '',
                    version=saved and saved[1] and saved[1].Version or '',
                    tag=saved and saved[1] and saved[1].Tag or '',
                }
            ''')
            compat = case.lua.globals().balanceCompatResult
            self.assertEqual(int(compat.code), 0)
            self.assertEqual(int(compat.count), 1)
            self.assertEqual(str(compat.key), "balance-compat-regression")
            self.assertEqual(str(compat.version), "v1")
            self.assertEqual(str(compat.tag), "compat-tag")

            after = adapter._dispatch_ports.export_dispatch_stores(port_context)
            after_bucket = after["USER:" + state.profile_code]
            self.assertEqual(after_bucket["balance-compat-regression"], '{"compat":true}')
            for key, raw in committed.items():
                self.assertEqual(after_bucket[key], raw, key)
            self.assertTrue(set(ACCOUNT_DOMAINS).issubset(after_bucket))


if __name__ == "__main__":
    unittest.main()
