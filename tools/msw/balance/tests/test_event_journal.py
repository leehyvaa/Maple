"""Synthetic journal tests exercise storage and work budgets, not gameplay."""
import tempfile
import unittest
from pathlib import Path

from tools.msw.balance.event_journal import EventJournal
from tools.msw.balance.execution_control import AccountExecutionControl, GuardedAdapter


def event(i):
    return {"time_ms": i, "kind": "STATE_DELTA", "domain": "economy", "resource_id": "gold",
            "delta": i, "reason": "FIXTURE", "source": "SYNTHETIC_VALIDATION_INPUT_ONLY",
            "details": {"text": "한글🙂"}}


class JournalTests(unittest.TestCase):
    def test_memory_retention_does_not_truncate_ledger(self):
        with tempfile.TemporaryDirectory() as root:
            control = AccountExecutionControl()
            journal = EventJournal(Path(root) / "events.partial", control, retained_diagnostics=2)
            expected = [event(i) for i in range(100)]
            journal.extend(expected)
            self.assertEqual(list(journal), expected)
            self.assertEqual(journal[-1], expected[-1])
            self.assertEqual(journal[2:5], expected[2:5])
            self.assertEqual(len(journal.retained), 2)
            self.assertFalse(control.halted)
            journal.finish()
            self.assertEqual(list(journal), expected)

    def test_disk_budget_records_incompleteness_not_success(self):
        with tempfile.TemporaryDirectory() as root:
            control = AccountExecutionControl()
            journal = EventJournal(Path(root) / "events.partial", control, max_bytes=4096)
            journal.extend(event(i) for i in range(1000))
            self.assertTrue(control.halted)
            self.assertEqual(journal[-1]["kind"], "EXECUTION_STOP")
            self.assertLessEqual(journal.bytes_written, 4096)
            journal.finish()

    def test_sequence_corruption_rejected(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "events.partial"
            journal = EventJournal(path, AccountExecutionControl())
            journal.append(event(0)); journal.finish()
            path.write_text('{"sequence":3,"event":{}}\n', encoding="utf-8")
            with self.assertRaisesRegex(RuntimeError, "sequence"):
                list(journal)

    def test_work_budget_counts_calls_not_log_rows(self):
        class Adapter:
            calls = 0
            def call_action(self, *args):
                self.calls += 1
                return {"ok": True, "authoritative": True}
        raw = Adapter()
        control = AccountExecutionControl(max_work_units=1)
        adapter = GuardedAdapter(raw, control)
        adapter.call_action(None, "A", {}, 0)
        result = adapter.call_action(None, "B", {}, 1)
        self.assertEqual(raw.calls, 1)
        self.assertEqual(result["status"], "BUDGET_EXHAUSTED")
        self.assertFalse(control.host_state_unknown)


if __name__ == "__main__":
    unittest.main()
