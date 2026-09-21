"""Ordered, disk-backed analysis events with independent memory/disk limits.

The journal is not a gameplay database. A journal error marks the account
incomplete; no reward or failure is silently omitted to satisfy a log budget.
"""
from __future__ import annotations

import copy
import json
import os
from collections import deque
from collections.abc import Iterator, Sequence
from pathlib import Path
from typing import Any

from .catalog_snapshot import canonical


class EventJournal(Sequence):
    def __init__(self, path: Path, control: Any, *, max_bytes: int = 536870912,
                 retained_diagnostics: int = 128, flush_every: int = 256) -> None:
        if type(max_bytes) is not int or max_bytes < 4096:
            raise ValueError("Journal disk budget must be an integer >= 4096 bytes")
        if type(retained_diagnostics) is not int or retained_diagnostics < 0:
            raise ValueError("Diagnostic retention must be a nonnegative integer")
        if type(flush_every) is not int or flush_every < 1:
            raise ValueError("Journal flush interval must be a positive integer")
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.control = control
        self.max_bytes = max_bytes
        self.flush_every = flush_every
        self.retained = deque(maxlen=retained_diagnostics)
        self._stream = self.path.open("xb")
        self._count = 0
        self.bytes_written = 0
        self.exhausted = False
        self._emergency: dict[str, Any] | None = None

    def __len__(self) -> int:
        return self._count + int(self._emergency is not None)

    def _stop(self, event: dict[str, Any], reason: str) -> None:
        self.exhausted = True
        now = int(event.get("time_ms", 0))
        self.control.stop("TRUNCATED", reason, now,
                          evidence={"streamed_event_storage_budget": self.max_bytes,
                                    "recorded_event_count": self._count,
                                    "not_a_gameplay_limit": True})
        self._emergency = {"time_ms": now, "kind": "EXECUTION_STOP", "domain": "analysis",
                           "resource_id": "", "delta": 0, "reason": reason,
                           "source": "event_journal", "details": {"omitted_event_is_not_committed": True}}

    def append(self, event: dict[str, Any]) -> None:
        if self.exhausted:
            return
        if self._stream.closed:
            raise RuntimeError("Cannot append after journal completion")
        row = canonical({"sequence": self._count, "event": event}).encode("utf-8") + b"\n"
        if self.bytes_written + len(row) > self.max_bytes:
            self._stop(event, "STREAMED_EVENT_STORAGE_BUDGET_EXHAUSTED")
            return
        try:
            offset = self._stream.tell()
            written = self._stream.write(row)
            if written != len(row):
                raise OSError("Short event journal write")
        except OSError:
            # Never expose a partially written event as a complete sequence row.
            try:
                self._stream.seek(offset)
                self._stream.truncate()
                self._stream.flush()
            except (OSError, UnboundLocalError):
                pass
            self._stop(event, "EVENT_JOURNAL_IO_ERROR")
            return
        self._count += 1
        self.bytes_written += len(row)
        self.retained.append(copy.deepcopy(event))
        if self._count % self.flush_every == 0:
            try:
                self._stream.flush()
            except OSError:
                self._stop(event, "EVENT_JOURNAL_IO_ERROR")

    def extend(self, events: Any) -> None:
        for event in events:
            self.append(event)
            if self.exhausted:
                break

    def __iter__(self) -> Iterator[dict[str, Any]]:
        if not self._stream.closed:
            self._stream.flush()
        count = 0
        with self.path.open("rb") as stream:
            for line in stream:
                record = json.loads(line)
                if type(record.get("sequence")) is not int or record["sequence"] != count:
                    raise RuntimeError("Event journal sequence mismatch")
                yield record["event"]
                count += 1
        if count != self._count:
            raise RuntimeError("Event journal is incomplete")
        if self._emergency is not None:
            yield copy.deepcopy(self._emergency)

    def __getitem__(self, index: int | slice) -> Any:
        if isinstance(index, slice):
            start, stop, step = index.indices(len(self))
            requested = set(range(start, stop, step))
            selected = {i: event for i, event in enumerate(self) if i in requested}
            return [selected[i] for i in range(start, stop, step)]
        if not isinstance(index, int):
            raise TypeError("Journal index must be an integer or slice")
        if index < 0:
            index += len(self)
        if not 0 <= index < len(self):
            raise IndexError(index)
        return next(event for i, event in enumerate(self) if i == index)

    def finish(self) -> None:
        if not self._stream.closed:
            self._stream.flush()
            os.fsync(self._stream.fileno())
            self._stream.close()

    def describe(self) -> dict[str, Any]:
        return {"event_count": len(self), "bytes_written": self.bytes_written,
                "retained_diagnostics": len(self.retained),
                "retained_diagnostic_budget": self.retained.maxlen,
                "streamed_event_storage_budget": self.max_bytes,
                "status": "INCOMPLETE" if self.exhausted else "RECORDED",
                "path": str(self.path)}
