"""Run slot mastery is a flat per-slot settlement grant, not a split share of run XP.

Executes the authored SkillMasteryProgressPolicyLogic / SettlementRewardSupportLogic
bodies through the local Lua harness with the real SkillSystemRuleData and
SkillMasteryRuleData rows. This is not Maker compilation or runtime verification.
"""
import csv
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
LOCAL_DEPS = ROOT / ".builder-work" / "ui-review-deps"
if LOCAL_DEPS.is_dir():
    sys.path.insert(0, str(LOCAL_DEPS))
sys.path.insert(0, str(ROOT / "tools" / "msw"))

from mlua_test_harness import create_harness

CATALOGS = ROOT / "RootDesk" / "MyDesk" / "Data" / "Catalogs"
# Design target: a slot reaches mastery Lv7 within about 50 fully retained runs.
TARGET_LEVEL = 7
TARGET_RUNS = 50


def _rows(name):
    with (CATALOGS / name).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


SYSTEM_RULES = {row["ruleId"]: float(row["numberValue"]) for row in _rows("SkillSystemRuleData.csv")
                if row["enabled"] == "true" and row["numberValue"] != ""}
MASTERY_LEVELS = {int(row["masteryLevel"]): int(row["requiredExp"]) for row in _rows("SkillMasteryRuleData.csv")
                  if row["enabled"] == "true"}


class SkillMasteryRunGrantRegressionTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.h.load_class("SkillMasteryProgressPolicyLogic", {
            "GetRunSlotExp", "GrantRunMasteryExp", "CollectTrainableSlots", "ApplySlotMastery", "AdvanceMastery"})
        g = self.lua.globals()
        g._SkillGrowthRuleCatalogLogic = self.lua.table_from({
            "GetSystemNumber": lambda _, key: SYSTEM_RULES.get(str(key), 0),
            "GetMasteryMaxLevel": lambda _: int(SYSTEM_RULES["MASTERY_MAX_LEVEL"]),
            "GetMaximumSlotCount": lambda _: int(SYSTEM_RULES["MAX_SKILL_SLOTS"]),
            "GetMasteryLevel": lambda _, level: self.lua.table_from({"requiredExp": MASTERY_LEVELS[int(level)]}),
        })
        g._FixedPointMathLogic = self.lua.table_from({"BasisPointsFull": lambda _: 10000})
        self.lua.execute("""
            function masteryCharacter(slotCount)
                local character = {skillSlots = {}, skillSlotMetadata = {schemaVersion = 1}}
                for index = 1, slotCount do
                    local slot = "slot" .. index
                    character.skillSlots[slot] = "skill-" .. index
                    character.skillSlotMetadata[slot] = {skillId = "skill-" .. index, masteryLevel = 1, masteryExp = 0}
                end
                return character
            end
        """)

    def test_rule_row_is_the_flat_slot_amount(self):
        self.assertNotIn("MASTERY_RUN_EXP_SHARE_BP", SYSTEM_RULES)
        self.assertEqual(40, SYSTEM_RULES["MASTERY_RUN_SLOT_EXP"])

    def test_full_loadout_is_not_split_and_reaches_target_level_near_fifty_runs(self):
        self.lua.execute("""
            _single, _full = masteryCharacter(1), masteryCharacter(5)
            _runsToTarget = nil
            for run = 1, 200 do
                _SkillMasteryProgressPolicyLogic:GrantRunMasteryExp(_single, 10000)
                _SkillMasteryProgressPolicyLogic:GrantRunMasteryExp(_full, 10000)
                if _runsToTarget == nil and _full.skillSlotMetadata.slot5.masteryLevel >= %d then
                    _runsToTarget = run
                end
            end
        """ % TARGET_LEVEL)
        g = self.lua.globals()
        single, full = g._single["skillSlotMetadata"], g._full["skillSlotMetadata"]
        for index in range(1, 6):
            slot = full["slot%d" % index]
            self.assertEqual(single["slot1"]["masteryLevel"], slot["masteryLevel"])
            self.assertEqual(single["slot1"]["masteryExp"], slot["masteryExp"])
        runs = int(g._runsToTarget)
        self.assertLessEqual(abs(runs - TARGET_RUNS), 5, runs)
        # 200 runs x 40 exceeds the whole curve, so the ceiling holds without banking the surplus.
        self.assertEqual(10, full["slot1"]["masteryLevel"])
        self.assertEqual(0, full["slot1"]["masteryExp"])

    def test_retention_scales_the_grant(self):
        self.lua.execute("""
            _partial, _none = masteryCharacter(2), masteryCharacter(2)
            _partialResult = _SkillMasteryProgressPolicyLogic:GrantRunMasteryExp(_partial, 3000)
            _noneResult = _SkillMasteryProgressPolicyLogic:GrantRunMasteryExp(_none, 0)
        """)
        g = self.lua.globals()
        self.assertEqual(12, g._partialResult["perSlot"])
        self.assertEqual(12, g._partial["skillSlotMetadata"]["slot2"]["masteryExp"])
        self.assertEqual(0, g._noneResult["perSlot"])
        self.assertFalse(g._noneResult["mutated"])
        self.assertEqual(0, g._none["skillSlotMetadata"]["slot1"]["masteryExp"])

    def _settle(self, exp_per_character, retained_bp, has_receipt=True, repeat=1):
        self.h.load_class("SettlementRewardSupportLogic", {"SupportGrantExperience"})
        receipt = "{retainedBp = %d}" % retained_bp if has_receipt else "nil"
        self.lua.execute("""
            local data = {dataVersion = 1, operationLedger = {}, characters = {masteryCharacter(3), masteryCharacter(1)}}
            data.characters[1].characterId = "member"
            data.characters[2].characterId = "bench"
            _settleData = data
            local component = {
                CreateWorkingCopy = function(self) return data end,
                ReplaceData = function(self, replaced) self.replaced = replaced end
            }
            _CharacterPersistencePolicyLogic = {
                NormalizeOperationLedger = function(self, target) end,
                HasOperation = function(self, target, operationId) return target.operationLedger[operationId] == true end,
                MarkOperation = function(self, target, operationId) target.operationLedger[operationId] = true end
            }
            _SettlementRewardPolicyLogic = {
                Contains = function(self, list, value)
                    for _, item in ipairs(list) do if item == value then return true end end
                    return false
                end,
                ApplyExperienceToCharacter = function(self, character, amount, operationId)
                    character.exp = (character.exp or 0) + amount
                    return {gainedLevels = 0}
                end,
                AddFact = function(self, settlement, key, payload) end
            }
            local run = {memberIds = {"member"}}
            local settlement = {settlementId = "settle-1",
                cargo = {expPerCharacter = %d, experienceSettlement = %s}}
            for _ = 1, %d do
                _SettlementRewardSupportLogic:SupportGrantExperience(run, settlement, component)
            end
        """ % (exp_per_character, receipt, repeat))
        return self.lua.globals()._settleData["characters"]

    def test_settlement_grants_members_once_per_settlement(self):
        characters = self._settle(245, 10000, repeat=2)
        member, bench = characters[1], characters[2]
        for index in range(1, 4):
            self.assertEqual(40, member["skillSlotMetadata"]["slot%d" % index]["masteryExp"])
        self.assertEqual(245, member["exp"])
        self.assertEqual(0, bench["skillSlotMetadata"]["slot1"]["masteryExp"])

    def test_settlement_without_activity_or_receipt_grants_no_mastery(self):
        for exp, has_receipt in ((0, True), (245, False)):
            with self.subTest(exp=exp, has_receipt=has_receipt):
                member = self._settle(exp, 10000, has_receipt=has_receipt)[1]
                self.assertEqual(0, member["skillSlotMetadata"]["slot1"]["masteryExp"])

    def test_xp_converter_no_longer_grants_mastery(self):
        source = (ROOT / "RootDesk/MyDesk/Settlement/Policy/SettlementRewardPolicyLogic.mlua").read_text(encoding="utf-8-sig")
        self.assertNotIn("GrantRunMasteryExp", source)


if __name__ == "__main__":
    unittest.main(verbosity=2)
