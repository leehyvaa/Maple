"""Explicit, host-only counterfactuals and frozen combat definitions for tuning.

The ordinary PowerHost remains unchanged. Frozen snapshots include the resolved
active skills and cumulative unique rules, not just displayed power or skill IDs.
No field introduced here is written to a player or to a production dataset.
"""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

from .power_host import PowerHost


_HOOKS = r'''
local copy = function(value) return _MasterDataValueLogic:CopyValue(value) end
local core = _CharacterDataSupportLogic.BuildCombatantSnapshotCore
_CharacterDataSupportLogic.BuildCombatantSnapshotCore = function(self, ...)
    local result = core(self, ...)
    if powerCalibrationOmitUnique == true then
        result.uniqueSkillId = ""
        result.inheritedUniqueSkillIds = {}
    end
    return result
end

local bundle = _HeadlessCombatUnitTargetLogic.BuildPartyUnitSkillBundle
_HeadlessCombatUnitTargetLogic.BuildPartyUnitSkillBundle = function(self, snapshot, index, ...)
    local result = bundle(self, snapshot, index, ...)
    local frozen = snapshot._powerCalibration
    if frozen ~= nil then
        local skills = assert(frozen.bundles[index], "Missing frozen skill bundle")
        result.skillChoice = copy(skills.choice)
        result.skillLoadout = copy(skills.loadout)
    end
    return result
end

local entry = _HeadlessCombatUnitTargetLogic.BuildPartyUnitEntry
_HeadlessCombatUnitTargetLogic.BuildPartyUnitEntry = function(self, snapshot, ...)
    local unit = entry(self, snapshot, ...)
    unit._powerCalibration = snapshot._powerCalibration
    return unit
end

local initialize = _UniqueSkillEvolutionCombatLogic.Initialize
_UniqueSkillEvolutionCombatLogic.Initialize = function(self, unit)
    if unit._powerCalibration == nil then return initialize(self, unit) end
    local catalog = _UniqueSkillEvolutionCatalogLogic
    local get = catalog.Get
    catalog.Get = function(_, id, level)
        if id == nil or id == "" then return nil end
        local rule = unit._powerCalibration.uniqueRules[id]
        assert(rule ~= nil, "Unfrozen unique definition: " .. tostring(id))
        return copy(rule)
    end
    local ok, result = pcall(initialize, self, unit)
    catalog.Get = get
    if not ok then error(result) end
    return result
end

function powerCalibrationFreeze(snapshot, suppressFallback)
    local result = copy(snapshot)
    local frozen = {schema=1, bundles={}, uniqueRules={}, suppressFallback=suppressFallback}
    for index=1,3 do
        local profile = _HeadlessCombatUnitTargetLogic:ResolvePartyProfile(result, index)
        local choice = _HeadlessCombatLoadoutCatalogLogic:ResolvePartySkill(result, index, profile.ownerIndex)
        local loadout = _HeadlessCombatLoadoutCatalogLogic:ResolvePartySkillLoadout(result, index, profile.ownerIndex)
        if suppressFallback and choice.source == "MASTER_ROLE_FALLBACK" then
            choice = {source="HOST_EXPLICIT_NO_ACTIVE_SKILL"}
            loadout = {skills={}, sources={}}
        end
        frozen.bundles[index] = {choice=copy(choice), loadout=copy(loadout)}
    end
    local function unique(id, level)
        if id == nil or id == "" then return end
        local rule = _UniqueSkillEvolutionCatalogLogic:Get(id, level)
        assert(rule ~= nil, "Calibration only supports authored cumulative unique rules: " .. id)
        frozen.uniqueRules[id] = copy(rule)
    end
    unique(result.uniqueSkillId, result.uniqueSkillLevel or 1)
    for _, id in ipairs(result.inheritedUniqueSkillIds or {}) do unique(id, 1) end
    result._powerCalibration = frozen
    return result
end
'''


class CalibrationHost(PowerHost):
    """Production mLua with explicit evaluation-only loadout controls.

    ``row_overrides`` is an in-memory copy of complete dataset rows. It permits
    one-target experiments against immutable baseline references. Authored
    catalog validation still runs; there is no relaxed-limit or formula stub.
    """

    def __init__(self, root: Path, *, row_overrides=None, verify_each_snapshot=False):
        self.row_overrides = copy.deepcopy(row_overrides or {})
        super().__init__(root, verify_each_snapshot=verify_each_snapshot)
        self.lua.execute(_HOOKS)

    def rows(self, name):
        original = super().rows(name)
        return copy.deepcopy(self.row_overrides.get(name, original))

    def freeze(self, build, *, omit_unique=False, suppress_fallback=True):
        """Capture all runtime rules after normal, legal character normalization."""
        g = self.lua.globals()
        previous = g.powerCalibrationOmitUnique
        try:
            g.powerCalibrationOmitUnique = bool(omit_unique)
            snapshot = self.snapshot(build)
        finally:
            g.powerCalibrationOmitUnique = previous
        result = self.plain(g.powerCalibrationFreeze(self.table(snapshot), bool(suppress_fallback)))
        if omit_unique and (result.get("uniqueSkillId") or result.get("inheritedUniqueSkillIds")):
            raise AssertionError("Unique counterfactual was not applied")
        # The score is retained as provenance only. Calibration never uses the
        # displayed power of treatment/control to derive its measured effect.
        result["_powerCalibration"]["omittedUnique"] = bool(omit_unique)
        return result

    @staticmethod
    def fingerprint(snapshot):
        raw = json.dumps(snapshot, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

