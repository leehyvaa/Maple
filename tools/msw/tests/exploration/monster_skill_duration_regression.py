"""Monster-skill authored seconds must use the battle simulation step."""
from __future__ import annotations

import csv
import math
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))

from mlua_test_harness import create_harness


class MonsterSkillDurationRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        for name in ["MasterDataValueLogic", "ValidationResultLogic",
                     "CombatDefinitionRepositoryLogic", "CombatRuntimeCatalogLogic"]:
            self.h.load_class(name)
        self.h.load_class("MonsterSkillCombatLogic", {"Ticks", "Status", "GetTuning"})
        # Status keeps its public coordinator entry point and executes the shared owner.
        self.h.load_class("MonsterSkillPassiveLogic", {"Ticks", "Status", "GetTuning"})
        self.h.load_class("CombatManaStateLogic", {"SecondsToTicks"})
        self.h.load_class("CombatTimingPolicyLogic", {"SecondsToTicks"})

        handles = {}
        for name in ["CombatRuntimeRuleData", "DataSetManifestData", "CombatRoleAliasData",
                     "CombatSkillData", "CombatEffectData", "CombatEncounterData", "CombatFormulaData"]:
            path = ROOT / "RootDesk/MyDesk/Data/Catalogs" / f"{name}.csv"
            with path.open(encoding="utf-8-sig", newline="") as stream:
                rows = list(csv.DictReader(stream))
            handles[name] = self.lua.table_from({
                "GetRowCount": lambda _, rows=rows: len(rows),
                "GetCell": lambda _, index, key, rows=rows: rows[index - 1].get(key, ""),
            })
        self.lua.globals()._DataService = self.lua.table_from({
            "GetTable": lambda _, name: handles.get(name),
        })
        self.lua.execute(
            """
            assert(not _CombatRuntimeCatalogLogic.IsReady)
            assert(_CombatRuntimeCatalogLogic:EnsureLoaded())
            assert(_CombatRuntimeCatalogLogic.IsReady and _CombatDefinitionRepositoryLogic.IsReady)
            """
        )

    def battle_ticks(self, seconds: float) -> int:
        milliseconds = self.lua.globals()._CombatRuntimeCatalogLogic.GetInteger(
            self.lua.globals()._CombatRuntimeCatalogLogic, "MILLISECONDS_PER_SECOND"
        )
        step_ms = self.lua.globals()._CombatRuntimeCatalogLogic.GetInteger(
            self.lua.globals()._CombatRuntimeCatalogLogic, "STEP_MS"
        )
        return max(1, math.ceil(seconds * milliseconds / step_ms))

    def test_authored_seconds_use_actual_battle_step(self):
        catalog = self.lua.globals()._CombatRuntimeCatalogLogic
        self.assertEqual(catalog.GetInteger(catalog, "STEP_MS"), 50)
        self.assertEqual(catalog.GetInteger(catalog, "DEFAULT_HEADLESS_TICK_MS"), 100)
        self.assertEqual(self.battle_ticks(1), 20)
        self.assertEqual(
            self.lua.globals()._MonsterSkillCombatLogic.Ticks(
                self.lua.globals()._MonsterSkillCombatLogic, 1
            ),
            self.battle_ticks(1),
        )

    def test_status_duration_and_control_lock_use_battle_ticks(self):
        self.lua.execute(
            """
            capturedStatusDuration = -1
            _HeadlessCombatVitalEffectLogic = {
                ApplyStatusKindEffect = function(_, source, target, effect)
                    capturedStatusDuration = effect.durationTicks
                end,
            }
            durationTarget = {
                id='target', alive=true, hp=1000, maxHp=1000,
                boss=false, controlImmune=false, monsterControlUntil=0,
            }
            _MonsterSkillCombatLogic:Status(
                {id='source'}, durationTarget,
                {status='STUN', statusBp=0, statusSec=0.6}, {}, 5)
            """
        )
        self.assertEqual(self.lua.globals().capturedStatusDuration, self.battle_ticks(0.6))
        self.assertEqual(
            self.lua.globals().durationTarget.monsterControlUntil,
            5 + self.battle_ticks(3.6),
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
