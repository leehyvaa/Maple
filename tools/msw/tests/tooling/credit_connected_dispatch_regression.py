"""Regression for actual connected dispatch SharedEndgame/Rival native-shaped ports."""
from __future__ import annotations

import json
import sys
import unittest
import uuid
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
for relative in ("tools/msw/probes", "tools/msw"):
    sys.path.insert(0, str(ROOT / relative))

import credit_authored_exploration_flow_probe as authored
import credit_connected_bootstrap_probe as bootstrap
import credit_connected_dispatch_ports as ports
import credit_full_flow_probe as full_flow


class CreditConnectedDispatchRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine_context = {
            "utcMs": 62135596800000 + 1789876800000,
            "elapsedSeconds": 100,
            "guidNamespace": str(uuid.UUID("e0a21666-90d8-42d2-ab42-82329828857c")),
            "guidCounter": 0,
        }
        cls.bootstrap = bootstrap.run_dispatch_handoff_scenario(engine_context=cls.engine_context)
        codec = full_flow.CodecMeter()
        cls.dispatch = authored._measure_connected_dispatch(
            codec, cls.bootstrap["_logical"]["GameplayFactOutbox"], "BOSS",
            pre_dispatch_account=cls.bootstrap["_preDispatchAccount"],
            engine_context=cls.engine_context,
            request_action_id="dispatch-port-regression",
            pre_dispatch_records=cls.bootstrap["_stored"],
            initial_stores=cls.bootstrap["_stores"],
            ephemeral_writer=authored._default_ephemeral_writer_input(),
        )
        cls.port_context = cls.dispatch.get("_dispatchPortContext")
        if cls.port_context is None:
            raise AssertionError("authored dispatch did not return its connected port context")
        cls.summary = ports.summarize_dispatch_ports(cls.port_context)
        cls.stores = ports.export_dispatch_stores(cls.port_context)

    def test_actual_user_archive_set_replaces_reconstructed_cost_once(self):
        dispatch = self.dispatch
        self.assertEqual(1, self.summary["actualArchiveSetCalls"])
        self.assertTrue(self.summary["replacesReconstructedArchiveCost"])
        self.assertTrue(self.summary["groups"]["Set"]["executed"])
        archive = dispatch["storage"]["dispatchArchive"]
        self.assertEqual(dispatch["_dispatchArchive"],
                         ports.user_record(self.port_context, archive["key"]))
        actual_archive_credits = max(1, (len(dispatch["_dispatchArchive"].encode("utf-8")) + 3999) // 4000)
        self.assertFalse(dispatch["storage"]["reconstructedSharedStorage"]["executed"])
        self.assertEqual(0, dispatch["storage"]["reconstructedSharedStorage"]["Set"])
        self.assertGreaterEqual(dispatch["storage"]["connectedSharedStorage"]["groups"]["Set"]["credits"],
                                actual_archive_credits)
        # Authored integration replaces the old reconstructed archive placeholder
        # with all actual SharedEndgame Set work exactly once.
        self.assertEqual(dispatch["cost"]["Set"],
                         dispatch["storage"]["nativeHostPort"]["totals"]["Set"]
                         + dispatch["storage"]["connectedSharedStorage"]["groups"]["Set"]["credits"])

    def test_empty_shared_world_executes_actual_query_npc_fallback_and_public_publish(self):
        frozen = json.loads(self.dispatch["_dispatchArchive"])
        summary = frozen["rivalMatchSummary"]
        self.assertEqual(0, summary["userCount"])
        self.assertGreater(summary["generatedCount"], 0)
        self.assertTrue(self.summary["groups"]["ListSorted"]["executed"])
        self.assertGreaterEqual(self.summary["groups"]["ListSorted"]["calls"], 1)
        global_namespaces = [name for name in self.stores if name.startswith("GLOBAL:DungeonExplorersPublicSnapshots")]
        sortable_namespaces = [name for name in self.stores if name.startswith("SORTABLE:DungeonExplorersPublicSnapshots:PowerIndex")]
        self.assertEqual(1, len(global_namespaces))
        self.assertEqual(1, len(sortable_namespaces))
        self.assertEqual(1, len(self.stores[global_namespaces[0]]))
        self.assertEqual(1, len(self.stores[sortable_namespaces[0]]))
        published = json.loads(next(iter(self.stores[global_namespaces[0]].values())))
        self.assertGreater(published["expiresAtUtcMs"], published["createdAtUtcMs"])
        self.assertEqual(self.summary["groups"]["ListSorted"]["credits"],
                         self.dispatch["independentAdditionalCosts"]["ListSorted"])

    def test_groups_report_execution_separately_without_fake_zero_success(self):
        groups = self.summary["groups"]
        self.assertFalse(groups["Get"]["executed"])
        self.assertEqual(0, groups["Get"]["calls"])
        self.assertEqual(0, groups["Get"]["credits"])
        self.assertTrue(groups["Set"]["executed"])
        self.assertGreater(groups["Set"]["credits"], 0)
        self.assertTrue(groups["ListSorted"]["executed"])
        self.assertGreater(groups["ListSorted"]["credits"], 0)
        self.assertFalse(groups["Delete"]["executed"])
        self.assertEqual(0, groups["Delete"]["calls"])
        self.assertEqual(0, groups["Delete"]["credits"])

    def test_post_publish_actual_query_reads_body_with_per_key_get_cost(self):
        global_rows = [records for namespace, records in self.stores.items()
                       if namespace.startswith("GLOBAL:DungeonExplorersPublicSnapshots")]
        self.assertEqual(1, len(global_rows))
        self.assertEqual(1, len(global_rows[0]))
        published = json.loads(next(iter(global_rows[0].values())))
        g = self.port_context["case"].lua.globals()
        before = ports.summarize_dispatch_ports(self.port_context)
        result = g._SharedEndgameStorageLogic.QuerySnapshots(
            g._SharedEndgameStorageLogic, int(g.DateTime.UtcNow.Elapsed), "", 20, int(published["power"]))
        self.assertTrue(result.ok)
        self.assertGreaterEqual(len(list(result.snapshots.items())), 1)
        after = ports.summarize_dispatch_ports(self.port_context)
        self.assertTrue(after["groups"]["Get"]["executed"])
        self.assertEqual(1, after["groups"]["Get"]["calls"] - before["groups"]["Get"]["calls"])
        expected = max(1, (len(next(iter(global_rows[0].values())).encode("utf-8")) + 3999) // 4000)
        self.assertEqual(expected,
                         after["groups"]["Get"]["credits"] - before["groups"]["Get"]["credits"])

    def test_bootstrap_user_store_is_the_dispatch_base_and_account_identity_is_unchanged(self):
        profile_ns = "USER:" + self.port_context["profile"]
        before = self.bootstrap["_stores"][profile_ns]
        after = self.stores[profile_ns]
        codec = full_flow.CodecMeter()
        before_domains = codec.expand_physical(before)
        after_domains = codec.expand_physical(after)
        self.assertEqual(13, len(before_domains))
        self.assertEqual(set(before_domains), set(after_domains))
        # Resources shares PlayerCore's physical value. Preserve every other
        # logical domain byte-for-byte, including the unselected PlayerCore member.
        for domain, raw in before_domains.items():
            if domain not in {"PendingJobs", "Resources"}:
                self.assertEqual(raw, after_domains[domain], domain)
        for physical_key, raw in self.bootstrap["_stored"].items():
            if physical_key not in {"PendingJobs", "PlayerCore"}:
                self.assertEqual(raw, after[physical_key], physical_key)
        self.assertEqual(self.dispatch["jobId"], json.loads(self.dispatch["_pending"])["jobs"][
            "AUTO:" + self.dispatch["squadId"]]["jobId"])
        self.assertEqual(set(before).intersection(self.bootstrap["_stored"]), set(self.bootstrap["_stored"]))
        self.assertGreater(self.engine_context["guidCounter"], 0)
        for namespace, records in self.bootstrap["_stores"].items():
            if namespace.startswith("GLOBAL:"):
                for key, raw in records.items():
                    self.assertEqual(raw, self.stores[namespace][key])

    def test_prime_export_contains_complete_connected_store_map_without_public_raws(self):
        collected = ports.collect_dispatch_ports(self.port_context)
        self.assertIn("summary", collected)
        self.assertIn("_connectedStores", collected)
        self.assertEqual(ports.export_dispatch_stores(self.port_context), collected["_connectedStores"])
        self.assertTrue(any(name.startswith("USER:") for name in collected["_connectedStores"]))
        self.assertTrue(any(name.startswith("GLOBAL:") for name in collected["_connectedStores"]))
        self.assertTrue(any(name.startswith("SORTABLE:") for name in collected["_connectedStores"]))

    def test_native_bounds_reject_unsupported_initial_store_shapes(self):
        invalid = (
            {"GLOBAL:" + "x" * 65: {}},
            {"GLOBAL:ok": {"k" * 101: "v"}},
            {"USER:profile": {"key": "v" * 300001}},
            {"SORTABLE:index": {"key": 2**53}},
        )
        for stores in invalid:
            with self.subTest(kind=next(iter(stores)).split(":", 1)[0]):
                with self.assertRaises(ValueError):
                    ports._validate_initial_stores(stores)


if __name__ == "__main__":
    unittest.main(verbosity=2)
