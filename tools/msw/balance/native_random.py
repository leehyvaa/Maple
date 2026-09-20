"""Continuous per-account native Lua RNG, not a new gameplay RNG algorithm.

The original math.random/math.randomseed functions of the same Lua runtime build
are retained in a small dedicated host. Source calls are forwarded unchanged;
the stream is seeded once at account creation and survives host/case recreation.
Authored DeterministicRandomLogic algorithms and their domain seeds are untouched.
This supplies reproducible *host* native input, not a claim of MSW engine parity.
"""
from __future__ import annotations

import hashlib
from typing import Any

try:
    from .catalog_snapshot import canonical
except ImportError:  # existing standalone runtime_adapter import contract
    from catalog_snapshot import canonical


class NativeRandomStream:
    def __init__(self, source_lua: Any, seed: int) -> None:
        if type(seed) is not int or not 0 <= seed < 2**53:
            raise ValueError("Native host RNG seed must be a nonnegative exact integer")
        self._lua = type(source_lua)(unpack_returned_tuples=True)
        self.lua_version = str(self._lua.eval("_VERSION"))
        if self.lua_version != str(source_lua.eval("_VERSION")):
            raise RuntimeError("Native RNG host must use the same Lua version as the authored source host")
        self._random = self._lua.eval("math.random")
        self._randomseed = self._lua.eval("math.randomseed")
        self.seed = seed
        self.draw_count = 0
        self.source_reseed_count = 0
        self.nondeterministic_reseed = False
        self._digest = hashlib.sha256()
        self._randomseed(seed, 0)
        self._digest.update(canonical(["ACCOUNT_SEED", seed, 0]).encode("utf-8"))

    def random(self, *args: Any) -> Any:
        value = self._random(*args)
        self.draw_count += 1
        self._digest.update(canonical(["DRAW", list(args), value]).encode("utf-8"))
        return value

    def randomseed(self, *args: Any) -> Any:
        # Preserve any explicit source reseed, including its native return values.
        # A no-argument source reseed is not silently converted to a fixed seed.
        value = self._randomseed(*args)
        self.source_reseed_count += 1
        self.nondeterministic_reseed |= not args
        self._digest.update(canonical(["SOURCE_RESEED", list(args), value]).encode("utf-8"))
        return value

    def bind(self, source_lua: Any) -> None:
        if str(source_lua.eval("_VERSION")) != self.lua_version:
            raise RuntimeError("Cannot share native RNG across different Lua engine versions")
        source_lua.globals().math.random = self.random
        source_lua.globals().math.randomseed = self.randomseed

    def evidence(self) -> dict[str, Any]:
        return {"classification": "SEEDED_NATIVE_LUA_HOST_INPUT_NOT_PUBLISHED_MSW_RNG_PARITY",
                "lua_version": self.lua_version, "seed": self.seed, "native_second_seed": 0,
                "draw_count": self.draw_count, "source_reseed_count": self.source_reseed_count,
                "nondeterministic_source_reseed": self.nondeterministic_reseed,
                "draw_contract_sha256": self._digest.hexdigest(),
                "continuous_across_host_phases": True, "authored_rng_replaced": False}
