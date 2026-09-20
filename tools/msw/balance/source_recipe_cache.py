"""Bounded pure-text recipe cache for the frozen mLua balance-test harness.

This module is intentionally standalone under a run directory.  It does not patch
the product harness, Python's global ``re`` module, or ``sys.modules``.  A future
FastRuntimeAdapter integration may install :class:`SnapshotHarnessRegexPatch` only
on the already-loaded *snapshot* ``mlua_test_harness`` module for that adapter's
lifetime.

Only the two expensive, pure text transforms in ``create_harness.load_class`` are
eligible:

* the exact method-boundary ``re.findall``;
* the exact compound-assignment ``re.sub`` with the harness's pure replacement
  callback.

Fresh Lua objects, property ``lua.eval`` calls, method ``lua.eval`` calls, globals,
``classes.pop`` / reload semantics, and ``only`` filtering remain owned by the
original loader and are never cached here.
"""
from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass
import dis
import hashlib
from pathlib import Path
import re as _stdlib_re
from types import CodeType, FunctionType, ModuleType
from typing import Any


METHOD_PATTERN = r'^\tmethod\s+\w+\s+(\w+)\((.*?)\)\s*\n(.*?)^\tend\s*$'
METHOD_FLAGS = _stdlib_re.M | _stdlib_re.S
COMPOUND_ASSIGNMENT_PATTERN = (
    r'([A-Za-z_]\w*(?:\.[A-Za-z_]\w*|\[(?:[^\[\]\n]|\[[^\[\]\n]*\])*\])*)'
    r'\s*([+*/-])=\s*([^\n]+)'
)

_UNSAFE_ASSIGNMENT_CALLBACK_OPS = frozenset({
    "LOAD_GLOBAL", "STORE_GLOBAL", "DELETE_GLOBAL",
    "LOAD_DEREF", "STORE_DEREF", "DELETE_DEREF",
    "IMPORT_NAME", "IMPORT_FROM", "LOAD_BUILD_CLASS", "MAKE_FUNCTION",
    "STORE_ATTR", "DELETE_ATTR", "STORE_SUBSCR", "DELETE_SUBSCR",
    "STORE_NAME", "DELETE_NAME",
})


def _sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _code_fingerprint_uncached(code: CodeType) -> str | None:
    """Fingerprint one already-selected code object after a narrow safety screen."""
    if code.co_freevars or code.co_cellvars:
        return None
    # A nested code object could hide another function/closure recipe even when the
    # outer bytecode itself contains no obvious global access.  The harness assignment
    # callback has no nested code and does not need MAKE_FUNCTION or mutation opcodes.
    if any(isinstance(value, CodeType) for value in code.co_consts):
        return None
    instructions = tuple(dis.get_instructions(code))
    if any(item.opname in _UNSAFE_ASSIGNMENT_CALLBACK_OPS for item in instructions):
        return None
    material = repr((
        code.co_code.hex(), code.co_consts, code.co_names, code.co_varnames,
        code.co_argcount, code.co_posonlyargcount, code.co_kwonlyargcount,
    ))
    return _sha256_text(material)


def _nested_codes(code: CodeType) -> tuple[CodeType, ...]:
    result: list[CodeType] = []
    for value in code.co_consts:
        if isinstance(value, CodeType):
            result.append(value)
            result.extend(_nested_codes(value))
    return tuple(result)


def _harness_assignment_code(harness_module: ModuleType) -> CodeType | None:
    create_harness = getattr(harness_module, "create_harness", None)
    if not isinstance(create_harness, FunctionType):
        return None
    matches = [code for code in _nested_codes(create_harness.__code__) if code.co_name == "assignment"]
    return matches[0] if len(matches) == 1 else None


def _freeze_findall(value: list[Any]) -> tuple[Any, ...]:
    frozen: list[Any] = []
    for row in value:
        frozen.append(tuple(row) if isinstance(row, tuple) else row)
    return tuple(frozen)


def _thaw_findall(value: tuple[Any, ...]) -> list[Any]:
    return [tuple(row) if isinstance(row, tuple) else row for row in value]


@dataclass(frozen=True)
class _CacheEntry:
    input_text: str
    output: Any
    bytes_estimate: int


class SourceRecipeCache:
    """Bounded LRU of immutable Python text/tuples for one snapshot fingerprint."""

    def __init__(self, snapshot_fingerprint: str, *, enabled: bool = True,
                 max_entries: int = 4096, max_bytes: int = 64 * 1024 * 1024,
                 max_code_fingerprints: int = 128) -> None:
        if not isinstance(snapshot_fingerprint, str) or not snapshot_fingerprint:
            raise ValueError("snapshot_fingerprint must be nonempty")
        if type(enabled) is not bool:
            raise TypeError("enabled must be boolean")
        if type(max_entries) is not int or not 1 <= max_entries <= 100000:
            raise ValueError("max_entries must be in 1..100000")
        if type(max_bytes) is not int or not 1024 <= max_bytes <= 512 * 1024 * 1024:
            raise ValueError("max_bytes must be in 1024..536870912")
        if type(max_code_fingerprints) is not int or not 1 <= max_code_fingerprints <= 128:
            raise ValueError("max_code_fingerprints must be in 1..128")
        self.snapshot_fingerprint = snapshot_fingerprint
        self.enabled = enabled
        self.max_entries = max_entries
        self.max_bytes = max_bytes
        self.max_code_fingerprints = max_code_fingerprints
        self._entries: OrderedDict[tuple[Any, ...], _CacheEntry] = OrderedDict()
        self._code_fingerprints: OrderedDict[CodeType, str | None] = OrderedDict()
        self._expected_assignment_code: CodeType | None = None
        self._expected_assignment_fingerprint: str | None = None
        self._bytes = 0
        self._stats = {
            "method_findall_calls": 0,
            "method_findall_hits": 0,
            "method_findall_misses": 0,
            "compound_sub_calls": 0,
            "compound_sub_hits": 0,
            "compound_sub_misses": 0,
            "bypass_disabled": 0,
            "bypass_unrecognized": 0,
            "bypass_unregistered_callback": 0,
            "bypass_unsafe_callback": 0,
            "capacity_skips": 0,
            "evictions": 0,
            "exact_input_guard_failures": 0,
            "code_fingerprint_hits": 0,
            "code_fingerprint_misses": 0,
            "code_fingerprint_evictions": 0,
            "delegate_findall_calls": 0,
            "delegate_sub_calls": 0,
        }

    def _code_fingerprint(self, code: CodeType) -> str | None:
        if code in self._code_fingerprints:
            self._stats["code_fingerprint_hits"] += 1
            value = self._code_fingerprints.pop(code)
            self._code_fingerprints[code] = value
            return value
        self._stats["code_fingerprint_misses"] += 1
        value = _code_fingerprint_uncached(code)
        while len(self._code_fingerprints) >= self.max_code_fingerprints:
            self._code_fingerprints.popitem(last=False)
            self._stats["code_fingerprint_evictions"] += 1
        self._code_fingerprints[code] = value
        return value

    def register_expected_assignment_code(self, code: CodeType) -> str:
        """Bind caching to the exact nested harness ``assignment`` code object."""
        if not isinstance(code, CodeType) or code.co_name != "assignment":
            raise ValueError("expected assignment code must be the harness assignment code object")
        fingerprint = self._code_fingerprint(code)
        if fingerprint is None:
            raise ValueError("expected harness assignment code failed the narrow safety screen")
        if self._expected_assignment_code is not None and self._expected_assignment_code is not code:
            raise RuntimeError("recipe cache is already bound to a different assignment code object")
        self._expected_assignment_code = code
        self._expected_assignment_fingerprint = fingerprint
        return fingerprint

    @staticmethod
    def _output_bytes(output: Any) -> int:
        if isinstance(output, str):
            return len(output.encode("utf-8"))
        if isinstance(output, tuple):
            total = 0
            for row in output:
                if isinstance(row, tuple):
                    total += sum(len(str(item).encode("utf-8")) for item in row)
                else:
                    total += len(str(row).encode("utf-8"))
            return total
        return 0

    def _lookup(self, key: tuple[Any, ...], input_text: str) -> Any | None:
        entry = self._entries.get(key)
        if entry is None:
            return None
        # Hashes are index accelerators, never equality authority.  The exact source
        # string/body witness must still match before a cached transform is reused.
        if entry.input_text != input_text:
            self._stats["exact_input_guard_failures"] += 1
            return None
        self._entries.move_to_end(key)
        return entry.output

    def _store(self, key: tuple[Any, ...], input_text: str, output: Any) -> None:
        cost = len(input_text.encode("utf-8")) + self._output_bytes(output)
        if cost > self.max_bytes:
            self._stats["capacity_skips"] += 1
            return
        old = self._entries.pop(key, None)
        if old is not None:
            self._bytes -= old.bytes_estimate
        while self._entries and (
                len(self._entries) >= self.max_entries or self._bytes + cost > self.max_bytes):
            _, evicted = self._entries.popitem(last=False)
            self._bytes -= evicted.bytes_estimate
            self._stats["evictions"] += 1
        if len(self._entries) >= self.max_entries or self._bytes + cost > self.max_bytes:
            self._stats["capacity_skips"] += 1
            return
        self._entries[key] = _CacheEntry(input_text=input_text, output=output, bytes_estimate=cost)
        self._bytes += cost

    def method_findall(self, delegate: Any, pattern: Any, text: Any, flags: Any = 0) -> list[Any]:
        if not self.enabled:
            self._stats["bypass_disabled"] += 1
            self._stats["delegate_findall_calls"] += 1
            return delegate.findall(pattern, text, flags)
        if pattern != METHOD_PATTERN or flags != METHOD_FLAGS or not isinstance(text, str):
            self._stats["bypass_unrecognized"] += 1
            self._stats["delegate_findall_calls"] += 1
            return delegate.findall(pattern, text, flags)
        self._stats["method_findall_calls"] += 1
        key = ("METHOD_FINDALL", self.snapshot_fingerprint, _sha256_text(text))
        cached = self._lookup(key, text)
        if cached is not None:
            self._stats["method_findall_hits"] += 1
            return _thaw_findall(cached)
        self._stats["method_findall_misses"] += 1
        self._stats["delegate_findall_calls"] += 1
        result = delegate.findall(pattern, text, flags)
        frozen = _freeze_findall(result)
        self._store(key, text, frozen)
        return _thaw_findall(frozen)

    def compound_sub(self, delegate: Any, pattern: Any, repl: Any, text: Any,
                     count: int = 0, flags: int = 0) -> str:
        if not self.enabled:
            self._stats["bypass_disabled"] += 1
            self._stats["delegate_sub_calls"] += 1
            return delegate.sub(pattern, repl, text, count=count, flags=flags)
        if pattern != COMPOUND_ASSIGNMENT_PATTERN or count != 0 or flags != 0 or not isinstance(text, str):
            self._stats["bypass_unrecognized"] += 1
            self._stats["delegate_sub_calls"] += 1
            return delegate.sub(pattern, repl, text, count=count, flags=flags)
        self._stats["compound_sub_calls"] += 1
        # Closure/default checks remain per call even though code analysis is memoized.
        if not isinstance(repl, FunctionType) or repl.__closure__ is not None \
                or repl.__defaults__ or repl.__kwdefaults__:
            self._stats["bypass_unsafe_callback"] += 1
            self._stats["delegate_sub_calls"] += 1
            return delegate.sub(pattern, repl, text, count=count, flags=flags)
        if self._expected_assignment_code is None or repl.__code__ is not self._expected_assignment_code:
            self._stats["bypass_unregistered_callback"] += 1
            self._stats["delegate_sub_calls"] += 1
            return delegate.sub(pattern, repl, text, count=count, flags=flags)
        callback_fingerprint = self._code_fingerprint(repl.__code__)
        if callback_fingerprint is None or callback_fingerprint != self._expected_assignment_fingerprint:
            self._stats["bypass_unsafe_callback"] += 1
            self._stats["delegate_sub_calls"] += 1
            return delegate.sub(pattern, repl, text, count=count, flags=flags)
        key = (
            "COMPOUND_SUB", self.snapshot_fingerprint, callback_fingerprint,
            _sha256_text(text),
        )
        cached = self._lookup(key, text)
        if cached is not None:
            self._stats["compound_sub_hits"] += 1
            return str(cached)
        self._stats["compound_sub_misses"] += 1
        self._stats["delegate_sub_calls"] += 1
        result = delegate.sub(pattern, repl, text, count=count, flags=flags)
        self._store(key, text, result)
        return result

    def statistics(self) -> dict[str, Any]:
        return {
            "schema_version": 1,
            "snapshot_fingerprint": self.snapshot_fingerprint,
            "enabled": self.enabled,
            "max_entries": self.max_entries,
            "max_bytes": self.max_bytes,
            "max_code_fingerprints": self.max_code_fingerprints,
            "entries": len(self._entries),
            "bytes_estimate": self._bytes,
            "code_fingerprint_entries": len(self._code_fingerprints),
            "assignment_code_registered": self._expected_assignment_code is not None,
            **self._stats,
        }


class _HarnessRegexProxy:
    def __init__(self, delegate: ModuleType, cache: SourceRecipeCache) -> None:
        self._delegate = delegate
        self._cache = cache

    def __getattr__(self, name: str) -> Any:
        return getattr(self._delegate, name)

    def findall(self, pattern: Any, string: Any, flags: int = 0) -> list[Any]:
        return self._cache.method_findall(self._delegate, pattern, string, flags)

    def sub(self, pattern: Any, repl: Any, string: Any, count: int = 0, flags: int = 0) -> str:
        return self._cache.compound_sub(self._delegate, pattern, repl, string, count=count, flags=flags)


class SnapshotHarnessRegexPatch:
    """Patch only ``snapshot_harness_module.re`` and restore it exactly afterwards."""

    def __init__(self, harness_module: ModuleType, cache: SourceRecipeCache, *,
                 expected_harness_source_sha256: str) -> None:
        if not isinstance(harness_module, ModuleType):
            raise TypeError("harness_module must be a module")
        if not isinstance(expected_harness_source_sha256, str) \
                or _stdlib_re.fullmatch(r"[0-9a-fA-F]{64}", expected_harness_source_sha256) is None:
            raise ValueError("expected_harness_source_sha256 must be a 64-digit SHA-256 hex string")
        self.harness_module = harness_module
        self.cache = cache
        self.expected_harness_source_sha256 = expected_harness_source_sha256.lower()
        self._original_re: ModuleType | None = None
        self._proxy: _HarnessRegexProxy | None = None
        self.installed = False
        self.reason = "NOT_INSTALLED"

    def _source_matches(self) -> bool:
        raw = getattr(self.harness_module, "__file__", None)
        if not raw:
            self.reason = "HARNESS_SOURCE_PATH_UNAVAILABLE"
            return False
        try:
            actual = hashlib.sha256(Path(raw).read_bytes()).hexdigest()
        except OSError:
            self.reason = "HARNESS_SOURCE_READ_FAILED"
            return False
        if actual != self.expected_harness_source_sha256:
            self.reason = "HARNESS_SOURCE_CHANGED"
            return False
        return True

    def install(self) -> bool:
        if self.installed:
            return True
        if not self.cache.enabled:
            self.reason = "CACHE_DISABLED"
            return False
        if not self._source_matches():
            return False
        assignment_code = _harness_assignment_code(self.harness_module)
        if assignment_code is None:
            self.reason = "HARNESS_ASSIGNMENT_CODE_UNAVAILABLE_OR_AMBIGUOUS"
            return False
        try:
            self.cache.register_expected_assignment_code(assignment_code)
        except (ValueError, RuntimeError):
            self.reason = "HARNESS_ASSIGNMENT_CODE_REJECTED"
            return False
        current = getattr(self.harness_module, "re", None)
        if current is not _stdlib_re:
            self.reason = "HARNESS_RE_ALREADY_PATCHED_OR_CHANGED"
            return False
        self._original_re = current
        self._proxy = _HarnessRegexProxy(current, self.cache)
        self.harness_module.re = self._proxy
        self.installed = True
        self.reason = "INSTALLED"
        return True

    def restore(self) -> None:
        if not self.installed:
            return
        current = getattr(self.harness_module, "re", None)
        if current is not self._proxy:
            raise RuntimeError("snapshot harness re binding changed while recipe cache was installed")
        self.harness_module.re = self._original_re
        self._proxy = None
        self.installed = False
        self.reason = "RESTORED"

    def __enter__(self) -> "SnapshotHarnessRegexPatch":
        self.install()
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.restore()


__all__ = [
    "METHOD_PATTERN", "METHOD_FLAGS", "COMPOUND_ASSIGNMENT_PATTERN",
    "SourceRecipeCache", "SnapshotHarnessRegexPatch",
]
