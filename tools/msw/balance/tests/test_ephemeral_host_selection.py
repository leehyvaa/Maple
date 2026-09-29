"""The adapter picks the EPHEMERAL_RUN_V1 host only for snapshots whose product has no durable live session."""
import unittest
from pathlib import Path
from types import SimpleNamespace

from tools.msw.balance.runtime_adapter import RuntimeAdapter

ROOT = Path(__file__).resolve().parents[4]
BALANCE = Path(__file__).resolve().parents[1]


def _detect(root: Path) -> bool:
    probe = SimpleNamespace(snapshot=SimpleNamespace(root=root))
    return RuntimeAdapter._ephemeral_live_model(probe)


class EphemeralHostSelectionTests(unittest.TestCase):
    def test_current_product_uses_ephemeral_host(self):
        self.assertTrue(_detect(ROOT))

    def test_legacy_snapshot_keeps_durable_session_host(self):
        self.assertFalse(_detect(BALANCE / "runs/baseline_inputs"))

    def test_result_is_cached_per_adapter(self):
        probe = SimpleNamespace(snapshot=SimpleNamespace(root=ROOT))
        self.assertTrue(RuntimeAdapter._ephemeral_live_model(probe))
        probe.snapshot.root = BALANCE / "runs/baseline_inputs"
        self.assertTrue(RuntimeAdapter._ephemeral_live_model(probe))


if __name__ == "__main__":
    unittest.main()
