"""Stateless deterministic randomness for offline balance analysis only.

Gameplay RNG remains owned by the authored source runtime.  This module is used
only to choose among already-observed empirical samples.  Every draw is addressed
by stable coordinates so worker scheduling, warm caches and process order cannot
change the selected sample.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any


_DOMAIN = b"DungeonExplorers:balance-analysis-rng:v1\0"
_MAX_SAFE_INTEGER = 2**53 - 1


def _safe_integer(value: Any, name: str) -> int:
    if type(value) is not int or not 0 <= value <= _MAX_SAFE_INTEGER:
        raise ValueError(f"{name} must be a nonnegative JSON-safe integer")
    return value


def _nonempty_text(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{name} must be a nonempty string")
    return value


def _coordinates(root_seed: int, replica: int, domain: str, logical_event: str,
                 draw_index: int, retry: int) -> bytes:
    payload = [
        _safe_integer(root_seed, "root_seed"),
        _safe_integer(replica, "replica"),
        _nonempty_text(domain, "domain"),
        _nonempty_text(logical_event, "logical_event"),
        _safe_integer(draw_index, "draw_index"),
        _safe_integer(retry, "retry"),
    ]
    return _DOMAIN + json.dumps(
        payload, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")


def analysis_u64(root_seed: int, replica: int, domain: str, logical_event: str,
                 draw_index: int) -> int:
    """Return one stable 64-bit value for explicit analysis coordinates."""
    raw = hashlib.sha256(
        _coordinates(root_seed, replica, domain, logical_event, draw_index, 0)
    ).digest()
    return int.from_bytes(raw[:8], "big", signed=False)


def choice_index(size: int, *, root_seed: int, replica: int, domain: str,
                 logical_event: str, draw_index: int) -> int:
    """Choose ``0 <= index < size`` without mutable RNG state or modulo bias."""
    if type(size) is not int or size < 1 or size > _MAX_SAFE_INTEGER:
        raise ValueError("size must be an integer in 1..2**53-1")
    width = 1 << 64
    accept_below = width - (width % size)
    retry = 0
    while True:
        raw = hashlib.sha256(
            _coordinates(root_seed, replica, domain, logical_event, draw_index, retry)
        ).digest()
        value = int.from_bytes(raw[:8], "big", signed=False)
        if value < accept_below:
            return value % size
        retry += 1
        if retry > _MAX_SAFE_INTEGER:
            raise RuntimeError("analysis RNG rejection loop exceeded safe bound")


def unit_float(*, root_seed: int, replica: int, domain: str,
               logical_event: str, draw_index: int) -> float:
    """Return a deterministic analysis-only value in [0, 1)."""
    value = analysis_u64(root_seed, replica, domain, logical_event, draw_index)
    return (value >> 11) / float(1 << 53)


class AnalysisRandom:
    """Bound coordinate prefix; callers still supply every logical draw index."""

    def __init__(self, root_seed: int, replica: int, domain: str, logical_event: str) -> None:
        self.root_seed = _safe_integer(root_seed, "root_seed")
        self.replica = _safe_integer(replica, "replica")
        self.domain = _nonempty_text(domain, "domain")
        self.logical_event = _nonempty_text(logical_event, "logical_event")

    def u64(self, draw_index: int) -> int:
        return analysis_u64(
            self.root_seed, self.replica, self.domain, self.logical_event, draw_index
        )

    def choice_index(self, size: int, draw_index: int) -> int:
        return choice_index(
            size,
            root_seed=self.root_seed,
            replica=self.replica,
            domain=self.domain,
            logical_event=self.logical_event,
            draw_index=draw_index,
        )

    def unit_float(self, draw_index: int) -> float:
        return unit_float(
            root_seed=self.root_seed,
            replica=self.replica,
            domain=self.domain,
            logical_event=self.logical_event,
            draw_index=draw_index,
        )
