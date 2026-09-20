"""Small in-memory caches for offline balance runtime projections.

The runtime adapter must execute the authored game path for every expedition.  This
cache therefore stores only deterministic decoding/projection work performed *after*
an actual runtime result exists.  It never memoizes gameplay commands or rewards.
"""
from __future__ import annotations

import copy
import hashlib
import json
from collections import OrderedDict
from typing import Any, Callable, Hashable


class OutcomeCache:
    """Bounded LRU for immutable JSON/result projections.

    Values are copied on both ingress and egress so callers cannot mutate a cached
    account projection and accidentally affect a later simulation step.
    """

    def __init__(self, max_entries: int = 256) -> None:
        if type(max_entries) is not int or max_entries < 1 or max_entries > 10000:
            raise ValueError("max_entries must be an integer in 1..10000")
        self.max_entries = max_entries
        self._values: OrderedDict[Hashable, Any] = OrderedDict()
        self.hits = 0
        self.misses = 0

    def _remember(self, key: Hashable, value: Any) -> Any:
        stored = copy.deepcopy(value)
        self._values[key] = stored
        self._values.move_to_end(key)
        while len(self._values) > self.max_entries:
            self._values.popitem(last=False)
        return copy.deepcopy(stored)

    def get_or_build(self, key: Hashable, builder: Callable[[], Any]) -> Any:
        if key in self._values:
            self.hits += 1
            self._values.move_to_end(key)
            return copy.deepcopy(self._values[key])
        self.misses += 1
        return self._remember(key, builder())

    def decode_json(self, raw: str) -> Any:
        if not isinstance(raw, str):
            raise TypeError("decode_json expects a string")
        digest = hashlib.sha256(raw.encode("utf-8")).digest()
        key = ("json", len(raw), digest)

        def decode() -> Any:
            return json.loads(raw)

        return self.get_or_build(key, decode)

    def clear(self) -> None:
        self._values.clear()

    def stats(self) -> dict[str, int]:
        return {
            "entries": len(self._values),
            "maxEntries": self.max_entries,
            "hits": self.hits,
            "misses": self.misses,
        }

